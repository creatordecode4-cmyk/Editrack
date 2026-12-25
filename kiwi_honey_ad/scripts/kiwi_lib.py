"""KIWI honey ad: shared Blender (bpy, Cycles) building blocks. Units are metres, real scale."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion, noise as mnoise

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(HERE, "textures")
ASSETS = os.environ.get("KIWI_ASSETS", os.path.join(HERE, "assets"))
CM = 0.01
AMBER = (0.807, 0.292, 0.004)          # #E8920C linear


# ---------------------------------------------------------------- basics
def reset(w=960, h=540, spp=64):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 14; c.transmission_bounces = 12; c.glossy_bounces = 6; c.diffuse_bounces = 3
    c.transparent_max_bounces = 64; c.volume_bounces = 0
    c.sample_clamp_indirect = 6; c.blur_glossy = 0.5
    c.caustics_reflective = False; c.caustics_refractive = True
    s.render.resolution_x = w; s.render.resolution_y = h; s.render.fps = 30
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.use_motion_blur = True; s.render.motion_blur_shutter = 0.5
    s.unit_settings.system = 'METRIC'
    return s


def link(o, name=None):
    bpy.context.scene.collection.objects.link(o)
    if name: o.name = name
    return o


def mesh_obj(name, verts, faces, mat=None, smooth=True, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces); me.validate(); me.update()
    if smooth: me.polygons.foreach_set("use_smooth", [True]*len(me.polygons))
    if uvs is not None:
        l = me.uv_layers.new(name="UV")
        vi = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", vi)
        l.data.foreach_set("uv", np.asarray(uvs, np.float32)[vi].ravel())
    o = bpy.data.objects.new(name, me)
    if mat: me.materials.append(mat)
    return link(o)


def look(o, target):
    o.rotation_euler = (Vector(target)-o.location).to_track_quat('-Z', 'Y').to_euler()


def camera(loc, target, lens=85, fstop=4, focus=None, roll=0):
    c = bpy.data.cameras.new("CAM"); o = link(bpy.data.objects.new("CAM", c))
    c.lens = lens; c.clip_start = .002; c.clip_end = 500; o.location = loc; look(o, target)
    if roll: o.rotation_euler = (o.rotation_euler.to_matrix() @ Matrix.Rotation(roll, 3, 'Z')).to_euler()
    c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.aperture_blades = 9
    f = Vector(focus if focus is not None else target)
    c.dof.focus_distance = (f-o.location).dot(o.rotation_euler.to_matrix() @ Vector((0, 0, -1)))
    bpy.context.scene.camera = o
    return o


def area(name, loc, target, watts, size, size_y=None, color=(1, 1, 1), spread=180, cam=False, thru=False):
    l = bpy.data.lights.new(name, 'AREA'); o = link(bpy.data.objects.new(name, l))
    l.energy = watts; l.size = size; l.color = color; l.spread = math.radians(spread)
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    o.location = loc; look(o, target); o.visible_camera = cam; o.visible_transmission = thru
    return o


def spot(name, loc, target, watts, angle=40, radius=.004, color=(1, 1, 1), blend=.6):
    l = bpy.data.lights.new(name, 'SPOT'); o = link(bpy.data.objects.new(name, l))
    l.energy = watts; l.spot_size = math.radians(angle); l.shadow_soft_size = radius; l.color = color; l.spot_blend = blend
    o.location = loc; look(o, target)
    return o


# ---------------------------------------------------------------- shader helpers
class N:
    """Tiny node-tree helper."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.a("ShaderNodeOutputMaterial")

    def a(s, kind, _in=None, **kw):
        n = s.t.nodes.new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (_in or {}).items():
            sock = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
            else: sock.default_value = v
        return n

    def math(s, op, a, b=0, clamp=False):
        n = s.a("ShaderNodeMath", {0: a, 1: b}, operation=op); n.use_clamp = clamp
        return n.outputs[0]

    def ramp(s, fac, stops):
        n = s.a("ShaderNodeValToRGB", {0: fac}); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for i, (p, c) in enumerate(stops):
            e[i].position = p; e[i].color = (*c, 1) if len(c) == 3 else c
        return n.outputs[0]

    def noise(s, scale, detail=4, rough=.5, vec=None, dist=0, dim='3D'):
        d = {"Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist}
        if vec is not None: d["Vector"] = vec
        return s.a("ShaderNodeTexNoise", d, noise_dimensions=dim).outputs[0]

    def mix(s, f, a, b, blend='MIX'):
        n = s.a("ShaderNodeMix", data_type='RGBA', blend_type=blend)
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v if i == 0 else (*v[:3], 1)
        return n.outputs[2]

    def bump(s, h, strength=.3, dist=.001, normal=None):
        d = {"Height": h, "Strength": strength, "Distance": dist}
        if normal is not None: d["Normal"] = normal
        return s.a("ShaderNodeBump", d).outputs[0]

    def img(s, path, vec=None, ext='REPEAT', noncolor=False, interp='Linear'):
        n = s.a("ShaderNodeTexImage", extension=ext, interpolation=interp)
        n.image = bpy.data.images.load(path, check_existing=True)
        if noncolor: n.image.colorspace_settings.name = 'Non-Color'
        if vec is not None: s.t.links.new(vec, n.inputs[0])
        return n

    def pbsdf(s, **kw):
        return s.a("ShaderNodeBsdfPrincipled", {k.replace("_", " "): v for k, v in kw.items()})

    def surf(s, sh, vol=None, disp=None):
        s.t.links.new(sh.outputs[0] if hasattr(sh, "outputs") else sh, s.out.inputs["Surface"])
        if vol: s.t.links.new(vol.outputs[0], s.out.inputs["Volume"])
        return s.m

    def coord(s, which="Object"): return s.a("ShaderNodeTexCoord").outputs[which]


def shadow_pass(n, sh, tint):
    """Let shadow rays go straight through (tinted) so lights reach through glass without fireflies."""
    lp = n.a("ShaderNodeLightPath"); tr = n.a("ShaderNodeBsdfTransparent", {0: (*tint, 1)})
    mx = n.a("ShaderNodeMixShader", {0: lp.outputs["Is Shadow Ray"], 1: sh.outputs[0], 2: tr.outputs[0]})
    return mx


def mat_glass(rough=.012):
    n = N("MAT_Glass"); co = n.coord()
    smudge = n.noise(180, 6, .6, co, 1.2)
    r = n.math('ADD', rough, n.math('MULTIPLY', n.math('SUBTRACT', smudge, .5, True), .16))
    b = n.bump(n.noise(35, 2, .4, co), .045, .002)
    g = n.pbsdf(Base_Color=(.985, .995, .985, 1), Roughness=r, IOR=1.5, Transmission_Weight=1, Normal=b)
    return n.surf(shadow_pass(n, g, (.93, .95, .92)))


def mat_honey(density=48, name="MAT_Honey", col=(1, .67, .03), rough=.015, bump=0, tint=(1, .72, .35)):
    n = N(name); kw = {}
    if bump: kw["Normal"] = n.bump(n.noise(60, 2, .4, n.coord()), bump, .002)
    g = n.pbsdf(Base_Color=(1, 1, 1, 1), Roughness=rough, IOR=1.49, Transmission_Weight=1, **kw)
    v = n.a("ShaderNodeVolumeAbsorption", {"Color": (*col, 1), "Density": density})
    return n.surf(shadow_pass(n, g, tint), v)


def mat_lid():
    n = N("MAT_LidBlackMetal"); co = n.coord()
    r = n.math('ADD', .20, n.math('MULTIPLY', n.noise(140, 6, .65, co, .8), .16))
    p = n.pbsdf(Base_Color=(.010, .010, .011, 1), Metallic=0, Roughness=r, Specular_IOR_Level=.75, Coat_Weight=.35,
                Coat_Roughness=.08, Normal=n.bump(n.noise(900, 2, .5, co), .05, .0002))
    return n.surf(p)


def mat_paper(img, name="MAT_Label", alpha=False, sat=1.18, rough=.34):
    n = N(name); uv = n.coord("UV")
    t = n.img(img, uv, 'CLIP' if alpha else 'EXTEND', interp='Cubic')
    hs = n.a("ShaderNodeHueSaturation", {"Saturation": sat, "Value": 1.05, "Color": t.outputs[0]})
    geo = n.a("ShaderNodeNewGeometry")
    col = hs.outputs[0] if alpha else n.mix(geo.outputs["Backfacing"], hs.outputs[0], (.62, .55, .45))
    r = n.math('ADD', rough-.05, n.math('MULTIPLY', n.noise(400, 4, .6, n.coord()), .1))
    p = n.pbsdf(Base_Color=col, Roughness=r, Coat_Weight=.25, Coat_Roughness=.18,
                Normal=n.bump(n.noise(1500, 2, .5, n.coord()), .05, .0002))
    if alpha: n.t.links.new(t.outputs[1], p.inputs["Alpha"])
    return n.surf(p)


def mat_wax(sat=1.0):
    n = N("MAT_Wax"); co = n.coord()
    f = n.noise(120, 5, .6, co, .6)
    c = n.ramp(f, [(.25, (.60, .235, .035)), (.55, (.80, .40, .08)), (.8, (.90, .58, .20))])
    p = n.pbsdf(Base_Color=c, Roughness=.36, Subsurface_Weight=.55, Subsurface_Radius=(1, .42, .10), Subsurface_Scale=.0018,
                Coat_Weight=.35, Coat_Roughness=.12, Normal=n.bump(n.noise(900, 5, .65, co), .35, .0004))
    tr = n.a("ShaderNodeBsdfTranslucent", {0: (.95, .45, .07, 1)})
    return n.surf(n.a("ShaderNodeMixShader", {0: .28, 1: p.outputs[0], 2: tr.outputs[0]}))


def mat_wood(light=(.55, .30, .13), dark=(.30, .14, .05), rough=.42, scale=1.0, axis='X'):
    n = N("MAT_Wood"); mp = n.a("ShaderNodeMapping", {"Vector": n.coord()})
    mp.inputs["Scale"].default_value = {'X': (6*scale, 90*scale, 90*scale), 'Z': (90*scale, 90*scale, 6*scale)}[axis]
    g = n.noise(1.6, 6, .6, mp.outputs[0], .6)
    p = n.pbsdf(Base_Color=n.ramp(g, [(.3, dark), (.62, light)]), Roughness=rough, Coat_Weight=.15, Coat_Roughness=.3,
                Normal=n.bump(g, .3, .0006))
    return n.surf(p)


def emit(name, col, strength):
    n = N(name); return n.surf(n.a("ShaderNodeEmission", {0: (*col, 1), 1: strength}))


# ---------------------------------------------------------------- world
def world(hdri, rot=0, light=1.0, cam=.3, tint=(1, .88, .68), cam_tint=(1, .9, .72), blur_cam=0):
    """HDRI lights the scene; the part the camera sees directly can be darker than what glass and honey refract."""
    w = bpy.data.worlds.new("World"); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear()
    A = lambda k: t.nodes.new(k)
    out, tc, mp, e = A("ShaderNodeOutputWorld"), A("ShaderNodeTexCoord"), A("ShaderNodeMapping"), A("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(os.path.join(ASSETS, "hdri", hdri), check_existing=True)
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
    t.links.new(tc.outputs["Generated"], mp.inputs[0]); t.links.new(mp.outputs[0], e.inputs[0])
    def bg(col, s):
        m = A("ShaderNodeMix"); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs[0].default_value = 1
        t.links.new(e.outputs[0], m.inputs[6]); m.inputs[7].default_value = (*col, 1)
        b = A("ShaderNodeBackground"); t.links.new(m.outputs[2], b.inputs[0]); b.inputs[1].default_value = s
        return b
    a, b = bg(tint, light), bg(cam_tint, cam)
    lp, mx = A("ShaderNodeLightPath"), A("ShaderNodeMixShader")
    t.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); t.links.new(a.outputs[0], mx.inputs[1]); t.links.new(b.outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], out.inputs[0])
    return w


