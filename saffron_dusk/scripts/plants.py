"""Procedural ingredients: saffron crocus, saffron threads, neroli (orange blossom), split cedar. Units: bottle height = 1 (about 12 cm)."""
import bpy,math,os,numpy as np
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from mathutils import noise,Vector
def nz(x,y=0.,z=0.): return noise.noise((x,y,z))
def nodes(name):
    m=bpy.data.materials.new('MAT_'+name); m.use_nodes=True; return m,m.node_tree,m.node_tree.nodes['Principled BSDF']
def add(t,kind,**k):
    n=t.nodes.new(kind)
    for a,v in k.items():
        if a[0]=='i' and a[1:].isdigit(): n.inputs[int(a[1:])].default_value=v
        else: setattr(n,a,v)
    return n
def ramp(t,fac,stops):
    r=t.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for q,(p,c) in zip(e,stops): q.position=p; q.color=(*c,1)
    t.links.new(fac,r.inputs[0]); return r.outputs[0]
def translucent(t,P,col,amount):
    """thin petal: part of the light passes through"""
    tr=add(t,'ShaderNodeBsdfTranslucent'); mx=add(t,'ShaderNodeMixShader'); mx.inputs[0].default_value=amount; out=t.nodes['Material Output']
    t.links.new(col,tr.inputs[0]); t.links.new(P.outputs[0],mx.inputs[1]); t.links.new(tr.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],out.inputs[0])
