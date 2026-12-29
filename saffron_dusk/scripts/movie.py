"""The film, fix-brief timeline (Step B). Real light, glass and stone for every shot; S6 comes from spray.py.
usage: movie.py SHOT WIDTH SAMPLES [frames a,b,c-d]   SHOT = S1 S2 S3 S4 S5 S7 (421-516) S9 (517-720) MASK   -> out/movie/WIDTH/####.png
Only the cap and actuator (S6), camera, lights, ingredients and water ever move. The bottle has no keys."""
import bpy,sys,os,math,time,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import look,impact as I,plants as PL,bottle
from shots import seg,bez,mix,E1,E2,E3
from mathutils import Vector,Matrix
R=look.R; ZE=.586; A3=lambda *v:np.array(v,float); hexc=look.hexc
RANGE=dict(S1=(1,64),S2=(49,144),S3=(145,204),S4=(205,264),S5=(265,312),S7=(421,516),S9=(517,720))     # S1 runs on to 64 under the line-to-horizon change
# ---------- cameras: location, target, lens
S1E=(260,2600,22,14,9,8)                                          # S1 light levels: sweep, line, label sweep, label hold, cap rim, side glint
ARC=(4.28,2.28)                                                      # S9 arc in degrees; it ends on the approved hero still
def cam(sh,f):
    if sh=='S1': return A3(0,-2.5,ZE),A3(0,0,ZE),100.
    if sh=='S2':
        k=seg(f,49,138); c,t=mix((0,-4.2,.6),(0,-5.8,1.35),k),mix((0,0,.6),(0,0,.5),k); u=max(0,(f-130)/14)**2.4; return c+A3(-.22,1.15,.10)*u,t+A3(-.36,-.10,-.26)*u,50.
    if sh=='S3': k=seg(f,145,204,E2); return mix((-.48,-.75,1.30),(-.48,-.65,1.15),k),A3(-.48,-.205,.04),100.
    if sh=='S4': return A3(.42,-2.2,.25),A3(.42,-.35,.10),100.
    if sh=='S5': k=seg(f,265,312); z=.30+.25*k; u=max(0,(f-299)/13)**2.; return A3(0,-1.9,z+.05*u),A3(0,0,z+.21*u),100.
    if sh=='S7': return A3(*S7C),A3(*S7T),65.
    a=math.radians(ARC[0]+(ARC[1]-ARC[0])*seg(f,517,624)); return A3(5.4*math.sin(a),-5.4*math.cos(a),.70),A3(0,0,.5),50.
S7C,S7T=(.62,-4.25,.30),(.27,0,.40)
def sunaz_for(c,t,lens,x):                                           # sky azimuth that puts the sun at screen x (1920 wide)
    d=t-c; return math.degrees(math.atan2(d[0],d[1]))+math.degrees(math.atan((x-960)/(1920*lens/36)))
S9AZ=-.59; X9=960+1920*50/36*math.tan(math.radians(S9AZ+ARC[0])); S7AZ=sunaz_for(A3(*S7C),A3(*S7T),65.,X9)
SH=look.SHOT; b=lambda n,**k:dict(SH[n],like=n,**k)
SH['S1']=dict(b('world'),kit='',focus=(0,-.17,ZE),f=4,dof=.45,expo=.0)
SH['S2']=dict(b('world'),kit='crocus neroli',focus=(0,-.165,.45))
SH['S3']=b('saffron',kit='crocus'); SH['S4']=b('neroli',kit='neroli'); SH['S5']=dict(b('glass'),kit='',az=.75)
SH['S7']=dict(b('hero'),kit='crocus neroli cedar',stage='amber',az=S7AZ,disc=.95,f=4,dof=.55,focus=(.40,-.20,.3),expo=.42,fill=46,cool=75,card=.10)
SH['S9']=b('hero',kit='crocus neroli cedar')
# ---------- moving things
def neroli(f,rest,g):
    """falls stem first, tips over on the way, lands at 236, rocks and settles"""
    p1,R1=rest; t=min(1,max(0,(f-205)/31)); k=bez((.42,.10,.80,.86),t); p=p1+A3(.045*(1-k)*math.sin(1.2+t*2.2),-.02*(1-k),.262*(1-k))
    R0=I.rotm(np.radians([-12.,24.,-30.])); R=I.slerp(R0,R1,bez((.45,0,.35,1),t))
    if f>236: u=min(1,(f-236)/20); w=math.radians(9)*math.sin(u*3.3*math.pi)*(1-u)**1.7; R=I.rotm((w,w*.35,0))@R; p=p+A3(0,0,abs(w)*.10)
    return p,R
