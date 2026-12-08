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
DROP_R = 0.0021
IMPACT_LOCAL = (-0.0045, -0.0105)
CAM_EL, CAM_DIST, AIM_DZ = 31.0, 0.135, 0.0050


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
    s, e, _ = lib.SHOT_TABLE[1]
    sc = ctx.sc
    # soft, dim warm-taupe mood (still the approved light look, just lower key)
    dim_world(0.95)
    scale_lights(ctx, 0.8)
    # the peach rims wash the whole lid pink from this top-down macro angle: keep them as a warm edge only
    scale_light("LGT_Rim_Orange_L", 0.45); scale_light("LGT_Rim_Orange_R", 0.45)
    world_glow(center=(0.5, 0.85), spread=1.35)                  # warm taupe behind the far rim, no dark band
    world_transmission_taupe()

    ix, iy = IMPACT_LOCAL
    P_l = Vector((ix, iy, LID_Z))
    P_w = to_world(ctx, P_l)

    def lid_ex(x, y):
        if (x - ix) ** 2 + (y - iy) ** 2 < 0.0085 ** 2:
            return True
        return abs(x) < 0.0095 and -0.0075 < y < 0.0195           # tab + rivet footprint

    add_condensation(ctx, seed=11, lid_exclude=lid_ex)
    add_frost_shell(ctx, clear_keys=[(s, 0.0)], haze=0.12)

    # ---- camera: 100 mm macro, locked, ~22 deg above the lid, looking at the impact point
    cam, aim = lib.camera_rig(ctx, lens=100.0, fstop=7.1)
    az = math.radians(-20.0)                                       # from world -Y toward -X (logo side)
    el = math.radians(CAM_EL); dist = CAM_DIST
    dvec = Vector((math.sin(az), -math.cos(az), 0)) * math.cos(el) + Vector((0, 0, math.sin(el)))
    cam.location = P_w + dvec * dist
    aim.location = P_w + Vector((0.0, 0.0, AIM_DZ))                # impact sits in the lower third
    foc = bpy.data.objects.new("CAM_S1_Focus", None); sc.collection.objects.link(foc)
    foc.location = P_w + Vector((0, 0, 0.0015))
    cam.data.dof.focus_object = foc
    cam.data.clip_start = 0.01
    add_glint_light(ctx, "LGT_S1_Glint", P_w + Vector((-0.13, -0.06, 0.17)), P_w, energy=1.2, size=0.03)

    water = mat_water_drop("MAT_S1_Drop")

    # ---- the hero droplet (CAN_Root space so it lands exactly on the lid)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0)
    drop = bpy.context.active_object; drop.name = "FX_S1_Drop"
    drop.data.shade_smooth(); lib.link(drop, water); parent_to_can(ctx, drop)
    r = DROP_R
    z_top = LID_Z + r + 0.022
    v0 = 0.022 / (IMPACT_F * 1.2); acc = 0.4 * v0 / IMPACT_F
    for f in range(s, IMPACT_F + 1):
        t = f - s
        z = z_top - v0 * t - 0.5 * acc * t * t
        z = max(z, LID_Z + r)
        w = math.sin(2 * math.pi * t / 13.0) * (0.6 + 0.4 * t / IMPACT_F)
        drop.location = (ix, iy, z)
        drop.scale = (r * (1 + 0.035 * w), r * (1 + 0.035 * w), r * (0.96 - 0.06 * w))
        drop.keyframe_insert("location", frame=f); drop.keyframe_insert("scale", frame=f)
    # impact -> pancake -> recoil -> sessile bead
    seq = [(57, 1.35, 0.62), (58, 1.95, 0.34), (60, 2.55, 0.19), (63, 2.75, 0.16), (67, 2.25, 0.30),
           (71, 1.80, 0.56), (75, 2.10, 0.38), (80, 1.92, 0.48), (85, 2.0, 0.43), (e - 1, 1.98, 0.44)]
    for f, sxy, sz in seq:
        drop.location = (ix, iy, LID_Z + r * sz * 0.82)
        drop.scale = (r * sxy, r * sxy, r * sz)
        drop.keyframe_insert("location", frame=f); drop.keyframe_insert("scale", frame=f)
    lib.set_interp(drop, "LINEAR")
    for fc in lib._fcurves(drop.animation_data.action):
        for kp in fc.keyframe_points:
            if kp.co[0] > IMPACT_F:
                kp.interpolation = "BEZIER"

    # ---- crown sheet (f57-68)
    crown = new_obj(ctx, "FX_S1_Crown", _crown_mesh(r))
    lib.link(crown, water); parent_to_can(ctx, crown)
    sol = crown.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.12; sol.offset = 0
    # (solidify thickness is in local units of the r-sized mesh -> scale with r)
    sol.thickness = 0.00011 / 1.0
    crown.location = (ix, iy, LID_Z - 0.00005)
    for f, sxy, sz in [(56, 0.9, 0.05), (57, 1.35, 0.35), (59, 2.3, 0.95), (61, 2.95, 1.2),
                       (63, 3.35, 0.95), (65, 3.6, 0.45), (67, 3.7, 0.08)]:
        crown.scale = (sxy, sxy, sz); crown.keyframe_insert("scale", frame=f)
    lib.show_between(crown, 56, 68)

    # ---- satellite beads flung from the crown tips
    rnd = random.Random(5)
    grav = 0.000055
    for k in range(11):
        a = 2 * math.pi * k / 11 + rnd.uniform(-0.2, 0.2)
        sr = rnd.uniform(0.0003, 0.0006)
        f0 = 61 + rnd.randint(0, 2)
        x0 = ix + 3.0 * r * math.cos(a); y0 = iy + 3.0 * r * math.sin(a); z0 = LID_Z + 1.5 * r
        vz = rnd.uniform(0.00028, 0.0005)
        t_land = (vz + math.sqrt(vz * vz + 2 * grav * (z0 - LID_Z - sr * 0.5))) / grav
        # keep landings on the flat panel and off the tab
        vr = rnd.uniform(0.00012, 0.00030)
        for _ in range(20):
            xl = x0 + vr * t_land * math.cos(a); yl = y0 + vr * t_land * math.sin(a)
            if math.hypot(xl, yl) < LID_PANEL_R - 0.001 and not (abs(xl) < 0.0095 and -0.0075 < yl < 0.0195):
                break
            vr *= 0.8
        sat = bpy.data.objects.new(f"FX_S1_Sat{k:02d}", drop.data); sc.collection.objects.link(sat)
        parent_to_can(ctx, sat)
        f_land = f0 + t_land
        for f in range(f0, e):
            t = f - f0
            if f < f_land:
                sat.location = (x0 + vr * t * math.cos(a), y0 + vr * t * math.sin(a),
                                z0 + vz * t - 0.5 * grav * t * t)
                st = 1.0 + 0.5 * max(0.0, 1 - t / 6.0)
                sat.scale = (sr / math.sqrt(st), sr / math.sqrt(st), sr * st)
            else:
                xl = x0 + vr * t_land * math.cos(a); yl = y0 + vr * t_land * math.sin(a)
                sat.location = (xl, yl, LID_Z + sr * 0.45)
                sat.scale = (sr * 1.35, sr * 1.35, sr * 0.55)
            sat.keyframe_insert("location", frame=f); sat.keyframe_insert("scale", frame=f)
        lib.set_interp(sat, "LINEAR")
        lib.show_between(sat, f0, e + 1)

    # ---- ripple ring on the wet lid
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.035, major_segments=96, minor_segments=10)
    rip = bpy.context.active_object; rip.name = "FX_S1_Ripple"; rip.data.shade_smooth()
    lib.link(rip, water); parent_to_can(ctx, rip)
    rip.location = (ix, iy, LID_Z)
    for f, R_, hz in [(59, 2.6 * r, 0.5), (66, 4.6 * r, 0.35), (74, 6.2 * r, 0.18), (82, 7.0 * r, 0.02)]:
        rip.scale = (R_, R_, R_ * hz * 0.6); rip.keyframe_insert("scale", frame=f)
    lib.show_between(rip, 59, 83)
    for o in [drop, crown, rip] + [o for o in bpy.data.objects if o.name.startswith("FX_S1_Sat")]:
        o.visible_shadow = False
