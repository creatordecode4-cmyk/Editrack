"""Small geometry kit: collects convex solids and flat quads per category.

Units are metres, Z is up. Every primitive can be visual, collision, or both,
so stairs can look like steps but collide like a smooth ramp.
"""
from collections import defaultdict

HEXA_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


class Kit:
    def __init__(self):
        self.vis = defaultdict(lambda: ([], []))
        self.col = ([], [])

    # ---- low level -------------------------------------------------------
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
            self._add(self.vis[cat], verts, out)
        if col:
            self._add(self.col, verts, out)

    def hexa(self, cat, bottom, top, **k):
        self.solid(cat, list(bottom) + list(top), HEXA_FACES, **k)

    def flat(self, cat, quad, vis=True, col=False):
        """Upward-facing quad, given counter-clockwise from above."""
        if vis:
            self._add(self.vis[cat], quad, [(0, 1, 2, 3)])
        if col:
            self._add(self.col, quad, [(0, 1, 2, 3)])

    # ---- solids ----------------------------------------------------------
    def box(self, cat, x0, x1, y0, y1, z0, z1, **k):
        assert x1 > x0 and y1 > y0 and z1 > z0, (cat, x0, x1, y0, y1, z0, z1)
        r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        self.hexa(cat, [(x, y, z0) for x, y in r], [(x, y, z1) for x, y in r], **k)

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
        """Visual steps, smooth ramp collision."""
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
        cuts = sorted({a0, a1, *[h[0] for h in holes], *[h[1] for h in holes]})
        for a, b in zip(cuts, cuts[1:]):
            m = (a + b) / 2
            spans, z = [], z0
            for h in sorted((h for h in holes if h[0] < m < h[1]), key=lambda h: h[2]):
                if h[2] > z:
                    spans.append((z, h[2]))
                z = max(z, h[3])
            if z < z1:
                spans.append((z, z1))
            for s0, s1 in spans:
                if axis == 'x':
                    self.box(cat, a, b, at - t / 2, at + t / 2, s0, s1, **k)
                else:
                    self.box(cat, at - t / 2, at + t / 2, a, b, s0, s1, **k)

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
