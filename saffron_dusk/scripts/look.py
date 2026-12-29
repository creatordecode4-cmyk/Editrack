"""Step A look: lit scene with real glass, wet rock, ingredients and one light stage per shot.
usage: look.py SHOT WIDTH SAMPLES [out.png]   SHOT = world | saffron | neroli | glass | hero"""
import bpy,bmesh,sys,os,math,time,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import bottle,plants as PL
from mathutils import Vector,Matrix,noise
R=bottle.R; hexc=lambda h:tuple((lambda c:c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4)(int(h[i:i+2],16)/255) for i in(1,3,5))
CRO=(-.60,.00); CRB=(-.620,-.050); NER=(.42,-.35); CED=(.52,.05); WATER=-.10
# ---------- stages: palette from the fix prompt. sky stops go from the horizon to the zenith
STAGE={
 'gold':  dict(light='#FFC46B',sky=[(0,'#FFB85C',.95),(.028,'#F0944E',.70),(.070,'#A8627C',.42),(.17,'#5B4A7A',.34),(1,'#33285A',.22)],glow='#FF9A34',shadow='#5B4A7A'),
 'amber': dict(light='#FF7A2F',sky=[(0,'#FF7A2F',.80),(.018,'#E24E24',.46),(.055,'#7E2A48',.28),(.16,'#3A2350',.26),(1,'#1E1236',.18)],glow='#FF6A1C',shadow='#3A2350'),
 'violet':dict(light='#FF9A66',sky=[(0,'#FF8A5C',.66),(.018,'#B8689A',.46),(.055,'#7A5AA8',.44),(.25,'#5E479A',.34),(1,'#33265F',.20)],glow='#FF7A48',shadow='#4A3A78')}
# frame in the new timeline: world 100, saffron ~175, neroli 230, glass 276, hero 570. cedar is an extra close-up for judging the wood
SHOT={ # camera, target, lens, f, focus | stage | sun azimuth from +Y toward +X, disc elevation, lamp elevation, lamp power | extras
 'world':  dict(cam=(0,-5.532,1.224),at=(0,0,.517),lens=50,f=5.6,focus=(0,-.165,.45),stage='gold',az=31,disc=1.0,lamp=15,power=13,expo=.35,cool=115,fill=34),
 'saffron':dict(cam=(-.48,-.69,1.21),at=(-.48,-.20,.04),lens=100,f=5.6,focus=None,stage='gold',az=-78,disc=8,lamp=17,power=8,expo=.85,dof=1.3),
 'neroli': dict(cam=(.42,-2.2,.25),at=(.42,-.35,.10),lens=100,f=4,focus=None,stage='amber',az=14,disc=3,lamp=19,power=7.5,expo=.30,cool=34),
 'glass':  dict(cam=(0,-1.9,.345),at=(0,0,.345),lens=100,f=4,focus=(0,-.165,.345),stage='amber',az=1.5,disc=.25,lamp=9,power=4.5,expo=.30,fill=62,card=4,dof=.8),
 'cedar':  dict(cam=(1.42,-1.75,.52),at=(.60,.02,.09),lens=85,f=8,focus=(.66,-.10,.09),stage='amber',az=108,disc=3,lamp=26,power=3.2,expo=.95,cool=110),
 'hero':   dict(cam=(.215,-5.396,.70),at=(0,0,.50),lens=50,f=5.6,focus=(0,-.165,.45),stage='violet',az=-.59,disc=.42,lamp=11,power=6.5,expo=.38,cool=85,fill=44)}
