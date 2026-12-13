"""Condensation that reads at hero-turntable framing (shot 11 fix item 20).

At the shot-11 framing (can ~300 px tall at 960x540, ~150 px at the 480x270 pipeline) the macro scatter of
shots 1-3 (0.1-1.3 mm beads, uniform) is sub-pixel: in the old stills the can looked dry. Real chilled
cans on a set show a MIXED population that clusters:
  * nucleation is patchy (cold spots, handling, the fill line): a low-frequency cluster field decides where
    beads grow, so there are dense wet patches and sparser areas, never an even sandpaper;
  * where it is dense, beads have coalesced into a few big 1.6-2.6 mm drops, with a dry depletion halo
    around each and fresh small beads re-nucleating between them;
  * gravity: bigger drops sit lower on the body (they slid / merged on the way down);
  * a few drops have already run: clear, bead-free trails above them;
  * a few drops RUN during the shot (stick-slip: hold, quick slide, hold), drawing a growing wet trail.
All beads are water lenses (print_lens.mat_water_bead: delta refraction, Fresnel skin, contact rim) with an
analytic softbox window, so every big / medium bead carries a stable glint at 8 spp.
"""
import math
import random

from mathutils import Vector, noise

import lib
from shots.s01 import _drops_to_mesh, _Hash2D, _template, ldir, new_obj, parent_to_can

BODY_Z = (0.0145, 0.1150)      # straight label band of the body (CAN_Root z)


def _smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def _bead(loc, nrm, r, rnd, big):
    up = Vector((0, 0, 1))
    nrm = nrm.normalized()
    bvec = (up - nrm * up.dot(nrm)).normalized()
    sag = 0.10 + 0.55 * min(1.0, r / 0.0016)                     # big drops sag into a pear on the wall
    h = rnd.uniform(0.50, 0.62) if big else rnd.uniform(0.62, 0.82)
    return dict(p=tuple(loc), n=tuple(nrm), b=tuple(bvec), rx=r * rnd.uniform(0.94, 1.04),
                ryu=r * (1 - 0.18 * sag), ryd=r * (1 + 0.40 * sag), h=r * h, sink=r * 0.08)


def scatter(ctx, seed=31, classes=None, cluster_scale=55.0, corridors=(), z_range=BODY_Z, thin=(), name="FX_Beads"):
    """Clustered mixed-size beads on the label band. Returns {class_name: [drop dicts]}.

    classes: [(name, count, rmin, rmax, cluster_lo, halo)] placed big-first; a bead is accepted with
    probability smoothstep(cluster_lo, cluster_lo + 0.5, field) where field = clustered noise + gravity
    bias, halo = extra clearance factor (dry ring round big drops). corridors: [(deg, half_width_m, z0, z1,
    rmax_inside)] = trail paths, where only beads up to rmax_inside survive (the run swept the rest).
    thin: [(deg, half_deg, z0, z1, {class: keep_probability})] = zones kept sparser (e.g. over the logo, so
    sub-pixel beads do not break its letters into dots at the pipeline resolution)."""
    rnd = random.Random(seed)
    body = ctx.body
    R = lib.CAN_R
    circ = 2 * math.pi * R
    hsh = _Hash2D(0.0026)
    classes = classes or [("big", 110, 0.0016, 0.0028, 0.05, 1.45),
                          ("mid", 700, 0.0008, 0.0016, -0.15, 1.25),
                          ("small", 2600, 0.00028, 0.0007, -0.25, 1.10),
                          ("tiny", 3000, 0.00011, 0.00028, -0.55, 1.05)]
    off = Vector((rnd.uniform(0, 50), rnd.uniform(0, 50), rnd.uniform(0, 50)))
    out = {}

    def field(deg, z):
        a = math.radians(deg)
        # sample the noise on the cylinder itself (seamless round the can)
        p = Vector((math.cos(a) * R, math.sin(a) * R, z)) * cluster_scale + off
        n = noise.noise(p) + 0.45 * noise.noise(p * 2.3 + Vector((7.1, 3.3, 1.7)))
        g = 0.30 * (1.0 - (z - z_range[0]) / (z_range[1] - z_range[0]))      # wetter / bigger low down
        return n + g

    for cname, count, rmin, rmax, lo, halo in classes:
        lst = out.setdefault(cname, [])
        placed = tries = 0
        big = cname == "big"
        while placed < count and tries < count * 30:
            tries += 1
            r = rmin + (rmax - rmin) * (rnd.random() ** 1.7)
            deg = rnd.uniform(-180, 180)
            z = rnd.uniform(z_range[0] + r, z_range[1] - r)
            fv = field(deg, z)
            if rnd.random() > _smooth(lo, lo + 0.5, fv):
                continue
            if big and rnd.random() > 0.35 + 0.65 * (1 - (z - z_range[0]) / (z_range[1] - z_range[0])):
                continue                                               # big drops favour the lower body
            s = math.radians(deg) * R
            blocked = False
            for tdeg, thd, tz0, tz1, keep in thin:
                dd = (deg - tdeg + 180.0) % 360.0 - 180.0
                if abs(dd) < thd and tz0 < z < tz1 and rnd.random() > keep.get(cname, 1.0):
                    blocked = True; break
            for cdeg, hw, z0, z1, rmax_in in corridors:
                ds = (math.radians(deg - cdeg) + math.pi) % (2 * math.pi) - math.pi
                if abs(ds * R) < hw + r and z0 - r < z < z1 + r and r > rmax_in:
                    blocked = True; break
            if blocked or not hsh.free(s, z, r * halo, circ):
                continue
            d = ldir(deg)
            ok, loc, nrm, _ = body.ray_cast(Vector((0, 0, z)) + d * 0.06, -d)
            if not ok:
                continue
            lst.append(_bead(loc, nrm, r, rnd, big))
            hsh.add(s, z, r * halo)
            placed += 1
        print(f"[can_beads] {cname}: {placed}/{count}")
    return out


