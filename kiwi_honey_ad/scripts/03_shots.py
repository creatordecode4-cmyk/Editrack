"""Build one shot and render its style-frame still.
usage: python 03_shots.py <1-8> <width> <height> <samples> <out.png>"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kiwi_lib import *

WARM = (1, .80, .55); COOL = (.62, .78, 1)


def s1():
    """One honey drop; the forest is upside down inside it. The set is dark, only the refraction is bright."""
    world("rainforest_trail_4k.hdr", rot=200, light=1.6, cam=.035)
    drop((0, 0, 0), .0045, mat_honey(190, "MAT_Drop", col=(1, .66, .06), rough=0), neck=.021)
    area("LGT_Rim", (.03, .05, .02), (0, 0, 0), .035, .012, .05, WARM)
    area("LGT_Strip", (-.045, -.02, .015), (0, 0, 0), .010, .005, .05, (1, .93, .82))
    camera((0, -.085, .0005), (0, 0, .0026), 100, 11, focus=(0, -.0066, 0))     # a ball lens images the forest just in front of itself


def s2():
    """Golden comb macro, one bee landing."""
    world("rainforest_trail_4k.hdr", rot=120, light=.16, cam=.3)
    c = comb(40, 44, seed=5, fill=.78, cap=.06); c.rotation_euler = (math.radians(62), 0, 0)
    area("LGT_Back", (.02, .10, .07), (0, 0, 0), 1.0, .10, color=(1, .80, .46))
    area("LGT_Key", (-.10, -.05, .12), (0, 0, 0), .24, .04, color=WARM)
    area("LGT_Strip", (.09, -.09, .05), (0, 0, 0), .035, .012, .12, (1, .95, .88))
    b = bee(); up = Vector((0, -math.sin(math.radians(62)), math.cos(math.radians(62))))
    b.location = Vector((.0062, .0012, .0022))+up*.0052
    b.rotation_mode = 'QUATERNION'; X = Vector((-.86, -.1, .42)); X = (X-up*X.dot(up)).normalized(); Y = up.cross(X)
    b.rotation_quaternion = Matrix((X, Y, up)).transposed().to_quaternion()
    camera((-.030, -.088, .006), (.0005, 0, .0022), 100, 5.6, focus=b.location+up*-.001)
    bpy.context.scene.frame_set(1)


def s3():
    """Tiger-stripe shadows cross comb and sal leaves."""
    world("rainforest_trail_4k.hdr", rot=120, light=.10, cam=.06, tint=(.8, .92, 1))
    c = comb(30, 24, seed=9, fill=.8, cap=.15, hole=lambda x, y: x < -.004+.006*mnoise.noise((y*60, 1, 0))); c.rotation_euler = (math.radians(38), 0, 0)
    m = mat_sal(); R = random.Random(12)
    for (x, y, z), rz, rx, ry, s in (((.004, -.012, .005), 12, 26, -6, .92), ((-.004, .022, .021), 44, 38, -12, 1.0), ((-.006, -.046, -.026), -20, 22, 4, .85),
                                     ((.030, .040, .008), 74, 40, 0, 1.15), ((.030, -.040, -.040), 22, 24, 8, 1.1), ((.050, .012, -.012), 48, 30, 6, 1.2),
                                     ((.012, .004, -.020), -8, 30, 10, 1.25), ((-.095, .060, .034), 40, 42, 10, 1.0), ((.075, -.020, -.030), 100, 34, 0, 1.2)):
        o = sal_leaf(.10*s, .060*s, R.uniform(.008, .016), m); o.location = (x, y, z); o.rotation_euler = [math.radians(v) for v in (rx, ry, rz)]
    k = spot("LGT_Key", (-.28, -.18, .42), (0, 0, 0), 24, 34, .0030, (1, .76, .46))
    stripe_gobo(Vector((-.28, -.18, .42))*.34, (0, 0, 0), w=.17, h=.085, pitch=.0098, rot=math.radians(40))
    area("LGT_Rim", (.10, .20, .10), (0, 0, 0), .35, .08, color=(1, .78, .48))
    camera((.004, -.190, .150), (.006, .000, .002), 66, 5.6, focus=(-.006, -.006, .004))


def studio(ring=True, floor=True, cam=.05, light=.45, rot=200, aim=0, ring_x=0):
    """Dark forest 'studio': wet reflective floor, blurred forest far behind, one soft ring of light."""
    world("rainforest_trail_4k.hdr", rot=rot, light=light, cam=cam, cam_tint=(.85, .95, .70))
    if floor:
        n = N("MAT_WetFloor"); co = n.coord(); w = n.ramp(n.noise(9, 5, .6, co), [(.35, (.03, .03, .03)), (.7, (.22, .22, .22))])
        p = n.pbsdf(Base_Color=(.006, .010, .007, 1), Roughness=w, Specular_IOR_Level=.8, Normal=n.bump(n.noise(24, 3, .5, co), .06, .002))
        mesh_obj("Floor", [(-3, -2, 0), (3, -2, 0), (3, 4, 0), (-3, 4, 0)], [(0, 1, 2, 3)], n.surf(p), smooth=False)
        n = N("MAT_Back"); s = n.a("ShaderNodeSeparateXYZ", {0: n.coord()})
        g = n.ramp(n.math('MULTIPLY', n.a("ShaderNodeVectorMath", {0: n.coord()}, operation='LENGTH').outputs["Value"], .85), [(0, (.060, .070, .026)), (.35, (.016, .027, .014)), (1, (.002, .004, .003))])
        nz = n.ramp(n.noise(2.2, 3, .5, n.coord()), [(.35, (.45, .45, .45)), (.7, (1.25, 1.2, 1))])
        mesh_obj("Backdrop", [(-4, 0, -2), (4, 0, -2), (4, 0, 3), (-4, 0, 3)], [(0, 1, 2, 3)], n.surf(n.a("ShaderNodeEmission", {0: n.mix(1, g, nz, 'MULTIPLY'), 1: 1.0})), smooth=False).location = (0, 1.5, .25)
    if ring:
        bpy.ops.mesh.primitive_torus_add(major_radius=.125, minor_radius=.0022, major_segments=160, minor_segments=12, location=(.30*math.sin(aim)+ring_x*math.cos(aim), .30*math.cos(aim)-ring_x*math.sin(aim), .085), rotation=(math.pi/2, 0, -aim))
        o = bpy.context.object; o.name = "LGT_Ring"; o.data.materials.append(emit("MAT_Ring", (1, .58, .22), 2.6))


def product_lights(k=1.0):
    fl = [o for o in bpy.data.objects if o.name in ("Floor", "Backdrop")]
    L = [area("LGT_Key", (-.28, -.30, .30), (0, 0, .05), .95*k, .22, color=(1, .90, .76)),
         area("LGT_Rim_L", (-.20, .24, .16), (0, 0, .05), 1.0*k, .05, .26, color=WARM),
         area("LGT_Rim_R", (.22, .22, .14), (0, 0, .05), 1.3*k, .05, .26, color=(1, .72, .42)),
         area("LGT_Strip", (.20, -.16, .09), (0, 0, .05), .16*k, .014, .22, color=(1, .96, .90))]
    if fl:
        for l in L: no_light(l, fl)
    # what the honey 'sees' behind it: a soft warm card, visible only through glass and honey
    n = N("MAT_Glow"); d = n.a("ShaderNodeVectorMath", {0: n.coord()}, operation='LENGTH').outputs["Value"]
    m = n.surf(n.a("ShaderNodeAddShader", {0: n.a("ShaderNodeEmission", {0: (1, .74, .14, 1), 1: n.math('MULTIPLY', n.ramp(n.math('MULTIPLY', d, 9), [(0, (1, 1, 1)), (1, (0, 0, 0))]), 1.05*k)}).outputs[0], 1: n.a("ShaderNodeBsdfTransparent").outputs[0]}))
    o = mesh_obj("HoneyGlow", [(-.13, 0, -.12), (.13, 0, -.12), (.13, 0, .12), (-.13, 0, .12)], [(0, 1, 2, 3)], m, smooth=False); o.location = (0, .11, .05)
    o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_glossy = False


def flower_set():
    """Single flower heads cut from CC0 scanned plants, in groups like fragrance notes."""
    L = []
    for nm, ks, keep in (("flower_ursinia", ("a", "b", "c"), .34), ("dandelion_01", ("a", "b"), .22), ("periwinkle_plant", ("06", "05", "04"), .30), ("flower_empodium", ("a", "c"), .36)):
        for k in ks:
            q = asset(nm, lambda t: t.endswith("_"+k+"_LOD0") and "geonodes" not in t)
            if q: L.append(blossom(q[0], keep))
    return L


def s4():
    """Honey ribbon spirals up; the hexagonal jar appears below it, already full. Flowers orbit at three depths."""
    studio(); product_lights()
    P = jar(label=False, lid=False)
    ribbon(r0=.058, r1=.047, z0=.010, z1=.128, turns=1.72, width=.0068, phase=2.3)
    R = random.Random(8); P["orbit"] = orbit()
    m = mat_honey(400, "MAT_Drip"); bm = bmesh.new()
    for i in range(60):
        a = R.uniform(0, 6.28); r = R.gauss(.066, .012); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=abs(R.gauss(0, .0011))+.0004, matrix=Matrix.Translation((r*math.cos(a), r*math.sin(a), R.uniform(.02, .14))))
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new("Droplets"); bm.to_mesh(me); me.materials.append(m); link(bpy.data.objects.new("Droplets", me))
    camera((.012, -.60, .118), (.020, 0, .068), 78, 4.5, focus=(0, -.040, .06)); return P


def orbit(n=24, seed=21, rmin=(.105, .15, .21), size=(.014, .021), front=True, zspan=(.015, .115)):
    R = random.Random(seed); fl = flower_set(); L = []
    for i in range(n):
        a = i/n*2*math.pi*2+.4; far = i % 3; r = rmin[far]+R.uniform(-.012, .012); z = zspan[0]+zspan[1]*((i*.618) % 1)
        x, y = r*math.cos(a), r*math.sin(a)*(.85 if far else .6)
        if y < -.05 and abs(x) < .07: x += .11*(1 if x > 0 else -1)
        if not front and y < .06: y = .10+abs(y)
        L.append(place(fl[i % len(fl)], (x, y, z), [R.uniform(-1.2, 1.2), R.uniform(-1.2, 1.2), R.uniform(0, 6.28)], R.uniform(*size)/fl[i % len(fl)]["rad"]))
    return L


def popup(k=1.0):
    """The label's own artwork, separated in depth like a paper pop-up. k=0 is the flat label."""
    root = link(bpy.data.objects.new("POPUP", None))
    spec = (("1_sun", .0045), ("2_mountains", .0085), ("3_foliage", .0140), ("8_veg", .0165), ("4_tiger", .0205), ("5_woman", .0275), ("6_bees", .0350), ("7_panel", .0315))
    for nm, d in spec:
        w, h = LABEL_W/2, LABEL_H; y = -JAR_A-.0002-d*k; V, U = [], []
        for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)): V.append((-w+2*w*u, y, LABEL_Z+h*v)); U.append((u, v))
        o = mesh_obj("POP_"+nm, V, [(0, 1, 2, 3)], mat_paper(os.path.join(TEX, f"layer_{nm}.png"), "MAT_Pop_"+nm, alpha=True), smooth=False, uvs=U)
        o.parent = root
    return root


