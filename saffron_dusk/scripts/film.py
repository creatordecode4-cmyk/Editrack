"""Phase 2 grey animatic. usage: film.py OUTDIR THREADS part/of [frames a,b,c | a-b]   (skips frames that already exist)"""
import bpy,bmesh,sys,os,math,time,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import shots as K, bottle
from mathutils import Vector,Matrix
R=bottle.R; DOFK=.25      # CHANGE: H is 1 m to Blender but about 0.12 m in real life, so f-numbers are scaled
def grey(n,v,rough=.6,spec=.3):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(v,v,v,1); b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=spec; return m
def emit(n,col,st=1.):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); e=t.nodes.new('ShaderNodeEmission'); o=t.nodes.new('ShaderNodeOutputMaterial'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=st; t.links.new(e.outputs[0],o.inputs[0]); return m
def obj(n,verts,faces,m,smooth=False):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(map(float,v)) for v in verts],[],faces); me.validate(); 
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); return o
def tube(path,r,n=8):
    path=[np.array(p,float) for p in path]; r=np.broadcast_to(r,(len(path),)); V=[];F=[]
    for i,p in enumerate(path):
        d=path[min(i+1,len(path)-1)]-path[max(i-1,0)]; d=d/np.linalg.norm(d); a=np.cross(d,(0,0,1) if abs(d[2])<.9 else (1,0,0)); a/=np.linalg.norm(a); b=np.cross(d,a)
        V+=[p+r[i]*(a*math.cos(2*math.pi*k/n)+b*math.sin(2*math.pi*k/n)) for k in range(n)]
        if i: F+=[((i-1)*n+k,(i-1)*n+(k+1)%n,i*n+(k+1)%n,i*n+k) for k in range(n)]
    return V,F
def petal(L,W,cup,curl,nu=10,nv=6):
    """petal along +X from the origin, opening toward +Z"""
    V=[];F=[]
    for i in range(nu+1):
        u=i/nu; w=W*(math.sin(math.pi*min(1,u*.92+.08))**.75)*(1 if u<.99 else .05)
        for j in range(nv+1): s=2*j/nv-1; V.append((L*u,w*s,cup*(s*s)*W+curl*L*u*u))
        if i: F+=[((i-1)*(nv+1)+j,(i-1)*(nv+1)+j+1,i*(nv+1)+j+1,i*(nv+1)+j) for j in range(nv)]
    return np.array(V),F
def join(parts):
    V=[];F=[]
    for v,f in parts: k=len(V); V+=list(map(tuple,v)); F+=[tuple(i+k for i in q) for q in f]
    return V,F
def flower(n,L,W,cup,curl,tilt,twist=0):
    ps=[]
    for i in range(n):
        v,f=petal(L,W,cup,curl); a=math.radians(tilt); v=np.c_[v[:,0]*math.cos(a)-v[:,2]*math.sin(a),v[:,1],v[:,0]*math.sin(a)+v[:,2]*math.cos(a)]
        b=2*math.pi*i/n+twist; v=np.c_[v[:,0]*math.cos(b)-v[:,1]*math.sin(b),v[:,0]*math.sin(b)+v[:,1]*math.cos(b),v[:,2]]; ps.append((v,f))
    return ps
