"""Small geometry kit: collects convex solids and flat quads per category.

Units are metres, Z is up. Every primitive can be visual, collision, or both,
so stairs can look like steps but collide like a smooth ramp.
"""
import math
from collections import defaultdict

HEXA_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


class Kit:
    def __init__(self):
        self.vis = defaultdict(list)      # category -> [(verts, faces, smooth)]
        self.col = ([], [])
        self.fine = False                  # True: small parts, hidden when far away

    # ---- low level -------------------------------------------------------
    def mesh(self, cat, verts, faces, smooth=False):
        self.vis['FINE_' + cat if self.fine else cat].append((list(verts), list(faces), smooth))

    def _add(self, target, verts, faces):
        vs, fs = target
        o = len(vs)
        vs.extend(verts)
        fs.extend(tuple(o + i for i in f) for f in faces)

    def solid(self, cat, verts, faces, vis=True, col=True):
        """Convex solid; faces are flipped if needed so they point outwards."""
        c = [sum(v[i] for v in verts) / len(verts) for i in range(3)]
        out = []
        for f in faces:
            p = [verts[i] for i in f]
            # Newell normal is safe for faces with collapsed edges
            n = [0, 0, 0]
            for a, b in zip(p, p[1:] + p[:1]):
                n[0] += (a[1] - b[1]) * (a[2] + b[2])
                n[1] += (a[2] - b[2]) * (a[0] + b[0])
                n[2] += (a[0] - b[0]) * (a[1] + b[1])
            m = [sum(q[i] for q in p) / len(p) for i in range(3)]
            d = sum(n[i] * (m[i] - c[i]) for i in range(3))
            out.append(f if d >= 0 else tuple(reversed(f)))
        if vis:
            self.mesh(cat, verts, out)
        if col:
            self._add(self.col, verts, out)

    def hexa(self, cat, bottom, top, **k):
        self.solid(cat, list(bottom) + list(top), HEXA_FACES, **k)

    def flat(self, cat, quad, vis=True, col=False):
        """Upward-facing quad, given counter-clockwise from above."""
        if vis:
            self.mesh(cat, quad, [(0, 1, 2, 3)])
        if col:
            self._add(self.col, quad, [(0, 1, 2, 3)])

    # ---- solids ----------------------------------------------------------
    def box(self, cat, x0, x1, y0, y1, z0, z1, bevel=0, **k):
        assert x1 > x0 and y1 > y0 and z1 > z0, (cat, x0, x1, y0, y1, z0, z1)
        if bevel and k.get('vis', True):
            if k.get('col', True):
                self.box(cat, x0, x1, y0, y1, z0, z1, vis=False)
            return self._chamfer(cat, (x0, y0, z0), (x1, y1, z1), bevel)
        r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        self.hexa(cat, [(x, y, z0) for x, y in r], [(x, y, z1) for x, y in r], **k)

    def _chamfer(self, cat, lo, hi, c):
        """Box with every edge cut at 45 degrees (44 triangles)."""
        c = min(c, *[(h - l) * 0.45 for l, h in zip(lo, hi)])
        vid, verts = {}, []
        for sx in (0, 1):
            for sy in (0, 1):
                for sz in (0, 1):
                    s = (sx, sy, sz)
                    for ax in range(3):          # vertex lying on the face normal to ax
                        v = []
                        for i in range(3):
                            e = 0 if i == ax else c
                            v.append(hi[i] - e if s[i] else lo[i] + e)
                        vid[s, ax] = len(verts)
                        verts.append(tuple(v))
        faces = [tuple(vid[(a, b, d), ax] for ax in range(3)) for a in (0, 1) for b in (0, 1) for d in (0, 1)]
        for ax in range(3):
            o = [i for i in range(3) if i != ax]
            for side in (0, 1):
                def key(p, q):
                    s = [0, 0, 0]; s[ax] = side; s[o[0]] = p; s[o[1]] = q
                    return tuple(s)
                faces.append(tuple(vid[key(p, q), ax] for p, q in ((0, 0), (1, 0), (1, 1), (0, 1))))
            for p in (0, 1):                     # edges running along ax
                for q in (0, 1):
                    def end(t):
                        s = [0, 0, 0]; s[ax] = t; s[o[0]] = p; s[o[1]] = q
                        return tuple(s)
                    faces.append((vid[end(0), o[0]], vid[end(1), o[0]], vid[end(1), o[1]], vid[end(0), o[1]]))
        self.solid(cat, verts, faces, col=False)

    def extrude(self, cat, prof, axis, a0, a1, at=0.0, z=0.0, caps=True):
        """Counter-clockwise (across, up) outline pushed along x or y. May be concave."""
        n = len(prof)
        P = (lambda a, u, v: (a, at + u, z + v)) if axis == 'x' else (lambda a, u, v: (at + u, a, z + v))
        verts = [P(a, u, v) for a in (a0, a1) for u, v in prof]
        faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        if caps:
            faces += [tuple(range(n, 2 * n)), tuple(reversed(range(n)))]
        if axis == 'y':
            faces = [tuple(reversed(f)) for f in faces]
        self.mesh(cat, verts, faces)

    def ibeam(self, cat, axis, a0, a1, at, z, w, h, t=0.02):
        """I-section: w = flange width, h = depth, z = underside."""
        b, i = w / 2, t / 2
        self.extrude(cat, [(-b, 0), (b, 0), (b, t), (i, t), (i, h - t), (b, h - t), (b, h), (-b, h), (-b, h - t), (-i, h - t), (-i, t), (-b, t)], axis, a0, a1, at, z)

    def tube(self, cat, pts, r, n=8, caps=True):
        """Round pipe through points with mitred bends."""
        sub = lambda a, b: tuple(p - q for p, q in zip(a, b))
        dot = lambda a, b: sum(p * q for p, q in zip(a, b))
        def unit(a):
            l = math.sqrt(dot(a, a))
            return tuple(p / l for p in a)
        cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
        d = [unit(sub(b, a)) for a, b in zip(pts, pts[1:])]
        u = unit(cross(d[0], (0, 0, 1) if abs(d[0][2]) < 0.9 else (1, 0, 0)))
        v = cross(d[0], u)
        ring = [tuple(p + r * (math.cos(t) * a + math.sin(t) * b) for p, a, b in zip(pts[0], u, v))
                for t in (2 * math.pi * i / n for i in range(n))]
        verts = list(ring)
        for i in range(1, len(pts)):
            nrm = d[i - 1] if i == len(pts) - 1 else unit(tuple(a + b for a, b in zip(d[i - 1], d[i])))
            ring = [tuple(q + dq * dot(sub(pts[i], p), nrm) / dot(d[i - 1], nrm) for q, dq in zip(p, d[i - 1])) for p in ring]
            verts += ring
        m = len(pts)
        self.mesh(cat, verts, [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i)
                               for a in range(m - 1) for i in range(n)], smooth=True)
        if caps:
            self.mesh(cat, verts[:n] + verts[-n:], [tuple(reversed(range(n))), tuple(range(n, 2 * n))])

    def lathe(self, cat, x, y, z, prof, n=12, smooth=True):
        """(radius, height) outline from bottom to top spun around a vertical axis."""
        verts, faces = [], []
        for r, h in prof:
            verts += [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z + h) for i in range(n)]
        for a in range(len(prof) - 1):
            faces += [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for i in range(n)]
        self.mesh(cat, verts, faces, smooth)
        if prof[-1][0] > 0.001:
            self.mesh(cat, verts[-n:], [tuple(range(n))])

    def corrugated(self, cat, axis, at, a0, a1, z0, z1, out, pitch=0.3, depth=0.04, flat=0.3):
        """Folded sheet. Runs along axis, bulges towards out (+1/-1). z1 may be a function of a."""
        ztop = z1 if callable(z1) else (lambda a: z1)
        s = pitch * (0.5 - flat)                 # sloped part
        steps = [(0, 0), (pitch * flat, 0), (pitch * flat + s, 1), (pitch * 2 * flat + s, 1)]
        def height(a):
            t = a % pitch
            for (p, h), (q, g) in zip(steps, steps[1:] + [(pitch, 0)]):
                if t <= q:
                    return depth * (h + (g - h) * (t - p) / max(q - p, 1e-9))
            return 0
        cuts = [a0]
        for i in range(math.floor(a0 / pitch), math.ceil(a1 / pitch) + 1):
            cuts += [i * pitch + p for p, _ in steps if a0 + 1e-4 < i * pitch + p < a1 - 1e-4]
        cuts.append(a1)
        verts, faces = [], []
        for a in cuts:
            c = at + out * height(a + 1e-7)
            verts += [(a, c, z0), (a, c, ztop(a))] if axis == 'x' else [(c, a, z0), (c, a, ztop(a))]
        flip = (out > 0) == (axis == 'x')
        for i in range(len(cuts) - 1):
            q = (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)
            faces.append(tuple(reversed(q)) if flip else q)
        self.mesh(cat, verts, faces)

    @staticmethod
    def spans(a0, a1, z0, z1, holes):
        """Solid rectangles (a, b, zlo, zhi) left over when holes are cut from a wall."""
        out = []
        holes = [(h[0], h[1], max(h[2], z0), min(h[3], z1)) for h in holes if h[2] < z1 and h[3] > z0]
        cuts = sorted({a0, a1, *[v for h in holes for v in h[:2] if a0 < v < a1]})
        for a, b in zip(cuts, cuts[1:]):
            m, z = (a + b) / 2, z0
            for h in sorted((h for h in holes if h[0] < m < h[1]), key=lambda h: h[2]):
                if h[2] > z:
                    out.append((a, b, z, h[2]))
                z = max(z, h[3])
            if z < z1:
                out.append((a, b, z, z1))
        return out

    def slope(self, cat, x0, x1, y0, y1, axis, za, zb, thick=None, base=None, **k):
        """Top goes from za (low coordinate side) to zb along axis.
        `base` = flat underside height, or `thick` = parallel underside."""
        r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        lo, hi, i = (x0, x1, 0) if axis == 'x' else (y0, y1, 1)
        top = [(p[0], p[1], za + (zb - za) * (p[i] - lo) / (hi - lo)) for p in r]
        if base is not None:
            bot = [(x, y, min(base, z - 0.001)) for x, y, z in top]
        else:
            bot = [(x, y, z - thick) for x, y, z in top]
        self.hexa(cat, bot, top, **k)

    def stairs(self, cat, x0, x1, y0, y1, axis, za, zb, base=None, thick=0.25):
        """Visual steps, smooth ramp collision. Steel ones get thin treads and side plates."""
        steel = cat == 'metal'
        if steel:
            thick, base = 0.05, None
            lo2, hi2 = (y0, y1) if axis == 'x' else (x0, x1)
            for c in (lo2, hi2 - 0.05):
                q = (x0, x1, c, c + 0.05) if axis == 'x' else (c, c + 0.05, y0, y1)
                self.slope(cat, *q, axis, za + 0.06, zb + 0.06, thick=0.3, col=False)
        lo, hi = (x0, x1) if axis == 'x' else (y0, y1)
        n = max(2, round(abs(zb - za) / 0.18))
        d = (hi - lo) / n
        for i in range(n):
            j = i + 1 if zb > za else n - i
            zt = min(za, zb) + abs(zb - za) * j / n
            zl = base if base is not None else zt - thick
            a, b = lo + i * d, lo + (i + 1) * d
            if zt - zl < 0.01:
                continue
            if axis == 'x':
                self.box(cat, a, b, y0, y1, zl, zt, col=False)
            else:
                self.box(cat, x0, x1, a, b, zl, zt, col=False)
        self.slope(cat, x0, x1, y0, y1, axis, za, zb, thick=0.3, vis=False)

    def wall(self, cat, axis, at, a0, a1, z0, z1, t=0.25, holes=(), **k):
        """Straight wall centred on `at`, with rectangular holes (a,b,zb,zt)."""
        for a, b, s0, s1 in self.spans(a0, a1, z0, z1, holes):
            if axis == 'x':
                self.box(cat, a, b, at - t / 2, at + t / 2, s0, s1, **k)
            else:
                self.box(cat, at - t / 2, at + t / 2, a, b, s0, s1, **k)

    def band(self, cat, axis, face, out, a0, a1, z0, z1, proud=0.04, holes=(), bevel=0.012):
        """Thin trim on a wall face, interrupted by openings."""
        lo, hi = sorted((face, face + out * proud))
        for a, b, s0, s1 in self.spans(a0, a1, z0, z1, holes):
            r = (a, b, lo, hi) if axis == 'x' else (lo, hi, a, b)
            self.box(cat, *r, s0, s1, bevel=bevel, col=False)

    def frame(self, cat, axis, at, a, b, zb, zt, depth, w=0.09, sill=False):
        """Door or window lining: jambs and head, optionally a bottom rail."""
        def put(p, q, lo, hi):
            r = (p, q, at - depth / 2, at + depth / 2) if axis == 'x' else (at - depth / 2, at + depth / 2, p, q)
            self.box(cat, *r, lo, hi, bevel=0.01, col=False)
        put(a - w * 0.4, a + w * 0.6, zb, zt)
        put(b - w * 0.6, b + w * 0.4, zb, zt)
        put(a - w * 0.4, b + w * 0.4, zt - w * 0.6, zt + w * 0.4)
        if sill:
            put(a + w * 0.6, b - w * 0.6, zb - w * 0.2, zb + w * 0.6)

    def rail(self, cat, axis, at, a0, a1, za, zb=None, h=1.1, t=0.08):
        """Guard rail that can follow a slope (za at a0, zb at a1)."""
        zb = za if zb is None else zb
        n = max(1, round((a1 - a0) / 2.0))
        z = lambda a: za + (zb - za) * (a - a0) / (a1 - a0)
        def seg(a, b, lo, hi, **k):
            if axis == 'x':
                r = [(a, at - t / 2), (b, at - t / 2), (b, at + t / 2), (a, at + t / 2)]
            else:
                r = [(at - t / 2, a), (at + t / 2, a), (at + t / 2, b), (at - t / 2, b)]
            q = [z(p[0] if axis == 'x' else p[1]) for p in r]
            self.hexa(cat, [(*p, v + lo) for p, v in zip(r, q)], [(*p, v + hi) for p, v in zip(r, q)], **k)
        seg(a0, a1, h - 0.07, h, col=False)
        seg(a0, a1, h * 0.5 - 0.03, h * 0.5 + 0.03, col=False)
        for i in range(n + 1):
            a = min(max(a0 + (a1 - a0) * i / n, a0 + 0.04), a1 - 0.04)
            seg(a - 0.04, a + 0.04, 0, h - 0.07, col=False)
        seg(a0, a1, 0, h, vis=False)


