"""Close-up portrait renders of the boy's head from 3 angles (Eevee), to judge face and hair."""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = int(a[3]) if len(a) > 3 else 32
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 640, 640, 100
s.frame_set(int(a[2]))
eye = Vector(bpy.data.objects['HERO_HeadTarget'].location)
cd = bpy.data.cameras.new('cu'); cd.lens = 85; cd.dof.use_dof = False
cam = bpy.data.objects.new('cu', cd); s.collection.objects.link(cam); s.camera = cam
VIEWS = (('front', 110, 0.05), ('window', 175, 0.1), ('top', 60, 0.55))
for n, ang, el in [v for v in VIEWS if len(a) < 5 or v[0] in a[4].split(',')]:
    r = 0.85; A = math.radians(ang)
    cam.location = eye + Vector((r * math.cos(A), r * math.sin(A), el))
    cam.rotation_euler = (eye + Vector((0, 0, 0.02)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = f'{a[1]}_{n}.png'; bpy.ops.render.render(write_still=True)