def mesh(name,V,F,m,uv=None,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,v)) for v in V],[],F); me.validate()
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if uv is not None:
        a=me.attributes.new('puv','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.c_[np.asarray(uv,float),np.zeros(len(uv))].ravel())
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    for q in (m if isinstance(m,(list,tuple)) else [m]): me.materials.append(q)
    return o
def attr(t): a=add(t,'ShaderNodeAttribute',attribute_name='puv'); s=add(t,'ShaderNodeSeparateXYZ'); t.links.new(a.outputs['Vector'],s.inputs[0]); return s.outputs[0],s.outputs[1],a.outputs['Vector']
class Parts:
    def __init__(s): s.V=[];s.F=[];s.U=[]
    def put(s,V,F,U): k=len(s.V); s.V+=list(V); s.F+=[tuple(i+k for i in f) for f in F]; s.U+=list(U)
def tube(path,r,n=10,flat=1.):
    path=np.asarray(path,float); r=np.broadcast_to(r,(len(path),)); V=[];F=[];U=[]; ref=None
    for i,p in enumerate(path):
        d=path[min(i+1,len(path)-1)]-path[max(i-1,0)]; d/=np.linalg.norm(d)+1e-12
        a=np.cross(d,(0,0,1) if abs(d[2])<.95 else (1,0,0)) if ref is None else ref-d*(ref@d); a/=np.linalg.norm(a); ref=a; b=np.cross(d,a)
        for k in range(n): t=2*math.pi*k/n; V.append(p+r[i]*(a*math.cos(t)+b*math.sin(t)*flat)); U.append((i/(len(path)-1),k/n))
        if i: F+=[((i-1)*n+k,(i-1)*n+(k+1)%n,i*n+(k+1)%n,i*n+k) for k in range(n)]
    F+=[tuple(range(n))[::-1],tuple(range(len(V)-n,len(V)))]; return np.array(V),F,U
def petal(L,W,tilt,curl,cup,seed,peak=.62,tip=.35,nu=40,nv=22,base=.012,ruffle=.010):
    """petal rising from the origin. tilt: opening angle from vertical at the base, curl: extra opening along the length (rad)"""
    V=[];F=[];U=[]; x=z=0.; a=tilt; ds=L/nu
    for i in range(nu+1):
        u=i/nu; q=(u/peak)**.85 if u<peak else 1; w=W*(math.sin(q*math.pi/2)**1.1 if u<peak else max(0,1-((u-peak)/(1-peak))**(2+tip*2))**.55); w=max(w,base*(1-u))
        for j in range(nv+1):
            s=2*j/nv-1; side=w*s; bow=cup*w*(s*s)*(1-.5*u); rib=-.05*w*math.exp(-(s/.09)**2)*(1-u); rf=ruffle*u*u*nz(u*5+seed*7,s*2.2,seed)*(.35+abs(s))
            nx,nzv=-math.cos(a),math.sin(a); V.append((x+nx*(bow+rib+rf),side*(1-.10*s*s*cup),z+nzv*(bow+rib+rf))); U.append((u,s))
        if i: F+=[((i-1)*(nv+1)+j,(i-1)*(nv+1)+j+1,i*(nv+1)+j+1,i*(nv+1)+j) for j in range(nv)]
        a=tilt+curl*u**1.6; x+=math.sin(a)*ds; z+=math.cos(a)*ds
    return np.array(V),F,U
def rz(V,b): c,s=math.cos(b),math.sin(b); V=np.asarray(V,float); return np.c_[V[:,0]*c-V[:,1]*s,V[:,0]*s+V[:,1]*c,V[:,2]]
# ---------- materials
def mats():
    M={}
    m,t,P=nodes('CrocusPetal'); u,v,vec=attr(t)                              # violet, darker veins, pale throat
    mp=add(t,'ShaderNodeVectorMath',operation='MULTIPLY'); mp.inputs[1].default_value=(1.3,15,1); t.links.new(vec,mp.inputs[0])
    nt=add(t,'ShaderNodeTexNoise'); nt.inputs['Scale'].default_value=1.6; nt.inputs['Detail'].default_value=4; t.links.new(mp.outputs[0],nt.inputs['Vector'])
    vein=ramp(t,nt.outputs[0],[(.36,(.17,.035,.36)),(.48,(.40,.15,.68)),(.66,(.56,.30,.82))])
    th=ramp(t,u,[(.02,(.72,.60,.80)),(.20,(.40,.20,.66)),(.42,(1,1,1))]); mx=add(t,'ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); mx.inputs['Factor'].default_value=1
    thr=add(t,'ShaderNodeMapRange'); thr.inputs['From Min'].default_value=.05; thr.inputs['From Max'].default_value=.38; t.links.new(u,thr.inputs[0]); mix=add(t,'ShaderNodeMix',data_type='RGBA'); t.links.new(thr.outputs[0],mix.inputs['Factor']); mix.inputs['A'].default_value=(.74,.58,.84,1); t.links.new(vein,mix.inputs['B'])
    col=mix.outputs['Result']; t.links.new(col,P.inputs['Base Color']); P.inputs['Roughness'].default_value=.42; P.inputs['Sheen Weight'].default_value=.25
    bu=add(t,'ShaderNodeBump'); bu.inputs['Strength'].default_value=.35; bu.inputs['Distance'].default_value=.002; t.links.new(nt.outputs[0],bu.inputs['Height']); t.links.new(bu.outputs[0],P.inputs['Normal']); translucent(t,P,col,.42); M['crocus']=m
    m,t,P=nodes('SaffronThread'); u,v,_=attr(t); col=ramp(t,u,[(0,(.62,.13,.01)),(.14,(.30,.008,.004)),(.8,(.20,.003,.003)),(1,(.34,.012,.004))]); t.links.new(col,P.inputs['Base Color']); P.inputs['Roughness'].default_value=.50; nt=add(t,'ShaderNodeTexNoise'); nt.inputs['Scale'].default_value=260; nt.inputs['Detail'].default_value=4; bu=add(t,'ShaderNodeBump'); bu.inputs['Distance'].default_value=.0018; bu.inputs['Strength'].default_value=.8; t.links.new(nt.outputs[0],bu.inputs['Height']); t.links.new(bu.outputs[0],P.inputs['Normal']); P.inputs['Subsurface Weight'].default_value=.12; P.inputs['Subsurface Scale'].default_value=.006; M['thread']=m
    m,t,P=nodes('Stamen'); P.inputs['Base Color'].default_value=(1.,.70,.05,1); P.inputs['Roughness'].default_value=.6; P.inputs['Subsurface Weight'].default_value=.4; P.inputs['Subsurface Scale'].default_value=.01; P.inputs['Emission Color'].default_value=(1,.55,.03,1); P.inputs['Emission Strength'].default_value=.10; nt=add(t,'ShaderNodeTexNoise'); nt.inputs['Scale'].default_value=420; bu=add(t,'ShaderNodeBump'); bu.inputs['Distance'].default_value=.002; t.links.new(nt.outputs[0],bu.inputs['Height']); t.links.new(bu.outputs[0],P.inputs['Normal']); M['stamen']=m
    m,t,P=nodes('NeroliPetal'); u,v,vec=attr(t); col=ramp(t,u,[(0,(.70,.76,.48)),(.16,(.86,.85,.76)),(.6,(.90,.885,.84))]); t.links.new(col,P.inputs['Base Color']); P.inputs['Roughness'].default_value=.36; P.inputs['Subsurface Weight'].default_value=.25; P.inputs['Subsurface Scale'].default_value=.02
    mp=add(t,'ShaderNodeVectorMath',operation='MULTIPLY'); mp.inputs[1].default_value=(2,9,1); t.links.new(vec,mp.inputs[0]); nt=add(t,'ShaderNodeTexNoise'); nt.inputs['Scale'].default_value=2; t.links.new(mp.outputs[0],nt.inputs['Vector']); bu=add(t,'ShaderNodeBump'); bu.inputs['Strength'].default_value=.3; bu.inputs['Distance'].default_value=.0016; t.links.new(nt.outputs[0],bu.inputs['Height']); t.links.new(bu.outputs[0],P.inputs['Normal']); translucent(t,P,col,.38); M['neroli']=m
    m,t,P=nodes('Filament'); P.inputs['Base Color'].default_value=(.88,.87,.78,1); P.inputs['Roughness'].default_value=.45; M['filament']=m
    m,t,P=nodes('Leaf'); u,v,vec=attr(t); a=add(t,'ShaderNodeMath',operation='ABSOLUTE'); t.links.new(v,a.inputs[0]); col=ramp(t,a.outputs[0],[(0,(.16,.26,.05)),(.07,(.022,.075,.014)),(1,(.035,.11,.018))]); t.links.new(col,P.inputs['Base Color']); P.inputs['Roughness'].default_value=.27; translucent(t,P,col,.22); M['leaf']=m
    m,t,P=nodes('Stem'); P.inputs['Base Color'].default_value=(.46,.40,.50,1); P.inputs['Roughness'].default_value=.45; M['stem']=m
    m,t,P=nodes('GreenStem'); P.inputs['Base Color'].default_value=(.13,.22,.05,1); P.inputs['Roughness'].default_value=.4; M['gstem']=m
    # cedar: growth rings around an axis outside the block, so split faces show long grain and the ends show arcs
    m,t,P=nodes('Cedar'); at=add(t,'ShaderNodeAttribute',attribute_name='wuv'); sp=add(t,'ShaderNodeSeparateXYZ'); t.links.new(at.outputs['Vector'],sp.inputs[0])
    tx=lambda f:(lambda n:(setattr(n,'image',bpy.data.images.load(f'{R}/tex/cc0/{f}')),setattr(n.image.colorspace_settings,'name','Non-Color'),t.links.new(at.outputs['Vector'],n.inputs[0]),n)[-1])(add(t,'ShaderNodeTexImage'))
    di,hi=tx('rough_wood_diff_2k.jpg'),tx('rough_wood_disp_2k.jpg')                                      # photographed cracks and grain, recoloured to cedar
    old=ramp(t,di.outputs[0],[(.12,(.035,.012,.006)),(.30,(.26,.105,.050)),(.46,(.50,.24,.125)),(.66,(.68,.40,.24))]); new=ramp(t,di.outputs[0],[(.10,(.16,.060,.028)),(.32,(.56,.27,.14)),(.55,(.80,.50,.30))])
    mx=add(t,'ShaderNodeMix',data_type='RGBA'); t.links.new(sp.outputs[2],mx.inputs['Factor']); t.links.new(old,mx.inputs['A']); t.links.new(new,mx.inputs['B']); t.links.new(mx.outputs['Result'],P.inputs['Base Color']); P.inputs['Roughness'].default_value=.68
    n1=add(t,'ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=30; n1.inputs['Detail'].default_value=5; mp=add(t,'ShaderNodeVectorMath',operation='MULTIPLY'); mp.inputs[1].default_value=(6,.35,1); t.links.new(at.outputs['Vector'],mp.inputs[0]); t.links.new(mp.outputs[0],n1.inputs['Vector'])
    b1=add(t,'ShaderNodeBump'); b1.inputs['Strength'].default_value=.5; b1.inputs['Distance'].default_value=.0022; t.links.new(n1.outputs[0],b1.inputs['Height'])
    bu=add(t,'ShaderNodeBump'); bu.inputs['Strength'].default_value=.9; bu.inputs['Distance'].default_value=.016; t.links.new(hi.outputs[0],bu.inputs['Height']); t.links.new(b1.outputs[0],bu.inputs['Normal']); t.links.new(bu.outputs[0],P.inputs['Normal']); M['cedar']=m
    return M
# ---------- flowers (each returned as an empty with children)
def group(name,objs):
    e=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(e)
    for o in objs: o.parent=e
    return e
def thread_path(L,seed,n=22):
    p=np.zeros(3);d=np.array([1.,0,0]);P=[p.copy()]
    for i in range(n):
        k=i/n; d=d+np.array([0,.52*nz(k*3.4,seed),.0])*1.0; d[2]=.55*nz(k*3.5,seed+40); d/=np.linalg.norm(d); p=p+d*L/n; P.append(p.copy())
    return np.array(P)
def thread_mesh(P,r,path,seed):
    n=len(path); u=np.linspace(0,1,n); rad=r*(.55+.35*u+1.5*np.clip((u-.80)/.2,0,1)**1.6)*(1+.12*np.array([nz(k*9,seed+3) for k in u])); V,F,U=tube(path,rad*(1+.22*np.array([nz(k*23,seed+31) for k in u])),9,.45)
    for i in range(3*9): j=len(V)-1-i; V[j]=V[j]+np.array([nz(i*.9,seed),nz(i*.9,seed+9),nz(i*.9,seed+17)])*r*.9          # frilled trumpet end
    P.put(V,F,U)
def crocus(name,M,L=.235,open_=.50,seed=1,stem=True):
    A=Parts()
    for i in range(6):
        inner=i%2; V,F,U=petal(L*(.93 if inner else 1),L*(.205 if inner else .185),.10+open_*(.62 if inner else .9),.50+.25*nz(i*3.1,seed),.55,seed+i,peak=.60,tip=.25); A.put(rz(V+[.004,0,0],i*math.pi/3+.10*nz(i,seed+5)),F,U)
    pe=mesh(name+'_petals',A.V,A.F,M['crocus'],A.U); s=pe.modifiers.new('t','SOLIDIFY'); s.thickness=.0016
    B=Parts()
    for i in range(3):
        b=i*2*math.pi/3+.5; k=np.linspace(0,1,20); r=.055*k**1.3+.045*k**4; z=.02+L*.86*k-.075*k**5; path=np.c_[r*np.cos(b+.5*k),r*np.sin(b+.5*k),z]; thread_mesh(B,.0050,path,seed+i*5)
    th=mesh(name+'_stigma',B.V,B.F,M['thread'],B.U); C=Parts()
    for i in range(3):
        b=i*2*math.pi/3+1.55; V,F,U=tube([(0,0,.02),(.012*math.cos(b),.012*math.sin(b),.055),(.020*math.cos(b),.020*math.sin(b),.075)],.0022); C.put(V,F,U); V,F,U=tube([(.020*math.cos(b),.020*math.sin(b),.072),(.024*math.cos(b),.024*math.sin(b),.10),(.030*math.cos(b),.030*math.sin(b),.130)],[.0045,.0056,.0022]); C.put(V,F,U)
    st=mesh(name+'_stamen',C.V,C.F,M['stamen'],C.U); D=Parts(); V,F,U=tube([(0,0,.012),(.002,.001,-.03),(.006,0,-.09),(.014,.002,-.17)] if stem else [(0,0,.012),(0,0,-.004),(.004,0,-.012),(.012,0,-.018)],[.011,.0085,.0075,.007]); D.put(V,F,U)
    return group(name,[pe,th,st,mesh(name+'_stem',D.V,D.F,M['stem'],D.U)])
def threads(name,M,ground,centre,n,spread,seed=5,L=(.10,.17),r=.0027):
    g=np.random.default_rng(seed); A=Parts()
    for i in range(n):
        x,y=np.array(centre)+g.normal(0,1,2)*spread; a=g.uniform(0,2*math.pi); path=rz(thread_path(g.uniform(*L),seed+i*3.7),a); lift=.0024+.0042*g.integers(0,6)*math.exp(-((x-centre[0])**2+(y-centre[1])**2)/.0025); path=path+[x,y,0]; path[:,2]=[ground(p[0],p[1])+lift+max(0,p[2])*.5 for p in path]; thread_mesh(A,r,path,i)
    return mesh(name,A.V,A.F,M['thread'],A.U)
def neroli(name,M,R=.112,seed=2):
    """opens along +Z, origin at the flower centre"""
    A=Parts()
    for i in range(5): V,F,U=petal(R,R*.25,.95+.10*nz(i*2.3,seed),.62+.35*nz(i*1.7,seed+8),.38,seed+i,peak=.52,tip=.2,base=.012,ruffle=.006); A.put(rz(V+[.006,0,-.004],i*2*math.pi/5+.09*nz(i,seed)),F,U)
    pe=mesh(name+'_petals',A.V,A.F,M['neroli'],A.U); s=pe.modifiers.new('t','SOLIDIFY'); s.thickness=.0036
    B=Parts();C=Parts(); g=np.random.default_rng(seed)
    for i in range(20):
        b=2*math.pi*i/20+g.uniform(-.1,.1); r=g.uniform(.012,.021); h=g.uniform(.036,.047); p=[(.007*math.cos(b),.007*math.sin(b),0),(.010*math.cos(b),.010*math.sin(b),h*.5),(r*math.cos(b),r*math.sin(b),h)]; V,F,U=tube(p,.0013,6); B.put(V,F,U)
        e=np.array(p[-1]); d=np.array([math.cos(b)*.3,math.sin(b)*.3,1.])*.0055; V,F,U=tube([e-d*.7,e,e+d,e+d*1.5],[.0012,.0027,.0024,.0006],8); C.put(V,F,U)
    V,F,U=tube([(0,0,0),(0,0,.030),(0,0,.036),(0,0,.041)],[.0030,.0028,.0055,.0030],12); C.put(V,F,U)
    fi=mesh(name+'_filament',B.V,B.F,M['filament'],B.U); an=mesh(name+'_anther',C.V,C.F,M['stamen'],C.U); D=Parts(); V,F,U=tube([(0,0,.004),(0,0,-.006),(.002,0,-.02),(.012,.004,-.06)],[.011,.012,.005,.004]); D.put(V,F,U)
    return group(name,[pe,fi,an,mesh(name+'_calyx',D.V,D.F,M['gstem'],D.U)])
def bud(name,M,L=.062):
    k=np.linspace(0,1,18); V,F,U=tube(np.c_[0*k,0*k,L*k],.0165*np.sin(np.pi*np.clip(k*.86+.12,0,1))**.8*(1+.0*k),16); a=mesh(name,V,F,M['neroli'],[(.3+.6*u,v) for u,v in U]); V,F,U=tube([(0,0,.006),(0,0,-.004),(.003,0,-.03)],[.0105,.008,.0035]); return group(name+'_g',[a,mesh(name+'_c',V,F,M['gstem'],U)])
def leaf(name,M,L=.24,W=.052,seed=3): V,F,U=petal(L,W,1.25,.35,.30,seed,peak=.45,tip=-.35,base=.004,ruffle=.012); o=mesh(name,V,F,M['leaf'],U); s=o.modifiers.new('t','SOLIDIFY'); s.thickness=.0018; return o
# ---------- cedar
def cedar(name,M,L,poly,split,seed,offset=(0,0),tile=.40):
    """beam along +X. poly: cross-section corners (y,z); split: for each edge, 1 = torn face, 0 = sawn face. both ends are broken fibres.
    attribute wuv = texture position (around, along) and how fresh the surface is"""
    E=[];n=len(poly);per=64; arc=0.
    for i in range(n):
        a,b=np.array(poly[i]),np.array(poly[(i+1)%n]); d=b-a; ln=np.linalg.norm(d); nr=np.array([d[1],-d[0]])/ln
        for k in range(per): E.append((a+d*k/per,nr,split[i]*min(1,4*min(k,per-k)/per),arc+ln*k/per))
        arc+=ln
    c=np.mean(poly,0); N=len(E); nx=110; V=[];W=[];F=[]; o0=seed*.37
    def fibre(p,s): return .050*nz(p[0]*20,p[1]*20,s)+.030*nz(p[0]*80,p[1]*80,s+3)+.022*abs(nz(p[0]*300,p[1]*300,s+6))
    for i in range(nx+1):
        u=i/nx
        for p,nr,sp,ar in E:
            q=p+nr*sp*(.016*nz(u*L*5,p[0]*30+p[1]*26,seed)+.009*nz(u*L*9,p[0]*100+p[1]*88,seed+5)+.005*nz(u*L*7,p[0]*280+p[1]*260,seed+8))-nr*.002*(1-sp)*abs(nz(u*4,p[0]*40,p[1]*40)); e0,e1=fibre(p,seed),fibre(p,seed+11); k0,k1=max(0,1-u*8),max(0,1-(1-u)*8)
            x=-L/2+u*L+e0*k0+e1*k1; V.append((x,q[0],q[1])); W.append((ar/tile+o0,x/tile+o0,max(sp*.75,.9*max(k0,k1)**2)))
        if i: F+=[((i-1)*N+k,(i-1)*N+(k+1)%N,i*N+(k+1)%N,i*N+k) for k in range(N)]
    for end,row,s in((0,0,seed),(1,nx*N,seed+11)):                       # splintered end caps
        prev=[row+k for k in range(N)]
        for f in np.linspace(.96,.05,24):
            cur=[]
            for p,_,_,ar in E: q=c+(np.array(p)-c)*f; x=(-L/2 if not end else L/2)+fibre(q,s)*1.2; cur.append(len(V)); V.append((x,*q)); W.append((q[0]/tile*2.2+q[1]/tile*.6+o0,x/tile*1.6+o0,1.))
            F+=[(prev[k],cur[k],cur[(k+1)%N],prev[(k+1)%N]) if not end else (prev[k],prev[(k+1)%N],cur[(k+1)%N],cur[k]) for k in range(N)]; prev=cur
        F.append(tuple(prev))
    o=mesh(name,V,F,M['cedar'],[(0,0)]*len(V),False); a=o.data.attributes.new('wuv','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.asarray(W,float).ravel()); return o
