"""Can END (lid) finish for macro shots (phase 3, shot 1 fix item 11). Shot-local edit of MAT_Alu_Lid.

The base lid is a clean isotropic satin metal with the stamped features in one soft height map
(lid_height.png, 0.4 mm bump distance). In a 100 mm macro that reads as a chrome toy: the 0.3 mm-wide
score groove bulges like a glass tube, the double seam is a smooth chrome band, the panel has no history.
A real 202 end, seen this close:
  * double seam / chuck wall: lathe-like circumferential tooling lines from the seaming rolls and chuck,
    satin (rougher than the panel), highlights stretched across the lines (anisotropic, circumferential)
  * countersink: the same rolled ring texture, a bit smoother
  * panel: rolled sheet grain (existing anisotropy) + fine random handling micro-scratches, sparse, that
    flick in the highlights; clear-lacquer dull spots
  * score line: a crisp narrow residual groove that reads as a fine darker line (cracked coating), with the
    debossed tear panel and the raised stamped beads kept from the height map at a lower, sharper bump
All geometry stays; object coords of CAN_Body == CAN_Root metres.
"""
import math

import bpy


def lid_finish(score_bump=0.00022, scratch=1.0, seam_lines=1.0, seam_rough=(0.14, 0.44), seam_aniso=0.55,
               score_dark=0.8, scratch_density=0.55, score_rough=0.0, score_sign=1.0, line_scale=3200.0,
               line_col=0.16, crease=0.85, sink_dark=0.4, scratch_col=0.25):
    """Shot-local finish of MAT_Alu_Lid. Phase-3 round 2 (critic): the score reads as a fine DARK groove
    (darker coating crack, no roughness lift that caught the bright overhead glow and made a raised 'wire');
    the seam / chuck-wall tooling lines are coarser and modulate colour + roughness strongly enough to
    survive this shot's DOF as banding; a dark crease ring where the seam top turns down into the chuck
    wall; the countersink reads as its own darker, duller ring; micro-scratches catch more light."""
    m = bpy.data.materials["MAT_Alu_Lid"]
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = [n for n in N if n.bl_idname == "ShaderNodeBsdfPrincipled"][0]
    tc = [n for n in N if n.bl_idname == "ShaderNodeTexCoord"][0]
    img = [n for n in N if n.bl_idname == "ShaderNodeTexImage"][0]
    bump0 = [n for n in N if n.bl_idname == "ShaderNodeBump"][0]
    rmap = b.inputs["Roughness"].links[0].from_node          # existing noise -> roughness map range
    tan0 = b.inputs["Tangent"].links[0].from_node

    def math_(op, a=None, b_=None, c=None, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b_, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def mrange(v, a, b_, c=0.0, d=1.0, smooth=True):
        n = N.new("ShaderNodeMapRange")
        if smooth:
            n.interpolation_type = "SMOOTHSTEP"
        n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b_
        n.inputs["To Min"].default_value = c; n.inputs["To Max"].default_value = d
        L(v, n.inputs["Value"]); return n.outputs["Result"]

    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    cxy = N.new("ShaderNodeCombineXYZ"); L(sep.outputs["X"], cxy.inputs["X"]); L(sep.outputs["Y"], cxy.inputs["Y"])
    rl = N.new("ShaderNodeVectorMath"); rl.operation = "LENGTH"; L(cxy.outputs[0], rl.inputs[0])
    r = rl.outputs["Value"]; z = sep.outputs["Z"]
    # region masks: panel (r < 20.3 mm), countersink 20.3-22.3, chuck wall + seam (r > 22.3)
    seam = mrange(r, 0.0222, 0.0230)
    sink = math_("SUBTRACT", mrange(r, 0.0200, 0.0207), seam, clamp=True)
    panel = math_("SUBTRACT", 1.0, mrange(r, 0.0200, 0.0207))
    # ---- circumferential tooling lines: 1D noise of (r + z) -> rings on the flat crown AND the vertical walls
    s = math_("ADD", r, z)
    az = math_("ARCTAN2", sep.outputs["Y"], sep.outputs["X"])
    ring_w = N.new("ShaderNodeMath"); ring_w.operation = "MULTIPLY_ADD"
    L(az, ring_w.inputs[0]); ring_w.inputs[1].default_value = 0.0; L(s, ring_w.inputs[2])
    ln = N.new("ShaderNodeTexNoise"); ln.noise_dimensions = "1D"
    ln.inputs["Scale"].default_value = line_scale; ln.inputs["Detail"].default_value = 3.0
    ln.inputs["Roughness"].default_value = 0.7
    L(ring_w.outputs[0], ln.inputs["W"])
    ln2 = N.new("ShaderNodeTexNoise"); ln2.noise_dimensions = "1D"
    ln2.inputs["Scale"].default_value = line_scale * 4.6; ln2.inputs["Detail"].default_value = 1.0
    L(s, ln2.inputs["W"])
    rings = math_("MULTIPLY_ADD", ln2.outputs["Fac"], 0.5, ln.outputs["Fac"])     # coarse + fine lines
    rings_c = mrange(rings, 0.50, 0.95, 0.0, 1.0)
    # crease: the seam top's inner corner where it turns down into the chuck wall (r ~23.65 mm, top of wall)
    crz = mrange(z, 0.1322, 0.1330, 0.0, 1.0)
    crr = math_("SUBTRACT", mrange(r, 0.02335, 0.02355), mrange(r, 0.02378, 0.02398), clamp=True)
    crease_m = math_("MULTIPLY", crr, crz)
    # countersink trough (r 20.6-22.2 mm, below the panel): a separate, darker, duller ring
    sink_m = math_("MULTIPLY", math_("SUBTRACT", mrange(r, 0.0204, 0.0209), mrange(r, 0.0221, 0.0225), clamp=True),
                   mrange(z, 0.1287, 0.1283, 0.0, 1.0))
    # ---- random handling micro-scratches on the panel: iso-lines of strongly stretched noise, 4 headings
    scr = None
    for k, ang in enumerate((0.35, 1.35, 2.2, 2.85)):
        mr_ = N.new("ShaderNodeMapping"); mr_.inputs["Rotation"].default_value = (0.0, 0.0, ang)
        L(tc.outputs["Object"], mr_.inputs["Vector"])                 # rotate first, then stretch
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (30.0, 1500.0, 30.0)       # ~0.7 mm apart, tens of mm long
        mp.inputs["Location"].default_value = (k * 3.1, k * 1.7, 0.0)
        L(mr_.outputs["Vector"], mp.inputs["Vector"])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0
        nz.inputs["Detail"].default_value = 0.0; nz.inputs["Distortion"].default_value = 0.0
        L(mp.outputs["Vector"], nz.inputs["Vector"])
        dv = math_("ABSOLUTE", math_("SUBTRACT", nz.outputs["Fac"], 0.5))
        line = mrange(dv, 0.014, 0.0, 0.0, 1.0)          # ~0.01 mm hairline
        # sparse: only where a coarse patch noise is high (scratches cluster, most of the panel is clean)
        pm = N.new("ShaderNodeMapping"); pm.inputs["Scale"].default_value = (260.0, 260.0, 260.0)
        pm.inputs["Location"].default_value = (k * 0.7, k * 0.3, 0.0)
        L(tc.outputs["Object"], pm.inputs["Vector"])
        pn = N.new("ShaderNodeTexNoise"); pn.inputs["Scale"].default_value = 1.0; pn.inputs["Detail"].default_value = 1.0
        L(pm.outputs["Vector"], pn.inputs["Vector"])
        msk = mrange(pn.outputs["Fac"], 1.0 - scratch_density * 0.62, 0.72, 0.0, 1.0)
        one = math_("MULTIPLY", line, msk)
        scr = one if scr is None else math_("MAXIMUM", scr, one)
    scr = math_("MULTIPLY", scr, scratch)
    # ---- score groove from the stamped height map: darkest band only (cracked/dirty coating -> dark hairline)
    hv = img.outputs["Color"]
    score = mrange(hv, 0.40, 0.31, 0.0, 1.0)
    # ---- roughness: panel keeps its noise; seam/chuck/countersink get line-modulated satin; scratches rougher
    base_r = rmap.outputs["Result"]
    seam_r = mrange(rings_c, 0.0, 1.0, seam_rough[0], seam_rough[1], smooth=False)
    mix_r = N.new("ShaderNodeMix"); mix_r.data_type = "FLOAT"
    L(math_("ADD", seam, math_("MULTIPLY", sink, 0.7), clamp=True), mix_r.inputs["Factor"])
    L(base_r, mix_r.inputs["A"]); L(seam_r, mix_r.inputs["B"])
    r1 = math_("MULTIPLY_ADD", scr, 0.10, mix_r.outputs["Result"])
    r2 = math_("MULTIPLY_ADD", score, score_rough, r1)
    r2 = math_("MULTIPLY_ADD", sink_m, 0.12, r2)
    r2 = math_("MULTIPLY_ADD", crease_m, 0.25, r2)
    L(r2, b.inputs["Roughness"])
    # ---- anisotropy: circumferential (radial-Z tangent) on seam/countersink, rolled grain on the panel
    tan_c = N.new("ShaderNodeTangent"); tan_c.direction_type = "RADIAL"; tan_c.axis = "Z"
    mix_t = N.new("ShaderNodeMix"); mix_t.data_type = "VECTOR"
    L(math_("ADD", seam, sink, clamp=True), mix_t.inputs["Factor"])
    L(tan0.outputs["Tangent"], mix_t.inputs[4]); L(tan_c.outputs["Tangent"], mix_t.inputs[5])
    L(mix_t.outputs[1], b.inputs["Tangent"])
    an = mrange(math_("ADD", seam, sink, clamp=True), 0.0, 1.0, b.inputs["Anisotropic"].default_value, seam_aniso, smooth=False)
    L(an, b.inputs["Anisotropic"])
    # ---- base colour: score hairline darker (coating crack), a hint of grey in the tooling lines
    col = tuple(b.inputs["Base Color"].default_value)
    dk = math_("ADD", math_("MULTIPLY", score, score_dark),
               math_("MULTIPLY", math_("MULTIPLY", rings_c, math_("ADD", seam, math_("MULTIPLY", sink, 0.6), clamp=True)), line_col))
    dk = math_("ADD", dk, math_("MULTIPLY", crease_m, crease))
    dk = math_("ADD", dk, math_("MULTIPLY", sink_m, sink_dark))
    dk = math_("SUBTRACT", dk, math_("MULTIPLY", scr, scratch_col))          # scratches: brighter burnished lines
    k_col = math_("SUBTRACT", 1.0, math_("MINIMUM", dk, 0.9))
    cm = N.new("ShaderNodeVectorMath"); cm.operation = "SCALE"; cm.inputs[0].default_value = col[:3]
    L(k_col, cm.inputs["Scale"]); L(cm.outputs[0], b.inputs["Base Color"])
    # ---- bump: stamped map sharper/shallower (no glass-tube score), + tooling lines + scratch grooves
    bump0.inputs["Distance"].default_value = score_bump * score_sign
    bump0.inputs["Strength"].default_value = 0.6
    h2 = math_("ADD", math_("MULTIPLY", math_("MULTIPLY", rings_c, math_("ADD", seam, sink, clamp=True)), seam_lines),
               math_("MULTIPLY", scr, -1.0))
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0
    bp.inputs["Distance"].default_value = 0.000004
    L(h2, bp.inputs["Height"]); L(bp.outputs["Normal"], bump0.inputs["Normal"])
    return m
