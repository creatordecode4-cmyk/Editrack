"""Build the golden-hour classroom (headless bpy, Blender 5.3).
Units: metres. Students face +Y (chalkboard). Window wall is X=-4 (students' left).
Hero desk: last row beside the open window at (-3.15, -3.4).
Usage: python build_room.py OUT.blend
"""
import bpy, bmesh, math, random, sys
from mathutils import Vector, Euler

OUT = sys.argv[-1]
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
FPS, NF = 24, 240
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, NF

COLL = {}
def coll(name):
    if name not in COLL:
        c = bpy.data.collections.new(name); scene.collection.children.link(c); COLL[name] = c
    return COLL[name]

def link(ob, cname):
    coll(cname).objects.link(ob); return ob

# ------------------------------------------------------------------ materials
def P(m):
    return m.node_tree.nodes['Principled BSDF']

def mat(name, color, rough=0.5, metal=0.0, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = P(m)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m

def add_rough_noise(m, lo, hi, scale=6.0, detail=8):
    """Roughness variation (smudges) so nothing looks like plastic CG."""
    nt = m.node_tree; b = P(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.35; mr.inputs['From Max'].default_value = 0.65
    mr.inputs['To Min'].default_value = lo; mr.inputs['To Max'].default_value = hi
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    return nz

def add_color_variation(m, c1, c2, scale=3.0):
    nt = m.node_tree; b = P(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].position = 0.7; ramp.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])

def bump(m, strength=0.05, scale=40.0):
    nt = m.node_tree; b = P(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])

