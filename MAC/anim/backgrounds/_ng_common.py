"""Shared helpers + node groups for the round-3 background sets (the registry skips names starting with '_').

    from ._ng_common import beat, emitter_vis, no_light_sampling, G, window_calm, bead_glass, prelit_ice, \
        citrus_slice

beat(k)            global frame of music beat k (128 BPM, drop at f361): 361 + 14.0625 k
emitter_vis(o)     a seen-never-sampled emitter: camera / glossy / transmission on, diffuse / shadow off,
                   emission_sampling 'NONE' on all its materials (adds no light-sampling noise)
G(node_tree)       tiny node-math builder (math, vmath, maprange, mix, gauss, keyed Value nodes, soft clips)
window_calm(g, ..) 0..1 socket that is 1 inside a screen rectangle (Window coords): multiply an animated
                   term by (1 - calm) to keep an MG text zone quiet
Node groups (built once per blend, reused by every material that asks):
  NG_BeadGlass     condensation beads on back-lit frosted glass. In: Coord (object space, metres; x across,
                   y up), BeadScale (cells / m), Rmin, Rmax (m), Keep (0..1 share of cells WITHOUT a bead),
                   Cresc, CoreAmt, Rim (lens terms), Grain (+/- frost grain), TrailMask, TrailAmt.
                   Out: Factor (1 + bead lens + grain, wiped and lifted where TrailMask), Delta (bead term
                   only), Core (bead body mask).  A bead focuses the back-light: bright crescent LOW in the
                   bead, slightly lifted core, darker meniscus rim.
  NG_PrelitIce     pre-lit cast ice / glass block. In: Coord, Scale, Clarity (0 frosted .. 1 clear), Glow.
                   Out: Factor (multiplier for an emission colour), Veins (0..1 crackle mask).
  NG_CitrusSlice   citrus wheel seen face-on. In: Coord (slice-local metres, slice in the x-y plane),
                   Radius (m), Segments, Rot (rad). Out: Color (linear, pale back-lit pulp/pith/rind),
                   Mask (1 inside the wheel).
All three are 2D / object space so they never swim when the camera moves.
"""
import math

import bpy


def beat(k):
    return 361 + 14.0625 * k


def no_light_sampling(m):
    if hasattr(m, "emission_sampling"):
        m.emission_sampling = "NONE"
    else:
        m.cycles.emission_sampling = "NONE"


def emitter_vis(o, glossy=True, transmission=True):
    o.visible_camera = True; o.visible_glossy = glossy; o.visible_transmission = transmission
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
    for m in o.data.materials:
        if m is not None:
            no_light_sampling(m)


def fcurves(id_):
    ad = id_.animation_data
    if not ad or not ad.action:
        return []
    try:
        out = []
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
        return out
    except AttributeError:
        return list(ad.action.fcurves)


