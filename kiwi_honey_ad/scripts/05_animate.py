"""Animate a shot (keys baked on every frame) and render its PNG sequence. Existing frames are skipped, so a run can be stopped and resumed.
usage: python 05_animate.py <1-8> <w> <h> <samples> <out_dir> [--step 1] [--frames 0-119] [--draft] [--blend file.blend]"""
import argparse, importlib.util, os, sys, time, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiwi_lib import *
_s = importlib.util.spec_from_file_location("shots", os.path.join(os.path.dirname(os.path.abspath(__file__)), "03_shots.py")); S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
FPS = 30; LEN = {1: 120, 2: 150, 3: 150, 4: 150, 5: 180, 6: 120, 7: 180, 8: 150}          # 1200 frames
class _D:                                                     # looked up fresh each time: reset() replaces the whole file
    def __getitem__(s, k): return bpy.data.objects[k]
    def __iter__(s): return iter(list(bpy.data.objects))
D = _D()
lerp = lambda a, b, t: a+(b-a)*t
def vl(a, b, t): return Vector(a).lerp(Vector(b), t)
def out3(x, a, b): t = min(1, max(0, (x-a)/(b-a))); return 1-(1-t)**3
def in3(x, a, b): t = min(1, max(0, (x-a)/(b-a))); return t**3
def smoother(x, a, b): t = min(1, max(0, (x-a)/(b-a))); return t**3*(t*(6*t-15)+10)


class Keys:
    """Collects values for one frame and keys them."""
    def __init__(s): s.f = 0
    def set(s, o, prop, v, idx=-1):
        if idx >= 0: getattr(o, prop)[idx] = v
        else: setattr(o, prop, v)
        o.keyframe_insert(prop, frame=s.f, index=idx) if idx >= 0 else o.keyframe_insert(prop, frame=s.f)
    def cam(s, loc, target, focus, lens=None, fstop=None):
        c = bpy.context.scene.camera; loc = Vector(loc); c.rotation_mode = 'QUATERNION'; q = (Vector(target)-loc).to_track_quat('-Z', 'Y')
        s.set(c, "location", loc); s.set(c, "rotation_quaternion", q); s.set(c.data.dof, "focus_distance", (Vector(focus)-loc).dot(q @ Vector((0, 0, -1))))
        if lens: s.set(c.data, "lens", lens)
        if fstop: s.set(c.data.dof, "aperture_fstop", fstop)


def coords(o, fn):
    """Shape keys driven by a function: list of vertex arrays; play(k, x) blends neighbours for x in 0..1."""
    o.shape_key_add(name="Basis"); kb = []
    for i, V in enumerate(fn):
        b = o.shape_key_add(name=f"k{i:02d}"); b.data.foreach_set("co", np.asarray(V, np.float32).ravel()); kb.append(b)
    def play(k, x):
        p = min(1, max(0, x))*(len(kb)-1)
        for i, b in enumerate(kb): k.set(b, "value", max(0, 1-abs(p-i)))
    return play


def drift(L, k, t, spin=.25, rot=0, amp=.003, z=0):
    """Slow float for the orbiting flowers: shared turn round the jar, own spin and bob."""
    for i, o in enumerate(L):
        if "l0" not in o: o["l0"] = list(o.location); o["r0"] = list(o.rotation_euler)
        x, y, zz = o["l0"]; c, s = math.cos(rot), math.sin(rot); r = o["r0"]; p = i*1.7
        k.set(o, "location", (x*c-y*s, x*s+y*c, zz+amp*math.sin(t*1.1+p)+z)); k.set(o, "rotation_euler", (r[0]+.10*math.sin(t*.9+p), r[1]+.10*math.cos(t*.8+p), r[2]+spin*t*(1 if i % 2 else -1)))


def sway(k, t, amp=.018, sc=1.0):
    for i, o in enumerate(x for x in D if x.name.startswith(("flower_", "dandelion", "celandine", "periwinkle")) and "_i" in x.name):
        if "r0" not in o: o["r0"] = list(o.rotation_euler)
        r = o["r0"]; k.set(o, "rotation_euler", (r[0]+amp*math.sin(t*1.3+i), r[1]+amp*math.sin(t*1.0+i*2), r[2]))


