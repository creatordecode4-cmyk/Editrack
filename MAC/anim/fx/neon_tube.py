"""Real light shapes for the packshot (shot 12, fix item 21).

neon_path()        : polyline of a bent glass tube (filleted corners, no impossible sharp glass bends).
build_tube()       : the tube as a real 3D object (round section, ~5 mm), one mesh per path.
mat_neon()         : LED-neon / glass-neon tube shader. One Principled surface:
                       - unlit: milky pearl silicone/glass (so the tube is a real object before it lights),
                       - lit:   emission with a radial profile (brighter core, dimmer limbs, as a glowing gas
                                column / diffuser seen through a round tube) and a glossy clear skin that
                                catches the studio lights,
                       - a world-Z "run" mask: light travels down the tube from the apex (addressable LED
                         neon), keyed by one Value node. The emission IS the light source (mesh light,
                         light-tree sampled): it lights the floor, the podium wet top and the can rim
                         physically; nothing is faked with halo shells.
mat_channel_face() : face-lit channel-letter face (opal acrylic over LEDs): an even, clean self-glow with
                     a vertical #FAA488 -> #FFDCBA logo gradient under a thin satin clear coat. Emission is
                     a keyed multiplier (sign switches on after the letter lands).
"""
import math

import bpy
from mathutils import Vector


def _set_emission_sampling(m, mode="AUTO"):
    if hasattr(m, "emission_sampling"):
        m.emission_sampling = mode
    else:
        m.cycles.emission_sampling = mode


def neon_path(pts, fillet=0.010, seg=6):
    """Filleted polyline through pts (list of Vector): each interior corner becomes a small arc of
    radius `fillet` (glass neon / LED flex cannot take a sharp kink)."""
    pts = [Vector(p) for p in pts]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        d0 = (a - b).normalized(); d1 = (c - b).normalized()
        ang = d0.angle(d1)
        if ang < 1e-3 or ang > math.pi - 1e-3:
            out.append(b); continue
        t = fillet / math.tan(ang / 2)                  # distance from the corner to the tangent points
        t = min(t, 0.45 * (a - b).length, 0.45 * (c - b).length)
        p0 = b + d0 * t; p1 = b + d1 * t
        for k in range(seg + 1):                        # quadratic Bezier through the corner (smooth arc)
            u = k / seg
            out.append((1 - u) ** 2 * p0 + 2 * (1 - u) * u * b + u ** 2 * p1)
    out.append(pts[-1])
    return out


def build_tube(coll, name, pts, radius, mat, res=4):
    """Round tube along pts (a poly curve with a round bevel), converted to a mesh object."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p.x, p.y, p.z, 1)
    cu.bevel_depth = radius; cu.bevel_resolution = res; cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); coll.objects.link(o)
    o.data.materials.append(mat)
    return o


def mat_neon(name, color, strength, z_top, soft=0.018, unlit=(0.80, 0.74, 0.70)):
    """Returns (material, run_socket, gain_socket). run_socket: world-Z of the light front (light is on
    ABOVE it; key it from z_top down to below the floor). gain_socket: overall brightness multiplier."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*unlit, 1)
    b.inputs["Roughness"].default_value = 0.35                     # milky diffuser body
    b.inputs["Subsurface Weight"].default_value = 0.0
    b.inputs["Coat Weight"].default_value = 1.0                    # clear glass/silicone skin
    b.inputs["Coat Roughness"].default_value = 0.04
    b.inputs["Coat IOR"].default_value = 1.45
    b.inputs["Emission Color"].default_value = (*color, 1)
    # radial profile: facing = 0 on the axis, -> 1 at the limbs. core brighter, limbs ~45 %
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    prof = nt.nodes.new("ShaderNodeMapRange")
    prof.inputs["From Min"].default_value = 0.0; prof.inputs["From Max"].default_value = 1.0
    prof.inputs["To Min"].default_value = 1.0; prof.inputs["To Max"].default_value = 0.45
    nt.links.new(lw.outputs["Facing"], prof.inputs["Value"])
    # run mask on world Z (object sits at the origin)
    geo = nt.nodes.new("ShaderNodeNewGeometry"); sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sx.inputs[0])
    run = nt.nodes.new("ShaderNodeValue"); run.name = "RUN"; run.outputs[0].default_value = z_top + 0.05
    sub = nt.nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
    nt.links.new(sx.outputs["Z"], sub.inputs[0]); nt.links.new(run.outputs[0], sub.inputs[1])
    mask = nt.nodes.new("ShaderNodeMapRange"); mask.interpolation_type = "SMOOTHSTEP"
    mask.inputs["From Min"].default_value = -soft; mask.inputs["From Max"].default_value = soft
    nt.links.new(sub.outputs[0], mask.inputs["Value"])
    gain = nt.nodes.new("ShaderNodeValue"); gain.name = "GAIN"; gain.outputs[0].default_value = 1.0
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
    m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; m3.inputs[1].default_value = strength
    nt.links.new(prof.outputs["Result"], m1.inputs[0]); nt.links.new(mask.outputs["Result"], m1.inputs[1])
    nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(gain.outputs[0], m2.inputs[1])
    nt.links.new(m2.outputs[0], m3.inputs[0])
    nt.links.new(m3.outputs[0], b.inputs["Emission Strength"])
    _set_emission_sampling(m, "AUTO")
    return m, run.outputs[0], gain.outputs[0]


def mat_channel_face(name, c_bottom, c_top, z0, z1, strength, axis="Y"):
    """Opal-acrylic channel-letter face lit from inside. The logo gradient runs along OBJECT-space
    `axis` from z0 to z1 (so it rides with the letter when it moves). Returns (material, gain_socket)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.30
    b.inputs["Coat Weight"].default_value = 0.6; b.inputs["Coat Roughness"].default_value = 0.06
    tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sx.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = z0
    mr.inputs["From Max"].default_value = z1
    nt.links.new(sx.outputs[axis], mr.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*c_bottom, 1); mix.inputs["B"].default_value = (*c_top, 1)
    nt.links.new(mr.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], b.inputs["Emission Color"])
    # opal diffuser body: pale, a little of the face colour (the LEDs do the colour work)
    dim = nt.nodes.new("ShaderNodeMix"); dim.data_type = "RGBA"; dim.blend_type = "MULTIPLY"
    dim.inputs["Factor"].default_value = 1.0
    dim.inputs["B"].default_value = (0.55, 0.50, 0.47, 1)
    nt.links.new(mix.outputs["Result"], dim.inputs["A"])
    nt.links.new(dim.outputs["Result"], b.inputs["Base Color"])
    gain = nt.nodes.new("ShaderNodeValue"); gain.name = "GAIN"; gain.outputs[0].default_value = 1.0
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = strength
    nt.links.new(gain.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
    _set_emission_sampling(m, "AUTO")
    return m, gain.outputs[0]


def key_socket(sock, frames_values, interp="BEZIER"):
    """Keyframe a node socket's default_value at GLOBAL frames."""
    for f, v in frames_values:
        sock.default_value = v
        sock.keyframe_insert("default_value", frame=f)
