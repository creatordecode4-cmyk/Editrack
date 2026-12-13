"""Turntable strip highlight, evaluated analytically (shot 11 fix item 20, reusable for any hero turn).

A tall, narrow white strip softbox on a big arc track (behind the camera, so it never blocks the lens)
travels round the set. Every glossy surface that faces it mirrors it: on a cylinder that is one long,
clean vertical highlight that slides across the body from one silhouette edge to the other while the
light travels, and stops at the shoulder / bottom bevel where the profile turns away (real can photos).

Why analytic (same idea as print_lens._window_reflection): a 2-3 deg wide emitter is picked by a handful
of the 8 pipeline samples only, so the path-traced card came out as a dim, noisy smear that OIDN
flattened (old s11 stills: the sweep was not readable), and the card itself showed up as a floating white
bar in the glossy floor. Here the mirror term of the strip is computed from the reflected view vector:
noise-free at 8 spp, it only exists in the materials that receive it (label, rims, water) and it cannot
leak into the locked background set or the floor.

    grp = strip_group("NG_S11_Strip")                    # one shared node group = one light
    key_sweep(grp, [(f0, az0), (f1, az1)], [(f0, 0), (f0 + 20, 1), ...])
    add_strip(mat, grp, core=..., sheen=..., ior=1.5)    # dielectric varnish / water
    add_strip(mat, grp, core=..., sheen=..., ior=None)   # metal (reflectance ~ 1)

Azimuth convention: world angle of the light seen from the can axis, measured from +Y toward +X
(radians; the camera of shots 10-13 sits near pi, i.e. on -Y).
"""
import math

import bpy


def _math(N, L, op, a, b=None, clamp=False):
    n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L(v, n.inputs[i])
    return n.outputs[0]


