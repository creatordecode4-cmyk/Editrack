"""Shot 1 (f0-90, 0:00-0:03) "Droplet tink".

Soft, dim warm-taupe set (light look). One cold water droplet falls in slow motion onto the
chrome lid of the frosted, sweating can: impact pancake, crown, satellite beads, ripple ring.
100 mm macro, locked camera.

This file also holds the macro helpers shared by shots 1-3 (condensation beads, frost shell,
fog sheets, glint light, world refraction fix). s02/s03 import them from here so all three
shots show the same cold can.
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import lib

SHOT = dict(id=1)

# ---------------------------------------------------------------- can-local landmarks (CAN_Root space)
LID_Z = 0.12915          # flat lid panel height
RIM_Z = 0.1339           # top of the double-seam rim
LID_PANEL_R = 0.0190     # flat panel radius (countersink starts beyond)
LOGO_DEG = -6.0          # local azimuth of the MAC/ENERGY art centre (deg from local -Y toward +X)
OPEN_Y = -0.0110         # centre of the tear-drop opening (local y, x = 0)


def ldir(deg):
    """Unit vector in CAN_Root space at azimuth `deg` (0 = local -Y, + toward +X)."""
    a = math.radians(deg)
    return Vector((math.sin(a), -math.cos(a), 0.0))


def to_world(ctx, v):
    return ctx.can.matrix_world @ Vector(v)


def parent_to_can(ctx, obj):
    obj.parent = ctx.can
    obj.matrix_parent_inverse.identity()
    return obj


def new_obj(ctx, name, mesh):
    o = bpy.data.objects.new(name, mesh)
    ctx.sc.collection.objects.link(o)
    return o


def key_socket(sock, frame, value):
    sock.default_value = value
    sock.keyframe_insert("default_value", frame=frame)


def dim_world(scale):
    """Scale the taupe set brightness (camera/glossy background) by `scale`."""
    nt = bpy.context.scene.world.node_tree
    for n in nt.nodes:
        if n.bl_idname == "ShaderNodeBackground" and n.inputs["Color"].is_linked:
            n.inputs["Strength"].default_value *= scale


def add_glint_light(ctx, name, loc, target, energy=1.5, size=0.025, color=(1.0, 0.97, 0.93)):
    """Small hard-ish area light: crisp catch-lights in water beads / frost glints."""
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size; ld.color = color
    o = bpy.data.objects.new(name, ld); ctx.sc.collection.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ctx.lights.append(o)
    return o


def world_transmission_taupe():
    """Refraction rays (drops, ice, mist) see the warm-taupe set instead of the soft HDRI,
    so water beads get the darker refracted rims that make them read on camera."""
    nt = bpy.context.scene.world.node_tree
    mx = [n for n in nt.nodes if n.bl_idname == "ShaderNodeMath" and n.operation == "MAXIMUM"][0]
    lp = [n for n in nt.nodes if n.bl_idname == "ShaderNodeLightPath"][0]
    to = mx.outputs[0].links[0].to_socket
    mx2 = nt.nodes.new("ShaderNodeMath"); mx2.operation = "MAXIMUM"
    nt.links.new(mx.outputs[0], mx2.inputs[0]); nt.links.new(lp.outputs["Is Transmission Ray"], mx2.inputs[1])
    nt.links.new(mx2.outputs[0], to)


def scale_lights(ctx, s):
    for l in ctx.lights:
        l.data.energy *= s


def scale_light(name, s):
    """Scale one base-rig light (e.g. 'LGT_Rim_Orange_L') for this shot only."""
    o = bpy.data.objects.get(name)
    if o:
        o.data.energy *= s


def world_glow(center=(0.56, 0.34), spread=1.0):
    """Move/widen the screen-space warm-taupe glow of the light-look world (shot-local).

    center = window coords (0..1, y up) of the brightest point; spread > 1 widens the glow so
    less of the frame falls to the darker taupe edge (client: no dark backgrounds).
    Default lib values are center ~(0.56, 0.34), spread 1.0."""
    nt = bpy.context.scene.world.node_tree
    mp = [n for n in nt.nodes if n.bl_idname == "ShaderNodeMapping"][0]
    sx, sy = 1.1 / spread, 1.6 / spread
    mp.inputs["Scale"].default_value = (sx, sy, 1.0)
    mp.inputs["Location"].default_value = (-center[0] * sx, -center[1] * sy, 0.0)


# ---------------------------------------------------------------- phase 4 studio rig (item 23), shots 1-5 only
def cam_basis(cam_loc, tgt):
    """(fwd, right, up) of a camera at cam_loc looking at tgt (world, up = +Z)."""
    fwd = (Vector(tgt) - Vector(cam_loc)).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    return fwd, right, right.cross(fwd)


def aim_light(o, loc, tgt):
    o.location = Vector(loc)
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def p4_key(cam_loc, tgt, dist=0.62, side=0.85, front=0.55, up=0.75, size=(0.75, 0.95), gain=1.0, name="LGT_Key_Softbox"):
    """Phase 4: the base key becomes a LARGE softbox upper-left of the camera (camera-relative, aimed at tgt).

    The base rig's key is a 0.28 x 0.40 m box 90 deg off a front camera; a real product key is a big
    (75 x 95 cm) box above camera-left, ~35 deg off the lens axis, so the can reads one broad soft gradient
    (bright upper-left, rolling into shade toward camera-right). Area-light power sets the irradiance (P / pi d^2),
    so the power is rescaled by the distance change only: same exposure, softer and bigger."""
    o = bpy.data.objects.get(name)
    if o is None:
        return None
    fwd, right, upv = cam_basis(cam_loc, tgt)
    d0 = (o.matrix_world.translation - Vector(tgt)).length
    v = (-right * side - fwd * front + upv * up).normalized()
    aim_light(o, Vector(tgt) + v * dist, tgt)
    o.data.shape = "RECTANGLE"; o.data.size, o.data.size_y = size
    o.data.energy *= gain * (dist / max(d0, 1e-4)) ** 2
    return o


def p4_rims(cam_loc, tgt, dist=0.42, spread=0.55, up=0.45, gain=1.0, names=("LGT_Rim_Orange_L", "LGT_Rim_Orange_R")):
    """Phase 4: the two peach-orange rim strips go BEHIND the can relative to this shot's camera (they are
    world-fixed for a front camera in the base rig), one each side, grazing the silhouette edges."""
    fwd, right, upv = cam_basis(cam_loc, tgt)
    out = []
    for nm, sgn in zip(names, (-1.0, 1.0)):
        o = bpy.data.objects.get(nm)
        if o is None:
            continue
        d0 = (o.matrix_world.translation - Vector(tgt)).length
        v = (fwd * 1.0 + right * sgn * spread + upv * up).normalized()
        aim_light(o, Vector(tgt) + v * dist, tgt)
        o.data.energy *= gain * (dist / max(d0, 1e-4)) ** 2
        out.append(o)
    return out


def p4_strip(cam_loc, tgt, dist=0.34, side=0.9, front=0.35, length=1.1, width=0.03, gain=1.0,
             name="LGT_Strip_R", off=None, up=0.0, horizontal=False):
    """Phase 4: ONE long strip light camera-right (vertical, can-only) -> one crisp, full-height highlight line
    down the can body. The other base strip (LGT_Strip_L, cool) is switched off so there is one line, not two."""
    fwd, right, upv = cam_basis(cam_loc, tgt)
    o = bpy.data.objects.get(name)
    if o is None:
        return None
    d0 = (o.matrix_world.translation - Vector(tgt)).length
    v = (right * side - fwd * front + upv * up).normalized()
    loc = Vector(tgt) + v * dist
    o.location = loc
    if horizontal:
        # overhead strip across the frame (long axis = camera right), facing the target: a top-down view
        # sees it as one long arc along the near double seam
        look = Vector(tgt) - loc
        q = look.to_track_quat("-Z", "Y")
        ly = q @ Vector((0, 1, 0)); lx = q @ Vector((1, 0, 0))
        import math as _m
        ang = _m.atan2(-lx.dot(right), ly.dot(right))          # spin about the view axis: local Y -> right
        from mathutils import Matrix
        o.rotation_euler = (q.to_matrix() @ Matrix.Rotation(ang, 3, "Z")).to_euler()
    else:
        # vertical strip: long axis (local Y) along world Z, facing the can
        look = Vector(tgt) - loc; look.z = 0.0
        o.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()     # local Y (length) = world up
    o.data.size, o.data.size_y = width, length
    o.data.energy *= gain * (dist / max(d0, 1e-4)) ** 2
    if off:
        for nm in off:
            ol = bpy.data.objects.get(nm)
            if ol is not None:
                ol.data.energy = 0.0
                ol.hide_render = True
    return o


def p4b_rim(keep="LGT_Rim_Orange_R", off="LGT_Rim_Orange_L", shape="DISK", size=(0.07, 0.07), radiance=2.0,
            other=0.0):
    """Phase 4b (peach rim): turn the even, sticker-like peach outline into a real rim light. Call AFTER the shot
    has placed the two rims (p4_rims / s06.p4_rig / s10.p4_rig: their positions are kept).

      * ONE rim (`keep`, behind the can on one side); the other (`off`) is scaled by `other` (0 = switched off),
        so the edge sits on one side instead of outlining the whole silhouette
      * a small, hard source (disk ~7 cm instead of a 10 x 50 cm strip): on the cylinder it is seen as a thin
        specular streak that is brightest where the wall turns toward the light and fades up / down the edge
        (a tall strip mirrored as an even full-height line)
      * specular only (visible_diffuse off): no soft peach wash on the diffuse ink / frost / mist, which read as
        a glow halo; the label print (dielectric ink) and the beads break the line, as on a real can
      * radiance (W / m^2 of emitter, per W the shot gave the old strip) x `radiance`: the streak is a little
        hotter than the old outline, the total power far lower.
    Returns the kept light (or None)."""
    o = bpy.data.objects.get(keep)
    if o is not None and o.data.type == "AREA":
        def area(d):
            k = 1.0 if d.shape in ("RECTANGLE", "SQUARE") else math.pi / 4
            return k * d.size * (d.size_y if d.shape in ("RECTANGLE", "ELLIPSE") else d.size)
        a0 = max(1e-6, area(o.data))
        o.data.shape = shape
        o.data.size = size[0]
        if shape in ("RECTANGLE", "ELLIPSE"):
            o.data.size_y = size[1]
        a1 = area(o.data)
        o.data.energy *= radiance * a1 / a0
        o.visible_diffuse = False
        o.visible_volume_scatter = False
    ol = bpy.data.objects.get(off) if off else None
    if ol is not None:
        ol.data.energy *= other
        if other <= 0.0:
            ol.hide_render = True
        ol.visible_diffuse = False
    return o


# ---------------------------------------------------------------- materials
def mat_water_drop(name="MAT_S1_Water"):
    m = lib.mat_water(name)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["IOR"].default_value = 1.333
    b.inputs["Roughness"].default_value = 0.0
    return m


def mat_bead_fast(name="MAT_BeadFast", edge_col=(0.11, 0.095, 0.088), edge_amt=0.8, tint=(0.93, 0.925, 0.92),
                  gloss=0.12, edge_lo=0.18, edge_hi=0.85):
    """Animatic-friendly condensation bead (8 spp + OIDN keeps it): clear see-through core with a
    Fresnel glossy skin, and a darker refracted-looking rim from Layer Weight 'Facing'.
    Real IOR-1.33 transmission beads (mat_water_drop) dissolve into the denoiser at 8 spp in macro
    (they only read from ~64 spp), these read at animatic quality; swap back for the final."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.333
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (*tint, 1)
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.03
    fa = N.new("ShaderNodeMath"); fa.operation = "ADD"; fa.use_clamp = True; fa.inputs[1].default_value = gloss
    L.new(fr.outputs[0], fa.inputs[0])
    core = N.new("ShaderNodeMixShader"); L.new(fa.outputs[0], core.inputs[0])
    L.new(tr.outputs[0], core.inputs[1]); L.new(gl.outputs[0], core.inputs[2])
    ed = N.new("ShaderNodeMapRange"); ed.interpolation_type = "SMOOTHSTEP"
    ed.inputs["From Min"].default_value = edge_lo; ed.inputs["From Max"].default_value = edge_hi
    ed.inputs["To Max"].default_value = edge_amt
    L.new(lw.outputs["Facing"], ed.inputs["Value"])
    dk = N.new("ShaderNodeBsdfDiffuse"); dk.inputs["Color"].default_value = (*edge_col, 1)
    eg = N.new("ShaderNodeMixShader"); eg.inputs[0].default_value = 0.35
    L.new(dk.outputs[0], eg.inputs[1]); L.new(gl.outputs[0], eg.inputs[2])
    mx = N.new("ShaderNodeMixShader"); L.new(ed.outputs["Result"], mx.inputs[0])
    L.new(core.outputs[0], mx.inputs[1]); L.new(eg.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def mat_frost(name, clear_keys, logo_center, haze=0.10):
    """Frost / cold-bloom shell for a cylinder hugging the can (object coords = CAN_Root metres).

    clear_keys: [(frame, value)] -> 0 = full frost pattern, ~1.3 = frost gone from the logo area,
    retreating outward from `logo_center` (local point)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    out = N["Material Output"]
    tc = N.new("ShaderNodeTexCoord")
    # big frost patches
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 140.0
    nz.inputs["Detail"].default_value = 6.0; nz.inputs["Roughness"].default_value = 0.62
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    # fine crystal grain
    fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 2200.0
    fine.inputs["Detail"].default_value = 3.0
    L.new(tc.outputs["Object"], fine.inputs["Vector"])
    vor = N.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 1400.0
    L.new(tc.outputs["Object"], vor.inputs["Vector"])
    # edge bias: heavier frost toward the top and bottom of the label band
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    zc = N.new("ShaderNodeMath"); zc.operation = "SUBTRACT"; zc.inputs[1].default_value = 0.066
    L.new(sep.outputs["Z"], zc.inputs[0])
    za = N.new("ShaderNodeMath"); za.operation = "ABSOLUTE"; L.new(zc.outputs[0], za.inputs[0])
    zb = N.new("ShaderNodeMath"); zb.operation = "MULTIPLY"; zb.inputs[1].default_value = 3.0
    L.new(za.outputs[0], zb.inputs[0])
    # distance from logo centre -> reveal term
    dist = N.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"
    dist.inputs[1].default_value = tuple(logo_center)
    L.new(tc.outputs["Object"], dist.inputs[0])
    near = N.new("ShaderNodeMapRange"); near.inputs["From Min"].default_value = 0.0
    near.inputs["From Max"].default_value = 0.075; near.inputs["To Min"].default_value = 1.0
    near.inputs["To Max"].default_value = 0.0
    L.new(dist.outputs["Value"], near.inputs["Value"])
    clear = N.new("ShaderNodeValue"); clear.name = "FrostClear"; clear.label = "FrostClear"
    for f, v in clear_keys:
        key_socket(clear.outputs[0], f, v)
    # reveal = clear * (0.35 + near)
    nb = N.new("ShaderNodeMath"); nb.operation = "ADD"; nb.inputs[1].default_value = 0.35
    L.new(near.outputs["Result"], nb.inputs[0])
    rv = N.new("ShaderNodeMath"); rv.operation = "MULTIPLY"
    L.new(nb.outputs[0], rv.inputs[0]); L.new(clear.outputs[0], rv.inputs[1])
    # field = patches + 0.06*grain + zbias - reveal
    g = N.new("ShaderNodeMath"); g.operation = "MULTIPLY_ADD"
    g.inputs[1].default_value = 0.10
    L.new(fine.outputs["Fac"], g.inputs[0]); L.new(nz.outputs["Fac"], g.inputs[2])
    a1 = N.new("ShaderNodeMath"); a1.operation = "ADD"; L.new(g.outputs[0], a1.inputs[0]); L.new(zb.outputs[0], a1.inputs[1])
    s1 = N.new("ShaderNodeMath"); s1.operation = "SUBTRACT"; L.new(a1.outputs[0], s1.inputs[0]); L.new(rv.outputs[0], s1.inputs[1])
    mask = N.new("ShaderNodeMapRange"); mask.inputs["From Min"].default_value = 0.66
    mask.inputs["From Max"].default_value = 0.73
    L.new(s1.outputs[0], mask.inputs["Value"])
    # frost BSDF: white crystalline rime, sss-softened, fine grain + random crystal glints
    fb = N.new("ShaderNodeBsdfPrincipled")
    fb.inputs["Base Color"].default_value = (0.93, 0.95, 0.98, 1)
    fb.inputs["Roughness"].default_value = 0.6
    fb.inputs["Sheen Weight"].default_value = 0.5; fb.inputs["Sheen Roughness"].default_value = 0.3
    fine.inputs["Scale"].default_value = 5200.0
    hm = N.new("ShaderNodeMath"); hm.operation = "MULTIPLY_ADD"; hm.inputs[1].default_value = 0.35
    L.new(mask.outputs["Result"], hm.inputs[0]); L.new(fine.outputs["Fac"], hm.inputs[2])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.00012
    L.new(hm.outputs[0], bump.inputs["Height"]); L.new(bump.outputs["Normal"], fb.inputs["Normal"])
    # glints: tiny mirror facets with random orientation (voronoi cell colour -> normal jitter)
    vor.inputs["Scale"].default_value = 6000.0
    geo = N.new("ShaderNodeNewGeometry")
    jit = N.new("ShaderNodeVectorMath"); jit.operation = "MULTIPLY_ADD"
    jit.inputs[1].default_value = (1.6, 1.6, 1.6); jit.inputs[2].default_value = (-0.8, -0.8, -0.8)
    L.new(vor.outputs["Color"], jit.inputs[0])
    nn = N.new("ShaderNodeVectorMath"); nn.operation = "ADD"
    L.new(jit.outputs[0], nn.inputs[0]); L.new(geo.outputs["Normal"], nn.inputs[1])
    nrm = N.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; L.new(nn.outputs[0], nrm.inputs[0])
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.12
    L.new(nrm.outputs[0], gl.inputs["Normal"])
    ms = N.new("ShaderNodeMixShader"); ms.inputs[0].default_value = 0.04
    L.new(fb.outputs[0], ms.inputs[1]); L.new(gl.outputs[0], ms.inputs[2])
    fb_out = ms.outputs[0]
    # frosted veil (cold bloom / micro condensation) around the rime patches, clears with `clear`
    veil = N.new("ShaderNodeMapRange"); veil.inputs["From Min"].default_value = 0.30
    veil.inputs["From Max"].default_value = 0.66; veil.inputs["To Max"].default_value = 0.45
    L.new(s1.outputs[0], veil.inputs["Value"])
    vf = N.new("ShaderNodeMath"); vf.operation = "ADD"; vf.use_clamp = True; vf.inputs[1].default_value = haze
    L.new(veil.outputs["Result"], vf.inputs[0])
    hz = N.new("ShaderNodeBsdfGlossy"); hz.inputs["Roughness"].default_value = 0.35
    hz.inputs["Color"].default_value = (0.9, 0.92, 0.95, 1)
    hd = N.new("ShaderNodeBsdfDiffuse"); hd.inputs["Color"].default_value = (0.86, 0.88, 0.91, 1)
    L.new(bump.outputs["Normal"], hd.inputs["Normal"])
    hv = N.new("ShaderNodeMixShader"); hv.inputs[0].default_value = 0.5
    L.new(hz.outputs[0], hv.inputs[1]); L.new(hd.outputs[0], hv.inputs[2])
    tr = N.new("ShaderNodeBsdfTransparent")
    mh = N.new("ShaderNodeMixShader"); L.new(vf.outputs[0], mh.inputs[0])
    L.new(tr.outputs[0], mh.inputs[1]); L.new(hv.outputs[0], mh.inputs[2])
    mf = N.new("ShaderNodeMixShader")
    L.new(mask.outputs["Result"], mf.inputs[0]); L.new(mh.outputs[0], mf.inputs[1]); L.new(fb_out, mf.inputs[2])
    L.new(mf.outputs[0], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------- condensation
def _template(kind, a, b):
    bm = bmesh.new()
    if kind == "uv":
        bmesh.ops.create_uvsphere(bm, u_segments=a, v_segments=b, radius=1.0)
    else:
        bmesh.ops.create_icosphere(bm, subdivisions=a, radius=1.0)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    V = np.array([v.co[:] for v in bm.verts], dtype=np.float64)
    F = np.array([[v.index for v in f.verts] for f in bm.faces], dtype=np.int64)
    bm.free()
    return V, F


def mesh_from_arrays(name, verts, faces):
    me = bpy.data.meshes.new(name)
    nv, nf = len(verts), len(faces)
    me.vertices.add(nv); me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    me.loops.add(nf * 3); me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
    me.polygons.add(nf); me.polygons.foreach_set("loop_start", np.arange(0, nf * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.shade_smooth()
    return me


def _drops_to_mesh(name, drops, V, F):
    """drops: list of dict(p, n, b, rx, ryu, ryd, h, sink) in CAN_Root space."""
    if not drops:
        return None
    P = np.array([d["p"] for d in drops]); Nn = np.array([d["n"] for d in drops]); B = np.array([d["b"] for d in drops])
    T = np.cross(B, Nn)
    rx = np.array([d["rx"] for d in drops])[:, None]; ryu = np.array([d["ryu"] for d in drops])[:, None]
    ryd = np.array([d["ryd"] for d in drops])[:, None]; hz = np.array([d["h"] for d in drops])[:, None]
    sk = np.array([d["sink"] for d in drops])[:, None]
    X = V[None, :, 0] * rx
    Y = np.where(V[None, :, 1] > 0, V[None, :, 1] * ryu, V[None, :, 1] * ryd)
    Z = V[None, :, 2] * hz - sk
    out = P[:, None, :] + T[:, None, :] * X[..., None] + B[:, None, :] * Y[..., None] + Nn[:, None, :] * Z[..., None]
    faces = F[None, :, :] + (np.arange(len(drops)) * len(V))[:, None, None]
    return mesh_from_arrays(name, out.reshape(-1, 3), faces.reshape(-1, 3))


class _Hash2D:
    def __init__(self, cell):
        self.cell = cell; self.g = {}

    def free(self, x, y, r, wrap=None):
        c = self.cell; ix, iy = int(math.floor(x / c)), int(math.floor(y / c))
        for i in range(ix - 2, ix + 3):
            for j in range(iy - 2, iy + 3):
                for (px, py, pr) in self.g.get((i, j), ()):
                    dx = x - px
                    if wrap:
                        dx = (dx + wrap / 2) % wrap - wrap / 2
                    if dx * dx + (y - py) ** 2 < (r + pr) ** 2:
                        return False
        return True

    def add(self, x, y, r):
        k = (int(math.floor(x / self.cell)), int(math.floor(y / self.cell)))
        self.g.setdefault(k, []).append((x, y, r))


def add_condensation(ctx, seed=7, density=1.0, z_range=(0.013, 0.1265), az_range=(-180, 180),
                     lid=True, lid_exclude=None, trails=14, lid_density=1.0, classes=None, name="FX_Condensation"):
    """Scatter water beads (spherical caps, gravity-sagged) on the can body + lid, parented to CAN_Root.

    Positions/normals come from ray casts against CAN_Body, so drops sit exactly on the label,
    the neck and the lid panel. lid_exclude(x, y) -> True to keep a lid spot clear (tab, impact)."""
    rnd = random.Random(seed)
    body = ctx.body
    Vu, Fu = _template("uv", 14, 8)
    Vi, Fi = _template("ico", 2, 0)
    big, small = [], []
    R = lib.CAN_R
    circ = 2 * math.pi * R
    wrap = circ if (az_range[1] - az_range[0]) >= 359 else None
    hsh = _Hash2D(0.0016)
    up = Vector((0, 0, 1))
    area_frac = (az_range[1] - az_range[0]) / 360.0
    # (count per full can, rmin, rmax)
    classes = [(int(c * density * area_frac), a, b) for c, a, b in classes] if classes else [
               (int(240 * density * area_frac), 0.00075, 0.0013),
               (int(2600 * density * area_frac), 0.00033, 0.00075),
               (int(7000 * density * area_frac), 0.00010, 0.00033)]
    trail_left = trails
    for ci, (count, rmin, rmax) in enumerate(classes):
        tries = 0; placed = 0
        while placed < count and tries < count * 6:
            tries += 1
            r = rmin + (rmax - rmin) * (rnd.random() ** 1.6)
            deg = rnd.uniform(*az_range); z = rnd.uniform(*z_range)
            s = math.radians(deg) * R
            if not hsh.free(s, z, r * 1.08, wrap):
                continue
            d = ldir(deg)
            ok, loc, nrm, _ = body.ray_cast(Vector((0, 0, z)) + d * 0.06, -d)
            if not ok or loc.z > 0.1268:
                continue
            nrm = nrm.normalized()
            bvec = (up - nrm * up.dot(nrm)).normalized()
            sag = 0.10 + 0.5 * min(1.0, r / 0.0013)
            h = rnd.uniform(0.55, 0.68) if ci == 0 else rnd.uniform(0.68, 0.85)
            dd = dict(p=tuple(loc), n=tuple(nrm), b=tuple(bvec), rx=r, ryu=r * (1 - 0.15 * sag),
                      ryd=r * (1 + 0.35 * sag), h=r * h, sink=r * 0.08)
            hsh.add(s, z, r)
            (big if ci == 0 else small).append(dd)
            placed += 1
            # wet trail above some big drops (drop slid down)
            if ci == 0 and trail_left > 0 and rnd.random() < 0.35:
                L_ = rnd.uniform(0.006, 0.02)
                tz = z + L_ * 0.5 + r
                if tz + L_ * 0.5 < z_range[1]:
                    ok2, loc2, n2, _ = body.ray_cast(Vector((0, 0, tz)) + d * 0.06, -d)
                    if ok2:
                        n2 = n2.normalized(); b2 = (up - n2 * up.dot(n2)).normalized()
                        big.append(dict(p=tuple(loc2), n=tuple(n2), b=tuple(b2), rx=r * 0.45, ryu=L_ * 0.5,
                                        ryd=L_ * 0.5, h=r * 0.16, sink=r * 0.02))
                        hsh.add(s, tz, r * 0.5); hsh.add(s, tz + L_ * 0.3, r * 0.5); hsh.add(s, tz - L_ * 0.3, r * 0.5)
                        trail_left -= 1
    if lid:
        hl = _Hash2D(0.001)
        for count, rmin, rmax in ((int(14 * lid_density), 0.0004, 0.0008), (int(110 * lid_density), 0.00012, 0.00035)):
            tries = 0; placed = 0
            while placed < count and tries < count * 8:
                tries += 1
                r = rmin + (rmax - rmin) * rnd.random() ** 1.5
                rr = math.sqrt(rnd.random()) * (LID_PANEL_R - r - 0.0004)
                a = rnd.uniform(0, 2 * math.pi)
                x, y = rr * math.cos(a), rr * math.sin(a)
                if lid_exclude and lid_exclude(x, y):
                    continue
                if not hl.free(x, y, r * 1.1):
                    continue
                hl.add(x, y, r)
                small.append(dict(p=(x, y, LID_Z), n=(0, 0, 1), b=(0, 1, 0), rx=r, ryu=r, ryd=r,
                                  h=r * rnd.uniform(0.5, 0.65), sink=r * 0.05))
                placed += 1
        # tiny beads along the rim top
        for k in range(int(60 * density)):
            a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0.00012, 0.0003)
            rr = 0.0247 + rnd.uniform(-0.0004, 0.0004)
            ok, loc, nrm, _ = body.ray_cast(Vector((rr * math.cos(a), rr * math.sin(a), 0.2)), Vector((0, 0, -1)))
            if ok and loc.z > 0.133:
                nrm = nrm.normalized(); bv = Vector((0, 1, 0)) if abs(nrm.y) < 0.9 else Vector((1, 0, 0))
                bv = (bv - nrm * bv.dot(nrm)).normalized()
                small.append(dict(p=tuple(loc), n=tuple(nrm), b=tuple(bv), rx=r, ryu=r, ryd=r, h=r * 0.6, sink=r * 0.1))
    mat = mat_water_drop(name + "_MAT")
    objs = []
    for nm, lst, (V, F) in ((name + "_Big", big, (Vu, Fu)), (name + "_Small", small, (Vi, Fi))):
        me = _drops_to_mesh(nm, lst, V, F)
        if me is None:
            continue
        o = new_obj(ctx, nm, me); lib.link(o, mat); parent_to_can(ctx, o)
        o.visible_shadow = False          # Cycles blocks shadow rays through glass (no caustics)
        objs.append(o)
    return objs


def add_frost_shell(ctx, clear_keys, haze=0.10, z0=0.0118, z1=0.1175, name="FX_FrostShell"):
    """Thin frost/cold-bloom cylinder 0.12 mm off the label (parented to CAN_Root); beads poke through it."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=192, radius=lib.CAN_R + 0.00012, depth=z1 - z0,
                                        location=(0, 0, (z0 + z1) / 2), end_fill_type="NOTHING")
    o = bpy.context.active_object; o.name = name
    o.data.shade_smooth()
    # bake location into mesh so object coords == CAN_Root metres
    o.data.transform(o.matrix_basis); o.matrix_basis.identity()
    parent_to_can(ctx, o)
    c = ldir(LOGO_DEG) * lib.CAN_R
    lib.link(o, mat_frost(name + "_MAT", clear_keys, (c.x, c.y, 0.072), haze=haze))
    o.visible_shadow = False
    return o


