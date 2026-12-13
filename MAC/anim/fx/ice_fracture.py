"""Real fractured ice for the shot-7 ice shatter (fix item 16).

1. fracture(): Voronoi cells of a rounded cube whose cut faces are re-meshed (constrained Delaunay,
   ~0.8 mm triangles) and bent by ONE position-only vector field, so neighbouring shards still fit
   together but the fracture surfaces are curved shells with wavy edges (conchoidal), not planar cuts.
   Every cell carries attributes for the shader:  cut (face: 1 fracture / 0 frozen outer skin),
   rd (vertex: distance to the impact point -> conchoidal rib rings + crushed zone), lp (vertex: cube-
   local position -> frost / cloud patterns that stay put when the cube is swapped for its shards).
2. Seeds cluster at the contact: many small pieces there, a few big ones on the far side.
3. bubbles(): trapped air (spheres + radial tube bubbles, denser toward the centre) as refracting
   air-in-ice lenses (IOR 1/1.31: bright total-internal-reflection rims), assigned to the cell that holds
   them with a margin to every fracture surface.
4. mat_shard(): fresh fracture faces glass-clear with faint conchoidal ribs; outer faces carry patchy
   freezer frost (white rime crystals); a white crushed zone at the impact.  mat_core(): milky, feathery
   cloudy core that fades at its edges (no hard white marble).
5. chip_mesh(): small angular convex chips;  powder(): one point cloud of ice dust (thousands of
   0.05-0.35 mm grains) driven by a GN modifier with a keyed sim-time input (deforms -> motion blur).
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector, noise
from mathutils.geometry import delaunay_2d_cdt

import lib

IOR_ICE = 1.31


# ------------------------------------------------------------------ displacement field (shared by all cells)
class Field:
    """Position-only vector field: every cell sees the same bend, so shared faces still match."""

    def __init__(self, impact, amp=0.00042, period=0.0075, amp2=0.00013, period2=0.0029, quiet=(0.0025, 0.009),
                 seed=0):
        self.impact = impact.copy(); self.amp, self.f1 = amp, 1.0 / period
        self.amp2, self.f2 = amp2, 1.0 / period2
        self.q0, self.q1 = quiet
        r = random.Random(seed)
        self.o1 = Vector((r.uniform(-50, 50), r.uniform(-50, 50), r.uniform(-50, 50)))
        self.o2 = Vector((r.uniform(-50, 50), r.uniform(-50, 50), r.uniform(-50, 50)))

    def __call__(self, p):
        d = (p - self.impact).length
        x = min(1.0, max(0.0, (d - self.q0) / (self.q1 - self.q0)))
        k = 0.35 + 0.65 * x * x * (3 - 2 * x)          # small cells at the contact: gentler bend
        v1 = noise.noise_vector(p * self.f1 + self.o1)
        v2 = noise.noise_vector(p * self.f2 + self.o2)
        return (v1 * self.amp + v2 * self.amp2) * k


# ------------------------------------------------------------------ fracture
def _remesh_cut_face(bm, f, L, rnd, lay_cut, lay_pid):
    """Replace a planar (convex) cut n-gon by a constrained-Delaunay triangulation with jittered interior
    points every ~L, keeping its boundary verts (shared with the neighbouring faces)."""
    vs = list(f.verts)
    nrm = f.normal.copy()
    if nrm.length < 0.5:
        return
    c = f.calc_center_median()
    u = nrm.orthogonal().normalized(); w = nrm.cross(u)
    pts = [Vector(((v.co - c).dot(u), (v.co - c).dot(w))) for v in vs]
    nb = len(pts)
    xs = [p.x for p in pts]; ys = [p.y for p in pts]
    inner = []
    step = L
    x = min(xs) + 0.5 * step
    while x < max(xs):
        y = min(ys) + 0.5 * step
        while y < max(ys):
            q = Vector((x + rnd.uniform(-0.3, 0.3) * step, y + rnd.uniform(-0.3, 0.3) * step))
            ok = True
            for i in range(nb):
                a, b = pts[i], pts[(i + 1) % nb]
                e = b - a
                if e.length < 1e-9:
                    continue
                cr = e.x * (q.y - a.y) - e.y * (q.x - a.x)        # CCW polygon: inside -> cr > 0
                if cr / e.length < 0.45 * step:
                    ok = False; break
            if ok:
                inner.append(q)
            y += step
        x += step
    if not inner and nb <= 4:
        return
    # CCW check (face normal = u x w orientation)
    area = sum(pts[i].x * pts[(i + 1) % nb].y - pts[(i + 1) % nb].x * pts[i].y for i in range(nb))
    if area < 0:
        return                      # should not happen for a correctly wound convex face
    allp = pts + inner
    try:
        ov, oe, of, orig_v, _, _ = delaunay_2d_cdt(allp, [], [list(range(nb))], 1, 1e-9, True)
    except Exception:
        return
    pid = f[lay_pid]
    vmap = []
    for i, co in enumerate(ov):
        org = [k for k in orig_v[i] if k < len(allp)]
        if org and org[0] < nb:
            vmap.append(vs[org[0]])
        else:
            p3 = c + u * co[0] + w * co[1]
            vmap.append(bm.verts.new(p3))
    bmesh.ops.delete(bm, geom=[f], context="FACES_ONLY")
    for tri in of:
        vv = [vmap[k] for k in tri]
        if len(set(vv)) < 3:
            continue
        n = (vv[1].co - vv[0].co).cross(vv[2].co - vv[0].co)
        if n.dot(nrm) < 0:
            vv = vv[::-1]
        try:
            nf = bm.faces.new(vv)
        except ValueError:
            continue
        nf[lay_cut] = 1.0; nf[lay_pid] = pid; nf.smooth = True


def fracture(src_bm, seeds, i, field, L=0.0008, rnd=None, shrink=0.0):
    """Cell i of the Voronoi diagram of `seeds`, cut out of a copy of src_bm, with conchoidal (bent,
    re-meshed) fracture faces.  Returns a bmesh in cube-local metres (NOT re-centred) or None."""
    rnd = rnd or random.Random(i)
    bm = src_bm.copy()
    lay_cut = bm.faces.layers.float.new("cut")
    lay_pid = bm.faces.layers.int.new("pid")
    sd = seeds[i]
    for j, o in enumerate(seeds):
        if j == i:
            continue
        d = o - sd
        if d.length < 1e-6:
            continue
        mid = (o + sd) * 0.5
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=mid, plane_no=d.normalized(), clear_outer=True)
        bnd = [e for e in bm.edges if e.is_boundary]
        if bnd:
            res = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
            for f in res["faces"]:
                f[lay_cut] = 1.0; f[lay_pid] = j + 1
        if len(bm.verts) < 4:
            bm.free(); return None
    bmesh.ops.dissolve_degenerate(bm, dist=2e-6, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if len(bm.faces) < 4:
        bm.free(); return None
    # 1) split long edges of the cut faces (boundary verts shared with the outer skin / other cut faces)
    cut_faces = [f for f in bm.faces if f[lay_cut] > 0.5]
    edges = {e for f in cut_faces for e in f.edges}
    for e in list(edges):
        n = int(e.calc_length() / L)
        if n < 1:
            continue
        frm, far = e.verts[0], e.verts[1]
        cur = e
        for k in range(n):
            _ne, nv = bmesh.utils.edge_split(cur, frm, 1.0 / (n + 1 - k))
            nxt = [ed for ed in nv.link_edges if ed.other_vert(nv) is far]
            if not nxt:
                break
            cur, frm = nxt[0], nv
    # 2) re-mesh every cut face with interior points
    for f in [f for f in bm.faces if f[lay_cut] > 0.5]:
        _remesh_cut_face(bm, f, L, rnd, lay_cut, lay_pid)
    # 3) bend: every vertex on a fracture face moves by the shared field
    lay_rd = bm.verts.layers.float.new("rd")
    lay_lp = bm.verts.layers.float_vector.new("lp")
    moved = set()
    for f in bm.faces:
        if f[lay_cut] > 0.5:
            for v in f.verts:
                if v not in moved:
                    moved.add(v)
    for v in bm.verts:
        v[lay_lp] = v.co.copy()
        v[lay_rd] = (v.co - field.impact).length
    for v in moved:
        v.co += field(v.co)
    if shrink:
        cc = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        for v in bm.verts:
            v.co = cc + (v.co - cc) * (1.0 - shrink)
    # 4) triangulate what is left (outer n-gons got extra boundary verts), shading + sharp creases
    rest = [f for f in bm.faces if len(f.verts) > 3]
    if rest:
        bmesh.ops.triangulate(bm, faces=rest, quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) == 2 and lf[0][lay_pid] != lf[1][lay_pid]:
            e.smooth = False
    return bm


def seeds_clustered(size, contact_dir, n_small=20, n_mid=6, n_big=5, seed=0, r_small=0.0042):
    """Seeds: a dense cluster at the contact (small pieces), a ring of mid seeds, a few far seeds (big
    pieces).  contact_dir: unit vector (cube-local) toward the contact."""
    rnd = random.Random(seed)
    h = Vector(size) * 0.5

    def clip(p):
        return Vector((max(-h.x * 0.95, min(h.x * 0.95, p.x)), max(-h.y * 0.95, min(h.y * 0.95, p.y)),
                       max(-h.z * 0.95, min(h.z * 0.95, p.z))))
    # contact point on the box surface along contact_dir
    t = min(h[k] / abs(contact_dir[k]) for k in range(3) if abs(contact_dir[k]) > 1e-6)
    cp = contact_dir * t * 0.92
    out = []
    while len(out) < n_small:
        p = clip(cp + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * r_small)
        if all((p - q).length > 0.0016 for q in out):
            out.append(p)
    tries = 0
    while len(out) < n_small + n_mid and tries < 5000:
        tries += 1
        p = clip(Vector((rnd.uniform(-h.x, h.x), rnd.uniform(-h.y, h.y), rnd.uniform(-h.z, h.z))))
        d = (p - cp).length
        if 0.007 < d < 0.016 and all((p - q).length > 0.005 for q in out):
            out.append(p)
    tries = 0
    while len(out) < n_small + n_mid + n_big and tries < 5000:
        tries += 1
        p = clip(Vector((rnd.uniform(-h.x, h.x), rnd.uniform(-h.y, h.y), rnd.uniform(-h.z, h.z))))
        if (p - cp).length > 0.016 and all((p - q).length > 0.010 for q in out):
            out.append(p)
    return out, cp


# ------------------------------------------------------------------ trapped air
def bubble_specs(size, core_k, n_round=110, n_tube=22, n_fine=70, seed=0):
    """[(centre, axis, radius, half_len)] in cube-local metres. Real cubes: air is pushed to the centre as
    the cube freezes from outside in -> a cloud of fine bubbles round the milky core, medium round
    bubbles, and radial tube bubbles (streamers) pointing at the core."""
    rnd = random.Random(seed)
    h = Vector(size) * 0.5
    ce = Vector((size[0] * core_k[0], size[1] * core_k[1], size[2] * core_k[2]))
    out = []
    for _ in range(n_fine):              # fine halo just outside the cloudy core
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        s = rnd.uniform(1.05, 1.9)
        p = Vector((d.x * ce.x, d.y * ce.y, d.z * ce.z)) * s
        out.append((p, d, rnd.uniform(0.00010, 0.00022), 0.0))
    for _ in range(n_round):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        u = rnd.random() ** 0.8
        s = 1.2 + u * 2.4
        p = Vector((d.x * ce.x, d.y * ce.y, d.z * ce.z)) * s
        r = math.exp(rnd.uniform(math.log(0.00025), math.log(0.00095)))
        out.append((p, d, r, 0.0))
    for _ in range(n_tube):              # radial streamers (0.4-0.5 mm thick, 2-3 mm long)
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        s = rnd.uniform(1.5, 2.6)
        p = Vector((d.x * ce.x, d.y * ce.y, d.z * ce.z)) * s
        r = rnd.uniform(0.00040, 0.00050)
        out.append((p, d, r, rnd.uniform(0.0010, 0.0015) - r))
    res = []
    for p, d, r, hl in out:
        ext = r + hl
        if all(abs(p[k]) < h[k] - ext - 0.0012 for k in range(3)):
            res.append((p, d, r, hl))
    return res


def bubble_cell(spec, seeds, margin):
    """(cell index, spec shrunk to fit) for the Voronoi cell that holds the bubble centre, keeping `margin`
    to every bisector (fracture faces are bent by up to ~0.5 mm).  Tube bubbles are shortened, round ones
    shrunk; returns (None, None) if not even a 0.12 mm bubble fits."""
    p, d, r, hl = spec
    i = min(range(len(seeds)), key=lambda k: (seeds[k] - p).length)
    si = seeds[i]
    room = 1e9
    for j, o in enumerate(seeds):
        if j == i:
            continue
        n = o - si
        if n.length < 1e-9:
            continue
        n.normalize()
        room = min(room, (o + si).dot(n) * 0.5 - p.dot(n) - margin)
    if room < 0.00012:
        return None, None
    hl = max(0.0, min(hl, room - r))
    r = min(r, room)
    return i, (p, d, r, hl)


def big_bubbles(size, core_k, seeds, n=20, r_rng=(0.0007, 0.0013), margin=0.0013, seed=0, tries=4000):
    """n large trapped-air bubbles (0.7-1.3 mm radius: the ones you actually see in a freezer cube, a
    few px at 480x270) placed only where they fit whole inside one Voronoi cell (margin to every bent
    fracture face) and inside the cube; kept off the core centre (s >= 1.25 core radii) so none sits
    dead-centre behind the cloud.  Returns [(cell, spec)]."""
    rnd = random.Random(seed)
    h = Vector(size) * 0.5
    ce = Vector((size[0] * core_k[0], size[1] * core_k[1], size[2] * core_k[2]))
    out = []
    for _ in range(tries):
        if len(out) >= n:
            break
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        p = Vector((d.x * ce.x, d.y * ce.y, d.z * ce.z)) * rnd.uniform(1.25, 2.5)
        r = rnd.uniform(*r_rng)
        if not all(abs(p[k]) < h[k] - r - 0.0022 for k in range(3)):
            continue
        if any((p - q[1][0]).length < r + q[1][2] + 0.0008 for q in out):
            continue
        i = min(range(len(seeds)), key=lambda k: (seeds[k] - p).length)
        if _room(p, seeds, i, size) - margin < r:
            continue
        out.append((i, (p, d, r, 0.0)))
    return out


def _room(p, seeds, i, size, bevel=0.0035):
    """Free distance from p to the bisectors of cell i and to the cube faces."""
    si = seeds[i]
    room = min(size[k] * 0.5 - abs(p[k]) - 0.4 * bevel for k in range(3))
    for j, o in enumerate(seeds):
        if j == i:
            continue
        n = o - si
        if n.length < 1e-9:
            continue
        n.normalize()
        room = min(room, (o + si).dot(n) * 0.5 - p.dot(n))
    return room


def cracks_bm(seeds, i, size, rnd, n=2, margin=0.0013, gap=0.00003):
    """Internal crack sheets of cell i (cube-local metres): irregular discs, a thin closed air slab each
    (an un-separated fracture: silvery total-internal-reflection plane inside the piece)."""
    si = seeds[i]
    bm = bmesh.new()
    made = 0
    for _ in range(n * 12):
        if made >= n:
            break
        c = si + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * 0.0015
        nrm = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        u = nrm.orthogonal().normalized(); w = nrm.cross(u)
        R = rnd.uniform(0.0016, 0.0042)
        seg = 18
        ph = rnd.uniform(0, 6.3)
        rim = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            rr = R * (0.62 + 0.38 * (0.5 + 0.5 * math.sin(3 * a + ph)) * rnd.uniform(0.75, 1.0))
            rim.append(c + (u * math.cos(a) + w * math.sin(a)) * rr)
        if min(_room(p, seeds, i, size) for p in rim + [c]) < margin:
            continue
        top = [bm.verts.new(p + nrm * gap) for p in rim]
        bot = [bm.verts.new(p - nrm * gap) for p in rim]
        bm.faces.new(top); bm.faces.new(bot[::-1])
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((top[k], bot[k], bot[k2], top[k2]))
        made += 1
    if not made:
        bm.free(); return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bubbles_bm(specs, offset=Vector()):
    bm = bmesh.new()
    for p, d, r, hl in specs:
        geom = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=7, radius=1.0)
        vs = geom["verts"]
        q = d.to_track_quat("Z", "Y").to_matrix()
        for v in vs:
            z = v.co.z
            loc = Vector((v.co.x * r, v.co.y * r, z * (r + hl)))
            v.co = q @ loc + p - offset
    for f in bm.faces:
        f.smooth = True
    return bm


# ------------------------------------------------------------------ materials
def _n(nt, kind, **inp):
    n = nt.nodes.new(kind)
    for k, v in inp.items():
        n.inputs[k].default_value = v
    return n


def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _maprange(nt, x, a, b, c=0.0, d=1.0, smooth=True):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
    n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b
    n.inputs["To Min"].default_value = c; n.inputs["To Max"].default_value = d
    nt.links.new(x, n.inputs["Value"])
    return n.outputs["Result"]


def _attr(nt, name):
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = name; a.attribute_type = "GEOMETRY"
    return a


def depth_escape(m, max_depth=3.5):
    """Same trick as s06: past `max_depth` transmission bounces the ice turns into a clear Transparent
    BSDF so deep paths see the set instead of dying black."""
    nt = m.node_tree; L = nt.links.new
    out = nt.nodes["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket
    lp = nt.nodes.new("ShaderNodeLightPath")
    gt = _math(nt, "GREATER_THAN", lp.outputs["Transmission Depth"], max_depth)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    L(gt, mx.inputs[0]); L(src, mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs["Surface"])
    return m


def mat_shard(name="MAT_S7_IceShard", frost=0.80, haze=0.20, rib=1.0, crush=0.8, crush_cap=0.5, rib_period=0.0013,
              patch=(0.43, 0.63), patch_scale=120.0, frost_bump=0.8, rib_dist=0.00006, chip=0.0, max_depth=3.5):
    """Clear ice. Fracture faces (attr cut=1): glass-fresh, roughness ~0.01, conchoidal rib rings around
    the impact (attr rd) + a translucent white crushed zone within ~3 mm of it (capped, never paper-
    opaque). Outer faces (cut=0): the frozen skin of a freezer cube: an even frosted haze (rougher,
    milky-translucent) plus 2-4 mm patches of white rime crystals -> matte white skin next to clear,
    glossy fracture faces (the main cue that says ice, not glass).
    chip > 0: extra even micro-crack whitening on every face (small crushed chips scatter white)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.97, 0.99, 1.0, 1)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = IOR_ICE
    cut = _attr(nt, "cut").outputs["Fac"]
    rd = _attr(nt, "rd").outputs["Fac"]
    lpa = _attr(nt, "lp").outputs["Vector"]
    outer = _math(nt, "SUBTRACT", 1.0, cut)
    # ---- frost mask on the outer skin (cube-local coords: the pattern stays put through the swap)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = patch_scale
    nz.inputs["Detail"].default_value = 5.0; nz.inputs["Roughness"].default_value = 0.62
    L(lpa, nz.inputs["Vector"])
    pm = _maprange(nt, nz.outputs["Fac"], patch[0], patch[1])
    fm = _math(nt, "MULTIPLY", pm, outer)
    # crystals: voronoi cells ~0.35 mm, F1 distance as height
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 2900.0
    L(lpa, vo.inputs["Vector"])
    vo2 = N.new("ShaderNodeTexVoronoi"); vo2.feature = "F1"; vo2.inputs["Scale"].default_value = 900.0
    L(lpa, vo2.inputs["Vector"])
    # ---- conchoidal ribs: rings around the impact, wobbled by noise, only on fracture faces
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 160.0; nz2.inputs["Detail"].default_value = 2.0
    L(lpa, nz2.inputs["Vector"])
    ph = _math(nt, "ADD", _math(nt, "MULTIPLY", rd, 2 * math.pi / rib_period), _math(nt, "MULTIPLY", nz2.outputs["Fac"], 5.0))
    ring = _math(nt, "SINE", ph)
    fade = _maprange(nt, rd, 0.0, 0.020, 1.0, 0.45)                 # ribs strongest near the origin
    rib_h = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ring, cut), _math(nt, "MULTIPLY", fade, rib))
    # hackle: fine noise streaks on the fracture face
    nz3 = N.new("ShaderNodeTexNoise"); nz3.inputs["Scale"].default_value = 900.0; nz3.inputs["Detail"].default_value = 1.0
    L(lpa, nz3.inputs["Vector"])
    rib_h = _math(nt, "ADD", rib_h, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", nz3.outputs["Fac"], cut), 0.4))
    bp1 = N.new("ShaderNodeBump"); bp1.inputs["Strength"].default_value = 1.0
    bp1.inputs["Distance"].default_value = rib_dist
    L(rib_h, bp1.inputs["Height"])
    # frost bump on the skin
    fh = _math(nt, "ADD", _math(nt, "MULTIPLY", vo.outputs["Distance"], 1.0), _math(nt, "MULTIPLY", vo2.outputs["Distance"], 0.6))
    fh = _math(nt, "MULTIPLY", fh, _math(nt, "ADD", 0.35, fm))
    fh = _math(nt, "MULTIPLY", fh, outer)
    bp2 = N.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = frost_bump
    bp2.inputs["Distance"].default_value = 0.00006
    L(fh, bp2.inputs["Height"]); L(bp1.outputs["Normal"], bp2.inputs["Normal"])
    L(bp2.outputs["Normal"], b.inputs["Normal"])
    # roughness: fracture 0.008, frozen skin 0.16 (frosted) -> 0.35 under rime
    rough = _math(nt, "ADD", 0.008, _math(nt, "MULTIPLY", outer, _math(nt, "ADD", 0.15, _math(nt, "MULTIPLY", fm, 0.20))))
    L(rough, b.inputs["Roughness"])
    # ---- crushed zone at the contact: fracture faces within ~3 mm of the impact go milky (micro-cracked)
    cz = _math(nt, "MULTIPLY", _maprange(nt, rd, 0.0032, 0.0012), cut)
    nz4 = N.new("ShaderNodeTexNoise"); nz4.inputs["Scale"].default_value = 500.0; nz4.inputs["Detail"].default_value = 3.0
    L(lpa, nz4.inputs["Vector"])
    cz = _math(nt, "MULTIPLY", cz, _maprange(nt, nz4.outputs["Fac"], 0.35, 0.6, 0.45, 1.0))
    czc = _math(nt, "MINIMUM", _math(nt, "MULTIPLY", cz, crush), crush_cap)
    # fresh crack planes still in contact (object property "crk", keyed 1 -> 0 as the pieces separate):
    # a micro-cracked air film scatters white, so the cube whitens as it cracks and clears as it opens up
    ck = N.new("ShaderNodeAttribute"); ck.attribute_type = "OBJECT"; ck.attribute_name = "crk"
    czc = _math(nt, "ADD", czc, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ck.outputs["Fac"], cut), 0.45))
    # ---- rime / crush layer: white, rough, translucent (light passes, it is ice not paint)
    rime = N.new("ShaderNodeBsdfPrincipled")
    rime.inputs["Base Color"].default_value = (0.95, 0.96, 0.975, 1)
    rime.inputs["Roughness"].default_value = 0.6
    rime.inputs["Subsurface Weight"].default_value = 0.55
    rime.inputs["Subsurface Radius"].default_value = (1.0, 1.0, 1.0)
    rime.inputs["Subsurface Scale"].default_value = 0.0008
    rime.inputs["Transmission Weight"].default_value = 0.25
    rime.inputs["IOR"].default_value = IOR_ICE
    L(bp2.outputs["Normal"], rime.inputs["Normal"])
    # skin coverage: an even haze (not granular) + rime patches whose crystals sparkle (granular)
    gran = _maprange(nt, vo.outputs["Distance"], 0.08, 0.40, 1.0, 0.35)
    skin = _math(nt, "ADD", haze, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fm, frost), gran))
    cov = _math(nt, "ADD", _math(nt, "MULTIPLY", skin, outer), czc)
    if chip > 0:
        nz5 = N.new("ShaderNodeTexNoise"); nz5.inputs["Scale"].default_value = 700.0; nz5.inputs["Detail"].default_value = 2.0
        L(lpa, nz5.inputs["Vector"])
        cov = _math(nt, "ADD", cov, _math(nt, "MULTIPLY", _maprange(nt, nz5.outputs["Fac"], 0.3, 0.7, 0.6, 1.2), chip))
    cov = _math(nt, "MINIMUM", cov, 0.85)
    mx = N.new("ShaderNodeMixShader")
    L(cov, mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(rime.outputs[0], mx.inputs[2])
    L(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return depth_escape(m, max_depth)


def mat_core(name="MAT_S7_IceCore", density=3.0, floor=0.35, white=0.95):
    """Cloudy core = millions of micro-bubbles: a milky white scatterer (white diffuse + white
    translucent: bright from the front AND lit through from behind, never a grey SSS marble), opacity
    densest through the middle, falling off toward the silhouette, broken into feathers that radiate
    from the centre (noise on the direction -> streaks along the rays, like the freezing front).
    `floor` keeps flat cut faces of core fragments in the shards milky instead of going see-through."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    col = (white, white * 1.005, white * 1.02, 1)
    dif = N.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value = col
    dif.inputs["Roughness"].default_value = 0.5
    trl = N.new("ShaderNodeBsdfTranslucent"); trl.inputs["Color"].default_value = col
    sc = N.new("ShaderNodeMixShader"); sc.inputs[0].default_value = 0.45
    L(dif.outputs[0], sc.inputs[1]); L(trl.outputs[0], sc.inputs[2])
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    face = _math(nt, "SUBTRACT", 1.0, lw.outputs["Facing"])
    lpa = _attr(nt, "lp").outputs["Vector"]
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 520.0; nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.65
    L(lpa, nz.inputs["Vector"])
    nrm = N.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; L(lpa, nrm.inputs[0])
    nr = N.new("ShaderNodeTexNoise"); nr.inputs["Scale"].default_value = 9.0; nr.inputs["Detail"].default_value = 4.0
    L(nrm.outputs["Vector"], nr.inputs["Vector"])
    fe = _math(nt, "ADD", _math(nt, "MULTIPLY", nz.outputs["Fac"], 0.45), _math(nt, "MULTIPLY", nr.outputs["Fac"], 0.55))
    feather = _maprange(nt, fe, 0.32, 0.60, 0.40, 1.0)
    op = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", face, feather), density, clamp=True)
    op = _math(nt, "MAXIMUM", op, _math(nt, "MULTIPLY", feather, floor))
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    L(op, mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(sc.outputs[0], mx.inputs[2])
    L(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def mat_bubble(name="MAT_S7_AirBubble", glow=0.0):
    """Air pocket inside ice: a delta dielectric with relative IOR 1/1.31 -> a clear centre and a bright
    silver total-internal-reflection rim (the look of real trapped air)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    g = N.new("ShaderNodeBsdfGlass"); g.inputs["IOR"].default_value = 1.0 / IOR_ICE
    g.inputs["Roughness"].default_value = 0.0
    g.inputs["Color"].default_value = (1, 1, 1, 1)
    out = N["Material Output"]
    if glow > 0:
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.97, 0.93, 1)
        L(_math(nt, "MULTIPLY", lw.outputs["Fresnel"], glow), em.inputs["Strength"])
        ad = N.new("ShaderNodeAddShader"); L(g.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
        L(ad.outputs[0], out.inputs["Surface"])
    else:
        L(g.outputs[0], out.inputs["Surface"])
    return m


def mat_powder(name="MAT_S7_IceDust"):
    """Ice dust grains: crushed ice scatters white (many tiny interfaces), a touch translucent."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.93, 0.95, 0.98, 1)
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Transmission Weight"].default_value = 0.35
    b.inputs["IOR"].default_value = IOR_ICE
    b.inputs["Subsurface Weight"].default_value = 0.4
    b.inputs["Subsurface Scale"].default_value = 0.0003
    return m


# ------------------------------------------------------------------ chips
def chip_mesh(name, seed, elong=1.0):
    """Small angular ice chip: convex hull of random points in a flattened ellipsoid (unit size),
    flat-shaded facets, tagged as fracture surface."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    ax = (1.0 * elong, rnd.uniform(0.55, 0.85), rnd.uniform(0.3, 0.6))
    for _ in range(rnd.randint(9, 14)):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * rnd.uniform(0.7, 1.0)
        bm.verts.new((d.x * ax[0], d.y * ax[1], d.z * ax[2]))
    res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in res["geom_interior"] if isinstance(v, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    lc = bm.faces.layers.float.new("cut"); lr = bm.verts.layers.float.new("rd")
    ll = bm.verts.layers.float_vector.new("lp")
    off = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
    for f in bm.faces:
        f[lc] = 1.0; f.smooth = False
    for v in bm.verts:
        v[lr] = 1.0; v[ll] = v.co * 0.002 + off
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me


# ------------------------------------------------------------------ ice dust point cloud
def powder(name, grains, mat, frames, T_of_f):
    """grains: [(p0, vel, td, radius, drift)] world metres, vel / drift in m per sim-frame, td = drag time
    (sim-frames).  position(T) = p0 + vel * td * (1 - exp(-T / td)) + drift * T + sag * T^2  (the dust
    brakes hard in air but the entrained air keeps carrying it, so the cloud keeps spreading and thins).
    T is a keyed GN input (sim time since the hit), so the cloud follows the speed ramp and deforms
    (Cycles motion blur)."""
    pc = bpy.data.pointclouds.new(name)
    n = len(grains)
    pc.resize(n)
    flat = lambda vs: [c for v in vs for c in v]
    pos = pc.attributes["position"]; pos.data.foreach_set("vector", flat([g[0] for g in grains]))
    if "radius" not in pc.attributes:
        pc.attributes.new("radius", "FLOAT", "POINT")
    pc.attributes["radius"].data.foreach_set("value", [g[3] for g in grains])
    a = pc.attributes.new("p0", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", flat([g[0] for g in grains]))
    a = pc.attributes.new("vel", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", flat([g[1] for g in grains]))
    a = pc.attributes.new("td", "FLOAT", "POINT"); a.data.foreach_set("value", [g[2] for g in grains])
    a = pc.attributes.new("drift", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", flat([g[4] for g in grains]))
    pc.materials.append(mat)
    o = bpy.data.objects.new(name, pc); bpy.context.scene.collection.objects.link(o)
    o.visible_shadow = False
    ng = bpy.data.node_groups.new(name + "_GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    t_in = ng.interface.new_socket("T", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; Lk = ng.links.new
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")

    def na(nm, typ):
        nn = N.new("GeometryNodeInputNamedAttribute"); nn.data_type = typ; nn.inputs["Name"].default_value = nm
        return nn.outputs["Attribute"]

    def m(op, x, y=None):
        nn = N.new("ShaderNodeMath"); nn.operation = op
        for i, v in enumerate((x, y)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                nn.inputs[i].default_value = v
            else:
                Lk(v, nn.inputs[i])
        return nn.outputs[0]

    def vm(op, x, y=None, scale=None):
        nn = N.new("ShaderNodeVectorMath"); nn.operation = op
        Lk(x, nn.inputs[0])
        if y is not None:
            Lk(y, nn.inputs[1])
        if scale is not None:
            if isinstance(scale, (int, float)):
                nn.inputs["Scale"].default_value = scale
            else:
                Lk(scale, nn.inputs["Scale"])
        return nn.outputs["Vector"]
    T = gi.outputs["T"]
    td = na("td", "FLOAT")
    k = m("MULTIPLY", td, m("SUBTRACT", 1.0, m("EXPONENT", m("DIVIDE", m("MULTIPLY", T, -1.0), td))))
    p = vm("ADD", na("p0", "FLOAT_VECTOR"), vm("SCALE", na("vel", "FLOAT_VECTOR"), scale=k))
    p = vm("ADD", p, vm("SCALE", na("drift", "FLOAT_VECTOR"), scale=T))
    sag = N.new("FunctionNodeInputVector"); sag.vector = (0.0, 0.0, -0.0000016)
    p = vm("ADD", p, vm("SCALE", sag.outputs[0], scale=m("MULTIPLY", T, T)))
    sp = N.new("GeometryNodeSetPosition")
    Lk(gi.outputs["Geometry"], sp.inputs["Geometry"]); Lk(p, sp.inputs["Position"])
    Lk(sp.outputs[0], go.inputs[0])
    md = o.modifiers.new("Dust", "NODES"); md.node_group = ng
    sock = getattr(md.properties.inputs, t_in.identifier)
    for f in frames:
        sock.value = T_of_f(f); sock.keyframe_insert("value", frame=f)
    if o.animation_data and o.animation_data.action:
        for fc in lib._fcurves(o.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    return o