# ---------------------------------------------------------------- geometry
def lathe(name, prof, mat, n=96, cap=True):
    """prof: [(r, z)...] revolved round Z."""
    V, F = [], []
    for r, z in prof:
        for i in range(n):
            a = 2*math.pi*i/n; V.append((r*math.cos(a), r*math.sin(a), z))
    for j in range(len(prof)-1):
        for i in range(n):
            k = (i+1) % n; F.append((j*n+i, j*n+k, (j+1)*n+k, (j+1)*n+i))
    if cap:
        F.append(tuple(range(n))[::-1]); m = (len(prof)-1)*n; F.append(tuple(range(m, m+n)))
    return mesh_obj(name, V, F, mat)


def hexr(theta, a, fil):
    """Radius of a hexagon (apothem a, filleted corners fil) in direction theta. A flat face points to -Y."""
    t = (theta+math.pi/2) % (math.pi/3)
    if t > math.pi/6: t -= math.pi/3
    t = abs(t); c = a-fil; cy = c*math.tan(math.pi/6)
    if a*math.tan(t) <= cy: return a/math.cos(t)
    d = c*math.cos(t)+cy*math.sin(t)
    return d+math.sqrt(max(0, d*d-(c*c+cy*cy-fil*fil)))


def hexloft(name, prof, mat, n=192, closed=False):
    """prof: [(apothem, z, roundness 0..1)]; roundness 1 = circle, used for the neck."""
    V, F = [], []
    for a, z, rd in prof:
        for i in range(n):
            t = 2*math.pi*i/n; r = hexr(t, a, min(a*.98, FIL))*(1-rd)+a*rd if rd < 1 else a
            V.append((r*math.cos(t), r*math.sin(t), z))
    m = len(prof)
    for j in range(m if closed else m-1):
        q = (j+1) % m
        for i in range(n):
            k = (i+1) % n; F.append((j*n+i, j*n+k, q*n+k, q*n+i))
    if not closed:
        F.append(tuple(range(n))[::-1]); F.append(tuple(range((m-1)*n, m*n)))
    return mesh_obj(name, V, F, mat)


