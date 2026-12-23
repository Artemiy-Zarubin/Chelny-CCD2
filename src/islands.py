"""Block the two disused paved stubs in the centre of the Polyakova roundabout."""

from scene import *
from math import degrees
from shapely import STRtree


def barriers(a, model, index):
    island = []
    for k in ('41503708', '98713456'):
        ns, t = byid[k]
        seeds = [n for n in ns if nodes[n][2].get('barrier') == 'jersey_barrier']
        assert len(seeds) == 2
        for n in seeds:
            p = local(n)
            away = local(seeds[1] if n == seeds[0] else seeds[0])
            axis = norm(add(away, p, -1))
            theta = atan2(axis[1], axis[0]) - pi * 0.5
            v = cos(theta), sin(theta)
            for shift in range(0, 21):
                center = add(p, axis, shift * 0.228)
                if all(index.free(*add(center, v, dx), H, 1.86, True) for dx in (-2.03, -1, 0, 1, 2.03)):
                    break
            else:
                raise ValueError(('island clearance', k, n))

            def at(x, d, z):
                return (*add(add(center, v, x), axis, d), H + z)

            block('rail', *at(0, 0, 0.243), 4.336, 0.422, 0.726, theta)
            for skew in (-1, 1):
                mid = 1.147 * skew
                w = 1.106
                levels = [(-0.188, 0.415), (0.101, 0.414), (0.299, 0.26), (0.485, 0.15), (0.831, 0.124)]
                for (z, l), (t, q) in segments(levels):
                    for side in (-1, 1):
                        left = mid + w * side
                        right = mid - w * side
                        a.quad(
                            'parapet',
                            at(left, l * side, z),
                            at(right, l * side, z),
                            at(left, q * side, t),
                            at(right, q * side, t),
                        )
                        x = mid + side * w
                        a.quad(
                            'granite',
                            at(x, -l * side, z),
                            at(x, l * side, z),
                            at(x, -q * side, t),
                            at(x, q * side, t),
                        )
                for side in (-1, 1):
                    for j in range(7):
                        x = mid + side * (0.936 - j * 0.311)
                        color = 'cranberry' if j % 2 == 0 else 'alum'
                        a.quad(
                            color,
                            at(x + 0.089 * side, 0.152 * side, 0.501),
                            at(x - 0.204 * side, 0.152 * side, 0.501),
                            at(x + 0.201 * side, 0.131 * side, 0.818),
                            at(x - 0.091 * side, 0.131 * side, 0.818),
                        )
                a.flat('alum', *at(mid, 0, 0.838), 2 * w, 0.262, theta)
            island.append(dict(way=k, node=n, position=center, shift=round(dist(center, p), 3)))
    model['islandBarriers'] = island


def estate_gate(a, model, index):
    node = '12193031150'
    n = byid['451996256'][0]
    p = local(node)
    assert n[3] == node and nodes[node][-1].get('barrier') == 'lift_gate'
    u, v = norm(add(local(n[4]), p, -1))
    yaw = atan2(v, u)

    def xy(x, y):
        return p[0] + u * x - v * y, p[1] + v * x + u * y

    for side in (-1, 1):
        a.box('granite', *xy(0, side * 2.458), H + 0.074, 0.63, 0.604, 0.387, yaw)
        h = 1.145 if side == 1 else 0.982
        a.box(
            'red' if side == 1 else 'steel',
            *xy(0, side * 2.458),
            H + h * 0.5 + 0.144,
            0.314,
            0.332,
            h + 0.067,
            yaw,
        )
        a.box('alum', *xy(0, side * 2.458), H + h + 0.198, 0.335, 0.396, 0.118, yaw)
        a.box('silver', *xy(0.01, side * 2.46), H + 0.583, 0.327, 0.352, 0.137, yaw)
    a.box('yellow', *xy(0, 2.458), H + 1.482, 0.143, 0.143, 0.217, yaw)
    a.box('silver', *xy(0.116, -0.024), H + 1.036, 0.088, 4.87, 0.135, yaw)
    for i in range(-5, 6):
        a.box('red' if i % 2 else 'white', *xy(0.117, i * 0.435), H + 1.036, 0.107, 0.436, 0.118, yaw, True)
    block('rail', *xy(0.101, 0), H + 0.841, 0.21, 4.892, 0.488, yaw)
    for side in (-1, 1):
        a.box('steel', *xy(1.832 * side, -side * 2.515), H + 0.42, 0.141, 0.154, 1.151, yaw)
        a.box('coal', *xy(1.832 * side, -side * 2.515), H + 1.172, 0.259, 0.309, 0.402, yaw)
        a.box('aqua', *xy(1.975 * side, -side * 2.515), H + 1.224, 0.032, 0.222, 0.131, yaw)
    model['estateGate'] = dict(node=node, location=p, road='451996256')