# ------------------------------------------------------------------------------------------------ shots
def a1():
    S.s1(); d = D["Honey_Drop"]
    def upd(k, f):
        t = f/FPS; y = lerp(-.100, -.070, ss(f, -10, 112))+.040*in3(f, 92, 122)
        k.set(d, "scale", (1-.010*math.sin(t*2.2), 1-.010*math.sin(t*2.2), 1+.016*math.sin(t*2.2))); k.set(d, "rotation_euler", (.012*math.sin(t*1.4), .016*math.sin(t*1.1+1), 0))
        k.cam((.002*math.cos(t*.7), y, .0005), (0, 0, lerp(.0026, .0002, ss(f, 70, 118))), (0, -.0066, 0))
    return upd


def spline(ks, x):
    """Natural cubic spline through (frame, point) keys, sampled at x: smooth position, speed and acceleration."""
    T = np.array([k[0] for k in ks], float); P = np.array([k[1] for k in ks], float); h = np.diff(T); n = len(T); A = np.eye(n); B = np.zeros_like(P)
    for i in range(1, n-1): A[i, i-1:i+2] = h[i-1], 2*(h[i-1]+h[i]), h[i]; B[i] = 6*((P[i+1]-P[i])/h[i]-(P[i]-P[i-1])/h[i-1])
    M = np.linalg.solve(A, B); x = np.clip(np.asarray(x, float), T[0], T[-1]); i = np.clip(np.searchsorted(T, x, "right")-1, 0, n-2); a = (T[i+1]-x)[:, None]; b = (x-T[i])[:, None]; H = h[i][:, None]
    return M[i]*a**3/(6*H)+M[i+1]*b**3/(6*H)+(P[i]/H-M[i]*H/6)*a+(P[i+1]/H-M[i+1]*H/6)*b


LAND, LIFT = 82, 131                                          # shot 2: feet touch the comb, feet leave it again
BEATS = 3                                                     # wing beats per frame: the shutter sees one and a half, so the wing is a soft fan and never a blade
def fast_keys(o, prop, idx, xs, ys):
    """Write a whole channel at once (thousands of wing keys)."""
    o.keyframe_insert(prop, index=idx, frame=float(xs[0])); a = o.animation_data; fc = next(c for c in a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves if c.data_path == prop and c.array_index == idx)
    fc.keyframe_points.add(len(xs)-1); fc.keyframe_points.foreach_set("co", np.stack([xs, ys], 1).astype(np.float32).ravel()); fc.keyframe_points.foreach_set("interpolation", [1]*len(xs)); fc.update()


