"""Reusable props, modelled once and placed many times (GPU instancing).

Each asset has levels of detail. Origin is the centre of the footprint at ground level,
length runs along x. Colours are vertex colours; instances can tint them.
"""
import math
import random

from kit import Kit

WHITE, DARK, STEEL, CASTING = 'f2f2f2', '3a3d40', '8d949a', 'b4b4b4'
CON, WOOD, WOOD2 = 'b5b1a8', 'b08d5b', '9a7848'
YEL, RUBBER = 'd9aa1c', '2b2c2e'


def container(L, level, open_=False):
    k = Kit()
    W, H = 2.438, 2.591
    x, y = L / 2, W / 2
    if level == 2:
        k.box(WHITE, -x, x, -y, y, 0, H)
        return k
    # frame
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(WHITE, *sorted((sx * x, sx * (x - .15))), *sorted((sy * y, sy * (y - .11))), .11, H - .11)
        if not open_:
            k.box(WHITE, *sorted((sx * x, sx * (x - .1))), -y + .11, y - .11, 0.02, .17)
        k.box(WHITE, *sorted((sx * x, sx * (x - .1))), -y + .11, y - .11, H - .14, H - .01)
    for sy in (-1, 1):
        k.box(WHITE, -x + .15, x - .15, *sorted((sy * y, sy * (y - .07))), 0.02, .17)
        k.box(WHITE, -x + .15, x - .15, *sorted((sy * y, sy * (y - .07))), H - .08, H - .01)
    if level == 1:
        t = .05
        for sy in (-1, 1):
            k.box(WHITE, -x + .1, x - .1, *sorted((sy * (y - .02), sy * (y - .02 - t))), .1, H - .05)
        k.box(WHITE, -x + .1, x - .1, -y + .05, y - .05, H - .07, H - .02)
        k.box(WOOD2 if open_ else WHITE, -x + .1, x - .1, -y + .05, y - .05, .05, .12)
        if not open_:
            for sx in (-1, 1):
                k.box(WHITE, *sorted((sx * (x - .03), sx * (x - .08))), -y + .1, y - .1, .15, H - .1)
        return k
    for sx in (-1, 1):                                    # corner castings
        for sy in (-1, 1):
            for z in (0, H - .118):
                k.box(CASTING, *sorted((sx * (x + .004), sx * (x - .174))), *sorted((sy * (y + .004), sy * (y - .158))),
                      z, z + .118 + (.003 if z else 0), bevel=.012 if not z else 0)
    for sy in (-1, 1):
        k.corrugated(WHITE, 'x', sy * (y - .045), -x + .15, x - .15, .17, H - .08, sy, pitch=.278, depth=.036, flat=.26)
        if open_:
            k.corrugated(WHITE, 'x', sy * (y - .05), -x + .15, x - .15, .12, H - .08, -sy, pitch=.278, depth=.03, flat=.26)
    k.box(WHITE, -x + .1, x - .1, -y + .06, y - .06, H - .06, H - .03)
    n = round((L - .5) / .42)                             # pressed roof ribs
    for i in range(n):
        c = -x + .4 + i * (L - .8) / (n - 1)
        k.box(WHITE, c - .09, c + .09, -y + .12, y - .12, H - .03, H - .012)
    k.box(WOOD2 if open_ else DARK, -x + .08, x - .08, -y + .05, y - .05, .05, .12)
    if open_:
        return k
    k.corrugated(WHITE, 'y', -x + .06, -y + .11, y - .11, .17, H - .14, -1, pitch=.278, depth=.036, flat=.26)
    # double doors on the +x end
    for sy in (-1, 1):
        a, b = sorted((sy * .012, sy * (y - .12)))
        k.box(WHITE, x - .09, x - .045, a, b, .18, H - .15)
        for z0, z1 in ((.3, .82), (.94, 1.46), (1.58, 2.3)):
            k.box(WHITE, x - .05, x - .025, a + .09, b - .09, z0, z1, bevel=.02)
        for f in (.28, .74):                              # lock rods, cams and handles
            c = a + (b - a) * f
            k.tube(STEEL, [(x + .0, c, .1), (x + .0, c, H - .08)], .017, 6, caps=False)
            for z in (.2, H - .2):
                k.box(STEEL, x - .03, x + .025, c - .05, c + .05, z - .035, z + .035)
            y0, y1 = (c - .02, c + .34) if f < .5 else (c - .34, c + .02)
            k.box(STEEL, x - .02, x + .02, y0, y1, 1.05, 1.085)
        h = sy * (y - .1)
        for z in (.4, .95, 1.55, 2.15):
            k.box(CASTING, x - .06, x - .01, h - .05, h + .05, z - .06, z + .06)
    return k


