"""Phase 1 still: same angle and framing as ref/08.jpg. usage: match.py WIDTH SAMPLES"""
import bpy,sys,os,math,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import bottle
from mathutils import Vector
W=int(sys.argv[1]); S=int(sys.argv[2]); R=bottle.R
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; bottle.build()
s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=S; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.seed=7
c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=16; c.transmission_bounces=14; c.transparent_max_bounces=16; c.glossy_bounces=6; c.caustics_refractive=True
s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=.72
def em(name,col,st):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree; n.nodes.clear(); e=n.nodes.new('ShaderNodeEmission'); o=n.nodes.new('ShaderNodeOutputMaterial')
    e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=st; n.links.new(e.outputs[0],o.inputs[0]); return m
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.62,.64,.67,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
# seamless grey sweep
import bmesh
bm=bmesh.new(); F=-.0015; prof=[(-6,F),(2.2,F)]+[(2.2+1.2*math.sin(t*math.pi/16),F+1.2-1.2*math.cos(t*math.pi/16)) for t in range(1,9)]+[(3.4,6)]
v=[[bm.verts.new((x,y,z)) for x in(-6,6)] for y,z in prof]
for a,b in zip(v,v[1:]): bm.faces.new((a[0],a[1],b[1],b[0]))
bottle.link('SET_Sweep',bm,bottle.mat('Sweep',Base_Color=(.66,.665,.68,1),Roughness=.75))
def area(n,loc,at,size,e,col=(1,1,1)):
    l=bpy.data.lights.new('LGT_'+n,'AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=e; l.color=col; o=bpy.data.objects.new('LGT_'+n,l)
    o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); s.collection.objects.link(o); return o
area('Key',(-1.9,-1.3,1.7),(0,0,.6),(1.1,1.5),48)
area('Back',(.2,1.9,1.5),(0,.4,.3),(2.2,1.2),34)
area('Fill',(2.2,-1.6,.9),(0,0,.5),(.6,1.6),9)
for sx in(-1,1):                      # black flags give the glass its dark edges
    bm=bmesh.new(); bm.faces.new([bm.verts.new(p) for p in((sx*.62,-.5,0),(sx*.62,.35,0),(sx*.62,.35,.75),(sx*.62,-.5,.75))]); bottle.link('SET_Flag',bm,bottle.mat('Flag',Base_Color=(.02,.02,.02,1),Roughness=1.),False)
bm=bmesh.new(); bm.faces.new([bm.verts.new(q) for q in((-1.6,-3.4,.50),(1.6,-3.4,.50),(1.6,-3.4,3.2),(-1.6,-3.4,3.2))])   # dark studio behind the camera
bottle.link('SET_Studio',bm,bottle.mat('Studio',Base_Color=(.03,.03,.03,1),Roughness=1.),False)
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('CAM',cam); s.collection.objects.link(co); s.camera=co
# framing: crop box of ref 08 is 1219x2438 px, bottle height 2233 px
d=2.45; co.location=(0,-d,.78); co.rotation_euler=(math.pi/2,0,0); cam.sensor_fit='VERTICAL'; cam.sensor_height=24
front=d-bottle.D/2; cam.lens=24*(front)/(2438/2262); cam.shift_y=0
s.render.resolution_x,s.render.resolution_y=W,W*2; cam.shift_y=-(.78-.483)/(2438/2262)*1.0; cam.shift_x=.006
if os.environ.get('VIEW')=='open':       # check view: 3/4 angle, cap lifted by the Shot 6 distance
    for n in('CAP_Stone','CAP_Hollow'): bpy.data.objects[n].location.z=.22
    co.location=(1.5,-2.3,1.15); co.rotation_euler=(Vector((0,0,.6))-co.location).to_track_quat('-Z','Y').to_euler(); cam.shift_x=cam.shift_y=0; cam.lens=46
if os.environ.get('VIEW')=='pump':       # same view as ref/02_pump.jpg: cap off, seen a little from below, rolled about 9 deg
    for n in('CAP_Stone','CAP_Hollow'): bpy.data.objects[n].location.z=3
    co.location=(-.75,-3.0,.42); q=(Vector((0,0,.70))-co.location).to_track_quat('-Z','Y'); from mathutils import Quaternion; co.rotation_euler=(q@Quaternion((0,0,1),math.radians(4))).to_euler(); cam.shift_x=cam.shift_y=0; cam.lens=120; s.render.resolution_y=W
if os.environ.get('VIEW','')[:2]=='s5':    # Shot 5 start / end camera, 100 mm
    x,z=(.05,.30) if os.environ['VIEW']=='s5a' else (0,.72)
    co.location=(x,-1.75,z); co.rotation_euler=(Vector((0,0,z))-co.location).to_track_quat('-Z','Y').to_euler(); cam.sensor_fit='HORIZONTAL'; cam.sensor_width=36; cam.lens=100; cam.shift_x=cam.shift_y=0
    s.render.resolution_y=W*9//16
s.render.filepath=f'{R}/out/{os.environ.get("VIEW","match")}.png'; t=time.time(); bpy.ops.render.render(write_still=True); print('RENDER_S',round(time.time()-t,1))
if len(sys.argv)>3: bpy.ops.wm.save_as_mainfile(filepath=f'{R}/bottle.blend',compress=True)
if os.environ.get('VIEW'): sys.exit()
from PIL import Image
a=Image.open(f'{R}/ref/08.jpg').convert('RGB').crop((2625,1781,3844,4219)).resize((W,W*2),Image.LANCZOS); b=Image.open(s.render.filepath).convert('RGB')
o=Image.new('RGB',(W*2+10,W*2),'white'); o.paste(a,(0,0)); o.paste(b,(W+10,0)); o.save(f'{R}/out/side.png')
