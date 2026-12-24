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


def a2():
    S.s2(); b = D["BEE"]; L0 = b.location.copy(); q0 = b.rotation_quaternion.copy(); W = [c for c in b.children if c.name.startswith("wing")]
    up = Vector((0, -math.sin(math.radians(62)), math.cos(math.radians(62)))); R = random.Random(6)
    for w in W:
        w.animation_data_clear(); w["z"] = w.rotation_euler.z; s = 1 if w.location.y > 0 else -1
        for i in range(-2, 2*(LEN[2]+2)):                     # one full beat per frame; the shutter smears it into a fan
            f = i/2+.25; a = lerp(1, .42, ss(f, 84, 112))*R.uniform(.85, 1.1)*(1 if i % 2 else -1)
            w.rotation_euler = (s*(math.radians(26)+math.radians(38)*a), 0, w["z"]); w.keyframe_insert("rotation_euler", frame=f)
    T1 = Vector((.0005, 0, .0022)); C1 = Vector((-.030, -.088, .006)); cell = Vector((-.0064, -.0007, -.0002))
    def upd(k, f):
        t = f/FPS; u = out3(f, -2, 52); T = vl(cell, T1, u); d = lerp(.19, 1, u)*(1-.06*ss(f, 50, 160)); v = (C1-T1).normalized()*(C1-T1).length
        g = 1-out3(f, 16, 80); fly = Vector((.040, -.006, .030))*g+up*.013*g+Vector((.003*math.sin(t*9), 0, .002*math.sin(t*13)))*min(1, g*3); land = .0003*ss(f, 78, 84)*math.exp(-max(0, f-78)/8)*math.sin(max(0, f-78)*.5)
        k.set(b, "location", L0+fly+up*land); yaw = .10*math.sin(t*2.6)*ss(f, 84, 100)+.5*g; k.set(b, "rotation_quaternion", Quaternion(up, yaw) @ q0)
        k.cam(T+v*d, T, vl(cell, L0+up*-.001, ss(f, 48, 84)), fstop=lerp(18, 5.6, u))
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
