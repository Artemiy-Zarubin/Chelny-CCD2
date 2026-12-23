"""Read and serialize the observed ^10 navigation format. Standard Python 3.11+."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
from functools import lru_cache
from pathlib import Path


class FormatError(ValueError):
    pass


@lru_cache(maxsize=64)
def layout(fmt):
    return struct.Struct('<' + fmt)


class Codec:
    def __init__(self, data=None):
        self.data = data
        self.reading = data is not None
        self.output = bytearray() if not self.reading else None
        self.pos = 0

    def fields(self, fmt, value):
        parser = layout(fmt)
        if self.reading:
            if self.pos + parser.size > len(self.data):
                raise FormatError(f'truncated {fmt} at {self.pos}')
            value = list(parser.unpack_from(self.data, self.pos))
        else:
            self.output.extend(parser.pack(*value))
        self.pos += parser.size
        return value

    def word(self, n=None):
        return self.fields('I', [n])[0]

    def count(self, sequence):
        n = self.word(None if self.reading else len(sequence))
        if n > 1000000 or (self.reading and n > len(self.data) - self.pos):
            raise FormatError(f'invalid count {n} at {self.pos - 4}')
        return n

    def string(self, value=None):
        payload = None if self.reading else value.encode('utf8', errors='surrogateescape')
        n = self.count(payload)
        if n > 4096:
            raise FormatError(f'string too long at {self.pos}')
        if self.reading:
            value = self.data[self.pos : self.pos + n].decode('utf8', errors='surrogateescape')
        else:
            self.output.extend(payload)
        self.pos += n
        return value

    def record(self, schema, value=None):
        dest = {} if self.reading else value
        for key, definition in schema.items():
            current = None if self.reading else value[key]
            if callable(definition):
                definition = definition(dest)
            try:
                result = self.handle(definition, current)
            except (KeyError, struct.error, FormatError) as exc:
                raise FormatError(f'{key} at {self.pos}: {exc}') from exc
            if self.reading:
                dest[key] = result
        return dest

    def handle(self, definition, value):
        if isinstance(definition, dict):
            return self.record(definition, value)
        if isinstance(definition, list):
            count = self.count(value)
            if self.reading:
                return [self.handle(definition[0], None) for _ in range(count)]
            for item in value:
                self.handle(definition[0], item)
            return value
        if definition == 'text':
            return self.string(value)
        if definition == 'zero':
            if self.word(0) or (not self.reading and value != 0):
                raise FormatError('unsupported non-empty field')
            return 0
        if definition in ('B', 'i', 'I', 'f'):
            return self.fields(definition, [value])[0]
        return self.fields(definition, value)


def sign_format(row):
    if row['type'] == 'Skyway':
        return '2f'
    if row['type'] in ('MaxSpeed', 'EndOfSettlement'):
        return '3f'
    raise FormatError('unrecognized regulation ' + row['type'])


POINT = dict(id='i', matrix='16f', tangent='3f', curve='3f', s='f', widths=['if'], median='f')
LANE = dict(id='i', flags='i', modes=['i'], samples=['10f'])
RULE = dict(type='text', values=sign_format)
MARK = dict(side='B', lane='i', flag='B', style='text', interval='2f')
SECTION = dict(
    name='text',
    area='text',
    meta='iffBB',
    modes=['i'],
    options='10i',
    points=[POINT],
    lanes=[LANE],
    reserved='zero',
    rules_a=[RULE],
    rules_b=[RULE],
    marks=[MARK],
    zones=['ifiifff68f'],
    end='zero',
)
TURN = dict(lane='i', settings='2i', destinations=['if'])
JUNCTION = dict(
    name='text',
    flag='B',
    matrix='16f',
    endpoints=['IBfBfB'],
    routes=[dict(node='i', choices=[TURN])],
    extra='3i',
    links=[dict(node='i', items=['ii'])],
    ref='i',
    polygons=[dict(pair='ii', vertices=['16f'])],
    markings=[dict(data='4i', style='text')],
)
PHASE = dict(seconds='f', moves=['ii'], other='ii')
CONTROL = dict(
    header='2BI1B', program='text', options='54B', devices=[dict(key='text', data='3i')], phases=[PHASE]
)
WORLD = dict(
    sections=[SECTION],
    junctions=[JUNCTION],
    groups=[dict(nodes=['i'], data='4i2Bf')],
    streets=[dict(name='text', kind='B', nodes=['i'])],
    reserved='zero',
    signals=[CONTROL],
)


def loads(data):
    if data[:3] != b'^10':
        raise FormatError('expected ^10')
    codec = Codec(data)
    codec.pos = 3
    obj = codec.record(WORLD)
    if codec.pos != len(data):
        raise FormatError(f'unread {len(data) - codec.pos} bytes')
    return obj


def dumps(obj):
    codec = Codec()
    codec.record(WORLD, obj)
    return b'^10' + bytes(codec.output)


def audit(path):
    data = path.read_bytes()
    obj = loads(data)
    encoded = dumps(obj)
    if data != encoded:
        raise FormatError('not binary-identical: ' + path.name)
    return dict(
        file=path.name,
        bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        roundtrip=True,
        sections=len(obj['sections']),
        points=sum(len(s['points']) for s in obj['sections']),
        lane_samples=sum(len(l['samples']) for s in obj['sections'] for l in s['lanes']),
        junctions=len(obj['junctions']),
        signals=len(obj['signals']),
        phases=sum(len(sig['phases']) for sig in obj['signals']),
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description='Read-only round trip for ^10 BMAP')
    cli.add_argument('folder', type=Path)
    folder = cli.parse_args().folder
    files = sorted(folder.glob('*.bmap'))
    if not files:
        cli.error('no .bmap inputs found')
    print(json.dumps([audit(path) for path in files], indent=2))