def a2():
    """The bee flies in on a curve, brakes and hovers, reaches for the comb with her legs, lands, folds her wings, looks into a cell, then shoots off past the lens."""
    S.s2(); b = D["BEE"]; L0 = b.location.copy(); q0 = b.rotation_quaternion.copy(); up = Vector((0, -math.sin(math.radians(62)), math.cos(math.radians(62)))); fwd = q0 @ Vector((1, 0, 0)); LAST = LEN[2]
    T1 = Vector((.0005, 0, .0022)); C1 = Vector((-.030, -.088, .006)); cell = Vector((-.0064, -.0007, -.0002))
    vz = (T1-C1).normalized(); vx = vz.cross(Vector((0, 0, 1))).normalized(); vy = vx.cross(vz); r = L0-C1; z0 = r.dot(vz); K_ = .36; h0 = (r.dot(vx)/z0/K_, r.dot(vy)/z0/K_)
    def scr(x, y, n): z = z0-n; return tuple(C1+vz*z+vx*x*K_*z+vy*y*K_*z-L0)               # picture position (0 = centre, .5 = right edge) and distance in front of the comb
    path = [(0, scr(1.5, .55, .050)), (15, scr(.80, .30, .034)), (27, scr(.36, .13, .024)), (39, scr(-.13, .00, .016)), (50, scr(-.085, .040, .0125)), (62, scr(.055, .040, .0105)), (73, scr(.125, .038, .0060)), (LAND, (0, 0, 0))]
    away = [(LIFT, (0, 0, 0)), (136, scr(h0[0]+.01, h0[1]+.035, .0045)), (141, scr(h0[0]-.03, h0[1]+.05, .011)), (146, scr(-.30, .06, .018)), (151, scr(-1.55, .12, .026)), (156, scr(-3.6, .25, .034))]
    fr = np.arange(-4, LAST+13, dtype=float); P1, P2 = spline(path, fr), spline(away, fr); P = np.where((fr < (LAND+LIFT)/2)[:, None], P1, P2); air = np.array([1-ss(f, LAND-9, LAND)+ss(f, LIFT, LIFT+5) for f in fr])
    tt = fr/FPS; wob = np.stack([.00042*np.sin(tt*6.1), .00035*np.sin(tt*5.0+2), .00040*np.sin(tt*7.7+.6)+.00010*np.sin(tt*15+2)], 1)          # a calm hover: small slow drift, no shaking
    P = P+wob*air[:, None]
    vel = np.gradient(P, axis=0)*FPS; acc = np.gradient(vel, axis=0)*FPS; ker = np.hanning(9)[1:-1]; ker /= ker.sum(); pad = np.pad(acc, ((3, 3), (0, 0)), "edge"); acc = np.stack([np.convolve(pad[:, i], ker, "valid") for i in range(3)], 1); lag = np.zeros_like(acc)
    for i in range(1, len(fr)): lag[i] = lag[i-1]*.72+acc[i]*.28                                                       # legs and abdomen follow late, like a pendulum
    at = lambda arr, f: Vector(arr[min(len(fr)-1, max(0, int(round(f))+4))])
    # heading: quick little turns (saccades) between straight stretches, as real bees do
    turns = [(26, -.30), (38, .55), (47, -.45), (58, .30), (68, -.20)]
    def heading(f):
        a = sum(d*smoother(f, k, k+5) for k, d in turns)*(1-ss(f, 70, LAND)); d = Vector((-.90, .42, 0)); d = Matrix.Rotation(a, 3, 'Z') @ d
        return d.lerp(Vector((-.96, -.26, .05)), ss(f, LIFT, LIFT+7)).normalized()
    def flying(f):
        a = at(acc, f); a = a*min(1, 7/max(1e-6, a.length)); u = (Vector((0, 0, 9.8))+a*1.0).normalized(); h = heading(f); y = u.cross(h).normalized(); x = y.cross(u); v = at(vel, f).length
        nose = -math.radians(24)*(1-ss(v, .25, 1.1))+math.radians(8)*ss(v, .5, 1.6)                                    # hovering: nose up, tail hangs. Fast: nose down
        return Matrix((x, y, u)).transposed().to_quaternion() @ Quaternion((0, 1, 0), nose)
    def grounded(f): return Quaternion(up, .10*math.sin(f/FPS*2.1)*ss(f, 96, 104)+.22*smoother(f, 108, 122)) @ q0
    hd, abd = D["BEE_head"], D["BEE_abdomen"]; legs = [(s, i, D[f"BEE_leg_{s}{i}"]) for s in (-1, 1) for i in range(3)]; ants = [(s, D[f"BEE_ant_{s}"]) for s in (-1, 1)]
    # wings
    n = 8; xs = np.arange(-2*BEATS*n, (LAST+3)*BEATS*n)/(BEATS*n); R = random.Random(6); am = [R.uniform(.90, 1.06) for _ in range(LAST+12)]
    fold = np.array([ss(f, LAND+9, LAND+19)*(1-ss(f, LIFT-10, LIFT-5)) for f in xs]); amp = np.array([np.interp(f, range(-4, LAST+8), am)*(1-.55*ss(f, LAND, LAND+10))*(1-ss(f, LAND+8, LAND+15)*(1-ss(f, LIFT-9, LIFT-3))) for f in xs])
    for s in (-1, 1):
        for w in (0, 1):
            E = np.array([wing_rot(s, w, 2*math.pi*BEATS*f+.3*s, fo, a) for f, fo, a in zip(xs, fold, amp)]); [fast_keys(D[f"BEE_wing_{s}{w}"], "rotation_euler", i, xs, E[:, i]) for i in range(3)]; D[f"BEE_wing_{s}{w}"].cycles.motion_steps = 5
    tr = np.zeros(3); trk = []
    for i, f in enumerate(fr): tr = tr*.86+P[i]*np.array([1, 0, 1])*.14*ss(f, 34, 48)*(1-ss(f, LIFT+2, LIFT+8)); trk.append(tr.copy())
    walk = lambda f: smoother(f, 104, 122)
    dens = bpy.data.materials["MAT_BeeWing"].node_tree.nodes["WING_DENSITY"].inputs[0]                                # a beating wing is spread thin over its whole sweep, so it needs more body to read as a blur
    rim = area("LGT_BeeRim", (.012, -.012, .085), (0, -.012, .004), .11, .035, color=(1, .90, .72)); col = bpy.data.collections.new("BEE_ONLY"); [col.objects.link(o) for o in D if o.name.startswith("BEE_")]; rim.light_linking.receiver_collection = col
    def upd(k, f):
        t = f/FPS; u = out3(f, -2, 52); T = vl(cell, T1, u); d = lerp(.19, 1, u)*(1-.06*ss(f, 50, 160)); v = C1-T1
        air_ = 1-ss(f, LAND-7, LAND+1)+ss(f, LIFT, LIFT+5); sett = math.exp(-max(0, f-LAND)/4.5)*math.sin(max(0, f-LAND)*.75)*(f > LAND)              # the body sinks on its legs and comes back
        crouch = ss(f, LIFT-7, LIFT-2)*(1-ss(f, LIFT-1, LIFT+2)); step = math.sin(walk(f)*math.pi*7)*(0 < walk(f) < 1); pos = L0+at(P, f)+fwd*.0021*walk(f)*(f < 141)*1.0+up*(-.0007*sett-.0006*crouch)
        if f >= 141: pos = L0+at(P, f)+fwd*.0021
        k.set(b, "location", pos); w = ss(f, LAND-9, LAND)*(1-ss(f, LIFT, LIFT+5)); q = flying(f).slerp(grounded(f), w); k.set(b, "rotation_quaternion", q)
        inv = q.inverted(); g = inv @ at(lag, f); g = g*min(1, 6/max(1e-6, g.length))/9.8
        k.set(abd, "rotation_euler", (0, -(.30+.45*g.x)*air_-.05*math.sin(t*17)*(1-air_)-.10*sett, .35*g.y*air_)); pu = 1+.035*math.sin(t*2*math.pi*3.2)*(1-air_); k.set(abd, "scale", (pu, 1, 1))
        dip = smoother(f, 108, 116)*(1-smoother(f, 121, 128)); k.set(hd, "rotation_euler", (.10*math.sin(t*3.1)*(1-air_), .18*air_+.32*dip+.05*math.sin(t*5.2), .16*math.sin(t*2.3)*(1-air_)))
        for s, o in ants: k.set(o, "rotation_euler", (.22*math.sin(t*9+s)*(1-.6*air_), .25*math.sin(t*7.3+s*2)+.25*air_, s*(.20*math.sin(t*6.1+s)-.1)))
        for s, i, o in legs:
            reach = ss(f, LAND-15+2*i, LAND-4+i)*(1-ss(f, LIFT+1, LIFT+7)); sh = 1-reach; k.set(o.data.shape_keys.key_blocks["fly"], "value", sh); gait = step*(1 if (i+(s > 0)) % 2 else -1)      # tripod gait
            sw = sh*(.55*g.x+.10*math.sin(t*8+i*1.3+s)); lft = .16*max(0, gait); hang = ss(f, LAND-15, LAND-6)*(1-ss(f, LAND-4, LAND+1))
            k.set(o, "rotation_euler", (s*(lft-.10*sett+.10*crouch)+sh*(-.35*g.y+.06*math.sin(t*9+i*2)), sw+.25*hang*(1 if i == 0 else -.5), s*.22*gait))
        dens.default_value = lerp(.30, .06, ss(f, LAND+2, LAND+13)*(1-ss(f, LIFT-5, LIFT+3))); dens.keyframe_insert("default_value", frame=f)
        F = vl(cell, pos-up*.001, ss(f, 26, 44)*(1-ss(f, LIFT+6, LIFT+12)*.5)); c = at(trk, f)*.22; wh = in3(f, 140, 152); T = T+c+Vector((-.050, -.004, .003))*wh; k.cam(cell.lerp(T1, u)+c*.5+v*d, T, F, fstop=lerp(18, 10-4*ss(f, 74, 92), u))
    return upd


