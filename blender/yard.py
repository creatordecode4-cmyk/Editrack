"""River logistics yard, 200 x 200 m. x = east, y = north, z = up (metres).

South river | quay | SOUTH LANE | warehouse A | MIDDLE LANE | warehouse B |
NORTH LANE | wall | north river. Bridge runs north-south on the west side,
main gate is on the east side, office sits in the south-east.
"""
from kit import Kit, Floor

k = Kit()
WATER = -3.0
WALL_H = 3.0


def container(x, y, z=0.0, length=6.06, axis='x', cat='container', open_=False):
    """x, y = centre. 6.06 = 20 ft box, 12.19 = 40 ft box."""
    w, h = 2.44, 2.59
    lx, ly = (length, w) if axis == 'x' else (w, length)
    x0, x1, y0, y1 = x - lx / 2, x + lx / 2, y - ly / 2, y + ly / 2
    if not open_:
        k.box(cat, x0, x1, y0, y1, z, z + h)
        return
    t = 0.08
    k.box(cat, x0, x1, y0, y1, z, z + 0.12)
    k.box(cat, x0, x1, y0, y1, z + h - t, z + h)
    if axis == 'x':
        k.box(cat, x0, x1, y0, y0 + t, z + 0.12, z + h - t)
        k.box(cat, x0, x1, y1 - t, y1, z + 0.12, z + h - t)
    else:
        k.box(cat, x0, x0 + t, y0, y1, z + 0.12, z + h - t)
        k.box(cat, x1 - t, x1, y0, y1, z + 0.12, z + h - t)


def stack(x, y, axis='x', length=6.06, cats=('container', 'container3')):
    for i, c in enumerate(cats):
        container(x, y, i * 2.6, length, axis, c)


def jersey(x, y, axis='x', length=3.0):
    """Waist-high concrete barrier."""
    a, b = (length / 2, 0.3) if axis == 'x' else (0.3, length / 2)
    k.box('cover', x - a, x + a, y - b, y + b, 0, 1.1)


def twall(x, y, axis='x', length=3.0):
    """Full-height blast wall with a foot."""
    a, b, f = (length / 2, 0.15, 0.55) if axis == 'x' else (0.15, length / 2, 0.55)
    k.box('cover', x - a, x + a, y - b, y + b, 0.25, 2.3)
    if axis == 'x':
        k.box('cover', x - a, x + a, y - f, y + f, 0, 0.25)
    else:
        k.box('cover', x - f, x + f, y - b, y + b, 0, 0.25)


def crate(x, y, z=0.0, s=1.2, h=1.2):
    k.box('prop', x - s / 2, x + s / 2, y - s / 2, y + s / 2, z, z + h)


def rack(x0, x1, y0, y1, z):
    """Pallet racking: looks open, collides as one block."""
    n = max(1, round((x1 - x0) / 2.7))
    d = (x1 - x0) / n
    for i in range(n + 1):
        x = min(max(x0 + i * d, x0 + 0.06), x1 - 0.06)
        for y in (y0 + 0.06, y1 - 0.06):
            k.box('metal', x - 0.06, x + 0.06, y - 0.06, y + 0.06, z, z + 4.2, col=False)
    for lv in (0.15, 1.6, 3.05):
        k.box('metal', x0, x1, y0, y1, z + lv, z + lv + 0.1, col=False)
        for i in range(n):
            if (i * 7 + int(lv * 10) + int(x0)) % 4:
                k.box('prop', x0 + i * d + 0.35, x0 + (i + 1) * d - 0.35, y0 + 0.12, y1 - 0.12,
                      z + lv + 0.1, z + lv + 1.0 + 0.25 * (i % 2), col=False)
    k.box('metal', x0, x1, y0, y1, z, z + 4.2, vis=False)