def arc(cx, cz, r, a0, a1, k=6):
    return [(cx+r*math.cos(math.radians(a0+(a1-a0)*i/k)), cz+r*math.sin(math.radians(a0+(a1-a0)*i/k))) for i in range(k+1)]


JAR_A = .0375; FIL = .0024; FACE = 2*JAR_A*math.tan(math.pi/6)
LABEL_W = .0487; LABEL_H = LABEL_W*2943/3024; LABEL_Z = .0130


def ss(x, a, b):
    t = min(1, max(0, (x-a)/(b-a))); return t*t*(3-2*t)


def jar(parent=None, fill=1.0, label=True, lid=True, bubbles=True, honey=True, density=48):
    """11 cm hexagonal jar, 500 g fill, real wall thickness. Returns dict of parts under one empty."""
    root = link(bpy.data.objects.new("JAR", None)); P = {"root": root}
    A, t = JAR_A, .0026
    out = [(a, z, 0) for a, z in arc(A-.004, .004, .004, -90, 0)]
    out = [(.012, .0012, 0), (.024, .0010, 0), (A-.0075, .0002, 0)]+out
    out += [(A, .012, 0), (A, .040, 0), (A, .068, 0), (A, .0715, 0)]
    for i in range(1, 13):                                   # shoulder blends hexagon -> round neck
        u = i/12; ang = u*math.pi/2
        out.append((.0292+(A-.0292)*math.cos(ang)**1.15, .0715+.0135*math.sin(ang)**1.05, ss(u, .15, 1)))
    out += [(.0290, .0868, 1), (.0290, .0885, 1), (.0303, .0893, 1), (.0303, .0905, 1), (.0290, .0913, 1), (.0290, .0940, 1),
            (.0302, .0948, 1), (.0302, .0958, 1), (.0290, .0966, 1), (.0290, .1010, 1), (.0284, .1020, 1), (.0272, .1022, 1), (.0264, .1012, 1)]
    inn = [(.0264, .0860, 1)]
    for i in range(12, 0, -1):
        u = i/12; ang = u*math.pi/2
        inn.append((.0264+(A-t-.0264)*math.cos(ang)**1.15, .0702+.0128*math.sin(ang)**1.05, ss(u, .15, 1)))
    inn += [(A-t, .0702, 0), (A-t, .040, 0), (A-t, .013, 0)]
    inn += [(a, z, 0) for a, z in arc(A-t-.005, .0098, .005, 0, -90)] + [(.020, .0052, 0), (.008, .0056, 0)]
    prof = out+inn
    g = hexloft("Jar_Glass", prof, mat_glass()); P["glass"] = g; P["prof_glass"] = prof; P["n_out"] = len(out)
    if honey:
        e = .00008; top = .0100+(.0768-.0100)*fill; H = [(.008, .0056-e, 0), (.020, .0052-e, 0)]
        H += [(a+e, z-e, 0) for a, z in arc(A-t-.005, .0098, .005, -90, 0)]
        H = [h for h in H if h[1] < top]
        wall = [(a+e, z, rd) for a, z, rd in inn[::-1] if z > .0099 and z < top]
        H += [w for w in wall if w[1] > H[-1][1]+1e-5]
        la, lz, lr = H[-1]
        if top > .0702:                                     # find wall apothem at the fill line
            for (a1, z1, r1), (a0, z0, r0) in zip(inn, inn[1:]):
                if z0 <= top <= z1: f = (top-z0)/(z1-z0); la, lr = a0+(a1-a0)*f+e, r0+(r1-r0)*f
        H += [(la, top, lr), (la-.0008, top-.0006, lr), (la-.0024, top-.0010, lr), (la*.5, top-.0011, lr), (.002, top-.0011, lr)]
        P["honey"] = hexloft("Jar_Honey", H, mat_honey(density)); P["honey"].parent = root; P["prof_honey"] = H
        if bubbles:
            R = random.Random(4); n = N("MAT_Bubble")
            bm = bmesh.new()
            for _ in range(46):
                r = R.uniform(.00018, .0006)*(1 if R.random() < .85 else 1.5); a = R.uniform(0, 6.28); q = .031*math.sqrt(R.random())
                z = top-.0016-abs(R.gauss(0, .010))
                if z > .012: bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation((q*math.cos(a), q*math.sin(a), z)))
            for f in bm.faces: f.smooth = True; f.normal_flip()
            me = bpy.data.meshes.new("Bubbles"); bm.to_mesh(me); bm.free()
            me.materials.append(n.surf(n.pbsdf(Base_Color=(1, 1, 1, 1), Roughness=0, IOR=1.49, Transmission_Weight=1)))
            P["bubbles"] = link(bpy.data.objects.new("Bubbles", me)); P["bubbles"].parent = root
    if label:
        P["label"] = label_sheet(); P["label"].parent = root
    if lid:
        P["lid"] = lid_obj(); P["lid"].parent = root
    g.parent = root
    if parent: root.parent = parent
    return P


def wall_point(s, off):
    """Point and outward normal on the jar wall at arc length s from the centre of the front face."""
    if not hasattr(wall_point, "tab"):
        th = np.linspace(-math.pi, math.pi, 7201); r = np.array([hexr(-math.pi/2+t, JAR_A, FIL) for t in th])
        x, y = r*np.sin(th), -r*np.cos(th); d = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; d -= d[3600]
        wall_point.tab = (d, x, y)
    d, x, y = wall_point.tab
    px, py = np.interp(s, d, x), np.interp(s, d, y)
    qx, qy = np.interp(s+1e-5, d, x)-np.interp(s-1e-5, d, x), np.interp(s+1e-5, d, y)-np.interp(s-1e-5, d, y)
    l = math.hypot(qx, qy); nx, ny = qy/l, -qx/l
    return px+nx*off, py+ny*off, nx, ny