def wood_mat(name, light, dark, rough=0.45):
    m = mat(name, light, rough)
    nt = m.node_tree; b = P(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 12.0, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.5
    nz.inputs['Detail'].default_value = 6; nz.inputs['Distortion'].default_value = 1.2
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    wave = nt.nodes.new('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.bands_direction = 'Y'
    wave.inputs['Scale'].default_value = 1.5; wave.inputs['Distortion'].default_value = 6
    wave.inputs['Detail'].default_value = 4
    nt.links.new(mp.outputs['Vector'], wave.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'MULTIPLY'
    nt.links.new(wave.outputs['Fac'], mix.inputs[0]); nt.links.new(nz.outputs['Fac'], mix.inputs[1])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*dark, 1); ramp.color_ramp.elements[1].color = (*light, 1)
    ramp.color_ramp.elements[0].position = 0.05; ramp.color_ramp.elements[1].position = 0.55
    nt.links.new(mix.outputs['Value'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    add_rough_noise(m, rough - 0.12, rough + 0.15, scale=9)
    return m

def glass_mat(name):
    """Clear window glass: transparent + fresnel reflection (works in Eevee & Cycles,
    never blocks the sun, no frosted look)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.96, 0.98, 0.97, 1)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.03
    fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.5
    lp = nt.nodes.new('ShaderNodeLightPath')
    sub = nt.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'
    nt.links.new(fr.outputs['Fac'], sub.inputs[0]); nt.links.new(lp.outputs['Is Shadow Ray'], sub.inputs[1])
    cl = nt.nodes.new('ShaderNodeMath'); cl.operation = 'MULTIPLY'; cl.use_clamp = True; cl.inputs[1].default_value = 0.7
    nt.links.new(sub.outputs['Value'], cl.inputs[0])
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(cl.outputs['Value'], mx.inputs['Fac'])
    nt.links.new(tr.outputs['BSDF'], mx.inputs[1]); nt.links.new(gl.outputs['BSDF'], mx.inputs[2])
    nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    return m

M = {}
M['wall'] = mat('MAT_Wall_Plaster', (0.80, 0.77, 0.70), 0.85)
add_color_variation(M['wall'], (0.78, 0.75, 0.68), (0.83, 0.80, 0.73), 1.5); bump(M['wall'], 0.04, 60)
M['wainscot'] = mat('MAT_Wall_Wainscot', (0.62, 0.58, 0.50), 0.6); add_rough_noise(M['wainscot'], 0.45, 0.7)
M['ceiling'] = mat('MAT_Ceiling', (0.80, 0.79, 0.75), 0.9)
M['metal_paint'] = mat('MAT_Metal_Paint', (0.42, 0.45, 0.44), 0.4); add_rough_noise(M['metal_paint'], 0.3, 0.55)
M['alu'] = mat('MAT_Aluminium', (0.80, 0.80, 0.78), 0.35, 1.0); add_rough_noise(M['alu'], 0.25, 0.45)
M['desk_wood'] = wood_mat('MAT_Desk_Wood', (0.62, 0.42, 0.24), (0.38, 0.22, 0.11), 0.42)
M['chair_wood'] = wood_mat('MAT_Chair_Wood', (0.55, 0.36, 0.20), (0.32, 0.18, 0.09), 0.48)
M['board'] = mat('MAT_Chalkboard', (0.06, 0.13, 0.09), 0.8)
add_color_variation(M['board'], (0.05, 0.11, 0.08), (0.12, 0.17, 0.13), 2.0)
M['board_frame'] = wood_mat('MAT_Board_Frame', (0.45, 0.30, 0.17), (0.28, 0.17, 0.08), 0.5)
M['chalk'] = mat('MAT_Chalk', (0.85, 0.84, 0.80), 0.95)
M['glass'] = glass_mat('MAT_Glass')
M['plant'] = mat('MAT_Plant_Leaf', (0.10, 0.22, 0.06), 0.5, **{'Subsurface Weight': 0.2})
M['pot'] = mat('MAT_Terracotta', (0.55, 0.28, 0.16), 0.8)
M['book'] = [mat(f'MAT_Book_{i}', c, 0.6) for i, c in enumerate(
    [(0.45, 0.10, 0.08), (0.10, 0.22, 0.40), (0.70, 0.62, 0.40), (0.15, 0.30, 0.18), (0.75, 0.73, 0.68)])]
M['paper'] = mat('MAT_Paper', (0.82, 0.80, 0.74), 0.8)
M['fan'] = mat('MAT_Fan_White', (0.78, 0.77, 0.73), 0.35)
M['lamp'] = mat('MAT_Fluoro_Off', (0.86, 0.86, 0.84), 0.2)
M['cork'] = mat('MAT_Corkboard', (0.50, 0.34, 0.20), 0.9); bump(M['cork'], 0.15, 120)
M['locker'] = mat('MAT_Locker', (0.55, 0.58, 0.55), 0.45); add_rough_noise(M['locker'], 0.35, 0.6)

# floor: vinyl tiles + grout + glossy wax with smudges
def floor_mat():
    m = mat('MAT_Floor_Tile', (0.72, 0.69, 0.63), 0.22)
    nt = m.node_tree; b = P(m)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.offset = 0.0; br.squash = 1.0
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = 0.45; br.inputs['Row Height'].default_value = 0.45
    br.inputs['Mortar Size'].default_value = 0.004; br.inputs['Mortar Smooth'].default_value = 0.3
    br.inputs['Color1'].default_value = (0.72, 0.69, 0.63, 1); br.inputs['Color2'].default_value = (0.68, 0.65, 0.59, 1)
    br.inputs['Mortar'].default_value = (0.45, 0.42, 0.38, 1)
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.2; nz.inputs['Detail'].default_value = 10
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    dirt = nt.nodes.new('ShaderNodeMixRGB'); dirt.blend_type = 'MULTIPLY'; dirt.inputs['Fac'].default_value = 0.35
    nt.links.new(br.outputs['Color'], dirt.inputs['Color1']); nt.links.new(nz.outputs['Color'], dirt.inputs['Color2'])
    nt.links.new(dirt.outputs['Color'], b.inputs['Base Color'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 0.7
    mr.inputs['To Min'].default_value = 0.08; mr.inputs['To Max'].default_value = 0.42
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    gr = nt.nodes.new('ShaderNodeMath'); gr.operation = 'MAXIMUM'
    nt.links.new(mr.outputs['Result'], gr.inputs[0]); nt.links.new(br.outputs['Fac'], gr.inputs[1])
    nt.links.new(gr.outputs['Value'], b.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25; bp.invert = True
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
M['floor'] = floor_mat()

# ------------------------------------------------------------------ helpers
def box(name, size, loc, material, cname='SET_Room', bevel=0.004, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = ob.modifiers.new('Bevel', 'BEVEL'); bv.width = bevel; bv.segments = 2
        bv.limit_method = 'ANGLE'
    ob.data.materials.append(material)
    for c in ob.users_collection: c.objects.unlink(ob)
    return link(ob, cname)

def cyl(name, r, depth, loc, material, cname='SET_Room', rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.active_object; ob.name = name
    ob.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    for c in ob.users_collection: c.objects.unlink(ob)
    return link(ob, cname)

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:
        for md in list(o.modifiers):
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); objs[0].name = name
    return objs[0]

# scene collection must be active for ops
bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection

# ------------------------------------------------------------------ room shell
X0, X1, Y0, Y1, H = -4.0, 4.0, -4.5, 4.5, 3.2
T = 0.2
box('SET_Floor', (X1 - X0 + 0.4, Y1 - Y0 + 0.4, 0.1), (0, 0, -0.05), M['floor'], bevel=0)
box('SET_Ceiling', (X1 - X0 + 0.4, Y1 - Y0 + 0.4, 0.1), (0, 0, H + 0.05), M['ceiling'], bevel=0)
box('SET_Wall_Front', (X1 - X0, T, H), (0, Y1 + T / 2, H / 2), M['wall'], bevel=0)
box('SET_Wall_Back', (X1 - X0, T, H), (0, Y0 - T / 2, H / 2), M['wall'], bevel=0)
box('SET_Wall_Corridor', (T, Y1 - Y0, H), (X1 + T / 2, 0, H / 2), M['wall'], bevel=0)
# window wall X=-4 with two big openings
SILL, HEAD = 0.85, 2.65
WIN = [(-4.0, -0.7), (0.3, 3.6)]
wx = X0 - T / 2
box('SET_WinWall_Low', (T, Y1 - Y0, SILL), (wx, 0, SILL / 2), M['wall'], bevel=0)
box('SET_WinWall_High', (T, Y1 - Y0, H - HEAD), (wx, 0, (H + HEAD) / 2), M['wall'], bevel=0)
for i, (a, b) in enumerate([(Y0, WIN[0][0]), (WIN[0][1], WIN[1][0]), (WIN[1][1], Y1)]):
    box(f'SET_WinWall_Pier{i}', (T, b - a, HEAD - SILL), (wx, (a + b) / 2, (SILL + HEAD) / 2), M['wall'], bevel=0)
# beams + skirting + wainscot
for y in (-1.6, 1.6):
    box(f'SET_Beam_{y}', (X1 - X0, 0.3, 0.35), (0, y, H - 0.175), M['ceiling'], bevel=0.01)
box('SET_Beam_Window', (0.35, Y1 - Y0, 0.3), (X0 + 0.175, 0, H - 0.15), M['ceiling'], bevel=0.01)
for nm, sz, lc in [('Back', (X1 - X0, 0.02, 1.0), (0, Y0 + 0.01, 0.5)),
                   ('Corr', (0.02, Y1 - Y0, 1.0), (X1 - 0.01, 0, 0.5)),
                   ('Win', (0.02, Y1 - Y0, SILL), (X0 + 0.01, 0, SILL / 2))]:
    box(f'SET_Wainscot_{nm}', sz, lc, M['wainscot'], bevel=0)
# window sill (interior shelf)
box('SET_Sill', (0.28, Y1 - Y0, 0.04), (X0 + 0.12, 0, SILL + 0.02), M['wainscot'], bevel=0.006)

# ------------------------------------------------------------------ windows (aluminium sliding sashes)
def window(y0, y1, idx, open_pane=None):
    w = y1 - y0; h = HEAD - SILL; fx = X0 - 0.1
    parts = []
    r = 0.05
    parts.append(box(f'WIN{idx}_FrameT', (0.12, w, r), (fx, (y0 + y1) / 2, HEAD - r / 2), M['alu'], 'SET_Windows'))
    parts.append(box(f'WIN{idx}_FrameB', (0.12, w, r), (fx, (y0 + y1) / 2, SILL + r / 2), M['alu'], 'SET_Windows'))
    parts.append(box(f'WIN{idx}_FrameL', (0.12, r, h), (fx, y0 + r / 2, (SILL + HEAD) / 2), M['alu'], 'SET_Windows'))
    parts.append(box(f'WIN{idx}_FrameR', (0.12, r, h), (fx, y1 - r / 2, (SILL + HEAD) / 2), M['alu'], 'SET_Windows'))
    trz = HEAD - 0.42
    parts.append(box(f'WIN{idx}_Transom', (0.12, w, 0.04), (fx, (y0 + y1) / 2, trz), M['alu'], 'SET_Windows'))
    n = 4; pw = (w - 2 * r) / n
    for k in range(n):
        cy = y0 + r + pw * (k + 0.5)
        dx = -0.03 if k % 2 == 0 else 0.03
        if open_pane == k:
            cy += pw * 0.92   # slid behind its neighbour -> open gap
            dx = 0.03 if k % 2 == 0 else -0.03
        z0, z1 = SILL + r, trz - 0.02
        hz = z1 - z0
        sash = [box(f'WIN{idx}_P{k}_{s}', sz, lc, M['alu'], 'SET_Windows', bevel=0.003) for s, sz, lc in [
            ('t', (0.035, pw, 0.03), (fx + dx, cy, z1 - 0.015)), ('b', (0.035, pw, 0.03), (fx + dx, cy, z0 + 0.015)),
            ('l', (0.035, 0.03, hz), (fx + dx, cy - pw / 2 + 0.015, (z0 + z1) / 2)),
            ('r', (0.035, 0.03, hz), (fx + dx, cy + pw / 2 - 0.015, (z0 + z1) / 2))]]
        parts += sash
        box(f'WIN{idx}_Glass{k}', (0.006, pw - 0.05, hz - 0.05), (fx + dx, cy, (z0 + z1) / 2), M['glass'], 'SET_Windows', bevel=0)
        # transom glass
        box(f'WIN{idx}_TGlass{k}', (0.006, pw - 0.02, HEAD - trz - 0.07), (fx, y0 + r + pw * (k + 0.5), (trz + HEAD) / 2), M['glass'], 'SET_Windows', bevel=0)
    join(parts, f'WIN{idx}_Frame')

window(*WIN[0], 0, open_pane=1)   # open pane beside the hero desk
window(*WIN[1], 1, open_pane=2)

# ------------------------------------------------------------------ curtains (sheer, animated breeze)
def curtain_mat():
    m = bpy.data.materials.new('MAT_Curtain_Sheer'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tl = nt.nodes.new('ShaderNodeBsdfTranslucent'); tl.inputs['Color'].default_value = (0.95, 0.90, 0.80, 1)
    df = nt.nodes.new('ShaderNodeBsdfPrincipled'); df.inputs['Base Color'].default_value = (0.86, 0.84, 0.78, 1)
    df.inputs['Roughness'].default_value = 0.8; df.inputs['Sheen Weight'].default_value = 0.12
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    m1 = nt.nodes.new('ShaderNodeMixShader'); m1.inputs['Fac'].default_value = 0.5
    nt.links.new(df.outputs['BSDF'], m1.inputs[1]); nt.links.new(tl.outputs['BSDF'], m1.inputs[2])
    # weave pattern -> sheer holes
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 300; wv.wave_profile = 'SAW'
    nt.links.new(tc.outputs['UV'], wv.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.55; mr.inputs['To Max'].default_value = 0.72
    nt.links.new(wv.outputs['Fac'], mr.inputs['Value'])
    m2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mr.outputs['Result'], m2.inputs['Fac'])
    nt.links.new(m1.outputs['Shader'], m2.inputs[1]); nt.links.new(tr.outputs['BSDF'], m2.inputs[2])
    nt.links.new(m2.outputs['Shader'], out.inputs['Surface'])
    m.surface_render_method = 'DITHERED'; m.use_backface_culling = False
    return m
M['curtain'] = curtain_mat()

def wind(f):
    """Shared wind-gust curve 0..1 (also used for the boy's hair in assemble.py): the window breathes in gusts."""
    t = f / 24.0
    return max(0.0, min(1.0, 0.45 + 0.35 * math.sin(2 * math.pi * t / 4.3) + 0.2 * math.sin(2 * math.pi * t / 1.9 + 1.3)))

def curtain(name, yc, width, phase, gust_cap=1.0):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=60, size=1)
    ob = bpy.context.active_object; ob.name = name
    ob.scale = (width, HEAD - 0.25, 1); bpy.ops.object.transform_apply(scale=True)
    ob.rotation_euler = (math.radians(90), 0, math.radians(90))
    ob.location = (X0 + 0.12, yc, (HEAD + 0.25 + 0.05) / 2 + 0.05)
    bpy.ops.object.transform_apply(rotation=True, location=False)
    me = ob.data
    # pleats (static sine along Y) + hem sag
    for v in me.vertices:
        u = v.co.y
        v.co.x += 0.035 * math.sin(u / width * math.pi * 14 + phase)
    # breeze: wave modifier along Y travelling + bend toward room driven by keyed empty
    wv = ob.modifiers.new('Breeze', 'WAVE')
    wv.use_normal = False; wv.use_x = True; wv.use_y = False
    wv.height = 0.09; wv.width = 0.40; wv.narrowness = 0.6; wv.speed = 0.05    # ripples clearly travel across
    wv.start_position_x = 0; wv.time_offset = phase * 10
    # displace by noise texture mapped to a moving empty -> gusts; strength follows the shared wind curve
    emp = bpy.data.objects.new(name + '_Gust', None); link(emp, 'SET_Windows')
    emp.location = (0, yc, 1.5)
    emp.keyframe_insert('location', frame=1)
    emp.location = (0.0, yc + 4.0, 7.5); emp.keyframe_insert('location', frame=NF)   # gust pattern evolves ~2x faster
    tex = bpy.data.textures.new(name + '_GustTex', 'CLOUDS'); tex.noise_scale = 0.6
    dp = ob.modifiers.new('Gust', 'DISPLACE'); dp.texture = tex; dp.texture_coords = 'OBJECT'
    dp.texture_coords_object = emp; dp.direction = 'X'; dp.mid_level = 0.3
    for f in range(1, NF + 1, 4):
        dp.strength = gust_cap * (0.20 + 0.42 * wind(f - 0.12 * phase * 24)); dp.keyframe_insert('strength', frame=f)
    # sideways swing of the hem (curtains in a breeze swing along the window as well as billow inwards)
    emp2 = bpy.data.objects.new(name + '_Swing', None); link(emp2, 'SET_Windows')
    emp2.location = (0.3, yc, 0.8); emp2.keyframe_insert('location', frame=1)
    emp2.location = (2.8, yc - 2.2, 4.4); emp2.keyframe_insert('location', frame=NF)
    tex2 = bpy.data.textures.new(name + '_SwingTex', 'CLOUDS'); tex2.noise_scale = 0.9
    sw = ob.modifiers.new('Swing', 'DISPLACE'); sw.texture = tex2; sw.texture_coords = 'OBJECT'
    sw.texture_coords_object = emp2; sw.direction = 'Y'; sw.mid_level = 0.5
    for f in range(1, NF + 1, 4):
        sw.strength = 0.10 + 0.20 * wind(f - 0.12 * phase * 24 - 6); sw.keyframe_insert('strength', frame=f)
    # pin the top: vertex group weight by height
    vg = ob.vertex_groups.new(name='pin')
    zmax = max(v.co.z for v in me.vertices); zmin = min(v.co.z for v in me.vertices)
    for v in me.vertices:
        w = ((zmax - v.co.z) / (zmax - zmin)) ** 1.3
        vg.add([v.index], w, 'REPLACE')
    wv.vertex_group = 'pin'; dp.vertex_group = 'pin'; sw.vertex_group = 'pin'
    ob.modifiers.new('Solid', 'SOLIDIFY').thickness = 0.002
    ob.data.materials.append(M['curtain'])
    bpy.ops.object.shade_smooth()
    for c in ob.users_collection: c.objects.unlink(ob)
    link(ob, 'SET_Windows')
    return ob

curtain('SET_Curtain_A1', -3.85, 0.75, 0.0)    # gathered at window edge, beside hero desk
curtain('SET_Curtain_A2', -0.95, 0.65, 1.3)
curtain('SET_Curtain_B1', 0.55, 0.65, 2.1)
curtain('SET_Curtain_B2', 3.35, 0.70, 0.7)
box('SET_CurtainRail', (0.03, Y1 - Y0, 0.03), (X0 + 0.12, 0, HEAD + 0.12), M['alu'], bevel=0)

# ------------------------------------------------------------------ desks & chairs (instanced)
def make_desk():
    p = []
    p.append(box('d_top', (0.62, 0.45, 0.025), (0, 0, 0.71), M['desk_wood'], bevel=0.006))
    p.append(box('d_box', (0.56, 0.38, 0.11), (0, 0.02, 0.63), M['metal_paint'], bevel=0.004))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(box('d_leg', (0.025, 0.025, 0.6), (sx * 0.28, sy * 0.19, 0.3), M['metal_paint'], bevel=0.005))
        p.append(box('d_bar', (0.02, 0.38, 0.02), (sx * 0.28, 0, 0.12), M['metal_paint'], bevel=0.004))
    d = join(p, 'KIT_Desk'); return d

def make_chair():
    p = []
    p.append(box('c_seat', (0.40, 0.38, 0.018), (0, 0, 0.44), M['chair_wood'], bevel=0.006))
    p.append(box('c_back', (0.38, 0.018, 0.20), (0, -0.20, 0.70), M['chair_wood'], bevel=0.006, rot=(math.radians(-8), 0, 0)))
    for sx in (-1, 1):
        p.append(box('c_legf', (0.02, 0.02, 0.43), (sx * 0.18, 0.16, 0.215), M['metal_paint'], bevel=0.004))
        p.append(box('c_legb', (0.02, 0.02, 0.80), (sx * 0.18, -0.18, 0.40), M['metal_paint'], bevel=0.004, rot=(math.radians(-4), 0, 0)))
        p.append(box('c_rail', (0.018, 0.34, 0.018), (sx * 0.18, 0, 0.42), M['metal_paint'], bevel=0.003))
    c = join(p, 'KIT_Chair'); return c

kit_desk = make_desk(); kit_chair = make_chair()
for k in (kit_desk, kit_chair):
    k.hide_render = True; k.hide_viewport = True
    for c in k.users_collection: c.objects.unlink(k)
    link(k, 'KIT')

COLS = [-3.15, -1.75, -0.35, 1.05, 2.45]
ROWS = [2.6, 1.4, 0.2, -1.0, -2.2, -3.4]
HERO_DESK = (-3.15, -3.4)
props = []
for ci, x in enumerate(COLS):
    for ri, y in enumerate(ROWS):
        hero = (x, y) == HERO_DESK
        jx, jy, jr = (0, 0, 0) if hero else (random.uniform(-.04, .04), random.uniform(-.04, .04), random.uniform(-3, 3))
        d = bpy.data.objects.new(f'DSK_{ci}{ri}', kit_desk.data); link(d, 'SET_Desks')
        d.location = (x + jx, y + jy, 0); d.rotation_euler.z = math.radians(jr if not hero else 1.5)
        ch = bpy.data.objects.new(f'CHR_{ci}{ri}', kit_chair.data); link(ch, 'SET_Desks')
        pull = 0.05 if hero else random.uniform(-0.05, 0.22)
        ch.location = (x + random.uniform(-.05, .05), y - 0.38 - pull, 0)
        ch.rotation_euler.z = math.radians(random.uniform(-9, 9) if not hero else -6)
        if hero:
            d.name, ch.name = 'DSK_Hero', 'CHR_Hero'
        # dressing: books / papers on some desks
        if not hero and random.random() < 0.35:
            props.append(box(f'PRP_Book_{ci}{ri}', (0.17, 0.24, 0.02), (x + random.uniform(-.15, .15), y + random.uniform(-.06, .06), 0.735),
                             random.choice(M['book']), 'SET_Props', bevel=0.003, rot=(0, 0, math.radians(random.uniform(-25, 25)))))
        if not hero and random.random() < 0.25:
            props.append(box(f'PRP_Paper_{ci}{ri}', (0.21, 0.297, 0.001), (x + random.uniform(-.12, .12), y + random.uniform(-.05, .05), 0.7235),
                             M['paper'], 'SET_Props', bevel=0, rot=(0, 0, math.radians(random.uniform(-30, 30)))))
# hero desk dressing: closed notebook, pencil, a bag hooked on desk
box('PRP_Hero_Notebook', (0.18, 0.25, 0.012), (-3.05, -3.35, 0.729), M['book'][1], 'SET_Props', bevel=0.003, rot=(0, 0, math.radians(-12)))
cyl('PRP_Hero_Pencil', 0.0035, 0.17, (-3.27, -3.28, 0.727), M['book'][2], 'SET_Props', rot=(0, math.radians(90), math.radians(30)), verts=6)
box('PRP_Hero_Bag', (0.10, 0.30, 0.34), (-2.80, -3.38, 0.42), M['book'][3], 'SET_Props', bevel=0.04, rot=(0, math.radians(-6), 0))

# ------------------------------------------------------------------ front wall: chalkboard, clock, shelf
box('SET_Board_Frame', (4.6, 0.04, 1.32), (0, Y1 - 0.02, 1.55), M['board_frame'], bevel=0.008)
box('SET_Board', (4.5, 0.03, 1.22), (0, Y1 - 0.035, 1.55), M['board'], bevel=0)
box('SET_Board_Tray', (4.5, 0.08, 0.025), (0, Y1 - 0.06, 0.88), M['board_frame'], bevel=0.005)
for i in range(4):
    cyl(f'PRP_Chalk{i}', 0.006, 0.07, (-1.2 + i * 0.13, Y1 - 0.06, 0.9), M['chalk'], 'SET_Props', rot=(0, math.radians(90), 0), verts=8)
cyl('SET_Clock', 0.16, 0.04, (-2.9, Y1 - 0.03, 2.55), M['fan'], rot=(math.radians(90), 0, 0), verts=32)
cyl('SET_Clock_Face', 0.14, 0.01, (-2.9, Y1 - 0.055, 2.55), M['paper'], rot=(math.radians(90), 0, 0), verts=32)
box('SET_Clock_H', (0.008, 0.004, 0.08), (-2.9 - 0.02, Y1 - 0.062, 2.57), M['board'], bevel=0, rot=(0, math.radians(-40), 0))
box('SET_Clock_M', (0.006, 0.004, 0.12), (-2.9, Y1 - 0.064, 2.6), M['board'], bevel=0, rot=(0, math.radians(20), 0))
box('SET_Teacher_Desk', (1.4, 0.65, 0.76), (0.6, 3.55, 0.38), M['desk_wood'], bevel=0.01)
box('SET_Shelf', (0.9, 0.32, 1.9), (3.3, Y1 - 0.17, 0.95), M['board_frame'], bevel=0.008)
for i in range(18):
    box(f'PRP_ShelfBook{i}', (0.035, 0.22, random.uniform(0.2, 0.27)), (2.92 + i * 0.045, Y1 - 0.19, 0.6 + (i // 9) * 0.55 + 0.12),
        random.choice(M['book']), 'SET_Props', bevel=0.002, rot=(0, math.radians(random.uniform(-4, 4)), 0))
# back wall: lockers + cork board
for i in range(10):
    box(f'SET_Locker{i}', (0.68, 0.40, 1.0), (-3.0 + i * 0.7 + 0.3, Y0 + 0.21, 0.5), M['locker'], bevel=0.006)
box('SET_Corkboard', (3.0, 0.03, 0.9), (0.6, Y0 + 0.015, 1.75), M['cork'], bevel=0.005)
for i in range(7):
    box(f'PRP_Notice{i}', (random.uniform(.18, .3), 0.004, random.uniform(.22, .32)),
        (-0.7 + i * 0.4 + random.uniform(-.05, .05), Y0 + 0.033, 1.75 + random.uniform(-.2, .2)), M['paper'], 'SET_Props',
        bevel=0, rot=(0, math.radians(random.uniform(-6, 6)), 0))

# window-sill dressing (plants + books)
def plant(name, loc, s=1.0):
    cyl(name + '_Pot', 0.07 * s, 0.13 * s, (loc[0], loc[1], loc[2] + 0.065 * s), M['pot'], 'SET_Props')
    for k in range(7):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07 * s, location=(loc[0] + random.uniform(-.05, .05) * s,
                                             loc[1] + random.uniform(-.06, .06) * s, loc[2] + (0.16 + random.uniform(0, .12)) * s),
                                             segments=10, ring_count=6)
        lf = bpy.context.active_object; lf.name = f'{name}_Leaf{k}'
        lf.scale = (0.5, 1.0, 0.25); lf.rotation_euler = (random.uniform(-.6, .6), random.uniform(-.6, .6), random.uniform(0, 6.28))
        lf.data.materials.append(M['plant']); bpy.ops.object.shade_smooth()
        for c in lf.users_collection: c.objects.unlink(lf)
        link(lf, 'SET_Props')
plant('PRP_Plant1', (X0 + 0.13, -0.3, SILL + 0.04))
plant('PRP_Plant2', (X0 + 0.13, 1.1, SILL + 0.04), 1.2)
for i in range(5):
    box(f'PRP_SillBook{i}', (0.2, 0.035, 0.26), (X0 + 0.14, 2.9 + i * 0.04, SILL + 0.17), random.choice(M['book']), 'SET_Props',
        bevel=0.002, rot=(math.radians(random.uniform(-3, 3)), 0, 0))

# ------------------------------------------------------------------ ceiling fans + fluorescent fixtures
FANS = []
for i, (fx, fy) in enumerate([(-1.2, -2.6), (-1.2, 2.3), (1.9, -0.2)]):
    cyl(f'SET_Fan{i}_Rod', 0.012, 0.45, (fx, fy, H - 0.225), M['fan'])
    hub = cyl(f'SET_Fan{i}_Hub', 0.09, 0.09, (fx, fy, H - 0.5), M['fan'], verts=24)
    blades = [hub]
    for k in range(3):
        a = k * 2 * math.pi / 3
        bl = box(f'b{k}', (0.62, 0.11, 0.008), (fx + math.cos(a) * 0.4, fy + math.sin(a) * 0.4, H - 0.52), M['fan'],
                 bevel=0.003, rot=(math.radians(8), 0, a))
        blades.append(bl)
    rotor = join(blades, f'SET_Fan{i}_Rotor')
    # pivot at hub centre
    bpy.context.scene.cursor.location = (fx, fy, H - 0.5)
    bpy.ops.object.select_all(action='DESELECT'); rotor.select_set(True); bpy.context.view_layer.objects.active = rotor
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    rotor.rotation_euler.z = random.uniform(0, 6.28)
    rotor.keyframe_insert('rotation_euler', index=2, frame=1)
    rotor.rotation_euler.z += 2 * math.pi * 1.1 * (NF / FPS)   # ~66 rpm, slow speed setting
    rotor.keyframe_insert('rotation_euler', index=2, frame=NF + 1)
    for kp in rotor.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0].keyframe_points:
        kp.interpolation = 'LINEAR'
    FANS.append(rotor)
for i, (lx, ly) in enumerate([(-2.6, -0.2), (0.6, -0.2), (-2.6, 3.0), (0.6, 3.0), (-2.6, -3.3), (0.6, -3.3)]):
    box(f'SET_Fluoro{i}', (1.25, 0.14, 0.06), (lx + 0.6, ly, H - 0.06), M['lamp'], bevel=0.008)
    box(f'SET_FluoroDiff{i}', (1.18, 0.1, 0.02), (lx + 0.6, ly, H - 0.1), M['lamp'], bevel=0.004)
cyl('SET_Conduit', 0.015, Y1 - Y0, (X1 - 0.3, 0, H - 0.04), M['fan'], rot=(math.radians(90), 0, 0))

# ------------------------------------------------------------------ outside: haze material helper
def outside_mat(name, base, rough=0.8, haze=(0.66, 0.76, 0.82), k=120.0, leaf=False):
    m = mat(name, base, rough)
    nt = m.node_tree; b = P(m)
    cam = nt.nodes.new('ShaderNodeCameraData')
    dv = nt.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = -k
    nt.links.new(cam.outputs['View Distance'], dv.inputs[0])
    ex = nt.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; nt.links.new(dv.outputs['Value'], ex.inputs[0])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(ex.outputs['Value'], inv.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*haze, 1); em.inputs['Strength'].default_value = 1.6
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(inv.outputs['Value'], mx.inputs['Fac'])
    nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(em.outputs['Emission'], mx.inputs[2])
    out = nt.nodes['Material Output']; nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    if leaf:
        add_color_variation(m, (0.05, 0.20, 0.03), (0.22, 0.42, 0.06), 2.0)
        b.inputs['Subsurface Weight'].default_value = 0.3
    return m

GROUND_Z = -7.0
M['grass'] = outside_mat('MAT_Out_Ground', (0.10, 0.24, 0.05), 0.9, k=110)
M['leaf'] = outside_mat('MAT_Out_Leaves', (0.10, 0.30, 0.05), 0.6, k=140, leaf=True)
M['bark'] = outside_mat('MAT_Out_Bark', (0.15, 0.10, 0.07), 0.9, k=90)
M['roof'] = [outside_mat(f'MAT_Out_Roof{i}', c, 0.6, k=80) for i, c in enumerate(
    [(0.22, 0.24, 0.27), (0.35, 0.18, 0.12), (0.30, 0.31, 0.30), (0.16, 0.20, 0.26)])]
M['house'] = [outside_mat(f'MAT_Out_House{i}', c, 0.85, k=80) for i, c in enumerate(
    [(0.70, 0.66, 0.58), (0.60, 0.56, 0.50), (0.76, 0.72, 0.64)])]
M['hill'] = outside_mat('MAT_Out_Hill', (0.08, 0.18, 0.08), 0.9, haze=(0.62, 0.72, 0.80), k=220)
box('OUT_Ground', (600, 600, 0.1), (-300 + X0, 0, GROUND_Z), M['grass'], 'OUT', bevel=0)
box('OUT_SchoolFacade', (0.3, 40, 10), (X0 - 0.35, 0, GROUND_Z + 5 + 0.0), M['wall'], 'OUT', bevel=0).hide_render = True

def house(name, x, y, w, d, h, rot):
    hz = GROUND_Z + h / 2
    box(name + '_Body', (w, d, h), (x, y, hz), random.choice(M['house']), 'OUT', bevel=0.05, rot=(0, 0, rot))
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=max(w, d) * 0.78, depth=h * 0.35,
                                    location=(x, y, GROUND_Z + h + h * 0.175), rotation=(0, 0, rot + math.pi / 4))
    r = bpy.context.active_object; r.name = name + '_Roof'
    r.scale = (1.0, d / w if d < w else 1.0, 1.0)
    r.data.materials.append(random.choice(M['roof']))
    for c in r.users_collection: c.objects.unlink(r)
    link(r, 'OUT')

for i in range(45):
    x = random.uniform(-90, -16); y = random.uniform(-60, 60)
    house(f'OUT_House{i}', x, y, random.uniform(5, 10), random.uniform(5, 9), random.uniform(4, 9), random.uniform(-.2, .2))

# trees: leafy blobs with displacement; wind = moving texture empty + sway keys
WIND = bpy.data.objects.new('OUT_Wind', None); link(WIND, 'OUT')
WIND.location = (0, 0, 0); WIND.keyframe_insert('location', frame=1)
WIND.location = (1.2, 0.8, 0.5); WIND.keyframe_insert('location', frame=NF)
leaf_tex = bpy.data.textures.new('TEX_LeafNoise', 'VORONOI'); leaf_tex.noise_scale = 0.35

# ---- foliage: leaf cards instanced over soft crowns (no spiky displacement)
def make_leaf():
    """One leaf: pointed oval outline, folded along the midrib, gently curved. Points along +X."""
    me = bpy.data.meshes.new('KIT_Leaf'); bm = bmesh.new()
    pts = []
    n = 7
    for i in range(n + 1):           # one side of the outline from base to tip
        t = i / n
        w = 0.42 * math.sin(math.pi * t) ** 0.85 * (1 - 0.25 * t)
        pts.append((t, w))
    rib = [bm.verts.new((t, 0, 0.10 * math.sin(math.pi * t) - 0.12 * t * t)) for t, _ in pts]
    L = [bm.verts.new((t, w, 0.05 + 0.10 * math.sin(math.pi * t) - 0.12 * t * t)) for t, w in pts]
    R = [bm.verts.new((t, -w, 0.05 + 0.10 * math.sin(math.pi * t) - 0.12 * t * t)) for t, w in pts]
    for i in range(n):
        bm.faces.new((rib[i], rib[i + 1], L[i + 1], L[i]))
        bm.faces.new((rib[i], R[i], R[i + 1], rib[i + 1]))
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    ob = bpy.data.objects.new('KIT_Leaf', me); link(ob, 'KIT')
    ob.hide_render = True; ob.hide_viewport = True
    return ob

def leaf_card_mat():
    m = bpy.data.materials.new('MAT_Out_LeafCard'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.035, 0.11, 0.02, 1)   # deep green
    cr.elements[1].position = 1.0; cr.elements[1].color = (0.30, 0.46, 0.06, 1)    # young yellow-green
    e = cr.elements.new(0.55); e.color = (0.09, 0.26, 0.04, 1)
    nt.links.new(oi.outputs['Random'], ramp.inputs['Fac'])
    pb = nt.nodes.new('ShaderNodeBsdfPrincipled'); pb.inputs['Roughness'].default_value = 0.45
    pb.inputs['Specular IOR Level'].default_value = 0.4
    nt.links.new(ramp.outputs['Color'], pb.inputs['Base Color'])
    tl = nt.nodes.new('ShaderNodeBsdfTranslucent')
    br = nt.nodes.new('ShaderNodeHueSaturation'); br.inputs['Value'].default_value = 1.6; br.inputs['Saturation'].default_value = 1.2
    nt.links.new(ramp.outputs['Color'], br.inputs['Color']); nt.links.new(br.outputs['Color'], tl.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.3
    nt.links.new(pb.outputs['BSDF'], mx.inputs[1]); nt.links.new(tl.outputs['BSDF'], mx.inputs[2])
    # aerial perspective (same as other outside materials)
    cam = nt.nodes.new('ShaderNodeCameraData')
    dv = nt.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = -140.0
    nt.links.new(cam.outputs['View Distance'], dv.inputs[0])
    ex = nt.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; nt.links.new(dv.outputs['Value'], ex.inputs[0])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(ex.outputs['Value'], inv.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.66, 0.76, 0.82, 1); em.inputs['Strength'].default_value = 1.6
    m2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(inv.outputs['Value'], m2.inputs['Fac'])
    nt.links.new(mx.outputs['Shader'], m2.inputs[1]); nt.links.new(em.outputs['Emission'], m2.inputs[2])
    nt.links.new(m2.outputs['Shader'], out.inputs['Surface'])
    m.use_backface_culling = False
    return m

LEAF = make_leaf(); LEAF.data.materials.append(leaf_card_mat())
M['canopy'] = outside_mat('MAT_Out_CanopyInner', (0.03, 0.09, 0.02), 0.8, k=140)
soft_tex = bpy.data.textures.new('TEX_CanopySoft', 'CLOUDS'); soft_tex.noise_scale = 1.6; soft_tex.noise_depth = 3

def leaf_gn():
    ng = bpy.data.node_groups.new('GN_LeafScatter', 'GeometryNodeTree')
    ng.is_modifier = True
    io = ng.interface
    io.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    io.new_socket('Density', in_out='INPUT', socket_type='NodeSocketFloat')
    io.new_socket('LeafScale', in_out='INPUT', socket_type='NodeSocketFloat')
    io.new_socket('Seed', in_out='INPUT', socket_type='NodeSocketInt')
    io.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, Lk = ng.nodes, ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = LEAF; oi.transform_space = 'ORIGINAL'
    join = N.new('GeometryNodeJoinGeometry')
    Lk.new(gi.outputs['Geometry'], join.inputs['Geometry'])
    def out_of(node, kind):
        for o in node.outputs:
            if o.enabled and o.type == kind: return o
        return node.outputs[0]
    for layer, (shrink, dmul) in enumerate(((1.0, 1.0), (0.78, 0.45))):
        src = gi.outputs['Geometry']
        if shrink != 1.0:
            tf = N.new('GeometryNodeTransform'); tf.inputs['Scale'].default_value = (shrink, shrink, shrink)
            Lk.new(gi.outputs['Geometry'], tf.inputs['Geometry']); src = tf.outputs['Geometry']
        dist = N.new('GeometryNodeDistributePointsOnFaces'); dist.distribute_method = 'RANDOM'
        Lk.new(src, dist.inputs['Mesh'])
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = dmul
        Lk.new(gi.outputs['Density'], mul.inputs[0]); Lk.new(mul.outputs['Value'], dist.inputs['Density'])
        sd = N.new('ShaderNodeMath'); sd.operation = 'ADD'; sd.inputs[1].default_value = layer * 17
        Lk.new(gi.outputs['Seed'], sd.inputs[0]); Lk.new(sd.outputs['Value'], dist.inputs['Seed'])
        # random tilt around the surface-aligned rotation
        rv = N.new('FunctionNodeRandomValue'); rv.data_type = 'FLOAT_VECTOR'
        [i for i in rv.inputs if i.name == 'Min' and i.type == 'VECTOR'][0].default_value = (-0.9, -0.9, -3.14); [i for i in rv.inputs if i.name == 'Max' and i.type == 'VECTOR'][0].default_value = (0.9, 0.9, 3.14)
        rv.inputs['Seed'].default_value = 3 + layer
        e2r = N.new('FunctionNodeEulerToRotation'); Lk.new(out_of(rv, 'VECTOR'), e2r.inputs[0])
        rr = N.new('FunctionNodeRotateRotation'); rr.rotation_space = 'LOCAL'
        Lk.new(dist.outputs['Rotation'], rr.inputs[0]); Lk.new(e2r.outputs[0], rr.inputs[1])
        rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
        [i for i in rs.inputs if i.name == 'Min' and i.type == 'VALUE'][0].default_value = 0.55; [i for i in rs.inputs if i.name == 'Max' and i.type == 'VALUE'][0].default_value = 1.35; rs.inputs['Seed'].default_value = 11 + layer
        sm = N.new('ShaderNodeMath'); sm.operation = 'MULTIPLY'
        Lk.new(out_of(rs, 'VALUE'), sm.inputs[0]); Lk.new(gi.outputs['LeafScale'], sm.inputs[1])
        iop = N.new('GeometryNodeInstanceOnPoints')
        Lk.new(dist.outputs['Points'], iop.inputs['Points']); Lk.new(oi.outputs['Geometry'], iop.inputs['Instance'])
        Lk.new(rr.outputs[0], iop.inputs['Rotation']); Lk.new(sm.outputs['Value'], iop.inputs['Scale'])
        Lk.new(iop.outputs['Instances'], join.inputs['Geometry'])
    Lk.new(join.outputs['Geometry'], go.inputs['Geometry'])
    return ng
GN_LEAF = None

def scatter_leaves(ob, count, size, seed, volume_frac=0.0):
    global GN_LEAF
    if GN_LEAF is None: GN_LEAF = leaf_gn()
    area = max(sum(p.area for p in ob.data.polygons), 1e-3)
    md = ob.modifiers.new('Leaves', 'NODES'); md.node_group = GN_LEAF
    ids = {it.name: it.identifier for it in GN_LEAF.interface.items_tree if getattr(it, 'in_out', '') == 'INPUT'}
    pin = md.properties.inputs
    getattr(pin, ids['Density']).value = count / area
    getattr(pin, ids['LeafScale']).value = size
    getattr(pin, ids['Seed']).value = int(seed)

def tree(name, x, y, h, s, near=False):
    base = Vector((x, y, GROUND_Z))
    # tapered trunk
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.24 * s, radius2=0.12 * s, depth=h * 0.62,
                                    location=(x, y, GROUND_Z + h * 0.31))
    tr = bpy.context.active_object; tr.name = name + '_Trunk'; tr.data.materials.append(M['bark'])
    bpy.ops.object.shade_smooth(); [c.objects.unlink(tr) for c in tr.users_collection]; link(tr, 'OUT')
    parts, centres = [], []
    nclus = random.randint(8, 12)
    for k in range(nclus):
        a = k / nclus * 2 * math.pi + random.uniform(-.4, .4)
        rr = random.uniform(0.9, 2.3) * s
        c = Vector((x + math.cos(a) * rr, y + math.sin(a) * rr, GROUND_Z + h * random.uniform(0.55, 0.92)))
        if k == 0: c = Vector((x, y, GROUND_Z + h * 0.92))
        centres.append(c)
        rad = random.uniform(0.7, 1.5) * s
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rad, location=c)
        bl = bpy.context.active_object; bl.scale = (random.uniform(0.8, 1.25), random.uniform(0.8, 1.25), random.uniform(0.6, 0.85)); parts.append(bl)
        # branch from trunk to cluster
        p0 = Vector((x, y, GROUND_Z + h * random.uniform(0.42, 0.55))); d = c - p0
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.08 * s, radius2=0.025 * s, depth=d.length,
                                        location=(p0 + c) / 2)
        brn = bpy.context.active_object; brn.name = f'{name}_Branch{k}'
        brn.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); brn.data.materials.append(M['bark'])
        [cc.objects.unlink(brn) for cc in brn.users_collection]; link(brn, 'OUT')
    cr = join(parts, name + '_Crown')
    dp = cr.modifiers.new('Soft', 'DISPLACE'); dp.texture = soft_tex; dp.strength = 0.6 * s; dp.mid_level = 0.5
    dp.texture_coords = 'GLOBAL'
    cr.data.materials.append(M['canopy'])
    bpy.ops.object.select_all(action='DESELECT'); cr.select_set(True); bpy.context.view_layer.objects.active = cr
    bpy.ops.object.shade_smooth()
    [c.objects.unlink(cr) for c in cr.users_collection]; link(cr, 'OUT')
    area = sum(p.area for p in cr.data.polygons)
    dens = 260 if near else 45                     # leaves per m^2 of crown surface
    scatter_leaves(cr, int(area * dens), 0.13 * (1.0 if near else 1.5), random.randint(0, 9999), 0.25)
    # sway around trunk base (crown + its leaves move together)
    bpy.context.scene.cursor.location = base
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    cr.keyframe_insert('rotation_euler', frame=1)
    fc_owner = cr.animation_data.action.layers[0].strips[0].channelbags[0]
    for i in (0, 1):
        fc = fc_owner.fcurves.find('rotation_euler', index=i)
        md = fc.modifiers.new('NOISE'); md.scale = 40 + random.uniform(-8, 8); md.strength = 0.018
        md.phase = random.uniform(0, 100)
        md2 = fc.modifiers.new('NOISE'); md2.scale = 6; md2.strength = 0.004; md2.phase = random.uniform(0, 100)