# ---------- rock
def load(p,nc=True): i=bpy.data.images.load(f'{R}/tex/cc0/{p}'); i.colorspace_settings.name='Non-Color' if nc else 'sRGB'; return i
TILE=1.35
class Rock:
    def __init__(s):
        from PIL import Image
        d=np.asarray(Image.open(f'{R}/tex/cc0/dark_rock_02_disp_4k.jpg').convert('L').resize((1024,1024),Image.LANCZOS)).astype(float)/255; s.d=(d-d.mean())/max(1e-6,np.ptp(d)); s.puddle=-.0035
        s.x=np.linspace(-2.05,2.05,860); s.y=np.linspace(-1.25,1.55,588); X,Y=np.meshgrid(s.x,s.y); import hashlib,inspect; q=f"{R}/tex/rock_{hashlib.md5((inspect.getsource(Rock.f)+str((CED,WATER,X.shape))).encode()).hexdigest()[:8]}.npz"
        if os.path.exists(q): z=np.load(q); s.H,s.W=z['H'],z['W']
        else: s.H,s.W=s.f(X,Y); np.savez(q[:-4]+f'.{os.getpid()}.npz',H=s.H,W=s.W); os.replace(q[:-4]+f'.{os.getpid()}.npz',q)
    def f(s,X,Y):
        n=np.vectorize(lambda x,y,z:noise.noise((x,y,z))); vo=np.vectorize(lambda x,y,z:(lambda d:d[1]-d[0])(noise.voronoi((x,y,z))[0])); th=np.arctan2(Y-.05,X); rad=np.hypot(X/1.30,(Y-.10)/.80)
        wx,wy=X+.10*n(X*2.2,Y*2.2,3.),Y+.10*n(X*2.2,Y*2.2,13.); big=n(X*1.5,Y*1.5,1.); mid=n(X*4,Y*4,5.); small=n(X*11,Y*11,8.); facet=np.clip(vo(wx*3.1,wy*3.1,2.),0,.5); facet2=np.clip(vo(wx*8,wy*8,4.),0,.4)
        edge=1+.34*n(np.cos(th)*1.2,np.sin(th)*1.2,2.)+.20*n(np.cos(th)*3.1,np.sin(th)*3.1,7.)+.09*n(X*5,Y*5,3.); d=np.clip((rad-edge*.66)/.42,0,1.6)
        h=-.36*(.35*d+.65*np.maximum(0,np.round(d*3.2+.9*mid))/3.2)+.075*big+.030*mid+.010*small+.085*(facet-.25)*np.clip(.35+d*1.5,0,1.2)+.022*(facet2-.2)
        def crag(cx,cy,rx,ry,H,seed):
            q=np.hypot((wx-cx)/rx,(wy-cy)/ry); dome=-.45+(H+.45)*np.clip(1-q**2.2,0,1)**.55+.10*(facet-.25)+.05*(facet2-.2)
            top=H*.80+.05*n(X*3,Y*3,seed+40)-.10*(wx-cx)/rx*(1 if seed%2 else -1)*max(H,.08)+.10*(facet-.25)+.045*(facet2-.2)      # broken, slanted top instead of a cone
            return np.minimum(dome,top)
        for c in((-.86,.40,.46,.34,.27,11.),(-.42,.62,.36,.28,.12,12.),(-.02,.82,.52,.26,.215,20.),(-1.22,.02,.34,.30,.07,15.),(.98,.48,.42,.30,.13,13.),(1.18,-.12,.30,.24,.01,16.),(-.98,-.52,.24,.17,-.02,14.),(1.62,.95,.26,.20,-.01,17.),(-1.72,.72,.22,.18,.02,18.),(.78,-.80,.20,.12,-.05,19.)): h=np.maximum(h,crag(*c))
        u=((X/TILE+.31)%1*1024).astype(int)%1024; v=((-(Y/TILE+.12))%1*1024).astype(int)%1024; h=h+s.d[v,u]*.055
        def flat(h,cx,cy,hx,hy,soft,k0,to): q=np.maximum(np.abs(X-cx)-hx,np.abs(Y-cy)-hy); k=np.clip(1-q/soft,0,1); k=k0*k*k*(3-2*k); return h*(1-k)+to*k
        h=flat(h,-.47,-.19,.17,.13,.12,.96,-.004); h=flat(h,.42,-.35,.05,.05,.14,.85,-.004); h=flat(h,*CED,.16,.10,.14,.90,-.003)
        h=flat(h,0,0,.222,.173,.10,1.,-.0012)                        # level seat: no floating, no intersection
        wet=n(X*1.3+4,Y*1.3,6.)+.5*n(X*3.1,Y*3.1,2.); s.puddle=-.018; pud=(h<s.puddle)&(d<.05)&(wet>-.25); hh=np.where(pud,s.puddle,h); depth=np.clip((s.puddle-h)/.006,0,1)*pud
        low=np.clip(1-(h-WATER)/.05,0,1); return hh,np.stack([depth,np.clip(.5+wet*1.1+low,0,1)],-1)
    def z(s,x,y): 
        i=np.clip(np.searchsorted(s.x,x)-1,0,len(s.x)-2); j=np.clip(np.searchsorted(s.y,y)-1,0,len(s.y)-2); a=(x-s.x[i])/(s.x[1]-s.x[0]); b=(y-s.y[j])/(s.y[1]-s.y[0]); H=s.H
        return float((H[j,i]*(1-a)+H[j,i+1]*a)*(1-b)+(H[j+1,i]*(1-a)+H[j+1,i+1]*a)*b)
    def build(s):
        X,Y=np.meshgrid(s.x,s.y); V=np.c_[X.ravel(),Y.ravel(),s.H.ravel()]; ny,nx=X.shape; a=np.arange(ny*nx).reshape(ny,nx); F=np.c_[a[:-1,:-1].ravel(),a[:-1,1:].ravel(),a[1:,1:].ravel(),a[1:,:-1].ravel()]
        me=bpy.data.meshes.new('SET_Rock'); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,4)); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool)); me.update()
        q=me.attributes.new('wet','FLOAT_VECTOR','POINT'); q.data.foreach_set('vector',np.c_[s.W.reshape(-1,2),np.zeros(len(V))].ravel())
        o=bpy.data.objects.new('SET_Rock',me); bpy.context.scene.collection.objects.link(o)
        m,t,P=PL.nodes('Rock'); A=PL.add; me.materials.append(m)
        g=A(t,'ShaderNodeNewGeometry'); mp=A(t,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/TILE,)*3; mp.inputs['Location'].default_value=(.31,.12,0); t.links.new(g.outputs['Position'],mp.inputs['Vector'])
        T=lambda f,nc=True:(lambda n:(setattr(n,'image',load(f,nc)),setattr(n,'projection','BOX'),setattr(n,'projection_blend',.35),t.links.new(mp.outputs[0],n.inputs[0]),n)[-1])(A(t,'ShaderNodeTexImage'))
        dif,rou,nor=T('dark_rock_02_diff_4k.jpg',False),T('dark_rock_02_rough_4k.jpg'),T('dark_rock_02_disp_4k.png')
        at=A(t,'ShaderNodeAttribute',attribute_name='wet'); sp=A(t,'ShaderNodeSeparateXYZ'); t.links.new(at.outputs['Vector'],sp.inputs[0])
        hs=A(t,'ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=.12; hs.inputs['Value'].default_value=1.9; t.links.new(dif.outputs[0],hs.inputs['Color'])
        dk=A(t,'ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); dk.inputs['B'].default_value=(.46,.44,.50,1); t.links.new(hs.outputs[0],dk.inputs['A']); t.links.new(sp.outputs[1],dk.inputs['Factor']); t.links.new(dk.outputs['Result'],P.inputs['Base Color'])
        nz=A(t,'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=9; nz.inputs['Detail'].default_value=5; t.links.new(g.outputs['Position'],nz.inputs['Vector'])
        w=A(t,'ShaderNodeMath',operation='ADD'); t.links.new(sp.outputs[1],w.inputs[0]); t.links.new(nz.outputs[0],w.inputs[1]); wr=A(t,'ShaderNodeMapRange'); wr.inputs['From Min'].default_value=.75; wr.inputs['From Max'].default_value=1.25; wr.inputs['To Min'].default_value=.55; wr.inputs['To Max'].default_value=.13; t.links.new(w.outputs[0],wr.inputs[0])
        r2=A(t,'ShaderNodeMath',operation='MULTIPLY'); r3=A(t,'ShaderNodeMapRange'); r3.inputs['To Min'].default_value=.75; r3.inputs['To Max'].default_value=1.3; t.links.new(rou.outputs[0],r3.inputs[0]); t.links.new(wr.outputs[0],r2.inputs[0]); t.links.new(r3.outputs[0],r2.inputs[1])
        pr=A(t,'ShaderNodeMix',data_type='FLOAT'); t.links.new(sp.outputs[0],pr.inputs['Factor']); t.links.new(r2.outputs[0],pr.inputs['A']); pr.inputs['B'].default_value=.02; t.links.new(pr.outputs['Result'],P.inputs['Roughness'])
        nm=A(t,'ShaderNodeBump'); nm.inputs['Distance'].default_value=.045; fl=A(t,'ShaderNodeMath',operation='SUBTRACT'); fl.inputs[0].default_value=1.; t.links.new(sp.outputs[0],fl.inputs[1]); t.links.new(nor.outputs[0],nm.inputs['Height']); t.links.new(fl.outputs[0],nm.inputs['Strength'])
        n2=A(t,'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=140; n2.inputs['Detail'].default_value=6; t.links.new(g.outputs['Position'],n2.inputs['Vector']); bu=A(t,'ShaderNodeBump'); bu.inputs['Distance'].default_value=.0022; f2=A(t,'ShaderNodeMath',operation='MULTIPLY'); f2.inputs[1].default_value=.55; t.links.new(fl.outputs[0],f2.inputs[0]); t.links.new(f2.outputs[0],bu.inputs['Strength']); t.links.new(n2.outputs[0],bu.inputs['Height']); t.links.new(nm.outputs[0],bu.inputs['Normal']); t.links.new(bu.outputs[0],P.inputs['Normal'])
        uv=me.uv_layers.new(name='UV'); uv.data.foreach_set('uv',np.c_[V[F.ravel(),0]/TILE,V[F.ravel(),1]/TILE].ravel()); P.inputs['Coat Weight'].default_value=.0; P.inputs['IOR'].default_value=1.45; return o
# ---------- sky with the sun disc in it, so glass and water bend and mirror the real thing
def world(st,az,disc,show=True):
    w=bpy.data.worlds.new('W'); bpy.context.scene.world=w; w.use_nodes=True; t=w.node_tree; A=PL.add; bg=t.nodes['Background']; tc=A(t,'ShaderNodeTexCoord'); sp=A(t,'ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Generated'],sp.inputs[0])
    cr=PL.ramp(t,sp.outputs[2],[(p,tuple(c*k for c in hexc(h))) for p,h,k in st['sky']])
    a,e=math.radians(az),math.radians(disc); D=(math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)); dt=A(t,'ShaderNodeVectorMath',operation='DOT_PRODUCT'); dt.inputs[1].default_value=D; t.links.new(tc.outputs['Generated'],dt.inputs[0]); cur=cr
    def plus(fac,col,k):
        nonlocal cur
        sc=A(t,'ShaderNodeVectorMath',operation='SCALE'); sc.inputs[0].default_value=tuple(c*k for c in col); t.links.new(fac,sc.inputs['Scale']); ad=A(t,'ShaderNodeVectorMath',operation='ADD'); t.links.new(cur,ad.inputs[0]); t.links.new(sc.outputs[0],ad.inputs[1]); cur=ad.outputs[0]
    mx=A(t,'ShaderNodeMath',operation='MAXIMUM'); mx.inputs[1].default_value=0; t.links.new(dt.outputs['Value'],mx.inputs[0])
    for p,k in((10,.13),(120,.40),(1500,1.0)): q=A(t,'ShaderNodeMath',operation='POWER'); q.inputs[1].default_value=p; t.links.new(mx.outputs[0],q.inputs[0]); plus(q.outputs[0],hexc(st['glow']),k)
    r=math.radians(1.05); q=A(t,'ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); q.inputs['From Min'].default_value=math.cos(r*1.06); q.inputs['From Max'].default_value=math.cos(r*.94); t.links.new(dt.outputs['Value'],q.inputs[0]); lp=A(t,'ShaderNodeLightPath'); g1=A(t,'ShaderNodeMapRange'); g1.inputs['To Min'].default_value=1; g1.inputs['To Max'].default_value=.04; gl=A(t,'ShaderNodeMath',operation='SUBTRACT',use_clamp=True); t.links.new(lp.outputs['Is Glossy Ray'],gl.inputs[0]); t.links.new(lp.outputs['Is Transmission Ray'],gl.inputs[1]); t.links.new(gl.outputs[0],g1.inputs[0]); dm=A(t,'ShaderNodeMath',operation='MULTIPLY'); t.links.new(q.outputs[0],dm.inputs[0]); t.links.new(g1.outputs[0],dm.inputs[1]); plus(dm.outputs[0],hexc('#FFA050') if show else (0,0,0),6)
    dv=A(t,'ShaderNodeMath',operation='ADD'); dv.inputs[1].default_value=.045; t.links.new(sp.outputs[2],dv.inputs[0]); cv=A(t,'ShaderNodeCombineXYZ')   # long thin clouds, closer together toward the horizon
    for i in(0,1): q=A(t,'ShaderNodeMath',operation='DIVIDE'); t.links.new(sp.outputs[i],q.inputs[0]); t.links.new(dv.outputs[0],q.inputs[1]); t.links.new(q.outputs[0],cv.inputs[i])
    ms=A(t,'ShaderNodeVectorMath',operation='MULTIPLY'); ms.inputs[1].default_value=(.16,.62,1); t.links.new(cv.outputs[0],ms.inputs[0]); nt=A(t,'ShaderNodeTexNoise'); nt.inputs['Scale'].default_value=1.15; nt.inputs['Detail'].default_value=7; nt.inputs['Roughness'].default_value=.58; nt.inputs['Distortion'].default_value=.5; t.links.new(ms.outputs[0],nt.inputs['Vector'])
    k=A(t,'ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); k.inputs['From Min'].default_value=.50; k.inputs['From Max'].default_value=.72; k.inputs['To Max'].default_value=.62; t.links.new(nt.outputs[0],k.inputs[0]); hz=A(t,'ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); hz.inputs['From Min'].default_value=.012; hz.inputs['From Max'].default_value=.06; t.links.new(sp.outputs[2],hz.inputs[0]); km=A(t,'ShaderNodeMath',operation='MULTIPLY'); t.links.new(k.outputs[0],km.inputs[0]); t.links.new(hz.outputs[0],km.inputs[1])
    cl=A(t,'ShaderNodeMix',data_type='RGBA'); t.links.new(km.outputs[0],cl.inputs['Factor']); t.links.new(cur,cl.inputs['A']); lit=PL.ramp(t,mx.outputs[0],[(.80,tuple(c*.30 for c in hexc(st['shadow']))),(.97,tuple(c*.62 for c in hexc(st['glow']))),(1,tuple(c*.9 for c in hexc(st['glow'])))]); t.links.new(lit,cl.inputs['B']); cur=cl.outputs['Result']
    t.links.new(cur,bg.inputs[0]); bg.inputs[1].default_value=1.; w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=1024; return D
KIT=dict(world='crocus',saffron='crocus',neroli='neroli',hero='crocus neroli cedar',cedar='crocus neroli cedar')
def scene(name,width,spp):
    C=SHOT[name]; kit=C.get('kit',KIT.get(name,'')).split(); name=C.get('like',name)      # like: borrow the lights of another set-up
    st=STAGE[C['stage']]; bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; M=bottle.build(); bot=[o for o in s.collection.all_objects if o.type in('MESH','CURVE')]
    # glass per the fix prompt, amber liquid, readable dip tube; clear parts let tinted light through instead of a black shadow
    M['glass'].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.45; M['tube'].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.10; M['tube'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.93,.95,.96,1)
    v=[n for n in M['liquid'].node_tree.nodes if n.bl_idname=='ShaderNodeVolumeAbsorption'][0]; v.inputs['Color'].default_value=(.995,.83,.42,1); v.inputs['Density'].default_value=9
    for k in('glass','liquid','tube'):
        t=M[k].node_tree; P=t.nodes['Principled BSDF']; lp=PL.add(t,'ShaderNodeLightPath'); tr=PL.add(t,'ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.93,.93,.93,1) if k!='liquid' else (1,.94,.80,1); mx=PL.add(t,'ShaderNodeMixShader'); t.links.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]); t.links.new(P.outputs[0],mx.inputs[1]); t.links.new(tr.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],t.nodes['Material Output'].inputs['Surface'])
    P=M['t_name'].node_tree.nodes['Principled BSDF']; P.inputs['Metallic'].default_value=.30; P.inputs['Roughness'].default_value=.42; P.inputs['Base Color'].default_value=(.80,.46,.12,1)
    rock=Rock(); rock.build(); m=PL.mats(); g=rock.z
    # water
    wm,t,P=PL.nodes('Water'); P.inputs['Base Color'].default_value=(.0006,.0007,.0014,1); P.inputs['Roughness'].default_value=.035; P.inputs['IOR'].default_value=1.33; ge=PL.add(t,'ShaderNodeNewGeometry'); h=None
    for sc,amp,sq in((1.7,.026,2.2),(6.5,.0085,1.7),(19,.0022,1.5),(.35,.06,2.6)):
        mp=PL.add(t,'ShaderNodeVectorMath',operation='MULTIPLY'); mp.inputs[1].default_value=(1,sq,1); t.links.new(ge.outputs['Position'],mp.inputs[0]); nt=PL.add(t,'ShaderNodeTexNoise'); nt.inputs['Scale'].default_value=sc; nt.inputs['Detail'].default_value=2; t.links.new(mp.outputs[0],nt.inputs['Vector']); bu=PL.add(t,'ShaderNodeBump'); bu.inputs['Distance'].default_value=amp; bu.inputs['Strength'].default_value=.8; t.links.new(nt.outputs[0],bu.inputs['Height'])
        if h: t.links.new(h,bu.inputs['Normal'])
        h=bu.outputs[0]
    t.links.new(h,P.inputs['Normal']); PL.mesh('SET_Water',[(-4000,-60,WATER),(4000,-60,WATER),(4000,4000,WATER),(-4000,4000,WATER)],[(0,1,2,3)],wm)
    # ingredients
    if 'crocus' in kit:
        a=PL.crocus('ING_CrocusA',m,.31,.42,1); a.location=(CRO[0],CRO[1],g(*CRO)+.150); a.rotation_euler=(.16,-.12,.3)
        q=(CRO[0]-.15,CRO[1]+.11); c=PL.crocus('ING_CrocusC',m,.25,.20,4); c.location=(*q,g(*q)+.115); c.rotation_euler=(-.02,-.30,1.1)
        b=PL.crocus('ING_CrocusB',m,.185,.92,9,stem=False); b.location=(*CRB,g(*CRB)+.016); b.rotation_euler=(.42,-.12,.55)          # a fallen open bloom beside the threads
        PL.threads('ING_ThreadPile',m,g,(-.462,-.218),46,(.044,.026),5); PL.threads('ING_ThreadStray',m,g,(-.43,-.235),9,(.075,.035),21)
    if 'neroli' in kit:
        a=PL.neroli('ING_Neroli',m,.135); a.rotation_euler=(math.radians(58),0,math.radians(-8)); a.location=(NER[0],NER[1],g(*NER)+.108)
        b=PL.neroli('ING_NeroliB',m,.105,6); b.rotation_euler=(math.radians(34),math.radians(28),.6); b.location=(NER[0]+.165,NER[1]+.075,g(NER[0]+.165,NER[1]+.075)+.070)
        for i,(x,y,z,rx,ry,rz) in enumerate(((.135,-.035,.030,1.25,.55,.2),(-.115,-.01,.024,.35,-1.35,.35))): b=PL.bud(f'ING_Bud{i}',m); b.location=(NER[0]+x,NER[1]+y,g(NER[0]+x,NER[1]+y)+z); b.rotation_euler=(rx,ry,rz)
        for i,(x,y,rot,tl,L) in enumerate(((.03,.055,.25,.06,.27),(-.03,.06,2.85,.10,.23),(.05,.09,1.25,-.25,.24))): l=PL.leaf(f'ING_Leaf{i}',m,L,.055,i+3); l.location=(NER[0]+x,NER[1]+y,g(NER[0]+x,NER[1]+y)+.026); l.rotation_euler=(0,tl,rot)
    if 'cedar' in kit:
        w=.080
        for i,(poly,sp,L,loc,rot) in enumerate((
            ([(-w,-w),(-.010,-w),(-.002,w),(-w,w)],[0,1,0,0],.44,(CED[0]+.05,CED[1]+.06,w),(0,0,.30)),
            ([(-.040,-w),(.040,-w),(.030,w),(-.032,w)],[0,1,0,1],.41,(CED[0]+.055,CED[1]-.115,.044),(math.pi/2,0,.06)),
            ([(-.034,-w),(.036,-w),(.036,w),(-.028,w)],[0,1,0,1],.39,(CED[0]+.055,CED[1]+.045,w*2+.030),(math.radians(80),math.radians(-7),-.34)))):
            o=PL.cedar(f'ING_Cedar{i}',m,L,poly,sp,i*7+2,((-.05,.0,.05)[i],-.16)); o.location=(loc[0],loc[1],g(loc[0],loc[1])+loc[2]); o.rotation_euler=rot
        gr=np.random.default_rng(3); ch=PL.Parts()                                                       # splinters around the break
        for i in range(26):
            x,y=CED[0]+gr.normal(-.10,.13),CED[1]-.17+gr.normal(0,.045); l,wd,a0=gr.uniform(.014,.045),gr.uniform(.0025,.007),gr.uniform(0,6.28); V=np.array([(-l/2,-wd/2,0),(l/2,-wd*.2,.001),(l/2,wd*.3,.001),(-l/2,wd/2,0),(-l/2,-wd/2,.004),(l/2,-wd*.2,.002),(l/2,wd*.3,.002),(-l/2,wd/2,.004)]); V=PL.rz(V,a0)+[x,y,g(x,y)+.003]; ch.put(V,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],[(0,0)]*8)
        o=PL.mesh('ING_Splinters',ch.V,ch.F,m['cedar'],ch.U,False); a=o.data.attributes.new('wuv','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.c_[np.asarray(ch.V)[:,:2]*2.5,np.ones(len(ch.V))].ravel())
    # light
    D=world(st,C['az'],C['disc']); lk=bpy.data.collections.new('LINK_Bottle')
    for o in bot: lk.objects.link(o)
    def area(n,loc,at,size,e,col,only=True):
        l=bpy.data.lights.new('LGT_'+n,'AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=e; l.color=col; o=bpy.data.objects.new('LGT_'+n,l); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); s.collection.objects.link(o); o.visible_camera=False
        if only: o.light_linking.receiver_collection=lk
        return o
    warm,cool=hexc(st['light']),hexc(st['shadow']); a,e=math.radians(C['az']),math.radians(C['lamp']); L=bpy.data.lights.new('LGT_Sun','SUN'); L.energy=C['power']; L.angle=math.radians(1.6); L.color=warm; o=bpy.data.objects.new('LGT_Sun',L); s.collection.objects.link(o); o.visible_glossy=False; o.visible_transmission=False
    o.rotation_euler=Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e))).to_track_quat('Z','Y').to_euler()
    lift=lambda c,k:tuple(x*(1-k)+k for x in c)
    area('StripR',(1.15,.35,.62),(0,0,.45),(.10,1.7),9,lift(warm,.25)); area('StripL',(-1.15,.15,.62),(0,0,.45),(.08,1.7),6,lift(cool,.45))
    area('LabelFill',(-.75,-2.6,1.55),(0,0,.45),(1.5,.9),C.get('fill',26),lift(warm,.55))
    if name!='neroli': cx,cy,cz=C['cam']; k=.46*(-cy-.165); area('PlateCard',(-.35,-.165-k,.456-(cz-.456)*.46+.10),(0,-.165,.456),(.9*k,.22*k),C.get('card',1.1)*k*k*.3,lift(warm,.35))
    area('Cool',(-2.2,-2.6,1.8),(0,0,.1),(1.8,1.8),C.get('cool',20),lift(cool,.15),False)
    area('Rim',(.75,1.5,1.25),(0,0,.80),(.35,.9),C.get('rim',16),warm); area('RimL',(-1.0,1.3,1.1),(0,0,.80),(.25,.9),7,lift(cool,.2))
    if name in('hero','world'): area('NotesFill',(.9,-2.6,1.1),(.1,-.2,.05),(1.0,.7),13 if name=='hero' else 9,lift(warm,.35),False)
    if name=='neroli': area('FrontSoft',(.1,-2.4,.9),(NER[0],NER[1],.1),(1.2,.8),15,lift(warm,.8),False)
    if name=='saffron': area('MacroCool',(.5,-1.0,1.5),(-.48,-.2,.03),(.9,.9),24,lift(cool,.05),False); area('Rake',(-1.9,.1,.42),(-.48,-.2,.03),(.5,.25),9,warm,False)
    for q in('LGT_LabelFill','LGT_Cool'): bpy.data.objects[q].visible_glossy=bpy.data.objects[q].visible_transmission=False     # they light the label, but leave no square glint inside the glass
    for sx in(-1,1):                                                      # dark flags: seen only in the glass
        fm=bottle.mat('Flag',Base_Color=(.004,.003,.006,1),Roughness=1.); f=PL.mesh('SET_Flag',[(sx*.72,-.62,.02),(sx*.72,-.16,.02),(sx*.72,-.16,.95),(sx*.72,-.62,.95)],[(0,1,2,3)],fm); f.visible_camera=f.visible_diffuse=f.visible_shadow=False
    # camera and render
    cd=bpy.data.cameras.new('CAM'); co=bpy.data.objects.new('CAM',cd); s.collection.objects.link(co); s.camera=co; co.location=C['cam']; co.rotation_euler=(Vector(C['at'])-Vector(C['cam'])).to_track_quat('-Z','Y').to_euler(); cd.lens=C['lens']; cd.sensor_width=36; cd.clip_end=9000
    fo=C['focus'] or {'saffron':(-.462,-.222,g(-.462,-.222)+.020),'neroli':(NER[0],NER[1]-.02,g(*NER)+.10)}[name]; dr=(Vector(C['at'])-Vector(C['cam'])).normalized(); cd.dof.use_dof=True; cd.dof.focus_distance=(Vector(fo)-Vector(C['cam'])).dot(dr); cd.dof.aperture_fstop=C['f']*C.get('dof',.45); cd.dof.aperture_blades=0
    s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.seed=7; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=14; c.transmission_bounces=14; c.transparent_max_bounces=16; c.glossy_bounces=5; c.diffuse_bounces=2; c.sample_clamp_indirect=6; c.caustics_refractive=True; c.caustics_reflective=False
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=C['expo']; s.render.resolution_x,s.render.resolution_y=width,width*9//16; return s
if __name__=='__main__':
    n,w,sp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); s=scene(n,w,sp); s.render.filepath=sys.argv[4] if len(sys.argv)>4 else f'{R}/out/look/{n}.png'
    if os.environ.get('THREADS'): s.render.threads_mode='FIXED'; s.render.threads=int(os.environ['THREADS'])
    t=time.time(); bpy.ops.render.render(write_still=True); print('RENDER_S',n,round(time.time()-t,1),flush=True)