FREEZE = (84, 96)
def a3():
    S.s3(); g = D["GOBO_TigerStripes"]; g0 = g.location.copy(); ax = g.rotation_euler.to_matrix() @ Vector((1, 0, 0)); lv = [o for o in D if o.name.startswith("Sal_Leaf")]; r0 = [o.rotation_euler.copy() for o in lv]
    C, T = Vector((.004, -.190, .150)), Vector((.006, 0, .002))
    def clock(f):                                             # the whole world holds its breath for 12 frames
        a, b = FREEZE
        if f <= a: return f-1.5*in3(f, a-6, a)
        return a-1.5 if f <= b else a-1.5+(f-b)*ss(f, b-6, b+6)
    def upd(k, f):
        c = clock(f); t = c/FPS; k.set(g, "location", g0+ax*lerp(-.030, .030, c/138))
        for i, o in enumerate(lv): k.set(o, "rotation_euler", (r0[i][0]+.022*math.sin(t*1.5+i), r0[i][1]+.018*math.sin(t*1.2+i*2), r0[i][2]))
        u = smoother(c, -25, 165); k.cam(vl(C+Vector((-.016, -.012, .014)), C+Vector((.010, .016, -.012)), u), vl(T+Vector((-.012, 0, 0)), T+Vector((.006, 0, 0)), u), (-.006, -.006, .004))
    return upd


