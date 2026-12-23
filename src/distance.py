from math import hypot, ceil


def sample_line(line, step):
    pts = list(line.coords)
    t = 0.0
    for a, b in zip(pts, pts[1:]):
        x, y, h = a
        u, v, k = b
        l = hypot(u - x, v - y)
        if l < 0.0000001:
            continue
        while t < l:
            r = t / l
            yield x + (u - x) * r, y + (v - y) * r, h + (k - h) * r
            t += step
        t -= l
    yield pts[-1]