def hatch(x0, x1, y0, y1, step=1.2, w=0.14):
    """Yellow no-parking box with diagonal lines."""
    z = 0.02
    def q(a, b, c, d):
        k.flat('marking', [(a, c, z), (b, c, z), (b, d, z), (a, d, z)])
    q(x0, x1, y0, y0 + w); q(x0, x1, y1 - w, y1)
    q(x0, x0 + w, y0 + w, y1 - w); q(x1 - w, x1, y0 + w, y1 - w)
    ix0, ix1, iy0, iy1 = x0 + w, x1 - w, y0 + w, y1 - w
    H = iy1 - iy0
    c = ix0 - H + step / 2
    while c < ix1:                      # line x = c + (y - iy0), clipped to the box
        a = max(c, ix0); b = min(c + H, ix1 - w * 1.4)
        if b - a > 0.3:
            k.flat('marking', [(a, iy0 + a - c, z), (a + w * 1.4, iy0 + a - c, z),
                               (b + w * 1.4, iy0 + b - c, z), (b, iy0 + b - c, z)])
        c += step


def line(x0, x1, y0, y1, cat='marking'):
    k.flat(cat, [(x0, y0, 0.02), (x1, y0, 0.02), (x1, y1, 0.02), (x0, y1, 0.02)])


# ------------------------------------------------------------------ ground
f = Floor()
f.paint('grass', -260, 260, -64, 76)
f.paint('grass', 4, 30, -70, -64)
f.paint('dirt', -100, -78, -64, 76)            # track under the bridge
f.paint('asphalt', -78, 94, -46, 72)
f.paint('asphalt', -78, 18, -62, -46)
f.paint('dirt', 48, 94, 4, 72)                 # container yard
f.paint('concrete', -4, 46, -30, 24)           # central apron
f.paint('concrete', -42, 4, -80, -62)          # quay
f.paint('asphalt', 94, 260, -42, -26)          # access road outside the gate
f.paint(None, 21.7, 25.8, -70, 26)             # drainage channel
f.emit(k, playable=(-100, 100, -80, 76))

# river banks and far shores (backdrop, never reached by the player)
for x0, x1 in ((-260, -42), (30, 260)):
    k.slope('grass', x0, x1, -80, -64, 'y', -3.6, 0, thick=0.5, col=False)
k.slope('grass', -260, 260, 76, 90, 'y', 0, -3.6, thick=0.5, col=False)
k.box('grass', -260, 260, 190, 260, -4, 1.5, col=False)
k.box('grass', -260, 260, -260, -190, -4, 1.5, col=False)
k.flat('water', [(-260, -260, WATER), (260, -260, WATER), (260, 260, WATER), (-260, 260, WATER)])

# --------------------------------------------------------- drainage channel
DZ = -2.2
SLABS = [(-40, -30), (6, 12)]                  # crossings at yard level
k.flat('concrete', [(21.7, -70, DZ), (25.8, -70, DZ), (25.8, 14, DZ), (21.7, 14, DZ)], col=True)
k.slope('concrete', 22, 25.5, 14, 26, 'y', DZ, 0, thick=0.3)
for x0, x1 in ((21.7, 22), (25.5, 25.8)):
    y = -70
    for a, b in SLABS + [(26, 26)]:
        k.box('concrete', x0, x1, y, a, DZ - 0.3, 0.12)
        if b > a:
            k.box('concrete', x0, x1, a, b, DZ - 0.3, -0.2)
        y = b
for a, b in SLABS:
    k.box('concrete', 21.7, 25.8, a, b, -0.2, 0)

# --------------------------------------------------------------------- quay
k.box('concrete', -42.4, 4, -80.4, -80, -5, 0.15)
k.box('concrete', -42.4, -42, -80, -64, -5, 0.15)
k.rail('metal', 'x', -79.8, -42, 4, 0)
k.rail('metal', 'y', -41.8, -80, -62.2, 0)
k.rail('metal', 'y', 3.9, -80, -76, 0)
k.wall('fence', 'y', 4, -69.9, -62.2, 0, 2.4, t=0.08)
k.stairs('concrete', 4, 18, -76, -70, 'x', 0, DZ, base=-5)
k.box('concrete', 18, 30, -76, -70, -5, DZ)
k.box('concrete', 4, 21.7, -70.3, -70, -5, 0.12)
k.box('concrete', 25.8, 30, -70.3, -70, -5, 0.12)
k.box('concrete', 30, 30.3, -76.3, -64, -5, 0.12)
k.rail('metal', 'x', -75.9, 4, 18, 0, DZ)
k.rail('metal', 'x', -75.9, 18, 30, DZ)
jersey(-22, -70); jersey(-8, -73, 'y'); jersey(-34, -74)
crate(-14, -66); crate(-12.7, -66); crate(-13.4, -67.3); crate(26.8, -72.5, DZ)

