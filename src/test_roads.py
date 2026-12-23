from streetscape import *
import artmesh
from network import validate
import check_surface, qa, traffic

s = layout()
a = artmesh.Surfaces()
index = RoadIndex()
paint(a, s, index)
equipment(a, s, index)
print('signs', s['signs'], 'labels', a.counts.most_common(24))
Path('work/test-roads.json').write_text(json.dumps(s, ensure_ascii=False), 'utf8')
pair, meta = traffic.assemble(s)
print('objects', len(boxes), 'curves', len(roads), len(s['nodes']))
print(check_surface.check(s, 0.55))
print(qa.sweep(s, pair, meta))
import pedestrian_test

print(pedestrian_test.check(s, pair, meta))
