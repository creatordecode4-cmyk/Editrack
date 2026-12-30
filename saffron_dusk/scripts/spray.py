"""S6 The Golden Breath, frames 313-420.
usage: spray.py VERSION WIDTH SAMPLES FRAME[ FRAME | A-B ...]    VERSION 1 = dark beam, 2 = violet sunset.  MIST=1 only adds the mist again to cached backgrounds
The scene is rendered without mist to out/spray/bg*, then mist.py is added in linear light and the view transform is applied last."""
import bpy,sys,os,math,time,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import look,mist,plants as PL,path
from shots import seg,E1,E2
from mathutils import Vector
R,ZN=look.R,mist.ZN; F0,F1=313,420; FST=.95; APER=1/FST                       # f/2.8 scaled to the small bottle
path.ZN=ZN; A0,A1=path.span('S6')                               # frames before 326 and after 410 are the flights in and out
mixv=lambda a,b,t:np.asarray(a,float)*(1-t)+np.asarray(b,float)*t
def cam(f): return path.pose(f)[:2]
def cap(f): return .68*seg(f,317,334) if f<366 else .68*(1-seg(f,398,414,E2))
def press(f): return -.015*(seg(f,340,343) if f<350 else 1-seg(f,356,362))
NOTE={'thread':(347,398,(.16,-.23,1.36),(.30,-.23,.24)),'petal':(355,409,(.25,.02,1.38),(.345,.02,.26)),'shaving':(363,420,(.27,.20,1.42),(.36,.20,.26))}
def note(n,f):
    a,b,p,q=NOTE[n]; u=(f-a)/(b-a); s={'thread':.010,'petal':.014,'shaving':.012}[n]; h=mixv(p,q,u); h[0]+=s*math.sin(f*.17+len(n)); 
    r={'thread':(.5+f*.030,1.12+.16*math.sin(f*.09),.4+f*.022),'petal':(1.15+.45*math.sin(f*.13),.35*math.cos(f*.13),.9+f*.030),'shaving':(.42+.22*math.sin(f*.10),f*.050,.55+.30*math.sin(f*.07+1))}[n]; return h,r