for i in range(48):
    x = random.uniform(-32, -11.5); y = random.uniform(-25, 25)
    tree(f'OUT_Tree{i}', x, y, random.uniform(7.0, 10.0) if abs(y) < 9 else random.uniform(9, 13), random.uniform(0.9, 1.4))
tree('OUT_Tree_Hero', -11.5, -9.5, 13.0, 1.5, near=True)   # tall, frames the window edge
tree('OUT_Tree_Near1', -10.2, -2.5, 8.2, 1.15, near=True)   # canopy top just below sill
tree('OUT_Tree_Near2', -10.8, 3.5, 8.6, 1.25, near=True)
for i in range(40):   # hedges / bushes on the ground below
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=random.uniform(0.8, 1.6),
        location=(random.uniform(-16, -5.5), random.uniform(-20, 20), GROUND_Z + 0.4))
    bu = bpy.context.active_object; bu.name = f'OUT_Bush{i}'; bu.scale = (1, 1, 0.7)
    bpy.ops.object.transform_apply(scale=True)
    d2 = bu.modifiers.new('Soft', 'DISPLACE'); d2.texture = soft_tex; d2.strength = 0.25; d2.texture_coords = 'GLOBAL'
    bu.data.materials.append(M['canopy']); bpy.ops.object.shade_smooth()
    scatter_leaves(bu, int(sum(p.area for p in bu.data.polygons) * 40), 0.18, i * 13, 0.2)
    for c in bu.users_collection: c.objects.unlink(bu)
    link(bu, 'OUT')
