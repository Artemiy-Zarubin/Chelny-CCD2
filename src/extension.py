"""Eastern approaches, service drives and the two small roundabouts of the 65th complex."""

from avenues import *


def directed(k, seq, lanes, tag, left=None, right=None, speed=60, kind='avenue', w=None):
    pts = series(seq)
    return band(k, pts, lanes, left, right, tag, seq, 0, w, speed, 0, True, kind)


def service(k, seq, one=False, w=None, speed=20, pts=None, kind='access'):
    return band(
        k,
        pts or series(seq),
        1 if one else 2,
        None,
        None,
        '',
        seq,
        0,
        w or (4.72 if one else 6.7),
        speed,
        0,
        one,
        kind,
    )


def closest(ident, pt):
    r = next(i for i in roads if i['id'] == ident)
    l = LineString(r['p'])
    a = Point(pt)
    p = l.interpolate(l.project(a)).coords[0]
    v = snap(r['p'], p[:2])
    if dist(v, p) < 6:
        return v[:2]
    i = min(range(len(r['p']) - 1), key=lambda j: LineString(r['p'][j : j + 2]).distance(Point(p)))
    r['p'].insert(i + 1, p)
    return p[:2]


def eastern():
    directed('M1+', [411371549, 1348475040], 3, 'mira', None, 'AV')
    directed('M1-', [1350665599, 411371550], 3, 'mira', 'AV')
    directed('M2+', [69920396, 751723549, 165721672, 368616927], 3, 'mira', 'AV')
    directed('M2-', [751723550, 163775906], 3, 'mira', None, 'AV')
    directed('M3+', [1259656094, 163775907], 4, 'mira', None, 'MY')
    directed('M3-', [43203314], 4, 'mira', 'MY')
    directed('M4-', [984047321], 5, 'mira')
    directed('M5-', [984047320], 4, 'mira')
    directed('M6-', [165721673, 368616922], 3, 'mira', speed=40)
    directed('A1+', [162741795, 162741797, 69475224, 69475234, 1350665600], 3, 'avto', 'AY', 'AV')
    directed('A1-', [411371543, 411371545, 1350665601, 69475229, 72989642, 69475230], 3, 'avto', 'AV', 'AY')
    directed('A2+', [411371544, 168906391, 168906392, 411406406], 3, 'avto', 'AV', 'AO')
    directed('A2-', [411406408, 162741794, 168906390, 169303941, 168906393], 3, 'avto', 'AO', 'AV')
    directed('A3+', [411406412, 162741793, 857883099, 162741792], 3, 'avto', 'AO', 'AF')
    directed('A3-', [691974287, 411406416, 1350656643], 3, 'avto', 'AF', 'AO')
    directed('O2+', [1350656642, 162741799], 3, 'mos', 'AO', 'OY')
    directed('O2-', [125624286, 66114001, 66113984], 3, 'mos', 'OY', 'AO')
    directed('Y+', [163690614, 163413936], 3, 'yash', 'MY', 'OY')
    directed('Y-', [165721674, 163413937, 412078235], 3, 'yash', 'OY', 'MY')
    directed('Y2+', [409714428, 163413935], 3, 'yash', 'OY', 'YF', speed=40)
    directed('Y2-', [346560370, 164301122], 3, 'yash', 'YF', 'OY', speed=40)
    directed('Ala+', [163690617, 984047325, 984047324], 4, 'alish', 'MY')
    directed('Ala2+', [163690616], 3, 'alish')
    directed('Ala2-', [43203315], 3, 'alish')
    directed('Ala-', [984047323, 163690618, 1009179703], 4, 'alish', None, 'MY')
    directed('VP+', [125624301, 164301128], 3, 'poly', 'OY', w=9.9)
    for r in roads:
        if r['id'] in ('Ala2+', 'VP+'):
            r['pinch'] = 44.0
    directed('VP-', [98713515, 164301130], 3, 'poly', None, 'OY', w=9.9)
    for k, seq, tag in [('Abs+', [37238171], 'absal'), ('Abs-', [43202888], 'absal')]:
        directed(k, seq, 2, tag, w=6.9)
    circles = [
        [997597255, 997597257, 997597256, 43203317],
        [997597258, 997597252, 1223619635, 1223871573, 43202804, 1074296377, 1074296378, 997597251],
        [1223871575, 1225225904, 1223619634, 1223619633, 1223871574, 699584948],
    ]
    for i, seq in enumerate(circles):
        path = series(seq)
        assert path[0] == path[-1]
        r = service('Circle' + str(i), seq, True, 7.3, 30, path, 'ring')
        r['n'] = 2
    directed('AbsEast+', [699584949, 1135413921], 2, 'absal', w=6.92)
    directed('AbsEast-', [699584947], 2, 'absal', w=6.92)
    directed('Forty+', [1039243621, 1375571606], 2, 'pob', 'YF', w=6.94)
    directed('FortyAux', [955672634], 3, 'pob', w=10.12)
    directed('FortyEnd', [593768916], 2, 'pob', w=6.94)
    directed('Forty-', [593768917, 813557015], 2, 'pob', None, 'YF', w=6.94)
    service('PolySide', [98713505], True, 5.3, 40)
    service('Kutuy', [813684344], False, 7.7, 40)['name'] = 'kutuy'
    service('KBack', [851453932], False, 6.6, 20)
    directed('Ybay', [45031999], 2, 'yash', speed=40, kind='service', w=6.5)
    directed('Yaccess', [1307506344], 1, 'yash', speed=40, kind='link', w=5.1)
    feed = series([56670990])[1:]
    service('Yfront', [56670990], True, 6.7, 40, feed, 'service')['n'] = 2
    service('Dock', [56671016], False, 7.4)
    service('EssenIn', [216972017, 216972006], True, 5.6)
    service('EssenOut', [56671030], True, 5.3)
    service('Essen', [216971993], False, 7.15)
    service('EssenWest', [216972009, 186172281, 216972004], False, 6.7)
    service('EssenEntry', [329892029], False, 6.8)
    service('Yturn', [41528949], True, 5.25, 30, kind='link')
    service('Pturn', [66114000], True, 5.15, 30, kind='link')


