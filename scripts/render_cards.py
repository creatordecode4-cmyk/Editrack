"""Render the 3D message cards on transparent, cropped. Usage: render_cards.py SAMPLES [--threads=N] FRAMES -> frames/a/cards/####.npy (BGRA linear, premultiplied) + .json"""
import bpy, sys, os, json, math, time; sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, bmesh
from mathutils import Matrix, Vector
import cards as cd_
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); OUT = ROOT + "/frames/a/cards/"
A = [a for a in sys.argv[1:] if a[:2] != "--"]; OPT = dict(a[2:].split("=") for a in sys.argv[1:] if a[:2] == "--"); spp = int(A[0])
frames = [j for a in A[1:] for j in (range(*map(int, a.split(":"))) if ":" in a else [int(a)])]
if "force" not in OPT: frames = [f for f in frames if not os.path.exists(OUT + f"{f:04d}.json")]
d = np.load(ROOT + "/frames/a/camera.npz"); W2C, F, C = d["W2C"][0], float(d["F"]), d["C"]; SC = 1080/718; OFF = (1280*SC - 1920)/2; f_ = F*SC; pp = SC*(C + .5) - .5 - np.array([0, OFF])
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; c = s.cycles; c.device = "CPU"; c.samples = spp; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 4; c.adaptive_threshold = .03
s.render.film_transparent = True; s.render.resolution_x, s.render.resolution_y = 1080, 1920; s.render.use_border = s.render.use_crop_to_border = True; s.view_settings.view_transform = "Standard"
s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_mode = "RGBA"; s.render.use_motion_blur = True; s.render.motion_blur_shutter = .45
if "threads" in OPT: s.render.threads_mode = "FIXED"; s.render.threads = int(OPT["threads"])
R, t = W2C[:, :3], W2C[:, 3]; M = np.eye(4); M[:3, :3] = R.T @ np.diag([1, -1, -1.]); M[:3, 3] = -R.T @ t; CAM = Matrix(M.tolist())
cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM")); s.collection.objects.link(cam); s.camera = cam; cam.matrix_world = CAM; cam.data.sensor_width = 36; cam.data.sensor_fit = "HORIZONTAL"; cam.data.clip_start = .01
def mat(name, col=None, img=None, rough=.42):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = .35
    if img: n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(img); n.interpolation = "Cubic"; n.extension = "EXTEND"; m.node_tree.links.new(n.outputs[0], b.inputs["Base Color"])
    else: b.inputs["Base Color"].default_value = (*col, 1)
    return m