def at_z(seq, h):
    """Point of an upward profile at height h."""
    for (a0, z0, r0), (a1, z1, r1) in zip(seq, seq[1:]):
        if z0 <= h < z1: q = (h-z0)/(z1-z0); return [a0+(a1-a0)*q, h, r0+(r1-r0)*q]


def spread(path, n):
    """n points at equal steps along a polyline of (apothem, z, roundness)."""
    P = np.array(path, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]; x = np.linspace(0, d[-1], n)
    return [list(r) for r in np.stack([np.interp(x, d, P[:, i]) for i in range(3)], 1)]


def cut_profile(prof, n_out, h, n=192):
    """Jar profile cut level at height h. The rows above the cut are laid along a small rounded rim:
    rows stacked on one spot make zero-area faces, whose random normals flicker as blocks down the wall."""
    rows = [list(p) for p in prof]; up_o = rows[2:n_out]; up_i = rows[n_out-1:][::-1]
    j0 = next((j for j in range(2, n_out) if rows[j][1] > h), None)
    if j0 is None: return ring_verts(rows, n)
    gap = h-rows[j0-1][1]; s = min(.0010, gap*.8); rho = s*.6; arc_ = [(math.sin(q*math.pi/12), 1-math.cos(q*math.pi/12)) for q in range(7)]
    o_ = at_z(up_o, h); path = [at_z(up_o, h-s) or o_]+[[o_[0]-rho*c, h-rho+rho*q, o_[2]] for q, c in arc_]
    if h > .0058:                                             # real wall: over the rim and down the inside
        i_ = at_z(up_i, h); j1 = max(j for j in range(j0, len(rows)) if rows[j][1] > h and (j < n_out or rows[j][1] > .0058)); w = min(rho, (o_[0]-i_[0])*.4)
        path = [path[0]]+[[o_[0]-w*c, h-rho+rho*q, o_[2]] for q, c in arc_]+[[i_[0]+w*c, h-rho+rho*q, i_[2]] for q, c in arc_[::-1]]
    else: j1 = len(rows)-1; path.append([.008, h, 0])         # still a solid slab of glass
    rows[j0:j1+1] = spread(path, j1-j0+1); return ring_verts(rows, n)


def ring_verts(rows, n=192):
    th = [2*math.pi*i/n for i in range(n)]; V = []
    for a, z, rd in rows:
        for t in th: r = a if rd >= 1 else hexr(t, a, min(a*.98, FIL))*(1-rd)+a*rd; V.append((r*math.cos(t), r*math.sin(t), z))
    return V