tree('OUT_Tree_Hero2', -13.5, 9.0, 12.5, 1.4, near=True)   # tall, frames the far side

# hills
bpy.ops.mesh.primitive_grid_add(x_subdivisions=120, y_subdivisions=120, size=1, location=(-330, 0, GROUND_Z - 2))
hill = bpy.context.active_object; hill.name = 'OUT_Hills'; hill.scale = (300, 900, 1)
bpy.ops.object.transform_apply(scale=True)
htex = bpy.data.textures.new('TEX_Hills', 'CLOUDS'); htex.noise_scale = 1.4
dp = hill.modifiers.new('Hills', 'DISPLACE'); dp.texture = htex; dp.strength = 95; dp.texture_coords = 'GLOBAL'
htex.noise_scale = 120
hill.data.materials.append(M['hill']); bpy.ops.object.shade_smooth()
for c in hill.users_collection: c.objects.unlink(hill)
link(hill, 'OUT')

# ------------------------------------------------------------------ sky world + sun
SUN_DIR = Vector((0.80, -0.36, -0.47)).normalized()   # direction light travels
world = bpy.data.worlds.new('WRL_CloudyCool'); scene.world = world; world.use_nodes = True
nt = world.node_tree; nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputWorld')
tc = nt.nodes.new('ShaderNodeTexCoord')
sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
ramp = nt.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
cr.elements[0].position = 0.0; cr.elements[0].color = (0.40, 0.46, 0.48, 1)   # below horizon
cr.elements[1].position = 1.0; cr.elements[1].color = (0.26, 0.42, 0.62, 1)   # zenith blue
e = cr.elements.new(0.50); e.color = (0.80, 0.86, 0.88, 1)                    # pale horizon
e = cr.elements.new(0.56); e.color = (0.72, 0.80, 0.86, 1)
e = cr.elements.new(0.70); e.color = (0.48, 0.62, 0.78, 1)
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
nt.links.new(sep.outputs['Z'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
# sun glow: dot(dir, -SUN_DIR)
dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
dot.inputs[1].default_value = tuple(-SUN_DIR)
nt.links.new(tc.outputs['Generated'], dot.inputs[0])
cl = nt.nodes.new('ShaderNodeMath'); cl.operation = 'MAXIMUM'; cl.inputs[1].default_value = 0
nt.links.new(dot.outputs['Value'], cl.inputs[0])
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 24
nt.links.new(cl.outputs['Value'], pw.inputs[0])
glow = nt.nodes.new('ShaderNodeMix'); glow.data_type = 'RGBA'; glow.blend_type = 'ADD'
glow.inputs['B'].default_value = (1.4, 1.1, 0.8, 1)
nt.links.new(pw.outputs['Value'], glow.inputs['Factor'])
nt.links.new(ramp.outputs['Color'], glow.inputs['A'])
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 1.5   # what the camera sees
bgl = nt.nodes.new('ShaderNodeBackground'); bgl.inputs['Strength'].default_value = 0.25  # what lights the room
bgl.name = 'SkyLighting'
# clouds: project view dir onto a cloud plane, noise -> soft cumulus mask, fade at horizon
zc = nt.nodes.new('ShaderNodeMath'); zc.operation = 'MAXIMUM'; zc.inputs[1].default_value = 0.06
nt.links.new(sep.outputs['Z'], zc.inputs[0])
cz = nt.nodes.new('ShaderNodeCombineXYZ')
for i in range(3): nt.links.new(zc.outputs['Value'], cz.inputs[i])
dv = nt.nodes.new('ShaderNodeVectorMath'); dv.operation = 'DIVIDE'
nt.links.new(tc.outputs['Generated'], dv.inputs[0]); nt.links.new(cz.outputs['Vector'], dv.inputs[1])
cn = nt.nodes.new('ShaderNodeTexNoise'); cn.inputs['Scale'].default_value = 0.32; cn.inputs['Detail'].default_value = 10
cn.inputs['Roughness'].default_value = 0.62
nt.links.new(dv.outputs['Vector'], cn.inputs['Vector'])
cmr = nt.nodes.new('ShaderNodeMapRange'); cmr.inputs['From Min'].default_value = 0.50; cmr.inputs['From Max'].default_value = 0.60
nt.links.new(cn.outputs['Fac'], cmr.inputs['Value'])
hz = nt.nodes.new('ShaderNodeMapRange'); hz.inputs['From Min'].default_value = 0.0; hz.inputs['From Max'].default_value = 0.12
nt.links.new(sep.outputs['Z'], hz.inputs['Value'])
cm = nt.nodes.new('ShaderNodeMath'); cm.operation = 'MULTIPLY'
nt.links.new(cmr.outputs['Result'], cm.inputs[0]); nt.links.new(hz.outputs['Result'], cm.inputs[1])
# cloud colour: grey underside, bright where facing the sun
ccol = nt.nodes.new('ShaderNodeMix'); ccol.data_type = 'RGBA'
ccol.inputs['A'].default_value = (0.55, 0.60, 0.68, 1); ccol.inputs['B'].default_value = (1.35, 1.30, 1.22, 1)
nt.links.new(cn.outputs['Fac'], ccol.inputs['Factor'])
cmix = nt.nodes.new('ShaderNodeMix'); cmix.data_type = 'RGBA'
nt.links.new(cm.outputs['Value'], cmix.inputs['Factor'])
nt.links.new(glow.outputs['Result'], cmix.inputs['A']); nt.links.new(ccol.outputs['Result'], cmix.inputs['B'])
nt.links.new(cmix.outputs['Result'], bg.inputs['Color']); nt.links.new(cmix.outputs['Result'], bgl.inputs['Color'])
lpw = nt.nodes.new('ShaderNodeLightPath'); mxw = nt.nodes.new('ShaderNodeMixShader')
nt.links.new(lpw.outputs['Is Camera Ray'], mxw.inputs['Fac'])
nt.links.new(bgl.outputs['Background'], mxw.inputs[1]); nt.links.new(bg.outputs['Background'], mxw.inputs[2])
nt.links.new(mxw.outputs['Shader'], out.inputs['Surface'])

sun_data = bpy.data.lights.new('LGT_Sun_Golden', 'SUN')
sun_data.energy = 3.2; sun_data.color = (1.0, 0.86, 0.68); sun_data.angle = math.radians(3.0)
sun = bpy.data.objects.new('LGT_Sun_Golden', sun_data); link(sun, 'LIGHTS')
sun.rotation_euler = SUN_DIR.to_track_quat('-Z', 'Y').to_euler()
# window fill (sky bounce through glass), cool-teal tint for shadow colour
for i, (a, b) in enumerate(WIN):
    ld = bpy.data.lights.new(f'LGT_WindowFill_{i}', 'AREA'); ld.shape = 'RECTANGLE'
    ld.size = b - a; ld.size_y = HEAD - SILL; ld.energy = 30; ld.color = (0.62, 0.76, 1.0)
    lo = bpy.data.objects.new(ld.name, ld); link(lo, 'LIGHTS')
    lo.location = (X0 + 0.05, (a + b) / 2, (SILL + HEAD) / 2)
    lo.rotation_euler = (0, math.radians(90), 0)
    ld.use_shadow = True
# outside-only overcast daylight (light-linked to the OUT collection): bright green world, dark room
od = bpy.data.lights.new('LGT_Outside_Overcast', 'SUN'); od.energy = 2.2; od.color = (0.78, 0.86, 1.0); od.angle = math.radians(40)
oo = bpy.data.objects.new(od.name, od); link(oo, 'LIGHTS'); oo.rotation_euler = (math.radians(20), math.radians(-15), 0)
od.use_shadow = False
oo.light_linking.receiver_collection = coll('OUT')
# subtle warm bounce from floor patch (fakes GI in Eevee, adds warmth in Cycles)
ld = bpy.data.lights.new('LGT_Bounce_Floor', 'AREA'); ld.size = 3; ld.size_y = 3; ld.energy = 6; ld.color = (0.75, 0.82, 0.9)
lo = bpy.data.objects.new(ld.name, ld); link(lo, 'LIGHTS'); lo.location = (-1.0, -1.5, 0.05); lo.rotation_euler = (math.pi, 0, 0)
ld.use_shadow = False

# ------------------------------------------------------------------ atmosphere: room volume + dust motes
vm = bpy.data.materials.new('MAT_Room_Haze'); vm.use_nodes = True
vnt = vm.node_tree; vnt.nodes.clear()
vo = vnt.nodes.new('ShaderNodeOutputMaterial')
pv = vnt.nodes.new('ShaderNodeVolumePrincipled')
pv.inputs['Color'].default_value = (0.86, 0.93, 1.0, 1); pv.inputs['Density'].default_value = 0.012
pv.inputs['Anisotropy'].default_value = 0.65
vnt.links.new(pv.outputs['Volume'], vo.inputs['Volume'])
vol = box('FX_RoomHaze', (X1 - X0 - 0.02, Y1 - Y0 - 0.02, H - 0.02), (0, 0, H / 2), vm, 'FX', bevel=0)

dust_m = mat('MAT_Dust', (0.9, 0.85, 0.75), 0.6, **{'Emission Color': (1.0, 0.85, 0.6, 1), 'Emission Strength': 0.25})
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.0011)
dmesh = bpy.context.active_object.data; dmesh.materials.append(dust_m)
bpy.data.objects.remove(bpy.context.active_object)
for i in range(300):
    o = bpy.data.objects.new(f'FX_Dust{i:03d}', dmesh); link(o, 'FX')
    # concentrated in the sunbeam volume from the window towards the room
    t = random.random()
    base = Vector((X0 + 0.3, random.uniform(-4.2, 3.6), random.uniform(0.9, 2.6))) + SUN_DIR * (t * 3.5)
    o.location = base + Vector((random.uniform(-.4, .4), random.uniform(-.4, .4), random.uniform(-.3, .3)))
    o.scale = [random.uniform(0.6, 1.8)] * 3
    o.keyframe_insert('location', frame=1)
    for idx in range(3):
        fc = o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves.find('location', index=idx)
        md = fc.modifiers.new('NOISE'); md.scale = random.uniform(60, 140); md.strength = 0.06; md.phase = random.uniform(0, 500)
    # slow upward drift
    fcz = o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves.find('location', index=2)
    fcz.keyframe_points.insert(NF, o.location.z + random.uniform(0.02, 0.12))

# ------------------------------------------------------------------ hero anchor (character goes here)
HERO = bpy.data.objects.new('HERO_Anchor', None); link(HERO, 'HERO')
HERO.location = (-3.15, -3.80, 0.44)   # seat centre of hero chair
HEAD_T = bpy.data.objects.new('HERO_HeadTarget', None); link(HEAD_T, 'HERO')
HEAD_T.location = (-3.158, -3.318, 1.104)   # measured eye point of the seated, rigged boy (assemble.py prints EYE)

# ------------------------------------------------------------------ camera rig
cam_d = bpy.data.cameras.new('CAM_Main'); cam_d.lens = 35; cam_d.sensor_width = 36
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 1.8; cam_d.dof.aperture_blades = 7
cam_d.clip_start = 0.05; cam_d.clip_end = 2000
cam = bpy.data.objects.new('CAM_Main', cam_d); link(cam, 'CAMERA'); scene.camera = cam
tgt = bpy.data.objects.new('CAM_Target', None); link(tgt, 'CAMERA')
foc = bpy.data.objects.new('CAM_Focus', None); link(foc, 'CAMERA')
tt = cam.constraints.new('TRACK_TO'); tt.target = tgt; tt.track_axis = 'TRACK_NEGATIVE_Z'; tt.up_axis = 'UP_Y'
cam_d.dof.focus_object = foc

def key(ob, frame, loc, interp='BEZIER'):
    ob.location = loc; ob.keyframe_insert('location', frame=frame)

# Shot A (1-48): empty room, slow push-in from back-left towards the window desk / front
key(cam, 1, (-0.55, -4.25, 1.62)); key(cam, 48, (-1.05, -3.55, 1.52))
key(tgt, 1, (-3.0, 1.6, 1.05)); key(tgt, 48, (-3.05, 1.2, 1.02))
key(foc, 1, (-3.2, -1.2, 0.9)); key(foc, 48, (-3.2, -1.6, 0.9))
# Shot B (49-96): boy seated, medium from room side, gentle drift
hx, hy, hz = HEAD_T.location
def orbit(ang_deg, r, z):
    a = math.radians(ang_deg)
    return (hx + r * math.cos(a), hy + r * math.sin(a), z)
def thirds_target(cpos, subj, fx=1/3, fy=1/3, lens=35.0, sw=36.0, sh=20.25):
    """Aim point that puts `subj` at (fx from left, fy from top) of frame."""
    c = Vector(cpos); d = Vector(subj) - c
    hd = Vector((d.x, d.y, 0)); dist = hd.length
    ax = math.atan((0.5 - fx) * sw / lens)          # turn right so subject sits left
    ay = math.atan((0.5 - fy) * sh / lens)          # tilt down so subject sits high
    yaw = math.atan2(d.y, d.x) - ax
    pitch = math.atan2(d.z, dist) - ay
    return tuple(c + Vector((math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch))) * 3.0)