def jersey(level):
    k = Kit()
    p = [(-.3, 0), (.3, 0), (.3, .08), (.17, .34), (.1, 1.06), (.06, 1.1), (-.06, 1.1), (-.1, 1.06), (-.17, .34), (-.3, .08)]
    k.extrude(CON, p, 'x', -1.485, 1.485)
    if level == 0:
        for s in (-1, 1):
            for z in (.3, .8):                            # joining loops
                k.tube(STEEL, [(s * 1.48, -.05, z), (s * 1.53, -.05, z), (s * 1.53, .05, z), (s * 1.48, .05, z)], .012, 5)
            k.box(DARK, s * .8 - .22, s * .8 + .22, -.302, .302, -.001, .075)  # fork pockets
            k.box(STEEL, s * .8 - .05, s * .8 + .05, -.015, .015, 1.1, 1.14)
    return k


def twall(level):
    """1.5 m precast blast wall module."""
    k = Kit()
    if level:
        k.box(CON, -.74, .74, -.15, .15, .25, 2.3)
        k.box(CON, -.74, .74, -.55, .55, 0, .25)
        return k
    k.box(CON, -.74, .74, -.55, .55, 0, .22, bevel=.035)
    k.extrude(CON, [(-.3, .2), (.3, .2), (.15, .42), (.12, 2.26), (.08, 2.3), (-.08, 2.3), (-.12, 2.26), (-.15, .42)], 'x', -.735, .735)
    for s in (-.4, .4):
        k.tube(STEEL, [(s - .06, 0, 2.28), (s - .06, 0, 2.36), (s + .06, 0, 2.36), (s + .06, 0, 2.28)], .012, 5)
        k.box(DARK, s - .035, s + .035, -.17, .17, 1.4, 1.47)                  # form tie holes
    return k


def crate(level):
    """1 x 1 x 1 m, scaled per instance."""
    k = Kit()
    if level:
        k.box(WOOD, -.5, .5, -.5, .5, 0, 1)
        return k
    k.box(WOOD2, -.47, .47, -.47, .47, .09, .97)
    for a in (-.42, 0, .42):
        k.box(WOOD2, -.5, .5, a - .05, a + .05, 0, .08)
    w = .09
    for s in (-1, 1):
        for z0, z1 in ((.08, .08 + w), (1 - w, 1)):
            k.box(WOOD, -.5, .5, *sorted((s * .5, s * .46)), z0, z1)
            k.box(WOOD, *sorted((s * .5, s * .46)), -.46, .46, z0, z1)
        for t in (-1, 1):
            k.box(WOOD, *sorted((t * .5, t * (.5 - w))), *sorted((s * .497, s * .46)), .17, 1 - w)
            k.box(WOOD, *sorted((s * .497, s * .46)), *sorted((t * .46, t * (.46 - w))), .17, 1 - w)
        q = [(-.41, .17), (-.31, .17), (.41, .83), (.41, .91), (.31, .91), (-.41, .25)]    # diagonal brace
        k.extrude(WOOD, q, 'y', *sorted((s * .465, s * .49)))
        k.extrude(WOOD, q, 'x', *sorted((s * .465, s * .49)))
    for a in (-.31, 0, .31):
        k.box(WOOD, -.46, .46, a - .14, a + .14, .97, .99)
    return k


def pallet(level):
    k = Kit()
    if level:
        k.box(WOOD, -.6, .6, -.4, .4, 0, .14)
        return k
    for a in (-.35, 0, .35):
        k.box(WOOD2, -.6, .6, a - .05, a + .05, .02, .12)
    for i in range(6):
        c = -.55 + i * .22
        k.box(WOOD, c - .05, c + .05, -.4, .4, .12, .143)
    return k