def label_sheet(img="label_flat.png", span=.0635, wrap=1.0, name="Jar_Label"):
    """The real artwork, art panel exactly on the front face; its plain purple margin carries on round both sides."""
    V, F, U = [], [], []; ns, nz = 260, 12
    for j in range(nz+1):
        for i in range(ns+1):
            s = (-span+2*span*i/ns)*wrap; x, y, _, _ = wall_point(s, .00012); v = j/nz
            V.append((x, y, LABEL_Z+LABEL_H*v)); U.append((.5+s/LABEL_W, v))
    for j in range(nz):
        for i in range(ns):
            a = j*(ns+1)+i; F.append((a, a+1, a+ns+2, a+ns+1))
    return mesh_obj(name, V, F, mat_paper(os.path.join(TEX, img)), uvs=U)


def lid_obj():
    r = .0326; z = .0
    p = [(.0300, .0862), (.0318, .0858)]+arc(r-.0009, .0868, .0009, -80, 60, 6)+[(r-.0003, .0885), (r-.0002, .0900), (r-.0002, .0985)]
    p += arc(r-.0024, .0992, .0022, 0, 90, 8)+[(.0290, .1014), (.0278, .1012), (.0268, .1004), (.0255, .1002), (.012, .1002), (.0005, .1002)]
    p = [(a, b+.0018) for a, b in p]
    o = lathe("Jar_Lid", p, mat_lid(), 160, cap=False)
    s = o.modifiers.new("thick", 'SOLIDIFY'); s.thickness = .0005; s.offset = -1
    return o


def curve_tube(name, pts, rads, mat, seg=28, flat=1.0, twist=0, closed_ends=True):
    """Sweep a (optionally flattened) round section along pts with parallel-transport frames."""
    P = [Vector(p) for p in pts]; V, F = [], []; n = len(P); nrm = None
    for j in range(n):
        T = (P[min(j+1, n-1)]-P[max(j-1, 0)]).normalized()
        if nrm is None: nrm = T.orthogonal().normalized()
        nrm = (nrm-T*nrm.dot(T)).normalized(); b = T.cross(nrm)
        for i in range(seg):
            a = 2*math.pi*i/seg+twist*j/n; V.append(P[j]+(nrm*math.cos(a)*flat+b*math.sin(a))*rads[j])
    for j in range(n-1):
        for i in range(seg):
            k = (i+1) % seg; F.append((j*seg+i, j*seg+k, (j+1)*seg+k, (j+1)*seg+i))
    F.append(tuple(range(seg))[::-1]); F.append(tuple(range((n-1)*seg, n*seg)))
    return mesh_obj(name, V, F, mat)


def drop(loc, r=.0042, mat=None, neck=.012, name="Honey_Drop"):
    """Hanging drop: sphere below, thinning neck above."""
    pr = []; th = math.radians(36)
    for i in range(1, 44): a = -math.pi/2+(math.pi/2+th)*i/43; pr.append((r*math.cos(a), r*math.sin(a)))
    p0 = Vector((r*math.cos(th), r*math.sin(th))); p1 = p0+Vector((-math.sin(th), math.cos(th)))*r*1.15     # tangent-continuous neck
    rn = r*.085; p3 = Vector((rn, p0.y+neck)); p2 = Vector((rn, p0.y+neck*.42))
    for i in range(1, 60):
        u = i/59; q = p0*(1-u)**3+p1*3*u*(1-u)**2+p2*3*u*u*(1-u)+p3*u**3; pr.append((q.x, q.y))
    o = lathe(name, [(max(a, 1e-5), b) for a, b in pr], mat or mat_honey(60), 96); o.location = loc
    return o


def comb(nx, ny, cell=.0054, depth=.010, mat=None, honey_mat=None, seed=1, fill=.75, cap=.12, hole=None, name="Comb"):
    """Honeycomb sheet in XY, cells open to +Z. Wall thickness, height and centre vary per cell."""
    R = random.Random(seed); V, F, HV, HF, CV, CF = [], [], [], [], [], []
    dx, dy = cell, cell*math.sqrt(3)/2; k = 24
    for iy in range(ny):
        for ix in range(nx):
            cx, cy = (ix+.5*(iy % 2)-nx/2)*dx, (iy-ny/2)*dy
            if hole and not hole(cx, cy): continue
            lift = .0004*mnoise.noise((cx*180, cy*180, seed)) + .0011*mnoise.noise((cx*40, cy*40, seed+5))
            wall = R.uniform(.80, .875); jx, jy = R.gauss(0, .00009), R.gauss(0, .00009); base = len(V)
            def hx(i, ap, fil):
                t = 2*math.pi*i/k+math.pi/k*0; q = hexr(t+math.pi/2+math.pi/2, ap, ap*fil); return q*math.cos(t+math.pi/2-math.pi/2), q*math.sin(t)
            rings = [(cell/2, .02, -depth), (cell/2, .02, lift-.00012), (cell/2*.965, .12, lift+R.uniform(.00004, .00014)),
                     (cell/2*(wall+.035), .35, lift+.00002), (cell/2*wall, .5, lift-.0004), (cell/2*(wall-.015), .5, -depth*.5), (cell/2*(wall-.05), .6, -depth*.96)]
            for q, (ap, fil, z) in enumerate(rings):
                for i in range(k):
                    x, y = hx(i, ap, fil); f = 0 if q < 2 else 1
                    V.append((cx+x+jx*f, cy+y+jy*f, z+(R.gauss(0, .00003) if q in (2, 3) else 0)))
            for q in range(len(rings)-1):
                for i in range(k):
                    j = (i+1) % k; F.append((base+q*k+i, base+q*k+j, base+(q+1)*k+j, base+(q+1)*k+i))
            F.append(tuple(base+(len(rings)-1)*k+i for i in range(k)))
            u = R.random()
            if u < cap+fill:
                capd = u < cap; ap = cell/2*(wall+.01); z0 = lift-.00025 if capd else -depth*R.uniform(.10, .34); dome = .0005 if capd else -.00035
                VV, FF = (CV, CF) if capd else (HV, HF); b = len(VV)
                for q in range(5):
                    s = 1-q/5
                    for i in range(k):
                        x, y = hx(i, ap*s, .5); VV.append((cx+x+jx, cy+y+jy, z0+dome*(1-s*s)))
                VV.append((cx+jx, cy+jy, z0+dome))
                for q in range(4):
                    for i in range(k):
                        j = (i+1) % k; FF.append((b+q*k+i, b+q*k+j, b+(q+1)*k+j, b+(q+1)*k+i))
                for i in range(k): FF.append((b+4*k+i, b+4*k+(i+1) % k, b+5*k))
                if not capd:                                 # close the honey plug so absorption has a volume
                    b2 = len(HV)
                    for i in range(k): x, y = hx(i, ap*.97, .5); HV.append((cx+x+jx, cy+y+jy, -depth*.93))
                    for i in range(k): j = (i+1) % k; HF.append((b+j, b+i, b2+i, b2+j))
                    HF.append(tuple(b2+i for i in range(k))[::-1])
    root = link(bpy.data.objects.new(name, None)); mw = mat or mat_wax()
    for o in (mesh_obj(name+"_wax", V, F, mw), mesh_obj(name+"_cap", CV, CF, mw) if CV else None,
              mesh_obj(name+"_honey", HV, HF, honey_mat or mat_honey(150, "MAT_CombHoney", col=(1, .66, .03))) if HV else None):
        if o: o.parent = root
    return root


