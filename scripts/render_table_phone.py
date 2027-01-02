"""Render ONLY the phone + its shadow, cropped, transparent, as two linear layers per frame (room light, sun).
Usage: render_table_phone.py SAMPLES [--threads=N] [--force=1] FRAMES (7 or 0:148:2). Finished frames are skipped, so rerun to resume.   -> frames/a/phone/{env,sun}_####.npy (BGRA, premultiplied) + crop_####.json"""
import bpy, cv2, sys, os, math, json, time, bmesh
import numpy as np
from mathutils import Matrix, Vector
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); OUT = ROOT + "/frames/a/phone/"; os.makedirs(OUT, exist_ok=True)
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]; OPT = dict(a[2:].split("=") for a in sys.argv[1:] if a.startswith("--"))
OUT = OPT.get("out", OUT).rstrip("/") + "/"
spp = int(ARGS[0]); frames = [j for a in ARGS[1:] for j in (range(*map(int, a.split(":"))) if ":" in a else [int(a)])]   # 7 or start:end:step
if "force" not in OPT: frames = [i for i in frames if not os.path.exists(OUT + f"crop_{i:04d}.json")]                 # resume: the json is written last
d = np.load(ROOT + "/frames/a/camera.npz"); W2C, F, C, nC = d["W2C"], float(d["F"]), d["C"], d["nC_world"]
SC = 1080/718; OFF = (1280*SC - 1920)/2                       # source -> 1080x1920, scale to cover and crop
POS, ANG, TILT = (-.0515, .0870, .0060), 1.0, 1.85            # on the wood, in front of the clock, slightly right
SUN_FROM, SUN_EL = 59.0, 25.0                                 # from the clock's own shadow
AMB = np.array([.24, .167, .095]); SUN = np.array([1.39, 1.12, .75])   # white-card radiance, measured from dial and wood
def pj(i, X): Y = np.float64(X) @ W2C[i, :, :3].T + W2C[i, :, 3]; return F*Y[:, :2]/Y[:, 2:] + C
def out(p): return SC*(p + .5) - .5 - np.array([0, OFF])