class G:
    """Tiny node-graph builder for shader math (works on material trees and node-group trees)."""

    def __init__(self, nt):
        self.nt = nt; self.N = nt.nodes; self.L = nt.links

    def _in(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.L.new(v, sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, c=None, clamp=False):
        n = self.N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        self._in(n.inputs[0], a); self._in(n.inputs[1], b)
        if c is not None:
            self._in(n.inputs[2], c)
        return n.outputs[0]

    def add(self, a, b):
        return self.math("ADD", a, b)

    def mul(self, a, b):
        return self.math("MULTIPLY", a, b)

    def sub(self, a, b):
        return self.math("SUBTRACT", a, b)

    def vmath(self, op, a, b=(0, 0, 0), scale=None):
        n = self.N.new("ShaderNodeVectorMath"); n.operation = op
        self._in(n.inputs[0], a); self._in(n.inputs[1], b)
        if scale is not None:
            self._in(n.inputs["Scale"], scale)
        return n.outputs["Vector"] if op not in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else n.outputs["Value"]

    def scale(self, vec, s):
        return self.vmath("SCALE", vec, scale=s)

    def maprange(self, v, f0, f1, t0=0.0, t1=1.0, interp="LINEAR"):
        n = self.N.new("ShaderNodeMapRange"); n.interpolation_type = interp; n.clamp = True
        self._in(n.inputs[0], v); self._in(n.inputs[1], f0); self._in(n.inputs[2], f1)
        self._in(n.inputs[3], t0); self._in(n.inputs[4], t1)
        return n.outputs[0]

    def mix(self, a, b, t):
        return self.vmath("ADD", a, self.scale(self.vmath("SUBTRACT", b, a), t))

    def lerp(self, a, b, t):
        return self.add(a, self.mul(self.sub(b, a), t))

    def gauss1(self, x, cx, sx):
        a = self.math("DIVIDE", self.sub(x, cx), sx)
        return self.math("EXPONENT", self.mul(self.mul(a, a), -1.0))

    def gauss(self, x, cx, sx, y, cy, sy):
        a = self.math("DIVIDE", self.sub(x, cx), sx)
        b = self.math("DIVIDE", self.sub(y, cy), sy)
        s = self.add(self.mul(a, a), self.mul(b, b))
        return self.math("EXPONENT", self.mul(s, -1.0))

    def sep(self, v):
        n = self.N.new("ShaderNodeSeparateXYZ"); self.L.new(v, n.inputs[0])
        return n.outputs["X"], n.outputs["Y"], n.outputs["Z"]

    def comb(self, x, y, z=0.0):
        n = self.N.new("ShaderNodeCombineXYZ")
        self._in(n.inputs[0], x); self._in(n.inputs[1], y); self._in(n.inputs[2], z)
        return n.outputs[0]

    def noise(self, vec, scale, detail=2.0, rough=0.5):
        n = self.N.new("ShaderNodeTexNoise")
        self._in(n.inputs["Scale"], scale); self._in(n.inputs["Detail"], detail)
        self._in(n.inputs["Roughness"], rough)
        self._in(n.inputs["Vector"], vec)
        return n.outputs["Fac"]

    def value(self, name, keys, interp="LINEAR"):
        """Value node keyed on GLOBAL frames [(frame, value)]. Returns its output socket."""
        n = self.N.new("ShaderNodeValue"); n.name = name; n.label = name
        for f, v in keys:
            n.outputs[0].default_value = v
            n.outputs[0].keyframe_insert("default_value", frame=f)
        path = f'nodes["{name}"].outputs[0].default_value'
        for fc in fcurves(self.nt):
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    kp.interpolation = interp
        return n.outputs[0]

    def soft_clip_hue(self, col, knee, top):
        """Hue-preserving soft shoulder: the max channel rolls off from `knee` toward `top` and all three
        channels are scaled by the same ratio (no channel flattens, so bright warm stays warm)."""
        sx = self.N.new("ShaderNodeSeparateColor"); self.L.new(col, sx.inputs[0])
        m = self.math("MAXIMUM", self.math("MAXIMUM", sx.outputs[0], sx.outputs[1]), sx.outputs[2])
        w = top - knee
        over = self.math("MAXIMUM", self.sub(m, knee), 0.0)
        roll = self.mul(self.sub(1.0, self.math("EXPONENT", self.mul(self.math("DIVIDE", over, w), -1.0))), w)
        m2 = self.add(self.math("MINIMUM", m, knee), roll)
        return self.scale(col, self.math("DIVIDE", m2, self.math("MAXIMUM", m, 1e-5)))

    def group(self, ng, **inputs):
        n = self.N.new("ShaderNodeGroup"); n.node_tree = ng
        for k, v in inputs.items():
            self._in(n.inputs[k], v)
        return n


def window_calm(g, x0, y0, x1, y1, feather=0.04):
    """1 inside the screen rectangle [x0,x1] x [y0,y1] (Window coords, y up), feathered; 0 outside."""
    tc = g.N.new("ShaderNodeTexCoord")
    wx, wy, _ = g.sep(tc.outputs["Window"])
    fx = g.mul(g.maprange(wx, x0 - feather, x0), g.maprange(wx, x1, x1 + feather, 1.0, 0.0))
    fy = g.mul(g.maprange(wy, y0 - feather, y0), g.maprange(wy, y1, y1 + feather, 1.0, 0.0))
    return g.mul(fx, fy)


# ------------------------------------------------------------------ node groups
def _new_group(name, inputs, outputs):
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    for nm, typ, dv in inputs:
        s = ng.interface.new_socket(nm, in_out="INPUT", socket_type=typ)
        if dv is not None:
            s.default_value = dv
    for nm, typ in outputs:
        ng.interface.new_socket(nm, in_out="OUTPUT", socket_type=typ)
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    return ng, gi.outputs, go.inputs


def ng_bead_glass():
    ng = bpy.data.node_groups.get("NG_BeadGlass")
    if ng is not None:
        return ng
    F = "NodeSocketFloat"
    ng, I, O = _new_group("NG_BeadGlass", [
        ("Coord", "NodeSocketVector", None), ("BeadScale", F, 22.0), ("Rmin", F, 0.008), ("Rmax", F, 0.016),
        ("Keep", F, 0.18), ("Cresc", F, 0.25), ("CoreAmt", F, 0.0), ("Rim", F, 0.15), ("Grain", F, 0.04),
        ("TrailMask", F, 0.0), ("TrailAmt", F, 0.12)],
        [("Factor", F), ("Delta", F), ("Core", F)])
    g = G(ng)
    cx, cy, _ = g.sep(I["Coord"])
    vo = g.N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "2D"; vo.feature = "F1"
    vo.inputs["Randomness"].default_value = 1.0
    g.L.new(I["BeadScale"], vo.inputs["Scale"])
    g.L.new(g.comb(cx, cy, 0.0), vo.inputs["Vector"])
    d = g.math("DIVIDE", vo.outputs["Distance"], I["BeadScale"])
    _, py, _ = g.sep(vo.outputs["Position"])
    py = g.math("DIVIDE", py, I["BeadScale"])
    cs = g.N.new("ShaderNodeSeparateColor"); g.L.new(vo.outputs["Color"], cs.inputs[0])
    r = g.lerp(I["Rmin"], I["Rmax"], g.mul(cs.outputs[0], cs.outputs[0]))      # mostly small, a few big
    on = g.math("GREATER_THAN", cs.outputs[1], I["Keep"])
    core = g.maprange(d, g.mul(r, 0.6), r, 1.0, 0.0, "SMOOTHSTEP")
    rim = g.mul(g.maprange(d, g.mul(r, 0.6), r), g.maprange(d, r, g.mul(r, 1.2), 1.0, 0.0))
    cresc = g.mul(core, g.maprange(g.sub(py, cy), 0.0, r))                       # low in the bead
    delta = g.add(g.add(g.mul(cresc, I["Cresc"]), g.mul(core, I["CoreAmt"])), g.mul(rim, g.mul(I["Rim"], -1.0)))
    delta = g.mul(delta, on)
    nz = g.noise(I["Coord"], 60.0, 6.0)
    grain = g.mul(g.sub(nz, 0.5), g.mul(I["Grain"], 2.0))
    dry = g.sub(1.0, I["TrailMask"])
    fac = g.add(g.add(1.0, g.mul(g.add(delta, grain), dry)), g.mul(I["TrailMask"], I["TrailAmt"]))
    g.L.new(fac, O["Factor"]); g.L.new(g.mul(delta, dry), O["Delta"]); g.L.new(g.mul(g.mul(core, on), dry), O["Core"])
    return ng


def bead_glass(g, coord, **kw):
    """Instance NG_BeadGlass in tree g. Returns the group node (outputs Factor / Delta / Core)."""
    return g.group(ng_bead_glass(), Coord=coord, **kw)


def ng_prelit_ice():
    ng = bpy.data.node_groups.get("NG_PrelitIce")
    if ng is not None:
        return ng
    F = "NodeSocketFloat"
    ng, I, O = _new_group("NG_PrelitIce", [
        ("Coord", "NodeSocketVector", None), ("Scale", F, 18.0), ("Clarity", F, 0.5), ("Glow", F, 0.25)],
        [("Factor", F), ("Veins", F)])
    g = G(ng)
    vo = g.N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "3D"; vo.feature = "DISTANCE_TO_EDGE"
    g.L.new(I["Coord"], vo.inputs["Vector"]); g.L.new(I["Scale"], vo.inputs["Scale"])
    veins = g.maprange(vo.outputs["Distance"], 0.0, 0.06, 1.0, 0.0, "SMOOTHSTEP")
    cloud = g.noise(I["Coord"], g.mul(I["Scale"], 0.25), 4.0, 0.55)
    frost = g.sub(1.0, I["Clarity"])
    # clear ice: calm, veins glint; frosted ice: cloudy, veins milky
    fac = g.add(g.add(0.85, g.mul(g.sub(cloud, 0.5), g.mul(frost, 0.30))), g.mul(veins, I["Glow"]))
    g.L.new(fac, O["Factor"]); g.L.new(veins, O["Veins"])
    return ng


def prelit_ice(g, coord, **kw):
    return g.group(ng_prelit_ice(), Coord=coord, **kw)


def ng_citrus_slice():
    ng = bpy.data.node_groups.get("NG_CitrusSlice")
    if ng is not None:
        return ng
    F = "NodeSocketFloat"
    ng, I, O = _new_group("NG_CitrusSlice", [
        ("Coord", "NodeSocketVector", None), ("Radius", F, 0.03), ("Segments", F, 10.0), ("Rot", F, 0.0)],
        [("Color", "NodeSocketColor"), ("Mask", F)])
    g = G(ng)
    x, y, _ = g.sep(I["Coord"])
    rr = g.math("DIVIDE", g.math("SQRT", g.add(g.mul(x, x), g.mul(y, y))), I["Radius"])
    ang = g.add(g.math("ARCTAN2", y, x), I["Rot"])
    seg = g.math("DIVIDE", g.mul(ang, I["Segments"]), 2 * math.pi)
    fr = g.math("ABSOLUTE", g.sub(g.math("FRACT", seg), 0.5))                       # 0.5 at membranes
    memb = g.maprange(fr, 0.40, 0.5)
    pulp_on = g.maprange(rr, 0.80, 0.78, 0.0, 1.0)
    pith = g.mul(g.maprange(rr, 0.78, 0.80), g.maprange(rr, 0.90, 0.92, 1.0, 0.0))
    rind = g.mul(g.maprange(rr, 0.90, 0.92), g.maprange(rr, 1.0, 1.02, 1.0, 0.0))
    centre = g.maprange(rr, 0.10, 0.04)
    sac = g.noise(I["Coord"], g.math("DIVIDE", 6.0, I["Radius"]), 2.0)
    pulp = g.scale((0.98, 0.66, 0.38), g.add(0.80, g.mul(sac, 0.35)))
    whitish = (0.95, 0.86, 0.72)
    col = g.vmath("ADD", g.scale(pulp, g.mul(pulp_on, g.sub(1.0, g.math("MAXIMUM", memb, centre)))),
                  g.scale(whitish, g.add(g.add(pith, g.mul(g.math("MAXIMUM", memb, centre), pulp_on)), 0.0)))
    col = g.vmath("ADD", col, g.scale((0.98, 0.55, 0.22), rind))
    mask = g.maprange(rr, 1.02, 1.0)
    g.L.new(col, O["Color"]); g.L.new(mask, O["Mask"])
    return ng


def citrus_slice(g, coord, **kw):
    return g.group(ng_citrus_slice(), Coord=coord, **kw)