def western():
    top = (-1242.0, 0.0)
    band('US', [WEST, top], 6, 'ST', None, 'tufana', [161456017, 412079299], median=12.8)
    band(
        'UB',
        [top, (-1242.0, -611.0)],
        4,
        None,
        None,
        'usman',
        [41659084],
        median=0.76,
        bend=0,
    )
    cut = closest('VS', (-650, 550))
    usman = [p for p in series([41659086])[::-1] if dist(p, top) > 60]
    band('UP', [top, *usman], 4, None, None, 'usman', [41659086], median=0.64, bend=40)
    corner = closest('UP', (-1034, 797))
    band('PU', [corner, (-690, 599), cut], 4, None, None, 'push', [29435968], median=0.64, bend=58)
    band(
        'SD',
        [SB, (-813, -748), (-800, -906), (-801, -1415), (-763, -1512), MD],
        6,
        'SB',
        'MD',
        'syu',
        [49858350, 49858351, 33308219, 78973504],
        median=5.2,
        bend=104,
    )
    band('OBF', [OB, (523, -1210), BF], 4, 'OB', 'BF', 'bel', [160082435, 895544337], median=9.8)
    for i, (l, r, p, q, ids) in enumerate(
        [
            ('BF', 'TF', BF, TF, [41533849, 41533866]),
            ('TF', 'OF', TF, OF, [409438215, 409438216]),
            ('OF', 'AF', OF, AF, [41533892, 168906400]),
            ('AF', 'YF', AF, YF, [168906401, 29434893]),
        ]
    ):
        band('Pob' + str(i), [p, q], 4, l, r, 'pob', ids, median=17.4)
    band(
        'SA', [SV, (-175, 1431), (-114, 1520), AY], 6, 'SV', 'AY', 'syu', [161444641, 162741877], median=7.6
    )
    band('SS', [AY, YS], 6, 'AY', 'YS', 'syu', [162741878, 412078549], median=6.3)
    directed('SyuIn', [412078552, 1182340328], 3, 'syu', 'YS')
    directed('SyuEdge', [1350719103, 58070947, 1350719097], 2, 'syu', speed=40)
    directed('Yenter', [45031993], 1, 'yash', speed=40, kind='link', w=5.27)
    directed('SY', [160906148], 3, 'yash', None, 'MY')
    directed('YSouthwest', [1259656095, 163690615], 3, 'yash', 'MY')
    directed('Yreturn', [45032023], 1, 'yash', speed=30, kind='turn', w=5.41)
    directed('Ystart', [160906146], 3, 'yash')
    directed('Ypark', [160906149], 3, 'yash')
    directed('SyuRamp', [41570320, 1350719096], 1, 'syu', speed=40, kind='link', w=5.52)
    directed('SyuEdgeBack', [1350719098], 3, 'syu')
    directed('SyuBack', [45031996, 1408554186], 2, 'syu', speed=40)
    directed('SyuOut', [1350719102], 3, 'syu', None, 'YS')
    for key, k in [
        ('SyuLastTurn', 41570338),
        ('SyuTurn', 41570361),
        ('SyuInnerTurn', 442388365),
        ('YinnerTurn', 45032001),
    ]:
        directed(key, [k], 1, '', speed=30, kind='turn', w=5.23)
    directed('Tat+', [101060829, 80705118, 41570319, 1210950586], 2, 'tat', 'YS')
    directed(
        'Tat-',
        [1113019047, 41570318, 80705138, 65068814, 1182340329, 412078554],
        2,
        'tat',
        None,
        'YS',
        speed=40,
    )


