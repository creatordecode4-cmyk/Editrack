"""Physics curtains: replace the displace-driven curtains with real cloth (gravity + wind + turbulence)
that collides with wall, sill, window frames, sill props, hero desk and a boy proxy.
Usage: python cloth_sim.py -- classroom_set.blend out_dir frame_end [wind_scale]
Writes out_dir/<curtain>.pc2 (cloth result per frame, sim-mesh topology) and out_dir/sim.blend."""
import bpy, sys, math, struct, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
OUT = a[1]; FE = int(a[2]); WS = float(a[3]) if len(a) > 3 else 1.0
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, FE
X0, HEAD = -4.0, 2.72
RAIL_Z, HEM_Z, CX = 2.73, 0.925, -3.86      # hem 6 cm above the sill top (0.89): sill-length curtains

def wind(f):
    t = f / 24.0
    return max(0.0, min(1.0, 0.45 + 0.35 * math.sin(2 * math.pi * t / 4.3) + 0.2 * math.sin(2 * math.pi * t / 1.9 + 1.3)))

# ---- colliders
def collide(o, thick=0.006):
    if not any(m.type == 'COLLISION' for m in o.modifiers):
        o.modifiers.new('Collision', 'COLLISION')
    c = o.collision; c.thickness_outer = max(thick, 0.012); c.cloth_friction = float(os.environ.get("CFRIC", "2")); c.damping = 0.3
names = [o.name for o in bpy.data.objects if o.type == 'MESH']
for n in names:
    o = bpy.data.objects[n]
    if n.startswith(('SET_Sill', 'SET_Wainscot_Win', 'SET_WinWall', 'WIN', 'PRP_Sill', 'PRP_Plant', 'SET_Beam_Window', 'DSK_Hero')):
        collide(o)
for n in names:            # chairs/desks/props close to the window
    o = bpy.data.objects[n]
    if n.startswith(('DSK', 'CHR', 'PRP')) and min((o.matrix_world @ Vector(c)).x for c in o.bound_box) < -3.3:
        collide(o)

# boy proxy (the real boy is only in scene_full): rounded box around torso/arm/head on the window side
bpy.ops.mesh.primitive_cube_add(size=1, location=(-3.17, -3.25, 0.95))
px = bpy.context.active_object; px.name = 'SIM_BoyProxy'; px.scale = (0.55, 0.50, 0.95)
px.modifiers.new('S', 'SUBSURF').levels = 2
collide(px, 0.01)
# sill books slid along the sill so they sit in the open-pane bay, clear of curtain B2's hem
for i in range(5):
    b = bpy.data.objects.get(f'PRP_SillBook{i}')
    if b: b.location.y -= 0.42
for o in bpy.data.objects:          # plant 2 a little further from curtain B1's edge
    if o.name.startswith('PRP_Plant2'): o.location.y += 0.08

# ---- curtains
def curtain(name, yc, width, phase):
    old = bpy.data.objects.get(name)
    cols = list(old.users_collection) if old else [sc.collection]
    if old: bpy.data.objects.remove(old, do_unlink=True)
    nx, nz = 34, 70
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=nx, y_subdivisions=nz, size=1, location=(0, 0, 0))
    ob = bpy.context.active_object; ob.name = name
    for c in list(ob.users_collection): c.objects.unlink(ob)
    for c in cols: c.objects.link(ob)
    me = ob.data
    H = RAIL_Z - HEM_Z
    for v in me.vertices:
        u, w = v.co.x, v.co.y                         # -0.5..0.5
        y = yc + u * width; z = HEM_Z + (w + 0.5) * H
        x = CX + 0.035 * math.sin(u * math.pi * 14 + phase)   # pleats (rest shape -> kept by bending stiffness)
        v.co = Vector((x, y, z))
    vg = ob.vertex_groups.new(name='pin')
    top = [v.index for v in me.vertices if v.co.z > RAIL_Z - 0.03]
    vg.add(top, 1.0, 'REPLACE')
    cl = ob.modifiers.new('Cloth', 'CLOTH'); s = cl.settings; cs = cl.collision_settings
    s.quality = 10; s.mass = float(os.environ.get("CMASS", "0.002")); s.air_damping = float(os.environ.get("CAIR", "0.5"))
    s.tension_stiffness = 12; s.compression_stiffness = 12; s.shear_stiffness = 6
    s.bending_stiffness = 0.35; s.bending_model = 'ANGULAR'
    s.vertex_group_mass = 'pin'; s.pin_stiffness = 1.0
    cs.use_collision = True; cs.distance_min = 0.012; cs.collision_quality = 5
    cs.use_self_collision = True; cs.self_distance_min = 0.004; cs.self_friction = 5
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = FE
    # curtains are also obstacles for each other (they don't overlap in Y anyway)
    return ob

specs = [('SET_Curtain_A1', -3.85, 0.75, 0.0), ('SET_Curtain_A2', -0.95, 0.65, 1.3),
         ('SET_Curtain_B1', 0.64, 0.65, 2.1), ('SET_Curtain_B2', 3.24, 0.70, 0.7)]
curs = [curtain(*sp) for sp in specs]

# ---- forces: wind through the window (+X into the room), gusting on the shared wind curve, + turbulence flutter
bpy.ops.object.effector_add(type='WIND', location=(-4.6, 0, 1.8))
wf = bpy.context.active_object; wf.name = 'FX_SimWind'
wf.rotation_euler = (0, math.radians(90), 0)      # local +Z -> world +X
f = wf.field; f.flow = 0.0; f.noise = 0.6; f.seed = 7; f.shape = 'PLANE'
for fr in range(1, FE + 1, 2):
    f.strength = WS * (1.6 + 4.4 * wind(fr)); wf.keyframe_insert('field.strength', frame=fr)
bpy.ops.object.effector_add(type='TURBULENCE', location=(-3.7, 0, 1.6))
tb = bpy.context.active_object; tb.name = 'FX_SimTurb'
t = tb.field; t.size = 0.45; t.flow = 0.0; t.noise = 0.0
for fr in range(1, FE + 1, 2):
    t.strength = WS * 0.3 * (0.25 + 0.6 * wind(fr)); tb.keyframe_insert('field.strength', frame=fr)
tb.location = (-3.7, 0, 1.6); tb.keyframe_insert('location', frame=1)
tb.location = (-3.7, 2.5, 2.4); tb.keyframe_insert('location', frame=240)

# ---- bake (frame by frame) and write PC2 of the cloth result
import time
t0 = time.time()
frames = {o.name: [] for o in curs}
for fr in range(1, FE + 1):
    sc.frame_set(fr)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in curs:
        ev = o.evaluated_get(dg)
        frames[o.name].append([tuple(v.co) for v in ev.data.vertices])   # cloth works in local = world (identity matrix)
    if fr % 10 == 0: print('SIMFRAME', fr, round(time.time() - t0, 1), flush=True)
for n, fl in frames.items():
    nv = len(fl[0])
    with open(os.path.join(OUT, n + '.pc2'), 'wb') as fh:
        fh.write(struct.pack('<12siiffi', b'POINTCACHE2\0', 1, nv, 1.0, 1.0, len(fl)))
        for vs in fl:
            for co in vs: fh.write(struct.pack('<fff', *co))
# metrics: deepest point into the wall/sill, max reach into the room
for o in curs:
    fl = frames[o.name]
    minx = min(co[0] for vs in fl for co in vs); maxx = max(co[0] for vs in fl for co in vs)
    print('CURTAIN', o.name, 'x range', round(minx, 3), round(maxx, 3))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'sim.blend'))
print('SIM_DONE', round(time.time() - t0, 1))
