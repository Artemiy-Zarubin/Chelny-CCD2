"""Plain UE Pak v12 overlay writer for small, uncompressed map assets."""

from collections import defaultdict
from pathlib import PurePosixPath
import struct
import hashlib


def key_for(path, seed):
    key = 0xCBF29CE484222325 + seed
    for byte in path.lower().encode('utf-16le'):
        key = ((key ^ byte) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return key


def pack(fmt, *args):
    return struct.pack('<' + fmt, *args)


def string(value, ending=True):
    data = value.encode('utf8') + (b'\0' if ending else b'')
    return pack('I', len(data)) + data


def digest(data):
    return hashlib.sha1(data, usedforsecurity=False).digest()


def directory(index):
    d = defaultdict(list)
    for path, id in index.items():
        name = PurePosixPath(path)
        for parent in name.parents:
            d.setdefault('/' if str(parent) == '.' else str(parent) + '/', [])
        d[str(name.parent) + '/'].append((name.name, id))
    payload = bytearray(pack('I', len(d)))
    for folder, files in d.items():
        payload += string(folder) + pack('I', len(files))
        for filename, id in files:
            payload += string(filename, False) + pack('I', id)
    return bytes(payload)


def make(files):
    data = bytearray()
    compact = bytearray()
    ids = {}
    seed = 0x43484C59
    for name, payload in sorted(files.items()):
        if (
            not name.startswith('CityCarDriving2/Content/')
            or '..' in name
            or not name.endswith(('.umap', '.uexp', '.uasset', '.ubulk'))
        ):
            raise ValueError('map content only')
        ids[name] = len(compact)
        n = len(payload)
        compact += pack('III', 0xE0000000, len(data), n)
        data += pack('QQQI20sBI', 0, n, n, 0, digest(payload), 0, 0) + payload
    dirs = directory(ids)
    paths = (
        pack('I', len(ids)) + b''.join(pack('QI', key_for(name, seed), i) for name, i in ids.items()) + dirs
    )
    idx0 = string('../../../') + pack('IQ', len(ids), seed)
    idx1 = pack('I', len(compact)) + compact + pack('I', 0)
    off = len(data)
    path_offset = off + len(idx0) + 80 + len(idx1)
    idx = idx0 + pack('IQQ20s', 1, path_offset, len(paths), digest(paths))
    idx += pack('IQQ20s', 1, path_offset + len(paths), len(dirs), digest(dirs)) + idx1
    foot = pack('17xIIQQ20s160x', 0x5A6F12E1, 12, off, len(idx), digest(idx))
    return bytes(data + idx + paths + dirs + foot)