lin = lambda v: tuple((x/255/12.92 if x/255 <= .04045 else ((x/255 + .055)/1.055)**2.4) for x in v); edge = mat("MAT_CardEdge", lin(cd_.GREEN))
PX = .33/f_                                                    # metres per output px at the front slot, so cards are about 12 cm wide
def card(k):
    m = cd_.MSG[k]; D0 = .30 if k == 3 else .33; px = D0/f_; w, h, r, th = m["w"]*px/2, m["h"]*px/2, cd_.RAD*px, .0030; bm = bmesh.new(); ring = []
    for cx, cy, a0 in ((w-r, h-r, 0), (-w+r, h-r, 90), (-w+r, -h+r, 180), (w-r, -h+r, 270)): ring += [bm.verts.new((cx + r*math.cos(math.radians(a0+a)), cy + r*math.sin(math.radians(a0+a)), 0)) for a in np.linspace(0, 90, 17)]
    fc = bm.faces.new(ring); ex = bmesh.ops.extrude_face_region(bm, geom=[fc]); bmesh.ops.translate(bm, vec=(0, 0, -th), verts=[v for v in ex["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"CARD_{k}"); bm.to_mesh(me); bm.free(); me.materials.append(edge); me.materials.append(mat(f"MAT_Card{k}", img=OUT + f"card{k}.png")); uv = me.uv_layers.new(name="UV")
    for p in me.polygons:
        p.material_index = 1 if p.normal.z > .9 and p.center.z > -1e-5 else 0
        for li in p.loop_indices: v = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (v.x/(2*w) + .5, v.y/(2*h) + .5)
    o = bpy.data.objects.new(f"CARD_{k}", me); s.collection.objects.link(o); b = o.modifiers.new("BEV", "BEVEL"); b.width = .0006; b.segments = 3; b.limit_method = "ANGLE"; b.angle_limit = math.radians(50); b.material = 0
    for p in me.polygons: p.use_smooth = False
    o.cycles.motion_steps = 3; o.rotation_mode = "QUATERNION"; return o, D0, (w, h, th)
OB = [card(k) for k in range(4)]; I3 = CAM.to_3x3().inverted(); FLAT = I3 @ Matrix.Rotation(math.radians(1), 3, "Z")     # card lying on the phone, seen in camera space
def place(k, f):
    st = cd_.state(k, f)
    if st is None or st["gone"]: return None
    z = cd_.zoom(f); x = 540 + (st["x"] - 540); y = st["y"]
    if st["lay"] > 0: q = 1 - st["lay"]; x, y = (540 + (x-540)*(z*(1-q) + q), 960 + (y-960)*(z*(1-q) + q))
    D0 = OB[k][1]; loc = Vector(((x - pp[0])/f_*st["d"], -(y - pp[1])/f_*st["d"], -st["d"])); face = Matrix.Rotation(math.radians(st["rz"]), 3, "Z") @ Matrix.Rotation(math.radians(st["ry"]), 3, "Y") @ Matrix.Rotation(math.radians(st["rx"]), 3, "X")
    return CAM @ Matrix.LocRotScale(loc, face.to_quaternion().slerp(FLAT.to_quaternion(), min(st["lay"], 1)*.93), Vector((1, 1, 1))*(st["s"]*st["d"]/D0))
for k, (o, *_r) in enumerate(OB):
    last = None
    for f in range(-1, cd_.N + 2):
        m = place(k, f); show = m is not None
        if show:
            l, q, sc = m.decompose()
            if last: q.make_compatible(last)
            last = q; o.location, o.rotation_quaternion, o.scale = l, q, sc
            for p in ("location", "rotation_quaternion", "scale"): o.keyframe_insert(p, frame=f)
        o.hide_render = not show; o.keyframe_insert("hide_render", frame=f)
w = bpy.data.worlds.new("W"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.46, .40, .33, 1)
def area(n, loc, size, e, col):
    L = bpy.data.lights.new(n, "AREA"); L.size = size; L.energy = e; L.color = col; o = bpy.data.objects.new(n, L); s.collection.objects.link(o); p = CAM @ Vector(loc); o.location = p; o.rotation_euler = ((CAM @ Vector((0, .03, -.34))) - p).to_track_quat("-Z", "Y").to_euler()
area("LGT_Key", (.28, .36, .10), .16, 1.55, (1, .90, .76)); area("LGT_Rim", (.35, .22, -.62), .10, .9, (1, .78, .52))     # window side, warm like the room
def bounds(f):
    P = []
    for k, (o, _, (w_, h_, th)) in enumerate(OB):
        for g in (f - .3, f, f + .3):
            m = place(k, g) if g >= cd_.MSG[k]["f"] else None
            if m: P += [CAM.inverted() @ m @ Vector((a*w_, b*h_, c_)) for a in (-1, 1) for b in (-1, 1) for c_ in (0, -th)]
    if not P: return None
    P = np.array([tuple(p) for p in P]); return np.c_[pp[0] + f_*P[:, 0]/-P[:, 2], pp[1] - f_*P[:, 1]/-P[:, 2]]
if __name__ == "__main__":
    cam.data.lens = f_/1080*36; cam.data.shift_x = -(pp[0] - 539.5)/1080; cam.data.shift_y = (pp[1] - 959.5)/1080
    for f in frames:
        T = time.time(); q = bounds(f); box = None
        if q is not None:
            x0, y0 = np.maximum(np.floor(q.min(0) - 12), 0).astype(int); x1, y1 = np.minimum(np.ceil(q.max(0) + 12), (1080, 1920)).astype(int)
            if x1 - x0 > 4 and y1 - y0 > 4:
                box = [int(v) for v in (x0, y0, x1, y1)]; r = s.render; s.frame_set(f); c.samples = spp*4 if any(0 <= f - m['f'] < 9 for m in cd_.MSG) and (x1-x0)*(y1-y0) < 9e4 else spp*2 if any(0 <= f - m['f'] < 9 for m in cd_.MSG) or f >= cd_.OUT else spp; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (x0+.25)/1080, (x1+.25)/1080, (1920-y1+.25)/1920, (1920-y0+.25)/1920   # the quarter pixel stops rounding to a wrong size
                r.filepath = OUT + f"{f:04d}.exr"; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(r.filepath); im.colorspace_settings.name = "Non-Color"; a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a)
                np.save(OUT + f"{f:04d}.npy", a.reshape(im.size[1], im.size[0], 4)[::-1][..., [2, 1, 0, 3]].astype(np.float16)); bpy.data.images.remove(im); os.remove(r.filepath)
        assert box is None or a.size == (x1-x0)*(y1-y0)*4
        open(OUT + f"{f:04d}.tmp", "w").write(json.dumps(box)); os.replace(OUT + f"{f:04d}.tmp", OUT + f"{f:04d}.json"); print(f"CARDS {f} {box} {time.time()-T:.1f}s", flush=True)