def thread(f,g):
    """one saffron thread comes to rest on the pile, 145-188"""
    k=seg(f,139,188,(.25,.35,.35,1)); a=A3(-.425,-.045,.30); q=A3(-.478,-.212,g(-.478,-.212)+.034); p=a*(1-k)+q*k; return p,I.rotm((.9*(1-k),.55*(1-k)+.06,math.radians(56)+.7*(1-k)))
def lerpstage(a,b,k):
    A,B=look.STAGE[a],look.STAGE[b]; h=lambda x,y:'#'+''.join('%02x'%round(int(x[i:i+2],16)*(1-k)+int(y[i:i+2],16)*k) for i in(1,3,5))
    return dict(light=h(A['light'],B['light']),glow=h(A['glow'],B['glow']),shadow=h(A['shadow'],B['shadow']),sky=[(p*(1-k)+q*k,h(c,d),u*(1-k)+v*k) for (p,c,u),(q,d,v) in zip(A['sky'],B['sky'])])
def M4(p,R): m=np.eye(4); m[:3,:3]=R; m[:3,3]=p; return Matrix(m.tolist())
class Movie:
    def __init__(s,sh,W,spp):
        s.sh=sh; s.W=W; s.sc=look.scene(sh,W,spp); s.g=look.Rock().z; s.B=bpy.data.objects; s.m=None; s.mov={}; s.static=[]; s.wet=None; a,b=RANGE[sh]; s.a,s.b=a,b; sc=s.sc; B=s.B
        if sh!='S1': s.water()
        getattr(s,'set_'+sh)()
        for f in range(a-1,b+2):
            q=min(max(f,a),b) if sh!='S2' else min(max(f,a),b+1)
            c,t,l=cam(sh,q); o=sc.camera; o.location=c; o.rotation_euler=Vector(t-c).to_track_quat('-Z','Y').to_euler(); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f); fo=s.focus(q); d=(t-c)/np.linalg.norm(t-c); o.data.dof.focus_distance=float((np.asarray(fo,float)-c)@d); o.data.dof.keyframe_insert('focus_distance',frame=f)
        c,t,l=cam(sh,a); sc.camera.data.lens=l
        sc.cycles.adaptive_threshold=.07 if W<900 else .03; sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=.5; sc.render.motion_blur_position='CENTER'; sc.render.use_persistent_data=True; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='16'
    def focus(s,f): return s.fo(f) if hasattr(s,'fo') else SH[s.sh]['focus']
    def key(s,o,fn,a,b):
        """fn(frame) -> 4x4 matrix or None (hidden)"""
        o.rotation_mode='QUATERNION'; last=None
        for f in range(a-1,b+2):
            m=fn(f)
            if m is None: continue
            l,q,_=m.decompose()
            if last is not None and q.dot(last)<0: q.negate()
            last=q; o.location=l; o.rotation_quaternion=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
        s.static.append(lambda f,o=o,fn=fn:setattr(o,'hide_render',fn(f) is None))
        for c in o.children: s.static.append(lambda f,o=c,fn=fn:setattr(o,'hide_render',fn(f) is None))
    def water(s):
        t=bpy.data.objects['SET_Water'].data.materials[0].node_tree; N=[n for n in t.nodes if n.bl_idname=='ShaderNodeTexNoise']
        for n in N: n.noise_dimensions='4D'
        s.static.append(lambda f:[setattr(n.inputs['W'],'default_value',f*.0085*min(2.2,n.inputs['Scale'].default_value**.35)) for n in N])
    def stem(s):
        """a longer stem on the falling blossom: its line picks up the saffron thread's line"""
        V,F,U=PL.tube([(.010,.003,-.055),(.017,.006,-.09),(.016,.010,-.13),(.008,.012,-.175)],[.0042,.0038,.0036,.0040]); o=PL.mesh('ING_NeroliStem',V,F,bpy.data.materials[s.B['ING_Neroli_calyx'].data.materials[0].name],U); o.parent=s.B['ING_Neroli']
    def chips(s,f0,f1):
        S,P,Q,Wt=I.chips(s.g,look.WATER); m=s.B['ING_Splinters'].data.materials[0]; bpy.data.objects.remove(s.B['ING_Splinters']); r=np.random.default_rng(8)
        for i,(l,w,h) in enumerate(S):
            V=[(-l/2,-w/2,-h/2),(l/2*r.uniform(.7,1),-w*.2,-h/3),(l/2,w*.3,-h/3),(-l/2*r.uniform(.8,1),w/2,-h/2),(-l/2,-w/2*r.uniform(.4,1),h/2),(l/2*.9,-w*.15,h/4),(l/2*.85,w*.25,h/4),(-l/2,w/2,h/2)]
            o=PL.mesh(f'ING_Chip{i}',V,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,[(0,0)]*8,False); a=o.data.attributes.new('wuv','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.c_[np.asarray(V)[:,1]*2.5+i*.13,np.asarray(V)[:,0]*2.5+i*.31,np.ones(8)*.8].ravel())
            def pose(f,i=i):
                if f<I.HIT or (Wt[i] and f>Wt[i]+2): return None
                t=min(f-I.HIT,P.shape[1]-1); return M4(P[i,t],I.rotm(Q[i,t]))
            if f0>=500: x=pose(560); o.hide_render=x is None; o.matrix_world=x or Matrix(); continue
            s.key(o,pose,f0,f1)
        s.wet=[(P[i,Wt[i]-I.HIT],int(Wt[i])) for i in range(len(S)) if Wt[i]]
    # ---- one set-up per shot
    def area(s,n,loc,at,size,e,col,link=None):
        l=bpy.data.lights.new('LGT_'+n,'AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=e; l.color=col; o=bpy.data.objects.new('LGT_'+n,l); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); s.sc.collection.objects.link(o); o.visible_camera=False; return o
    def set_S1(s):
        for o in list(s.B):
            if o.name.startswith(('LGT_','SET_')): bpy.data.objects.remove(o)
        t=s.sc.world.node_tree; t.nodes['Background'].inputs[1].default_value=0; gold=hexc('#FFC46B'); C=bpy.data.collections
        gl,pl,cp=C.new('L_Glass'),C.new('L_Plate'),C.new('L_Cap')
        for o in s.B:
            if o.name in('BTL_Glass','BTL_Neck'): gl.objects.link(o)
            elif o.name.startswith('LBL_'): pl.objects.link(o)
            elif o.name.startswith(('CAP_','BTL_Collar')): cp.objects.link(o)
        def L(n,loc,at,size,col,c): o=s.area(n,loc,at,size,0,col); o.light_linking.receiver_collection=c; return o
        E=(0,-.165,ZE); sw=L('Sweep',(0,-.95,1.30),E,(.30,.62),gold,gl); full=L('Line',(0,-.95,1.30),E,(3.4,.62),gold,gl); lab=L('LabelSweep',(0,-1.6,.95),(0,-.165,.45),(.22,.9),gold,pl); lab2=L('LabelHold',(-.7,-2.2,1.2),(0,-.165,.45),(.8,.6),gold,pl); rim=L('CapRim',(-.95,.75,1.0),(0,0,.8),(.06,.9),hexc('#5B4A7A'),cp); side=L('SideGlint',(1.2,.5,.7),(0,0,.5),(.06,1.3),gold,gl)
        def go(f):
            x=-1.4+2.7*seg(f,1,30); out=1-seg(f,40,53); sw.location.x=x; lab.location.x=x*1.15; sw.data.energy=S1E[0]*out; full.data.energy=S1E[1]*seg(f,18,40)*(1-seg(f,47,60)); lab.data.energy=S1E[2]*out*min(1,f/6); lab2.data.energy=S1E[3]*seg(f,16,34)*out; rim.data.energy=S1E[4]*seg(f,2,26)*out; side.data.energy=S1E[5]*seg(f,14,34)*out
        s.static.append(go)
    def set_S2(s):
        s.B['ING_Neroli'].hide_render=True
        for c in s.B['ING_Neroli'].children: c.hide_render=True            # the blossom only arrives in S4
        s.lamps(lambda f:.15+.85*seg(f,50,92,(.3,0,.3,1)),('LGT_StripR','LGT_StripL','LGT_LabelFill','LGT_PlateCard','LGT_NotesFill','LGT_Cool'))
    def lamps(s,k,names):
        e={n:s.B[n].data.energy for n in names if n in s.B}; s.static.append(lambda f:[setattr(s.B[n].data,'energy',v*k(f)) for n,v in e.items()])
    def set_S3(s):
        A=PL.Parts(); PL.thread_mesh(A,.0031,PL.thread_path(.185,9.)-A3(.092,0,0),7); o=PL.mesh('ING_ThreadHero',A.V,A.F,bpy.data.materials[s.B['ING_ThreadPile'].data.materials[0].name],A.U); s.key(o,lambda f:M4(*thread(f,s.g)),145,204); s.fo=lambda f:thread(f,s.g)[0]+A3(0,0,.004)
    def set_S4(s):
        s.stem(); o=s.B['ING_Neroli']; bpy.context.view_layer.update(); m=o.matrix_world.copy(); rest=(np.array(m.translation),np.array(m.to_3x3())); s.key(o,lambda f:M4(*neroli(f,rest,s.g)),205,264); y=look.NER[1]-.02; s.fo=lambda f:(look.NER[0],y,.12)
        s.lamps(lambda f:.80+.55*seg(f,228,252),('LGT_Sun','LGT_Rim'))      # petals warm up from behind as it settles
    def set_S5(s): pass
    def set_S7(s):
        s.stem(); s.chips(421,516); w=I.BH; B=s.B
        blk=PL.cedar('ING_Block',{'cedar':bpy.data.materials[B['ING_Cedar0'].data.materials[0].name]},.44,[(-I.BW,-w),(I.BW,-w),(I.BW-.004,w),(-I.BW+.003,w)],[0,0,0,0],2,(0,-.16)); s.key(blk,lambda f:M4(*I.block(f,s.g)) if f<I.HIT else None,421,516)
        bpy.context.view_layer.update()
        for i in range(3):
            o=B[f'ING_Cedar{i}']; m=o.matrix_world.copy(); p1,R1=np.array(m.translation),np.array(m.to_3x3()); s.key(o,lambda f,i=i,p1=p1,R1=R1:M4(*I.piece(i,f,p1,R1,s.g)) if f>=I.HIT else None,421,516)
        SPL=((.50,-1.42,18),(.86,-1.30,22))                        # two chips fly forward into the open water in front of the rock, where the rings can be seen
        for j,(x,y,n) in enumerate(SPL):
            src=B[f'ING_Chip{j}']; o=bpy.data.objects.new(f'ING_ChipW{j}',src.data); s.sc.collection.objects.link(o); vz=(look.WATER-.10+I.G/2*n*n)/n
            s.key(o,lambda f,x=x,y=y,n=n,vz=vz,j=j:M4((.46+(x-.46)*(f-I.HIT)/n,-.12+(y+.12)*(f-I.HIT)/n,.10+vz*(f-I.HIT)-I.G/2*(f-I.HIT)**2),I.rotm((.5*(f-I.HIT),.33*(f-I.HIT),j))) if 0<=f-I.HIT<=n else None,421,516)
        ripple(s,[((x,y),I.HIT+n) for x,y,n in SPL]); side=s.area('Side',(2.3,-.55,.62),(.52,.0,.12),(.5,.6),46,hexc('#FF7A2F')); s.area('WoodFill',(-.4,-2.6,.9),(.5,0,.1),(.9,.6),12,hexc('#FFB080')).visible_glossy=False; side.visible_glossy=False; B['LGT_NotesFill'].visible_glossy=False      # they must not wash out the label plate
        sun=B['LGT_Sun']; keep={n:B[n].data.energy for n in('LGT_LabelFill','LGT_Rim','LGT_NotesFill')}
        def go(f):
            k=seg(f,469,516); st=lerpstage('amber','violet',k); look.world(st,S7AZ,1.0-.58*seg(f,421,516,(.33,.33,.66,.8))); w=[x for x in bpy.data.worlds if x!=s.sc.world]; [bpy.data.worlds.remove(x) for x in w]; warm=hexc(st['light'])
            for n in('LGT_Sun','LGT_LabelFill','LGT_Rim','LGT_NotesFill'): B[n].data.color=warm if n=='LGT_Sun' else tuple(.65*x+.35*.6 for x in warm)
            B['LGT_Cool'].data.color=hexc(st['shadow']); side.data.energy=46*(1-.72*k); s.sc.view_settings.exposure=.42-.02*k; s.sc.cycles.use_denoising=True
        s.static.append(go); a,e=math.radians(74),math.radians(17); sun.rotation_euler=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e))).to_track_quat('Z','Y').to_euler(); sun.data.energy=5.0
        s.static.append(lambda f:setattr(sun.data,'energy',5.0+1.2*seg(f,469,516)))
    def set_S9(s): s.stem(); s.chips(517,720)
    def shoot(s,f,out):
        for fn in s.static: fn(f)
        s.sc.frame_set(f); e=out[:-4]+'.exr'; s.sc.render.filepath=e[:-4]+'.part.exr'; bpy.ops.render.render(write_still=True); os.replace(e[:-4]+'.part.exr',e); s.finish(f,e,out)
    def finish(s,f,e,out):
        W,H=s.W,s.W*9//16; i=bpy.data.images.load(e); a=np.empty(W*H*4,np.float32); i.pixels.foreach_get(a); a=a.reshape(H,W,4); bpy.data.images.remove(i)
        if s.sh=='S7': c,t,l=cam('S7',f); k=seg(f,469,516); d=I.dust(f,W,(c,t),l,mix((1.,.42,.16),(.75,.42,.62),k)); a[...,:3]+=(d[::-1] if not np.isscalar(d) else 0)
        a[...,3]=1; j=bpy.data.images.new('o',W,H,float_buffer=True,alpha=False); j.pixels.foreach_set(a.ravel()); r=s.sc.render.image_settings; r.file_format='PNG'; r.color_depth='8'; r.color_mode='RGB'; j.save_render(out,scene=s.sc); bpy.data.images.remove(j); r.file_format='OPEN_EXR'; r.color_depth='16'