def load(level):
    """Wrapped goods on a pallet, 1.2 x 0.8 x 1 m."""
    k = pallet(level)
    k.box('c9c2b2', -.57, .57, -.38, .38, .143, 1, bevel=0 if level else .03)
    if not level:
        for x in (-.28, .28):
            k.box(DARK, x - .012, x + .012, -.384, .384, .14, 1.004)
    return k


def rack_frame(level):
    k = Kit()
    for y in (-.6, .6):
        k.box('4c6a86', -.05, .05, y - .045, y + .045, 0, 4.2)
        if not level:
            k.box(DARK, -.09, .09, y - .08, y + .08, 0, .012)
    if not level:
        for i in range(5):
            a, b = (-.58, .58) if i % 2 else (.58, -.58)
            k.tube('4c6a86', [(0, a, .25 + i * .78), (0, b, .25 + (i + 1) * .78)], .018, 4)
    return k


def rack_bay(level):
    """1 m long between two frames, scaled to the bay length."""
    k = Kit()
    for z in (.2, 1.65, 3.1):
        if level:
            k.box('c56a2a', -.5, .5, -.6, .6, z - .1, z + .02)
            continue
        for y in (-.6, .6):
            k.box('c56a2a', -.5, .5, y - .025, y + .025, z - .11, z)
        k.box(STEEL, -.5, .5, -.56, .56, z - .01, z + .02)
    return k


def lamp(level):
    k = Kit()
    if level:
        k.box(STEEL, -.07, .07, -.07, .07, 0, 9)
        k.box(STEEL, -.75, .75, -.14, .14, 9, 9.16)
        return k
    k.box(CON, -.28, .28, -.28, .28, 0, .3, bevel=.04)
    k.lathe(STEEL, 0, 0, .3, [(.16, 0), (.16, .03), (.11, .04), (.06, 8.75)], 8)
    k.tube(STEEL, [(-.5, 0, 9.02), (.5, 0, 9.02)], .035, 6)
    for s in (-1, 1):
        k.box(DARK, *sorted((s * .42, s * .92)), -.17, .17, 8.98, 9.1, bevel=.03)
        k.box('fff6dc', *sorted((s * .47, s * .87)), -.13, .13, 8.965, 8.985)
    k.box(DARK, -.09, .09, .06, .13, 1.0, 1.5)
    return k


def bollard(level):
    k = Kit()
    n = 5 if level else 12
    k.lathe(YEL, 0, 0, 0, [(.085, 0), (.085, .95), (.07, 1.0), (.03, 1.02)], n)
    if not level:
        k.lathe(DARK, 0, 0, 0, [(.13, 0), (.13, .015), (.088, .03)], n)
        k.lathe(DARK, 0, 0, .72, [(.0865, 0), (.0865, .1)], n)
    return k


def drum(level):
    k = Kit()
    if level:
        k.lathe(WHITE, 0, 0, 0, [(.29, 0), (.29, .88)], 8)
        return k
    k.lathe(WHITE, 0, 0, 0, [(.29, 0), (.3, .01), (.3, .03), (.285, .04), (.285, .28), (.3, .3), (.285, .32), (.285, .56), (.3, .58),
                             (.285, .6), (.285, .84), (.3, .86), (.3, .88), (.28, .88), (.28, .862)], 16)
    k.lathe(STEEL, .17, 0, .862, [(.035, 0), (.035, .015)], 8)
    return k