def bee(scale=1.0, seed=3):
    """Honey bee, 13 mm, head points to +X. Every moving part is its own object with its origin on the joint:
    BEE_abdomen, BEE_head, BEE_ant_*, BEE_leg_<side><0-2> (shape key 'fly' = tucked, knee bent) and BEE_wing_<side><0-1>."""
    root = link(bpy.data.objects.new("BEE", None)); R = random.Random(seed)
    WAIST, NECK = Vector((-.0008, 0, .0001)), Vector((.0029, 0, 0))
    def part(o, name, pivot=(0, 0, 0)):
        o.name = "BEE_"+name; pv = Vector(pivot); M = Matrix.Translation(-pv)
        if o.data.shape_keys: o.data.transform(M, shape_keys=True)
        else: o.data.transform(M)
        o.location = pv; o.parent = root; return o
    def ell(c, r, mat, tilt=0):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1)
        me = bpy.data.meshes.new("ell"); bm.to_mesh(me); bm.free(); me.polygons.foreach_set("use_smooth", [True]*len(me.polygons))
        me.transform(Matrix.Translation(c) @ Matrix.Rotation(tilt, 4, 'Y') @ Matrix.Diagonal((*r, 1))); me.materials.append(mat); return link(bpy.data.objects.new("ell", me))
    n = N("MAT_BeeAbdomen"); geo = n.a("ShaderNodeAttribute", attribute_name="along").outputs["Fac"]; co = n.coord()
    st = n.math('SINE', n.math('MULTIPLY', n.math('ADD', geo, n.math('MULTIPLY', n.noise(900, 2, .5, co), .0005)), 3200))
    ab = n.surf(n.pbsdf(Base_Color=n.ramp(n.math('ADD', n.math('MULTIPLY', st, .5), .5), [(.42, (.022, .010, .004)), (.62, (.52, .21, .035))]), Roughness=.32, Coat_Weight=.4))
    n = N("MAT_BeeDark"); dk = n.surf(n.pbsdf(Base_Color=(.03, .016, .008, 1), Roughness=.4))
    n = N("MAT_BeeHair"); hr = n.surf(n.pbsdf(Base_Color=(.50, .27, .08, 1), Roughness=.7, Sheen_Weight=.4))
    A = ell((-.0043, 0, -.0006), (.0040, .0021, .0020), ab, -.18); at = A.data.attributes.new("along", 'FLOAT', 'POINT'); at.data.foreach_set("value", [v.co.x for v in A.data.vertices])
    part(A, "abdomen", WAIST); part(ell((.0010, 0, .0002), (.0021, .0019, .0018), dk), "thorax"); H = part(ell((.0039, 0, -.0003), (.0011, .0015, .0014), dk), "head", NECK)
    def sub(o, par): M = o.location-par.location; o.parent = par; o.location = M; return o
    for s in (-1, 1): sub(part(ell((.0043, s*.0011, -.0001), (.0007, .0005, .0010), dk), f"eye_{s}", NECK), H)
    for nm, par, pv, c, r, cnt, ln in (("hair_thorax", None, (0, 0, 0), (.0010, 0, .0002), (.0021, .0019, .0018), 2600, .0011), ("hair_head", H, NECK, (.0039, 0, -.0003), (.0011, .0015, .0014), 500, .0005),
                                       ("hair_abdomen", A, WAIST, (-.0036, 0, -.0005), (.0036, .0021, .0020), 1200, .0006)):
        V, F = [], []
        for _ in range(cnt):
            d = Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized(); p = Vector(c)+Vector((d.x*r[0], d.y*r[1], d.z*r[2]))
            q = p+(d+Vector((-.45+R.gauss(0, .25), R.gauss(0, .25), R.gauss(0, .25))))*ln*R.uniform(.5, 1); s = d.orthogonal().normalized()*.000022; t = d.cross(s.normalized())*.000022
            b = len(V); V += [p+s, p-s*.5+t, p-s*.5-t, q]; F += [(b, b+1, b+3), (b+1, b+2, b+3), (b+2, b, b+3)]
        h = part(mesh_obj(nm, V, F, hr, smooth=False), nm, pv)
        if par: sub(h, par)
    def limb(L): return [Vector(L[j]).lerp(Vector(L[j+1]), u/6) for j in range(3) for u in range(6)]+[Vector(L[3])]
    for s in (-1, 1):
        for i, x in enumerate((.0022, .0008, -.0005)):
            hip = (x, s*.0012, -.0010); rad = [.00026-.00016*k/18 for k in range(19)]
            stand = [hip, (x+.0012*(1-i), s*.0034, .0002), (x+.0020*(1-i), s*.0046, -.0024), (x+.0026*(1-i)-.0004, s*.0052, -.0036)]
            fly = [[hip, (x+.0016, s*.0019, -.0016), (x+.0007, s*.0015, -.0030), (x-.0004, s*.0012, -.0033)],                    # front pair folded under the chin
                   [hip, (x+.0004, s*.0024, -.0020), (x-.0018, s*.0022, -.0036), (x-.0032, s*.0019, -.0045)],
                   [hip, (x-.0012, s*.0023, -.0020), (x-.0036, s*.0022, -.0042), (x-.0050, s*.0019, -.0056)]][i]              # hind pair trails and hangs
            o = curve_tube("leg", limb(stand), rad, dk, 8); g = curve_tube("leg_fly", limb(fly), rad, dk, 8); co = np.empty(len(g.data.vertices)*3, np.float32); g.data.vertices.foreach_get("co", co); bpy.data.objects.remove(g)
            o.shape_key_add(name="Basis"); o.shape_key_add(name="fly").data.foreach_set("co", co); part(o, f"leg_{s}{i}", hip)
        b0 = Vector((.0047, s*.0004, .0005)); o = curve_tube("ant", [b0.lerp(Vector((.0066, s*.0013, .0006)), u/8)+Vector((0, 0, .0009*math.sin(u/8*3.1))) for u in range(9)], [.00009]*9, dk, 6); sub(part(o, f"ant_{s}", b0), H)
    n = N("MAT_BeeWing"); uv = n.coord("UV")
    vein = n.a("ShaderNodeTexVoronoi", {"Vector": uv, "Scale": 5.5}, feature='DISTANCE_TO_EDGE').outputs[0]
    v = n.ramp(vein, [(.015, (.15, .07, .02)), (.05, (1, 1, 1))])
    g = n.pbsdf(Base_Color=(.95, .85, .65, 1), Roughness=.16, Specular_IOR_Level=.8, Thin_Film_Thickness=350)
    tr = n.a("ShaderNodeBsdfTransparent", {0: v}); lit = n.a("ShaderNodeAddShader", {0: g.outputs[0], 1: n.a("ShaderNodeBsdfTranslucent", {0: (.62, .52, .36, 1)}).outputs[0]})
    mx = n.a("ShaderNodeMixShader", {0: .20, 1: tr.outputs[0], 2: lit.outputs[0]}); mx.name = "WING_DENSITY"; wm = n.surf(mx)
    for s in (-1, 1):
        for w_, (L, w, x) in enumerate(((.0092, .0031, .0016), (.0064, .0024, .0004))):
            V, F, U = [], [], []
            for i in range(17):
                u = i/16; ww = w*(math.sin(math.pi*min(1, u*.97+.03)**.72)**.75); lead = .0008*math.sin(u*3.1)
                for j in range(6):
                    q = j/5; V.append((lead-ww*q, s*L*u, .0004*math.sin(q*3.1)*math.sin(u*3))); U.append((u, q*.35))
            for i in range(16):
                for j in range(5): F.append((i*6+j, i*6+j+1, i*6+j+7, i*6+j+6))
            o = mesh_obj("wing", V, F, wm, uvs=U); o.name = f"BEE_wing_{s}{w_}"; o.parent = root; o.location = (x, s*.0008, .0017+(.0002 if w_ == 0 else 0)); o.rotation_euler = wing_rot(s, w_, 0, 1.0)
    root.scale = (scale,)*3
    return root