def a4():
    P = S.s4(); H = [.0016+.1010*i/30 for i in range(31)]; full = ring_verts(P["prof_glass"])
    glass = coords(P["glass"], [cut_profile(P["prof_glass"], P["n_out"], h) for h in H]+[full]); hon = P["prof_honey"]; top = hon[-1][1]
    def hcut(h):                                              # honey is always 'already filled' up to just under the cut
        rows = [list(r) for r in hon]; m = max(i for i, r in enumerate(hon) if r[1] < top-.0011 or i < len(hon)-5); e = None
        for a, b in zip(hon[:m+1], hon[1:m+2]):
            if a[1] <= h < b[1]: q = (h-a[1])/(b[1]-a[1]); e = [a[0]+(b[0]-a[0])*q, h, a[2]+(b[2]-a[2])*q]; break
        if e:
            k5 = len(hon)-5; j0 = next(j for j, r in enumerate(hon) if j > 2 and (r[1] > h-.0004 or j == k5)); z0 = max(h-.0008, hon[j0-1][1]+(h-hon[j0-1][1])*.2)
            for j, r in enumerate(rows):
                if j >= k5: s = (1, .978, .93, .5, .06)[j-k5]; rows[j] = [e[0]*s, h-(.0, .0006, .0010, .0011, .0011)[j-k5]*min(1, (h-.0055)/.004), e[2]]
                elif j >= j0: z = z0+(h-z0)*(j-j0)/(k5-j0); rows[j] = at_z(hon[2:k5+1], z) or list(e)      # never two rows on one spot
        return ring_verts(rows)
    HH = [max(.0062, h-.0035) for h in H]; honey = coords(P["honey"], [hcut(h) if h < top-.0004 else ring_verts(hon) for h in HH]+[ring_verts(hon)])
    # ribbon grows along its own path
    rb = D["Honey_Ribbon"]; m = rb.modifiers[0]; keys = []; kw = dict(r0=.058, r1=.047, z0=.010, z1=.128, turns=1.72, width=.0068, phase=2.3); KN = 420
    base = np.empty(len(rb.data.vertices)*3, np.float32); rb.data.vertices.foreach_get("co", base); base = base.reshape(KN+1, 32, 3); cen = base.mean(1)
    for i in range(49):
        hd = max(.02, i/48); V = np.empty_like(base); tip = hd*KN; j0 = int(tip); c1 = cen[min(KN, j0)]
        for j in range(KN+1):
            if j/KN <= hd: w = ss(hd-j/KN, 0, .16)/max(1e-3, ss(1-j/KN, 0, .16)); V[j] = cen[j]+(base[j]-cen[j])*min(w, 3)
            else: V[j] = c1+(base[j]-cen[j])*.02
        keys.append(V)
    grow = coords(rb, keys); dr = D["Droplets"]; bub = P["bubbles"]; bub.location = (0, 0, 0)
    def upd(k, f):
        t = f/FPS; hd = lerp(.02, 1, ss(f, -14, 104)*.55+.45*out3(f, -8, 112)); grow(k, hd); x = min(1, max(0, (hd-.10)/.76)); glass(k, x); honey(k, x)
        k.set(rb, "rotation_euler", (0, 0, lerp(-.35, .06, smoother(f, -20, 160)))); k.set(bub, "scale", (1,)*3 if x > .97 else (1e-4,)*3)
        g = out3(f, 6, 90); k.set(dr, "scale", (lerp(.55, 1, g),)*2+(lerp(.25, 1, g),)); k.set(dr, "rotation_euler", (0, 0, .5*t*.4-.35)); k.set(dr, "location", (0, 0, .004*t))
        drift(P["orbit"], k, t, rot=lerp(-.26, .10, smoother(f, -20, 170)), z=.0)
        u = smoother(f, -30, 165); a = lerp(-.12, .02, u); d = lerp(.66, .585, u); k.cam((.012+d*math.sin(a), -d*math.cos(a), lerp(.085, .120, u)), (.020, 0, lerp(.060, .068, u)), (0, -.040, .06))
    return upd