def ripple(s,hits):
    """rings on the water where chips drop in: a travelling wave packet added to the water's bump"""
    t=bpy.data.objects['SET_Water'].data.materials[0].node_tree; A=PL.add; P=t.nodes['Principled BSDF']; prev=P.inputs['Normal'].links[0].from_socket; ge=A(t,'ShaderNodeNewGeometry')
    for p,f0 in hits:
        d=A(t,'ShaderNodeVectorMath',operation='DISTANCE'); d.inputs[1].default_value=(p[0],p[1],look.WATER); t.links.new(ge.outputs['Position'],d.inputs[0]); x=A(t,'ShaderNodeMath',operation='SUBTRACT'); t.links.new(d.outputs['Value'],x.inputs[0])
        sn=A(t,'ShaderNodeMath',operation='MULTIPLY'); sn.inputs[1].default_value=2*math.pi/.085; t.links.new(x.outputs[0],sn.inputs[0]); si=A(t,'ShaderNodeMath',operation='SINE'); t.links.new(sn.outputs[0],si.inputs[0])
        w=A(t,'ShaderNodeMath',operation='DIVIDE'); w.inputs[1].default_value=.13; t.links.new(x.outputs[0],w.inputs[0]); sq=A(t,'ShaderNodeMath',operation='MULTIPLY'); t.links.new(w.outputs[0],sq.inputs[0]); t.links.new(w.outputs[0],sq.inputs[1]); ng=A(t,'ShaderNodeMath',operation='MULTIPLY'); ng.inputs[1].default_value=-1; t.links.new(sq.outputs[0],ng.inputs[0]); ex=A(t,'ShaderNodeMath',operation='EXPONENT'); t.links.new(ng.outputs[0],ex.inputs[0]); hh=A(t,'ShaderNodeMath',operation='MULTIPLY'); t.links.new(si.outputs[0],hh.inputs[0]); t.links.new(ex.outputs[0],hh.inputs[1])
        bu=A(t,'ShaderNodeBump'); bu.inputs['Distance'].default_value=.16; t.links.new(hh.outputs[0],bu.inputs['Height']); t.links.new(prev,bu.inputs['Normal']); prev=bu.outputs[0]
        s.static.append(lambda f,x=x,bu=bu,f0=f0:(setattr(x.inputs[1],'default_value',.015*max(0,f-f0)),setattr(bu.inputs['Strength'],'default_value',0. if f<=f0 else 1.0*math.exp(-(f-f0)/26)*min(1,(f-f0)/3))))
    t.links.new(prev,P.inputs['Normal'])
