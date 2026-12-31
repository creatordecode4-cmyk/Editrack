"""Tiny modelling kit + the research lab layout. Coordinates here are three.js style (x, y up, z); converted to Blender on build.
Layout: 14 m x 9 m x 3.1 m. Windows on z=-4.5 (east). Glass partition with sliding door at x=-4.6."""
import bpy, bmesh, math, random
from mathutils import Matrix, Vector
random.seed(7)
PAL = {  # name: (sRGB colour, roughness, metalness)
 'white': ((236,238,238),.42,0), 'offwhite': ((222,222,214),.5,0), 'lgrey': ((186,190,193),.45,0), 'mgrey': ((128,133,138),.5,0), 'dgrey': ((58,62,67),.5,0), 'black': ((22,23,25),.45,0),
 'rubber': ((26,26,27),.85,0), 'steel': ((198,200,203),.28,1), 'brushed': ((170,173,177),.42,1), 'chrome': ((225,227,230),.1,1), 'dsteel': ((104,107,111),.38,1), 'brass': ((190,150,80),.3,1), 'copper': ((196,120,84),.3,1), 'gold': ((212,170,90),.25,1),
 'blue': ((36,84,140),.4,0), 'teal': ((40,120,124),.45,0), 'red': ((176,34,28),.4,0), 'orange': ((222,110,30),.45,0), 'yellow': ((232,190,40),.45,0), 'green': ((40,120,64),.45,0),
 'granite': ((30,31,33),.16,0), 'wood': ((150,112,76),.55,0), 'alu': ((176,180,184),.35,1), 'skirt': ((96,102,108),.5,0), 'ceramic': ((240,240,236),.15,0), 'cylgrey': ((120,126,130),.35,0), 'cylblack': ((34,34,36),.35,0), 'cylblue': ((30,70,130),.35,0),
 'paper': ((238,236,226),.9,0), 'wafer': ((90,84,120),.08,1), 'waferSi': ((110,114,124),.08,1), 'keycap': ((46,48,52),.6,0), 'trans': ((168,190,200),.2,0), 'locker': ((168,184,194),.45,0), 'greenled': ((30,60,36),.4,0), 'concrete': ((168,164,156),.9,0), 'violet': ((110,60,150),.4,0)}
