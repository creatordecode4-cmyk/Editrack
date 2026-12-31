"""India outline and states for the map screen, from Natural Earth's "India point of view" files (public domain).
usage: python build_india_map.py <dir with the two unzipped folders> <out.json>   (needs shapely, pyshp)
The outline is the India-view country polygon. Parts of it that Natural Earth files under other countries go to the state or union territory India places them in."""
import json, sys, math, warnings
import shapefile
from shapely import coverage_simplify
from shapely.geometry import shape
from shapely.ops import unary_union
warnings.filterwarnings('ignore'); D, OUT = sys.argv[1:3]
def read(n): return shapefile.Reader(f'{D}/{n}/{n}.shp', encoding='utf8').iterShapeRecords()
india = next(shape(s.shape.__geo_interface__) for s in read('ne_10m_admin_0_countries_ind') if s.record['ADMIN'] == 'India').buffer(0)
st, other = {}, []
for s in read('ne_10m_admin_1_states_provinces'):
    a, n = s.record['admin'], s.record['name']; g = shape(s.shape.__geo_interface__).buffer(0)
    if a == 'India': st[n] = g
    elif g.intersects(india):
        p = g.intersection(india)
        if p.area > 1e-4: other.append((n, p))
PUT = {'Northern Areas': 'Ladakh', 'Azad Kashmir': 'Jammu and Kashmir', 'Kashmir': 'Ladakh'}
for n, p in other:
    if n in PUT: st[PUT[n]] = st[PUT[n]].union(p); continue
    for q in getattr(p, 'geoms', [p]):   # border strips: the state they touch most
        k = max(st, key=lambda s: st[s].buffer(.02).intersection(q).area); st[k] = st[k].union(q)
left = india.difference(unary_union(list(st.values())).buffer(1e-6))
for q in getattr(left, 'geoms', [left]):
    if q.area > 1e-5: k = max(st, key=lambda s: st[s].buffer(.02).intersection(q).area); st[k] = st[k].union(q)
names = sorted(st); geo = [st[n].intersection(india).buffer(0) for n in names]; simp = coverage_simplify(geo, .035)
K = math.cos(math.radians(22.5)); X0, Y1, S = 67.8, 37.4, 20
pt = lambda x, y: (round((x - X0) * K * S, 1), round((Y1 - y) * S, 1))
def path(g):
    d = ''
    for p in getattr(g, 'geoms', [g]):
        if p.geom_type != 'Polygon' or p.area < .0008: continue
        for r in [p.exterior, *[i for i in p.interiors if abs(i.envelope.area) > .02]]:
            c = [pt(*q[:2]) for q in r.coords]; o = [c[0]] + [b for a, b in zip(c, c[1:]) if a != b]
            d += 'M' + 'L'.join(f'{x:g} {y:g}' for x, y in o[:-1]) + 'Z'
    return d
states = [{'n': n, 'd': path(g), 'c': pt(*max(getattr(g, 'geoms', [g]), key=lambda q: q.area).representative_point().coords[0])} for n, g in zip(names, simp)]
out = {'k': K, 'x0': X0, 'y1': Y1, 's': S, 'w': round((97.7 - X0) * K * S), 'h': round((Y1 - 6.4) * S), 'outline': path(unary_union(simp)), 'states': states}
json.dump(out, open(OUT, 'w'), separators=(',', ':'), ensure_ascii=False)
chk = {'Gilgit': (74.31, 35.92), 'Muzaffarabad': (73.47, 34.37), 'Aksai Chin': (79.2, 35.1), 'Siachen': (77.1, 35.4), 'Tawang': (91.87, 27.59), 'Port Blair': (92.73, 11.62), 'Kavaratti*': (72.64, 10.57)}
from shapely.geometry import Point
for n, (x, y) in chk.items(): print(n, [m for m, g in zip(names, simp) if g.buffer(.05).contains(Point(x, y))])
print(len(names), 'states/UTs', len(json.dumps(out)) // 1024, 'KB, covered', round(unary_union(simp).area / india.area, 4))
