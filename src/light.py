"""Cook two-direction native traffic signal bindings. Package-local actor indices."""

from scene import ue
from overlay import pack, string
import struct, uuid

SOURCE = (2174, 386, 3595, 4470, 4830, 4471, 4831, 4472, 4832, 4473)
PATCH = {
    2174: (16, 20, 34, 47, 51, 55, 59, 63, 67, 113, 121, 125, 137, 141, 145, 149, 153, 157, 161),
    386: (10,),
    4470: (42,),
    4471: (49,),
    4472: (49,),
    4473: (49,),
}


def address(name, reverse):
    return (
        bytes([7 if reverse else 5])
        + string('CityDriveUnion_Part_1')
        + string(name)
        + (b'\1' if reverse else b'')
    )


def signals(model, m, exp, contents, refs, actor_ids, dependencies):
    original = address('Road 110', True)
    assert address('Road 98', False) in m.body(2175)
    assert address('Road 98', False) in m.body(4833)
    for num, item in enumerate(model['lamps']):
        new = address(item['road'], item['side'])
        mapping = {j: len(exp) + i + 1 for i, j in enumerate(SOURCE)}
        actor_ids.append(mapping[2174])
        for src in SOURCE:
            q = mapping[src]
            entry = list(m.exp[src])
            entry[3] = mapping.get(entry[3], entry[3])
            body = bytearray(m.body(src))
            for offset in PATCH.get(src, ()):
                prev = struct.unpack_from('<i', body, offset)[0]
                struct.pack_into('<i', body, offset, mapping[prev])
            if src == 2174:
                entry[5] = 810000 + num
                name = 'TrafficLight_Chelny_' + item['code'] + '_' + str(num)
                body = (
                    body[:173]
                    + string(name)
                    + uuid.uuid5(uuid.NAMESPACE_URL, 'citydrive.local/chelny/' + name).bytes_le
                    + bytes(16)
                )
            if src in (2174, 4830, 4831, 4832):
                assert body.count(original) == 1
                body = body.replace(original, new)
            if src == 3595:
                x, y, h = item['xyz']
                struct.pack_into('<6d', body, 7, *ue(x, y, h - 0.05), 0.0, item['yaw'] - 30.0, 0.0)
            exp[q] = entry
            contents[q] = bytes(body)
            refs[q] = [mapping.get(v, v) for v in dependencies(m, src)]