def ramps():
    for k, a, b, p, ids in [
        (
            'SW',
            'BO',
            'VAH',
            [(1034, 39), (1080, 120), (1235, 392), (1256, 426), (1279, 435), (1470, 325)],
            [44350494, 735355458],
        ),
        (
            'NE',
            'VAH',
            'BO',
            [(1463, 350), (1453, 380), (1299, 470), (1292, 483), (1414, 696), (1421, 747)],
            [41503761, 735355455],
        ),
        (
            'NW',
            'BO',
            'VAH',
            [(1369, 688), (1331, 674), (1240, 521), (1216, 494), (1050, 590)],
            [41503748, 53833618],
        ),
        ('SE', 'VAH', 'BO', [(1030, 580), (1190, 487), (1198, 458), (982, 82)], [735355456, 41680459]),
    ]:
        p[0] = closest(a, p[0])
        p[-1] = closest(b, p[-1])
        service('VM' + k, ids, True, 5.38, 40, spline(p, 32.0), 'link')


def refine():
    count = Counter(p for r in roads for p in r['p'])
    for r in roads:
        pts = r['p']
        if r['kind'] not in ('access', 'service', 'ring', 'avenue') or r['id'] == 'KamalCourt':
            continue
        output = [pts[0]]
        for x, y, z in zip(pts, pts[1:], pts[2:]):
            if count[y] > 1:
                output.append(y)
                continue
            u, v = norm((y[0] - x[0], y[1] - x[1]))
            a, b = norm((z[0] - y[0], z[1] - y[1]))
            if a * u + b * v > 0.98:
                output.append(y)
                continue
            radius = min(13.0, dist(y, x) * 0.43, dist(y, z) * 0.43)
            if radius < 1.6:
                output.append(y)
                continue
            prev = add(y, (u, v, 0), -radius)
            nxt = add(y, (a, b, 0), radius)
            output.extend(
                bezier(prev, add(y, (u, v, 0), -radius * 0.35), add(y, (a, b, 0), radius * 0.35), nxt, 5)
            )
        r['p'] = output + [pts[-1]]


def market():
    first = series([124950844, 1266680504])
    line = LineString(first[-2:])
    length = line.length
    begin = line.interpolate(length - 19.85).coords[0]
    end = first[-1]
    u, v = norm(add(end, begin, -1))

    def spot(d, side):
        return end[0] + u * d - v * side, end[1] + v * d + u * side

    service('BreadIn', [124950844, 1266680504], True, 4.77, 20, first[:-1] + [begin])
    service('BreadRow', [1266680504], True, 5.04, 20, [begin, end])
    service('BreadOut', [124108946], False, 6.14, 20)
    loop = bezier(
        (*end, H), (*spot(-0.32, 7.38), H), (*spot(-2.39, 11.38), H), (*spot(-8.01, 11.38), H), 10
    )
    loop += bezier(
        (*spot(-13.14, 11.38), H), (*spot(-17.29, 11.38), H), (*spot(-19.89, 6.89), H), (*begin, H), 10
    )
    service('BreadLoop', [124950848], True, 4.57, 20, [p[:2] for p in loop])['approximate'] = (
        'aisle within the mapped parking boundary'
    )


