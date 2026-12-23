from math import dist


def walkways(local, top, H):
    ways_out = []
    crosses = []

    def walk(name, path, width=1.8):
        pts = [(x, y, p[0] if p else H + 0.02) for x, y, *p in path]
        assert all(dist(a, b) > 0.1 for a, b in zip(pts, pts[1:])), name
        ways_out.append(dict(id=name, p=pts, n=2, one=False, width=width, kind='pedestrian'))

    for y in (-19.31, 24.38):
        xx = [-184, -180, *range(-170, -60, 10), -60, 0, 60, *range(70, 181, 10), 184]
        for j in range(len(xx) - 1):
            a, b = xx[j : j + 2]
            walk('W' + str(y), [(a, y, top(a) + 0.14), (b, y, top(b) + 0.14)])
    for x, sw, nw, swroad, nwroad in [
        (-48.2, '506642300', '610756361', 'R80705114', 'R442388363'),
        (42.85, '671875464', '506642270', 'R101060827', 'R80705125'),
    ]:
        for y, z in [(-21.87, 2.55), (2.55, 26.99)]:
            walk('P' + str(x), [(x, y), (x, z)])
        for k, r, edge, side in [(sw, swroad, -21.87, -1), (nw, nwroad, 26.99, 1)]:
            u, v = local(k)
            half = 7.1 if r == 'R80705114' else 3.65
            curb = half + 0.42
            begin = (u, v - side * curb)
            end = (u, v + side * curb)
            walk('WIn' + k, [(x, edge), begin])
            if k == '506642300':
                out = [(-49.94, -62.99), (-49.9, -78.0), (-49.9, -103.0), (-49.86, -130.0), (-49.8, -156.0)]
                branch = [out[0], (-56, -63), (-97, -63)]
            elif k == '610756361':
                out = [(-47.9, 50.9), (-46, 70), (-38, 78), (-27.7, 88)]
                branch = [out[0], (-52, 50.45), (-115, 49.05), (-184, 47.89), (-228, 47.8)]
            elif k == '506642270':
                out = [(42.38, 48.67), (42.17, 60.1), (40, 65), (40, 90.5)]
                branch = [out[0], (70, 64), (74, 66), (74, 72)]
            else:
                out = [(42.1, -46.0), (42.0, -60.0), (43, -78), (43, -102), (44, -134), (44, -159)]
                branch = [out[0], (61, -45)]
            for j, (a, b) in enumerate(zip([end] + out[:-1], out)):
                walk('WOut' + k, [a, b])
            for a, b in zip(branch, branch[1:]):
                walk('WFork' + k, [a, b])
            crosses.append(
                dict(
                    id=k, road=r, x=u, y=v, width=half * 2, entry=(*begin, H + 0.02), exit=(*end, H + 0.02)
                )
            )
    return ways_out, crosses