PI = {k: i for i, k in enumerate(PAL)}
B = lambda v: Vector((v[0], -v[2], v[1]))
class Kit:
    def __init__(s): s.bm = {}; s.M = Matrix.Identity(4); s.col = []; s.gfx = {}
    def at(s, x, z, rot=0, y=0): s.M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Y'); return s
    def layer(s, n):
        if n not in s.bm:
            b = bmesh.new(); b.loops.layers.uv.new('UVMap'); s.bm[n] = b
        return s.bm[n]
    def add(s, src, mat, lay, uvs=None):
        """merge temp bmesh src; uv points at the palette cell, or at an atlas rect"""
        d = s.layer(lay); uv = d.loops.layers.uv.active; mp = {}; suv = src.loops.layers.uv.active
        for v in src.verts: mp[v] = d.verts.new(B(s.M @ v.co))
        i = PI.get(mat, 0); u0 = ((i % 8) + .5) / 8; v0 = 1 - ((i // 8) + .5) / 8
        for f in src.faces:
            try: g = d.faces.new([mp[v] for v in f.verts])
            except ValueError: continue
            g.smooth = f.smooth
            for a, b in zip(g.loops, f.loops): a[uv].uv = b[suv].uv if suv else (u0, v0)
        src.free()
    def _fin(s, b, mat, lay, bev, seg=2, sub=.35):
        if bev: bmesh.ops.bevel(b, geom=[e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .6], offset=bev, segments=seg, profile=.6, affect='EDGES', clamp_overlap=True)
        if lay == 'V' and sub:
            for _ in range(3):
                L = [e for e in b.edges if e.calc_length() > sub]
                if not L: break
                bmesh.ops.subdivide_edges(b, edges=L, cuts=1, use_grid_fill=True)
        for f in b.faces: f.smooth = True
        s.add(b, mat, lay)
    def box(s, x, y, z, sx, sy, sz, mat, bev=.004, lay='V', rot=None, seg=2):
        if lay == 'L': bev = 0   # lightmapped boxes: sub-texel bevels would sample garbage
        """centre x,z ; y = bottom"""
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1); T = Matrix.Translation((x, y + sy / 2, z))
        if rot: T = T @ Matrix.Rotation(math.radians(rot[1]), 4, rot[0])
        bmesh.ops.transform(b, matrix=T @ Matrix.Diagonal((sx, sy, sz, 1)), verts=b.verts); s._fin(b, mat, lay, min(bev, sx * .45, sy * .45, sz * .45), seg)
    def cyl(s, p, q, r, mat, seg=20, bev=.003, r2=None, lay='V', caps=True):
        p, q = Vector(p), Vector(q); d = q - p; b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=caps, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
        bmesh.ops.transform(b, matrix=Matrix.Translation((p + q) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), verts=b.verts); s._fin(b, mat, lay, min(bev, r * .4) if caps else 0, 1)
    def lathe(s, x, y, z, prof, mat, seg=24, lay='V'):
        b = bmesh.new(); R = [[b.verts.new((x + r * math.cos(2 * math.pi * k / seg), y + h, z + r * math.sin(2 * math.pi * k / seg))) for k in range(seg)] if r > 1e-5 else [b.verts.new((x, y + h, z))] for r, h in prof]
        for a, c in zip(R, R[1:]):
            for k in range(seg):
                n = (k + 1) % seg; f = [a[k % len(a)], a[n % len(a)], c[n % len(c)], c[k % len(c)]]; f = list(dict.fromkeys(f))
                if len(f) > 2: b.faces.new(f)
        bmesh.ops.recalc_face_normals(b, faces=b.faces); s._fin(b, mat, lay, 0)
    def tube(s, pts, r, mat, seg=10, lay='V', smooth=6):
        P = [Vector(p) for p in pts]
        if smooth and len(P) > 2:
            o = [P[0]]
            for i in range(1, len(P) - 1):
                a, b_, c = P[i - 1], P[i], P[i + 1]; w = min(.5 * min((a - b_).length, (c - b_).length), max(r * 4, .05)); p0 = b_ + (a - b_).normalized() * w; p1 = b_ + (c - b_).normalized() * w
                o += [p0.lerp(b_, t).lerp(b_.lerp(p1, t), t) for t in [k / smooth for k in range(smooth + 1)]]
            P = o + [P[-1]]
        b = bmesh.new(); prev = None; n = None
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            if n is None: n = t.orthogonal().normalized()
            n = (n - t * n.dot(t)).normalized(); w = t.cross(n); ring = [b.verts.new(p + (n * math.cos(2 * math.pi * k / seg) + w * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)]
            if prev: [b.faces.new((prev[k], prev[(k + 1) % seg], ring[(k + 1) % seg], ring[k])) for k in range(seg)]
            prev = ring
        bmesh.ops.recalc_face_normals(b, faces=b.faces); s._fin(b, mat, lay, 0, sub=0)
    def quad(s, c, u, v, rect, lay):
        """textured quad: centre c, half-axes u (right) v (up), rect = uv (u0,v0,u1,v1) with v up"""
        b = bmesh.new(); l = b.loops.layers.uv.new('UVMap'); c, u, v = Vector(c), Vector(u), Vector(v); p = [c - u - v, c + u - v, c + u + v, c - u + v]; f = b.faces.new([b.verts.new(x) for x in p]); r = rect
        for a, t in zip(f.loops, [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]): a[l].uv = t
        s.add(b, '', lay)
    def plane(s, x0, x1, z0, z1, y, up, lay, sc=1.):
        b = bmesh.new(); l = b.loops.layers.uv.new('UVMap'); nx = max(1, round((x1 - x0) / 2)); nz = max(1, round((z1 - z0) / 2))
        for i in range(nx):
            for k in range(nz):
                a, c = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx; e, g = z0 + (z1 - z0) * k / nz, z0 + (z1 - z0) * (k + 1) / nz
                p = [(a, y, g), (c, y, g), (c, y, e), (a, y, e)]; p = p if up else p[::-1]; f = b.faces.new([b.verts.new(q) for q in p])
                for lo, q in zip(f.loops, p): lo[l].uv = (q[0] / sc, -q[2] / sc)
        s.add(b, '', lay)
    def wall(s, a, b_, y0, y1, th, lay='wall', sc=2.):
        """wall slab from a=(x,z) to b=(x,z), thickness th to both sides, world-scale uv"""
        b = bmesh.new(); l = b.loops.layers.uv.new('UVMap'); d = Vector((b_[0] - a[0], 0, b_[1] - a[1])); n = Vector((-d.z, 0, d.x)).normalized() * th / 2; A = Vector((a[0], 0, a[1])); C = A + d; P = []
        for y in (y0, y1): P += [Vector((q.x, y, q.z)) for q in (A - n, C - n, C + n, A + n)]
        vs = [b.verts.new(p) for p in P]
        for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
            g = b.faces.new([vs[i] for i in f]); g.normal_update()
            for lo in g.loops: c = lo.vert.co; nn = g.normal; lo[l].uv = ((c.x, c.z)[abs(nn.x) > .5] / sc if abs(nn.y) < .5 else c.x / sc, (c.y if abs(nn.y) < .5 else c.z) / sc)
        bmesh.ops.recalc_face_normals(b, faces=b.faces); s.add(b, '', lay)
    def block(s, x0, x1, z0, z1): s.col.append([round(q, 3) for q in (x0, x1, z0, z1)])

GF = {}  # graphics atlas rects, filled by lab_gfx
def cabinet(k, x, z, w, d, h, rot=0, doors=2, drawers=0, top='granite', lift=.10):
    """lab bench module, front faces +z"""
    k.at(x, z, rot); k.box(0, 0, -.03, w - .02, lift, d - .10, 'dgrey', .002, 'L'); k.box(0, lift, 0, w, h - lift - .03, d - .04, 'offwhite', .003, 'L', seg=1)
    k.box(0, h - .03, .01, w + .0, .035, d + .02, top, .004, 'L', seg=1); zf = (d - .04) / 2; yb = lift + .02; ht = h - lift - .07; dh = .16
    n = doors
    for i in range(n):
        cw = w / n; cx = -w / 2 + cw * (i + .5); y = yb
        if drawers: k.box(cx, yb + ht - dh, zf + .008, cw - .012, dh - .008, .018, 'white', .003); k.box(cx, yb + ht - dh / 2 - .008, zf + .03, .14, .012, .018, 'brushed', .004); hh = ht - dh - .004
        else: hh = ht
        k.box(cx, y, zf + .008, cw - .012, hh, .018, 'white', .003); k.box(cx + (cw / 2 - .05) * (1 if i % 2 == 0 else -1), y + hh - .20, zf + .03, .012, .14, .018, 'brushed', .004)
def knob(k, x, y, z, r=.018): k.cyl((x, y, z), (x, y, z + .018), r, 'black', 16); k.box(x, y + r * .3, z + .017, .003, r * .7, .003, 'white', 0)
def rackpanel(k, x, y, z, w, h, kind):
    k.box(x, y + .003, z + .008, w, h - .006, .016, 'lgrey' if kind % 2 else 'dgrey', .002); f = z + .017
    for sx in (-1, 1): k.box(x + sx * (w / 2 - .03), y + h / 2 - .035, f + .015, .012, .07, .02, 'brushed', .004)
    if kind == 0:
        for i in range(5): knob(k, x - .14 + i * .07, y + h * .45, f)
    elif kind == 1:
        k.quad((x - .06, y + h / 2, f + .001), (.11, 0, 0), (0, h * .32, 0), GF['meter'], 'gfx')
        for i in range(3): k.cyl((x + .10 + i * .045, y + h * .5, f - .002), (x + .10 + i * .045, y + h * .5, f + .008), .010, ('red', 'green', 'yellow')[i], 12)
    elif kind == 2:
        for i in range(12): k.box(x, y + .02 + i * (h - .04) / 12, f, w * .6, .004, .004, 'black', 0)
    elif kind == 3:
        k.quad((x, y + h / 2, f + .001), (.13, 0, 0), (0, h * .36, 0), GF['scr3'], 'screens')
def monitor(k, x, y, z, scr, w=.54, h=.31, rot=0, tilt=0):
    M = k.M.copy(); k.M = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Y')
    k.box(0, 0, -.02, .24, .012, .18, 'black', .004); k.box(0, .01, -.05, .05, .20, .03, 'black', .004); k.box(0, .13, -.015, w, h, .028, 'black', .006); k.quad((0, .13 + h / 2, .0005), (w / 2 - .010, 0, 0), (0, h / 2 - .010, 0), GF[scr], 'screens'); k.M = M
def keyboard(k, x, y, z):
    k.box(x, y, z, .43, .018, .14, 'black', .004)
    for r in range(5):
        for c in range(14): k.box(x - .196 + c * .0302, y + .017, z - .052 + r * .026, .024, .006, .020, 'keycap', 0)
    k.box(x + .30, y, z + .01, .06, .030, .10, 'black', .012)
def beaker(k, x, y, z, r=.035, h=.09, liquid=None):
    k.lathe(x, y, z, [(0, 0), (r * .95, 0), (r, .006), (r, h), (r * 1.06, h + .004)], 'white', 20, 'glass')
    if liquid: k.lathe(x, y + .003, z, [(0, 0), (r * .93, 0), (r * .93, h * .5), (0, h * .5)], liquid, 16)
def flask(k, x, y, z, r=.05, h=.13, liquid=None):
    k.lathe(x, y, z, [(0, 0), (r, 0), (r * 1.02, .01), (r * .35, h * .72), (r * .32, h), (r * .40, h + .004)], 'white', 20, 'glass')
    if liquid: k.lathe(x, y + .003, z, [(0, 0), (r * .94, 0), (r * .72, h * .3), (0, h * .3)], liquid, 16)
def bottle(k, x, y, z, c='trans', cap='blue', r=.045, h=.17): k.lathe(x, y, z, [(0, 0), (r, 0), (r, h * .72), (r * .35, h * .88), (r * .35, h)], c, 18); k.cyl((x, y + h * .95, z), (x, y + h * 1.12, z), r * .42, cap, 14); k.quad((x, y + h * .4, z + r + .0008), (r * .7, 0, 0), (0, h * .2, 0), GF['label'], 'gfx')
def flange(k, x, y, z, r, ax, mat='steel', n=12):
    a = Vector(ax).normalized(); c = Vector((x, y, z)); k.cyl(c - a * .012, c + a * .012, r, mat, 32); u = a.orthogonal().normalized(); w = a.cross(u)
    for i in range(n): t = 2 * math.pi * i / n; p = c + (u * math.cos(t) + w * math.sin(t)) * r * .85; k.cyl(p + a * .010, p + a * .020, r * .06 + .002, 'dsteel', 6, 0)

def shell(k):
    X, Z, H = 7., 4.5, 3.1; t = .24
    k.at(0, 0); k.plane(-X, X, -Z, Z, 0, True, 'floor', 2.); k.plane(-X, X, -Z, Z, H, False, 'ceil', 1.2)
    wins = [(-5.9, 1.5), (-2.9, 2.3), (-.1, 2.3), (2.7, 2.3), (5.5, 1.5)]; y0, y1 = 1.05, 2.62; zc = -Z - t / 2; x = -X - t
    for wx, ww in wins: k.wall((x, zc), (wx - ww / 2, zc), y0, y1, t); x = wx + ww / 2
    k.wall((x, zc), (X + t, zc), y0, y1, t); k.wall((-X - t, zc), (X + t, zc), 0, y0, t); k.wall((-X - t, zc), (X + t, zc), y1, H, t)
    k.wall((X + t / 2, -Z), (X + t / 2, Z), 0, H, t); k.wall((-X - t, Z + t / 2), (X + t, Z + t / 2), 0, H, t)
    k.wall((-X - t / 2, -Z), (-X - t / 2, 1.0), 0, H, t); k.wall((-X - t / 2, 2.1), (-X - t / 2, Z), 0, H, t); k.wall((-X - t / 2, 1.0), (-X - t / 2, 2.1), 2.15, H, t)
    for wx, ww in wins:
        zz = -Z - .10
        for sx in (-1, 1): k.box(wx + sx * (ww / 2 - .025), y0, zz, .05, y1 - y0, .08, 'alu', .004)
        for y in (y0, y1 - .05): k.box(wx, y, zz, ww, .05, .08, 'alu', .004)
        n = 2 if ww > 2 else 1
        for i in range(1, n + 1): k.box(wx - ww / 2 + ww * i / (n + 1), y0, zz + (.012 if i % 2 else -.012), .045, y1 - y0, .05, 'alu', .004)
        k.box(wx, y0 - .03, -Z + .03, ww + .10, .03, .16, 'granite', .004, 'L', seg=1); k.quad((wx, (y0 + y1) / 2, zz - .01), (ww / 2, 0, 0), (0, (y1 - y0) / 2, 0), (0, 0, 1, 1), 'glass'); k.box(wx, y1 + .02, -Z - t - .28, ww + .3, .08, .56, 'concrete', .01)
    # skirting, conduits
    for a, b_ in (((-X, Z - .008), (X, Z - .008)), ((-X, -Z + .008), (X, -Z + .008))): k.box((a[0] + b_[0]) / 2, 0, a[1], b_[0] - a[0], .10, .016, 'skirt', .003, 'L', seg=1)
    k.box(X - .008, 0, 0, .016, .10, 2 * Z, 'skirt', .003, 'L', seg=1); k.box(-X + .008, 0, -1.75, .016, .10, 5.5, 'skirt', .003, 'L', seg=1); k.box(-X + .008, 0, 3.3, .016, .10, 2.4, 'skirt', .003, 'L', seg=1)
    # led panels on the 0.6 m ceiling grid
    for px in (-5.7, -3.3, -.9, 1.5, 3.9, 6.3):
        for pz in (-3., -.0, 3.):
            k.box(px, H - .012, pz, .64, .016, 1.24, 'white', .003); k.quad((px, H - .0135, pz), (.29, 0, 0), (0, 0, .59), (0, 0, 1, 1), 'panels')
    for px, pz in ((-4.5 + 2.4, 1.5), (.3, -1.5), (2.7, 1.5), (5.1, -1.5), (-5.7, 1.5)):
        k.box(px, H - .02, pz, .60, .022, .60, 'lgrey', .003)
        for i in range(9): k.box(px, H - .030, pz - .24 + i * .06, .52, .012, .012, 'white', .002)
    for px, pz in ((-2.1, -1.5), (2.7, -1.5), (-2.1, 3), (2.7, 3.)): k.cyl((px, H - .03, pz), (px, H, pz), .035, 'white', 16); k.cyl((px, H - .06, pz), (px, H - .03, pz), .008, 'brass', 8)
    # main door (closed) in the gowning area
    k.box(-X - .06, 0, 1.55, .05, 2.12, 1.08, 'lgrey', .004, 'L', seg=1); k.box(-X - .03, 1.2, 1.55, .012, .62, .34, 'dgrey', .004); k.box(-X + .01, 1.02, 1.93, .05, .16, .02, 'steel', .006); k.box(-X + .0, .0, 1.55, .012, .22, 1.0, 'brushed', .002)
    for zz in (.98, 2.12): k.box(-X - .02, 0, zz, .10, 2.2, .06, 'mgrey', .004, 'L', seg=1)
    k.box(-X - .02, 2.14, 1.55, .10, .06, 1.2, 'mgrey', .004, 'L', seg=1)

def partition(k):
    x = -4.6; k.at(0, 0); H = 3.1
    for z in (-4.47, -2.6, -.72, .72, 2.6, 4.47): k.box(x, 0, z, .07, H, .06, 'alu', .004)
    for z0, z1 in ((-4.47, -.72), (.72, 4.47)):
        for y in (0, .95, 2.18, H - .06): k.box(x, y, (z0 + z1) / 2, .06, .06, z1 - z0, 'alu', .004)
        k.box(x, .06, (z0 + z1) / 2, .035, .89, z1 - z0, 'lgrey', .002, 'L', seg=1)
        k.quad((x, 1.595, (z0 + z1) / 2), (0, 0, (z1 - z0) / 2), (0, .585, 0), (0, 0, 1, 1), 'glass')
        k.box(x, 2.24, (z0 + z1) / 2, .035, H - 2.3, z1 - z0, 'lgrey', .002, 'L', seg=1)
        k.block(x - .06, x + .06, z0, z1)
    k.box(x, 2.18, 0, .10, .16, 3.0, 'dgrey', .006); k.box(x, 2.34, 0, .035, H - 2.34, 1.5, 'lgrey', .002, 'L', seg=1); k.quad((x + .052, 2.26, 0), (0, 0, -.42), (0, .055, 0), GF['doorsign'], 'gfx'); k.quad((x - .052, 2.26, 0), (0, 0, .42), (0, .055, 0), GF['doorsign'], 'gfx')
    # door leaf is its own layer (animated)
    for z in (-.66, .66): k.box(x + .06, .01, z, .035, 2.14, .06, 'alu', .004, 'door')
    for y in (.01, 2.09): k.box(x + .06, y, 0, .035, .07, 1.38, 'alu', .004, 'door')
    k.box(x + .085, .95, -.55, .02, .30, .02, 'steel', .005, 'door'); k.quad((x + .06, 1.08, 0), (0, 0, .63), (0, 1.01, 0), (0, 0, 1, 1), 'doorglass')

def gowning(k):
    for i in range(5):
        k.at(-6.74, -3.9 + i * .46, 90); k.box(0, .08, 0, .45, 1.85, .48, 'locker', .006, 'L', seg=1); k.box(0, 0, 0, .43, .08, .44, 'dgrey', .002, 'L', seg=1); k.box(0, .10, .245, .43, 1.81, .012, 'locker', .004)
        for y in (1.62, 1.66, 1.70, .30, .34, .38): k.box(0, y, .252, .22, .010, .004, 'dgrey', 0)
        k.box(.16, .98, .262, .016, .12, .02, 'steel', .005); k.quad((0, 1.50, .2525), (.06, 0, 0), (0, .03, 0), GF['label'], 'gfx')
    k.block(-7, -6.46, -4.2, -1.8)
    k.at(-5.5, -4.12); k.box(0, .40, 0, 1.5, .05, .42, 'steel', .008, 'L', seg=1)
    for sx in (-.65, .65):
        for sz in (-.15, .15): k.cyl((sx, 0, sz), (sx, .4, sz), .02, 'steel', 12)
    k.block(-6.3, -4.7, -4.5, -3.88)
    k.at(-5.7, 4.44, 180); k.box(0, 1.0, .0, 1.7, 1.1, .03, 'alu', .004); k.quad((0, 1.55, .017), (.82, 0, 0), (0, .52, 0), GF['notice'], 'gfx')
    k.at(-6.93, 3.2, 90); k.box(0, 1.62, .0, 1.2, .07, .03, 'wood', .004)
    for i in range(6): k.tube([(-.5 + i * .2, 1.66, .015), (-.5 + i * .2, 1.66, .07), (-.5 + i * .2, 1.70, .08)], .006, 'steel', 8)

def windowbench(k):
    z = -4.12; h = .90
    for i in range(6): cabinet(k, -3.8 + i * 1.4, z, 1.4, .72, h, 0, 2, 1)
    k.at(0, 0); k.box(-.3, h + .005, -4.465, 8.4, .12, .02, 'granite', .003, 'L', seg=1); k.block(-4.5, 3.9, -4.5, -3.72)
    # sink: ceramic basin sitting on the bench with a swan-neck tap
    k.at(-3.75, z); k.box(0, h, .02, .56, .11, .44, 'ceramic', .02); k.box(0, h + .108, .02, .50, .004, .38, 'mgrey', .015); k.box(0, h + .110, .02, .44, .002, .32, 'dgrey', .01); k.tube([(0, h, -.25), (0, h + .36, -.25), (0, h + .36, -.04), (0, h + .28, -.04)], .012, 'chrome', 12, smooth=8); k.cyl((-.06, h + .02, -.25), (-.06, h + .09, -.25), .014, 'chrome'); k.box(-.06, h + .09, -.25, .07, .012, .014, 'blue', .003)
    bottle(k, .42, h + .005, -.12, 'white', 'red'); bottle(k, .54, h + .005, -.16, 'trans', 'blue'); bottle(k, .49, h + .005, .02, 'offwhite', 'green', .04, .15)
    # glassware
    for a in ((-2.75, .06, 'blue'), (-2.62, -.08, None), (-2.86, -.10, 'orange')): flask(k, a[0] + 3.75, h + .005, a[1], liquid=a[2])
    for a in ((-2.45, .05, None), (-2.36, -.07, 'green')): beaker(k, a[0] + 3.75, h + .005, a[1], liquid=a[2])
    # spectroscopic ellipsometer: goniometer arc, two arms, stage, wafer
    k.at(1.35, z); k.box(0, h + .005, 0, .85, .06, .50, 'lgrey', .01); k.box(0, h + .065, -.17, .60, .34, .10, 'white', .015); k.cyl((0, h + .065, .04), (0, h + .10, .04), .13, 'dgrey', 32); k.cyl((0, h + .10, .04), (0, h + .103, .04), .10, 'wafer', 40, 0)
    for sx in (-1, 1): a = math.radians(38); k.cyl((sx * .10, h + .16, .04), (sx * .36, h + .16 + .26 * math.tan(a), .04), .032, 'black', 20); k.cyl((sx * .30, h + .32, .04), (sx * .38, h + .385, .04), .042, 'steel', 20); k.box(sx * .22, h + .22, -.06, .05, .05, .20, 'dgrey', .006)
    monitor(k, .85, h + .005, -.10, 'scr4', .46, .27, -12); k.box(.85, h + .005, .14, .30, .016, .11, 'black', .004)
    # wafer cassettes
    for cx, c in ((2.75, 'trans'), (3.02, 'blue')):
        k.at(cx, z - .05); k.box(0, h + .005, 0, .21, .02, .19, c, .004)
        for sx in (-1, 1): k.box(sx * .10, h + .02, 0, .012, .16, .17, c, .004)
        for i in range(12): k.cyl((0, h + .115, -.066 + i * .012), (0, h + .115, -.0645 + i * .012), .085, 'waferSi', 28, 0)

def island(k):
    for i in range(2): cabinet(k, 1.95 + i * 1.3, .22, 1.3, .60, .90, 0, 2, 1); cabinet(k, 1.95 + i * 1.3, -.40, 1.3, .60, .90, 180, 2, 1)
    k.block(1.28, 3.92, -.74, .56); h = .905
    k.at(2.05, .16)   # probe station
    k.box(0, h, 0, .78, .07, .60, 'dgrey', .012); k.box(0, h + .07, -.02, .70, .03, .50, 'black', .004)
    k.cyl((0, h + .10, .02), (0, h + .135, .02), .115, 'dsteel', 40); k.cyl((0, h + .135, .02), (0, h + .150, .02), .105, 'gold', 40); k.cyl((0, h + .150, .02), (0, h + .1525, .02), .098, 'waferSi', 48, 0); k.quad((0, h + .1530, .02), (.0685, 0, 0), (0, 0, -.0685), GF['wafer'], 'gfx')
    for a in (35, 145, 215, 325):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); x, z = .25 * c, .02 + .19 * s_; k.box(x, h + .10, z, .075, .03, .075, 'black', .004); k.box(x, h + .13, z, .055, .07, .055, 'blue', .005); k.box(x, h + .20, z, .045, .03, .045, 'steel', .004)
        k.cyl((x, h + .165, z), (x + .05 * c, h + .165, z + .05 * s_), .009, 'steel', 12); k.cyl((x, h + .23, z), (x, h + .25, z), .010, 'steel', 12); k.tube([(x, h + .19, z), (x - .10 * c, h + .20, z - .08 * s_), (.045 * c, h + .156, .02 + .045 * s_)], .003, 'brass', 6); k.tube([(x, h + .17, z), (x + .10 * c, h + .12, z + .10 * s_), (x * 1.5, h + .01, z - .30)], .004, 'red' if a < 180 else 'black', 6)
    k.box(0, h + .10, -.24, .10, .46, .09, 'white', .012); k.box(0, h + .46, -.09, .10, .09, .30, 'white', .015); k.cyl((0, h + .30, .02), (0, h + .46, .02), .042, 'black', 24); k.cyl((0, h + .215, .02), (0, h + .30, .02), .020, 'steel', 20)
    for sx in (-.032, .032): k.cyl((sx, h + .53, .02), (sx * 1.1, h + .61, .10), .019, 'black', 18); k.cyl((sx * 1.1, h + .60, .09), (sx * 1.12, h + .64, .13), .023, 'rubber', 18)
    k.at(2.80, .10); k.box(0, h, 0, .43, .14, .40, 'lgrey', .008); rackpanel(k, 0, h + .005, .20, .42, .13, 3)  # semiconductor parameter analyser
    k.box(0, h + .142, 0, .43, .13, .40, 'lgrey', .008); rackpanel(k, 0, h + .147, .20, .42, .12, 1)
    k.at(2.4, -.45, 180); monitor(k, 0, h, -.05, 'scr2', .54, .31); keyboard(k, 0, h, .15)

def sem(k):
    k.at(-2.55, -.05)
    k.box(0, 0, 0, 1.04, .10, .98, 'dgrey', .01, 'L', seg=1); k.box(0, .10, 0, 1.0, .58, .94, 'white', .03, 'V', seg=3); k.box(0, .16, .472, .80, .42, .006, 'offwhite', .003); k.box(0, .68, 0, .92, .05, .88, 'dgrey', .012)
    for i in range(7): k.box(-.22, .24 + i * .035, .478, .30, .012, .006, 'dgrey', 0)
    k.quad((.22, .46, .4765), (.11, 0, 0), (0, .035, 0), GF['semlabel'], 'gfx')
    for sx in (-.36, .36):
        for sz in (-.34, .34): k.cyl((sx, .73, sz), (sx, .79, sz), .055, 'rubber', 20)
    k.box(0, .79, 0, .80, .05, .76, 'brushed', .008); k.box(0, .84, -.02, .52, .40, .50, 'steel', .02, seg=3)   # chamber
    k.box(0, .87, .255, .44, .34, .05, 'brushed', .012); k.cyl((0, 1.05, .28), (0, 1.05, .295), .075, 'dsteel', 28); k.cyl((0, 1.05, .295), (0, 1.05, .299), .052, 'black', 28, 0)
    for sx in (-.17, .17): k.cyl((sx, .95, .28), (sx, .95, .33), .02, 'black', 16); k.cyl((sx, .95, .33), (sx, .95, .336), .032, 'black', 20)
    for a, r, m in ((1.24, .15, 'brushed'), (1.30, .105, 'white'), (1.52, .125, 'steel'), (1.56, .095, 'white'), (1.76, .115, 'steel'), (1.80, .085, 'white'), (1.96, .10, 'dsteel')): k.cyl((0, a, -.02), (0, a + (.06 if r == .15 else .04 if m != 'white' else .22), -.02), r, m, 36, .005)
    k.lathe(0, 2.0, -.02, [(.10, 0), (.095, .05), (.06, .09), (0, .10)], 'white', 32); flange(k, 0, 1.54, -.02, .135, (0, 1, 0)); k.tube([(0, 2.09, -.02), (0, 2.35, -.05), (-.18, 2.38, -.30), (-.25, 1.6, -.46), (-.25, .72, -.44)], .022, 'black', 10)
    k.cyl((-.10, 1.42, -.02), (-.32, 1.52, -.02), .038, 'steel', 24); k.cyl((-.32, 1.52, -.02), (-.44, 1.575, -.02), .055, 'blue', 24); k.cyl((.10, 1.42, -.02), (.34, 1.42, -.02), .045, 'steel', 24); flange(k, .34, 1.42, -.02, .07, (1, 0, 0)); k.box(.42, 1.34, -.02, .14, .16, .16, 'dgrey', .01)
    k.cyl((.26, 1.0, -.02), (.40, 1.0, -.02), .06, 'steel', 24); flange(k, .40, 1.0, -.02, .085, (1, 0, 0)); k.cyl((-.26, 1.06, .02), (-.42, 1.10, .02), .045, 'steel', 24); k.lathe(-.44, 1.09, .02, [(0, 0), (.075, 0), (.08, .02), (.08, .30), (.05, .33), (.03, .36), (0, .36)], 'steel', 28)  # EDS dewar
    for i, (x, m) in enumerate(((-.30, 'black'), (-.25, 'dgrey'), (.28, 'black'), (.33, 'orange'))): k.tube([(x, 1.0, -.25), (x, 1.0, -.40), (x * 1.05, .80, -.46), (x * 1.1, .4, -.50)], .010, m, 8)
    k.block(-3.10, -2.0, -.62, .50)
    k.at(-1.15, -.10)  # operator desk, standing height
    k.box(0, .90, 0, 1.64, .035, .80, 'lgrey', .008, 'L', seg=1)
    for sx in (-.76, .76): k.box(sx, 0, 0, .05, .90, .70, 'mgrey', .006, 'L', seg=1)
    k.box(0, .35, -.34, 1.48, .5, .02, 'lgrey', .004, 'L', seg=1); k.box(.45, .04, -.05, .20, .46, .46, 'black', .01)
    monitor(k, -.36, .935, -.14, 'scr0', .62, .37, 9); monitor(k, .32, .935, -.14, 'scr1', .62, .37, -9); keyboard(k, -.10, .935, .18)
    k.box(.50, .935, .18, .30, .035, .18, 'dgrey', .008)
    for i in range(3):
        for j in range(2): knob(k, 0, -9, 0) if 0 else k.cyl((.41 + i * .09, .97, .14 + j * .08), (.41 + i * .09, .99, .14 + j * .08), .022, 'steel', 20)
    k.block(-2.02, -.30, -.54, .34)

def fumehood(k):
    k.at(6.52, -2.75, -90); W = 1.8
    cabinet(k, 6.55, -2.75, W, .82, .88, -90, 3, 0); k.at(6.55, -2.75, -90); y = .90
    for sx in (-1, 1): k.box(sx * (W / 2 - .04), y, 0, .08, 1.50, .82, 'white', .008, 'L', seg=1)
    k.box(0, y + 1.50, 0, W, .30, .82, 'white', .008, 'L', seg=1); k.box(0, y, -.39, W - .16, 1.5, .03, 'offwhite', .003, 'L', seg=1); k.box(0, y + 1.42, 0, W - .16, .08, .76, 'offwhite', .003, 'L', seg=1)
    k.box(0, y + .62, .36, W - .18, .035, .03, 'alu', .005); k.quad((0, y + 1.04, .36), (W / 2 - .09, 0, 0), (0, .40, 0), (0, 0, 1, 1), 'glass'); k.box(0, y + .59, .385, .40, .03, .03, 'steel', .008)
    k.quad((0, y + 1.415, .05), (.55, 0, 0), (0, 0, .07), (0, 0, 1, 1), 'hoodlamp'); k.box(.70, y + 1.56, .412, .24, .16, .01, 'dgrey', .003); k.quad((.70, y + 1.64, .4185), (.10, 0, 0), (0, .055, 0), GF['scr3'], 'screens'); k.quad((-.35, y + 1.65, .4115), (.42, 0, 0), (0, .06, 0), GF['hood'], 'gfx')
    for i in range(4): k.cyl((-.80 + i * .06, y - .10, .41), (-.80 + i * .06, y - .10, .45), .018, ('yellow', 'blue', 'green', 'red')[i], 12)
    k.cyl((0, y + 1.80, -.05), (0, 3.1, -.05), .16, 'alu', 28); [k.cyl((0, y + 1.85 + i * .12, -.05), (0, y + 1.87 + i * .12, -.05), .167, 'alu', 28) for i in range(3)]
    yy = y + .006; flask(k, -.45, yy, .0, .07, .18, 'blue'); flask(k, -.25, yy, -.12, liquid='violet'); beaker(k, -.05, yy, .02, .05, .12, 'yellow'); beaker(k, .10, yy, -.10, .04, .10); beaker(k, .21, yy, .06, .035, .09, 'green'); bottle(k, .45, yy, -.10, 'orange', 'black', .055, .22); bottle(k, .60, yy, -.05, 'trans', 'red', .05, .20); k.box(.36, yy, .16, .24, .06, .22, 'white', .008); k.cyl((.36, yy + .06, .14), (.36, yy + .07, .14), .085, 'ceramic', 28); flask(k, .36, yy + .07, .14, .055, .14, 'teal')
    k.block(6.10, 7, -3.70, -1.80)

def furnace(k):
    k.at(6.52, .35, -90); W = 2.3
    k.box(0, 0, 0, W, .12, .84, 'dgrey', .006, 'L', seg=1); k.box(-.28, .12, 0, 1.74, 1.93, .82, 'white', .012, 'L', seg=1); k.box(.90, .12, 0, .50, 1.93, .82, 'lgrey', .012, 'L', seg=1)
    for i in range(3):
        y = .44 + i * .56; k.box(-.28, y - .20, .415, 1.62, .46, .02, 'offwhite', .006, 'L', seg=1); k.cyl((-.28, y + .03, .40), (-.28, y + .03, .47), .155, 'dsteel', 40); k.cyl((-.28, y + .03, .46), (-.28, y + .03, .49), .135, 'steel', 40); k.cyl((-.28, y + .03, .49), (-.28, y + .03, .4925), .105, 'black', 40, 0)
        k.quad((-.28, y + .03, .4935), (.095, 0, 0), (0, .095, 0), (0, 0, 1, 1), 'glow')
        for a in range(6): t = a * math.pi / 3; k.cyl((-.28 + .145 * math.cos(t), y + .03 + .145 * math.sin(t), .47), (-.28 + .145 * math.cos(t), y + .03 + .145 * math.sin(t), .50), .009, 'black', 6, 0)
        for j in range(8): k.box(-.90, y - .10 + j * .032, .427, .28, .010, .006, 'dgrey', 0)
        for j in range(8): k.box(.34, y - .10 + j * .032, .427, .28, .010, .006, 'dgrey', 0)
        k.quad((-.28, y + .225, .4265), (.16, 0, 0), (0, .018, 0), GF[f'tube{i}'], 'gfx')
        k.box(.90, y - .19, .412, .44, .40, .010, 'dgrey', .003); k.quad((.90, y + .08, .4185), (.17, 0, 0), (0, .085, 0), GF['scr5'], 'screens')
        for j in range(4): k.cyl((.76 + j * .09, y - .09, .415), (.76 + j * .09, y - .09, .43), .018, ('green', 'red', 'yellow', 'blue')[j], 16)
    k.box(0, 2.05, -.05, 2.1, .10, .6, 'brushed', .006); k.cyl((-.4, 2.15, -.1), (-.4, 3.1, -.1), .11, 'alu', 24)
    k.block(6.06, 7, -.84, 1.54)
    # gas cylinders chained to the wall + pipes to the furnace
    for i, (c, z) in enumerate((('cylgrey', 2.35), ('cylblack', 2.72), ('cylblue', 3.09), ('cylgrey', 3.46))):
        k.at(6.72, z, -90); k.lathe(0, .02, 0, [(0, 0), (.112, 0), (.115, .02), (.115, 1.22), (.10, 1.32), (.05, 1.39), (.035, 1.41), (.035, 1.45), (0, 1.45)], c, 32); k.cyl((0, 1.45, 0), (0, 1.55, 0), .016, 'brass', 12); k.cyl((0, 1.55, 0), (0, 1.57, 0), .035, 'green', 16); k.cyl((0, 1.50, 0), (0, 1.50, .10), .014, 'brass', 12)
        for sx in (-.045, .045): k.cyl((sx, 1.53, .08), (sx, 1.53, .105), .028, 'steel', 20); k.quad((sx, 1.53, .1065), (.024, 0, 0), (0, .024, 0), GF['gauge'], 'gfx')
        k.quad((0, .95, .1165), (.05, 0, 0), (0, .07, 0), GF[f'gas{i}'], 'gfx'); k.tube([(0, 1.50, .10), (.05, 1.60, .10), (.05, 2.2 + i * .04, .02), (.05, 2.2 + i * .04, -.24)], .007, 'copper', 8)
    k.at(6.96, 2.9, -90); k.box(0, .92, .02, 1.6, .05, .04, 'yellow', .004); k.box(0, .45, .02, 1.6, .05, .04, 'yellow', .004); k.at(0, 0)
    for i in range(4): k.tube([(6.95, 2.2 + i * .04, 2.40 + i * .37), (6.95, 2.2 + i * .04, 1.7), (6.95, 2.2 + i * .04, .7)], .007, 'copper', 8)
    k.block(6.5, 7, 2.1, 3.7)

def evaporator(k):
    k.at(3.75, 3.86, 180)   # front faces -z
    k.box(0, 0, 0, 1.10, .10, 1.0, 'dgrey', .006, 'L', seg=1); k.box(0, .10, 0, 1.08, .72, .98, 'white', .015, 'V', seg=2); k.box(0, .82, 0, 1.12, .05, 1.02, 'brushed', .008)
    k.box(0, .14, .492, .96, .62, .010, 'offwhite', .004); k.box(.36, .42, .505, .014, .16, .02, 'steel', .005)
    k.box(0, .87, -.02, .72, .74, .70, 'steel', .03, seg=3); k.box(0, .90, .345, .62, .66, .05, 'brushed', .012); k.cyl((0, 1.25, .36), (0, 1.25, .395), .15, 'dsteel', 44); k.cyl((0, 1.25, .395), (0, 1.25, .40), .105, 'black', 40, 0); k.quad((0, 1.25, .4012), (.10, 0, 0), (0, .10, 0), (1, 0, 0, 1), 'glow'); flange(k, 0, 1.25, .385, .165, (0, 0, 1), 'steel', 16)
    for y in (1.0, 1.5): k.box(-.33, y, .36, .08, .05, .06, 'dsteel', .008)
    k.cyl((.29, 1.10, .37), (.29, 1.10, .43), .02, 'black', 16); k.box(.29, 1.09, .43, .03, .16, .025, 'black', .01)
    k.cyl((0, 1.61, -.02), (0, 1.72, -.02), .20, 'steel', 44); flange(k, 0, 1.73, -.02, .24, (0, 1, 0), 'steel', 20); k.cyl((0, 1.74, -.02), (0, 2.02, -.02), .15, 'dsteel', 36); k.box(0, 2.02, -.02, .22, .14, .22, 'black', .02)
    k.cyl((.36, 1.35, -.05), (.56, 1.35, -.05), .07, 'steel', 28); flange(k, .56, 1.35, -.05, .10, (1, 0, 0)); k.cyl((-.36, 1.40, .05), (-.50, 1.40, .05), .045, 'steel', 24); flange(k, -.50, 1.40, .05, .065, (1, 0, 0)); k.cyl((-.51, 1.40, .05), (-.62, 1.40, .05), .03, 'white', 18)
    k.tube([(.10, 2.12, -.10), (.10, 2.5, -.10), (.10, 3.05, -.35)], .035, 'alu', 12); k.tube([(-.10, 2.1, -.05), (-.2, 2.4, -.1), (-.85, 2.35, -.2), (-.95, 1.95, -.25)], .014, 'black', 8); k.tube([(-.06, 2.1, -.05), (-.16, 2.46, -.12), (-.9, 2.42, -.24), (-1.05, 1.95, -.25)], .010, 'orange', 8)
    k.block(3.10, 4.40, 3.28, 4.5)
    for rx in (4.80, 5.45):   # electronics racks
        k.at(rx, 4.05, 180); k.box(0, 0, 0, .60, .08, .80, 'black', .004, 'L', seg=1); k.box(0, .08, -.02, .60, 1.86, .76, 'mgrey', .008, 'L', seg=1); y = .16
        for kind, h in (((2, .18), (0, .18), (1, .14), (3, .27), (1, .14), (2, .09), (0, .18), (1, .14), (3, .27), (2, .09)) if rx < 5 else ((2, .27), (1, .14), (3, .27), (0, .18), (2, .09), (3, .27), (1, .14), (0, .18), (2, .14))): rackpanel(k, 0, y, .36, .50, h, kind); y += h + .004
    k.block(4.46, 5.78, 3.62, 4.5)

def southwall(k):
    k.at(.75, 4.46, 180); k.box(0, .95, 0, 2.46, 1.26, .03, 'alu', .006); k.quad((0, 1.58, .017), (1.20, 0, 0), (0, .60, 0), GF['board'], 'gfx'); k.box(0, .92, .05, 1.8, .02, .09, 'alu', .006)
    for i, c in enumerate(('black', 'blue', 'red', 'green')): k.cyl((-.35 + i * .16, .948, .05), (-.23 + i * .16, .948, .05), .009, c, 12)
    k.box(.55, .94, .05, .13, .035, .05, 'dgrey', .006)
    k.at(-1.55, 4.36, 180); k.box(0, 2.38, 0, 1.0, .30, .23, 'white', .03, 'L', seg=2); k.box(0, 2.385, .10, .88, .03, .05, 'dgrey', .006); k.box(.38, 2.44, .116, .10, .02, .004, 'greenled', 0)   # split AC
    k.at(.75, 4.47, 180); k.quad((0, 2.56, 0), (1.05, 0, 0), (0, .13, 0), GF['banner'], 'gfx')
    k.at(-1.55, 4.485, 180); k.quad((0, 1.62, 0), (.30, 0, 0), (0, .42, 0), GF['poster'], 'gfx')
    k.at(5.9, 4.485, 180); k.quad((.1, 2.3, 0), (.20, 0, 0), (0, .14, 0), GF['exit'], 'gfx')
    k.at(6.985, 1.86, -90); k.quad((0, 1.62, 0), (.15, 0, 0), (0, .20, 0), GF['warn'], 'gfx')
    k.at(6.985, -1.55, -90); k.quad((0, 1.62, 0), (.16, 0, 0), (0, .22, 0), GF['ppe'], 'gfx')

def build():
    k = Kit()
    for f in (shell, partition, gowning, windowbench, island, sem, fumehood, furnace, evaporator, southwall): f(k)
    return k