def line_corridor(ctx, groups, deg, z0, z1, hw, seed=0, step=0.0016):
    """Beads pushed aside by a running drop: small / mid beads strung along both edges of its path."""
    rnd = random.Random(seed)
    R = lib.CAN_R
    for side in (-1, 1):
        z = z0 + rnd.uniform(0, step)
        while z < z1:
            r = rnd.uniform(0.00035, 0.0009) if rnd.random() < 0.75 else rnd.uniform(0.0009, 0.0013)
            a = deg + math.degrees(side * (hw + r * 1.1 + rnd.uniform(0, 0.0005)) / R)
            d = ldir(a)
            ok, loc, nrm, _ = ctx.body.ray_cast(Vector((0, 0, z)) + d * 0.06, -d)
            if ok:
                groups["mid" if r > 0.0008 else "small"].append(_bead(loc, nrm, r, rnd, False))
            z += step * rnd.uniform(0.7, 1.6) + r
    return groups


def build_beads(ctx, groups, mats, name="FX_Beads"):
    """groups: {class: drops}; mats: {class: material}. Big/mid use a UV template (round, smooth glint),
    small/tiny an icosphere (cheap)."""
    tmpl = {"big": _template("uv", 18, 10), "mid": _template("uv", 12, 7),
            "small": _template("ico", 2, 0), "tiny": _template("ico", 1, 0)}
    objs = {}
    for cname, drops in groups.items():
        me = _drops_to_mesh(f"{name}_{cname}", drops, *tmpl.get(cname, tmpl["small"]))
        if me is None:
            continue
        o = new_obj(ctx, f"{name}_{cname}", me); lib.link(o, mats[cname]); parent_to_can(ctx, o)
        o.visible_shadow = False             # Cycles blocks shadow rays through glass (no caustics)
        objs[cname] = o
    return objs


# ---------------------------------------------------------------- trails + running drips
def _trail_mesh(name, width, taper_top=0.35, lift=0.00008, rings=24, segs=12, crown=0.00022):
    """Unit-length clear water film on the label, hanging DOWN from its origin (z in [-1, 0]); object
    scale z = trail length. One skin curved to the can (a thin film does not refract: see mat_trail),
    full width at the bottom (the drop that made it), tapering to a point-ish tip at the top.
    crown: the film is a shallow rivulet (thickest on its centre line, feathering to 0 at its edges), so
    its surface normal tilts a few degrees toward each edge: the edges of the wet path catch the softbox /
    strip at a slightly different angle than the dry label -> the path reads as a glossy channel."""
    R = lib.CAN_R
    V = []; F = []
    for i in range(rings + 1):
        vi = i / rings                                  # 0 = top, 1 = bottom
        w = width * 0.5 * (taper_top + (1 - taper_top) * vi ** 0.6)
        cz = crown * (0.45 + 0.55 * vi)                 # thicker toward the drop
        for j in range(segs + 1):
            t = (j / segs) * 2 - 1
            a = t * w / R
            rr = R + lift + cz * (1 - t * t)
            V.append((rr * math.sin(a), -rr * math.cos(a), -vi))
    nu = segs + 1
    for i in range(rings):
        for j in range(segs):
            F.append((i * nu + j, (i + 1) * nu + j, (i + 1) * nu + j + 1, i * nu + j + 1))
    import bpy
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); me.shade_smooth()
    return me