def courtyards():
    from flow import COURTS

    def connect(code, ids, width, points=None):
        for k in ids:
            ns, t = byid[str(k)]
            assert (
                t['highway'] == 'service'
                and t.get('surface') == 'asphalt'
                and t.get('living_street') == 'yes'
            )
            assert t.get('access') not in ('private', 'no') and not t.get('oneway')
            assert not any('barrier' in nodes[n][2] for n in ns)
        assert code in COURTS
        route = service(code, ids, False, width, 20, points)
        route['residential'] = True

    connect('Mosaic', [813684345], 5.76)
    connect('MosaicWest', [1205559696], 5.5)
    connect('Amber', [669968089], 5.51)
    connect('School', [329892033], 5.92, series([329892033])[:22])
    connect('SchoolEast', [552164795], 5.64)
    connect('PolyCourt', [955672643, 1205324562], 5.62, series([955672643]) + series([1205324562])[:1])
    connect('ArchCourt', [329892054, 179780167], 5.85, series([329892054])[::-1] + series([179780167])[4:])

    def section63(code, key, width, start=0, last=None):
        pts = series([key])[start:last]
        connect(code, [key], width, pts)

    section63('PineWay', 729141246, 6.11)
    section63('Clearway', 955672636, 5.63, 0, 2)
    section63('Sports', 813684337, 5.77)
    section63('Lime', 729141247, 5.91, 0, 16)
    section63('AmberEast', 1009901027, 5.69, 9)
    section63('Acacia', 1011748153, 5.71)
    section63('Rainbow', 729141250, 5.69)
    section63('Playground63', 729141251, 5.55)
    section63('Lower', 729141249, 5.74)
    section63('Western63', 729141255, 5.64)
    section63('Cherry', 729141253, 5.72)
    section63('Park63', 1204302924, 5.71, 0, 15)
    section63('Sunrise', 729141254, 5.62)
    section63('BrickIn', 612231008, 5.69, 0, 7)
    section63('BrickFront', 1001177633, 5.58, 9)
    section63('BrickSouth', 669968096, 5.53)
    section63('Blossom', 451996257, 5.69)
    k = 451996256
    parts = series([k])
    assert nodes[byid[str(k)][0][3]][2].get('barrier') == 'lift_gate'
    for code, pts in [('BrickGate', parts[:2]), ('BrickLink', parts[4:6])]:
        path = service(code, [k], False, 5.53, 20, pts)
        path['residential'] = True
    import complex48

    complex48.drives()
    assert {r['id'] for r in roads if r.get('residential')} == COURTS


def eastside():
    eastern()
    western()
    ramps()
    # The surveyed 40 km/h zone covers one carriageway only, on the way of training route 3.
    next(r for r in roads if r['id'] == 'SD')['limit_back'] = 40
    from outskirts import build

    build()
    from arterials import build as surveyed

    surveyed()
    infill()
    courtyards()
    market()
    from uturns import paired, inline

    paired()
    refine()
    inline()
    assert len({r['id'] for r in roads}) == len(roads)
    for r in roads:
        assert all(dist(p, q) > 0.03 for p, q in segments(r['p'])), r['id']
        assert world_clip(18).contains(LineString(r['p'])), r['id']


def infill():
    for way, code in [
        (41425540, 'MiraNW'),
        (41425541, 'MiraSE'),
        (41425542, 'MiraK'),
        (751723415, 'MiraT'),
        (45032000, 'Ymid'),
        (41528947, 'Ysouth'),
        (1307506341, 'Ynorth'),
        (1307506343, 'Ymall'),
        (44692066, 'MosE'),
        (551736189, 'MosW'),
        (721714517, 'MosK'),
        (56671009, 'AlishE'),
        (56671025, 'AlishW'),
        (669968090, 'PolyE'),
    ]:
        service(code, [way], True, 5.14, 30, kind='turn')
    for code, ways, n in [
        ('Yspur', [1421009514], 1),
        ('MosFront', [44692061], 2),
        ('MiraEast', [42392254, 176974450, 176974448, 176974445], 2),
        ('MiraEastExit', [51761879], 1),
        ('KamalIn', [101320490], 1),
        ('KamalOut', [101320458], 1),
        ('KamalMos', [41528940], 1),
        ('MosKamal', [41528941], 1),
        ('LeninMos', [42392261], 2),
        ('TatMira', [41576329], 1),
        ('MiraWest', [41576330], 2),
    ]:
        directed(code, ways, n, '', speed=40 if n == 2 else 30, kind='service', w=6.56 if n == 2 else 4.86)
    for code, seq in [('Kamal', [101320440]), ('Lenin', [42392253]), ('LeninWest', [70219279])]:
        service(code, seq, False, 7.15, 40, kind='service')
    inside = byid['370137833'][0]
    path = series([54224529, 370137857, 370137874])[::-1]
    path.extend(local(k) for k in inside[inside.index('683779608') + 1 : inside.index('683779295')][::-1])
    path.extend(series([54224541, 383768901, 383768907]))
    service(
        'KamalCourt',
        [370137874, 370137857, 54224529, 370137833, 54224541, 383768901, 383768907],
        False,
        6.1,
        20,
        spline(list(LineString(path).simplify(0.49).coords), 10.4),
    )
    table = {r['id']: r for r in roads}
    for code, end, other in [
        ('AlishW', 0, 'Ala+'),
        ('TatMira', 0, 'Tat-'),
        ('TatMira', -1, 'Tat+'),
        ('MiraWest', 0, 'Tat+'),
    ]:
        r = table[code]
        target = closest(other, r['p'][end][:2])
        r['p'][end] = (*target, H)
