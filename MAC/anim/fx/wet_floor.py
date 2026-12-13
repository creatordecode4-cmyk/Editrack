"""Wet studio floor for the end card (shot 13, fix item 22).

The base blend's glossy warm floor (MAT_Floor_Obsidian: rough 0.11-0.17 dielectric) blurs every
reflection into a smear, so a can standing on the podium never shows a readable mirror image. A wet
floor is physically a thin water skin over the stone/resin:
  - the WATER surface is a perfectly smooth dielectric (IOR 1.333): Principled COAT, roughness 0,
    so its reflection is a deterministic mirror (no path-traced glossy noise at 8 spp) whose strength
    follows Fresnel (~2 % looking straight down, 40-70 % at the grazing angles of a low camera);
  - the floor UNDER the water is darker and a touch more saturated (wet albedo) and its own
    specular is almost gone (resin-to-water interface, relative IOR ~1.1 -> F0 < 0.5 %), so the
    old rough smear does not double the crisp reflection;
  - standing water is never optically flat over metres: a very low-frequency, very low-amplitude
    coat normal lets long verticals in the reflection breathe a little (no "black mirror" CG look),
    plus a faint large-scale variation in how wet the floor is (water film thickness) that shows
    only as a slow change of reflection strength, never as an edge (calm MG text zones).
The material is shot-local (a copy assigned to SET_Floor), so other shots keep the approved floor.
"""
import bpy

import lib


def make_wet(floor_obj, wet_dark=0.85, wet_sat=1.12, base_spec=0.12, undulation=0.0035, film=(0.80, 1.0),
             relief=0.0, relief_scale=200.0, name="MAT_Floor_Wet"):
    src = floor_obj.active_material
    m = src.copy(); m.name = name
    floor_obj.data = floor_obj.data.copy()
    floor_obj.data.materials.clear(); floor_obj.data.materials.append(m)
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = [n for n in N if n.bl_idname == "ShaderNodeBsdfPrincipled"][0]
    # wet albedo: darker, slightly more saturated (light is trapped in the water layer)
    r, g, bb, a = b.inputs["Base Color"].default_value
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * bb
    col = [max(0.0, lum + (c - lum) * wet_sat) * wet_dark for c in (r, g, bb)]
    b.inputs["Base Color"].default_value = (*col, a)
    b.inputs["Specular IOR Level"].default_value = base_spec        # stone/resin under water barely reflects
    # water skin = clear coat
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.0
    b.inputs["Coat IOR"].default_value = 1.333
    if "Coat Tint" in b.inputs:
        b.inputs["Coat Tint"].default_value = (1.0, 1.0, 1.0, 1.0)
    # large slow undulation of the water surface (object space of the 48 m floor plane: 1 unit = 6 m after the
    # x12 scale... use world-ish position via Generated? keep Object coords, scaled to ~0.7 m features)
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18.0   # object units (x12 floor) -> ~0.9 m cells
    nz.inputs["Detail"].default_value = 1.0; nz.inputs["Roughness"].default_value = 0.4
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = undulation
    L.new(nz.outputs["Fac"], bump.inputs["Height"])
    if relief > 0:
        # the film follows the floor's own relief (trowelled resin). Keep it LARGE and SHALLOW (scale ~60-80 =
        # 15-20 cm cells, <= 0.0002): long reflections then waver coherently. Small cells (scale 200 = 6 cm)
        # break reflected horizontals into an oily, glitchy smear.
        nz3 = N.new("ShaderNodeTexNoise"); nz3.inputs["Scale"].default_value = relief_scale
        nz3.inputs["Detail"].default_value = 2.0; nz3.inputs["Roughness"].default_value = 0.45
        L.new(tc.outputs["Object"], nz3.inputs["Vector"])
        b2 = N.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = 1.0
        b2.inputs["Distance"].default_value = relief
        L.new(nz3.outputs["Fac"], b2.inputs["Height"]); L.new(bump.outputs["Normal"], b2.inputs["Normal"])
        bump = b2
    L.new(bump.outputs["Normal"], b.inputs["Coat Normal"])
    # water-film thickness: a very slow (~2 m) variation of the water skin's weight -> the reflection is a
    # little stronger in the deeper sheets and softer where the floor is only damp; no edges anywhere
    if film:
        nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 6.0
        nz2.inputs["Detail"].default_value = 0.0
        L.new(tc.outputs["Object"], nz2.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.35
        mr.inputs["From Max"].default_value = 0.65
        mr.inputs["To Min"].default_value = film[0]; mr.inputs["To Max"].default_value = film[1]
        L.new(nz2.outputs["Fac"], mr.inputs["Value"]); L.new(mr.outputs["Result"], b.inputs["Coat Weight"])
    return m


def podium_foot(ctx, pod_r, name="FX_S13_PodiumFootMeniscus"):
    """Water fillet where the wet floor meets the podium's foot (thin bright meniscus line + its
    reflection), same water film shader as the podium puddle."""
    from fx import wet_stone
    mat = wet_stone.mat_wet_film(name + "_MAT", contact=None, near=None)
    return wet_stone.add_meniscus(ctx, 0.0002, pod_r, mat, name=name, tube=0.0016)


def floor_fill(ctx, floor_obj, energy=60.0, loc=(-0.6, -0.4, 2.2), size=(3.0, 3.0), color=(1.0, 0.93, 0.86),
               extra_receivers=(), name="LGT_S13_FloorFill"):
    """Big soft ceiling bounce over the set, light-linked to the floor (+ extra_receivers, i.e. the podium,
    so it never renders darker than the floor beside it; the can keeps the approved hero rig). High overhead, so from a low camera its mirror image in the wet floor lies far
    outside the frame; it is also kept out of glossy rays so no wet-floor reflection can catch it."""
    from mathutils import Vector
    ld = bpy.data.lights.new(name, "AREA"); ld.shape = "RECTANGLE"
    ld.size, ld.size_y = size; ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); ctx.sc.collection.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (0.0, 0.0, 0.0)              # straight down
    o.visible_camera = False; o.visible_glossy = False
    col = bpy.data.collections.new(name + "_Receivers"); col.objects.link(floor_obj)
    for ob in extra_receivers:          # the podium (+ its water fillet) sits in the same room light as the floor
        if ob is not None and ob.name not in col.objects:
            col.objects.link(ob)
    o.light_linking.receiver_collection = col
    return o