def mask(W):
    """white bottle on black at the end-card camera, for the 35% background dim"""
    s=Movie('S9',W,16); sc=s.sc; sc.world.node_tree.nodes['Background'].inputs[1].default_value=0; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=0; sc.cycles.use_denoising=False; sc.render.use_motion_blur=False
    def em(n,v): m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); e=t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(v,v,v,1); o=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0],o.inputs[0]); return m
    w,k=em('W',1),em('K',0)
    for o in list(bpy.data.objects):
        if o.type=='LIGHT': bpy.data.objects.remove(o); continue
        if o.type in('MESH','CURVE') and o.data.materials: 
            for i in range(len(o.data.materials)): o.data.materials[i]=w if o.name[:4] in('BTL_','LBL_','CAP_') else k
            for q in o.material_slots: q.link='DATA'
    sc.frame_set(720); r=sc.render.image_settings; r.file_format='PNG'; r.color_depth='8'; r.color_mode='BW'; sc.cycles.samples=64; sc.render.filepath=f'{R}/tex/end_mask_{W}.png'; bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    sh,W,spp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
    if sh=='MASK': mask(W); sys.exit()
    d=os.environ.get('OUT',f'{R}/out/movie/{W}')+('/S1' if sh=='S1' else ''); os.makedirs(d,exist_ok=True); a,b=RANGE[sh]; fr=sum([list(range(int(x.split('-')[0]),int(x.split('-')[-1])+1)) for x in sys.argv[4].split(',')],[]) if len(sys.argv)>4 else range(a,b+1)
    fr=[f for f in fr if not(os.environ.get('RESUME') and os.path.exists(f'{d}/{f:04d}.png'))]
    if not fr: sys.exit()
    t=time.time(); s=Movie(sh,W,spp); print('BUILD_S',sh,round(time.time()-t,1),flush=True)
    if os.environ.get('THREADS'): s.sc.render.threads_mode='FIXED'; s.sc.render.threads=int(os.environ['THREADS'])
    for f in fr: t=time.time(); s.shoot(f,f'{d}/{f:04d}.png'); print('RENDER_S',sh,f,round(time.time()-t,1),flush=True)