def a5():
    P = S.s5(); lab = P["label"]; pop = P["popup"]; ns, nz, span = 260, 12, .0635; sh = []
    for i in range(24):                                       # flat sheet tangent to the front face, then the sides fold round the corners
        w = lerp(.0212, span, i/23); V = []
        for j in range(nz+1):
            for q in range(ns+1):
                s = -span+2*span*q/ns; c = max(-w, min(w, s)); x, y, nx, ny = wall_point(c, .00012+.0025*ss(abs(s), w, w+.03)*(abs(s) > w)); e = s-c; V.append((x-ny*e+nx*abs(e)*.10, y+nx*e+ny*abs(e)*.10, LABEL_Z+LABEL_H*j/nz))
        sh.append(V)
    wrap = coords(lab, sh); lab.parent = pop; lay = [c for c in pop.children if c.name.startswith("POP_")]
    dep = {"1_sun": .0045, "2_mountains": .0085, "3_foliage": .0140, "8_veg": .0165, "4_tiger": .0205, "5_woman": .0275, "6_bees": .0350, "7_panel": .0315}
    for o in lay: o["d"] = dep[o.name[4:]]*1.12; o["i"] = sorted(dep, key=dep.get).index(o.name[4:])
    for o in lay:                                             # rebase so that 0 = flat on the label
        for v in o.data.vertices: v.co.y += o["d"]
    ring = D["LGT_Ring"]; glow = D["HoneyGlow"]
    def upd(k, f):
        t = f/FPS; u = 1-out3(f, -4, 26); k.set(pop, "location", (-.24*u, -.055*u-.0004*(f < 24), .012*u)); k.set(pop, "rotation_euler", (0, 0, .55*u)); wrap(k, smoother(f, 20, 50))
        for o in lay:                                         # front layers open first and close last, so a layer behind never cuts through one in front
            i = o["i"]; v = smoother(f, 58+(7-i)*3, 92+(7-i)*3)*(1-smoother(f, 142+i*1.5, 166+i*1.5)); by = .0007*math.sin(t*7) if "bees" in o.name else 0
            k.set(o, "location", (by*v, -o["d"]*v-.00003*(i+1), (.0009*math.sin(t*2+i)+by)*v))
        a = math.radians(lerp(-7, 13, smoother(f, 10, 172))); d = lerp(.49, .455, smoother(f, -10, 190))
        k.set(ring, "location", (.30*math.sin(a), .30*math.cos(a), .085)); k.set(ring, "rotation_euler", (math.pi/2, 0, -a)); k.set(glow, "location", (.11*math.sin(a), .11*math.cos(a), .05)); k.set(glow, "rotation_euler", (0, 0, -a))
        drift(P["orbit"], k, t, rot=.05*t); pk = ss(f, 58, 100)*(1-ss(f, 145, 175)); k.cam((-d*math.sin(a), -.05-d*math.cos(a), .098), (.004, -.03, .048), (0, lerp(-.040, -.058, pk), .040))
    return upd


CLICK = 60
def a6():
    P = S.s6(); l = P["lid"]; a0 = math.radians(-26)
    e = Vector((JAR_A/math.cos(math.pi/6)*.985, 0, 0)); e = Matrix.Rotation(math.radians(-60)+a0, 3, 'Z') @ e                 # the glass edge nearest to the lens
    def upd(k, f):
        t = f/FPS; z = .062*(1-smoother(f, -14, 34))+.0095*(1-ss(f, 30, CLICK)); s = 1-smoother(f, -10, 34); rt = -math.radians(210)*(1-ss(f, 26, CLICK))
        kick = -.0004*math.exp(-max(0, f-CLICK)/2.5)*(f >= CLICK); k.set(l, "location", (.004*s, 0, z+kick)); k.set(l, "rotation_euler", (math.radians(7)*s, math.radians(-12)*s, rt+math.radians(30)))
        drift(P["orbit"], k, t, rot=.04*t); g = smoother(f, 56, 122); u = smoother(f, -20, 62)
        C = vl(Vector((.13, -.335, .150)), Vector((.13, -.318, .135)), u); T = vl((-.030, 0, .088), (-.030, 0, .080), u); F = vl((.006, -.036, .092), (.006, -.036, .085), u)
        k.cam(vl(C, (.104, -.236, .092), g), vl(T, Vector((-.020, -.01, .0655)), g), vl(F, Vector((e.x, e.y, .068)), g))
    return upd


