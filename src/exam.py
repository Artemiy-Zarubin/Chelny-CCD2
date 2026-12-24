"""Training routes agreed with the traffic police, solved and proven on the compiled road graph."""

from collections import defaultdict
from heapq import heappop, heappush
import json
import re
from pathlib import Path

from scene import *

ROUTES = json.loads(Path('data/exam.json').read_text('utf8'))
STREETS = {
    'Pob': 'ул. 40 лет Победы',
    'PS': 'ул. 40 лет Победы',
    'DR': 'пр. Дружбы Народов',
    'SD': 'пр. Сююмбике',
    'SB': 'пр. Сююмбике',
    'VS': 'пр. Сююмбике',
    'SA': 'пр. Сююмбике',
    'SS': 'пр. Сююмбике',
    'Syu': 'пр. Сююмбике',
    'SY': 'пр. Яшьлек',
    'VahW': 'пр. Вахитова',
    'VahE': 'пр. Вахитова',
    'AvtW': 'пр. Автозаводский',
    'AvtE': 'пр. Автозаводский',
    'YasE': 'пр. Яшьлек',
    'YasW': 'пр. Яшьлек',
    'Chu': 'пр. Чулман',
    'ChuYas': 'пр. Яшьлек',
    'Mash': 'ул. Машиностроительная',
    'DruUp': 'ул. Машиностроительная',
    'CloSE': 'ул. Машиностроительная',
    'CloNW': 'ул. Машиностроительная',
    'CloES': 'ул. Машиностроительная',
    'CloSW': 'пр. Х. Туфана',
    'CloNE': 'пр. Х. Туфана',
    'CloEN': 'пр. Х. Туфана',
    'Tuf': 'пр. Х. Туфана',
    'TC': 'пр. Х. Туфана',
    'US': 'пр. Х. Туфана',
    'Dru': 'пр. Дружбы Народов',
    'MOS': 'пр. Московский',
    'BO': 'пр. Московский',
    'OBF': 'пр. Р. Беляева',
    'BL': 'пр. Р. Беляева',
    'BelE': 'пр. Р. Беляева',
    'A1': 'пр. Автозаводский',
    'A2': 'пр. Автозаводский',
    'AvtMash': 'ул. Машиностроительная',
    'MashAvt': 'пр. Автозаводский',
    'TN': 'ул. Татарстан',
    'Tat': 'ул. Татарстан',
    'VK': 'пр. Вахитова',
    'VAH': 'пр. Вахитова',
    'A3': 'пр. Автозаводский',
    'O2': 'пр. Московский',
    'VP': 'ул. Виктора Полякова',
    'Y': 'пр. Яшьлек',
}


POCKETS = {'Pturn', 'PolyE', 'Yturn', 'Ymid', 'Ysouth', 'MosE', 'MosW', 'MosK'}


def pocket(code):
    return code in POCKETS or re.fullmatch(r'U\d+', code) is not None


def ring(code):
    return code.startswith(('Circle', 'Ring'))


def street(code):
    return next((STREETS[k] for k in sorted(STREETS, key=len, reverse=True) if code.startswith(k)), None)


class Network:
    def __init__(self, scene, pair, meta):
        self.links = {}
        self.codes = defaultdict(list)
        table = {r['id']: LineString(r['p']) for r in scene['roads']}
        for base, extra, code in zip(
            pair[0]['sections'][meta['original_sections'] :],
            pair[1]['sections'][meta['original_sections'] :],
            meta['paths'],
            strict=True,
        ):
            if base['modes'] == [4]:
                continue
            first, last = (base['points'][k]['id'] for k in (0, -1))
            for lane in extra['lanes']:
                a, b = (first, last) if lane['id'] > 0 else (last, first)
                pts = [fromworld(*s[:3]) for s in lane['samples']]
                if a in self.links and abs(lane['id']) != max(abs(l['id']) for l in extra['lanes']):
                    continue
                line = table[code]
                s0, s1 = (line.project(Point(p)) for p in (pts[0], pts[-1]))
                item = dict(
                    code=code,
                    sink=b,
                    pts=pts,
                    length=lane['samples'][-1][9],
                    range=sorted((s0, s1)),
                    sign=1 if s1 > s0 else -1,
                )
                if a not in self.links:
                    self.codes[code].append(a)
                self.links[a] = item
        self.next = defaultdict(dict)
        for joint in pair[1]['junctions'][meta['original_junctions'] :]:
            for row in joint['routes']:
                for choice in row['choices']:
                    for target, weight in choice['destinations']:
                        self.next[row['node']][target] = max(weight, self.next[row['node']].get(target, 0))
        self.signals = {l['node']: l['code'] for l in scene['lamps']}
        self.rings = {n for g in pair[1]['groups'][meta['original_groups'] :] for n in g['nodes']}

    def locate(self, code, sign, station):
        rows = [
            (max(self.links[a]['range'][0] - station, station - self.links[a]['range'][1], 0), a)
            for a in self.codes[code]
            if self.links[a]['sign'] == sign
        ]
        gap, node = min(rows)
        assert gap < 40, (code, sign, station, gap)
        return node

    def path(self, start, goal):
        queue = [(0.0, start, (start,))]
        seen = set()
        while queue:
            cost, node, way = heappop(queue)
            if node == goal and len(way) > 1:
                return way
            if node in seen:
                continue
            seen.add(node)
            link = self.links[node]
            for target, weight in self.next[link['sink']].items():
                if weight > 0:
                    heappush(queue, (cost + link['length'] + 25, target, (*way, target)))
        raise ValueError(('no legal way', self.links[start]['code'], self.links[goal]['code']))