# ----------------------------------------------------------- perimeter wall
W = dict(z0=0, z1=WALL_H, t=0.3)
k.wall('perimeter', 'y', -78, -62, 72, holes=[(-52, -46, 0, 9), (-2, 10, 0, 9), (54, 60, 0, 9)], **W)
k.wall('perimeter', 'x', -62, -78.15, 18.15, holes=[(-34, -26, 0, 9)], **W)
k.wall('perimeter', 'y', 18, -61.85, -46.15, **W)
k.wall('perimeter', 'x', -46, 17.85, 94.15, **W)
k.wall('perimeter', 'y', 94, -45.85, 71.85, holes=[(-40, -28, 0, 9)], **W)
k.wall('perimeter', 'x', 72, -78.15, 94.15, holes=[(24, 28, 0, 9)], **W)
k.box('metal', 93.95, 94.05, -40, -28, 0.1, 2.6)                       # closed main gate
for y in (-40.4, -27.6):
    k.box('perimeter', 93.6, 94.4, y - 0.4, y + 0.4, 0, 3.4)

# north river pad (dead end with a river view)
k.box('concrete', 14, 38, 76, 88, -5, 0)
f2 = [('x', 87.9, 14, 38), ('y', 14.1, 72.2, 88), ('y', 37.9, 72.2, 88)]
for ax, at, a, b in f2:
    k.rail('metal', ax, at, a, b, 0)
jersey(20, 80); crate(33, 78); crate(33, 79.3)

# equipment pen (mesh fence)
k.wall('fence', 'x', -46, 0, 17.85, 0, 2.4, t=0.08, holes=[(6, 10, 0, 9)])
k.wall('fence', 'y', 0, -61.85, -46, 0, 2.4, t=0.08, holes=[(-56, -53, 0, 9)])
container(4, -58.5, cat='container2'); container(13, -51, axis='y'); crate(3, -49); crate(3, -50.3); crate(16, -58)