def a7():
    P = S.s7(); d = P["dip"]; r0 = S.POUR; th = d["thread"]; kb = th.data.shape_keys.key_blocks; pud = d["puddle"]; mo = D["Motes"]
    ps = pud.location.copy()
    def upd(k, f):
        t = f/FPS; u = 1-out3(f, -8, 40); k.set(d["root"], "location", r0+Vector((.15, .015, .075))*u); k.set(d["root"], "rotation_euler", (0, .010*math.sin(t*1.7), .02*math.sin(t*1.1)))
        g = in3(f, 40, 62); k.set(th, "scale", (1, 1, max(.02, g)) if f > 40 else (1e-3,)*3); k.set(kb["flowA"], "value", math.cos(t*9)*.9); k.set(kb["flowB"], "value", -math.sin(t*9)*.9); k.set(th, "rotation_euler", (.006*math.sin(t*2.3), .010*math.sin(t*1.9), 0))
        q = out3(f, 60, 170); k.set(pud, "scale", (max(1e-3, .35*(f > 60)+.8*q),)*2+(max(1e-3, .6*(f > 60)+.6*q),)); k.set(d["drip"], "scale", (1, 1, lerp(.55, 1.08, ss(f, 20, 180))))
        sway(k, t); k.set(mo, "location", (.012*t, 0, .004*math.sin(t*.8)+.003*t)); v = smoother(f, -40, 200)
        k.cam(vl((-.055, -.735, .165), (-.004, -.645, .150), v), vl((.004, 0, .072), (.012, 0, .069), v), (0, -.040, .05))
    return upd


def a8():
    P = S.s8(); g = P["gobo"]; g0 = g.location.copy(); ax = g.rotation_euler.to_matrix() @ Vector((1, 0, 0)); mo = D["Motes"]
    n = N("MAT_FallDrop"); fr = n.a("ShaderNodeLayerWeight", {0: .35}).outputs[1]      # self-lit amber, so it still reads while the scene fades
    fm = n.surf(n.pbsdf(Base_Color=(.85, .36, .02, 1), Roughness=.04, IOR=1.49, Transmission_Weight=.55, Emission_Color=(1, .42, .03, 1), Emission_Strength=n.math('ADD', .55, n.math('MULTIPLY', fr, 1.6))))
    dp = drop((0, 0, 0), .0046, fm, neck=.0085, name="Fall_Drop")
    D["LGT_StripeKey"].data.energy = 52; D["LGT_Key"].data.energy = .42; D["LGT_Sun"].data.energy = 21
    def upd(k, f):
        t = f/FPS; k.set(g, "location", g0+ax*lerp(-.235, .235, smoother(f, -4, 104))); sway(k, t+6); k.set(mo, "location", (.012*(t+6), 0, .003*(t+6)))
        x = max(0, f-131)/FPS; k.set(dp, "location", (-.0545, -.10, .188-1.35*x*x if f > 130 else 1)); v = smoother(f, -30, 175)
        k.cam(vl((-.072, -.685, .132), (-.066, -.652, .127), v), (-.066, 0, .060), (0, -.040, .05))
    return upd


def bake(n, shot):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; k = Keys(); upd = globals()[f"a{shot}"]()
    q = 4 if shot == 4 else 1                                 # the growing jar needs keys inside the shutter too, or motion blur folds its rim
    for i in range(-q, n*q+1): k.f = f = i/q if q > 1 else i; upd(k, f)
    s = bpy.context.scene; s.frame_start, s.frame_end = 0, n-1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); [ap.add_argument(x, type=int) for x in ("shot", "w", "h", "spp")]; ap.add_argument("out"); ap.add_argument("--step", type=int, default=1); ap.add_argument("--frames"); ap.add_argument("--draft", action="store_true"); ap.add_argument("--blend"); ap.add_argument("--until", type=float, default=0)
    A = ap.parse_args(); reset(A.w, A.h, A.spp); s = bpy.context.scene; t0 = time.time(); bake(LEN[A.shot], A.shot); s.render.use_persistent_data = True; print("BUILT", A.shot, round(time.time()-t0, 1), "s", flush=True)
    if A.draft: c = s.cycles; c.max_bounces = 9; c.transmission_bounces = 8; c.glossy_bounces = 3; c.diffuse_bounces = 2; c.adaptive_threshold = .1
    if A.blend: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.blend), compress=True)
    if A.frames and "," in A.frames: fr = [int(x) for x in A.frames.split(",")]
    else: a, b = map(int, A.frames.split("-")) if A.frames else (0, LEN[A.shot]-1); fr = range(a, b+1, A.step)
    os.makedirs(A.out, exist_ok=True)
    for f in fr:
        p = os.path.join(os.path.abspath(A.out), f"f{f:04d}.png")
        if os.path.exists(p) and os.path.getsize(p) > 1000: continue
        if A.until and time.time() > A.until: break
        t0 = time.time(); s.frame_set(f); render(p+".part.png"); os.replace(p+".part.png", p); print("FRAME", A.shot, f, round(time.time()-t0, 1), "s", flush=True)