def wing_rot(s, hind, ph, fold, amp=1.0):
    """Wing joint angles. ph = phase of the beat in radians, fold 1 = laid back over the abdomen, 0 = flying (long fore-aft sweep, up-down lift, twist at each turn)."""
    q = ph-(.35 if hind else 0); sw = .42+(.18 if hind else 0)-.92*amp*math.sin(q); up = .50+.78*amp*math.sin(q+.45); tw = -.55*amp*math.cos(q)
    m = lambda a, b: a+(b-a)*fold
    return (s*m(up, .10 if hind else .16), m(tw, 0), s*m(sw, 1.33 if hind else 1.18))


def sal_leaf(L=.13, W=.075, curl=.012, mat=None, name="Sal_Leaf"):
    """Broad ovate sal leaf with raised midrib and side veins."""
    V, F, U = [], [], []; nu, nv = 60, 25
    for i in range(nu+1):
        u = i/nu; w = W/2*(math.sin(math.pi*u**.78)**.8)*(1-.25*u)*1.15+1e-5
        for j in range(nv):
            v = j/(nv-1)*2-1; z = curl*(math.sin(u*2.6)*.9-u*u*1.1)+abs(v)**1.5*w*.24+.0011*math.sin((u*17-abs(v)*3.2)*2*math.pi/1.5)*abs(v)**.6*.55
            V.append((u*L, v*w, z)); U.append((u, v*.5+.5))
    for i in range(nu):
        for j in range(nv-1): a = i*nv+j; F.append((a, a+nv, a+nv+1, a+1))
    return mesh_obj(name, V, F, mat or mat_sal(), uvs=U)


def mat_sal():
    n = N("MAT_SalLeaf"); s = n.a("ShaderNodeSeparateXYZ", {0: n.coord("UV")}); u, v = s.outputs[0], s.outputs[1]
    av = n.math('ABSOLUTE', n.math('MULTIPLY', n.math('SUBTRACT', v, .5), 2))
    side = n.math('ABSOLUTE', n.math('SINE', n.math('MULTIPLY', n.math('SUBTRACT', n.math('MULTIPLY', u, 17), n.math('MULTIPLY', av, 3.2)), math.pi/1.5)))
    line = n.math('MAXIMUM', n.ramp(side, [(.0, (1, 1, 1)), (.13, (0, 0, 0))]), n.ramp(av, [(.012, (1, 1, 1)), (.05, (0, 0, 0))]))
    net = n.a("ShaderNodeTexVoronoi", {"Vector": n.coord(), "Scale": 520}, feature='DISTANCE_TO_EDGE').outputs[0]
    base = n.ramp(n.noise(38, 5, .6, n.coord(), .5), [(.3, (.018, .055, .008)), (.6, (.045, .115, .014)), (.85, (.12, .16, .02))])
    c = n.mix(n.math('MULTIPLY', line, .6), base, (.20, .27, .06))
    p = n.pbsdf(Base_Color=c, Roughness=n.math('ADD', .24, n.math('MULTIPLY', n.noise(260, 5, .6, n.coord()), .22)), Specular_IOR_Level=.6,
                Normal=n.bump(n.math('ADD', line, n.math('MULTIPLY', net, .5)), .30, .0005))
    tr = n.a("ShaderNodeBsdfTranslucent", {0: n.mix(.5, c, (.32, .48, .03))})
    return n.surf(n.a("ShaderNodeMixShader", {0: .34, 1: p.outputs[0], 2: tr.outputs[0]}))