def mat_trail(name, window=None, rough=0.06, skin=0.55, wet=0.95):
    """Clear wet trail = a ~50 um water film: it does not bend the print (no lens, no refraction walls ->
    no dark outline / 'scratch'), it adds a smooth Fresnel skin over the label (a clean glossy path that
    mirrors the softbox and the strip as one continuous line) and the WET DARKENING of a satin print: the
    film index-matches the varnish micro-roughness, so less light scatters back from its surface and the
    wetted path reads a little deeper / more saturated than the dry label beside it (wet x `wet`). Keep wet
    near 1 (0.93-0.97): a satin print only deepens a few percent, a stronger value draws a dark 'scratch'
    line at the pipeline resolution."""
    import bpy
    from fx.print_lens import _window_reflection
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.333
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (wet, wet * 0.985, wet * 0.975, 1)
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = rough
    fk = N.new("ShaderNodeMath"); fk.operation = "MULTIPLY"; fk.inputs[1].default_value = skin
    L(fr.outputs[0], fk.inputs[0])
    mx = N.new("ShaderNodeMixShader"); L(fk.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1])
    L(gl.outputs[0], mx.inputs[2])
    out = mx.outputs[0]
    if window:
        out = _window_reflection(N, L, N.new("ShaderNodeNewGeometry"), fr, out, **window)
        m.cycles.emission_sampling = "NONE"
    L(out, N["Material Output"].inputs["Surface"])
    return m


def add_trail(ctx, name, deg, z_top, length, width, mat):
    """Static or growing trail film at label azimuth `deg`; returns the object (scale z = length)."""
    o = new_obj(ctx, name, _trail_mesh(name, width)); lib.link(o, mat); parent_to_can(ctx, o)
    o.rotation_euler = (0, 0, math.radians(deg))
    o.location = (0, 0, z_top)
    o.scale = (1, 1, max(length, 1e-4))
    o.visible_shadow = False
    return o


def add_old_trail(ctx, groups, name, deg, z_drop, length, r, mat, seed=0, width=1.8):
    """A drop that ran before the shot: the drop itself (added to the 'big' class) + its static trail film."""
    d = ldir(deg)
    ok, loc, nrm, _ = ctx.body.ray_cast(Vector((0, 0, z_drop)) + d * 0.06, -d)
    if ok:
        groups["big"].append(_bead(loc, nrm, r, random.Random(seed), True))
    return add_trail(ctx, name, deg, z_drop + length, length - r * 0.7, r * width, mat)


def _drip_mesh(name, r, tail=2.3):
    """A running drop: elongated teardrop water lens, full round head at the bottom, a long thinning tail
    up into its trail (local -Y = out)."""
    V, F = _template("uv", 24, 14)
    d = dict(p=(0.0, 0.0, 0.0), n=(0.0, -1.0, 0.0), b=(0.0, 0.0, 1.0), rx=r, ryu=r * tail, ryd=r * 1.02,
             h=r * 0.62, sink=r * 0.05)
    return _drops_to_mesh(name, [d], V, F)


def add_running_drip(ctx, name, deg, r, path, mat, trail_mat=None, trail_top=None, trail_w=None, tail=2.3):
    """Drop running down the label at azimuth `deg` (CAN_Root space, turns with the can).

    path: [(frame, z_centre)] stick-slip keys (repeat z for a hold). The trail film above it grows with it:
    its top stays at trail_top (where the run started, default = first z + head), its bottom follows the
    drop's tail. Returns (drop, trail)."""
    R = lib.CAN_R
    o = new_obj(ctx, name, _drip_mesh(name, r, tail)); lib.link(o, mat); parent_to_can(ctx, o)
    o.visible_shadow = False
    o.rotation_euler = (0, 0, math.radians(deg))
    n = ldir(deg)
    top = trail_top if trail_top is not None else path[0][1] + r * 1.2
    tr = None
    if trail_mat is not None:
        tr = add_trail(ctx, name + "_Trail", deg, top, 0.001, trail_w or r * 1.25, trail_mat)
    for f, z in path:
        o.location = n * R + Vector((0, 0, z)); o.keyframe_insert("location", frame=f)
        if tr is not None:
            tr.scale = (1, 1, max(1e-4, top - (z + r * tail * 0.75))); tr.keyframe_insert("scale", frame=f)
    return o, tr
