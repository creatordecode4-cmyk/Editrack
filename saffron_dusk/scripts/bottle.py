"""Saffron Dusk 50 ml bottle. H = 1.0 unit, base centre at the origin, label faces -Y.
Measured from ref/08.jpg (heights/widths) and 05/07/03 (corner cut, depth). Depth is an estimate."""
import bpy, bmesh, os, math, json
from mathutils import Vector, noise
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W,D,ZE,CH=.428,.330,.586,.042          # glass width, depth, shoulder height, corner cut
ZR0,ZR1,RR=.606,.660,.1325             # black collar
SLV,ACT,NOZ_Z,NOZ_AZ=.754,.841,.806,12.  # top of sleeve, top of actuator, orifice height, spray direction (deg from +X toward the back)
FRONT=-D/2
# ---------- materials
def mat(name,**k):
    m=bpy.data.materials.new('MAT_'+name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m
def volume(m,color,density):
    n=m.node_tree; v=n.nodes.new('ShaderNodeVolumeAbsorption'); v.inputs['Color'].default_value=(*color,1)
    v.inputs['Density'].default_value=density; n.links.new(v.outputs[0],n.nodes['Material Output'].inputs['Volume'])
def decal(name,png,col,metal,rough):
    m=mat(name,Base_Color=(*col,1),Metallic=metal,Roughness=rough); n=m.node_tree
    t=n.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'{R}/tex/{png}.png'); t.image.pack(); t.image.colorspace_settings.name='Non-Color'
    t.extension='CLIP'; n.links.new(t.outputs['Color'],n.nodes['Principled BSDF'].inputs['Alpha']); return m
# ---------- mesh helpers
def link(name,bm,m,smooth=True):
    me=bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); o.data.materials.append(m); return o
def loft(bm,rings):
    vs=[[bm.verts.new(p) for p in r] for r in rings]; n=len(vs[0])
    for a,b in zip(vs,vs[1:]):
        for i in range(n): bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
    return vs
def octa(w,d,c,z):
    x,y=w/2,d/2; return [(-x+c,-y,z),(x-c,-y,z),(x,-y+c,z),(x,y-c,z),(x-c,y,z),(-x+c,y,z),(-x,y-c,z),(-x,-y+c,z)]
def bevel(o,w,seg=4,ang=20):
    b=o.modifiers.new('bevel','BEVEL'); b.width=w; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=math.radians(ang); b.harden_normals=True
def superring(w,d,z,p,n=96):
    out=[]
    for i in range(n):
        t=2*math.pi*i/n; c,s=math.cos(t),math.sin(t)
        out.append((w/2*math.copysign(abs(c)**(2/p),c),d/2*math.copysign(abs(s)**(2/p),s),z))
    return out
def lathe(name,prof,m,n=128):
    bm=bmesh.new(); vs=loft(bm,[[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for i in range(n)] for r,z in prof])
    bm.faces.new(vs[0]); bm.faces.new(vs[-1]); return link(name,bm,m)
# ---------- cavity profile: narrow behind the plate, U-shaped floor (front view of ref 08)
def cavity(shrink=0.):
    pr=[]
    for i in range(21):                                  # U floor: flat middle, wide corners
        t=i/20*math.pi/2; pr.append((.052+.096*math.sin(t),.162+.105*(1-math.cos(t))))
    pr+=[(.1505,.315),(.1530,.36),(.155,.40),(.155,.52)]
    for i in range(1,9):
        t=i/8*math.pi/2; pr.append((.155-.075*(1-math.cos(t)),.52+.042*math.sin(t)))
    return [(h-shrink,z) for h,z in pr]