def ribbon(r0=.056, r1=.050, z0=-.004, z1=.135, turns=2.35, width=.0062, phase=0, mat=None, k=420, head=1.0, seed=2, name="Honey_Ribbon"):
    """Thick honey ribbon spiralling round the jar; the leading end tapers."""
    P, W = [], []
    for i in range(int(k*head)+1):
        u = i/k; a = phase+turns*2*math.pi*u; r = r0+(r1-r0)*u+.0045*mnoise.noise((u*5, seed, 0)); z = z0+(z1-z0)*u**1.08+.004*mnoise.noise((u*6, 3, seed))
        P.append((r*math.cos(a), r*math.sin(a), z))
        t = ss(u, 0, .10)*ss(head-u, 0, .16); W.append(max(.00025, width*t*(.78+.34*mnoise.noise((u*13, 9, seed))+.15*mnoise.noise((u*41, 2, seed)))))
    o = curve_tube(name, P, W, mat or mat_honey(260, "MAT_RibbonHoney", col=(1, .68, .03)), 32, flat=.42)
    m = o.modifiers.new("s", 'SUBSURF'); m.levels = m.render_levels = 1
    return o


def stripe_gobo(loc, target, w=.12, h=.07, pitch=.0092, shift=0.0, rot=0, seed=4, fat=.30, name="GOBO_TigerStripes"):
    """Tapered, forked tiger stripes cut as geometry, between key light and set. Never seen by camera.
    Animate the object along its local X to make the shadows glide."""
    R = random.Random(seed); V, F = [], []
    def blade(x, y0, y1, width, lean, ph):
        k = 40; b = len(V)
        for i in range(k+1):
            t = i/k; y = y0+(y1-y0)*t; c = x+lean*(y-y0)+pitch*.42*math.sin(ph+y/h*4.2)+pitch*.22*mnoise.noise((y/pitch*.55, x*90, seed))
            q = width*(math.sin(math.pi*min(1, t*.96+.02))**.65)*(1+.45*mnoise.noise((y/pitch*.8, x*70, seed+3))); V.extend([(c-q, y, 0), (c+q, y, 0)])
        for i in range(k): F.append((b+2*i, b+2*i+1, b+2*i+3, b+2*i+2))
    n = int(w/pitch)
    for i in range(n):
        x = -w/2+(i+.5)*pitch+R.gauss(0, pitch*.10); up = i % 2; ph = i*.35; ww = pitch*fat*R.uniform(.75, 1.15)
        lo, hi = (-h*.55, h*R.uniform(.02, .40)) if up else (-h*R.uniform(.02, .40), h*.55)
        blade(x, lo, hi, ww, R.uniform(-.05, .05), ph)
        if R.random() < .55:                                  # fork
            m = lo+(hi-lo)*R.uniform(.35, .55); blade(x+pitch*.10, m, m+(h*.38 if up else -h*.38), ww*.55, (.30 if up else -.30)*R.choice((1, .7)), ph)
        if R.random() < .5: q = R.uniform(-.3, .3)*h; blade(x+pitch*.5, q-h*.11, q+h*.11, ww*.40, R.uniform(-.1, .1), ph)
    n = N("MAT_Gobo"); o = mesh_obj(name, V, F, n.surf(n.a("ShaderNodeBsdfDiffuse", {0: (0, 0, 0, 1)})), smooth=False)
    o.location = loc; look(o, target); o.rotation_euler = (o.rotation_euler.to_matrix() @ Matrix.Rotation(rot, 3, 'Z')).to_euler()
    o.location += o.rotation_euler.to_matrix() @ Vector((shift, 0, 0))
    o.visible_camera = o.visible_glossy = o.visible_transmission = o.visible_diffuse = False
    return o


