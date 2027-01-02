"""Blender helpers: meshes from numpy, the five sheet cameras, white studio."""
import bpy, numpy as np, math; from mathutils import Vector
from shoe_trace import MS, GX, GZ, MT, TX, TY
U = .001                                                       # mm -> m
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; return sc
def mesh(name, V, F, mat=None, N=None, attrs=None, uv=None, coll=None, mi=None):
    """V (n,3) mm; F (m,3|4) or list; N custom normals per vertex; attrs {name: per vertex float}; uv per vertex (n,2)"""
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32).reshape(-1, 3)*U; F = np.asarray(F, np.int32); k = F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    if uv is not None: l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.asarray(uv, np.float32)[F.ravel()].ravel())
    for a, v in (attrs or {}).items(): at = me.attributes.new(a, "FLOAT", "POINT"); at.data.foreach_set("value", np.asarray(v, np.float32).ravel())
    me.update(); me.validate()
    if N is not None: n = np.asarray(N, np.float32).reshape(-1, 3); me.normals_split_custom_set_from_vertices((n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).tolist())
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o)
    for m in (mat if isinstance(mat, (list, tuple)) else [mat] if mat else []): me.materials.append(m)
    if mi is not None: me.polygons.foreach_set("material_index", np.asarray(mi, np.int32))
    return o
def cam(name, loc, at, ortho=None, lens=85, up="Y", res=(1000, 1000), shift=(0, 0), roll=None):
    c = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.location = Vector(loc)*U; d = Vector(at) - Vector(loc); q = d.to_track_quat("-Z", "Y") if roll is None else None
    if roll is not None: f = d.normalized(); r_ = f.cross(Vector(roll)).normalized(); u_ = r_.cross(f); from mathutils import Matrix; o.matrix_world = Matrix.Translation(Vector(loc)*U) @ Matrix((r_, u_, -f)).transposed().to_4x4()
    else: o.rotation_euler = q.to_euler()
    if ortho: c.type = "ORTHO"; c.ortho_scale = ortho*U
    else: c.lens = lens; c.sensor_width = 36
    c.clip_start = .01; c.clip_end = 20; c.shift_x, c.shift_y = shift; o["res"] = list(res); return o
def sheet_cams():
    """same framing as the crops of the sheet (4x pixels)"""
    o = {}; X = lambda px: (px - GX)*MS; cx = X(880); cz = (GZ - 480)*MS; o["side"] = cam("CAM_side", (cx, -900, cz), (cx, 0, cz), ortho=1760*MS, res=(1760, 960), roll=(0, 0, 1))
    tx = (860 - TY)*MT; ty = (360 - TX)*MT; o["top"] = cam("CAM_top", (tx, ty, 900), (tx, ty, 0), ortho=1720*MT, res=(720, 1720), roll=(-1, 0, 0)); o["sole"] = cam("CAM_sole", (tx, -2, -900), (tx, -2, 0), ortho=1720*MT, res=(760, 1720), roll=(-1, 0, 0))
    for n, e, D, f, px, py, rs in (("front", 8.1, 625, 3140, 396, 527, (760, 980)), ("back", 4.9, 4000, 21765, 367, 549, (740, 980))):      # fitted to the sheet: these two are seen from slightly above
        g = -1 if n == "front" else 1; a = math.radians(e); m = max(rs); o[n] = cam("CAM_" + n, (150 + g*D*math.cos(a), -2, 60 + D*math.sin(a)), (150, -2, 60), lens=f/m*36, res=rs, roll=(0, 0, 1), shift=((rs[0]/2 - px)/m, (py - rs[1]/2)/m))
    return o
def cycles(sc, spp=32, film=False, threads=4): sc.render.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = spp; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 6; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; sc.render.film_transparent = film; sc.view_settings.view_transform = "Standard"; sc.render.threads_mode = "FIXED"; sc.render.threads = threads; sc.render.image_settings.file_format = "PNG"
def area(name, loc, at, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size[0]*U, size[1]*U; l.energy = power; l.color = col; o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = Vector(loc)*U; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
def world(v=1., col=(1, 1, 1)): w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = v
def shot(sc, cam, path, k=1.): r = cam["res"]; sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = int(r[0]), int(r[1]); sc.render.resolution_percentage = int(round(100*k)); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