# --------------------------------------------------------------- warehouses
def warehouse(name, cat, x0, x1, y0, y1, gate_y, south, north, high_south=(), high_west=()):
    F, E, R = 1.2, 7.5, 10.0                   # floor, eave, ridge
    t = 0.25
    ym = (y0 + y1) / 2
    k.box('floor', x0, x1, y0, y1, 0, F)
    D = lambda c: (c - 0.75, c + 0.75, F, F + 2.3)
    k.wall(cat, 'x', y0 + 0.125, x0, x1, F, E, t,
           holes=[D(c) for c in south] + list(high_south))
    k.wall(cat, 'x', y1 - 0.125, x0, x1, F, E, t, holes=[D(c) for c in north])
    yi0, yi1 = y0 + t, y1 - t
    k.wall(cat, 'y', x0 + 0.125, yi0, yi1, F, E, t, holes=[D(ym)] + list(high_west))
    k.wall(cat, 'y', x1 - 0.125, yi0, yi1, F, E, t,
           holes=[(gate_y - 2.5, gate_y + 2.5, F, F + 4.2), D(y0 + 3)])
    for a, b in ((x0, x0 + t), (x1 - t, x1)):  # gable triangles
        v = [(x, y, z) for x in (a, b) for y, z in ((y0, E), (y1, E), (ym, R))]
        k.solid(cat, v, [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    s = (R - E) / (ym - y0)
    k.slope('ROOF', x0 - .5, x1 + .5, y0 - .6, ym, 'y', E - .6 * s + .15, R + .15, thick=.14)
    k.slope('ROOF', x0 - .5, x1 + .5, ym, y1 + .6, 'y', R + .15, E - .6 * s + .15, thick=.14)
    k.box('ROOF', x0 - .5, x1 + .5, ym - .3, ym + .3, R + .05, R + .2)   # ridge cap
    # loading dock: ramp in front of the shutter, platform by the staff door
    g0, g1 = gate_y - 4, gate_y + 4
    k.slope('concrete', x1, x1 + 12, g0, g1, 'x', F, 0, base=-0.01)
    p0 = y0 + 0.5
    k.box('concrete', x1, x1 + 4, p0, g0, 0, F)
    k.stairs('concrete', x1 + 4, x1 + 6.4, p0, p0 + 2, 'x', F, 0, base=0)
    k.rail('metal', 'y', x1 + 3.9, p0 + 2, g0, F)
    k.rail('metal', 'x', p0 + 0.05, x1, x1 + 4, F)
    k.rail('metal', 'x', g1 - 0.05, x1, x1 + 12, F, 0)
    # rear door straight out, side doors with a stoop and steps along the wall
    k.box('concrete', x0 - 1.6, x0, ym - 1, ym + 1, 0, F)
    k.stairs('concrete', x0 - 4, x0 - 1.6, ym - 1, ym + 1, 'x', 0, F, base=0)
    for c, side in [(c, -1) for c in south] + [(c, 1) for c in north]:
        a, b = (y0 - 1.6, y0) if side < 0 else (y1, y1 + 1.6)
        k.box('concrete', c - 1, c + 1, a, b, 0, F)
        k.stairs('concrete', c + 1, c + 3.4, a, b, 'x', F, 0, base=0)
        o = a + 0.05 if side < 0 else b - 0.05
        k.rail('metal', 'x', o, c - 1, c + 1, F)
        k.rail('metal', 'x', o, c + 1, c + 3.4, F, 0)
        k.rail('metal', 'y', c - 0.95, a, b, F)


warehouse('A', 'warehouseA', -62, -14, -36, -12, -24, south=[-48], north=[-32])
FZ = 1.2
for x0, x1 in ((-52, -44), (-40, -29)):
    rack(x0, x1, -33.6, -32.3, FZ)
rack(-52, -36, -16.2, -14.9, FZ); rack(-28, -19, -16.2, -14.9, FZ)
rack(-46, -38, -28.6, -27.3, FZ); rack(-32, -24, -21, -19.7, FZ)
crate(-35, -24.5, FZ, 1.4, 1.3); crate(-35, -23, FZ, 1.4, 2.2); crate(-49, -23.6, FZ, 1.4, 1.4)
crate(-21, -27.5, FZ, 1.4, 1.2); crate(-19.5, -27.5, FZ, 1.4, 1.2)
k.wall('interior', 'y', -55, -35.75, -28.2, FZ, FZ + 2.8, 0.15, holes=[(-31.5, -30.1, FZ, FZ + 2.2)])
k.wall('interior', 'x', -28.2, -61.75, -54.925, FZ, FZ + 2.8, 0.15, holes=[(-60, -57, FZ + 1, FZ + 2.1)])
k.box('interior', -61.75, -54.925, -35.75, -28.125, FZ + 2.8, FZ + 2.95)
k.box('prop', -60.5, -58.5, -34.8, -34, FZ, FZ + 0.8)

warehouse('B', 'warehouseB', -50, 2, 18, 42, 28, south=[-20], north=[-30, -8],
          high_south=[(-46, -42, 5.4, 6.8)], high_west=[(32, 36, 5.4, 6.8)])
MZ = 4.4                                        # mezzanine at the west end
k.box('interior', -49.75, -38, 18.25, 41.75, MZ - 0.2, MZ)
k.stairs('interior', -38, -32.4, 39.8, 41.5, 'x', MZ, FZ)
k.rail('metal', 'y', -38.05, 18.3, 39.8, MZ)
k.rail('metal', 'x', 39.75, -38, -32.4, MZ, FZ)
for y in (22, 30, 37):
    k.box('metal', -38.4, -38.15, y - .12, y + .12, FZ, MZ - 0.2)
crate(-44, 26, MZ); crate(-41, 35, MZ)
rack(-34, -23, 20.4, 21.7, FZ); rack(-15, -4, 20.4, 21.7, FZ)
rack(-26, -12, 34.2, 35.5, FZ); rack(-34, -26, 29.4, 30.7, FZ)
crate(-19, 27, FZ, 1.4, 1.3); crate(-17.5, 27, FZ, 1.4, 1.3); crate(-18.3, 28.5, FZ, 1.4, 2.2)
crate(-7, 32.5, FZ, 1.4, 1.2); crate(-44, 24, FZ, 1.4, 1.4); crate(-43, 36, FZ, 1.4, 1.4)

# ------------------------------------------------------------------- office
X0, X1, Y0, Y1 = 46, 66, -22, -8
G, U, T = 0.15, 3.6, 7.0
win = lambda c, z, w=1.7: (c - w / 2, c + w / 2, z + 1.0, z + 2.3)
door = lambda c, z, w=1.4: (c - w / 2, c + w / 2, z, z + 2.2)
k.box('floor', X0 - 1.2, X1 + 1.2, Y0 - 1.2, Y1 + 1.2, 0, G)
k.wall('office', 'x', Y0 + .125, X0, X1, G, T + .6,
       holes=[win(48.3, G), door(51.5, G), win(55, G), win(60, G), win(63.6, G),
              win(48.3, U), win(52, U), win(55, U), win(60, U), win(63.6, U)])
k.wall('office', 'x', Y1 - .125, X0, X1, G, T + .6,
       holes=[win(57.5, G), door(60.5, G), win(63.6, G), win(57.5, U), win(60.5, U), win(63.6, U)])
k.wall('office', 'y', X0 + .125, Y0 + .25, Y1 - .25, G, T + .6,
       holes=[win(-19.5, G), door(-12, G), win(-19.5, U), win(-16, U), win(-11.5, U)])
k.wall('office', 'y', X1 - .125, Y0 + .25, Y1 - .25, G, T + .6,
       holes=[win(-18.5, G), win(-11, G), win(-18.5, U), door(-12, U)])
sx0, sx1, hx = 48, 54, 49.6                     # inner stair and its floor opening
i0, i1, j0, j1 = X0 + .25, X1 - .25, Y0 + .25, Y1 - .25
k.box('interior', i0, i1, j0, -10, U - .2, U)
k.box('interior', i0, hx, -10, j1, U - .2, U)
k.box('interior', sx1, i1, -10, j1, U - .2, U)
k.stairs('interior', sx0, sx1, -9.9, j1, 'x', G, U)
k.rail('metal', 'x', -9.95, sx0, sx1, G, U, t=.06)
k.rail('metal', 'x', -10.05, hx, sx1, U)
k.rail('metal', 'y', hx - .05, -10, j1, U)
k.wall('interior', 'x', -14.5, i0, i1, G, U - .2, .15, holes=[door(51.5, G), door(62, G)])
k.wall('interior', 'y', 57.8, j0, -14.575, G, U - .2, .15)
k.wall('interior', 'x', -14.5, i0, i1, U, T, .15, holes=[door(52, U), door(61, U)])
k.wall('interior', 'y', 57.8, j0, -14.575, U, T, .15, holes=[door(-18, U)])
k.box('ROOF', i0, i1, j0, j1, T, T + .2)
for x, y, z in ((49, -19, G), (62, -19, G), (49.5, -17.5, U), (62, -19.5, U)):
    k.box('prop', x - .9, x + .9, y - .4, y + .4, z, z + .78)
# outside steel stair on the east face
k.box('metal', X1, X1 + 1.6, -13, -11, U - .15, U)
k.stairs('metal', X1 + .1, X1 + 1.5, -19, -13, 'y', G, U)
k.rail('metal', 'y', X1 + 1.55, -19, -13, G, U)
k.rail('metal', 'y', X1 + 1.55, -13, -11, U)
k.rail('metal', 'x', -11.05, X1, X1 + 1.6, U)

# ------------------------------------------------------------------- bridge
B0, B1, BZ = -97, -87, 7.0
k.box('bridge', B0, B1, -260, 260, BZ - .4, BZ)
for x in (-95.5, -92, -88.5):
    k.box('metal', x - .2, x + .2, -260, 260, BZ - 1.6, BZ - .4, col=False)
for y in range(-240, 241, 32):
    k.box('bridge', B0 + .3, B1 - .3, y - 1, y + 1, BZ - 2.6, BZ - 1.6)
    for x in (-95, -89):
        k.box('bridge', x - .9, x + .9, y - .9, y + .9, -5, BZ - 2.6)
TOW = [-44, 44]                                 # stair towers start here
par = dict(z0=BZ, z1=BZ + 1.1, t=.3)
k.wall('bridge', 'y', B0 + .15, -260, 260, **par)
k.wall('bridge', 'y', B1 - .15, -260, 260, holes=[(a - 2, a, 0, 99) for a in TOW], **par)
for a in TOW:
    m = BZ / 2
    k.stairs('metal', -84.4, -82.2, a, a + 6, 'y', 0, m)
    k.box('metal', -87, -82.2, a + 6, a + 8, m - .15, m)
    k.stairs('metal', -87, -84.6, a, a + 6, 'y', BZ, m)
    k.box('metal', -87, -84.6, a - 2, a, BZ - .15, BZ)
    k.rail('metal', 'y', -82.2, a, a + 6, 0, m)
    k.rail('metal', 'y', -82.2, a + 6, a + 8, m)
    k.rail('metal', 'x', a + 8, -87, -82.2, m)
    k.rail('metal', 'y', -87, a + 1.2, a + 8, BZ - 1.2 * m / 6, m)
    k.rail('metal', 'y', -84.5, a, a + 6, BZ, m)
    k.rail('metal', 'y', -84.5, a - 2, a, BZ)
    k.rail('metal', 'x', a - 2, -87, -84.6, BZ)
    for x in (-86.9, -82.3):
        k.box('metal', x - .1, x + .1, a + 7.7, a + 7.9, 0, m - .15)
    k.box('metal', -84.8, -84.6, a - 1.9, a - 1.7, 0, BZ - .15)


def bridge_cover(x, y, axis='x', length=3.0):
    a, b = (length / 2, .3) if axis == 'x' else (.3, length / 2)
    k.box('cover', x - a, x + a, y - b, y + b, BZ, BZ + 1.1)


for x, y in ((-94, -28), (-90, -14), (-94, 2), (-90, 16), (-94, 30)):
    bridge_cover(x, y)
for y in (-62.5, 74.5):                          # road blocks at both ends
    for x in (-95.2, -92, -88.8):
        bridge_cover(x, y)
container(-92, -20, BZ, cat='container2', axis='y', open_=True)

# --------------------------------------------- containers and cover per lane
# west yard
container(-73, 36); container(-73, 39.2, cat='container2'); container(-73, 45, cat='container3')
container(-73, 66); container(-72, -56.5, cat='container2')
twall(-70, -14, 'y'); jersey(-70, -30); twall(-66, 26)
twall(-66, 1.5, 'y', 4.5); twall(-66, 6, 'y', 4.5)
# north lane
container(-52, 60, length=12.19); container(-55, 57.5, cat='container2')
twall(-34, 52, 'y'); jersey(-36, 64); container(-20, 66.5, cat='container3')
twall(-17, 55, 'y', 4.5); jersey(-6, 60, 'y'); container(6, 53, axis='y')
container(14, 63, length=12.19, cat='container2', open_=True); jersey(18, 50); twall(26, 56, 'y')
container(37, 66); container(36, 48, axis='y', length=12.19, cat='container3')
# container yard, north-east
for y in (33, 35.6):
    for z in (0, 2.6):
        container(52, y, z, cat='container2' if y < 34 else 'container')
container(60, 42); container(54, 57, length=12.19, cat='container3', open_=True)
for y in (21, 23.6):
    for z in (0, 2.6):
        container(71, y, z, length=12.19, cat='container3' if z else 'container4')
for i, c in enumerate(('container4', 'container3', 'container')):
    container(85, 8 + i * 2.7, cat=c)
container(72, 48, axis='y', length=12.19); container(84, 38, cat='container2')
container(84, 64, length=12.19, cat='container4'); container(67, 65)
jersey(62, 30, 'y'); jersey(78, 32); twall(80, 54, 'y'); jersey(61, 50)
# middle lane
container(-44, 13.5); container(-8, 12.2, cat='container'); container(-42, -4, cat='container3')
twall(-54, 5, 'y'); twall(-22, -5); jersey(-14, 3, 'y')
container(-22, 10.5, cat='container4'); twall(8, 1.9, 'y', 5.5); 
jersey(16, 8)
# central stack west of the office
for i, c in enumerate(('container', 'container2', 'container')):
    for z in (0, 2.6):
        container(34, -15 + i * 2.6, z, cat=c)
container(37, 15, length=12.19, cat='container3')
jersey(42, 4, 'y'); container(41, -21.5, axis='y', cat='container4'); stack(58, 1.5, 'y', cats=('container3', 'container'))
# south lane
container(-60, -46, cat='container3'); jersey(-66, -42, 'y'); twall(-46, -51, 'y', 4.5)
container(-36, -43.5); jersey(-30, -52, 'y'); jersey(-18, -44); container(-14, -55, axis='y', cat='container4')
twall(-6, -40, 'y'); jersey(6, -38); 
container(42, -44.5, cat='container2'); jersey(44, -31, 'y'); jersey(54, -36); crate(62, -42); crate(63.3, -42)
container(72, -37, axis='y', cat='container'); jersey(78, -26); twall(80, -10, 'y', 4.5); twall(80, -16.6, 'y', 5.5)
jersey(82, -36, 'y')
k.box('prop', 69.5, 72, -9, -6, 0, 1.5)          # generator

# double stacks that break long sight lines
stack(1, 65, 'y'); stack(-40, 50, 'y', cats=('container4', 'container2')); stack(27.2, 62.5, 'y', cats=('container2', 'container'))
stack(62, 57, 'y', cats=('container', 'container4')); stack(60, 34.5, 'y'); stack(80, 48.5, cats=('container2', 'container3'))
stack(-62.9, 11, 'y', cats=('container3', 'container')); stack(-60, -7, cats=('container2', 'container4'))
stack(13, -7, 'y', 12.19, ('container4', 'container')); stack(10.5, 17.5, cats=('container', 'container2'))
stack(50, 8, 'y', cats=('container3', 'container2')); stack(66, 9, cats=('container', 'container3')); stack(76, -6.5, 'y', cats=('container4', 'container'))
stack(-52, -55, 'y', cats=('container', 'container2')); stack(-24, -55, cats=('container2', 'container')); stack(31, -39, 'y', 12.19, ('container3', 'container'))
stack(62, -26.4, cats=('container', 'container2')); stack(-70, -36, cats=('container2', 'container3')); stack(-68, 54, 'y', cats=('container', 'container4'))
stack(-74.6, 20, cats=('container', 'container2')); stack(-36, 68.7, 'y'); stack(16.6, -18); container(48, 22, axis='y'); container(-76.3, -42, axis='y', cat='container4'); container(5.5, -18.5, axis='y', cat='container2'); stack(5, 10, 'y', cats=('container4', 'container2')); stack(9, 44, 'y', 12.19, ('container', 'container2'))
stack(45, 68.7, 'y', cats=('container3', 'container'))
stack(14, -33, 'y', cats=('container2', 'container')); stack(-30, 3, 'y', cats=('container', 'container2'))

# ------------------------------------------------------------- lamp posts
for x, y in ((-76.5, 24), (-76.5, -26), (-10, -44.6), (20, -28), (44, 24), (92.5, 0), (92.5, 60), (-10, 70.5), (49, 70.5), (60, -44.8)):
    k.box('metal', x - .12, x + .12, y - .12, y + .12, 0, 9)
    k.box('metal', x - .7, x + .7, y - .15, y + .15, 9, 9.2, col=False)

# ----------------------------------------------------------- road markings
hatch(-1, 6, -34, -29); hatch(15, 21, 24, 33); hatch(-2, 14, -44.5, -41.5)
hatch(27, 29.5, -17, -7); hatch(44, 48, -29, -24.4); hatch(-76, -68, -1, 0.5)
for x in range(50, 71, 3):
    line(x, x + .12, -45, -40)
for x in range(27, 84, 6):
    line(x, x + 3, -33.6, -33.45)
for x in range(-74, 0, 6):
    if not -50 < x < -40:
        line(x, x + 3, -39.6, -39.45)

# ------------------------------------------- invisible limits of the map
for b in ((-98.3, -98, -64, 76), (-98.3, -78, -64.3, -64), (-98.3, -78, 76, 76.3), (94.2, 94.5, -46, 72)):
    k.box('LIMIT', *b, -1, 14, vis=False)

# ------------------------------------------------ data for the game + tests
LAYOUT = {
    'size': 200,
    'spawns': [{'name': 'West spawn', 'pos': [-74, 4], 'yaw': 0}, {'name': 'East spawn', 'pos': [87, -13], 'yaw': 180}],
    'lanes': [
        {'name': 'North lane', 'color': '#4fa8ff',
         'path': [[-74, 4], [-67.2, 11], [-67.2, 22], [-70, 29], [-65, 50], [-48, 54.6], [-36, 54.8], [-26, 60], [-10, 57], [0, 60], [14, 57], [30, 58], [44, 58], [46, 50],
                  [58, 47], [64, 48], [66, 34], [80, 30], [78, 5], [83, -5], [87, -13]]},
        {'name': 'Middle lane', 'color': '#ffb020',
         'path': [[-74, 4], [-70, -2.5], [-60, 0], [-48, 8], [-34, 8], [-29, 8], [-26, 3], [-12, -2], [3.5, 5.6], [11, 5.4], [18, 6], [22, 9], [30, 9], [40, 1.5], [46, 0], [54, -3.5], [62, -3.5], [66, 1],
                  [73, 0], [79, 0], [83, -5], [87, -13]]},
        {'name': 'South lane', 'color': '#ff5d5d',
         'path': [[-74, 4], [-73, -20], [-74.1, -32], [-74.1, -38.8], [-68, -39], [-54, -42], [-34, -48], [-22, -42], [-8, -44], [10, -41], [20, -36], [28, -31], [34, -31], [50, -34],
                  [66, -33], [78, -30], [86, -22], [87, -13]]},
    ],
    'routes': [
        {'name': 'Warehouse A', 'path': [[-8, -24], [-16, -24], [-28, -26.3], [-42, -26.3], [-46, -25.9], [-52, -24], [-60, -24], [-64, -24], [-68, -24]]},
        {'name': 'Warehouse B', 'path': [[10, 28], [0, 28], [-10, 28], [-21, 31], [-30, 32.5], [-36, 32], [-46, 30], [-52, 30], [-56, 30]]},
        {'name': 'Mezzanine', 'path': [[-28, 38], [-31, 40.6], [-39, 40.6], [-41, 30], [-42, 20]], 'z': 1.2},
        {'name': 'Bridge', 'path': [[-75, -48], [-83.3, -46], [-83.3, -37], [-85.8, -37], [-85.8, -45], [-89, -45], [-92, -30], [-92, -18],
                                    [-92, 25], [-89, 43], [-85.8, 43], [-85.8, 51], [-83.3, 51], [-83.3, 41], [-75, 57]]},
        {'name': 'Office', 'path': [[51.5, -25], [51.5, -18], [51.5, -12], [47.2, -11], [47.2, -9], [55, -9], [56, -12], [64, -12], [66.8, -12], [66.8, -20], [66.8, -23]]},
        {'name': 'Quay and drain', 'path': [[-30, -58], [-30, -66], [0, -77.5], [3, -73], [19, -73], [23.7, -73], [23.7, 10], [23.7, 28]]},
    ],
    'labels': [
        {'t': 'WAREHOUSE A', 'p': [-38, -24], 's': '48 x 24 m'}, {'t': 'WAREHOUSE B', 'p': [-18, 30], 's': '52 x 24 m'},
        {'t': 'OFFICE', 'p': [56, -15], 's': '2 floors'}, {'t': 'BRIDGE', 'p': [-92, 58], 's': 'deck +7 m'},
        {'t': 'QUAY', 'p': [-24, -76], 's': ''}, {'t': 'PEN', 'p': [9, -54], 's': ''},
        {'t': 'CONTAINER YARD', 'p': [66, 13], 's': ''}, {'t': 'RIVER PAD', 'p': [26, 83], 's': ''},
        {'t': 'DRAIN', 'p': [24, -56], 's': '-2.2 m'}, {'t': 'GATE', 'p': [90, -34], 's': ''},
        {'t': 'RIVER', 'p': [60, -88], 's': ''}, {'t': 'RIVER', 'p': [-40, 92], 's': ''},
    ],
    # points the tests must be able to reach on foot, [x, y, z]
    'mustReach': {
        'east spawn': [87, -13, 0], 'warehouse A floor': [-26, -24, 1.2], 'warehouse B floor': [-10, 28, 1.2],
        'mezzanine': [-42, 30, 4.4], 'foreman room': [-58, -32, 1.2], 'office ground': [51.5, -18, 0.15],
        'office upper west': [54, -18, 3.6], 'office upper east': [62, -17, 3.6], 'bridge deck': [-92, 6, 7],
        'quay': [-20, -76, 0], 'drain': [23.7, -20, -2.2], 'river pad': [26, 82, 0], 'pen': [8, -52, 0],
        'open container north': [14, 63, 0.12], 'open container yard': [54, 57, 0.12], 'container yard': [80, 45, 0],
    },
}