def rock(level, seed):
    rnd = random.Random(seed)
    k = Kit()
    p = (1 + 5 ** .5) / 2
    v = [(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    if level == 0:
        mid, g = {}, []
        def m(a, b):
            e = (min(a, b), max(a, b))
            if e not in mid:
                mid[e] = len(v)
                v.append(tuple((i + j) / 2 for i, j in zip(v[a], v[b])))
            return mid[e]
        for a, b, c in f:
            x, y, z = m(a, b), m(b, c), m(c, a)
            g += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        f = g
    # cut a sphere with random planes: gives flat broken faces like quarried stone
    planes = []
    for _ in range(9):
        d = [rnd.gauss(0, 1) for _ in range(3)]
        l = math.sqrt(sum(c * c for c in d))
        planes.append(([c / l for c in d], rnd.uniform(.62, .9)))
    out = []
    for q in v:
        l = math.sqrt(sum(c * c for c in q))
        q = [c / l for c in q]
        for n, d in planes:
            e = sum(a * b for a, b in zip(q, n))
            if e > d:
                q = [a - b * (e - d) for a, b in zip(q, n)]
        out.append((q[0] * .5, q[1] * .4, q[2] * .33 + .12))
    k.mesh('a5a39d', out, f)
    return k


def mooring(level):
    k = Kit()
    k.lathe(DARK, 0, 0, 0, [(.32, 0), (.32, .05), (.17, .08), (.14, .34), (.25, .44), (.25, .52), (.12, .57)], 14)
    return k


def grate(level):
    """1 x 0.3 m drain cover."""
    k = Kit()
    if level:
        k.box(DARK, -.5, .5, -.15, .15, 0, .012)
        return k
    k.box('16181a', -.5, .5, -.13, .13, 0, .004)
    for y in (-.14, .14):
        k.box(STEEL, -.5, .5, y - .015, y + .015, 0, .016)
    for i in range(12):
        c = -.46 + i * .0836
        k.box(STEEL, c - .014, c + .014, -.125, .125, 0, .013)
    return k


def wall_post(level):
    """Perimeter wall post with an angled barbed-wire arm leaning towards +y."""
    k = Kit()
    k.box(CON, -.17, .17, -.21, .21, 0, 3.12, bevel=0 if level else .03)
    if not level:
        k.lathe(CON, 0, 0, 3.12, [(.235, 0), (.02, .09)], 4, smooth=False)
        k.tube(STEEL, [(0, .1, 3.05), (0, .1, 3.25), (0, .42, 3.6)], .02, 5)
    return k


def highbay(level):
    k = Kit()
    k.lathe('fff6dc', 0, 0, 0, [(.2, .02), (.2, .021)], 10)
    k.lathe(DARK, 0, 0, 0, [(.24, 0), (.23, .02), (.11, .16), (.08, .3), (.02, .32)], 10)
    k.tube(DARK, [(0, 0, .3), (0, 0, 1.1)], .008, 4, caps=False)
    return k


# name: (builder per level, distances in metres where each level ends)
ASSETS = {
    'container20': ([lambda l=l: container(6.06, l) for l in range(3)], [24, 70, 900]),
    'container40': ([lambda l=l: container(12.19, l) for l in range(3)], [26, 75, 900]),
    'open20': ([lambda l=l: container(6.06, l, True) for l in range(2)], [24, 900]),
    'open40': ([lambda l=l: container(12.19, l, True) for l in range(2)], [26, 900]),
    'jersey': ([lambda l=l: jersey(l) for l in range(2)], [18, 900]),
    'twall': ([lambda l=l: twall(l) for l in range(2)], [24, 900]),
    'crate': ([lambda l=l: crate(l) for l in range(2)], [22, 400]),
    'pallet': ([lambda l=l: pallet(l) for l in range(2)], [16, 120]),
    'load': ([lambda l=l: load(l) for l in range(2)], [16, 120]),
    'rack_frame': ([lambda l=l: rack_frame(l) for l in range(2)], [22, 120]),
    'rack_bay': ([lambda l=l: rack_bay(l) for l in range(2)], [22, 120]),
    'lamp': ([lambda l=l: lamp(l) for l in range(2)], [40, 900]),
    'bollard': ([lambda l=l: bollard(l) for l in range(2)], [16, 160]),
    'drum': ([lambda l=l: drum(l) for l in range(2)], [16, 160]),
    'rock_a': ([lambda l=l: rock(l, 3) for l in range(2)], [40, 400]),
    'rock_b': ([lambda l=l: rock(l, 11) for l in range(2)], [40, 400]),
    'mooring': ([lambda: mooring(0)], [160]),
    'grate': ([lambda l=l: grate(l) for l in range(2)], [9, 60]),
    'wall_post': ([lambda l=l: wall_post(l) for l in range(2)], [30, 900]),
    'highbay': ([lambda: highbay(0)], [70]),
}