bpy.ops.wm.open_mainfile(filepath=ROOT + "/models/phone.blend"); s = bpy.context.scene
root = bpy.data.objects["PHONE_ROOT"]; root.location = POS
root.rotation_euler = (Matrix.Rotation(math.radians(ANG), 3, "Z") @ Matrix.Rotation(math.radians(-90 + TILT), 3, "X")).to_euler()
bpy.data.materials["MAT_Screen_Emission"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .8
s.render.engine = "CYCLES"; c = s.cycles; c.device = "CPU"; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_prefilter = "ACCURATE"; c.max_bounces = 8; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 3
c.sampling_pattern = "TABULATED_SOBOL"; s.render.use_persistent_data = OPT.get('persist') == '1'   # keep off: with it on, the reflection cards stay stuck on an older frame
s.render.film_transparent = True
s.render.resolution_x, s.render.resolution_y = 1080, 1920; s.render.use_border = s.render.use_crop_to_border = True
s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_mode = "RGBA"; s.render.image_settings.color_depth = "16"; s.view_settings.view_transform = "Standard"
if "threads" in OPT: s.render.threads_mode = "FIXED"; s.render.threads = int(OPT["threads"])
cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM")); s.collection.objects.link(cam); s.camera = cam; cd = cam.data
cd.sensor_width = 36; cd.sensor_fit = "HORIZONTAL"; cd.lens = F*SC/1080*36; cd.clip_start = .01; pp = out(C[None])[0]
cd.shift_x = -(pp[0] - 539.5)/1080; cd.shift_y = (pp[1] - 959.5)/1080
cd.dof.use_dof = True; cd.dof.aperture_fstop = 19
w = bpy.data.worlds.new("ROOM"); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*AMB, 1)
L = bpy.data.lights.new("LGT_Sun", "SUN"); L.angle = math.radians(1.0); L.energy = math.pi*SUN[0]/math.sin(math.radians(SUN_EL)); L.color = tuple(SUN/SUN[0]); sun = bpy.data.objects.new("LGT_Sun", L); s.collection.objects.link(sun)
a, e = math.radians(SUN_FROM), math.radians(SUN_EL); sun.rotation_euler = Vector((math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler()

def grid(name, P00, P10, P01, n):
    """Flat n x n grid whose UVs are re-projected from the plate every frame."""
    P00, P10, P01 = map(np.array, (P00, P10, P01)); V = [P00 + (P10-P00)*i/n + (P01-P00)*j/n for j in range(n+1) for i in range(n+1)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(n) for i in range(n)]); me.uv_layers.new(name="UV")
    o = bpy.data.objects.new(name, me); s.collection.objects.link(o); return o, np.array(V)
table, _ = grid("SHADOW_CATCHER", (-.45, 0, 0), (0, 0, 0), (-.45, .454, 0), 1); table.is_shadow_catcher = True; table.visible_glossy = False
m = bpy.data.materials.new("MAT_Catcher"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.35, .18, .06, 1); m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0; table.data.materials.append(m)
# reflection cards: the real footage projected onto simple planes, seen only by reflections
cards = {}
def card(name, grid_, alpha=False):
    o, V = grid_; im = bpy.data.images.new("IMG_" + name, 359, 640, alpha=True, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
    m = bpy.data.materials.new("MAT_" + name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; t.extension = "EXTEND"
    em = nt.nodes.new("ShaderNodeEmission"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); o_ = nt.nodes.new("ShaderNodeOutputMaterial")
    em.inputs[1].default_value = {"Clock": .42, "Room": .38}.get(name, 1); nt.links.new(t.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(mx.outputs[0], o_.inputs[0])
    if alpha: nt.links.new(t.outputs[1], mx.inputs[0])
    else: mx.inputs[0].default_value = 1
    o.data.materials.append(m); o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = False; cards[name] = (o, V, im)
card("Room", grid("CARD_Room", (-2.2, 1.3, -.4), (1.6, 1.3, -.4), (-2.2, 1.3, 2.2), 40))
card("Wood", grid("CARD_Wood", (-.45, 0, -.0003), (0, 0, -.0003), (-.45, .454, -.0003), 12))
on = lambda x, z: (x, (1 - nC[0]*x - nC[2]*z)/nC[1], z)       # the clock-face plane found by the tracker
card("Clock", grid("CARD_Clock", on(-.19, 0.0), on(.03, 0.0), on(-.19, .19), 12), alpha=True)
SIL = np.array([(205,968),(222,905),(150,850),(112,770),(125,690),(150,655),(135,635),(150,590),(185,565),(205,515),(262,503),(325,512),(350,560),(400,570),(420,635),(405,655),(440,710),(455,770),(440,840),(405,890),(418,935),(405,940),(385,905),(325,934),(260,915),(232,930),(212,970)], float)
R0 = W2C[0, :, :3]; c0 = -R0.T @ W2C[0, :, 3]; dr = np.c_[(SIL - C)/F, np.ones(len(SIL))] @ R0; SIL3 = c0 + dr*((1 - c0 @ nC)/(dr @ nC))[:, None]
lin = lambda a: np.where(a <= .04045, a/12.92, ((a + .055)/1.055)**2.4).astype(np.float32)
def plate(i):
    im = cv2.imread(ROOT + f"/frames/a/{i:04d}.png"); poly = np.int32(pj(i, SIL3)); mk = np.zeros(im.shape[:2], np.uint8); cv2.fillPoly(mk, [poly], 255)
    sm = cv2.resize(im, (359, 640), interpolation=cv2.INTER_AREA); ms = cv2.resize(mk, (359, 640), interpolation=cv2.INTER_AREA); room = cv2.inpaint(sm, cv2.dilate((ms > 10).astype(np.uint8)*255, np.ones((5, 5))), 5, cv2.INPAINT_TELEA)
    def px(a, al):
        l = lin(a[..., ::-1]/255.); l *= 1 + 2.5*np.clip((l.min(2, keepdims=True) - .65)/.35, 0, 1)   # clipped window is really brighter
        return np.dstack([l, al])[::-1].astype(np.float32).ravel()
    one = np.ones((640, 359), np.float32); return {"Room": px(room, one), "Wood": px(sm, one), "Clock": px(sm, ms/255.)}
def corners():
    bb = [root.matrix_world @ Vector((x, y, z)) for x in (-.0362, .0362) for y in (-.0045, .008) for z in (-.0738, .0738)]; P = np.array(bb); P[:, 2] = np.clip(P[:, 2], 0, 1)
    h = math.radians(SUN_FROM + 180); sh = P + np.c_[np.cos(h)*P[:, 2], np.sin(h)*P[:, 2], 0*P[:, 2]]/math.tan(e); sh[:, 2] = 0; return np.vstack([P, sh])
bpy.context.view_layer.update(); BB = corners()
for i in frames:
    tm = {}; R, t = W2C[i, :, :3], W2C[i, :, 3]; M = np.eye(4); M[:3, :3] = R.T @ np.diag([1, -1, -1.]); M[:3, 3] = -R.T @ t; cam.matrix_world = Matrix(M.tolist())
    cd.dof.focus_distance = float((np.array([-.07, .195, .07]) @ R.T + t)[2])
    pl = plate(i)
    for n, (o, V, im) in cards.items():
        uv = (pj(i, V) + .5)/(718, 1280); uv[:, 1] = 1 - uv[:, 1]; li = np.zeros(len(o.data.loops), int); o.data.loops.foreach_get("vertex_index", li)
        o.data.uv_layers[0].data.foreach_set("uv", uv[li].astype(np.float32).ravel()); o.data.update(); im.pixels.foreach_set(pl[n]); im.update()
    q = out(pj(i, BB)); pad = 18; x0, y0 = np.maximum(np.floor(q.min(0) - pad), 0).astype(int); x1, y1 = np.minimum(np.ceil(q.max(0) + pad), (1080, 1920)).astype(int)
    r = s.render; r.border_min_x, r.border_max_x = x0/1080, x1/1080; r.border_min_y, r.border_max_y = 1 - y1/1920, 1 - y0/1920
    for ps in OPT.get("passes", "env,sun").split(","):
        bg.inputs[1].default_value = 1 if ps == "env" else 0; sun.hide_render = ps != "sun"   # a third pass, "screen", is the phone's own light alone (--passes=screen)
        bpy.data.materials["MAT_Screen_Emission"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .8 if ps in ("env", "screen") else 0
        for n, (o, *_r) in cards.items(): o.hide_render = ps != "env" or n in OPT.get("hide", "").split(",")
        c.samples = spp if ps != "sun" else max(16, spp//2)
        t0 = time.time(); r.filepath = OUT + f"{ps}_{i:04d}.exr"; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(r.filepath); im.colorspace_settings.name = "Non-Color"
        a_ = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a_); np.save(OUT + f"{ps}_{i:04d}.npy", a_.reshape(im.size[1], im.size[0], 4)[::-1][..., [2, 1, 0, 3]].astype(np.float16)); bpy.data.images.remove(im); os.remove(r.filepath); tm[ps] = time.time() - t0
    with open(OUT + f"crop_{i:04d}.tmp", "w") as fh: json.dump([int(v) for v in (x0, y0, x1, y1)], fh)
    os.replace(OUT + f"crop_{i:04d}.tmp", OUT + f"crop_{i:04d}.json"); print(f"FRAME {i} crop {x1-x0}x{y1-y0} " + " ".join(f"{k} {v:.1f}s" for k, v in tm.items()), flush=True)
