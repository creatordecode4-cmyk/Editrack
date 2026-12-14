"""Camera language for PULSE. Every /cam-* command is a function (f, a, b, **params) -> camera state,
so a move can be retimed by name: change a / b in animate.SHOTS and nothing else.

A camera state is a dict: pos, tgt (world metres), roll (deg), lens (mm), fstop, focus (world point),
coc (deliberate defocus, mm on a 36 mm sensor). animate.py turns it into a real Blender camera.
Transitions use smootherstep s5; moves inside a shot use ease-out. Functions stay valid outside [a, b]
(clamped or linearly extrapolated) so two neighbouring moves can be cross-blended for speed continuity.
"""
import math
from mathutils import Vector


def lerp(a, b, t): return a + (b - a) * t
def clamp01(u): return max(0.0, min(1.0, u))


def s5(u):
    """smootherstep 6u^5 - 15u^4 + 10u^3"""
    u = clamp01(u); return u * u * u * (u * (6 * u - 15) + 10)


def s5d(u):
    """its derivative (peak 1.875 at u = 0.5)"""
    u = clamp01(u); return 30 * u * u * (u - 1) ** 2


def ease_out(u, k=3.0):
    if u <= 0: return k * u                      # linear run-in (for blending)
    if u >= 1: return 1.0
    return 1 - (1 - u) ** k


def ease_in(u, k=3.0):
    if u <= 0: return 0.0
    if u >= 1: return 1 + k * (u - 1)            # keeps flying (for blending)
    return u ** k


def ease_out_back(u, c=1.70158):
    u = clamp01(u); return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def orbit(tgt, az, el, d):
    """camera position on a sphere round tgt: az 0 = in front (-Y), positive = camera to the right."""
    az, el = math.radians(az), math.radians(el)
    return Vector(tgt) + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * d


def state(pos, tgt, lens=50.0, roll=0.0, fstop=4.0, focus=None, coc=0.0):
    return dict(pos=Vector(pos), tgt=Vector(tgt), lens=float(lens), roll=float(roll), fstop=float(fstop),
                focus=Vector(focus if focus is not None else tgt), coc=float(coc))


def mix(A, B, t):
    return {k: (A[k].lerp(B[k], t) if isinstance(A[k], Vector) else lerp(A[k], B[k], t)) for k in A}


def mix_orbit(A, B, t):
    """blend two states along an arc round the product instead of a chord: the view direction slerps and the
    distance / lens blend geometrically, so a swing between two angles never cuts through the hero and its
    size on screen changes at an even rate."""
    st = mix(A, B, t)
    va, vb = A['pos'] - A['tgt'], B['pos'] - B['tgt']
    st['pos'] = st['tgt'] + va.normalized().slerp(vb.normalized(), t) * (va.length ** (1 - t) * vb.length ** t)
    st['lens'] = A['lens'] ** (1 - t) * B['lens'] ** t
    return st


def kick_ease(x, pre, post):
    """progress (0..1) and speed (0..1, 1 on the beat) of a pulse-kick, x frames after its launch.
    Speed rises as sin^2 over `pre` frames, peaks on the beat and falls as (1 - w)^2 over `post` frames:
    one bell with a short attack and a long tail, so the swing melts into the next shot's own drift."""
    x = max(0.0, min(float(pre + post), x)); tot = pre / 2.0 + post / 3.0
    if x <= pre:
        return (x / 2.0 - pre / (2 * math.pi) * math.sin(math.pi * x / pre)) / tot, math.sin(math.pi / 2 * x / pre) ** 2
    w = (x - pre) / float(post)
    return (pre / 2.0 + post / 3.0 * (1 - (1 - w) ** 3)) / tot, (1 - w) ** 2


# ----------------------------------------------------------------------------------------------- commands
def cam_pullback_open(f, a, b, *, bar, centre, az=0.0, el=6.0, d0=0.21, d1=0.64, lens0=100.0, lens1=50.0,
                      tilt0=14.0, fstop=5.6, blur=0.17):
    """/cam-pullback-open: open tight on the light bar, ease back to the full hero.
    scale ~3x by dolly (d0 -> d1) plus lens0 -> lens1, tilt 14 -> 0 deg, defocus -> 0 over the first 60 %."""
    u = (f - a) / (b - a); s = s5(u)
    d = d0 * (d1 / d0) ** s
    tgt = Vector(bar).lerp(Vector(centre), s)
    st = state(orbit(tgt, az, el + tilt0 * (1 - s), d), tgt, lens=lerp(lens0, lens1, s), fstop=fstop)
    st['coc'] = blur * (1 - s5(u / 0.6))
    return st