def s5():
    """Label art opens like a paper pop-up, camera drifted 20 degrees."""
    a = math.radians(13); studio(aim=a, ring_x=.0)      # camera drifts -7 -> +13 degrees (20 in all) so the art stays in view
    product_lights(.8); bpy.data.objects["LGT_Rim_R"].data.energy *= .16
    P = jar(label=False, lid=False); P["label"] = label_sheet("layer_0_base.png"); P["popup"] = popup(1.12); P["orbit"] = orbit(16, 5, (.17, .21, .26), front=False, zspan=(.0, .16))
    area("LGT_Soft", (-.10, -.32, .20), (0, -.05, .04), .22, .10, color=(1, .92, .80))
    d = .46
    camera((d*math.sin(-a), -.05-d*math.cos(a), .098), (.004, -.03, .048), 85, 9, focus=(0, -.058, .040)); return P


def s6():
    """Black lid comes down on the full jar; close on one glass edge."""
    a = math.radians(-23); studio(aim=a, ring_x=.015); product_lights(.9)
    P = jar(); l = P["lid"]; l.location = (.0015, 0, .0185); l.rotation_euler = (math.radians(3), math.radians(-6), math.radians(30))
    P["root"].rotation_euler = (0, 0, math.radians(-26)); P["orbit"] = orbit(14, 9, (.17, .21, .26), front=False, zspan=(.0, .17))
    camera((.13, -.32, .135), (-.030, 0, .080), 80, 4.0, focus=(.006, -.036, .085)); return P


