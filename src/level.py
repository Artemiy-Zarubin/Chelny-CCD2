from inspectpak import *
from collections import Counter
import re


class Package:
    def __init__(self, head, body):
        self.h = head
        self.d = body
        assert head[:4] == b'\xc1\x83*\x9e'
        self.base = base = 56 + struct.unpack_from('<I', head, 52)[0]
        self.hdr = struct.unpack_from('<48i', head, base)
        ncount, noff = self.hdr[1:3]
        ec, eo, ic, ioff = self.hdr[7:11]
        r = io.BytesIO(head)
        r.seek(noff)
        self.names = []
        for _ in range(ncount):
            self.names.append(string(r))
            r.read(4)
        self.imp = {-i - 1: struct.unpack_from('<10i', head, ioff + 40 * i) for i in range(ic)}
        self.exp = {i + 1: struct.unpack_from('<24i', head, eo + 96 * i) for i in range(ec)}

    def name(self, i):
        if not i:
            return ''
        return self.names[self.imp[i][5] if i < 0 else self.exp[i][4]]

    def body(self, i):
        e = self.exp[i]
        p = e[9] - len(self.h)
        return self.d[p : p + e[7]]

    def find(self, cl):
        return [i for i, e in self.exp.items() if self.name(e[0]) == cl]


def loadmap():
    folder = Path('work/reference')
    for ext in ('umap', 'uexp'):
        out = folder / ('persistent.' + ext)
        if not out.exists():
            e = index(pak)
            key = next(x for x in e if x.endswith('/CCD_2_Location_CityDriveUnion.' + ext))
            out.write_bytes(chunks(pak, e[key]))
    return Package((folder / 'persistent.umap').read_bytes(), (folder / 'persistent.uexp').read_bytes())