def mat_fog_card(name, alpha_keys, drift, scale=(38.0, 90.0, 38.0), color=(0.93, 0.94, 0.96)):
    """Cheap cold-mist sheet: wispy noise alpha (object coords, metres), soft UV edges,
    lit front (diffuse) + back (translucent). alpha_keys [(frame, opacity)], drift [(frame, xyz)]."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    for f, v in drift:
        key_socket(mp.inputs["Location"], f, v)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 4.0; nz.inputs["Roughness"].default_value = 0.62
    nz.inputs["Distortion"].default_value = 1.4
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    sh = N.new("ShaderNodeMapRange"); sh.inputs["From Min"].default_value = 0.50
    sh.inputs["From Max"].default_value = 0.85; sh.interpolation_type = "SMOOTHSTEP"
    L.new(nz.outputs["Fac"], sh.inputs["Value"])
    # soft edges from UV (u across the arc, v up the can)
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["UV"], sep.inputs[0])
    def edge(sock, a, b):
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = a
        mr.inputs["From Max"].default_value = b; mr.interpolation_type = "SMOOTHSTEP"
        L.new(sock, mr.inputs["Value"]); return mr.outputs["Result"]
    def mul(a, b):
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; L.new(a, mm.inputs[0]); L.new(b, mm.inputs[1])
        return mm.outputs[0]
    oneminus = N.new("ShaderNodeMath"); oneminus.operation = "SUBTRACT"; oneminus.inputs[0].default_value = 1.0
    L.new(sep.outputs["X"], oneminus.inputs[1])
    onev = N.new("ShaderNodeMath"); onev.operation = "SUBTRACT"; onev.inputs[0].default_value = 1.0
    L.new(sep.outputs["Y"], onev.inputs[1])
    e = mul(mul(edge(sep.outputs["X"], 0.0, 0.3), edge(oneminus.outputs[0], 0.0, 0.3)),
            mul(edge(sep.outputs["Y"], 0.0, 0.25), edge(onev.outputs[0], 0.0, 0.35)))
    a = mul(sh.outputs["Result"], e)
    op = N.new("ShaderNodeValue"); op.name = "Opacity"
    for f, v in alpha_keys:
        key_socket(op.outputs[0], f, v)
    a = mul(a, op.outputs[0])
    df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (*color, 1)
    tl = N.new("ShaderNodeBsdfTranslucent"); tl.inputs["Color"].default_value = (*color, 1)
    mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.55
    L.new(df.outputs[0], mx.inputs[1]); L.new(tl.outputs[0], mx.inputs[2])
    tr = N.new("ShaderNodeBsdfTransparent")
    mf = N.new("ShaderNodeMixShader"); L.new(a, mf.inputs[0])
    L.new(tr.outputs[0], mf.inputs[1]); L.new(mx.outputs[0], mf.inputs[2])
    L.new(mf.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def add_fog_cards(ctx, radii, center_deg, arc_deg, z0, z1, alpha_keys, drift, name="FX_Fog", seed=0):
    """Curved fog sheets hugging the can (CAN_Root space). Cheap alternative to a mist volume."""
    objs = []
    for i, (rad, op) in enumerate(radii):
        nu, nv = 40, 12
        verts, faces, uvs = [], [], []
        for j in range(nv + 1):
            for k in range(nu + 1):
                u, v = k / nu, j / nv
                a = math.radians(center_deg + (u - 0.5) * arc_deg)
                d = ldir(math.degrees(a))
                verts.append((d.x * rad, d.y * rad, z0 + (z1 - z0) * v))
                uvs.append((u, v))
        for j in range(nv):
            for k in range(nu):
                q = j * (nu + 1) + k
                faces.append((q, q + nu + 1, q + nu + 2, q + 1))
        me = bpy.data.meshes.new(f"{name}{i}"); me.from_pydata(verts, [], faces)
        uvl = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li in poly.loop_indices:
                uvl.data[li].uv = uvs[me.loops[li].vertex_index]
        me.shade_smooth()
        o = new_obj(ctx, f"{name}{i}", me); parent_to_can(ctx, o)
        ak = [(f, v * op) for f, v in alpha_keys]
        dr = [(f, (x + i * 0.37 + seed, y + i * 0.21, z)) for f, (x, y, z) in drift]
        lib.link(o, mat_fog_card(f"MAT_{name}{i}", ak, dr))
        o.visible_shadow = False
        objs.append(o)
    return objs


# ---------------------------------------------------------------- shot 1
IMPACT_F = 56
FALL_DECAL_SHADE = 0.25   # phase 4: decal penumbra while falling (the real shadow does most of it)
DROP_R = 0.0021
# Phase 6 physics: shot 1 is one high-speed camera. The crown timing (lamella -> cusps -> pinch-off -> drain in
# ~12 frames, ~13 ms) and the pancake recoil (~12 frames) are a 30x slow motion (~900 fps). The drop used to fall
# at an almost constant speed (acceleration 2.3e-6 m/f^2, ~60x) and the satellites fell at 5.9e-5 m/f^2 (~14x):
# both now use real gravity on the same 30x clock: 9.81 / (30 * 30)^2 = 1.21e-5 m per frame^2.
S1_SLOWMO = 30.0
G1 = 9.81 / (30.0 * S1_SLOWMO) ** 2
IMPACT_LOCAL = (-0.0045, -0.0105)
CAM_EL, CAM_DIST, AIM_DZ = 31.0, 0.135, 0.0050


def p4_lighting_s1(ctx, cam_loc, tgt):
    """Phase 4 item 23 for the top-down lid macro (shot-local). The flat lid mirrors whatever hangs behind the
    can ~31 deg up (the old rims washed it pink), so: the big key softbox goes upper-left of camera, the peach
    rims go behind the can LOW (grazing the far double seam: an edge, not a pink lid), and one long strip
    light camera-right draws a single crisp line along the near rim."""
    p4_key(cam_loc, tgt, **P4_S1["key"])
    p4_rims(cam_loc, tgt, **P4_S1["rims"])
    p4_strip(cam_loc, tgt, off=("LGT_Strip_L",), **P4_S1["strip"])


P4_S1 = dict(key=dict(dist=0.62, side=0.85, front=0.55, up=0.75, gain=2.2),
             rims=dict(dist=0.42, spread=0.6, up=0.35, gain=1.3),
             strip=dict(dist=0.30, side=0.0, front=1.0, up=0.55, horizontal=True, gain=1.0))


def _crown_mesh(r, n=64, rows=7, spikes=13, seed=3):
    rnd = random.Random(seed)
    ph = [rnd.uniform(-0.15, 0.15) for _ in range(spikes)]
    verts, faces = [], []
    for j in range(rows):
        t = j / (rows - 1)
        for i in range(n):
            a = 2 * math.pi * i / n
            k = int(round(a / (2 * math.pi) * spikes)) % spikes
            spike = max(0.0, math.cos(spikes * a + ph[k] * 6)) ** 4
            hgt = t * (1.0 + 0.45 * spike * t)
            rad = 1.0 + 0.35 * t * t                       # crown splays outward
            verts.append((rad * math.cos(a), rad * math.sin(a), hgt))
    for j in range(rows - 1):
        for i in range(n):
            a = j * n + i; b = j * n + (i + 1) % n
            faces.append((a, b, b + n)); faces.append((a, b + n, a + n))
    V = np.array(verts) * np.array([r, r, r]); F = np.array(faces)
    return mesh_from_arrays("FX_S1_Crown", V, F)


def build(ctx):
    """Phase 3 (fix item 11): real 202-end tab (lib._tab_geometry), real can end finish (fx/lid_macro), a
    real cold water drop (lens material + caustic/shadow on the lid), a crown splash with cusps, tip beads
    and satellites pinched off them (fx/splash_crown), sessile end state with a ~70 deg contact angle, and
    shot 2's macro water / rime look for continuity (fx/print_lens). Camera, timing and impact unchanged;
    focus holds on the tab while the drop falls in, then pulls to the impact point before the tink."""
    from fx import lid_macro, print_lens, splash_crown
    s, e, _ = lib.SHOT_TABLE[1]
    sc = ctx.sc
    # soft, dim warm-taupe mood (still the approved light look, just lower key)
    dim_world(0.95)
    scale_lights(ctx, 0.8)
    # the peach rims wash the whole lid pink from this top-down macro angle: keep them as a warm edge only
    scale_light("LGT_Rim_Orange_L", 0.45); scale_light("LGT_Rim_Orange_R", 0.45)
    world_glow(center=(0.5, 0.85), spread=1.35)                  # warm taupe behind the far rim, no dark band
    world_transmission_taupe()
    lid_macro.lid_finish()                                         # seam tooling lines, score hairline, scratches
    # rivet (shot-local): satin lid aluminium. Through MAT_Alu_Lid it had no UVs/regions and read as a
    # mirror-glass bead; a staked rivet is cold-worked sheet: satin, isotropic, its dimple + lip shading
    rv = bpy.data.objects.get("CAN_Rivet")
    if rv is not None:
        rm = bpy.data.materials.new("MAT_S1_Rivet"); rm.use_nodes = True
        rb = rm.node_tree.nodes["Principled BSDF"]
        rb.inputs["Base Color"].default_value = (0.80, 0.81, 0.82, 1); rb.inputs["Metallic"].default_value = 1.0
        rb.inputs["Roughness"].default_value = 0.25
        rv.material_slots[0].material = rm

    ix, iy = IMPACT_LOCAL
    P_l = Vector((ix, iy, LID_Z))
    P_w = to_world(ctx, P_l)

    def lid_ex(x, y):
        if (x - ix) ** 2 + (y - iy) ** 2 < 0.0085 ** 2:
            return True
        return abs(x) < 0.0095 and -0.0075 < y < 0.0195           # tab + rivet footprint

    # ---- camera: 100 mm macro, locked, ~31 deg above the lid, looking at the impact point
    # phase 4 (item 24): f/11 (was f/8). The rig sits 0.135 m from the lid with a 100 mm field of view; a
    # real 100 mm macro framing the same 49 mm field is ~0.24 m away and at f/8 holds ~1.5 mm of depth,
    # Cycles' thin lens at this distance only ~0.9 mm. f/11 here ~ 1.2 mm: the impact zone, the rivet and
    # the tab's near edge hold together; the far rim and the near seam still fall off like a real macro.
    cam, aim = lib.camera_rig(ctx, lens=100.0, fstop=11.0)
    az = math.radians(-20.0)                                       # from world -Y toward -X (logo side)
    el = math.radians(CAM_EL); dist = CAM_DIST
    dvec = Vector((math.sin(az), -math.cos(az), 0)) * math.cos(el) + Vector((0, 0, math.sin(el)))
    cam.location = P_w + dvec * dist
    aim.location = P_w + Vector((0.0, 0.0, AIM_DZ))                # impact sits in the lower third
    foc = bpy.data.objects.new("CAM_S1_Focus", None); sc.collection.objects.link(foc)
    cam.data.dof.focus_object = foc
    cam.data.clip_start = 0.01
    # focus: on the tab (rivet / hinge) while the drop is still high, rack to the impact before the tink
    f_tab = to_world(ctx, (0.0, 0.0035, LID_Z + 0.0004))
    f_imp = P_w + Vector((0, 0, 0.0015))
    for f, p in ((s, f_tab), (24, f_tab), (44, f_imp), (e - 1, f_imp)):
        foc.location = p; foc.keyframe_insert("location", frame=f)
    add_glint_light(ctx, "LGT_S1_Glint", P_w + Vector((-0.13, -0.06, 0.17)), P_w, energy=1.2, size=0.03)
    p4_lighting_s1(ctx, cam.location.copy(), to_world(ctx, (0, 0, LID_Z)))

    # ---- macro water look shared with shot 2: lens beads with the softbox 'window' over the lens
    face = Vector((dvec.x, dvec.y, 0.0)).normalized()
    side = Vector((-face.y, face.x, 0.0))
    win = dict(direction=face * 0.17 - side * 0.05 + Vector((0, 0, 0.20)), half=(0.30, 0.21), radiance=220.0)
    # (lid beads face the card squarely from this top-down angle: at s02's strength every 0.1-0.3 mm bead
    # read as a white grain of salt -> 60 % / 50 % of the shot-2 radiance)
    bead = print_lens.mat_water_bead("MAT_S1_WaterBead", rim_amt=0.7, shade_top=0.95, caustic_bot=1.35,
                                     skin_rough=0.06, window=dict(win, radiance=130.0))
    # sub-0.35 mm beads: at 8 spp + OIDN a 1-2 px window highlight still read as a salt grain -> radiance 25
    # and a stronger dark contact edge: clear dots with a pinpoint highlight
    bead_s = print_lens.mat_water_bead("MAT_S1_WaterBeadSmall", rim_amt=0.85, shade_top=0.95, caustic_bot=1.35,
                                       skin_rough=0.06, window=dict(win, radiance=25.0))
    # same clear-lens transmission as the hero drop: through a bead the lid is seen at a steeper angle and
    # mirrors the bright upper set -> without this every bead read lighter than the lid (salt grain)
    splash_crown.lens_tint(bead_s, core=0.74, edge=0.30)
    splash_crown.bead_flagged(bead_s)
    for o in add_condensation(ctx, seed=11, lid_exclude=lid_ex):
        lib.link(o, bead_s if o.name.endswith("_Small") else bead)
    frost = add_frost_shell(ctx, clear_keys=[(s, 0.0)], haze=0.12)
    print_lens.clear_frost_under_water(frost)
    print_lens.frost_rime_fine(frost)

    # ---- the hero droplet: a clear IOR-1.333 lens (delta refraction + Fresnel skin + window highlight).
    # Round 2: the window is the overhead KEY softbox (lands on the upper dome, key side, not at the contact
    # line), soft-edged, ~150; window only on the outer skin (no notched 'P'); the refracted image is
    # held near the lid's own value with a darker refracted edge band (splash_crown.lens_tint).
    # No contact rim while it falls (a free drop has none); the rim / footprint shading fade in on landing.
    key_dir = Vector((0, 0, 1)) - face * 0.30          # overhead box, a touch past the drop: upper dome
    win_key = dict(direction=key_dir, half=(0.21, 0.16), soft=0.6, radiance=150.0)
    water = print_lens.mat_water_bead("MAT_S1_Drop", rim_amt=0.0, shade_top=1.0, caustic_bot=1.0,
                                      skin_rough=0.0, window=win_key)
    splash_crown.window_front_only(water)
    splash_crown.lens_tint(water, core=0.70, edge=0.30)
    ripA, ripPh, ripDish = splash_crown.add_ripple(water)
    # the flat pancake's only surfaces facing the box bisector are its tight front edge: there the box shows
    # as a thin dim sliver, not a full-strength rectangle 'sticker' -> radiance down while it is flat
    wr = water.node_tree.nodes["WindowRadiance"].inputs[1]
    for f, v in ((IMPACT_F, 150.0), (57, 90.0), (58, 45.0), (64, 45.0), (67, 70.0), (71, 150.0)):
        key_socket(wr, f, v)
    ed = [n for n in water.node_tree.nodes if n.bl_idname == "ShaderNodeMapRange"
          and n.inputs["Value"].is_linked and n.inputs["Value"].links[0].from_node.bl_idname == "ShaderNodeLayerWeight"
          and abs(n.inputs["To Min"].default_value) < 1e-6][0]
    key_socket(ed.inputs["To Max"], IMPACT_F + 6, 0.0); key_socket(ed.inputs["To Max"], IMPACT_F + 14, 0.45)
    # crown sheet / jets: same clear lens; the card mirrored in the thin curved sheet is a soft streak
    spray = print_lens.mat_water_bead("MAT_S1_Spray", rim_amt=0.0, shade_top=1.0, caustic_bot=1.0,
                                      skin_rough=0.0, window=dict(win_key, radiance=80.0, soft=0.85))
    splash_crown.window_front_only(spray)
    splash_crown.lens_tint(spray, core=0.78, edge=0.35)
    # satellites: the hero drop's lens, smaller pinpoint highlight (white specks before)
    satm = print_lens.mat_water_bead("MAT_S1_Sat", rim_amt=0.0, shade_top=1.0, caustic_bot=1.0,
                                     skin_rough=0.0, window=dict(win_key, radiance=35.0))
    splash_crown.window_front_only(satm)
    splash_crown.lens_tint(satm, core=0.70, edge=0.28)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0)
    drop = bpy.context.active_object; drop.name = "FX_S1_Drop"
    drop.data.shade_smooth(); lib.link(drop, water); parent_to_can(ctx, drop)
    r = DROP_R
    z_top = LID_Z + r + 0.022
    nf = IMPACT_F - s                                   # the drop falls 22 mm in nf frames under real gravity:
    acc = G1; v0 = (0.022 - 0.5 * acc * nf * nf) / nf   # it enters almost at rest (~0.05 mm/f) and speeds up to
                                                        # ~0.73 mm/f at the contact (0.66 m/s real: a 22 mm fall)
    hts = {}
    for f in range(s, IMPACT_F):
        t = f - s
        z = z_top - v0 * t - 0.5 * acc * t * t
        z = max(z, LID_Z + r * 1.02)
        w = math.sin(2 * math.pi * t / 13.0) * (0.6 + 0.4 * t / IMPACT_F)     # free-fall shape oscillation
        drop.location = (ix, iy, z)
        drop.scale = (r * (1 + 0.035 * w), r * (1 + 0.035 * w), r * (0.96 - 0.06 * w))
        drop.keyframe_insert("location", frame=f); drop.keyframe_insert("scale", frame=f)
        hts[f] = z - r - LID_Z
    # contact -> pancake (lamella spreading) -> recoil -> sessile. (f, radius, half-height, sink fraction):
    # the ellipsoid is cut by the lid at k*c below its centre -> contact angle ~70 deg at rest, no 'puck'
    seq = [(IMPACT_F, 1.03, 0.93, 0.0), (57, 1.38, 0.66, 0.10), (58, 1.92, 0.40, 0.20), (60, 2.40, 0.27, 0.30),
           (63, 2.55, 0.24, 0.32), (67, 2.15, 0.52, 0.30), (71, 1.55, 1.32, 0.18), (75, 1.82, 0.98, 0.25),
           (80, 1.69, 1.14, 0.25), (85, 1.73, 1.09, 0.25), (e - 1, 1.72, 1.10, 0.25)]
    # rest state: 3.6 mm footprint radius, 1.7 mm tall, ~68 deg contact angle (40 uL of water on lacquer)
    for f, sxy, sz, k in seq:
        c = r * sz
        zc = LID_Z + c * (1.0 - 0.0) if f == IMPACT_F else LID_Z - k * c
        drop.location = (ix, iy, zc)
        drop.scale = (r * sxy, r * sxy, c)
        drop.keyframe_insert("location", frame=f); drop.keyframe_insert("scale", frame=f)
    lib.set_interp(drop, "LINEAR")
    for fc in lib._fcurves(drop.animation_data.action):
        for kp in fc.keyframe_points:
            if kp.co[0] > IMPACT_F:
                kp.interpolation = "BEZIER"
    # lamella floor: capillary ripples running out + a shallow crater while the crown stands, settling out
    for f, a_, ph_, d_ in [(IMPACT_F, 0.0, 0.0, 0.0), (57, 0.20, 1.5, 0.5), (59, 0.36, 4.5, 0.8), (62, 0.32, 9.0, 0.6),
                           (65, 0.22, 13.5, 0.3), (68, 0.12, 18.0, 0.1), (72, 0.04, 24.0, 0.0), (76, 0.0, 30.0, 0.0)]:
        key_socket(ripA, f, a_); key_socket(ripPh, f, ph_); key_socket(ripDish, f, d_)

    # ---- caustic + shadow under the drop (round 2): a pure multiplier of the lid (splash_crown.mat_caustic_mul),
    # no emission -> no white dot / haze. Top softbox 0.45 m at 0.62 m (~40 deg): while the drop is high its
    # shadow is a wide, faint penumbra; the ball lens focuses ~1 R past its far side, so the core is
    # strongest when the drop is about one radius up and sits inside the shadow, offset away from the key.
    # Shadow <= 0.5, core <= 1.5x the lid. Flat pancake: focuses nothing (core off); sessile cap: a modest
    # focused core inside a darker contact ring. Keyed per frame, linear -> no step at contact.
    dec_me = bpy.data.meshes.new("FX_S1_Caustic")
    bm_ = bmesh.new(); bmesh.ops.create_circle(bm_, cap_ends=True, segments=48, radius=1.0); bm_.to_mesh(dec_me); bm_.free()
    dec = new_obj(ctx, "FX_S1_Caustic", dec_me); parent_to_can(ctx, dec)
    dmat = splash_crown.mat_caustic_mul("MAT_S1_Caustic", max_gain=0.5)
    lib.link(dec, dmat)
    dec.visible_shadow = False; dec.visible_glossy = False; dec.visible_transmission = True
    dec.visible_diffuse = False
    NN = dmat.node_tree.nodes
    Ncore, Ngain, Nsh = NN["Core"].outputs[0], NN["Gain"].outputs[0], NN["Shade"].outputs[0]
    Ncy = NN["CoreY"].outputs[0]
    lw = Vector((0.04, -0.12, 1.0)).normalized()                  # toward the top softbox (CAN space, ~)
    for f in range(s, IMPACT_F):
        h = hts[f]
        R_ = r * 1.1 + h * 0.7                                      # penumbra of the 40 deg box
        off = h * 0.12
        dec.location = (ix - lw.x * off, iy - lw.y * off, LID_Z + 0.00002)
        dec.scale = (R_, R_, 1.0)
        dec.keyframe_insert("location", frame=f); dec.keyframe_insert("scale", frame=f)
        shade = 0.5 * (r * 1.1 / R_) ** 2 * FALL_DECAL_SHADE     # phase 4: the drop now casts its real shadow
        gain = 0.42 / (1.0 + ((h - r) / (1.2 * r)) ** 2) * min(1.0, r * 2.2 / R_)
        key_socket(Ncore, f, 0.38); key_socket(Ngain, f, gain); key_socket(Nsh, f, shade)
        key_socket(Ncy, f, 0.10)
    for f, sxy, sz, k in seq:
        dec.location = (ix, iy, LID_Z + 0.00002)
        R_ = r * sxy * 1.08
        dec.scale = (R_, R_, 1.0)
        dec.keyframe_insert("location", frame=f); dec.keyframe_insert("scale", frame=f)
        cap = max(0.0, min(1.0, (sz - 0.45) / 0.5))                # the flat pancake focuses nothing
        gain = 0.30 * cap if f > IMPACT_F else 0.30
        shade = 0.5 if f == IMPACT_F else 0.22 + 0.20 * cap
        key_socket(Ncore, f, 0.40); key_socket(Ngain, f, gain); key_socket(Nsh, f, shade)
        key_socket(Ncy, f, 0.10 + 0.08 * cap)
    for fc in lib._fcurves(dmat.node_tree.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

    # ---- corona splash: lamella -> crown wall -> rim -> cusps -> tip beads -> satellites (f56-68)
    # the draining crown ends as a low, broad film swell that goes optically flat: its lens fades out
    # (t = 8..11) instead of leaving a crisp glass ring outline
    crown_m, crown_fade = splash_crown.fade_copy(spray, "MAT_S1_CrownFilm")
    crown, cusps, detach, tip = splash_crown.add_crown(ctx, "FX_S1_Crown", (ix, iy, LID_Z), r, crown_m,
                                                      IMPACT_F, IMPACT_F + 12, parent=ctx.can)
    for f, v in ((IMPACT_F + 7, 0.0), (IMPACT_F + 9, 0.45), (IMPACT_F + 11, 1.0)):
        key_socket(crown_fade, f, v)
    lib.show_between(crown, IMPACT_F, IMPACT_F + 13)

    def keep(x, y):
        return (math.hypot(x, y) < LID_PANEL_R - 0.001 and not (abs(x) < 0.0095 and -0.0075 < y < 0.0195)
                and math.hypot(x - ix, y - iy) > 2.3 * r)
    sat_me = bpy.data.meshes.new("FX_S1_SatMesh")
    bm_ = bmesh.new(); bmesh.ops.create_uvsphere(bm_, u_segments=24, v_segments=12, radius=1.0); bm_.to_mesh(sat_me); bm_.free()
    sat_me.shade_smooth(); sat_me.materials.append(satm)
    sats = splash_crown.add_satellites(ctx, "FX_S1_Sat", sat_me, spray, (ix, iy, LID_Z), r, cusps, detach, tip,
                                       IMPACT_F, e, LID_Z, keep, parent=ctx.can, grav=G1)

    # ---- capillary ring in the wet film around the splash (low, fades fast)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.03, major_segments=96, minor_segments=10)
    rip = bpy.context.active_object; rip.name = "FX_S1_Ripple"; rip.data.shade_smooth()
    rip_m, rip_fade = splash_crown.fade_copy(spray, "MAT_S1_RippleFilm")
    lib.link(rip, rip_m); parent_to_can(ctx, rip)
    for f, v in ((62, 0.35), (70, 0.55), (82, 1.0)):
        key_socket(rip_fade, f, v)
    rip.location = (ix, iy, LID_Z - 0.00002)
    for f, R_, hz in [(62, 2.9 * r, 0.30), (68, 4.4 * r, 0.22), (75, 5.8 * r, 0.10), (82, 6.6 * r, 0.01)]:
        rip.scale = (R_, R_, R_ * hz * 0.45); rip.keyframe_insert("scale", frame=f)
    lib.show_between(rip, 62, 83)
    for o in [drop, crown, rip] + sats:
        o.visible_shadow = False
    # phase 4 (item 23, caustics): while it falls the drop casts its REAL shadow from the softboxes (a free
    # drop over a lid: soft penumbra that tightens as it lands); the focused caustic core stays the decal
    # above (Cycles MNEE was tested: on this metallic lid it gives the shadow but no visible caustic, and
    # on the sessile drop it turned the lid seen through the water black). Off from the contact frame on.
    for f, v in ((s, True), (IMPACT_F - 1, True), (IMPACT_F, False)):
        drop.visible_shadow = v; drop.keyframe_insert("visible_shadow", frame=f)
    lib.set_interp(drop, "CONSTANT", "visible_shadow")