def build():
    M={}
    M['glass']=mat('Glass',Base_Color=(1,1,1,1),Roughness=0.0,IOR=1.5,Transmission_Weight=1.)
    M['liquid']=mat('Liquid',Base_Color=(1,1,1,1),Roughness=0.0,IOR=1.36,Transmission_Weight=1.); volume(M['liquid'],(.992,.895,.62),13)
    M['cap']=mat('Cap',Base_Color=(.80,.795,.775,1),Roughness=.30,Coat_Weight=.25,Coat_Roughness=.12,Subsurface_Weight=.05,Subsurface_Scale=.02)
    M['collar']=mat('Collar',Base_Color=(.008,.006,.008,1),Roughness=.10,Coat_Weight=.5,Coat_Roughness=.04)
    M['gold']=mat('Gold',Base_Color=(.34,.195,.045,1),Metallic=1.,Roughness=.22)
    M['tube']=mat('Tube',Base_Color=(1,1,1,1),Roughness=.03,IOR=1.022,Transmission_Weight=1.)
    M['pump']=mat('Pump',Base_Color=(.009,.008,.010,1),Roughness=.10,Coat_Weight=.6,Coat_Roughness=.04)
    M['t_name']=decal('NameText','name_text',(.47,.255,.050),.75,.36)
    M['t_flower']=decal('Flower','flower',(.022,.020,.018),0,.9)
    # glass shell: octagonal block with the cavity as an inner surface (normals face the air inside)
    bm=bmesh.new(); f=.016
    v=loft(bm,[octa(W-2*f,D-2*f,CH-f*.4,0),octa(W,D,CH,f+.012),octa(W,D,CH,ZE-.010),octa(W-.020,D-.020,CH-.004,ZE)])
    bm.faces.new(v[0]); bm.faces.new(v[-1]); body=link('BTL_Glass',bm,M['glass'],True); bevel(body,.006)
    bm=bmesh.new(); pr=cavity(); dep=(D-.075)/.31
    v=loft(bm,[superring(2*h,2*h*dep,z,3.6) for h,z in pr]); bm.faces.new(v[0]); bm.faces.new(v[-1])
    cav=link('BTL_Cavity',bm,M['glass'])
    b=body.modifiers.new('cavity','BOOLEAN'); b.object=cav; b.operation='DIFFERENCE'; b.solver='EXACT'
    cav.hide_render=True; cav.hide_viewport=True
    # liquid overlaps the glass slightly: the standard way to get a correct glass/liquid border
    lz=.532; bm=bmesh.new(); pr=[(h,z) for h,z in cavity(-.0012) if z<lz-.004]
    pr[0]=(pr[0][0],pr[0][1]-.0012); pr+=[(pr[-1][0],lz)]
    v=loft(bm,[superring(2*h,2*h*dep,z,3.6) for h,z in pr]); bm.faces.new(v[0]); bm.faces.new(v[-1]); link('BTL_Liquid',bm,M['liquid'])
    lathe('BTL_Neck',[(.102,ZE-.004),(.108,ZE+.003),(.108,ZE+.009),(.104,ZE+.012),(.104,ZR0+.003)],M['glass'])
    # collar stays with the bottle; the cap lifts off it and shows the pump
    c=lathe('BTL_Collar',[(.100,ZR0),(RR,ZR0),(RR,ZR1),(.100,ZR1)],M['collar']); bevel(c,.0045,5,40)
    # pump measured from ref/02_pump.jpg (cap off): gloss black, collar : sleeve : actuator width = 604 : 377 : 295 px
    arc=lambda r,z,rad:[(r-rad+rad*math.cos(t*math.pi/16),z-rad+rad*math.sin(t*math.pi/16)) for t in range(9)]
    lathe('BTL_Sleeve',[(.060,ZR1-.004),(.0845,ZR1-.004),(.0845,ZR1+.004),(.0828,ZR1+.007)]+arc(.0828,SLV,.013)+[(.0668,SLV),(.0662,SLV-.006),(.060,SLV-.006)],M['pump'])
    act=lathe('BTL_Actuator',[(.050,SLV-.030),(.0648,SLV-.030)]+arc(.0648,ACT,.005)+[(.050,ACT-.0012),(.020,ACT-.0022)],M['pump'])
    # the orifice faces the spray direction; it is not visible in the photo, so size and height are a guess
    a=math.radians(NOZ_AZ); lathe('BTL_Orifice',[(.0022,-.004),(.0022,.0012),(.0030,.0020),(.0088,.0020),(.0098,.0010),(.0098,-.004)],M['pump'],48)
    o=bpy.data.objects['BTL_Orifice']; o.location=(.0640*math.cos(a),.0640*math.sin(a),NOZ_Z); o.rotation_euler=(0,math.pi/2,a)
    lathe('BTL_Gasket',[(.030,ZR0-.005),(.099,ZR0-.005),(.099,ZR0+.0005),(.030,ZR0+.0005)],mat('Gasket',Base_Color=(.8,.8,.78,1),Roughness=.45))
    lathe('BTL_PumpBody',[(.012,.520),(.018,.523),(.018,.575),(.022,.578),(.022,ZE)],M['tube'],48)
    cu=bpy.data.curves.new('BTL_SprayTube','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0062; cu.bevel_resolution=6
    s=cu.splines.new('BEZIER'); s.bezier_points.add(2)
    for q,co,h in zip(s.bezier_points,((0,0,.530),(-.0282,.100,.425),(-.0282,.100,.172)),((0,0,-.045),(0,0,-.040),(0,0,-.05))):
        q.co=co; q.handle_right=Vector(co)+Vector(h); q.handle_left=Vector(co)-Vector(h)
    t=bpy.data.objects.new('BTL_SprayTube',cu); bpy.context.collection.objects.link(t); cu.materials.append(M['tube'])
    # gold plate: softly domed metal sitting in a shallow recess of the front glass
    pw,ph,pz=.272,.0980,.4560
    def rrect(w,h,r,y,k=8):
        return [(cx*(w/2-r)+r*math.cos(math.radians(a0+i*90/k)),y,pz+cz*(h/2-r)+r*math.sin(math.radians(a0+i*90/k)))
                for cx,cz,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for i in range(k+1)]
    bm=bmesh.new(); v=loft(bm,[rrect(pw+.018,ph+.018,.013,FRONT-.01),rrect(pw+.018,ph+.018,.013,FRONT-.0004),rrect(pw+.012,ph+.012,.010,FRONT+.0035),rrect(pw+.006,ph+.006,.008,FRONT+.0052)])
    bm.faces.new(v[0]); bm.faces.new(v[-1]); rc=link('BTL_Recess',bm,M['glass']); rc.hide_render=rc.hide_viewport=True
    b=body.modifiers.new('recess','BOOLEAN'); b.object=rc; b.operation='DIFFERENCE'; b.solver='EXACT'
    wn=body.modifiers.new('flat','WEIGHTED_NORMAL'); wn.mode='FACE_AREA'; wn.weight=100; wn.thresh=.01   # flat faces stay optically flat
    H0,DOME=.0012,.0040; back=FRONT+.0047; edge=FRONT-H0
    dome=lambda x,z:edge-DOME*max(0,1-(2*x/pw)**2)*max(0,1-(2*(z-pz)/ph)**2)
    bm=bmesh.new(); N=26; rings=[rrect(pw,ph,.007,back),rrect(pw,ph,.007,edge+.0008),rrect(pw-.0012,ph-.0012,.0064,edge+.0002)]
    for j in range(1,N):
        f=1-j/N; rings.append([(x*f,dome(x*f,pz+(z-pz)*f),pz+(z-pz)*f) for x,_,z in rrect(pw-.0024,ph-.0024,.0058,0)])
    v=loft(bm,rings); bm.faces.new(v[0]); c=bm.verts.new((0,dome(0,pz),pz)); n=len(v[-1])
    for i in range(n): bm.faces.new((v[-1][i],v[-1][(i+1)%n],c))
    link('LBL_Plate',bm,M['gold'])
    im=bpy.data.images.load(f'{R}/tex/plate_text.png'); im.pack(); im.colorspace_settings.name='Non-Color'
    tw=.2385; th=tw*im.size[1]/im.size[0]; n=M['gold'].node_tree; P=n.nodes['Principled BSDF']
    g=n.nodes.new('ShaderNodeNewGeometry'); se=n.nodes.new('ShaderNodeSeparateXYZ'); co=n.nodes.new('ShaderNodeCombineXYZ'); n.links.new(g.outputs['Position'],se.inputs[0])
    for ax,sc,of,i in(('X',tw,0,0),('Z',th,.4580,1)):
        q=n.nodes.new('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; q.inputs[1].default_value=1/sc; q.inputs[2].default_value=.5-of/sc
        n.links.new(se.outputs[ax],q.inputs[0]); n.links.new(q.outputs[0],co.inputs[i])
    t=n.nodes.new('ShaderNodeTexImage'); t.image=im; t.extension='CLIP'; n.links.new(co.outputs[0],t.inputs[0])
    mx=n.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs['A'].default_value=P.inputs['Base Color'].default_value; mx.inputs['B'].default_value=(.90,.885,.85,1)
    n.links.new(t.outputs['Color'],mx.inputs['Factor']); n.links.new(mx.outputs['Result'],P.inputs['Base Color'])
    for sock,lo,hi in(('Metallic',1,0),('Roughness',.20,.5)):
        r=n.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value=lo; r.inputs['To Max'].default_value=hi; n.links.new(t.outputs['Color'],r.inputs['Value']); n.links.new(r.outputs[0],P.inputs[sock])
    def quad(name,cx,cz,w,h,y,m):
        bm=bmesh.new(); uv=bm.loops.layers.uv.new(); q=[bm.verts.new((cx+a*w/2,y,cz+b*h/2)) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
        f=bm.faces.new(q)
        for l,c in zip(f.loops,((0,0),(1,0),(1,1),(0,1))): l[uv].uv=c
        me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); me.materials.append(m); return o
    quad('LBL_Name',.0035,.1005,.1585,.1585*1890/2558*1.02,FRONT-.0006,M['t_name'])
    # anchor: the stem foot in ref 08 is at px (480,925) of the body crop = world (-.0285, .172)
    bx=json.load(open(f'{R}/tex/flower.json')); u=.000479; X=lambda p:(p+290-480)*u-.0285; Z=lambda p:.172-(p+374-925)*u
    quad('LBL_Flower',(X(bx[0])+X(bx[2]))/2,(Z(bx[1])+Z(bx[3]))/2,(bx[2]-bx[0])*u,(bx[3]-bx[1])*u,D/2-.0006,M['t_flower'])
    M['t_flower'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0
    build_cap(M['cap'])
    root=bpy.data.objects.new('BTL_Root',None); bpy.context.collection.objects.link(root)
    for o in bpy.context.collection.objects:
        if o.name[:4] in('BTL_','LBL_','CAP_') and o is not root: o.parent=root
    return M
# ---------- cap: silhouette traced from ref 07 (scripts/trace_cap.py), thumb scoop on the front
def build_cap(m):
    import numpy as np
    A=np.loadtxt(R+'/scripts/cap_outline.csv',delimiter=','); A=np.c_[1-(1-A[:,0])*(1-ZR1)/.329,A[:,1:]]; A=A[np.argsort(A[:,0])]; A=A[A[:,0]<.992]
    zt,lt,rt=A[-1]; n=192; N=130; rings=[]; z0=ZR1
    def prof(z):
        if z<zt: return np.interp(z,A[:,0],A[:,1]),np.interp(z,A[:,0],A[:,2])
        k=math.sqrt(max(0,(1-z)/(1-zt))); c=(lt+rt)/2; h=(rt-lt)/2*k; return c-h,c+h
    for j in range(N):
        z=z0+(.99985-z0)*math.sin(j/(N-1)*math.pi/2); l,r=prof(z); w=max(0,1-(z-z0)/.045)**1.6; l,r=l+(-.1300-l)*w,r+(.1300-r)*w; cx,h=(l+r)/2,(r-l)/2
        rings.append([(cx+h*math.cos(2*math.pi*i/n),.93*h*math.sin(2*math.pi*i/n),z) for i in range(n)])
    bm=bmesh.new(); v=loft(bm,rings); bm.faces.new(v[-1]); bm.faces.new(v[0])
    C=Vector((.016,.857)); th=math.radians(-53); u=(math.cos(th),math.sin(th))
    for q in bm.verts:
        if q.co.y>=0: continue
        dx,dz=q.co.x-C.x,q.co.z-C.y; rr=math.hypot((dx*u[0]+dz*u[1])/.132,(-dx*u[1]+dz*u[0])/.080)
        k=1/(1+math.exp((rr-.93)/.105)); target=-.080-.35*(rr*.08)**2*8      # shallow dish with a soft lip
        q.co.y+=(max(q.co.y,target)-q.co.y)*k
    o=link('CAP_Stone',bm,m); s=o.modifiers.new('sm','SMOOTH'); s.iterations=14; s.factor=.5
    # hollow underside so the cap clears the pump when it lifts
    h=lathe('CAP_Hollow',[(.0875,ZR1-.02),(.0875,SLV+.004),(.0682,SLV+.007),(.0682,ACT+.004)],m); h.hide_render=h.hide_viewport=True
    b=o.modifiers.new('hollow','BOOLEAN'); b.object=h; b.operation='DIFFERENCE'; b.solver='EXACT'; return o
