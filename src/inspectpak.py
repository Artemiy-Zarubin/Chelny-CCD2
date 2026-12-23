from pathlib import Path
import struct, subprocess, io, sys
import os

pak = Path(os.environ.get("CHELNY_PAK", "work/reference/pakchunk0-Windows.pak"))


def unpack(f, fmt):
    s = struct.Struct('<' + fmt)
    return s.unpack(f.read(s.size))


def u(f):
    return unpack(f, 'I')[0]


def string(f, nul=True):
    n = unpack(f, 'i')[0]
    assert -2048 < n < 4096
    return (f.read(n).decode() if n >= 0 else f.read(-2 * n).decode('utf-16le')).rstrip('\0')


def index(pak):
    with pak.open('rb') as f:
        f.seek(-221, 2)
        magic, version, offset, length = unpack(f, '17xIIQQ')
        assert magic == 0x5A6F12E1 and version == 12
        f.seek(offset)
        root = string(f)
        count = u(f)
        f.seek(8 + 40, 1)
        full, where, size = unpack(f, 'IQQ')
        assert full == 1
        f.seek(20, 1)
        table = f.read(u(f))
        f.seek(where)
        r = io.BytesIO(f.read(size))
        entries = {}
        for _ in range(u(r)):
            folder = string(r)
            for _ in range(u(r)):
                fn = string(r)
                idx = u(r)
                if idx >= len(table):
                    continue
                flag = struct.unpack_from('<I', table, idx)[0]
                pos = struct.unpack_from('<I' if flag >> 31 else '<Q', table, idx + 4)[0]
                entries[folder + fn] = pos
        return entries


def chunks(file, pos):
    with file.open('rb') as f:
        f.seek(pos)
        zero, sz, raw, method = unpack(f, '3QI20x')
        assert zero == 0 and raw < 200000000 and method <= 1, (pos, zero, sz, raw, method)
        blocks = [unpack(f, 'QQ') for i in range(u(f))] if method else []
        flag, bs = unpack(f, 'BI')
        assert flag == 0
        if not method:
            return f.read(raw)
        out = []
        for a, b in blocks:
            f.seek(pos + a)
            out.append(struct.pack('<II', b - a, min(bs, raw)) + f.read(b - a))
            raw -= bs
        return subprocess.run(
            [
                str(Path(sys._MEIPASS) / 'node.exe') if getattr(sys, 'frozen', False) else 'node',
                str(Path(__file__).with_name('decompress.mjs')),
            ],
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            input=b''.join(out),
            check=True,
            stdout=subprocess.PIPE,
        ).stdout