def scatter_moss(rim, n=5200, seed=5):
    R = random.Random(seed); S = asset("moss_01", lambda s: s.startswith("moss_01_") and s.endswith("LOD0") and "geometry" not in s)
    pat = [(R.uniform(0, 6.28), R.uniform(.55, 1.0), R.uniform(.006, .018)) for _ in range(15)]
    pat = [p for p in pat if not (3.9 < p[0] < 5.5 and p[1] < .80)]
    for i in range(n):
        a, q, s = R.choice(pat); r0 = rim(a)*q; x = r0*math.cos(a)+R.gauss(0, s); y = r0*math.sin(a)+R.gauss(0, s)*.8
        d = math.hypot(x, y); e = rim(math.atan2(y, x))-.003; z = 0
        if d < .062: continue
        if d > e: z = -(d-e)*2.2-.001; x *= (e+.0025)/d; y *= (e+.0025)/d
        if z < -.045: continue
        place(R.choice(S), (x, y, z-.001), (R.gauss(0, .5)-(.9*y/d if z < 0 else 0), R.gauss(0, .5)+(.9*x/d if z < 0 else 0), R.uniform(0, 6.28)), R.uniform(.13, .27))


def forest_set(hero=True):
    """Stump, moss, ferns, grass, comb, flowers, matching the supplied image."""
    side, top, rim = stump(); scatter_moss(rim); R = random.Random(3)
    fern = asset("fern_02", lambda s: True); grass = asset("grass_medium_01", lambda s: s.endswith("LOD0") and "geonodes" not in s and ("large" in s or "tall" in s or "mid" in s))
    n = N("MAT_Ground"); co = n.coord()
    c = n.ramp(n.noise(6, 8, .7, co), [(.3, (.012, .010, .005)), (.55, (.035, .035, .010)), (.75, (.05, .065, .014))])
    mesh_obj("Ground", [(-4, -1, -.17), (4, -1, -.17), (4, 2.2, -.17), (-4, 2.2, -.17)], [(0, 1, 2, 3)], n.surf(n.pbsdf(Base_Color=c, Roughness=.95)), smooth=False)
    for i in range(20):
        x = R.choice((-1, 1))*R.uniform(.30, 1.25); place(R.choice(fern), (x, R.uniform(.12, 1.5), -.17), (0, 0, R.uniform(0, 6.28)), R.uniform(.35, .62))
    for i in range(170):
        x = R.uniform(-1.6, 1.6); y = R.uniform(-.05, 1.9)
        if math.hypot(x, y) < .24: continue
        place(R.choice(grass), (x, y, -.17), (0, 0, R.uniform(0, 6.28)), R.uniform(.55, 1.15))
    return rim


