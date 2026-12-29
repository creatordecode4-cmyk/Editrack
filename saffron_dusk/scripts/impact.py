"""S7 cedar hit: solid block, 3 pieces, 45 chips, dust. All fixed-seed functions of the frame number. HIT = 434."""
import numpy as np,math
from shots import seg,E2,bez
CED=np.array([.52,.05]); HIT,REST=434,462; G=.0118                 # fall speed-up, H per frame^2: about one third of real speed
NCH=45
def rotm(e):
    cx,cy,cz=np.cos(e); sx,sy,sz=np.sin(e); X=np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]]); Y=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]]); Z=np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]]); return Z@Y@X
def slerp(A,B,t):
    R=A.T@B; a=math.acos(max(-1,min(1,(np.trace(R)-1)/2)))
    if a<1e-6: return A.copy()
    x=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]])/(2*math.sin(a)); K=np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0]]); return A@(np.eye(3)+math.sin(a*t)*K+(1-math.cos(a*t))*K@K)
BW=.105; BH=.080                                                   # half width and half height of the solid block
YAW=.20
def block(f,g):
    """pose of the solid block while it falls; it lands on its front left corner first, then slaps flat"""
    c=np.array([CED[0]+.05,CED[1]+.045]); z1=g(*c)+BH+.004; t=min(1,max(0,(f-421)/(HIT-421))); z=z1+(1-bez((.5,0,1,1),t))*1.12
    return np.array([*c,z]),rotm((math.radians(16)*(1-t)**1.0,math.radians(-13)*(1-t)**.8,YAW+.22*(1-t)))
SLOT=((-.030,.0),(.040,.0),(.074+.036,.0))                         # where each piece sits inside the block (across, up)
def piece(i,f,p1,R1,g):
    """from its slot in the block to its resting pose p1,R1"""
    c,R0=block(HIT,g); p0=c+R0@np.array([0,SLOT[i][0]-.035,0]); t=max(0.,f-HIT); T=(20,24,27)[i]; u=min(1,t/T); k=bez((.12,.55,.35,1),u)
    h=(.085,.15,.30)[i]; n=2*math.sqrt(2*h/G); z=G/2*t*(n-t) if t<n else max(0.,G/2*(t-n)*(n*.36-(t-n)))                        # thrown up, falls back, one small bounce
    z*=1 if t<T else max(0.,1-(t-T)/3); side=np.array([(-.02,.03,0),(.02,-.05,0),(.10,.04,0)][i])*math.sin(math.pi*u)
    p=p0*(1-k)+np.asarray(p1)*k+side+np.array([0,0,z]); R=slerp(R0,R1,bez((.2,.2,.6,1),u))
    if 0<u<1: w=(.22,.34,.75)[i]*math.sin(math.pi*u)*(1-.35*u); R=R@rotm((w*(1,-1,1)[i],w*(-.35,.45,-.55)[i],w*.2))
    return p,R
def chips(g,water):
    """ballistic chips with bounce. returns size (n,3), pos (n,T,3), rot (n,T,3), frame each one drops in the water (or 0)"""
    r=np.random.default_rng(29); T=60; S=[];P=[];Q=[];W=[]; c=np.array([CED[0]+.0,CED[1]-.02])
    while len(S)<NCH:
        a=r.uniform(-math.pi*1.05,.45*math.pi); sp=r.uniform(.006,.030)*(1 if r.random()<.75 else 1.5); v=np.array([math.cos(a)*sp,math.sin(a)*sp*.9,r.uniform(.035,.105)]); p=np.array([c[0]+r.uniform(-.17,.19),c[1]+r.uniform(-.09,.07),0.]); p[2]=g(p[0],p[1])+r.uniform(.03,.15)
        L=r.uniform(.018,.066); s=(L,r.uniform(.005,.014),r.uniform(.003,.006)); path=[];ok=True; still=0; wet=0; rest=None
        for t in range(T):
            path.append(p.copy())
            for _ in range(8):
                if rest is not None: break
                v[2]-=G/8; p=p+v/8; h=g(p[0],p[1]) if abs(p[0])<2 and -1.2<p[1]<1.5 else -1
                if abs(p[0])<.275+L/2 and abs(p[1])<.235+L/2: ok=False
                if h<water and p[2]<water: wet=wet or HIT+t; rest=1; p[2]=water-.05
                elif p[2]<h+s[2]*.6 and h>=water:
                    p[2]=h+s[2]*.6
                    if abs(v[2])<.012: rest=1
                    v=v*np.array([.45,.45,-.30])
        q=np.array(path); n=next((i for i in range(T) if np.allclose(q[i:],q[-1])),T-1); 
        if not ok or math.hypot(p[0]-.42,p[1]+.35)<.13 or n>30: continue
        rev=r.integers(1,4,2)*2*math.pi*r.choice([-1,1],2); yaw=r.uniform(0,6.28); u=np.clip(np.arange(T)/max(n,1),0,1); k=(1-u)**1.4; Q.append(np.c_[rev[0]*k,rev[1]*.5*2*k,yaw+k*2]); S.append(s); P.append(q); W.append(wet)
    return np.array(S),np.array(P),np.array(Q),np.array(W)
def dust(f,W,cam,lens,col):
    """low puff of wood dust in linear light: soft, uneven, lit from the side; it hangs and thins out by 516"""
    from scipy.ndimage import gaussian_filter as GF
    t=f-HIT; H=W*9//16
    if t<=0 or f>520: return 0
    r=np.random.default_rng(41); n=9000; a=r.uniform(0,2*np.pi,n); reach=r.gamma(2.2,.085,n); e=1-math.exp(-t/7.); d=np.c_[np.cos(a)*1.25,np.sin(a)*.8]*(reach*e)[:,None]
    p=np.c_[CED[0]+.02+d[:,0]+r.normal(0,.09,n),CED[1]-.03+d[:,1],np.abs(r.normal(0,1,n))*(.018+.085*e+.0008*t)+.0005*t*r.uniform(0,1,n)]; p[:,0]+=.0010*t
    lump=np.clip(.5+.5*np.sin(p@np.array([19.,11,23])+1.+.02*t)+.4*np.sin(p@np.array([-37.,29,41])-.015*t),0,1.5); w=lump*np.clip((p[:,0]-.21)/.07,0,1)*r.exponential(1,n)
    c,at=cam; fw=at-c; fw=fw/np.linalg.norm(fw); rt=np.cross(fw,(0,0,1)); rt/=np.linalg.norm(rt); up=np.cross(rt,fw); v=p-c; z=v@fw; fx=lens/36*W; x=W/2+fx*(v@rt)/z; y=H/2-fx*(v@up)/z; m=W//8
    h,_,_=np.histogram2d(y,x,bins=(H+2*m,W+2*m),range=((-m,H+m),(-m,W+m)),weights=w); s=W/1920; out=.45*GF(h,(5+7*e)*s)+.55*GF(h,(16+26*e)*s); fine=GF(h*(r.random(h.shape)<.05),max(.55,1.1*s))*1.2
    env=min(1,t/2.5)*(math.exp(-t/20.)*.85+.15*max(0,1-t/82.)); return ((out*1.0+fine*.10*(1 if t<50 else max(0,1-(t-50)/25)))*env/s**2)[m:m+H,m:m+W,None]*np.array(col)*.0135