def cam_angle(f, a, b, *, tgt, az, el, d, lens, push=0.06, daz=0.0, fstop=5.6, focus0=None, focus1=None, tgt1=None):
    """one framing of /cam-multi-angle: fixed angle, 5-8 % push with ease-out, optional focus pull focus0 -> focus1."""
    u = (f - a) / (b - a); e = ease_out(u, 2.2)
    t = Vector(tgt) if tgt1 is None else Vector(tgt).lerp(Vector(tgt1), e)
    st = state(orbit(t, az + daz * e, el, d * (1 - push * e)), t, lens=lens, fstop=fstop)
    if focus0 is not None:
        st['focus'] = Vector(focus0).lerp(Vector(focus1 if focus1 is not None else focus0), s5(u))
    return st


def cam_multi_angle(f, shots):
    """/cam-multi-angle: shots = [(a, b, params), ...]; hard cut between them (each gets /cam-punch-cut in post)."""
    for a, b, p in shots:
        if f < b: return cam_angle(f, a, b, **p)
    a, b, p = shots[-1]; return cam_angle(f, a, b, **p)


def cam_arc_dolly(f, a, b, *, tgt, az0, az1, el, d, lens, el1=None, d1=None, lens1=None, pullback=0.09, bob=0.004, fstop=4.0):
    """/cam-arc-dolly: arc round the hero; the camera pulls back as the arc speeds up (scale 1 - 0.09 x speed), slow bob."""
    u = (f - a) / (b - a); s = s5(u); v = s5d(u) / 1.875
    dd = lerp(d, d if d1 is None else d1, s) / (1 - pullback * v)
    t = Vector(tgt) + Vector((0, 0, bob * math.sin(2 * math.pi * f / 75.0)))
    return state(orbit(t, lerp(az0, az1, s), lerp(el, el if el1 is None else el1, s), dd), t,
                 lens=lerp(lens, lens if lens1 is None else lens1, s), fstop=fstop)


def cam_cutaway(f, a, b, *, detail, centre, az0, az1, el0, el1, d, zoom=1.8, lens=70.0, fstop=5.6):
    """/cam-cutaway: hard cut to an angled close-up (zoom x) of a detail, then ease back out to 1.0x while panning."""
    u = (f - a) / (b - a); e = ease_out(u, 2.6); s = s5(u)
    tgt = Vector(detail).lerp(Vector(centre), s)
    st = state(orbit(tgt, lerp(az0, az1, e), lerp(el0, el1, e), d / lerp(zoom, 1.0, e)), tgt, lens=lens, fstop=fstop)
    st['focus'] = Vector(detail).lerp(Vector(centre), s)
    return st


def cam_whip_spin(f, a, b, *, out, inn, pan=22.0, spin=180.0, side=None):
    """/cam-whip-spin: one continuous roll through the seam plus a whip pan; the scene changes at u = 0.5.
    The outgoing set rolls 0 -> spin, the incoming one arrives from -spin: at the seam they are 180 deg apart,
    so every straight thing in frame (the light pillars) streaks along the same line on both sides, and the
    pan sign flips with it so the streaks also travel the same way. out / inn are the states either side."""
    u = (f - a) / (b - a); s = s5(u)
    if (u < 0.5 and side is None) or side == 'out':      # side keeps one scene on its own formula past the seam (motion blur)
        st = dict(out); roll = spin * s; ang = pan * 2 * s
    else:
        st = dict(inn); roll = -spin * (1 - s); ang = pan * 2 * (1 - s)
    v = st['tgt'] - st['pos']; c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    st['tgt'] = st['pos'] + Vector((v.x * c - v.y * sn, v.x * sn + v.y * c, v.z))
    st['roll'] = st['roll'] + roll
    return st