class Floor:
    """Paints non-overlapping rectangles, later paint wins, None = hole."""
    def __init__(self):
        self.r = []

    def paint(self, cat, x0, x1, y0, y1):
        self.r.append((cat, x0, x1, y0, y1))

    def emit(self, kit, z=0.0, playable=(-100, 100, -100, 100)):
        px0, px1, py0, py1 = playable
        xs = sorted({px0, px1, *[v for r in self.r for v in r[1:3]]})
        ys = sorted({py0, py1, *[v for r in self.r for v in r[3:5]]})
        def cat(i, j):
            x, y = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            c = None
            for r in self.r:
                if r[1] < x < r[2] and r[3] < y < r[4]:
                    c = r[0]
            return (c, px0 < x < px1 and py0 < y < py1) if c else None
        nx, ny = len(xs) - 1, len(ys) - 1
        g = [[cat(i, j) for j in range(ny)] for i in range(nx)]
        for i in range(nx):
            for j in range(ny):
                c = g[i][j]
                if not c:
                    continue
                j1 = j
                while j1 + 1 < ny and g[i][j1 + 1] == c:
                    j1 += 1
                i1 = i
                while i1 + 1 < nx and all(g[i1 + 1][q] == c for q in range(j, j1 + 1)):
                    i1 += 1
                for a in range(i, i1 + 1):
                    for b in range(j, j1 + 1):
                        g[a][b] = None
                x0, x1, y0, y1 = xs[i], xs[i1 + 1], ys[j], ys[j1 + 1]
                kit.flat(c[0], [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], col=c[1])