def strip_group(name="NG_StripSweep", width=0.050, soft=0.55, sheen_width=0.16, elev=(-0.42, 0.50),
                elev_soft=0.14):
    """Shader node group: Normal (world) -> Core, Sheen (0..1 weights of the strip's mirror image).

    width: half-width of the strip core (rad, in azimuth of the reflected ray) -> highlight width on the
    cylinder ~ R * width; soft: fraction of it that rolls off (smoothstep, no hard edge);
    sheen_width: Gaussian half-width of the broad halo that the pearl flake / brushed alu spread it into;
    elev: (low, high) of the strip in sin(elevation) of the reflected ray, elev_soft = feather of its ends.
    Two keyed values inside the group: 'Azimuth' (rad) and 'Strength' (0..1)."""
    g = bpy.data.node_groups.new(name, "ShaderNodeTree")
    g.interface.new_socket("Normal", in_out="INPUT", socket_type="NodeSocketVector")
    g.interface.new_socket("Core", in_out="OUTPUT", socket_type="NodeSocketFloat")
    g.interface.new_socket("Sheen", in_out="OUTPUT", socket_type="NodeSocketFloat")
    N = g.nodes; L = g.links.new
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    az = N.new("ShaderNodeValue"); az.name = az.label = "Azimuth"; az.outputs[0].default_value = math.pi
    st = N.new("ShaderNodeValue"); st.name = st.label = "Strength"; st.outputs[0].default_value = 1.0
    geo = N.new("ShaderNodeNewGeometry")
    ng = N.new("ShaderNodeVectorMath"); ng.operation = "SCALE"; ng.inputs["Scale"].default_value = -1.0
    L(geo.outputs["Incoming"], ng.inputs[0])
    rv = N.new("ShaderNodeVectorMath"); rv.operation = "REFLECT"
    L(ng.outputs[0], rv.inputs[0]); L(gi.outputs["Normal"], rv.inputs[1])
    rn = N.new("ShaderNodeVectorMath"); rn.operation = "NORMALIZE"; L(rv.outputs[0], rn.inputs[0])
    sx = N.new("ShaderNodeSeparateXYZ"); L(rn.outputs[0], sx.inputs[0])
    sa = _math(N, L, "SINE", az.outputs[0]); ca = _math(N, L, "COSINE", az.outputs[0])
    # a = R . (sin, cos, 0) (toward the strip), b = R . (cos, -sin, 0) (across it)
    a = _math(N, L, "ADD", _math(N, L, "MULTIPLY", sx.outputs["X"], sa), _math(N, L, "MULTIPLY", sx.outputs["Y"], ca))
    b = _math(N, L, "SUBTRACT", _math(N, L, "MULTIPLY", sx.outputs["X"], ca), _math(N, L, "MULTIPLY", sx.outputs["Y"], sa))
    dl = _math(N, L, "ABSOLUTE", _math(N, L, "ARCTAN2", b, a))
    core = N.new("ShaderNodeMapRange"); core.interpolation_type = "SMOOTHSTEP"
    core.inputs["From Min"].default_value = width; core.inputs["From Max"].default_value = width * (1 - soft)
    L(dl, core.inputs["Value"])
    q = _math(N, L, "DIVIDE", dl, sheen_width)
    sheen = _math(N, L, "EXPONENT", _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", q, q), -1.0))
    lo = N.new("ShaderNodeMapRange"); lo.interpolation_type = "SMOOTHSTEP"
    lo.inputs["From Min"].default_value = elev[0] - elev_soft; lo.inputs["From Max"].default_value = elev[0]
    L(sx.outputs["Z"], lo.inputs["Value"])
    hi = N.new("ShaderNodeMapRange"); hi.interpolation_type = "SMOOTHSTEP"
    hi.inputs["From Min"].default_value = elev[1] + elev_soft; hi.inputs["From Max"].default_value = elev[1]
    L(sx.outputs["Z"], hi.inputs["Value"])
    along = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", lo.outputs["Result"], hi.outputs["Result"]), st.outputs[0])
    L(_math(N, L, "MULTIPLY", core.outputs["Result"], along), go.inputs["Core"])
    L(_math(N, L, "MULTIPLY", sheen, along), go.inputs["Sheen"])
    return g


def key_sweep(grp, az_keys, strength_keys):
    """az_keys: [(frame, azimuth_deg)], strength_keys: [(frame, 0..1)]. Bezier (auto-clamped) = eased."""
    for nm, keys, conv in (("Azimuth", az_keys, math.radians), ("Strength", strength_keys, float)):
        sock = grp.nodes[nm].outputs[0]
        for f, v in keys:
            sock.default_value = conv(v)
            sock.keyframe_insert("default_value", frame=f)
    return grp


def _surface_link(mat):
    out = [n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output]
    out = out[0] if out else mat.node_tree.nodes["Material Output"]
    return out, out.inputs["Surface"].links[0].from_socket


def add_strip(mat, grp, core, sheen=0.0, ior=1.5, color=(1.0, 0.985, 0.965), normal=None, tint=None):
    """Add the strip's mirror image to `mat` (emission on top of its surface shader).

    core / sheen: radiance of the strip core / broad halo as seen in a perfect mirror; ior: Fresnel of the
    reflecting skin (1.5 varnish, 1.333 water) or None for metal (reflectance 1, optionally `tint`ed);
    normal: socket of the shading normal to mirror in (default: the Principled's bumped normal if any)."""
    nt = mat.node_tree; N = nt.nodes; L = nt.links.new
    out, surf = _surface_link(mat)
    gn = N.new("ShaderNodeGroup"); gn.node_tree = grp; gn.label = "StripSweep"
    if normal is None:
        pb = [n for n in N if n.bl_idname == "ShaderNodeBsdfPrincipled"]
        if pb and pb[0].inputs["Normal"].is_linked:
            normal = pb[0].inputs["Normal"].links[0].from_socket
    if normal is None:
        normal = N.new("ShaderNodeNewGeometry").outputs["Normal"]
    L(normal, gn.inputs["Normal"])
    w = _math(N, L, "ADD", _math(N, L, "MULTIPLY", gn.outputs["Core"], core),
              _math(N, L, "MULTIPLY", gn.outputs["Sheen"], sheen))
    if ior is not None:
        fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = ior
        L(normal, fr.inputs["Normal"])
        w = _math(N, L, "MULTIPLY", w, fr.outputs[0])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*(tint or color), 1)
    em.name = em.label = "StripEmission"
    L(w, em.inputs["Strength"])
    ad = N.new("ShaderNodeAddShader"); L(surf, ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
    L(ad.outputs[0], out.inputs["Surface"])
    mat.cycles.emission_sampling = "NONE"        # a reflection, never a light source (no NEE noise)
    return em
