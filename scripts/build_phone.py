"""Build the phone as real geometry -> models/phone.blend + models/phone.glb
Modelled in mm (X width, Y height, Z depth, screen = +Z), then converted to metres,
standing upright with the screen facing -Y (Blender front view)."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Matrix
from mathutils.geometry import tessellate_polygon
W, H, T = 71.0, 147.0, 8.0
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEX = ROOT + "/models/textures/"
TO_WORLD = Matrix.Scale(.001, 4) @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"; scene.unit_settings.length_unit = "MILLIMETERS"
col = bpy.data.collections.new("PHONE"); scene.collection.children.link(col)
root = bpy.data.objects.new("PHONE_ROOT", None); root.empty_display_size = .02; col.objects.link(root)

# ---------- materials ----------
def srgb(h): return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055)**2.4) for c in (int(h[i:i+2], 16) / 255 for i in (0, 2, 4))) + (1,)
def mat(name, color="808080", **kw):
    m = bpy.data.materials.new("MAT_" + name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = srgb(color)
    for k, v in kw.items(): b.inputs[k.replace("_", " ")].default_value = v
    return m, m.node_tree, b
def img(nt, f, data=True, label=None):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(TEX + f)
    if data: n.image.colorspace_settings.name = "Non-Color"
    if label: n.name = n.label = label
    return n
def brushed(name, color):
    m, nt, b = mat(name, color, Metallic=1.0, Roughness=.35)
    t = img(nt, "titanium_orm.png"); s = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs["Roughness"]); nt.links.new(s.outputs[2], b.inputs["Metallic"])
    nn, nm = img(nt, "titanium_normal.png"), nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(nn.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return m
TI = brushed("Titanium_Brushed", "A3A09A")
RING = mat("Titanium_Ring", "B2AFA9", Metallic=1.0, Roughness=.24)[0]
BAND = mat("Antenna_Band", "55534F", Roughness=.5)[0]
DARK = mat("Recess_Dark", "0B0B0C", Roughness=.6)[0]
BACK = mat("Back_Glass_Matte", "83827E", Roughness=.52, IOR=1.5)[0]
CAMG = mat("Camera_Glass_Satin", "83827E", Roughness=.27, IOR=1.5)[0]
BEZEL = mat("Bezel_Black", "020203", Roughness=.5, Specular_IOR_Level=.05)[0]
BARREL = mat("Lens_Barrel", "050506", Roughness=.30, Specular_IOR_Level=.3)[0]
COAT = mat("Lens_Coating", "05070F", Roughness=.05, IOR=1.8, Specular_Tint=(.35, .5, 1, 1))[0]
CLEAR = mat("Lens_Cover_Glass", "FFFFFF", Roughness=.0, IOR=1.45, Transmission_Weight=1.0)[0]
FLASH = mat("Flash_Diffuser", "B9B2A6", Roughness=.3)[0]
SENSOR = mat("Sensor_Black", "120F10", Roughness=.12)[0]
GLASS, nt, b = mat("Front_Glass", "FFFFFF", IOR=1.38, Transmission_Weight=1.0)
t = img(nt, "glass_rough.png", label="FINGERPRINTS"); s = nt.nodes.new("ShaderNodeSeparateColor")
nt.links.new(t.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs["Roughness"])
SCREEN, nt, b = mat("Screen_Emission", "000000", Roughness=1.0, Emission_Strength=1.0, Specular_IOR_Level=0.0)
t = img(nt, "lockscreen.png", data=False, label="SCREEN_IMAGE")   # swap this image to change the screen
t.extension = "EXTEND"; nt.links.new(t.outputs[0], b.inputs["Emission Color"])

# ---------- geometry helpers ----------
def outline(w, h, a, n=2.5, seg=20, breaks=()):
    """Closed CCW rounded rectangle with superellipse corners (extent a).
    breaks: (side, pos, width) grooves on straight sides. Returns points, normals, groove inset, band flag."""
    P, N, G, F = [], [], [], []
    th = np.linspace(0, math.pi / 2, seg + 1); cx, cy = w / 2 - a, h / 2 - a
    for q, (sx, sy, rev, side) in enumerate([(1, 1, 0, "top"), (-1, 1, 1, "left"), (-1, -1, 0, "bottom"), (1, -1, 1, "right")]):
        for t in (th[::-1] if rev else th):
            c, s = max(math.cos(t), 0), max(math.sin(t), 0)
            x, y = c**(2 / n), s**(2 / n); nx, ny = x**(n - 1), y**(n - 1); l = math.hypot(nx, ny)
            p = (sx * (cx + a * x), sy * (cy + a * y))
            if P and math.dist(p, P[-1]) < 1e-6: continue
            P.append(p); N.append((sx * nx / l, sy * ny / l)); G.append(0); F.append(0)
        for sd, pos, bw in breaks:
            if sd != side: continue
            ax = 0 if sd in ("top", "bottom") else 1; d = -1 if sd in ("top", "left") else 1
            fix = {"top": h / 2, "bottom": -h / 2, "left": -w / 2, "right": w / 2}[sd]
            nn = {"top": (0, 1), "bottom": (0, -1), "left": (-1, 0), "right": (1, 0)}[sd]
            for o, g, f in [(-bw/2, 0, 1), (-bw/2 + .05, .04, 1), (bw/2 - .05, .04, 1), (bw/2, 0, 0)]:
                v = pos + d * o; P.append((v, fix) if ax == 0 else (fix, v)); N.append(nn); G.append(g); F.append(f)
    if math.dist(P[0], P[-1]) < 1e-6: [L.pop() for L in (P, N, G, F)]
    return np.array(P), np.array(N), np.array(G, float), F

def finish(bm, name, mats, world=True, angle=32, wn=True):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    if world: to_world(ob, angle, wn)
    return ob
def to_world(ob, angle=32, wn=True):
    me = ob.data; me.transform(TO_WORLD); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle))
    if wn:
        m = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL"); m.keep_sharp = True; m.weight = 100
    ob.parent = root

def loft(ol, prof, closed=False, caps=(True, True), fmap=None, matfn=None, uv=None, center=(0, 0)):
    """Sweep outline through profile [(inset, z)]. fmap maps (p, q, n) -> xyz. uv: 'brush' or 'planar'."""
    P, N, G, F = ol; bm = bmesh.new(); k = len(P); uvl = bm.loops.layers.uv.new("UVMap")
    fmap = fmap or (lambda p, q, z: (p, q, z))
    S = np.r_[0, np.cumsum(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1))]
    V = np.r_[0, np.cumsum([math.dist(prof[i], prof[(i + 1) % len(prof)]) for i in range(len(prof))])]
    rings = []
    for d, z in prof:
        q = P - N * (d + (G if d < 1.3 else 0 * G))[:, None] + np.array(center)
        rings.append([bm.verts.new(fmap(x, y, z)) for x, y in q])
    for j in range(len(prof) if closed else len(prof) - 1):
        a, b_ = rings[j], rings[(j + 1) % len(prof)]
        for i in range(k):
            i2 = (i + 1) % k; f = bm.faces.new((a[i], a[i2], b_[i2], b_[i]))
            if matfn: f.material_index = matfn(j, F[i])
            if uv == "brush":
                for l, (u, v) in zip(f.loops, ((S[i], V[j]), (S[i+1], V[j]), (S[i+1], V[j+1]), (S[i], V[j+1]))): l[uvl].uv = (u / 60, v / 12)
    if not closed:
        for c, r in zip(caps, (rings[0], rings[-1])):
            if c: bm.faces.new(r)
    if uv == "planar":
        for f in bm.faces:
            for l in f.loops: l[uvl].uv = (l.vert.co.x / W + .5, l.vert.co.y / H + .5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def arc(d0, z0, rd, rz, a0, a1, n=8):
    return [(d0 + rd * math.cos(a), z0 + rz * math.sin(a)) for a in np.linspace(math.radians(a0), math.radians(a1), n + 1)]

def flat(name, outer, hole, z, m, size=None):
    """Flat sheet with an optional hole, UV 0-1 over its bounding box."""
    loops = [[(*p, 0) for p in outer]] + ([[(*p, 0) for p in hole]] if hole is not None else [])
    tri = tessellate_polygon(loops); pts = [p for L in loops for p in L]
    w, h = np.ptp(outer[:, 0]), np.ptp(outer[:, 1]); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    vs = [bm.verts.new((x, y, z)) for x, y, _ in pts]
    for a in tri:
        f = bm.faces.new([vs[i] for i in a]); f.normal_update()
        if f.normal.z < 0: f.normal_flip()
        for l in f.loops: l[uvl].uv = (l.vert.co.x / w + .5, l.vert.co.y / h + .5)
    return finish(bm, name, [m], wn=False)

def lathe(name, prof, mats, idx, cx, cy, z0, seg=128, extra=()):
    """Revolve (radius, height) profiles; height points out of the back (-Z)."""
    bm = bmesh.new()
    for pr, ix in [(prof, idx), *extra]:
        rings = []
        for r, h in pr:
            rings.append([bm.verts.new((cx, cy, z0 - h))] if r < 1e-6 else
                         [bm.verts.new((cx + r * math.cos(2*math.pi*i/seg), cy + r * math.sin(2*math.pi*i/seg), z0 - h)) for i in range(seg)])
        for j in range(len(rings) - 1):
            a, b_ = rings[j], rings[j + 1]
            for i in range(seg):
                i2 = (i + 1) % seg
                vs = [a[i % len(a)], a[i2 % len(a)], b_[i2 % len(b_)], b_[i % len(b_)]]
                vs = list(dict.fromkeys(vs)); f = bm.faces.new(vs); f.material_index = ix[j] if isinstance(ix, list) else ix
    bm.normal_update()
    for f in bm.faces:
        pass
    ob = finish(bm, name, mats)
    return ob

# ---------- frame ----------
GAP = 1.33                                     # glass edge inset from frame edge
body = outline(W, H, 15, 2.5, 24, breaks=[("top", 19.6, .9), ("bottom", -19.5, .9), ("left", 57.6, .9), ("left", -57.6, .9), ("right", -57.6, .9), ("right", 57.6, .9)])
# grooves must follow travel order on each side
def body_outline():
    return outline(W, H, 15, 2.5, 24, breaks=[("top", 19.6, .9), ("left", 57.6, .9), ("left", -57.6, .9), ("bottom", -19.5, .9), ("right", -57.6, .9), ("right", 57.6, .9)])
body = body_outline()
half = [(0, 2.55)] + [(1.16 - 1.16 * math.cos(a), 2.55 + 1.30 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 10)[1:]] + [(1.22, 3.82), (1.25, 3.74), (1.25, 2.5), (5, 2.5)]
prof = [(d, -z) for d, z in half[::-1]] + half
nout = len(half)
bm = loft(body, prof, closed=True, uv="brush", matfn=lambda j, f: 1 if f and 4 <= j < len(prof) - 5 else 0)
frame = finish(bm, "Frame_Metal", [TI, BAND, DARK], world=False)

def on_side(side):
    if side == "right": return lambda p, q, n: (W / 2 + n, p, q)
    if side == "left": return lambda p, q, n: (-W / 2 - n, p, q)
    return lambda p, q, n: (p, -H / 2 - n, q)
cutters = bmesh.new()
def cut(side, center, L, D, depth, ch=.10):
    o = outline(L, D, D / 2, 2, 12)
    b2 = loft(o, [(0, -depth), (0, -ch), (-ch - .4, .4)], fmap=on_side(side), center=center)
    me = bpy.data.meshes.new("t"); b2.to_mesh(me); b2.free(); cutters.from_mesh(me); bpy.data.meshes.remove(me)
top = H / 2
BTN = [("Button_Action", "left", 28.6, 36.0, .42), ("Button_Volume_Up", "left", 40.2, 52.4, .42), ("Button_Volume_Down", "left", 54.6, 66.9, .42),
       ("SIM_Tray", "left", 78.8, 95.5, -.02), ("Button_Power", "right", 45.7, 64.8, .42)]
for n, sd, a, b_, out in BTN: cut(sd, (top - (a + b_) / 2, 0), b_ - a + .22, 3.5 + .22, 1.1, .08)
cut("bottom", (0, 0), 9.0, 3.1, 4.6, .15)
HOLES3, HOLES5 = [-16.6, -14.2, -11.8], [11.0, 13.4, 15.8, 18.2, 20.6]
for x in HOLES3 + HOLES5: cut("bottom", (x, 0), 1.45, 1.4499, 2.5, .08)
for x in (-7.3, 7.3): cut("bottom", (x, 0), 1.7, 1.6999, .6, .08)
cme = bpy.data.meshes.new("cut"); cutters.to_mesh(cme); cob = bpy.data.objects.new("cut", cme); col.objects.link(cob)
for m in (TI, BAND, DARK): cme.materials.append(m)
m = frame.modifiers.new("cut", "BOOLEAN"); m.object = cob; m.operation = "DIFFERENCE"; m.solver = "EXACT"
n0 = len(frame.data.polygons)
bpy.context.view_layer.objects.active = frame; frame.select_set(True); bpy.ops.object.modifier_apply(modifier="cut")
bpy.data.objects.remove(cob)
print("frame faces", n0, "->", len(frame.data.polygons))
for p in frame.data.polygons:                  # dark inside the recesses, metal chamfers stay
    x, y, z = p.center
    if abs(z) < 2.4 and ((-H/2 + .09 < y < -H/2 + 4.7 and (abs(x) < 4.6 or any(abs(x - h) < .8 for h in HOLES3 + HOLES5))) or (W/2 - 1.2 < abs(x) < W/2 - .1 and abs(y) < 50)):
        p.material_index = 2
to_world(frame)

# ---------- buttons ----------
for n, sd, a, b_, out in BTN:
    o = outline(b_ - a, 3.5, 1.75, 2, 16)
    r = .16
    bm = loft(o, [(0, -1.0), (0, out - r)] + [(r - r * math.cos(t), out - r + r * math.sin(t)) for t in np.linspace(0, math.pi/2, 6)[1:]] + [(.5, out)],
              fmap=on_side(sd), center=(top - (a + b_) / 2, 0))
    uvl = bm.loops.layers.uv.active
    for f in bm.faces:
        for l in f.loops: l[uvl].uv = (l.vert.co.y / 60, l.vert.co.z / 12)
    finish(bm, n, [TI])
def disc(name, fm, c, r, n, m, bev=.06):
    o = outline(2 * r, 2 * r - 1e-4, r - 5e-5, 2, 10)
    return finish(loft(o, [(0, n - .4), (0, n - bev), (bev, n)], fmap=fm, center=c), name, [m])
disc("SIM_Pin_Hole", on_side("left"), (top - 93.6, 0), .55, .0, DARK, .02)
for i, x in enumerate((-7.3, 7.3)): disc(f"Screw_{i+1}", on_side("bottom"), (x, 0), .78, -.12, RING)
finish(loft(outline(6.6, .8, .39, 2, 8), [(0, -4.5), (0, -.7), (.1, -.6)], fmap=on_side("bottom")), "Port_Tongue", [DARK])

# ---------- glass, screen ----------
plain = outline(W, H, 15, 2.5, 32)
def slab(name, sgn, m, edge):
    pr = [(GAP, sgn * 3.10), (GAP, sgn * (4 - edge))] + [(GAP + edge - edge * math.cos(t), sgn * (4 - edge + edge * math.sin(t))) for t in np.linspace(0, math.pi/2, 9)[1:]] + [(GAP + edge + .3, sgn * 4)]
    return finish(loft(plain, pr, uv="planar"), name, [m])
slab("Front_Glass", 1, GLASS, .35)
slab("Back_Glass", -1, BACK, .35)
inset = lambda d: plain[0] - plain[1] * d
SCR = 3.25
pill = outline(20, 5.9, 2.95, 2, 24)[0] + np.array([0, top - 8.9])
screen = flat("Screen", inset(SCR), pill, 2.85, SCREEN)
flat("Bezel", inset(GAP + .02), inset(SCR + .05), 2.95, BEZEL)
flat("Camera_Cutout", outline(20.1, 6, 3, 2, 24)[0] + np.array([0, top - 8.9]), None, 2.60, BEZEL)
def front_disc(name, r, z, m, h=.0, c=(7.0, top - 8.9)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=r)
    for v in bm.verts: v.co.z *= h / r; v.co += type(v.co)((*c, z))
    return finish(bm, name, [m])
front_disc("Front_Camera_Ring", 1.55, 2.68, BARREL, .012); front_disc("Front_Camera_Lens", .95, 2.74, COAT, .05)

# ---------- camera module ----------
cx = lambda d: W / 2 - d                       # distances read from the left edge in the back view
cy = lambda d: top - d
PL = 1.9                                       # plate height
pl = outline(35.4, 37.6, 12.0, 2.5, 28)
pr = [(-1.5, -3.9), (-1.5, -4.0)] + [(-1.5 + 1.1 * math.sin(t), -4.0 - 1.1 * (1 - math.cos(t)) * .75) for t in np.linspace(0, math.pi/2, 9)[1:]]
pr += [(-.1 + .9 * (1 - math.cos(t)), -(4 + PL - .9) - .9 * math.sin(t)) for t in np.linspace(0, math.pi/2, 9)] + [(1.3, -4 - PL)]
finish(loft(pl, pr, center=(cx(23.4), cy(24.6))), "Camera_Module", [CAMG], angle=60)
Z0 = -4 - PL
ring = [(7.75, -.1), (7.7, .06), (7.52, .18), (7.45, .35), (7.45, 1.7), (7.40, 1.86), (7.28, 1.97), (7.12, 2.0), (6.75, 2.0), (6.62, 1.96), (6.55, 1.86), (6.55, 1.3)]
barrel = [(5.75, 1.2), (5.65, .95), (4.75, .9), (4.65, .7), (3.75, .66), (3.65, .46), (2.75, .42), (2.65, .22), (1.9, .2)]
dome = [(1.9 * math.cos(t), .2 + .6 * math.sin(t)) for t in np.linspace(0, math.pi/2, 10)[1:-1]] + [(0, .8)]
lp = ring + barrel + dome; li = [0] * (len(ring) - 1) + [1] * len(barrel) + [2] * len(dome)
cover = [(0, 1.5), (6.54, 1.5), (6.54, 1.76), (6.48, 1.82), (0, 1.82)]
for i, (x, y) in enumerate([(14.5, 15.2), (14.5, 34.0), (31.2, 24.6)]):
    lathe(f"Lens_{i+1}", lp, [RING, BARREL, COAT, CLEAR], li, cx(x), cy(y), Z0, extra=[(cover, 3)])
def button(name, x, y, r, h, m):
    lathe(name, [(r, -.1), (r, h - .1), (r - .03, h - .03), (r - .1, h), (0, h)], [m], 0, cx(x), cy(y), Z0, 64)
lathe("Flash", [(3.3, -.1), (3.3, .22), (3.22, .3), (3.05, .3), (2.98, .22), (2.98, .12), (2.9, .1)] + [(r, .1 + .07 * (k % 2)) for k, r in enumerate(np.arange(2.6, .7, -.3))] + [(.6, .2), (.3, .27), (0, .3)], [RING, FLASH], [0] * 5 + [1] * 30, cx(31.2), cy(11.5), Z0, 64); button("Sensor", 31.2, 37.6, 3.0, .12, SENSOR); button("Mic", 36.8, 34.2, .5, .02, DARK)

# ---------- normals check, save ----------
for ob in col.objects:
    if ob.type != "MESH": continue
    if ob.name.startswith(("Lens", "Flash", "Sensor", "Mic")):
        bm = bmesh.new(); bm.from_mesh(ob.data)
        if sum(f.normal.y * f.calc_area() for f in bm.faces if f.material_index != 3) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        cov = [f for f in bm.faces if f.material_index == 3]
        if cov and max(cov, key=lambda f: f.calc_center_median().y).normal.y < 0: bmesh.ops.reverse_faces(bm, faces=cov)
        bm.to_mesh(ob.data); bm.free(); ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=math.radians(32))
co = lambda n: np.array([v.co for v in bpy.data.objects[n].data.vertices]) * 1000
f = np.vstack([co(n) for n in ("Frame_Metal", "Front_Glass", "Back_Glass")]); e = np.ptp(f, axis=0)
print("BODY SIZE mm  W %.2f  H %.2f  T %.2f" % (e[0], e[2], e[1]))
a = np.vstack([co(o.name) for o in col.objects if o.type == "MESH"]); print("WITH CAMERA+BUTTONS mm", np.round(np.ptp(a, axis=0)[[0, 2, 1]], 2))
print("objects:", [o.name for o in col.objects if o.type == "MESH"]); print("faces", sum(len(o.data.polygons) for o in col.objects if o.type == "MESH"))
for i in bpy.data.images: i.pack()
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/models/phone.blend", compress=True)
bpy.ops.export_scene.gltf(filepath=ROOT + "/models/phone.glb", export_format="GLB", export_apply=True, export_yup=True)