def stump(r=.165, h=.17, seed=7):
    """Clean-cut stump like the reference image: real bark photo-texture displacement, procedural rings, cracks."""
    from PIL import Image
    im = Image.open(os.path.join(ASSETS, "tex", "pine_bark_Displacement.jpg")); D = np.asarray(im.convert("F") if im.mode != "I;16" else im, np.float32); D = (D-D.min())/(D.max()-D.min())
    n, m = 900, 150; V, U, F = [], [], []; H, W = D.shape
    def rim(a): return r*(1+.045*mnoise.noise((math.cos(a)*1.3, math.sin(a)*1.3, seed))+.02*mnoise.noise((math.cos(a)*4, math.sin(a)*4, seed)))
    for j in range(m+1):
        v = j/m; z = -h+h*v
        for i in range(n):
            a = 2*math.pi*i/n; d = D[int((1-v*.42) % 1*(H-1)), int(i/n*2.0 % 1*(W-1))]
            q = rim(a)*(1+.12*(1-v)**2)+(d-.62)*.016*(1-ss(v, .985, 1)*.6); V.append((q*math.cos(a), q*math.sin(a), z-.0015*ss(v, .97, 1))); U.append((i/n*2, v*.42))
    for j in range(m):
        for i in range(n): k = (i+1) % n; F.append((j*n+i, j*n+k, (j+1)*n+k, (j+1)*n+i))
    b = N("MAT_Bark"); uv = b.coord("UV"); p = os.path.join(ASSETS, "tex", "pine_bark_")
    nm = b.a("ShaderNodeNormalMap", {"Color": b.img(p+"nor_gl.jpg", uv, noncolor=True).outputs[0], "Strength": .8})
    geo = b.a("ShaderNodeSeparateXYZ", {0: b.coord()}); mossf = b.ramp(b.noise(16, 6, .65, b.coord()), [(.50, (0, 0, 0)), (.62, (1, 1, 1))])
    col = b.mix(b.math('MULTIPLY', mossf, .75), b.img(p+"Diffuse.jpg", uv).outputs[0], (.055, .085, .012))
    side = mesh_obj("Stump_Bark", V, F, b.surf(b.pbsdf(Base_Color=col, Roughness=.88, Normal=nm.outputs[0])), uvs=U)
    V, F = [(0, 0, 0)], []; R = 110
    crack = [(random.Random(seed+c).uniform(0, 6.28), random.Random(seed*3+c).uniform(.35, 1)) for c in range(9)]
    for j in range(1, R+1):
        for i in range(n//2):
            a = 4*math.pi*i/n; q = j/R*(rim(a)-.0035); z = .0011*mnoise.noise((q*math.cos(a)*30, q*math.sin(a)*30, 2))
            for ca, cl in crack:
                da = (a-ca-.10*mnoise.noise((q*40, ca, 0))+math.pi) % (2*math.pi)-math.pi; ww = .0011*ss(j/R, 1-cl, 1.05)
                if ww > 0: z -= .0045*ss(j/R, 1-cl, 1)*math.exp(-(da*q/ww)**2) if ww > 1e-5 else 0
            z -= .004*ss(j/R, .965, 1); V.append((q*math.cos(a), q*math.sin(a), z))
    k = n//2
    for i in range(k): F.append((0, 1+i, 1+(i+1) % k))
    for j in range(R-1):
        for i in range(k): q = (i+1) % k; F.append((1+j*k+i, 1+(j+1)*k+i, 1+(j+1)*k+q, 1+j*k+q))
    t = N("MAT_StumpTop"); co = t.coord(); s = t.a("ShaderNodeSeparateXYZ", {0: co})
    rad = t.math('SQRT', t.math('ADD', t.math('POWER', s.outputs[0], 2), t.math('POWER', s.outputs[1], 2)))
    wob = t.math('ADD', rad, t.math('MULTIPLY', t.noise(14, 3, .5, co), .012))
    def rings(scale, lo, hi):                                # growth rings: uneven spacing, not a regular wave
        w = t.a("ShaderNodeTexNoise", {"W": t.math('MULTIPLY', wob, scale), "Scale": 1, "Detail": 2, "Roughness": .6}, noise_dimensions='1D').outputs[0]
        return t.ramp(w, [(lo, (0, 0, 0)), (hi, (1, 1, 1))])
    ring = t.math('MULTIPLY', rings(620, .45, .66), t.math('ADD', .30, t.noise(120, 3, .6, co))); big = rings(110, .42, .62)
    c = t.mix(t.math('MULTIPLY', ring, .85), (.46, .27, .125), (.20, .095, .036)); c = t.mix(t.math('MULTIPLY', big, .35), c, (.30, .15, .06))
    c = t.mix(t.math('MULTIPLY', t.ramp(t.noise(26, 6, .7, co), [(.45, (0, 0, 0)), (.75, (1, 1, 1))]), .6), c, (.10, .062, .03))
    dep = t.ramp(t.math('ADD', t.math('MULTIPLY', s.outputs[2], 200), .9), [(.0, (0, 0, 0)), (.55, (1, 1, 1))]); c = t.mix(dep, (.03, .015, .008), c)
    top = mesh_obj("Stump_Top", V, F, t.surf(t.pbsdf(Base_Color=c, Roughness=t.math('ADD', .52, t.math('MULTIPLY', t.noise(60, 4, .6, co), .3)),
                   Normal=t.bump(t.math('ADD', ring, t.noise(420, 5, .7, co)), .38, .0007))))
    top.location.z = .0005
    return side, top, rim


_cache = {}


def asset(name, pick):
    """Mesh objects of a CC0 Poly Haven model whose names pass pick()."""
    if name not in _cache:
        with bpy.data.libraries.load(os.path.join(ASSETS, name, name+".blend")) as (a, b): b.objects = list(a.objects)
        _cache[name] = [o for o in b.objects if o and o.type == 'MESH']
    return [o for o in _cache[name] if pick(o.name)]


def place(src, loc, rot=(0, 0, 0), scale=1.0):
    o = bpy.data.objects.new(src.name+"_i", src.data); link(o)
    o.location = loc; o.rotation_euler = rot; o.scale = (scale,)*3 if not hasattr(scale, "__len__") else scale
    return o


def blossom(src, keep=.32, name="Blossom"):
    """Cut the flower heads off a scanned plant: keep the top part only, centred on the origin."""
    me = src.data.copy(); bm = bmesh.new(); bm.from_mesh(me); zs = [v.co.z for v in bm.verts]; cut = max(zs)-(max(zs)-min(zs))*keep
    seen, best = set(), None; bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < cut], context='VERTS')
    top = max(bm.verts, key=lambda v: v.co.z).co.copy(); rad = (max(zs)-min(zs))*keep*.62
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co-top).length > rad], context='VERTS')
    c = sum((v.co for v in bm.verts), Vector())/max(1, len(bm.verts)); bmesh.ops.translate(bm, verts=bm.verts, vec=-c)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name+"_"+src.name, me); o["rad"] = rad
    return o


def no_light(light, objs):
    """Light linking: this light does not touch objs."""
    c = bpy.data.collections.get("LL_"+light.name) or bpy.data.collections.new("LL_"+light.name); light.light_linking.receiver_collection = c
    for o in objs:
        c.objects.link(o); c.collection_objects[-1].light_linking.link_state = 'EXCLUDE'


def god_rays(origin, angle, n=7, seed=3, strength=.12, col=(1, .74, .38), y=(.25, .9), length=1.6):
    """Soft additive light shafts behind the subject (camera only)."""
    R = random.Random(seed); m = N("MAT_Shaft"); uv = m.a("ShaderNodeSeparateXYZ", {0: m.coord("UV")})
    e = m.math('SINE', m.math('MULTIPLY', uv.outputs[0], math.pi)); f = m.math('POWER', m.math('SUBTRACT', 1, uv.outputs[1], True), 1.5)
    g = m.math('MULTIPLY', m.math('MULTIPLY', m.math('POWER', e, 2), f), strength)
    m.surf(m.a("ShaderNodeAddShader", {0: m.a("ShaderNodeEmission", {0: (*col, 1), 1: g}).outputs[0], 1: m.a("ShaderNodeBsdfTransparent").outputs[0]}))
    for i in range(n):
        a = math.radians(angle+R.uniform(-9, 9)); d = Vector((math.cos(a), 0, math.sin(a))); q = Vector((-d.z, 0, d.x)); w0, w1 = R.uniform(.012, .03), R.uniform(.05, .13)
        p = Vector(origin)+Vector((R.uniform(-.22, .22), R.uniform(*y), R.uniform(-.05, .05)))
        o = mesh_obj("Shaft", [p-q*w0, p+q*w0, p+d*length+q*w1, p+d*length-q*w1], [(0, 1, 2, 3)], m.m, smooth=False, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_shadow = False


def dipper(mat=None):
    """Wooden honey dipper along +X; the head is at the origin."""
    p = [(.0005, -.0225), (.0065, -.0222), (.0098, -.0205), (.0118, -.0170)]
    for i in range(5):
        x = -.0165+i*.0072; p += [(.0128, x+.0004), (.0133, x+.0018), (.0131, x+.0034), (.0120, x+.0045), (.0086, x+.0049), (.0084, x+.0062), (.0118, x+.0068)]
    p += [(.0110, .0205), (.0075, .0235), (.0050, .0262), (.0044, .032), (.0044, .10), (.0050, .165), (.0046, .172), (.002, .1745)]
    o = lathe("Dipper", p, mat or mat_wood(axis='Z'), 72); o.modifiers.new("b", 'BEVEL').width = .0004
    return o


def render(path):
    s = bpy.context.scene; s.render.filepath = path; s.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