def _catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def cam_fly_through(f, a, b, *, p0, gate, p1, g=0.5, k=2.4, v1=None):
    """/cam-fly-through: accelerate from p0 through the gate (between the two glowing light-bar strips)
    and on to p1. Before the gate: ease-in. After the gate the camera rides the curve by arc length with a
    quintic speed profile (zero acceleration at both ends), so it peaks once and lands on p1 at v1, the
    next move's own velocity per frame: one bell curve, no brake-and-restart, no blend needed."""
    u = (f - a) / (b - a); e = ease_in(u, k)
    A, G, B = p0['pos'], Vector(gate), p1['pos']
    v1 = (B - G) * (0.8 * k / ((1 - g) * (b - a))) if v1 is None else Vector(v1)
    if e <= g:
        pos = _catmull(A + (A - G), A, G, B, e / g)
    elif f <= b:
        ug = g ** (1.0 / k); fg = a + ug * (b - a); T = b - fg
        sp0 = (0.5 * (B - A)).length / g * k * ug ** (k - 1) / (b - a)          # speed at the gate, m per frame
        sp1 = v1.length
        m0 = (B - A) * (0.5 * (1 - g) / g); m1 = v1.normalized() * (0.5 * (B - G).length)
        N = 200; pts = []
        for n in range(N + 1):
            t = n / N
            pts.append((2 * t ** 3 - 3 * t ** 2 + 1) * G + (t ** 3 - 2 * t ** 2 + t) * m0 + (-2 * t ** 3 + 3 * t ** 2) * B + (t ** 3 - t ** 2) * m1)
        cum = [0.0]
        for n in range(N): cum.append(cum[-1] + (pts[n + 1] - pts[n]).length)
        L = cum[-1]; D = L - T * (sp0 + sp1) / 2; x = clamp01((f - fg) / T)
        dist = T * (sp0 * x + (sp1 - sp0) * (x ** 3 - x ** 4 / 2)) + D * 30 * (x ** 3 / 3 - x ** 4 / 2 + x ** 5 / 5)
        n = 0
        while n < N - 1 and cum[n + 1] < dist: n += 1
        pos = pts[n].lerp(pts[n + 1], clamp01((dist - cum[n]) / max(cum[n + 1] - cum[n], 1e-9)))
    else:
        pos = B + v1 * (f - b)
    w = s5((e - 0.12) / 0.62); wf = s5((e - (g - 0.24)) / 0.30)          # look ahead early, rack focus only after the gate
    st = state(pos, p0['tgt'].lerp(p1['tgt'], w), lens=lerp(p0['lens'], p1['lens'], w), fstop=lerp(p0['fstop'], p1['fstop'], wf))
    st['focus'] = p0['focus'].lerp(p1['focus'], wf)
    return st


def cam_tilt_orbit(f, a, b, *, centre, az0=18.0, el0=28.0, az1=0.0, el1=6.0, d0=1.45, d1=1.3, lens=35.0, fstop=5.6, k=3.0, focus=None):
    """/cam-tilt-orbit: start tilted (rotateX -22, rotateY 18) and settle flat onto the hero line-up, ease-out."""
    u = (f - a) / (b - a); e = ease_out(u, k)
    return state(orbit(centre, lerp(az0, az1, e), lerp(el0, el1, e), lerp(d0, d1, e)), centre, lens=lens, fstop=fstop,
                 focus=focus if focus is not None else centre)


def cam_glow_morph(f, a, b, *, base, push=0.05):
    """/cam-glow-morph (camera part): slow push on the line-up while the light-bar strip grows into the end-card plate."""
    u = (f - a) / (b - a); e = ease_out(u, 2.0)
    st = dict(base); st['pos'] = base['pos'].lerp(base['tgt'], push * max(e, -0.2))
    return st


def glow_morph_plate(f, a, b):
    """/cam-glow-morph (plate part). Sizes in 'tan' units (multiply by the plate distance to get metres);
    frame half-width at 35 mm is 0.514, half-height 0.289.
    0-30 %: strip -> long bar (width easeOutCubic), one light sweep; 30-65 %: bar -> plate; then hold."""
    u = clamp01((f - a) / (b - a))
    w = lerp(0.0022, 0.335, ease_out(clamp01(u / 0.30), 3.0))            # half-width: strip -> 65 % of the frame
    hb = lerp(0.014, 0.0045, s5(u / 0.22))                                # strip height -> thin bar
    h = lerp(hb, 0.118, s5((u - 0.28) / 0.34))                            # bar -> plate
    r = min(w, h, lerp(0.0022, 0.016, s5((u - 0.28) / 0.34)))
    k = s5((u - 0.28) / 0.20)                                             # 0 = glowing bar, 1 = dark plate with glowing rim
    return dict(w=w, h=h, r=r, k=k, centre=s5(u / 0.26), dist=lerp(1.0, 0.0, s5(u / 0.24)),
                sweep=(u - 0.06) / 0.34)