def heading(points):
    """Direction over the first two metres, short lane samples are too noisy."""
    far = next((p for p in points if dist(p[:2], points[0][:2]) > 2), points[-1])
    return add(far, points[0], -1)


def turn(a, b):
    u, v = [-t for t in heading(a[::-1])], heading(b)
    return atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])


def solve(scene, pair, meta):
    net = Network(scene, pair, meta)
    result = []
    for route in ROUTES['routes']:
        nodes = [net.locate(*route['via'][0])]
        for step in route['via'][1:]:
            goal = net.locate(*step)
            if goal != nodes[-1]:
                nodes.extend(net.path(nodes[-1], goal)[1:])
        steps = []
        totals = Counter()
        line = []
        for k, node in enumerate(nodes):
            link = net.links[node]
            line.extend([round(v, 2) for v in p[:2]] for p in link['pts'])
            totals['metres'] += link['length']
            if k + 1 == len(nodes):
                break
            after = net.links[nodes[k + 1]]
            angle = turn(link['pts'], after['pts'])
            light = net.signals.get(link['sink'])
            if light:
                totals['signals'] += 1
            side = pocket(after['code'])
            back = (
                abs(angle) > 2.5
                or pocket(link['code'])
                or (after['code'] == link['code'] and after['sign'] != link['sign'])
            )
            kind = (
                'разворот' if back else 'направо' if angle < -0.79 else 'налево' if angle > 0.79 else None
            )
            if side or (kind == 'налево' and not light and street(link['code']) == street(after['code'])):
                kind = None
            # Avtozavodsky ends at Chulman, so a left turn there is the only way south.
            assert not (light and light != 'AC' and kind == 'налево'), (
                route['id'],
                link['code'],
                after['code'],
            )
            goal = street(after['code'])
            exits = 0
            if ring(link['code']):
                kind = None
            elif ring(after['code']):
                kind = 'кольцо'
                for m in range(k + 1, len(nodes) - 1):
                    onward = net.next[net.links[nodes[m]]['sink']]
                    exits += any(not ring(net.links[t]['code']) for t in onward)
                    if not ring(net.links[nodes[m + 1]]['code']):
                        goal = street(net.links[nodes[m + 1]]['code'])
                        break
            elif kind is None and not side and not light and goal and goal != street(link['code']):
                kind = 'съезд'
            if kind:
                totals[kind] += 1
                steps.append(
                    dict(
                        do=kind,
                        signal=bool(light),
                        source=street(link['code']),
                        target=goal,
                        **({'exit': exits} if exits else {}),
                        code=[link['code'], after['code']],
                        at=round(totals['metres']),
                        point=[round(v, 1) for v in link['pts'][-1][:2]],
                    )
                )
        closed = nodes[0] == nodes[-1]
        length = net.links[nodes[0]]['length']
        totals['metres'] -= length if closed else 0
        result.append(
            dict(
                id=route['id'],
                title=route['title'],
                metres=round(totals['metres']),
                signals=totals['signals'],
                right=totals['направо'],
                left=totals['налево'],
                uturns=totals['разворот'],
                rings=totals['кольцо'],
                closed=closed,
                steps=steps,
                line=[list(p) for p in LineString(line).simplify(0.6).coords],
            )
        )
        print(
            route['id'],
            {k: v for k, v in result[-1].items() if k not in ('steps', 'line', 'title')},
            ' → '.join(f'{s["do"]} {s["target"] or s["code"][1]}' for s in steps),
        )
    assert all(r['left'] <= 1 and r['closed'] and r['metres'] > 7000 for r in result), [
        (r['id'], r['left'], r['closed'], r['metres']) for r in result
    ]
    return result


if __name__ == '__main__':
    import traffic

    scene = json.loads(Path('work/built.json').read_text('utf8'))
    pair, meta = traffic.assemble(scene)
    solve(scene, pair, meta)