HEADV = (hx, hy, hz)
def shot(f, ang, r, z, fx=1/3, fy=0.36, subj=HEADV):
    cp = orbit(ang, r, z); key(cam, f, cp); key(tgt, f, thirds_target(cp, subj, fx, fy)); key(foc, f, subj)
# Shot B (49-96): boy seated, near-profile from the room side, gentle drift
shot(49, 40, 2.85, 1.22, fx=0.40); shot(96, 50, 2.7, 1.20, fx=0.40)
# Shot C (97-192): slow orbit to a three-quarter, closer
shot(144, 74, 2.0, 1.19); shot(192, 98, 1.5, 1.17, fy=0.38)
# Shot D (193-216): pull back wide, boy small by the window; hold through wipe (217-240)
shot(216, 84, 4.6, 1.40, fx=0.30, fy=0.45); shot(240, 84, 4.75, 1.40, fx=0.30, fy=0.45)

# hard cut A->B: constant interpolation on the cut keys
for ob in (cam, tgt, foc):
    for fc in ob.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for kp in fc.keyframe_points:
            if int(kp.co.x) == 48:
                kp.interpolation = 'CONSTANT'
# handheld sway: noise on the target (rotation feel) and on camera position
for ob, st in ((tgt, 0.010), (cam, 0.006)):
    for fc in ob.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        md = fc.modifiers.new('NOISE'); md.scale = 55; md.strength = st; md.phase = random.uniform(0, 100)
        md2 = fc.modifiers.new('NOISE'); md2.scale = 9; md2.strength = st * 0.25; md2.phase = random.uniform(0, 100)

# ------------------------------------------------------------------ render defaults
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception as ex:
    print('look not set', ex)
scene.view_settings.exposure = -0.35
scene.cycles.samples = 256; scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8; scene.cycles.volume_bounces = 1
scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
scene.eevee.use_volumetric_shadows = True; scene.eevee.volumetric_tile_size = '4'
scene.eevee.volumetric_samples = 64
scene.eevee.use_raytracing = True; scene.eevee.use_fast_gi = True
scene.eevee.shadow_ray_count = 2; scene.eevee.shadow_step_count = 8
scene.eevee.taa_render_samples = 64
scene.render.film_transparent = False

bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
for o in coll('OUT').objects:
    o.visible_shadow = False
    if o.type == 'MESH' and not o.hide_render:
        ev = o.evaluated_get(dg); mw = ev.matrix_world
        xmax = max([(mw @ v.co).x for v in ev.to_mesh().vertices if (mw @ v.co).z > -0.5] or [-99]); ev.to_mesh_clear()
        assert xmax < X0 - 0.25, f'{o.name} intrudes into room (x={xmax:.2f})'   # outside dressing must not block the low sun
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('SAVED', OUT, 'objects', len(bpy.data.objects))