def comb_chunk(loc, rot, s=1.0):
    e = lambda x, y: abs(x)+.011*mnoise.noise((y*75, 3.3, 0)) < .025*s and abs(y)+.010*mnoise.noise((x*75, 7.4, 0)) < .017*s
    m = mat_wax(); c = comb(14, 10, depth=.0072, seed=14, fill=.72, cap=.05, hole=e, mat=m, name="CombTop"); c.location = (0, 0, .0142)
    d = comb(14, 10, depth=.0070, seed=15, fill=0, cap=0, hole=e, mat=m, name="CombBottom"); d.rotation_euler = (math.pi, 0, 0)
    root = link(bpy.data.objects.new("COMB_CHUNK", None)); c.parent = root; d.parent = root; root.location = loc; root.rotation_euler = rot
    return root


def puddle(loc, sx, sy, h=.0022, seed=1, mat=None):
    V, F = [(0, 0, h)], []; n, m = 90, 14
    for j in range(1, m+1):
        for i in range(n):
            a = 2*math.pi*i/n; r = (1+.26*mnoise.noise((math.cos(a)*1.4, math.sin(a)*1.4, seed))+.08*mnoise.noise((math.cos(a)*4, math.sin(a)*4, seed)))*j/m
            V.append((sx*r*math.cos(a), sy*r*math.sin(a), h*max(0, 1-(j/m)**5)**.5-.0004))
    for i in range(n): F.append((0, 1+i, 1+(i+1) % n))
    for j in range(m-1):
        for i in range(n): k = (i+1) % n; F.append((1+j*n+i, 1+(j+1)*n+i, 1+(j+1)*n+k, 1+j*n+k))
    F.append(tuple(1+(m-1)*n+i for i in range(n))[::-1])
    o = mesh_obj("Puddle", V, F, mat or mat_honey(420, "MAT_Puddle")); o.location = loc
    return o