def focus(f): y=.035*seg(f,344,350)+.165*seg(f,362,392); c,a=cam(f); d=(a-c)/np.linalg.norm(a-c); return float((np.array([.08+y*.6,y,ZN])-c)@d)       # droplets, then petal, then shaving; the near thread stays soft
def shaving(m):
    """thin curl of cedar planed off along the grain"""
    P=PL.Parts(); n=110; w=9; L=.40; V=[];U=[];F=[];W=[]
    for i in range(n+1):
        u=i/n; a=1.2+12.5*u**1.15; r=.070*(1-u)**.75+.013; c=np.array([r*math.cos(a)+.030*(1-u)**3,0,r*math.sin(a)]); hw=.019*(1-.75*abs(2*u-1)**6)*(1+.22*PL.nz(u*9,3.))
        for j in range(w+1): s=2*j/w-1; V.append(c+np.array([0,s*hw+.030*u+.004*PL.nz(u*6,s,2.),0])); U.append((u,s)); W.append((s*hw/.40+.31,u*L/.40+.2,.9))
        if i: F+=[((i-1)*(w+1)+j,(i-1)*(w+1)+j+1,i*(w+1)+j+1,i*(w+1)+j) for j in range(w)]
    o=PL.mesh('ING_Shaving',V,F,m['cedar'],U); a=o.data.attributes.new('wuv','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.asarray(W,float).ravel()); s=o.modifiers.new('t','SOLIDIFY'); s.thickness=.0016; return o
def wallmat():
    """light stand-in for the wet rock shader: the wall is never in focus"""
    m,t,P=PL.nodes('Wall'); g=PL.add(t,'ShaderNodeNewGeometry'); a=PL.add(t,'ShaderNodeTexNoise'); a.inputs['Scale'].default_value=3.1; a.inputs['Detail'].default_value=3; t.links.new(g.outputs['Position'],a.inputs['Vector'])
    t.links.new(PL.ramp(t,a.outputs[0],[(.35,(.018,.015,.018)),(.65,(.060,.050,.056))]),P.inputs['Base Color']); r=PL.add(t,'ShaderNodeMapRange'); r.inputs['From Min'].default_value=.42; r.inputs['From Max'].default_value=.60; r.inputs['To Min'].default_value=.60; r.inputs['To Max'].default_value=.20; t.links.new(a.outputs[0],r.inputs[0]); t.links.new(r.outputs[0],P.inputs['Roughness'])
    b=PL.add(t,'ShaderNodeTexNoise'); b.inputs['Scale'].default_value=16; b.inputs['Detail'].default_value=3; t.links.new(g.outputs['Position'],b.inputs['Vector']); u=PL.add(t,'ShaderNodeBump'); u.inputs['Distance'].default_value=.03; u.inputs['Strength'].default_value=.8; t.links.new(b.outputs[0],u.inputs['Height']); t.links.new(u.outputs[0],P.inputs['Normal']); return m
def wall():
    """shaded rock face far behind the bottle, only ever seen out of focus"""
    X,Z=np.meshgrid(np.linspace(-2.2,2.2,240),np.linspace(-.4,2.4,150)); n=np.vectorize(lambda x,y,z:look.noise.noise((x,y,z))); vo=np.vectorize(lambda x,y,z:(lambda d:d[1]-d[0])(look.noise.voronoi((x,y,z))[0]))
    Y=2.5+.30*n(X*.9,Z*.9,3.)+.14*n(X*2.3,Z*2.3,8.)-.30*np.clip(vo(X*1.6,Z*1.6,5.),0,.5)-.10*np.clip(vo(X*4.5,Z*4.5,9.),0,.4); V=np.c_[X.ravel(),Y.ravel(),Z.ravel()]; a=np.arange(X.size).reshape(X.shape)
    F=np.c_[a[:-1,:-1].ravel(),a[:-1,1:].ravel(),a[1:,1:].ravel(),a[1:,:-1].ravel()]; o=PL.mesh('SET_Wall',V,F.tolist(),wallmat()); q=o.data.attributes.new('wet','FLOAT_VECTOR','POINT'); q.data.foreach_set('vector',np.c_[np.zeros(len(V)),np.clip(.6+1.2*n(X*1.5,Z*1.5,1.).ravel(),0,1),np.zeros(len(V))].ravel()); return o
look.STAGE['shade']=dict(light='#FFC46B',sky=[(0,'#1A0F1F',.55),(.1,'#1A0F1F',.8),(.5,'#2A1A36',.9),(1,'#1A0F1F',.6)],glow='#1A0F1F',shadow='#3A2350')
base=dict(cam=tuple(cam(F0)[0]),at=tuple(cam(F0)[1]),lens=100,f=2.8,focus=(0,0,ZN),dof=FST/2.8)
look.SHOT['spray1']=dict(base,stage='shade',az=200,disc=-20,lamp=20,power=0,expo=.0)
look.SHOT['spray2']=dict(base,stage='violet',az=1.35,disc=.42,lamp=11,power=6.0,expo=.10,cool=60,fill=30)
def build(ver,W,spp):
    s=look.scene(f'spray{ver}',W,spp); C=s.collection; m=PL.mats()
    def area(n,loc,at,size,e,col,only=None):
        l=bpy.data.lights.new('LGT_'+n,'AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=e; l.color=col; o=bpy.data.objects.new('LGT_'+n,l); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); C.objects.link(o); o.visible_camera=False; return o
    if ver==1:
        for o in [o for o in bpy.data.objects if o.name.startswith('LGT_') and o.name!='LGT_PlateCard']: bpy.data.objects.remove(o)
        bpy.data.objects['LGT_PlateCard'].data.energy*=.45
        wall(); vio,plum=look.hexc('#7A5AA8'),look.hexc('#5B4A7A'); area('WallCool',(-1.8,.6,2.6),(.2,2.4,.8),(.8,.8),70,vio); area('WallLow',(1.9,1.0,.2),(.6,2.4,.5),(.4,.4),16,look.hexc('#8A4A5A'))
        area('EdgeL',(-1.05,.45,.85),(0,0,.72),(.07,1.3),8,vio); area('EdgeR',(1.05,.65,.85),(0,0,.72),(.05,1.2),7,look.hexc('#FFC46B')); area('Front',(-1.2,-3.2,1.7),(0,0,.6),(1.4,1.0),42,plum); area('NoteFill',(1.5,-2.2,1.3),(.35,0,.8),(.7,.7),30,look.hexc('#C99AA8'))
        s.view_settings.look='AgX - Medium High Contrast'
    sp=bpy.data.lights.new('LGT_Beam','SPOT'); L=float(np.linalg.norm(mist.BEAM_AIM-mist.BEAM_A)); sp.spot_size=2*math.atan(mist.BEAM_R/L); sp.spot_blend=.10; sp.energy=95 if ver==1 else 60; sp.color=look.hexc('#FFC46B'); sp.shadow_soft_size=.012
    o=bpy.data.objects.new('LGT_Beam',sp); o.location=mist.BEAM_A; o.rotation_euler=Vector(mist.BEAM_AIM-mist.BEAM_A).to_track_quat('-Z','Y').to_euler(); C.objects.link(o); o.visible_camera=False
    A=PL.Parts(); PL.thread_mesh(A,.0048,PL.thread_path(.21,4.)-np.array([.10,0,0]),3); N={'thread':PL.mesh('ING_Thread1',A.V,A.F,m['thread'],A.U)}
    V,F,U=PL.petal(.155,.040,1.05,.55,.42,5,peak=.52,tip=.2,ruffle=.008); N['petal']=PL.mesh('ING_Petal1',V-np.mean(V,0),F,m['neroli'],U); q=N['petal'].modifiers.new('t','SOLIDIFY'); q.thickness=.0030; N['shaving']=shaving(m)
    # animation: only the cap, the actuator, the notes and the camera move
    B=bpy.data.objects; still={n:tuple(B[n].location) for n in('CAP_Stone','CAP_Hollow','BTL_Actuator','BTL_Orifice') if n in B}; cd=s.camera
    for f in range(A0-1,A1+2):
        q=f
        for n,l in still.items(): B[n].location=(l[0],l[1],l[2]+(cap(q) if n[:3]=='CAP' else press(q))); B[n].keyframe_insert('location',frame=f)
        for n,o in N.items():
            o.hide_render=f>NOTE[n][1]; o.keyframe_insert('hide_render',frame=f)
            a,b=NOTE[n][:2]; p,r=note(n,f); o.location=p; o.rotation_euler=r; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
        c,a=cam(q); cd.location=c; cd.rotation_euler=Vector(a-c).to_track_quat('-Z','Y').to_euler(); cd.keyframe_insert('location',frame=f); cd.keyframe_insert('rotation_euler',frame=f); _,_,l,fo,ap=path.pose(f); cd.data.lens=float(l); cd.data.keyframe_insert('lens',frame=f); cd.data.dof.aperture_fstop=float(ap); cd.data.dof.keyframe_insert('aperture_fstop',frame=f)
        w=float((fo-c)@(a-c)/np.linalg.norm(a-c)); cd.data.dof.focus_distance=focus(q) if 326<=f<=410 else w if f<326 else w+(focus(410)-float((path.pose(410)[3]-cam(410)[0])@(cam(410)[1]-cam(410)[0])/np.linalg.norm(cam(410)[1]-cam(410)[0])))*max(0,1-(f-410)/10); cd.data.dof.keyframe_insert('focus_distance',frame=f)
    s.cycles.adaptive_threshold=.08 if W<900 else float(os.environ.get('NOISE',.04))
    s.render.use_motion_blur=True; s.render.motion_blur_shutter=.5; s.render.motion_blur_position='CENTER'; s.render.use_persistent_data=True
    s.render.image_settings.file_format='OPEN_EXR'; s.render.image_settings.color_depth='16'; return s
def finish(s,ver,W,f,src,out):
    H=W*9//16; i=bpy.data.images.load(src); a=np.empty(W*H*4,np.float32); i.pixels.foreach_get(a); a=a.reshape(H,W,4); bpy.data.images.remove(i)
    if mist.T0<=f<=mist.T1: a[...,:3]+=mist.render(f,ver,W,cam,APER,focus(f))[::-1]
    if ver==1: a[...,:3]+=mist.shaft(f,W,cam,path.pose(f)[2])[::-1]
    a[...,3]=1; j=bpy.data.images.new('o',W,H,float_buffer=True,alpha=False); j.pixels.foreach_set(a.ravel()); r=s.render.image_settings; r.file_format='PNG'; r.color_depth='8'; r.color_mode='RGB'; j.save_render(out+'.part.png',scene=s); os.replace(out+'.part.png',out); bpy.data.images.remove(j); r.file_format='OPEN_EXR'; r.color_depth='16'
if __name__=='__main__':
    ver,W,spp=map(int,sys.argv[1:4]); fr=[]
    for a in sys.argv[4:]: x=a.split('-'); fr+=range(int(x[0]),int(x[-1])+1)
    d=os.environ.get('OUT',f'{R}/out/spray'); bg=f'{d}/bg{ver}_{W}'; od=os.environ.get('PNG',f'{d}/v{ver}_{W}'); os.makedirs(bg,exist_ok=True); os.makedirs(od,exist_ok=True); only=os.environ.get('MIST')
    if only: bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=look.SHOT[f'spray{ver}']['expo']
    else:
        s=build(ver,W,spp)
        if os.environ.get('THREADS'): s.render.threads_mode='FIXED'; s.render.threads=int(os.environ['THREADS'])
    for f in fr:
        t=time.time(); e=f'{bg}/{f:04d}.exr'; p=f'{od}/{f:04d}.png'
        if not only and not(os.environ.get('RESUME') and os.path.exists(e)): s.frame_set(f); s.render.filepath=e[:-4]+'.part.exr'; bpy.ops.render.render(write_still=True); os.replace(e[:-4]+'.part.exr',e)
        finish(s,ver,W,f,e,p); print('RENDER_S',ver,f,round(time.time()-t,1),flush=True)