def M4(p,Rm): m=Matrix.Identity(4); m=Matrix([[*map(float,Rm[i]),float(p[i])] for i in range(3)]+[[0,0,0,1]]); return m
class Film:
    def __init__(s):
        bpy.ops.wm.read_factory_settings(use_empty=True); sc=s.sc=bpy.context.scene; bottle.build()
        g={k:grey('G_'+k,*v) for k,v in dict(body=(.34,.35),plate=(.60,.4),cap=(.72,.4),collar=(.05,.25),stone=(.20,.75),petal=(.62,.6),dark=(.10,.6),wood=(.38,.7),spray=(.9,.5)).items()}
        kill=('BTL_Cavity','BTL_Liquid','BTL_Gasket','BTL_PumpBody','BTL_SprayTube','LBL_Flower','BTL_Recess')
        for o in list(sc.collection.all_objects):
            if o.name in kill:
                if o.name in('BTL_Cavity','BTL_Recess'): continue
                bpy.data.objects.remove(o); continue
            m={'BTL_Glass':'body','BTL_Neck':'body','LBL_Plate':'plate','CAP_Stone':'cap','BTL_Collar':'collar','BTL_Pump':'collar'}.get(o.name)
            if m: o.data.materials.clear(); o.data.materials.append(g[m]); o.visible_shadow=False
        for m in bpy.data.objects['BTL_Glass'].modifiers:
            if m.name=='cavity': m.show_render=m.show_viewport=False
        nm=bpy.data.materials['MAT_NameText'].node_tree.nodes['Principled BSDF']; nm.inputs['Base Color'].default_value=(.05,.05,.05,1); nm.inputs['Metallic'].default_value=0
        # plate keeps its lettering: dark plate text mask is part of the gold shader, so re-use it in grey
        gp=bpy.data.materials['MAT_Gold']; P=gp.node_tree.nodes['Principled BSDF']; mx=[n for n in gp.node_tree.nodes if n.bl_idname=='ShaderNodeMix'][0]; mx.inputs['A'].default_value=(.16,.16,.16,1); mx.inputs['B'].default_value=(.9,.9,.9,1)
        for l in list(gp.node_tree.links):
            if l.to_socket==P.inputs['Metallic']: gp.node_tree.links.remove(l)
        P.inputs['Metallic'].default_value=0; pl=bpy.data.objects['LBL_Plate']; pl.data.materials.clear(); pl.data.materials.append(gp)
        s.cap=bpy.data.objects['CAP_Stone']
        # freeze modifiers: static meshes render much faster than re-evaluating booleans on every frame
        dg=bpy.context.evaluated_depsgraph_get()
        for o in list(sc.collection.all_objects):
            if o.type=='MESH' and o.modifiers and o.name not in('BTL_Cavity','BTL_Recess','CAP_Hollow'):
                me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me
        for n in('BTL_Cavity','BTL_Recess','CAP_Hollow'): bpy.data.objects.remove(bpy.data.objects[n])
        s.cap.visible_shadow=True
        # shadow-only proxy, half transparent because real glass lets light through
        px=grey('PROXY',.0); n=px.node_tree; mix=n.nodes.new('ShaderNodeMixShader'); tr=n.nodes.new('ShaderNodeBsdfTransparent'); mix.inputs[0].default_value=.62; n.links.new(tr.outputs[0],mix.inputs[1]); n.links.new(n.nodes['Principled BSDF'].outputs[0],mix.inputs[2]); n.links.new(mix.outputs[0],n.nodes['Material Output'].inputs[0])
        w,d=.205,.156; V=[(x,y,z) for z in(.001,.586) for x,y in((-w,-d),(w,-d),(w,d),(-w,d))]; F=[(0,1,2,3),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
        s.pcap=[obj('PROXY_Body',V,F,px)]
        for o in s.pcap: o.visible_camera=o.visible_glossy=o.visible_diffuse=o.visible_transmission=False
        # stage
        bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); 
        for q in bm.verts: q.co=Vector((q.co.x*2.2,q.co.y*1.4,q.co.z*.09-.045))
        st=bottle.link('SET_Stone',bm,g['stone'],False); bottle.bevel(st,.02,3,40)
        wa=s.water=grey('WATER',.03,.07,.5); t=wa.node_tree; no=t.nodes.new('ShaderNodeTexNoise'); no.noise_dimensions='4D'; no.inputs['Scale'].default_value=2.2; no.inputs['Detail'].default_value=2; tc=t.nodes.new('ShaderNodeNewGeometry'); mp=t.nodes.new('ShaderNodeVectorMath'); mp.operation='MULTIPLY'; mp.inputs[1].default_value=(1,2.6,1)
        bu=t.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.10; bu.inputs['Distance'].default_value=.05
        t.links.new(tc.outputs['Position'],mp.inputs[0]); t.links.new(mp.outputs[0],no.inputs['Vector']); t.links.new(no.outputs[0],bu.inputs['Height']); t.links.new(bu.outputs[0],t.nodes['Principled BSDF'].inputs['Normal']); s.wnoise=no
        obj('SET_Water',[(-3000,-60,-.05),(3000,-60,-.05),(3000,3000,-.05),(-3000,3000,-.05)],[(0,1,2,3)],wa)
        # ingredients
        c=K.CROCUS; ps=[(np.array(v)+(0,0,.125),f) for v,f in flower(6,.140,.040,.5,.18,56)]
        ps.append(tube([(0,0,0),(.004,0,.06),(0,0,.13)],.007)); s.crocus=obj('ING_Crocus',*join(ps),g['petal'],True); s.crocus.location=c
        th=[tube([(0,0,.13),(math.cos(a)*.03,math.sin(a)*.03,.21),(math.cos(a)*.085,math.sin(a)*.085,.245)],.0042) for a in(.3,2.4,4.5)]
        rg=np.random.default_rng(3)
        for i in range(9): x,y,a=rg.uniform(-.09,.14),rg.uniform(-.17,-.05),rg.uniform(0,6.28); th.append(tube([(x,y,.003),(x+.03*math.cos(a),y+.03*math.sin(a),.007),(x+.06*math.cos(a+.4),y+.06*math.sin(a+.4),.003)],.0034))
        o=obj('ING_Threads',*join(th),g['dark'],True); o.location=c
        ps=[(v,f) for v,f in flower(5,K.NR,.022,.35,.12,8)]+[(np.array(v),f) for v,f in [tube([(0,0,0),(0,0,.022)],[.006,.009])]]
        stem=tube([(0,0,-K.STEM[0]),(0,0,-K.STEM[1])],.0038); s.neroli=obj('ING_Neroli',*join(ps+[stem]),g['petal'],True); s.neroli.data.materials.append(g['dark'])
        nf=len(s.neroli.data.polygons)
        for i in range(nf-len(stem[1]),nf): s.neroli.data.polygons[i].material_index=1
        v,f=petal(.05,.017,.5,.2); s.petals=[obj(f'ING_Petal{i}',v,f,g['petal'],True) for i in range(5)]
        for i,p in enumerate(K.PIV):
            hw,hd,h=K.BW/6*.985,K.BD/2,K.BH; V=[(p[0]+x,p[1]+y,z) for z in(0,h) for x,y in((-hw,-hd),(hw,-hd),(hw,hd),(-hw,hd))]; o=obj(f'ING_Cedar{i}',V,F,g['wood']); bottle.bevel(o,.0025,2,40); setattr(s,f'ced{i}',o)
        s.chip=obj('ING_Chip',[(-.014,-.004,-.003),(.014,-.003,-.003),(.012,.005,-.002),(-.012,.004,-.003),(-.012,-.002,.004),(.011,.001,.004)],[(0,1,2,3),(0,4,5,1),(3,2,5,4),(0,3,4),(1,5,2)],g['wood'])
        a=np.linspace(0,2*math.pi,97)[:-1]; n=len(a); s.ringu=np.c_[np.cos(a),np.sin(a),0*a]; s.ring=obj('FX_Ripple',list(s.ringu*.97)+list(s.ringu*1.03),[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],emit('RING',(1,1,1),.6))
        s.spray=obj('FX_Spray',[(0,0,0)]*3,[(0,1,2)],g['spray'])
        # light markers
        warm=(1.,.62,.20); s.edge=obj('FX_EdgeLine',*tube([(-.196,K.FRONT-.001,K.ZE-.001),(.196,K.FRONT-.001,K.ZE-.001)],.0016),emit('EDGE',warm,2.2)); t=s.edge.data.materials[0].node_tree; mx=t.nodes.new('ShaderNodeMixShader'); tr=t.nodes.new('ShaderNodeBsdfTransparent'); e=t.nodes['Emission']; t.links.new(tr.outputs[0],mx.inputs[1]); t.links.new(e.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],t.nodes['Material Output'].inputs[0]); s.emix=mx
        N=64; cv=[(0,0,0)]+[(math.cos(2*math.pi*i/N),math.sin(2*math.pi*i/N),0) for i in range(N)]; cf=[(0,i+1,(i+1)%N+1) for i in range(N)]
        s.sundisc=obj('FX_SunDisc',cv,cf,emit('SUN',(1.,.55,.16),2.6)); s.gsun=obj('FX_GlassSun',cv,cf,emit('GSUN',(1.,.45,.12),1.8))
        for o in(s.edge,s.gsun,s.ring): o.visible_shadow=False; o.visible_diffuse=False
        s.sundisc.visible_shadow=s.sundisc.visible_diffuse=False
        # lights, world, camera
        def light(n,t,size=None):
            l=bpy.data.lights.new(n,t); o=bpy.data.objects.new(n,l); sc.collection.objects.link(o)
            if size: l.shape='RECTANGLE'; l.size,l.size_y=size
            return o
        s.key=light('LGT_Sun','SUN'); s.key.data.angle=math.radians(1.2); s.stripl=light('LGT_Strip','AREA',(.15,2.)); s.key.visible_glossy=False; s.stripl.visible_glossy=False; s.fill=light('LGT_Fill','AREA',(1.5,1.5)); s.aim(s.fill,(-2,-2.5,1.6),(0,0,.5))
        w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; t=w.node_tree; bg=t.nodes['Background']; tc=t.nodes.new('ShaderNodeTexCoord'); se=t.nodes.new('ShaderNodeSeparateXYZ'); ra=t.nodes.new('ShaderNodeValToRGB'); t.links.new(tc.outputs['Generated'],se.inputs[0]); t.links.new(se.outputs[2],ra.inputs[0]); t.links.new(ra.outputs[0],bg.inputs[0])
        e=ra.color_ramp.elements; e[0].position=0; e[0].color=(1,1,1,1); e[1].position=.55; e[1].color=(.25,.25,.25,1); m=e.new(.12); m.color=(.62,.62,.62,1); s.bg=bg
        cd=bpy.data.cameras.new('CAM'); s.cam=bpy.data.objects.new('CAM',cd); sc.collection.objects.link(s.cam); sc.camera=s.cam; cd.sensor_width=36; cd.sensor_fit='HORIZONTAL'; cd.clip_end=5000; cd.dof.use_dof=True
        c=sc.cycles; sc.render.engine='CYCLES'; c.device='CPU'; c.samples=5; c.use_adaptive_sampling=False; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=3; c.diffuse_bounces=2; c.glossy_bounces=2; c.transparent_max_bounces=6; c.seed=11
        sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=.5; sc.render.motion_blur_position='CENTER'
        sc.render.use_persistent_data=True; sc.render.resolution_x,sc.render.resolution_y=640,360; sc.view_settings.view_transform='AgX'; sc.render.image_settings.file_format='PNG'
        s.rest={o.name:(o.matrix_world.copy()) for o in sc.collection.all_objects if o.name[:4] in('BTL_','LBL_')}
    def aim(s,o,loc,at): loc,at=Vector(map(float,loc)),Vector(map(float,at)); o.location=loc; o.rotation_euler=(at-loc).to_track_quat('-Z','Y').to_euler()
    def remesh(s,o,V,F): me=o.data; me.clear_geometry(); me.from_pydata([tuple(map(float,v)) for v in V],[],F); me.update()
    def show(s,o,v): o.hide_render=not v
    def pose(s,f):
        sc=s.sc; loc,tg,lens,fn,fp=K.camera(f); s.cam.rotation_mode='XYZ'; s.aim(s.cam,loc,tg); cd=s.cam.data; cd.lens=lens; cd.dof.aperture_fstop=fn*DOFK; cd.dof.focus_distance=float((fp-loc)@K.basis(K.camera(f))[2])
        a,e=map(math.radians,K.sun(f)); s.key.rotation_euler=Vector((-math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e))).to_track_quat('Z','Y').to_euler(); s.key.data.energy=3.4*K.key(f)
        dm=1-.75*K.dim(f); s.bg.inputs[1].default_value=K.sky(f)
        s.aim(s.stripl,K.strip(f),(0,0,.6)); s.stripl.data.energy=((9*min(1,(f+2)/22)**1.2-2*K.seg(f,62,90)) if f<565 else 7+9*K.seg(f,565,600))
        s.fill.data.energy=22*(.5+K.sky(f))*K.seg(f,60,90); sc.view_settings.exposure=K.exposure(f)
        s.wnoise.inputs['W'].default_value=f*.012
        s.show(s.edge,f<=90); s.edge.scale.x=1+11*K.seg(f,60,80); s.emix.inputs[0].default_value=1-K.seg(f,76,90); s.show(s.crocus,not 325<=f<=468); dz=K.cap(f); s.cap.location.z=dz; s.show(s.pcap[0],f>62)
        t=K.neroli(f); s.show(s.neroli,t is not None)
        if t: s.neroli.matrix_world=M4(*t)
        for i,o in enumerate(s.petals):
            on=253<=f<=324; s.show(o,on)
            if on:
                k=f-253; x,y,z,v=((-.42,-1.6,.55,.0016),(.36,-1.1,.62,.0020),(.52,.9,.75,.0024),(-.62,.6,.52,.0020),(.33,.2,.85,.0026))[i]; o.location=(x+.02*math.sin(k*.05+i),y,z-v*k*1.6); o.rotation_euler=(.6+k*.017+i,k*.011+i*2,k*.02+i)
        t=K.cedar(f)
        for i in range(3):
            o=getattr(s,f'ced{i}'); s.show(o,t is not None)
            if t: o.matrix_world=M4(*t[i])
        t=K.chip(f); s.show(s.chip,t is not None)
        if t: s.chip.matrix_world=M4(*t)
        t=K.ripple(f); s.show(s.ring,t is not None)
        if t: r,b=t; s.ring.location=(K.SPLASH[0],K.SPLASH[1],-.047); s.ring.scale=(r,r,1); s.ring.data.materials[0].node_tree.nodes['Emission'].inputs[1].default_value=.7*b*K.sky(f)/.3
        P,rad=K.spray(f); s.show(s.spray,len(P)>0)
        if len(P): T=np.array([(1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)],float)*.75; V=(P[:,None,:]+T[None]*rad[:,None,None]).reshape(-1,3); s.remesh(s.spray,V,[tuple(4*i+j for j in q) for i in range(len(P)) for q in((0,1,2),(0,3,1),(0,2,3),(1,3,2))])
        t=K.disc(f); s.show(s.sundisc,t is not None)
        if t: cam=K.camera(f); xy,dia=t; L=1500.; r,u,d=K.basis(cam); s.sundisc.matrix_world=M4(cam[0]+K.ray(cam,xy)*L,np.c_[r,u,-d]*(dia/2*L*36/1920/cam[2])); s.sundisc.data.materials[0].node_tree.nodes['Emission'].inputs[1].default_value=2.6*dm
        t=K.sunset(f); s.show(s.gsun,t is not None)
        if t: p,r,q=t; s.gsun.data.materials[0].node_tree.nodes['Emission'].inputs[1].default_value=1.8*q; s.show(s.gsun,q>.02); s.gsun.matrix_world=M4(p+np.array([0,-.0004,0]),np.array([[1,0,0],[0,0,1],[0,1,0]],float)*r)
        sc.frame_set(f)
    def blur(s,f):
        """180-degree shutter for camera, cedar, chip and blossom"""
        take=K.TAKE_OF[K.shot(f)]; mv=[s.cam]; h=.25
        for o in(s.cam,s.neroli,s.ced0,s.ced1,s.ced2,s.chip): o.animation_data_clear()
        s.cam.data.animation_data_clear()
        def put(o,m,t):
            o.rotation_mode='QUATERNION'; l,q,_=m.decompose(); 
            if t>f and q.dot(o.rotation_quaternion)<0: q.negate()
            o.location=l; o.rotation_quaternion=q; o.keyframe_insert('location',frame=t); o.keyframe_insert('rotation_quaternion',frame=t)
        for t in(f-h,f+h):
            c=K.camera(t,take); d=Vector(map(float,c[1]-c[0])); put(s.cam,Matrix.Translation(Vector(map(float,c[0])))@d.to_track_quat('-Z','Y').to_matrix().to_4x4(),t)
            s.cam.data.lens=c[2]; s.cam.data.keyframe_insert('lens',frame=t)
            for o,q in((s.neroli,K.neroli(t) if 254<=f<=310 else None),(s.chip,K.chip(t) if 484<=f<=495 else None),*zip((s.ced0,s.ced1,s.ced2),(K.cedar(t) if 470<=f<=505 else (None,)*3))):
                if q is not None: put(o,M4(*q),t)
    def render(s,f,path): s.pose(f); s.blur(f); s.sc.frame_set(f); s.sc.render.filepath=path+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(path+'.tmp.png',path)
if __name__=='__main__':
    out,th,part=sys.argv[1],int(sys.argv[2]),sys.argv[3]; i,n=map(int,part.split('/')); os.makedirs(out,exist_ok=True)
    fr=range(1,657) if len(sys.argv)<5 else sum([list(range(int(a.split('-')[0]),int(a.split('-')[-1])+1)) for a in sys.argv[4].split(',')],[])
    F=Film(); F.sc.render.threads_mode='FIXED'; F.sc.render.threads=th; t0=time.time(); k=0
    for f in list(fr)[i::n]:
        p=f'{out}/{f:04d}.png'
        if os.path.exists(p) and os.path.getsize(p)>1000: continue
        F.render(f,p); k+=1
    print('DONE',part,k,'frames',round((time.time()-t0)/max(1,k),2),'s/frame',flush=True)