def dressing():
    comb_chunk((.080, -.002, .0068), (0, 0, math.radians(20)), 1.0)
    comb_chunk((.076, -.026, .0150), (math.radians(50), math.radians(-4), math.radians(-12)), .92)
    dm = mat_honey(300, "MAT_CombDrip", col=(1, .68, .03)); R = random.Random(2)      # honey running off the comb
    for x, l in ((.058, .017), (.069, .021), (.0755, .014), (.088, .019)):
        q = [Vector((x+.0005*math.sin(u*.4), -.0405-.0035*ss(u/24, 0, .3)+.002*(u/24)**2, .0215-l*u/24)) for u in range(25)]
        curve_tube("CombDrip", q, [(.0012+.0010*ss(u/24, .70, .92))*(1 if u < 24 else .3)*ss(u/24, -.2, .15) for u in range(25)], dm, flat=.8)
    puddle((.066, -.037, .0008), .046, .027, seed=3); puddle((.020, -.064, .0010), .007, .0042, .0016, seed=8); puddle((.005, -.060, .0010), .0036, .0022, .0012, seed=5)
    fl = {n: asset(n, lambda s: s.endswith("LOD0") and "geonodes" not in s) for n in ("flower_ursinia", "dandelion_01", "celandine_01", "periwinkle_plant", "flower_empodium")}
    g = lambda n, k: [o for o in fl[n] if o.name.endswith(k)][0]
    for o, l, r, s in ((g("dandelion_01", "_a_LOD0"), (-.092, -.010, 0), (.15, -.2, 1.0), .30), (g("flower_ursinia", "_b_LOD0"), (-.078, -.030, .001), (.2, -.15, .4), .24),
                       (g("celandine_01", "_c_LOD0"), (-.105, .022, 0), (.1, -.1, 2.0), .32), (g("flower_ursinia", "_c_LOD0"), (.105, .012, .0), (.1, .2, 3.4), .27),
                       (g("periwinkle_plant", "_06_LOD0"), (.092, .034, 0), (.1, .5, 5.2), .36), (g("dandelion_01", "_b_LOD0"), (.118, -.012, 0), (.1, .1, 2.5), .26)):
        place(o, l, r, s)


def s7(card=False):
    """Hero scene: same composition as the supplied image, reframed to 16:9."""
    world("rainforest_trail_4k.hdr", rot=205, light=.42, cam=.62, tint=(1, .88, .66), cam_tint=(1, .84, .50))
    forest_set(); dressing(); P = jar()
    sun = area("LGT_Sun", (-.75, .70, .72), (0, 0, .05), 30, .10, color=(1, .74, .42)); sun.visible_glossy = False
    area("LGT_Key", (-.34, -.42, .34), (0, 0, .05), 1.9, .22, color=(1, .92, .80))
    area("LGT_Strip", (.24, -.20, .10), (0, 0, .05), .16, .014, .22, color=(1, .96, .90))
    area("LGT_HoneyGlow", (.02, .20, .06), (0, 0, .045), .055, .16, .12, color=(1, .72, .22), thru=True).visible_glossy = False
    god_rays((-.75, 0, .72), -42, n=9, strength=.12 if card else .30)
    if not card: P["dip"] = pour()
    motes(); bpy.context.scene.view_settings.exposure = .30
    if card: return P
    camera((-.014, -.66, .152), (.010, 0, .0695), 68, 3.2, focus=(0, -.040, .05)); return P


