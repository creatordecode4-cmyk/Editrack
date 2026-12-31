"""Geometry of the silica mine: open pit with three benches, excavator, tipper, crusher line, sand washer, sample shed, site office.
Coordinates are three.js style (x east, y up, z south), yard floor at y = 0. The place is real (Shankargarh, UP); this layout is an assumption."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Matrix, Vector
import lab_model as LM
from lab_model import B, Kit
random.seed(11)
NEW = {'cat': ((205, 150, 48), .5, 0), 'catd': ((160, 112, 40), .58, 0), 'tata': ((168, 84, 50), .5, 0), 'tyre': ((30, 30, 31), .92, 0), 'track': ((74, 68, 62), .6, 1), 'glassd': ((26, 36, 42), .06, 0), 'cabin': ((84, 112, 128), .55, 0), 'brick': ((158, 62, 48), .7, 0), 'chalk': ((206, 202, 190), .8, 0), 'sheet': ((132, 158, 170), .4, 1),
 'rust': ((122, 74, 48), .8, 0), 'silica': ((226, 214, 188), .95, 0), 'pwhite': ((228, 228, 222), .4, 0), 'lampw': ((250, 246, 232), .3, 0), 'tail': ((150, 24, 22), .25, 0), 'water': ((150, 160, 150), .05, 0), 'pipe': ((40, 92, 150), .45, 0)}
for n, v in NEW.items(): LM.PAL[n] = v; LM.PI[n] = len(LM.PI)
MOVE = {}   # layer -> (parent, pivot position in the parent's frame)
class K(Kit):
    def _fin(s, b, mat, lay, bev, seg=2, sub=.35):
        if bev: bmesh.ops.bevel(b, geom=[e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .6], offset=bev, segments=seg, profile=.6, affect='EDGES', clamp_overlap=True)
        if sub and lay not in ('gfx',):
            for _ in range(3):
                L = [e for e in b.edges if e.calc_length() > .95]
                if not L: break
                bmesh.ops.subdivide_edges(b, edges=L, cuts=1, use_grid_fill=True)
        for f in b.faces: f.smooth = True
        s.add(b, mat, lay)
    def prism(s, poly, z0, z1, mat, lay='V', bev=.02, seg=2):
        """side profile (x, y) pulled along z"""
        b = bmesh.new(); a = [b.verts.new((x, y, z0)) for x, y in poly]; c = [b.verts.new((x, y, z1)) for x, y in poly]; n = len(poly); b.faces.new(a[::-1]); b.faces.new(c)
        for i in range(n): b.faces.new((a[i], a[(i + 1) % n], c[(i + 1) % n], c[i]))
        bmesh.ops.recalc_face_normals(b, faces=b.faces); s._fin(b, mat, lay, bev, seg)
    def bar(s, p, q, w, h, mat, lay='V', bev=.006):
        """rectangular beam between two points"""
        p, q = Vector(p), Vector(q); d = q - p; b = bmesh.new(); bmesh.ops.create_cube(b, size=1); R = d.to_track_quat('X', 'Y').to_matrix().to_4x4()
        bmesh.ops.transform(b, matrix=Matrix.Translation((p + q) / 2) @ R @ Matrix.Diagonal((d.length, h, w, 1)), verts=b.verts); s._fin(b, mat, lay, bev, 1)
    def tyre(s, x, y, z, r, w, lay='V', hub='mgrey'):
        for a, c in (((x, y, z - w / 2), (x, y, z + w / 2)),): s.cyl(a, c, r, 'tyre', 26, .05, lay=lay)
        for sg in (-1, 1): s.cyl((x, y, z + sg * w * .40), (x, y, z + sg * (w / 2 + .012)), r * .56, hub, 18, .01, lay=lay); s.cyl((x, y, z + sg * w * .4), (x, y, z + sg * (w / 2 + .05)), r * .2, 'dgrey', 10, .006, lay=lay)
        for i in range(22):   # tread blocks
            t = 2 * math.pi * i / 22; c, q = math.cos(t), math.sin(t); s.bar((x + c * r * .985, y + q * r * .985, z - w * .47), (x + c * r * .985, y + q * r * .985, z + w * .47), .03 * r / .5, .05 * r / .5, 'tyre', lay, 0)
def corrugated(k, x0, x1, y0, y1, z, mat, lay='V', amp=.02, step=.14, face=1):
    b = bmesh.new(); n = max(2, round((x1 - x0) / step)); P = []
    for i in range(n * 4 + 1):
        u = i / (n * 4); a = amp if (i % 4) in (1, 2) else 0; P.append((x0 + (x1 - x0) * u, z + a * face))
    lo = [b.verts.new((x, y0, q)) for x, q in P]; hi = [b.verts.new((x, y1, q)) for x, q in P]
    for i in range(len(P) - 1): b.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i]) if face > 0 else (lo[i + 1], lo[i], hi[i], hi[i + 1]))
    for f in b.faces: f.smooth = False
    k.add(b, mat, lay)
def excavator(k):
    # undercarriage; arm points to +x at rest
    L = 'exc_base'
    for sg in (-1, 1):
        z = sg * 1.2; k.prism([(-1.75, .02), (1.75, .02), (2.12, .28), (2.12, .56), (1.8, .84), (-1.8, .84), (-2.12, .56), (-2.12, .28)], z - .22, z + .22, 'dgrey', L, .03); path = [(-1.75, 0), (1.75, 0), (2.17, .27), (2.17, .60), (1.82, .89), (-1.82, .89), (-2.17, .60), (-2.17, .27)]
        for i in range(len(path)):
            a, b = Vector(path[i]), Vector(path[(i + 1) % len(path)]); n = max(1, round((b - a).length / .19))
            for j in range(n):
                c = a.lerp(b, (j + .5) / n); d = (b - a).normalized(); k.bar((c.x - d.x * .08, c.y - d.y * .08 + .02, z), (c.x + d.x * .08, c.y + d.y * .08 + .02, z), .6, .035, 'track', L, 0)
                k.bar((c.x - d.x * .012 + d.y * .03, c.y - d.y * .012 + .02 - d.x * .03, z), (c.x + d.x * .012 + d.y * .03, c.y + d.y * .012 + .02 - d.x * .03, z), .58, .05, 'track', L, 0)
        for x in (-1.2, -.6, 0, .6, 1.2): k.cyl((x, .2, z - .24), (x, .2, z + .24), .13, 'black', 14, .01, lay=L)
        for x in (-1.75, 1.75): k.cyl((x, .44, z - .25), (x, .44, z + .25), .3, 'catd', 18, .02, lay=L)
    k.box(0, .45, 0, 1.7, .36, 2.0, 'dgrey', .04, L); k.cyl((0, .8, 0), (0, 1.0, 0), .62, 'dgrey', 28, .01, lay=L)
    H = 'exc_house'; MOVE[H] = ('exc_base', (0, 1.0, 0))
    k.prism([(-2.75, .12), (-2.55, 0), (1.25, 0), (1.25, .16), (-.1, .22), (-.1, 1.02), (-2.5, 1.10), (-2.8, .85)], -1.28, 1.28, 'cat', H, .05); k.prism([(-2.86, .05), (-2.2, .02), (-2.2, .98), (-2.7, 1.0), (-2.92, .7)], -1.3, 1.3, 'catd', H, .09)
    k.box(-1.1, 1.05, .55, 1.5, .10, 1.2, 'dgrey', .02, H); k.cyl((-1.7, 1.1, -.7), (-1.7, 1.62, -.7), .07, 'dsteel', 14, .004, lay=H); k.box(.62, .16, .85, 1.1, .5, .75, 'cat', .05, H)
    for i in range(7): k.box(-1.0, .42 + i * .07, 1.285, .9, .025, .02, 'black', 0, H)
    for sg in (-1, 1): [k.box(x, .16, sg * 1.29, .015, .82, .012, 'dgrey', 0, H) for x in (-.3, -1.6, -2.25)]; k.box(-1.2, .09, sg * 1.3, 2.3, .06, .02, 'dgrey', .005, H)
    k.box(-2.86, .35, 0, .04, .35, 1.5, 'black', .01, H); [k.box(-2.89, .4 + i * .07, 0, .02, .02, 1.4, 'mgrey', 0, H) for i in range(4)]
    for sg in (-1, 1): k.quad((-1.75, .62, sg * 1.312), (.5 * sg, 0, 0), (0, .15, 0), LM.GF['dig'], 'exc_gfx')
    # cab
    x0, x1, z0, z1 = -.05, 1.62, -1.27, -.30; k.prism([(x0, .15), (x1 - .08, .15), (x1, .7), (x1 - .22, 1.95), (x0, 1.95)], z0, z1, 'cat', H, .05)
    k.prism([(x1 - .02, .55), (x1 + .012, .74), (x1 - .20, 1.84), (x1 - .235, 1.84)], z0 + .08, z1 - .08, 'glassd', H, 0); k.prism([(.12, .82), (1.42, .82), (1.28, 1.80), (.12, 1.80)], z0 - .012, z0 + .02, 'glassd', H, 0); k.prism([(.12, .82), (1.42, .82), (1.28, 1.80), (.12, 1.80)], z1 - .02, z1 + .012, 'glassd', H, 0); k.box(.8, .3, z0 - .012, .02, 1.5, .03, 'black', 0, H)
    k.box(.7, 1.96, -.78, 1.5, .05, 1.0, 'catd', .02, H); k.box(1.32, 2.0, -1.05, .10, .10, .16, 'lampw', .02, H); k.box(1.32, 2.0, -.5, .10, .10, .16, 'lampw', .02, H); k.cyl((.2, 2.0, -.78), (.2, 2.14, -.78), .06, 'orange', 14, .01, lay=H)
    k.tube([(-.3, .3, 1.22), (-.3, 1.5, 1.22), (1.1, 1.5, 1.22), (1.1, .6, 1.22)], .018, 'black', 8, H); k.tube([(-2.4, 1.05, 1.2), (-2.4, 1.6, 1.2), (-.4, 1.6, 1.2), (-.4, 1.05, 1.2)], .018, 'black', 8, H)
    # boom, stick, bucket: each around its own pin
    O = 'exc_boom'; MOVE[O] = (H, (.55, .72, .15)); k.prism([(-.2, -.18), (.16, -.24), (1.55, 1.15), (2.6, 1.72), (5.15, 1.80), (5.32, 2.02), (5.12, 2.22), (2.55, 2.42), (1.45, 1.98), (-.22, .2)], -.24, .24, 'cat', O, .035)
    k.cyl((0, 0, -.36), (0, 0, .36), .12, 'dsteel', 16, .01, lay=O); k.cyl((5.18, 2.02, -.34), (5.18, 2.02, .34), .11, 'dsteel', 16, .01, lay=O); k.box(2.3, 2.42, 0, .3, .22, .2, 'catd', .02, O); k.cyl((1.75, 1.6, -.36), (1.75, 1.6, .36), .08, 'dsteel', 14, .008, lay=O); k.quad((3.7, 2.02, .247), (.75, .03, 0), (0, .13, 0), LM.GF['dig'], 'boom_gfx'); k.quad((3.7, 2.02, -.247), (-.75, -.03, 0), (0, .13, 0), LM.GF['dig'], 'boom_gfx')
    k.tube([(.2, .5, .28), (1.5, 1.7, .28), (2.6, 2.1, .28), (4.9, 2.05, .28)], .022, 'black', 8, O); k.tube([(.2, .5, -.28), (1.5, 1.7, -.28), (2.6, 2.1, -.28), (4.9, 2.05, -.28)], .022, 'black', 8, O)
    S = 'exc_stick'; MOVE[S] = (O, (5.18, 2.02, 0)); k.prism([(-.95, .50), (-.62, .72), (.18, .22), (.42, -.4), (.40, -2.75), (.18, -2.82), (-.06, -2.6), (-.24, -.35)], -.19, .19, 'cat', S, .03); k.cyl((-.82, .56, -.26), (-.82, .56, .26), .08, 'dsteel', 14, .008, lay=S); k.cyl((.2, -2.68, -.42), (.2, -2.68, .42), .08, 'dsteel', 14, .008, lay=S)
    k.bar((.42, -2.05, -.26), (.70, -2.62, -.26), .05, .10, 'dsteel', S); k.bar((.42, -2.05, .26), (.70, -2.62, .26), .05, .10, 'dsteel', S); k.cyl((.42, -2.05, -.3), (.42, -2.05, .3), .05, 'dsteel', 12, .006, lay=S); k.box(.50, -.75, 0, .16, .3, .2, 'catd', .02, S)
    U = 'exc_bucket'; MOVE[U] = (S, (.2, -2.68, 0)); P = [(-.12, .10), (.62, .16), (.86, -.18), (.80, -.62), (.45, -.98), (-.10, -1.10), (-.62, -1.02)]
    for a, b in zip(P[1:], P[2:]): k.bar((a[0], a[1], 0), (b[0], b[1], 0), 1.12, .045, 'track', U, 0)
    for sg in (-1, 1): k.prism(P + [(-.42, -.45)], sg * .56 - .025, sg * .56 + .025, 'track', U, .008)
    for i in range(5): k.prism([(-.60, -1.07), (-.60, -.97), (-.86, -1.0)], -.5 + i * .25 - .05, -.5 + i * .25 + .05, 'steel', U, .006)
    for sg in (-1, 1): k.prism([(-.14, -.14), (.5, .1), (.60, .3), (-.02, .16)], sg * .27 - .03, sg * .27 + .03, 'catd', U, .01)
def tipper(k, L='truck'):
    # 10-wheel tipper, front to +x, origin on the ground in the middle
    k.box(-.2, .82, 0, 7.6, .26, .9, 'dgrey', .02, L); k.box(3.55, .55, 0, .3, .5, 2.4, 'dgrey', .05, L); k.prism([(1.95, .85), (3.62, .85), (3.70, 1.6), (3.55, 2.95), (3.2, 3.05), (1.95, 3.05)], -1.2, 1.2, 'tata', L, .07)
    k.prism([(3.665, 1.72), (3.705, 1.72), (3.575, 2.80), (3.535, 2.80)], -1.06, 1.06, 'glassd', L, 0); k.box(3.72, 1.0, 0, .03, .52, 1.9, 'black', .01, L)
    for i in range(4): k.box(3.735, 1.06 + i * .11, 0, .03, .04, 1.7, 'mgrey', .005, L)
    for sg in (-1, 1):
        k.prism([(2.35, 1.72), (3.40, 1.72), (3.30, 2.72), (2.35, 2.72)], sg * 1.205 - .012, sg * 1.205 + .012, 'glassd', L, 0); k.box(3.45, 1.75, sg * 1.42, .08, .62, .22, 'black', .03, L); k.bar((3.4, 2.4, sg * 1.2), (3.45, 2.3, sg * 1.42), .03, .03, 'black', L); k.box(2.0, .35, sg * 1.05, .5, .06, .35, 'dgrey', .01, L); k.box(-3.98, .9, sg * .9, .04, .16, .3, 'tail', .01, L)
    k.prism([(3.50, 2.86), (3.86, 2.78), (3.86, 2.84), (3.50, 2.96)], -1.16, 1.16, 'dgrey', L, .01); k.box(3.74, .60, 0, .02, .13, .52, 'chalk', .004, L); k.box(3.735, 1.56, 0, .03, .09, 1.5, 'chalk', .01, L); k.box(3.66, 1.72, 0, .045, 1.1, .05, 'dgrey', .006, L, rot=('Z', 6.9))
    for sg in (-1, 1):
        k.bar((3.72, 1.74, sg * .75), (3.66, 2.2, sg * .35), .02, .02, 'black', L); k.cyl((3.70, .82, sg * .92), (3.76, .82, sg * .92), .12, 'dgrey', 18, .01, lay=L); k.cyl((3.74, .82, sg * .92), (3.775, .82, sg * .92), .10, 'lampw', 18, .01, lay=L); k.box(3.74, .78, sg * 1.1, .04, .1, .1, 'orange', .01, L)
        for x in (2.22, 3.46): k.box(x, 1.0, sg * 1.205, .015, 1.8, .012, 'dgrey', 0, L)
        k.box(2.36, 1.55, sg * 1.225, .2, .04, .03, 'dgrey', .01, L); k.box(2.84, .98, sg * 1.21, 1.1, .05, .02, 'dgrey', .01, L); k.box(-3.86, .35, sg * .92, .02, .6, .6, 'black', .004, L); k.box(-1.0, .55, sg * 1.16, 1.5, .5, .03, 'mgrey', .02, L); k.box(2.75, 1.02, sg * 1.13, 1.35, .10, .22, 'black', .03, L)
    k.box(-.35, 1.02, 0, 7.3, .1, 1.0, 'dgrey', .01, L); k.cyl((1.05, .95, .78), (.1, .95, .78), .3, 'brushed', 20, .03, lay=L); k.box(.6, .62, -.85, 1.0, .55, .5, 'dgrey', .03, L); k.cyl((1.72, .9, -1.0), (1.72, 3.1, -1.0), .06, 'dsteel', 14, .004, lay=L)
    # body
    y = 1.22; T = [(-4.05, y + .12), (1.62, y), (1.62, y + 1.38), (-4.2, y + 1.38)]
    for sg in (-1, 1):
        k.prism(T, sg * 1.21 - .03, sg * 1.21 + .03, 'tata', L, .01); k.box(-1.25, y + 1.36, sg * 1.23, 5.85, .10, .12, 'tata', .015, L)
        for i in range(8): k.box(-3.75 + i * .72, y + .08, sg * 1.27, .09, 1.3, .07, 'tata', .01, L)
    k.box(-1.2, y - .02, 0, 5.7, .08, 2.4, 'tata', .01, L); k.box(1.6, y, 0, .06, 1.75, 2.42, 'tata', .02, L); k.box(2.1, y + 1.72, 0, 1.0, .05, 2.42, 'tata', .015, L); k.prism([(-4.08, y + .12), (-4.02, y + .12), (-4.18, y + 1.3), (-4.24, y + 1.3)], -1.2, 1.2, 'tata', L, .01)
    for sg in (-1, 1): k.box(-2.7, .98, sg * 1.02, 2.6, .05, .5, 'dgrey', .01, L)
    b = bmesh.new(); N, Mm = 22, 10; V = [[b.verts.new((-3.95 + 5.45 * i / N, y + .85 + .62 * math.sin(math.pi * min(1, i / N * 1.02)) ** .7 * math.sin(math.pi * (.08 + .84 * j / Mm)) + random.uniform(-.035, .035), -1.16 + 2.32 * j / Mm)) for j in range(Mm + 1)] for i in range(N + 1)]
    for i in range(N):
        for j in range(Mm): b.faces.new((V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j]))
    for f in b.faces: f.smooth = True
    k.add(b, 'silica', 'load')
WHEELS = {'truck': [(2.75, .52, 1.0, .52, .30), (2.75, .52, -1.0, .52, .30), (-1.95, .52, .92, .52, .52), (-1.95, .52, -.92, .52, .52), (-3.25, .52, .92, .52, .52), (-3.25, .52, -.92, .52, .52)], 'jeep': [(1.42, .37, .74, .37, .24), (1.42, .37, -.74, .37, .24), (-1.32, .37, .74, .37, .24), (-1.32, .37, -.74, .37, .24)]}
def jeep(k, L='jeep'):
    # plain double-cab pickup, front to +x
    k.prism([(-2.35, .42), (2.25, .42), (2.32, .62), (2.28, .98), (1.0, 1.10), (-2.35, 1.10)], -.84, .84, 'pwhite', L, .05); k.prism([(-.92, 1.08), (1.02, 1.08), (.52, 1.74), (.3, 1.80), (-.78, 1.80), (-.92, 1.70)], -.76, .76, 'pwhite', L, .05)
    k.prism([(.985, 1.12), (1.03, 1.12), (.55, 1.72), (.505, 1.72)], -.68, .68, 'glassd', L, 0); k.prism([(-.95, 1.2), (-.915, 1.2), (-.915, 1.66), (-.95, 1.66)], -.62, .62, 'glassd', L, 0)
    for sg in (-1, 1):
        k.prism([(.02, 1.14), (.88, 1.14), (.46, 1.68), (.02, 1.70)], sg * .765 - .012, sg * .765 + .012, 'glassd', L, 0); k.prism([(-.82, 1.14), (-.06, 1.14), (-.06, 1.70), (-.74, 1.70)], sg * .765 - .012, sg * .765 + .012, 'glassd', L, 0); k.box(2.29, .74, sg * .62, .05, .16, .3, 'lampw', .02, L); k.box(-2.36, .78, sg * .74, .03, .22, .12, 'tail', .01, L); k.box(.93, 1.12, sg * .94, .1, .14, .16, 'black', .03, L); k.box(0, .30, sg * .84, 1.9, .05, .16, 'dgrey', .015, L)
        for x in (1.42, -1.32): k.cyl((x, .40, sg * .70), (x, .40, sg * .852), .45, 'black', 22, .004, lay=L)
        for x in (-.03, .98, -.95): k.box(x, .55, sg * .845, .012, .52, .012, 'dgrey', 0, L)
        for x in (.12, -.80): k.box(x, .92, sg * .855, .16, .03, .03, 'black', .008, L)
    k.box(2.33, .42, 0, .12, .22, 1.7, 'dgrey', .03, L); k.box(-2.4, .42, 0, .10, .18, 1.6, 'dgrey', .03, L); k.box(2.30, .72, 0, .04, .2, .9, 'black', .01, L); k.box(-1.65, 1.09, 0, 1.28, .03, 1.42, 'black', .005, L)
def frame(k, x0, x1, z0, z1, h, mat='catd', w=.12, lay='V'):
    for x in (x0, x1):
        for z in (z0, z1): k.box(x, 0, z, w, h, w, mat, .008, lay); k.box(x, 0, z, w * 2.4, .03, w * 2.4, 'concrete', .004, lay)
    for z in (z0, z1): k.box((x0 + x1) / 2, h - w, z, x1 - x0, w, w, mat, .008, lay); k.bar((x0, .15, z), (x1, h - .2, z), w * .5, w * .5, mat, lay)
    for x in (x0, x1): k.box(x, h - w, (z0 + z1) / 2, w, w, z1 - z0, mat, .008, lay)
def stand(k, x, z, rot, rect, h=1.02):
    """control desk: person stands on the local -z side and looks to +z"""
    k.at(x, z, rot); k.box(0, 0, .06, .5, .04, .4, 'dgrey', .01); k.box(0, .04, .08, .20, h - .2, .16, 'mgrey', .02); k.prism([(-.32, 0), (.32, 0), (.32, .1), (-.32, .1)], 0, .001, 'mgrey', 'V', 0) if 0 else None
    k.box(0, h - .16, .04, .74, .13, .42, 'cat', .025, rot=('X', -12)); k.box(0, h - .035, .03, .66, .012, .34, 'dgrey', .003, rot=('X', -12))
    for sg in (-1, 1): k.cyl((sg * .22, h - .03, -.02), (sg * .22, h + .07, -.03), .014, 'black', 10); k.lathe(sg * .22, h + .06, -.03, [(0, 0), (.026, .01), (.03, .03), (.02, .05), (0, .055)], 'black', 14)
    for i, c in enumerate(('green', 'yellow', 'red')): k.cyl((-.09 + i * .09, h - .03, -.05), (-.09 + i * .09, h - .004, -.055), .022, c, 14)
    k.box(0, h - .03, .22, .52, .34, .05, 'dgrey', .012); k.quad((0, h + .15, .193), (-.24, 0, 0), (0, .145, 0), rect, 'gfx'); k.at(0, 0)
def crusher(k):
    # feed hopper -> jaw box -> long belt to the heap. Runs along +x at z = -7
    k.at(0, 0); z = -6.9; frame(k, 5.1, 7.5, z - 1.05, z + 1.05, 2.0); b = bmesh.new(); lo, hi = (5.55, 7.05, z - .45, z + .45, 2.0), (4.7, 7.9, z - 1.5, z + 1.5, 3.35)
    def ring(q): return [b.verts.new(p) for p in ((q[0], q[4], q[2]), (q[1], q[4], q[2]), (q[1], q[4], q[3]), (q[0], q[4], q[3]))]
    a, c = ring(lo), ring(hi); a2, c2 = ring((lo[0] + .05, lo[1] - .05, lo[2] + .05, lo[3] - .05, 2.0)), ring((hi[0] + .06, hi[1] - .06, hi[2] + .06, hi[3] - .06, 3.35))
    for i in range(4): j = (i + 1) % 4; b.faces.new((a[i], c[i], c[j], a[j])); b.faces.new((a2[j], c2[j], c2[i], a2[i])); b.faces.new((c[i], c2[i], c2[j], c[j]))
    k._fin(b, 'cat', 'V', 0)
    for i in range(5):
        t = i / 4; k.bar((4.7 + .85 * 0 + t * 3.2, 3.30, z - 1.53), (5.55 + t * 1.5, 2.05, z - .47), .06, .08, 'catd'); k.bar((4.7 + t * 3.2, 3.30, z + 1.53), (5.55 + t * 1.5, 2.05, z + .47), .06, .08, 'catd')
    k.box(6.3, 1.62, z, 2.6, .28, 1.0, 'mgrey', .03); k.prism([(7.5, .55), (9.35, .55), (9.35, 1.5), (8.9, 2.25), (7.7, 2.25), (7.35, 1.8)], z - .75, z + .75, 'cat', 'V', .05); k.box(8.4, 0, z, 1.9, .55, 1.3, 'concrete', .02); k.box(8.4, 2.25, z, .8, .12, .9, 'dgrey', .02)
    for i in range(6): k.box(7.75 + i * .28, .7, z + .765, .05, 1.1, .05, 'catd', .008)
    k.box(9.0, 0, z - 1.35, .7, .7, .6, 'cabin', .04); k.cyl((9.0, .95, z - 1.6), (9.0, .95, z - 1.1), .22, 'dgrey', 20, .02)
    for sg in (-1, 1): k.cyl((8.75, 1.45, z + sg * .78), (8.75, 1.45, z + sg * .86), .16, 'dsteel', 16)
    MOVE['fly'] = ('', (8.75, 1.45, z + .95)); k.cyl((0, 0, -.07), (0, 0, .07), .56, 'dgrey', 32, .012, lay='fly'); k.cyl((0, 0, -.09), (0, 0, .10), .15, 'steel', 18, .01, lay='fly')
    for i in range(5): t = i * 2 * math.pi / 5; k.bar((math.cos(t) * .14, math.sin(t) * .14, .075), (math.cos(t) * .5, math.sin(t) * .5, .075), .03, .09, 'mgrey', 'fly')
    # belt with truss
    p, q = Vector((9.2, .75, z)), Vector((15.2, 3.75, z + 1.7)); conveyor(k, p, q, .72)
    # handrail and steps on the south side of the hopper
    k.box(6.3, 1.95, z + 2.0, 2.9, .05, .75, 'dsteel', .006)
    for x in (4.95, 6.3, 7.65): k.tube([(x, 1.98, z + 2.34), (x, 3.0, z + 2.34)], .022, 'yellow', 8); k.box(x, 0, z + 2.3, .07, 1.95, .07, 'catd', .005)
    for y in (2.5, 3.0): k.tube([(4.95, y, z + 2.34), (7.65, y, z + 2.34)], .022, 'yellow', 8, smooth=0)
    for i in range(8): k.box(4.1 - .0 + i * .1 - .1, .22 + i * .22, z + 2.0, .2, .03, .7, 'dsteel', .004)
    k.bar((3.75, .1, z + 1.66), (4.85, 1.95, z + 1.66), .05, .14, 'catd'); k.bar((3.75, .1, z + 2.34), (4.85, 1.95, z + 2.34), .05, .14, 'catd')
def conveyor(k, p, q, w):
    d = (q - p).normalized(); s = Vector((-d.z, 0, d.x)).normalized(); up = s.cross(d) * -1; up = up if up.y > 0 else -up; L = (q - p).length; n = round(L / .75)
    for sg in (-1, 1):
        o = s * (w / 2 + .1) * sg; k.bar(p + o, q + o, .07, .14, 'cat'); k.bar(p + o - up * .5, q + o - up * .5, .05, .07, 'cat')
        for i in range(n): a, b = p + d * (L * i / n) + o, p + d * (L * (i + 1) / n) + o; k.bar(a - up * .5, b, .03, .04, 'cat'); k.bar(a, a - up * .5, .03, .04, 'cat')
    for i in range(n + 1): c = p + d * (L * i / n) + up * .03; k.cyl(c - s * w / 2, c + s * w / 2, .045, 'dsteel', 10, 0)
    for c in (p, q): k.cyl(c - s * (w / 2 + .05), c + s * (w / 2 + .05), .16, 'dgrey', 18, .006)
    for t in (.42, .86):
        c = p + d * (L * t) - up * .5
        for sg in (-1, 1): f = c + s * (w / 2 + .1) * sg; g = Vector((f.x + s.x * .35 * sg, 0, f.z + s.z * .35 * sg)); k.bar(f, g, .09, .09, 'catd'); k.box(g.x, 0, g.z, .3, .04, .3, 'concrete', .005)
        a = c + s * (w / 2 + .3) * 1; b = c - s * (w / 2 + .3); a.y = b.y = c.y * .45; k.bar(a, b, .06, .06, 'catd')
    # sand on the belt: uv runs along the belt so the picture can scroll
    b = bmesh.new(); lu = b.loops.layers.uv.new('UVMap'); N = 24; rows = []
    for i in range(N + 1):
        c = p + d * (L * i / N) + up * .10; rows.append([(b.verts.new(c + s * (w * .5 * v) + up * h), i / N * L, v) for v, h in ((-.98, .05), (-.5, .03), (-.2, .10), (.2, .10), (.5, .03), (.98, .05))])
    for a, c in zip(rows, rows[1:]):
        for j in range(5):
            f = b.faces.new((a[j][0], a[j + 1][0], c[j + 1][0], c[j][0])); f.smooth = True
            for lo, t in zip(f.loops, (a[j], a[j + 1], c[j + 1], c[j])): lo[lu].uv = (t[2] * .36, t[1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces); k.add(b, '', 'belt')
def washer(k):
    # spiral sand washer: long tilted trough, turning spiral, water, sand leaves at the high end. Runs along x at z = 5.4
    k.at(0, 0); z = 5.6; p, q = Vector((13.6, .75, z)), Vector((7.9, 1.75, z)); d = (q - p).normalized(); L = (q - p).length; ang = math.atan2(q.y - p.y, abs(q.x - p.x)); b = bmesh.new(); N = 10; up = Vector((d.y, -d.x, 0)); up = up if up.y > 0 else -up; S = Vector((0, 0, 1)); R = .62; prof = [(-R - .12, .75), (-R, .75), (-R, 0)] + [(-R * math.cos(t), -R * math.sin(t)) for t in [math.pi * i / 10 for i in range(1, 10)]] + [(R, 0), (R, .75), (R + .12, .75)]
    rows = [[b.verts.new(p + d * (L * i / N) + S * a + up * c) for a, c in prof] for i in range(N + 1)]; out = [[b.verts.new(p + d * (L * i / N) + S * a * 1.05 + up * (c - .04)) for a, c in prof] for i in range(N + 1)]
    for a, c in zip(rows, rows[1:]):
        for j in range(len(prof) - 1): b.faces.new((a[j], a[j + 1], c[j + 1], c[j]))
    for a, c in zip(out, out[1:]):
        for j in range(len(prof) - 1): b.faces.new((c[j], c[j + 1], a[j + 1], a[j]))
    k._fin(b, 'cabin', 'V', 0)
    for t, y1 in ((0, 1.0), (1, .8)): c = p + d * L * t; b = bmesh.new(); f = b.faces.new([b.verts.new(c + S * a + up * e) for a, e in prof[1:-1]]); g = bmesh.ops.extrude_face_region(b, geom=[f]); bmesh.ops.translate(b, verts=[v for v in g['geom'] if isinstance(v, bmesh.types.BMVert)], vec=d * (.05 if t else -.05)); bmesh.ops.recalc_face_normals(b, faces=b.faces); k._fin(b, 'cabin', 'V', 0)
    for i in range(6): c = p + d * (L * (i + .5) / 6); [k.bar(c + S * sg * (R + .1) + up * .7, c + S * sg * (R * .75) - up * .55, .05, .07, 'cabin') for sg in (-1, 1)]
    for t in (.08, .5, .93):
        c = p + d * (L * t) - up * .55
        for sg in (-1, 1): k.bar((c.x, c.y + .1, z + sg * .5), (c.x, 0, z + sg * .8), .10, .10, 'dgrey'); k.box(c.x, 0, z + sg * .8, .32, .05, .32, 'concrete', .005)
        k.bar((c.x, c.y * .5, z - .68), (c.x, c.y * .5, z + .68), .07, .07, 'dgrey')
    a = p + up * .12; MOVE['spiral'] = ('', (a.x, a.y, a.z)); k.cyl((0, 0, 0), (-L - .35, 0, 0), .075, 'dsteel', 14, 0, lay='spiral'); b = bmesh.new(); T = 9; n = T * 18; r0, r1 = .10, .53; P = []
    for i in range(n + 1): t = i / 18 * 2 * math.pi; x = -.15 - (L - .5) * i / n; P.append([b.verts.new((x, math.cos(t) * r, math.sin(t) * r)) for r in (r0, r1)] + [b.verts.new((x + .025, math.cos(t) * r, math.sin(t) * r)) for r in (r0, r1)])
    for a_, c_ in zip(P, P[1:]): b.faces.new((a_[0], a_[1], c_[1], c_[0])); b.faces.new((c_[2], c_[3], a_[3], a_[2])); b.faces.new((a_[1], a_[3], c_[3], c_[1]))
    k._fin(b, 'steel', 'spiral', 0, sub=0); MOVE['spiral_rot'] = ang
    b = bmesh.new(); w0, w1 = p + d * .06 + up * .5, p + d * (L * .55); w1.y = w0.y; f = b.faces.new([b.verts.new(v) for v in (w0 - S * R, w0 + S * R, w1 + S * R * .9, w1 - S * R * .9)]); f.normal_update(); (f.normal_flip() if f.normal.y < 0 else 0); k.add(b, 'water', 'water')
    c = q + up * .3; k.box(c.x - .55, c.y - .35, z, .5, .7, .62, 'cat', .04); k.cyl((c.x - .8, c.y + .05, z), (c.x - 1.35, c.y + .05, z), .2, 'cabin', 20, .02); k.box(c.x - .9, 0, z, .9, c.y - .35, .7, 'dgrey', .02)
    k.prism([(q.x - .3, 1.05), (q.x + .55, 1.45), (q.x + .55, 1.5), (q.x - .3, 1.12)], z - 1.55, z - .55, 'cabin', 'V', .005) if 0 else None
    # water tank and pipes
    k.at(15.2, 7.6); k.cyl((0, .1, 0), (0, 2.3, 0), 1.05, 'black', 30, .06); k.cyl((0, 2.3, 0), (0, 2.5, 0), .9, 'black', 30, .08, r2=.3); k.cyl((0, 2.48, 0), (0, 2.56, 0), .3, 'black', 20, .02); k.box(0, 0, 0, 2.4, .12, 2.4, 'concrete', .02)
    for i in range(7): k.cyl((0, .35 + i * .3, 0), (0, .40 + i * .3, 0), 1.075, 'black', 30, .015)
    k.at(0, 0); k.tube([(14.3, .4, 7.1), (14.0, .4, 6.6), (14.0, 1.75, 6.6), (13.2, 1.75, 6.3), (13.2, 1.75, 5.6), (13.2, 1.5, 5.6)], .055, 'pipe', 12)
def shed(k):
    # sample shed: four posts, tin roof, bench with sieves, balance, jars and bags
    x0, x1, z0, z1 = -2.6, 1.9, 6.4, 9.6; k.at(0, 0)
    for x in (x0, x1):
        for z, h in ((z0, 2.75), (z1, 2.45)): k.box(x, 0, z, .1, h, .1, 'mgrey', .008); k.box(x, 0, z, .34, .05, .34, 'concrete', .006)
        k.bar((x, 2.75, z0 - .35), (x, 2.42, z1 + .3), .08, .10, 'mgrey')
    for t in (0, .33, .66, 1): z = z0 - .3 + t * (z1 - z0 + .55); y = 2.82 - (z - z0 + .35) * .0868; k.box((x0 + x1) / 2, y, z, x1 - x0 + .6, .05, .06, 'mgrey', .004)
    M = k.M.copy(); k.M = M @ Matrix.Translation(((x0 + x1) / 2, 2.72, (z0 + z1) / 2)) @ Matrix.Rotation(math.radians(4.95), 4, 'X') @ Matrix.Rotation(math.radians(90), 4, 'X'); corrugated(k, -2.65, 2.65, -2.05, 2.05, -.02, 'sheet', amp=.03, step=.2, face=1); corrugated(k, -2.65, 2.65, -2.05, 2.05, -.035, 'sheet', amp=.03, step=.2, face=-1); k.M = M
    k.box(-.35, -.1, 8.25, 4.3, .114, 2.9, 'concrete', .004)
    X, Z = -.35, 8.35; k.box(X, .87, Z, 2.7, .045, .85, 'steel', .008); [k.box(X + sx * 1.25, .01, Z + sz * .34, .05, .87, .05, 'steel', .005) for sx in (-1, 1) for sz in (-1, 1)]; k.box(X, .3, Z, 2.5, .03, .7, 'steel', .004); T = .915
    for i in range(5): k.cyl((X + .62, T + i * .058, Z + .05), (X + .62, T + i * .058 + .052, Z + .05), .105, 'brass' if i % 2 else 'steel', 26, .003)
    k.cyl((X + .62, T + .29, Z + .05), (X + .62, T + .315, Z + .05), .108, 'steel', 26, .004); k.box(X + .02, T, Z + .02, .30, .07, .26, 'offwhite', .012); k.cyl((X + .02, T + .07, Z + .04), (X + .02, T + .085, Z + .04), .08, 'steel', 22); k.quad((X + .02, T + .036, Z - .1115), (-.07, 0, 0), (0, .018, 0), LM.GF['bal'], 'gfx')
    for i in range(6): x = X - .55 - (i % 3) * .13; zz = Z + .12 + (i // 3) * .15; k.cyl((x, T, zz), (x, T + .12, zz), .045, 'silica', 16, .004); k.cyl((x, T + .12, zz), (x, T + .145, zz), .047, 'white', 16, .003)
    for i in range(4): k.box(X - .85 + i * .62, .33, Z, .42, .24, .5, 'paper', .07)
    k.box(X + 1.1, T, Z + .1, .22, .012, .3, 'teal', .002); k.box(X + 1.1, T + .012, Z + .09, .19, .004, .26, 'paper', 0); k.box(X, 2.42, Z - .2, 1.2, .06, .12, 'white', .01); k.box(X, 2.405, Z - .2, 1.1, .02, .07, 'lampw', 0, 'lamp')
def office(k):
    # container office with awning; desk outside facing the yard
    x0, x1, z0, z1 = -13.2, -7.2, 8.2, 10.6; k.at(0, 0); k.box(-10.2, .12, 9.4, 6.0, 2.5, 2.4, 'cabin', .03); corrugated(k, x0 + .15, x1 - .15, .28, 2.45, z0 - .012, 'cabin', amp=.035, step=.27, face=-1); k.box(-10.2, 2.6, 9.4, 6.1, .06, 2.5, 'mgrey', .02)
    k.M = Matrix.Translation((x1 + .012, 0, 9.4)) @ Matrix.Rotation(math.radians(90), 4, 'Y'); corrugated(k, -1.05, 1.05, .28, 2.45, 0, 'cabin', amp=.035, step=.27, face=1); k.at(0, 0)
    for x in (x0 + .3, x1 - .3):
        for z in (z0 + .2, z1 - .2): k.box(x, 0, z, .4, .14, .3, 'concrete', .01)
    k.box(-12.0, .16, z0 - .05, .95, 2.1, .06, 'white', .012); k.box(-12.0, .2, z0 - .085, .85, 2.0, .02, 'lgrey', .01); k.cyl((-11.66, 1.12, z0 - .09), (-11.66, 1.12, z0 - .15), .02, 'brushed', 12); k.box(-12.0, 0, z0 - .4, 1.1, .16, .6, 'concrete', .02)
    k.box(-9.7, 1.1, z0 - .06, 1.5, .95, .06, 'white', .012); k.box(-9.7, 1.17, z0 - .08, 1.36, .81, .04, 'glassd', .004); k.box(-9.7, 1.17, z0 - .105, .04, .81, .02, 'white', 0); k.box(-7.95, 1.75, z0 - .28, .8, .5, .42, 'offwhite', .03); k.cyl((-7.95, 2.0, z0 - .49), (-7.95, 2.0, z0 - .505), .18, 'dgrey', 20)
    k.quad((-10.85, 2.33, z0 - .062), (-1.0, 0, 0), (0, .16, 0), LM.GF['site'], 'gfx') if 0 else None
    # desk + laptop under a small awning on the east end
    k.box(-5.7, -.1, 8.2, 2.6, .114, 2.2, 'concrete', .004)
    for x in (-6.95, -4.5): k.box(x, 0, 7.15, .08, 2.45, .08, 'mgrey', .006); k.bar((x, 2.44, 7.0), (x, 2.68, 9.4), .06, .08, 'mgrey')
    k.box(-4.5, 0, 9.3, .08, 2.62, .08, 'mgrey', .006); M = k.M.copy(); k.M = Matrix.Translation((-5.72, 2.62, 8.15)) @ Matrix.Rotation(math.radians(-5.6), 4, 'X') @ Matrix.Rotation(math.radians(90), 4, 'X'); corrugated(k, -1.45, 1.45, -1.35, 1.35, 0, 'sheet', amp=.03, step=.2, face=1); corrugated(k, -1.45, 1.45, -1.35, 1.35, -.015, 'sheet', amp=.03, step=.2, face=-1); k.M = M
    x, z, h = -5.7, 8.15, .90; k.box(x, h, z, 1.6, .035, .75, 'wood', .006); [k.box(x + sx * .72, .01, z + sz * .3, .05, h - .01, .05, 'mgrey', .004) for sx in (-1, 1) for sz in (-1, 1)]; k.box(x + .5, h - .16, z, .5, .15, .6, 'mgrey', .006)
    y = h + .035; k.box(x, y, z - .08, .34, .018, .24, 'dgrey', .005); k.box(x, y + .018, z - .06, .29, .003, .12, 'black', 0); k.box(x, y + .012, z + .055, .34, .22, .012, 'dgrey', .005, rot=('X', 14)); k.quad((x, y + .125, z + .072 - .002), (-.155, 0, 0), (0, .092, .023), LM.GF['lap'], 'gfx')
    k.box(x - .52, y, z + .05, .24, .05, .32, 'teal', .004); k.box(x - .52, y + .05, z + .05, .22, .03, .30, 'red', .004); k.cyl((x + .45, y, z + .12), (x + .45, y + .1, z + .12), .04, 'white', 16); k.box(x + .42, y, z - .15, .07, .015, .14, 'black', .004); k.box(x, 2.38, z - .1, .9, .05, .1, 'white', .01); k.box(x, 2.365, z - .1, .8, .02, .06, 'lampw', 0, 'lamp')
def yard(k):
    # generator set, light masts, power line, sign, barriers around the digging zone
    k.at(-14.6, 7.0); k.box(0, .12, 0, 2.2, 1.35, 1.0, 'green', .05); k.box(0, 0, 0, 2.3, .14, 1.1, 'dgrey', .01); [k.box(-.55 + i * .16, .4, -.505, .08, .8, .02, 'black', 0) for i in range(5)]; k.cyl((.7, 1.45, 0), (.7, 1.95, 0), .05, 'dsteel', 12); k.box(.65, .5, -.51, .5, .5, .03, 'dgrey', .01); k.at(0, 0)
    for x, z, a in MASTS:
        k.at(x, z, a); k.cyl((0, 0, 0), (0, 7.6, 0), .09, 'lgrey', 14, .004, r2=.055); k.box(0, 0, 0, .7, .3, .7, 'concrete', .03); k.box(0, 7.5, 0, 1.7, .07, .07, 'lgrey', .006)
        for i in (-1, 0, 1): k.box(i * .62, 7.32, -.14, .42, .32, .16, 'dgrey', .02, rot=('X', 28)); k.box(i * .62, 7.33, -.235, .36, .25, .012, 'lampw', 0, 'lamp', rot=('X', 28))
    k.at(0, 0)
    for x, z in BARR:
        k.at(x, z[0], z[1]); k.prism([(-.19, 0), (.19, 0), (.19, .10), (.07, .32), (.055, .62), (-.055, .62), (-.07, .32), (-.19, .10)], -.75, .75, 'brick' if BARR.index((x, z)) % 2 else 'chalk', 'V', .025)
    k.at(0, 0); k.at(9.6, 12.1, 0); [k.box(sx * 1.2, 0, 0, .08, 2.4, .08, 'mgrey', .006) for sx in (-1, 1)]; k.box(0, 1.15, 0, 2.8, 1.2, .05, 'white', .01); k.quad((0, 1.75, -.027), (-1.36, 0, 0), (0, .57, 0), LM.GF['site'], 'gfx'); k.at(0, 0)
    # stone analyser on a tripod, looking at the rock face
    x, z = 1.5, -11.42; k.box(x, 1.06, z, .24, .17, .30, 'offwhite', .025); k.box(x, 1.10, z - .19, .12, .10, .10, 'dgrey', .015); k.cyl((x, 1.15, z - .24), (x, 1.15, z - .27), .04, 'glassd', 18, .004); k.quad((x, 1.15, z + .152), (.085, 0, 0), (0, .05, 0), LM.GF['s_an'], 'gfx'); k.cyl((x, .96, z), (x, 1.06, z), .05, 'dgrey', 14)
    for i in range(3): t = math.radians(90 + i * 120); k.bar((x, .98, z), (x + math.cos(t) * .42, .01, z - math.sin(t) * .34), .03, .035, 'cat'); k.box(x + math.cos(t) * .42, 0, z - math.sin(t) * .34, .07, .02, .07, 'black', .004)
    for sg in (-1, 1): k.tube([(x + sg * .12, 1.10, z + .02), (x + sg * .19, 1.12, z + .06), (x + sg * .19, 1.12, z + .16)], .013, 'black', 8)
    stand(k, *CONS['dig'], LM.GF['s_dig']); stand(k, *CONS['crusher'], LM.GF['s_cr']); stand(k, *CONS['washer'], LM.GF['s_wa'])
CONS = {'dig': (-6.55, -1.9, -90), 'crusher': (10.6, -4.25, 180), 'washer': (10.4, 3.55, 0)}
MASTS = [(-6.4, 4.6, 20), (16.4, -9.6, 118), (3.2, 11.6, 12)]
BARR = [(-6.6, (-10.6, 0)), (-6.6, (-8.7, 0)), (-6.6, (-6.8, 0)), (-6.6, (-4.9, 0)), (-6.6, (1.2, 0)), (-7.9, (2.9, 90)), (-9.8, (2.9, 90)), (-11.7, (2.9, 90)), (-13.6, (2.9, 90))]
# walls for walking: [x0, x1, z0, z1]
COL = [[-22, -6.38, -13, 3.1], [4.0, 15.9, -8.7, -4.6], [10.3, 10.9, -4.55, -4.08], [1.15, 1.85, -11.75, -11.1], [2.86, 3.44, 3.26, 3.84], [6.2, 14.4, 4.7, 6.5], [10.1, 10.7, 3.4, 3.85], [13.9, 16.5, 6.3, 8.9], [2.6, 5.9, 3.95, 7.2], [-1.75, 1.05, 7.95, 8.85], [-2.75, -2.45, 6.25, 6.55], [1.75, 2.05, 6.25, 6.55], [-2.75, -2.45, 9.45, 9.75], [1.75, 2.05, 9.45, 9.75],
 [-13.3, -7.1, 8.0, 10.7], [-6.5, -4.9, 7.75, 8.55], [-7.05, -6.85, 7.05, 7.25], [-4.6, -4.4, 7.05, 7.25], [-4.6, -4.4, 9.2, 9.4], [-15.8, -13.4, 6.4, 7.6], [-6.75, -6.05, 4.25, 4.95], [15.9, 17, -10.2, -9.0], [2.85, 3.55, 11.25, 11.95], [8.2, 11.0, 11.95, 12.3], [10.9, 15.8, 9.3, 11.3], [14.6, 17.5, -12, -10.2], [12.9, 17.2, -4.6, -.7]]
ROOM = [-16.2, 17.2, -11.75, 12.4]
def contour():
    """inner foot of the pit walls and how high they rise there (1 = three full benches)"""
    P = [(24, -4.5, 0), (18.9, -7.2, .55), (17.2, -10.8, .95), (13, -12.4, 1), (6, -12.0, 1), (0, -12.25, 1), (-6, -12.1, 1), (-13, -12.9, 1), (-18.2, -10.5, 1), (-19.6, -4.5, .95), (-19.2, 2, .8), (-18.6, 8, .5), (-16.5, 13, .3), (-9, 14.8, .22), (0, 14.4, .18), (8, 14.6, .12), (15, 14.8, .05), (22, 14.0, 0), (30, 10, 0), (32, 2, 0)]
    n = len(P); O = []; P = np.array(P, float)
    for i in range(n):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]; m = max(2, int(np.hypot(*(p2 - p1)[:2]) / .28))
        for j in range(m): t = j / m; O.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return np.array(O)
def noise(p, seed=0):
    """smooth value noise, p = n x 2"""
    r = np.random.RandomState(seed); T = r.rand(256, 256); i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); a = lambda dx, dy: T[(i[:, 0] + dx) % 256, (i[:, 1] + dy) % 256]
    return (a(0, 0) * (1 - f[:, 0]) + a(1, 0) * f[:, 0]) * (1 - f[:, 1]) + (a(0, 1) * (1 - f[:, 0]) + a(1, 1) * f[:, 0]) * f[:, 1]
fbm = lambda p, s=0, o=4: sum(noise(p * 2 ** i, s + i) * .5 ** i for i in range(o)) / sum(.5 ** i for i in range(o))
def cells(p, seed):
    """cracked blocks: a random step per cell and the distance to the crack"""
    r = np.random.RandomState(seed); J = r.rand(64, 64, 3); i = np.floor(p).astype(int); d1 = np.full(len(p), 9.); d2 = d1.copy(); v = np.zeros(len(p))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            c = i + (dx, dy); q = J[c[:, 0] % 64, c[:, 1] % 64]; d = np.abs(p - c - q[:, :2] * .8 - .1); d = np.maximum(d[:, 0], d[:, 1]) + .25 * d.min(1); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); v = np.where(m, q[:, 2], v); d1 = np.where(m, d, d1)
    return v, d2 - d1
def pit():
    """walls + berms + land behind them as one skirt around the yard: vertices, faces, uv, rock weight"""
    C = contour(); n = len(C); xz, h = C[:, :2], np.clip(C[:, 2], 0, 1); t = np.roll(xz, -1, 0) - np.roll(xz, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; out = np.c_[-t[:, 1], t[:, 0]]; cen = xz.mean(0); out *= np.sign(((xz - cen) * out).sum(1))[:, None]
    for _ in range(30): out = (np.roll(out, 1, 0) + out * 2 + np.roll(out, -1, 0)) / 4
    out /= np.linalg.norm(out, axis=1)[:, None]; u = np.r_[0, np.cumsum(np.linalg.norm(np.roll(xz, -1, 0) - xz, axis=1))][:-1]
    prof = [(-1.0, -.02, 0), (-.25, 0, 0)]; F = lambda a, b, m, w: [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m, w) for i in range(1, m + 1)]
    prof += F((-.25, 0), (.0, .12), 1, .5) + F((0, .12), (1.15, 5.1), 22, 1) + F((1.15, 5.1), (4.7, 5.35), 6, 0) + F((4.7, 5.35), (5.9, 10.3), 20, 1) + F((5.9, 10.3), (9.4, 10.5), 5, 0) + F((9.4, 10.5), (10.6, 15.0), 16, 1) + F((10.6, 15.0), (14, 15.6), 4, 0) + F((14, 15.6), (26, 16.2), 5, 0) + F((26, 16.2), (60, 17), 4, 0) + F((60, 17), (150, 26), 5, 0) + F((150, 26), (260, 20), 2, 0)
    m = len(prof); V = np.zeros((m, n, 3)); W = np.zeros((m, n)); UV = np.zeros((m, n, 2)); s = 0
    for r, (o, y, w) in enumerate(prof):
        if r: s += math.hypot(o - prof[r - 1][0], y - prof[r - 1][1])
        hh = h ** .8; near = np.clip((o + 1) / 3, 0, 1); far = np.clip((o - 14) / 40, 0, 1); q = np.c_[u * .9, np.full(n, y * 1.15 + r * .02)]; b, crack = cells(np.c_[u * .42, np.full(n, y * .95)], 5); b2, c2 = cells(np.c_[u * 1.1 + 7, np.full(n, y * 1.9)], 8); bed = (noise(np.c_[np.full(n, y * 2.1), u * .03], 21) - .5)
        d = (fbm(np.c_[u * .13, np.full(n, y * .2)], 3) - .5) * 1.5 + (b - .5) * .62 + (b2 - .5) * .2 + bed * .34 - .10 * (crack < .07) + (fbm(q, 9) - .5) * .25; d = d * (w if w else .25) * np.clip(y / .6, 0, 1) * hh; o2 = np.maximum(o, 0) * (.35 + .65 * hh) + min(o, 0) + (o if o > 14 else 0) * 0
        o2 = np.where(o > 14, o, o2); P = xz + out * (o2 + np.where(w > 0, np.maximum(d, -.35), d))[:, None]; g = (fbm(P * .35, 30) - .5) * (.35 if not w else 0) * np.clip((o - 1) / 2, 0, 1); hills = far * (fbm(P * .018 + 40, 50) - .35) * 14 * np.clip((o - 40) / 60, 0, 1) + far * (fbm(P * .09, 55) - .5) * 1.6
        low = np.clip((o - 14) / 40, 0, 1) * (1 - hh) * 2.2; V[r] = np.c_[P[:, 0], np.where(o > -.3, y * hh + g * (.3 + .7 * hh) + hills * (.25 + .75 * hh) + low, y), P[:, 1]]; W[r] = w * np.clip(hh * 2.2, 0, 1); UV[r] = np.c_[u / 7.0, np.full(n, s / 7.0)]
    fa = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(m - 1) for i in range(n)]
    return V.reshape(-1, 3), fa, UV.reshape(-1, 2), W.ravel(), n, u[-1] / 7.0
def heap(k, x, z, r, h, seed, name):
    b = bmesh.new(); N, R = 44, 14; V = [[b.verts.new((0, h, 0))]]
    for i in range(1, R + 1):
        row = []
        for j in range(N): a = 2 * math.pi * j / N; t = i / R; w = 1 + .16 * (math.sin(a * 3 + seed) * .5 + math.sin(a * 5 + seed * 2) * .3); y = h * (1 - t) ** 1.12 * (1 if t > .12 else .96) + random.uniform(-.025, .025) * (t < .95); row.append(b.verts.new((math.cos(a) * r * t * w, y if i < R else -.03, math.sin(a) * r * t * w)))
        V.append(row)
    for j in range(N): b.faces.new((V[0][0], V[1][(j + 1) % N], V[1][j]))
    for a, c in zip(V[1:], V[2:]):
        for j in range(N): b.faces.new((a[j], a[(j + 1) % N], c[(j + 1) % N], c[j]))
    for f in b.faces: f.smooth = True
    bmesh.ops.recalc_face_normals(b, faces=b.faces); MOVE[name] = ('', (x, 0, z)); k.at(0, 0); k.add(b, '', name)
def build():
    k = K(); k.at(0, 0); excavator(k); tipper(k); jeep(k); k.tyre(0, 0, 0, 1, 1, 'wheel'); crusher(k); washer(k); shed(k); office(k); yard(k); k.at(0, 0)
    heap(k, -16.2, -3.6, 2.3, 1.7, 1, 'h_rock'); heap(k, 15.3, -2.9, 2.5, 1.9, 4, 'h_sand'); heap(k, 4.2, 5.6, 1.75, 1.25, 7, 'h_wash'); k.col = [list(map(float, c)) for c in COL]; return k
EXC = (-11.6, -5.6, 140); TRUCKS = [(-11.2, .75, 0), (23.5, 5.0, 0)]; JEEP = (13.35, 10.3, 180)
