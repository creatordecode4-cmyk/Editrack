"""Stage 2 detail parts for the buildings and site. Nothing here blocks the player
unless it says col=True or calls solid()."""
import math
import random

from kit import Kit

rnd = random.Random(7)


class Detail:
    def __init__(self, k: Kit, place):
        self.k, self.place = k, place

    def solid(self, *b):
        self.k.box('COL', *b, vis=False)

    # ------------------------------------------------------------ openings
    def openings(self, axis, face, out, holes, t, leaf='metal', glass=True):
        """Linings for every opening in a wall. Short ones are windows, tall ones are doors."""
        k = self.k
        mid = face - out * t / 2
        for a, b, zb, zt in holes:
            window = zt - zb < 1.6
            wide = b - a > 3
            k.frame('metal' if not window else 'trim', axis, mid, a, b, zb, zt, t + .1, .1, sill=window)
            if window:
                R = lambda p, q, d0, d1: (p, q, *sorted((mid + out * d0, mid + out * d1))) if axis == 'x' else (*sorted((mid + out * d0, mid + out * d1)), p, q)
                k.box('concrete', *R(a - .1, b + .1, t / 2, t / 2 + .12), zb - .1, zb - .02, bevel=.015, col=False)
                n = max(1, round((b - a) / .85))
                for i in range(1, n):
                    c = a + (b - a) * i / n
                    k.box('trim', *R(c - .025, c + .025, -.03, .03), zb + .05, zt - .05, col=False)
                if glass:
                    k.box('glass', *R(a + .05, b - .05, -.006, .006), zb + .05, zt - .05, col=False)
            elif not wide:                               # staff door, folded back flat on the wall
                R = lambda p, q, d0, d1: (p, q, *sorted((face + out * d0, face + out * d1))) if axis == 'x' else (*sorted((face + out * d0, face + out * d1)), p, q)
                w = b - a
                k.box(leaf, *R(a - w - .06, a - .06, .07, .12), zb + .02, zt - .03, bevel=.01, col=False)
                k.fine = True
                k.box('steel', *R(a - w + .04, a - w + .18, .12, .17), zb + 1.0, zb + 1.03, col=False)
                k.box('steel', *R(a - w + .1, a - .2, .12, .125), zb + .1, zb + .35, col=False)
                k.box('trim', *R(a + w * .2, b - w * .2, 0, .16), zt + .12, zt + .2, bevel=.01, col=False)   # door lamp
                k.fine = False

    # ----------------------------------------------------------- warehouse
    def warehouse(self, cat, x0, x1, y0, y1, gate_y, hs, hn, hw, he, frames, F=1.2, E=7.5, R=10.0):
        k = self.k
        ym, t = (y0 + y1) / 2, .25
        s = (R - E) / (ym - y0)
        under = lambda y: R + .01 - s * abs(y - ym)
        gable = lambda y: E + (R - E) * (1 - abs(y - ym) / (ym - y0)) - .02
        C = dict(pitch=.32, depth=.045)
        for face, out, holes in ((y0, -1, hs), (y1, 1, hn)):
            for a, b, z0, z1 in k.spans(x0, x1, F, E, holes):
                k.corrugated(cat, 'x', face + out * .004, a, b, z0, z1, out, **C)
        for face, out, holes in ((x0, -1, hw), (x1, 1, he)):
            for a, b, z0, z1 in k.spans(y0, y1, F, E, holes):
                k.corrugated(cat, 'y', face + out * .004, a, b, z0, gable if z1 == E else z1, out, **C)
        # concrete base, corner and bay flashings
        for face, out in ((y0, -1), (y1, 1)):
            k.band('concrete', 'x', face, out, x0 - .06, x1 + .06, 0, F - .01, proud=.06)
            k.band(cat, 'x', face, out, x0, x1, E - .28, E - .02, proud=.075)
            for x in frames:
                k.band(cat, 'x', face, out, x - .06, x + .06, F, E - .28, proud=.07, bevel=0)
        for face, out in ((x0, -1), (x1, 1)):
            k.band('concrete', 'y', face, out, y0, y1, 0, F - .01, proud=.06)
        for x in (x0, x1):
            for y in (y0, y1):
                k.box(cat, x - .1, x + .1, y - .1, y + .1, F, E, bevel=.02, col=False)
        self.openings('x', y0, -1, hs, t, glass=False)
        self.openings('x', y1, 1, hn, t, glass=False)
        self.openings('y', x0, -1, hw, t, glass=False)
        self.openings('y', x1, 1, he, t, glass=False)
        # roof: standing seams, verge boards, ridge vents, gutters, downpipes, skylights
        for i in range(int((x1 - x0 + .9) / .8) + 1):
            x = x0 - .45 + i * .8
            if x > x1 + .45:
                break
            for ya, yb, za, zb in ((y0 - .6, ym - .3, E - .6 * s, R - .3 * s), (ym + .3, y1 + .6, R - .3 * s, E - .6 * s)):
                k.slope('ROOF', x - .025, x + .025, ya, yb, 'y', za + .2, zb + .2, thick=.06, col=False)
        for x in (x0 - .5, x1 + .5):
            for ya, yb, za, zb in ((y0 - .62, ym, E - .6 * s, R), (ym, y1 + .62, R, E - .6 * s)):
                k.slope(cat, x - .03, x + .03, ya, yb, 'y', za + .22, zb + .22, thick=.34, col=False)
        for f in (.22, .5, .78):
            x = x0 + (x1 - x0) * f
            k.box('ROOF', x - 1.6, x + 1.6, ym - .42, ym + .42, R + .1, R + .42, bevel=.05, col=False)
            k.box('dark', x - 1.5, x + 1.5, ym - .44, ym + .44, R + .16, R + .3, col=False)
        for c, out in ((y0 - .6, -1), (y1 + .6, 1)):
            z = E - .6 * s - .02
            prof = [(0, 0), (.15, 0), (.17, .15), (.155, .15), (.138, .015), (.012, .015), (.012, .16), (0, .16)]
            if out < 0:
                prof = [(-u, v) for u, v in reversed(prof)]
            k.extrude('metal', prof, 'x', x0 - .5, x1 + .5, c - out * .02, z)
            w = y0 if out < 0 else y1
            for x in (x0 + .35, x1 - .35):
                k.tube('metal', [(x, c + out * .06, z + .02), (x, c + out * .06, z - .12), (x, w + out * .14, z - .5), (x, w + out * .14, .12), (x, w + out * .32, .06)], .05, 8)
                k.fine = True
                for h in (2.2, 4.2, 6.0):
                    k.box('metal', x - .07, x + .07, *sorted((w + out * .02, w + out * .2)), h, h + .04, col=False)
                k.fine = False
        for a, b in zip(frames[1::2], frames[2::2]):
            for ya, yb in ((y0 + 3.2, y0 + 6.6), (y1 - 6.6, y1 - 3.2)):
                k.slope('skylight', (a + b) / 2 - .5, (a + b) / 2 + .5, ya, yb, 'y', under(ya) + .165, under(yb) + .165, thick=.18, col=False)
        # steel portal frames, purlins, bracing
        for x in frames:
            for w, d in ((y0 + t, 1), (y1 - t, -1)):
                c0, c1 = sorted((w, w + d * .3))
                k.box('steel', x - .09, x + .09, c0, c0 + .018, F, under(c0) - .15, col=False)
                k.box('steel', x - .09, x + .09, c1 - .018, c1, F, under(c1) - .15, col=False)
                k.box('steel', x - .008, x + .008, c0 + .018, c1 - .018, F, under(c0) - .15, col=False)
                k.box('steel', x - .14, x + .14, c0, c1 + .04, F, F + .02, col=False)
                self.solid(x - .09, x + .09, c0, c1, F, E)
            for ya, yb in ((y0 + t, ym), (ym, y1 - t)):
                a, b = under(ya) - .14, under(yb) - .14
                k.slope('steel', x - .09, x + .09, ya, yb, 'y', a, b, thick=.018, col=False)
                k.slope('steel', x - .008, x + .008, ya, yb, 'y', a - .018, b - .018, thick=.3, col=False)
                k.slope('steel', x - .09, x + .09, ya, yb, 'y', a - .318, b - .318, thick=.018, col=False)
            for w, d in ((y0 + t + .3, 1), (y1 - t - .3, -1)):    # haunches
                z = under(w) - .47
                q = [(0, 0), (1.3 * d, 1.3 * s), (0, -.55)]
                v = [(x + e, w + u, z + h) for e in (-.008, .008) for u, h in q]
                k.solid('steel', v, [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], col=False)
        n = 7
        for i in range(n):
            for sgn in (-1, 1):
                y = ym + sgn * (.35 + i * (ym - y0 - .9) / (n - 1))
                z = under(y) - .14
                k.box('steel', x0 + t, x1 - t, y - .03, y + .03, z, z + .125, col=False)
        for a, b in ((frames[0], frames[1]), (frames[-2], frames[-1])):
            for w in (y0 + t + .1, y1 - t - .1):
                k.tube('steel', [(a, w, F + 3.2), (b, w, E - .8)], .018, 5, caps=False)
                k.tube('steel', [(b, w, F + 3.2), (a, w, E - .8)], .018, 5, caps=False)
        for a, b in zip(frames, frames[1:]):
            for y in (ym - 5.2, ym + 5.2):
                self.place('highbay', (a + b) / 2, y, 5.75)
        # services: sprinkler main with drops, cable tray, conduits
        sy = ym + 2.2
        k.tube('red', [(x0 + .7, y1 - t - .5, F), (x0 + .7, y1 - t - .5, 6.2), (x0 + .7, sy, 6.2), (x1 - .8, sy, 6.2)], .055, 8)
        self.solid(x0 + .6, x0 + .8, y1 - t - .6, y1 - t - .4, F, 4)
        k.fine = True
        for a, b in zip(frames, frames[1:]):
            c = (a + b) / 2
            k.tube('red', [(c, sy, 6.2), (c, sy, 6.0)], .018, 5)
            k.tube('steel', [(c, sy, 6.25), (c, sy, under(sy) - .05)], .008, 4, caps=False)
        k.tube('red', [(x0 + .7, y1 - t - .5, F + 1.1), (x0 + .98, y1 - t - .5, F + 1.1)], .03, 8)
        k.fine = False
        k.box('metal', x0 + t, x1 - t, y0 + t + .32, y0 + t + .62, 5.2, 5.215, col=False)
        for y in (y0 + t + .32, y0 + t + .61):
            k.box('metal', x0 + t, x1 - t, y, y + .01, 5.2, 5.28, col=False)
        # roller shutter: guides, drum housing, partly lowered curtain
        g0, g1 = gate_y - 2.5, gate_y + 2.5
        for y in (g0, g1):
            k.box('metal', x1 - t - .12, x1 - t, y - .08, y + .08, F, F + 4.3, col=False)
        k.box('metal', x1 - t - .62, x1 - t, g0 - .2, g1 + .2, F + 4.2, F + 4.85, bevel=.06, col=False)
        for i in range(5):
            k.box('steel', x1 - t - .07, x1 - t - .03, g0, g1, F + 4.2 - (i + 1) * .11, F + 4.2 - i * .11, bevel=.015, col=False)
        for y in (g0 - .3, g1 + .3):
            self.bollard(x1 + .42, y, F)
            k.box('rubber', x1 + .06, x1 + .2, y - .14, y + .14, F - .5, F - .05, bevel=.02, col=False)
        for y in (g0 - 1.1, g1 + 1.1):                     # wall floodlights
            k.box('dark', x1 + .05, x1 + .34, y - .16, y + .16, F + 4.7, F + 4.9, bevel=.03, col=False)
        # switchboard by the staff door
        yb = y0 + 1.4
        k.box('trim', x1 - t - .22, x1 - t, yb - .35, yb + .35, F + .9, F + 1.9, bevel=.015, col=False)
        k.fine = True
        for d in (-.2, 0, .2):
            k.tube('steel', [(x1 - t - .1, yb + d, F + 1.9), (x1 - t - .1, yb + d, 5.2)], .015, 6, caps=False)
        k.fine = False

    def bollard(self, x, y, z=0.0):
        self.place('bollard', x, y, z)
        self.solid(x - .09, x + .09, y - .09, y + .09, z, z + 1.02)

    # ------------------------------------------------------ perimeter wall
    def perimeter(self, axis, at, a0, a1, out, holes=(), H=3.0, wire=True):
        k = self.k
        rot = {('x', 1): 0, ('x', -1): 180, ('y', -1): 90, ('y', 1): -90}[axis, out]
        for a, b, *_ in k.spans(a0, a1, 0, H, holes):
            for sgn in (-1, 1):
                k.band('perimeter', axis, at + sgn * .15, sgn, a, b, 0, .22, proud=.05, bevel=.02)
            r = (a, b, at - .2, at + .2) if axis == 'x' else (at - .2, at + .2, a, b)
            k.box('perimeter', *r, H - .005, H + .07, bevel=.02, col=False)
            n = max(1, round((b - a) / 3))
            for i in range(n + 1):
                c = min(max(a + (b - a) * i / n, a + .17), b - .17)
                self.place('wall_post', *((c, at) if axis == 'x' else (at, c)), 0, rot)
            if wire:
                k.fine = True
                m = max(1, round((b - a) / 20))
                for i in range(m):
                    p, q = a + (b - a) * i / m, a + (b - a) * (i + 1) / m
                    for d, z in ((.2, 3.36), (.32, 3.49), (.42, 3.6)):
                        c = at + out * d
                        k.tube('steel', [(p, c, z), (q, c, z)] if axis == 'x' else [(c, p, z), (c, q, z)], .009, 3, caps=False)
                k.fine = False

    def fence(self, axis, at, a0, a1, holes=(), H=2.4):
        """Posts and rails for a mesh panel."""
        k = self.k
        P = lambda a, z: (a, at, z) if axis == 'x' else (at, a, z)
        for a, b, *_ in k.spans(a0, a1, 0, H, holes):
            n = max(1, round((b - a) / 2.6))
            for i in range(n + 1):
                c = a + (b - a) * i / n
                k.tube('steel', [P(c, 0), P(c, H + .05)], .032, 6)
            for z in (.08, H):
                k.tube('steel', [P(a, z), P(b, z)], .022, 6)

    def gate(self, x, y0, y1, H=2.6):
        k = self.k
        ym = (y0 + y1) / 2
        for a, b in ((y0 + .05, ym - .04), (ym + .04, y1 - .05)):
            k.tube('metal', [(x, a, .12), (x, b, .12), (x, b, H), (x, a, H), (x, a, .12)], .04, 6, caps=False)
            k.tube('metal', [(x, a, 1.35), (x, b, 1.35)], .03, 6, caps=False)
            for i in range(1, 4):
                c = a + (b - a) * i / 4
                k.tube('metal', [(x, c, .12), (x, c, H)], .022, 6, caps=False)
            k.tube('metal', [(x, a, .12), (x, b, 1.35)], .022, 6, caps=False)
            k.box('fence', x - .004, x + .004, a, b, .12, H, col=False)
        k.box('metal', x - .06, x + .06, ym - .12, ym + .12, 1.2, 1.5, bevel=.015, col=False)

    # -------------------------------------------------------------- kerbs
    def kerb(self, axis, at, a0, a1, w=.16, h=.13, step=2.0, z=0.0):
        k = self.k
        n = max(1, round((a1 - a0) / step))
        for i in range(n):
            a, b = a0 + (a1 - a0) * i / n + .006, a0 + (a1 - a0) * (i + 1) / n - .006
            r = (a, b, at - w / 2, at + w / 2) if axis == 'x' else (at - w / 2, at + w / 2, a, b)
            k.box('kerb', *r, z - .02, z + h, bevel=.03, col=False)
        self.solid(*((a0, a1, at - w / 2, at + w / 2) if axis == 'x' else (at - w / 2, at + w / 2, a0, a1)), z, z + h)

    # ------------------------------------------------------------- office
    def office(self, X0, X1, Y0, Y1, G, U, T, hs, hn, hw, he):
        k = self.k
        top = T + .6
        for axis, face, out, a, b, h in (('x', Y0, -1, X0, X1, hs), ('x', Y1, 1, X0, X1, hn), ('y', X0, -1, Y0, Y1, hw), ('y', X1, 1, Y0, Y1, he)):
            self.openings(axis, face, out, h, .25, leaf='metal')
            k.band('concrete', axis, face, out, a - .04, b + .04, G, G + .45, proud=.04, holes=h, bevel=.015)
            k.band('concrete', axis, face, out, a - .06, b + .06, U - .32, U - .1, proud=.07, holes=[q for q in h if q[2] < U - .2 < q[3]], bevel=.02)
            r = (a - .1, b + .1, face - .16 - out * .09, face + .16 - out * .09) if axis == 'x' else (face - .16 - out * .09, face + .16 - out * .09, a + .07, b - .07)
            k.box('trim', *r, top, top + .09, bevel=.025, col=False)
        for x in (X0, X1):
            for y in (Y0, Y1):
                k.box('office', x - .09, x + .09, y - .09, y + .09, G + .45, top, bevel=.02, col=False)
        # canopies over the ground-floor doors
        for axis, face, out, h in (('x', Y0, -1, hs), ('x', Y1, 1, hn), ('y', X0, -1, hw)):
            for a, b, zb, zt in h:
                if zt - zb > 1.6 and zb < 1:
                    d0, d1 = sorted((face, face + out * 1.1))
                    r = (a - .35, b + .35, d0, d1) if axis == 'x' else (d0, d1, a - .35, b + .35)
                    k.box('concrete', *r, zt + .25, zt + .37, bevel=.025, col=False)
        # downpipes, conduits, split AC units
        for x, y, d in ((X0 + .25, Y1, 1), (X1 - .25, Y0, -1)):
            k.tube('metal', [(x, y + d * .1, top - .5), (x, y + d * .1, G + .12), (x, y + d * .3, G + .04)], .045, 8)
        for y, z in ((-9.2, G + .1), (-9.2, U + .3), (-20.9, G + .1)):
            k.box('trim', X1 + .08, X1 + .46, y - .45, y + .45, z, z + .72, bevel=.02, col=False)
            k.fine = True
            for i in range(6):
                k.box('dark', X1 + .455, X1 + .468, y - .36, y + .2, z + .1 + i * .09, z + .14 + i * .09, col=False)
            k.tube('dark', [(X1 + .2, y + .3, z + .72), (X1 + .2, y + .3, z + 1.1), (X1 - .02, y + .3, z + 1.1)], .025, 6)
            k.fine = False
            if z < 1:
                self.solid(X1, X1 + .46, y - .45, y + .45, G, z + .72)
        # roof plant
        z = T + .2
        for x, y in ((51, -17), (60, -11.5)):
            k.box('trim', x - .9, x + .9, y - .6, y + .6, z + .12, z + 1.0, bevel=.03, col=False)
            k.lathe('dark', x, y, z + 1.0, [(.42, 0), (.42, .06), (.36, .07)], 14)
            for a in (-.6, .6):
                k.box('metal', x + a - .06, x + a + .06, y - .65, y + .65, z, z + .12, col=False)
        for x, y in ((55, -11), (57, -19), (63.5, -18)):
            k.lathe('metal', x, y, z, [(.12, 0), (.12, .5), (.22, .52), (.2, .62), (.02, .72)], 10)
        k.tube('metal', [(51.9, -17, z + .3), (56, -17, z + .3), (56, -11.5, z + .3), (59.1, -11.5, z + .3)], .06, 8)
        k.box('metal', 63.2, 64.2, -11, -10, z, z + .35, bevel=.03, col=False)
        # ceiling lamps, skirting, switches
        for zc in (U - .2, T):
            for x, y in ((49.5, -18.2), (54.5, -18.2), (62, -18.2), (57, -12.2), (63, -12.2)):
                k.box('trim', x - .65, x + .65, y - .09, y + .09, zc - .07, zc - .001, bevel=.012, col=False)
                k.box('lampglow', x - .6, x + .6, y - .06, y + .06, zc - .08, zc - .069, col=False)
        k.fine = True
        for zf, hh in ((G, (hs, hn, hw, he)), (U, (hs, hn, hw, he))):
            f = lambda h: [q for q in h if zf - .1 < q[2] < zf + .2]
            k.band('dark', 'x', Y0 + .25, 1, X0 + .25, X1 - .25, zf, zf + .1, .02, f(hh[0]), 0)
            k.band('dark', 'x', Y1 - .25, -1, X0 + .25, X1 - .25, zf, zf + .1, .02, f(hh[1]), 0)
            k.band('dark', 'y', X0 + .25, 1, Y0 + .25, Y1 - .25, zf, zf + .1, .02, f(hh[2]), 0)
            k.band('dark', 'y', X1 - .25, -1, Y0 + .25, Y1 - .25, zf, zf + .1, .02, f(hh[3]), 0)
        k.fine = False

    def desk(self, x, y, z):
        k = self.k
        k.box('wood', x - .9, x + .9, y - .4, y + .4, z + .73, z + .78, bevel=.01, col=False)
        for a in (-.82, .82):
            for b in (-.34, .34):
                k.box('metal', x + a - .025, x + a + .025, y + b - .025, y + b + .025, z, z + .73, col=False)
        k.box('trim', x + .35, x + .78, y - .35, y + .33, z + .08, z + .7, bevel=.01, col=False)
        k.fine = True
        for i in range(3):
            k.box('dark', x + .47, x + .66, y - .37, y - .35, z + .2 + i * .19, z + .22 + i * .19, col=False)
        k.fine = False
        self.solid(x - .9, x + .9, y - .4, y + .4, z, z + .78)

    # -------------------------------------------------------------- pipes
    def pipe(self, cat, pts, r=.09, brackets=None):
        self.k.tube(cat, pts, r, 10)
        if brackets:                                     # flanges along straight runs
            for a, b in zip(pts, pts[1:]):
                l = math.dist(a, b)
                for i in range(1, int(l / brackets) + 1):
                    f = i * brackets / l
                    if f > .97:
                        continue
                    c = [p + (q - p) * f for p, q in zip(a, b)]
                    d = [(q - p) / l * .03 for p, q in zip(a, b)]
                    self.k.tube(cat, [tuple(p - q for p, q in zip(c, d)), tuple(p + q for p, q in zip(c, d))], r * 1.5, 10)

    def trestle(self, x, y, h, w=1.0):
        k = self.k
        for d in (-w / 2, w / 2):
            k.box('metal', x + d - .07, x + d + .07, y - .07, y + .07, 0, h, col=False)
            k.box('concrete', x + d - .22, x + d + .22, y - .22, y + .22, 0, .2, bevel=.03, col=False)
        k.box('metal', x - w / 2 - .15, x + w / 2 + .15, y - .07, y + .07, h, h + .14, col=False)
        k.tube('metal', [(x - w / 2, y, .5), (x + w / 2, y, h - .3)], .025, 5, caps=False)
        k.tube('metal', [(x + w / 2, y, .5), (x - w / 2, y, h - .3)], .025, 5, caps=False)
        self.solid(x - w / 2 - .1, x + w / 2 + .1, y - .1, y + .1, 0, h)

    # ------------------------------------------------------------- bridge
    def bridge(self, B0, B1, BZ, piers, gaps):
        k = self.k
        for x in (B0 + 1.4, (B0 + B1) / 2, B1 - 1.4):
            k.ibeam('metal', 'y', -260, 260, x, BZ - 1.6, .5, 1.2, .05)
            for y in piers:
                k.box('dark', x - .3, x + .3, y - .3, y + .3, BZ - 1.68, BZ - 1.6, col=False)
        for i in range(-24, 25):                          # stiffeners and cross frames
            y = i * 4
            for x in (B0 + 1.4, (B0 + B1) / 2, B1 - 1.4):
                k.box('metal', x - .22, x + .22, y - .015, y + .015, BZ - 1.55, BZ - .45, col=False)
            if i % 2 == 0:
                for a, b in ((B0 + 1.4, (B0 + B1) / 2), ((B0 + B1) / 2, B1 - 1.4)):
                    k.tube('metal', [(a, y, BZ - 1.5), (b, y, BZ - .5)], .045, 5, caps=False)
                    k.tube('metal', [(b, y, BZ - 1.5), (a, y, BZ - .5)], .045, 5, caps=False)
        for y in piers:
            k.box('bridge', B0 + .3, B1 - .3, y - 1, y + 1, BZ - 2.6, BZ - 1.68, bevel=.12, col=False)
            for x in (B0 + 2, B1 - 2):
                k.lathe('bridge', x, y, -5, [(.95, 0), (.95, BZ + 2.4)], 16)
                if abs(y) < 62:
                    k.box('concrete', x - 1.3, x + 1.3, y - 1.3, y + 1.3, -.2, .22, bevel=.06, col=False)
        for x, s in ((B0, -1), (B1, 1)):                 # deck edge, handrail on the parapet
            k.box('bridge', x - .12, x + .12, -260, 260, BZ - .5, BZ - .38, col=False)
            edges = [-100] + [v for g in (gaps if s > 0 else []) for v in g] + [100]
            c = x - s * .15
            for a, b in zip(edges[::2], edges[1::2]):
                k.box('bridge', c - .2, c + .2, a, b, BZ + 1.1, BZ + 1.18, bevel=.025, col=False)
                n = round((b - a) / 4)
                for i in range(n + 1):
                    y = min(max(a + (b - a) * i / n, a + .1), b - .1)
                    k.box('metal', c - .03, c + .03, y - .03, y + .03, BZ + 1.18, BZ + 1.4, col=False)
                k.tube('metal', [(c, a, BZ + 1.42), (c, b, BZ + 1.42)], .035, 6)
        for y in piers:                                   # expansion joints
            if abs(y) < 100:
                k.box('dark', B0 + .3, B1 - .3, y - .06, y + .06, BZ, BZ + .012, col=False)
                k.tube('metal', [(B1 + .1, y + 1.6, BZ - .2), (B1 + .1, y + 1.6, BZ - 2.2)], .06, 8)

    # ------------------------------------------------ river works and rocks
    def rocks(self, x0, x1, y0, y1, height, per_m2=.17):
        for _ in range(int((x1 - x0) * abs(y1 - y0) * per_m2)):
            x, y = rnd.uniform(x0, x1), rnd.triangular(min(y0, y1), max(y0, y1))
            s = rnd.uniform(.7, 1.9)
            self.place(rnd.choice(('rock_a', 'rock_b')), x, y, height(y) - .05 * s, rnd.uniform(0, 360),
                       (s, s * rnd.uniform(.8, 1.2), s * rnd.uniform(.7, 1.15)), tint=rnd.uniform(.72, 1.08))

    def pole(self, x, y, to):
        """Timber power pole with transformer and sagging wires to a roof point."""
        k = self.k
        k.lathe('wood', x, y, -.3, [(.17, 0), (.11, 9.8)], 8)
        k.box('wood', x - .06, x + .06, y - 1.1, y + 1.1, 8.7, 8.84, col=False)
        k.lathe('trim', x - .42, y, 6.9, [(.24, 0), (.26, .05), (.26, .8), (.18, .92)], 12)
        k.box('metal', x - .2, x, y - .1, y + .1, 7.1, 7.6, col=False)
        for d in (-1, 0, 1):
            k.lathe('trim', x, y + d, 8.84, [(.04, 0), (.05, .06), (.03, .16)], 8)
            a, b = (x, y + d, 9.0), (to[0], to[1] + d * .35, to[2])
            pts = [tuple(p + (q - p) * t for p, q in zip(a, b)) for t in (0, .2, .4, .6, .8, 1)]
            pts = [(p[0], p[1], p[2] - 1.1 * 4 * t * (1 - t)) for p, t in zip(pts, (0, .2, .4, .6, .8, 1))]
            k.tube('dark', pts, .014, 3, caps=False)