POUR = Vector((.083, -.006, .078))                          # centre of the dipper head, above the comb
def pour():
    """Dipper pouring a thin honey thread on the comb (the jar stays shut, so nothing lands on the lid)."""
    root = link(bpy.data.objects.new("DIPPER", None)); root.location = POUR
    d = dipper(); d.rotation_mode = 'QUATERNION'; ax = Vector((.88, .12, .30)).normalized(); q = ax.to_track_quat('Z', 'Y'); d.rotation_quaternion = q; d.parent = root
    m = mat_honey(260, "MAT_Thread", col=(1, .68, .03)); V, F = [], []; n, k = 72, 46
    for j in range(k+1):                                    # honey coat: slightly larger, lumpy shell on the lower half of the head
        x = -.0212+.0330*j/k
        for i in range(n):
            a = 2*math.pi*i/n; e = (.0138*ss(j/k, -.35, .22)+.0004)*(1-.45*ss(j/k, .82, 1))*(1+.035*mnoise.noise((x*160, math.cos(a), math.sin(a))))
            V.append(q @ Vector((e*math.cos(a), e*math.sin(a), x))+Vector((0, 0, -.0007)))
    for j in range(k):
        for i in range(n): r = (i+1) % n; F.append((j*n+i, j*n+r, (j+1)*n+r, (j+1)*n+i))
    F.append(tuple(range(n))[::-1]); F.append(tuple(range(k*n, k*n+n))); mesh_obj("Honey_Coat", V, F, m).parent = root
    drip = curve_tube("Drip2", [(.0125, -.002, -.024*u/30) for u in range(31)], [.0048*(1-ss(u/30, 0, .5))+.0010+.0016*ss(u/30, .55, .9)*(1-ss(u/30, .93, 1.0)*.8) for u in range(31)], m); drip.parent = root
    L = POUR.z-.0095-.0225; N_ = 90                          # thread length down to the comb
    def shape(ph):
        P, W = [], []
        for i in range(N_):
            u = i/(N_-1); P.append((-.004+.0005*math.sin(u*5), -.001, -L*u)); W.append(.0013+.0062*(1-ss(u, 0, .20))+.0022*ss(u, .95, 1)+(0 if ph is None else .00032*ss(u, .1, .3)*math.sin(u*17+ph)))
        return P, W
    t = curve_tube("Honey_Thread", *shape(None), m); t.location = POUR+Vector((0, 0, -.0095)); t.shape_key_add(name="Basis")
    for nm, ph in (("flowA", 0), ("flowB", math.pi/2)):       # travelling bulges = two fixed shapes mixed by cos and sin
        g = curve_tube("tmp", *shape(ph), m); kb = t.shape_key_add(name=nm); kb.slider_min = -1
        c = np.empty(len(g.data.vertices)*3, np.float32); g.data.vertices.foreach_get("co", c); kb.data.foreach_set("co", c); bpy.data.objects.remove(g)
    p = puddle((POUR.x-.004, POUR.y-.001, .0222), .0085, .0070, .0022, seed=4, mat=m); p.name = "Pour_Puddle"
    return {"root": root, "thread": t, "puddle": p, "drip": drip}


def motes(n=70, seed=4, box=((-.30, .30), (-.22, .5), (.0, .30))):
    """Dust and pollen in the light."""
    R = random.Random(seed); bm = bmesh.new()
    for _ in range(n): bmesh.ops.create_icosphere(bm, subdivisions=1, radius=R.uniform(.00012, .00042), matrix=Matrix.Translation([R.uniform(*b) for b in box]))
    me = bpy.data.meshes.new("Motes"); bm.to_mesh(me); me.materials.append(emit("MAT_Mote", (1, .74, .38), 1.3)); link(bpy.data.objects.new("Motes", me))


def s8():
    """End frame: jar sharp at the right third, stripe shadow crossing, calm dark left side for the card."""
    P = s7(card=True)
    bpy.data.objects["LGT_Key"].data.energy = 1.0; bpy.context.scene.view_settings.exposure = .12
    p = Vector((-.30, -.55, .50)); spot("LGT_StripeKey", p, (0, 0, .03), 23, 38, .004, (1, .84, .58))
    P["gobo"] = stripe_gobo(p*.60+Vector((0, 0, .012)), (0, 0, .03), w=.30, h=.15, pitch=.0200, shift=.006, rot=math.radians(24), fat=.24)
    for n in bpy.context.scene.world.node_tree.nodes:
        if n.type == 'BACKGROUND' and abs(n.inputs[1].default_value-.62) < 1e-3: n.inputs[1].default_value = .16
    camera((-.066, -.66, .128), (-.066, 0, .060), 58, 2.8, focus=(0, -.040, .05)); return P


if __name__ == "__main__":
    k, w, h, spp, out = sys.argv[-5:]
    reset(int(w), int(h), int(spp)); globals()["s"+k]()
    import time; t = time.time(); render(os.path.abspath(out)); print("TIME shot", k, w, h, spp, round(time.time()-t, 1), "s")
