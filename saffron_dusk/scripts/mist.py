"""S6 mist: 12,000 droplets, fixed seed, no simulation. Pure numpy: positions, light and a splat renderer with motion blur and focus blur."""
import numpy as np,math
from scipy.signal import fftconvolve
ZN,AZ=.806,12.                                        # nozzle height and spray direction, same as bottle.py
NOZ=np.array([.0665*math.cos(math.radians(AZ)),.0665*math.sin(math.radians(AZ)),ZN])
BEAM_A,BEAM_AIM,BEAM_R=np.array([.9,1.2,ZN+.3]),np.array([.24,0,ZN]),.17       # radius at the aim point
N=12000; T0,T1=343.,400.
lin=lambda h:np.array([(lambda c:c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4)(int(h[i:i+2],16)/255) for i in(1,3,5)])
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
g=np.random.default_rng(613)
KIND=np.searchsorted([.70,.95],g.uniform(0,1,N),side='right')                    # 70% very fine, 25% medium, 5% large
def pick(*v): return np.choose(KIND,v)
RAD=pick(.00040,.00085,.00175)*np.exp(g.normal(0,.28,N))
TAU=pick(3.6,5.5,9.)*np.exp(g.normal(0,.15,N))
BORN=T0+6*np.concatenate([g.beta(1.1,2.2,N//2),g.uniform(0,1,N-N//2)]); g.shuffle(BORN)
def direction():
    ax=np.array([math.cos(math.radians(AZ)),math.sin(math.radians(AZ)),.05]); ax/=np.linalg.norm(ax); u=np.cross(ax,(0,0,1)); u/=np.linalg.norm(u); w=np.cross(u,ax)
    half=math.radians(14); r=half*np.minimum(np.abs(g.normal(0,.52,N)),1.15); a=g.uniform(0,2*np.pi,N)
    clump=.5+.5*np.sin(3*a+1.3+4*r/half)*np.sin(5*a-.7); a=a+.55*clump; r=r*(.78+.34*clump)                                      # uneven cone, a few denser streaks
    return ax*np.cos(r)[:,None]+(u*np.cos(a)[:,None]+w*np.sin(a)[:,None])*np.sin(r)[:,None]
DIR=direction(); REACH=np.clip(pick(.36,.48,.62)*np.exp(g.normal(0,.50,N)),.03,1.05)
SINK=pick(.00025,.0008,.0022)*np.exp(g.normal(0,.25,N))                           # slow-motion falling speed, H per frame
DIE=np.clip(pick(391,394,389)+g.normal(0,9,N),364,T1); GAIN=np.exp(g.normal(0,.55,N))
K=g.normal(0,1,(14,3)); K/=np.linalg.norm(K,axis=1)[:,None]; WL=np.geomspace(.55,.10,14); A=np.cross(K,g.normal(0,1,(14,3))); K=K*(2*np.pi/WL)[:,None]; A*=(WL/.55)[:,None]**.8; PH=g.uniform(0,2*np.pi,14); OM=g.uniform(.02,.06,14)
JIT=g.normal(0,1,(N,3))
def curl(p,t): c=np.cos(p@K.T+PH+OM*t); return c@A                                # divergence-free: each wave pushes sideways to its own direction
def position(f):
    t=np.maximum(f-BORN,0); e=1-np.exp(-t/TAU); p=NOZ+DIR*(REACH*e)[:,None]; p[:,2]-=SINK*(t-TAU*e)
    k=.0018*t*(1-np.exp(-t/10)); p=p+curl(p,f)*k[:,None]+JIT*(.00125*t*(1-np.exp(-t/8)))[:,None]; p[:,0]+=.0011*np.maximum(t-6,0); return p
def beam(p):
    """1 inside the hard-edged beam, 0 outside"""
    d=BEAM_AIM-BEAM_A; L=np.linalg.norm(d); d=d/L; q=p-BEAM_A; s=q@d; r=np.linalg.norm(q-s[:,None]*d,axis=1); R=BEAM_R*s/L; return 1-ss(.93*R,1.05*R,r)
GOLD,ROSE,VIO=np.array([1,.43,.055]),np.array([1,.29,.17]),np.array([.50,.20,.95])
def light(p,f,ver):
    x=np.clip((np.linalg.norm(p-NOZ,axis=1))/.52,0,1)[:,None]; col=np.where(x<.5,GOLD+(ROSE-GOLD)*x*2,ROSE+(VIO-ROSE)*(x*2-1))
    b=beam(p); fade=1-ss(DIE-13,DIE,f); fade=np.where(f<BORN,0,fade)
    amb=np.array([.030,.018,.050]) if ver==1 else np.array([.30,.15,.22]); return (col*b[:,None]+amb)*(GAIN*fade)[:,None]
def disc(r):
    n=int(math.ceil(r+1)); y,x=np.mgrid[-n:n+1,-n:n+1]; d=np.hypot(x,y); k=np.clip(r+.5-d,0,1)*(1+.35*(d/max(r,1))**2)
    if r<1: k=np.exp(-(d/.62)**2)
    return k/k.sum()
def render(f,ver,W,cam,dist,focus,level=3.4,haze=.30,sub=None):
    """cam(f)->(position,target); returns linear RGB to add. dist: aperture diameter in H"""
    H=W*9//16; fx=100/36*W; M=100; out=np.zeros((H+2*M,W+2*M,3)); rad=[.5,1,1.6,2.4,3.5,5,7,10,14,19,26]; bins=np.zeros((len(rad),H+2*M,W+2*M,3)); hz=np.zeros((H+2*M,W+2*M,3))
    sub=sub or (25 if f<350 else 13 if f<356 else 7)
    for i in range(sub):
        q=f-.25+.5*i/(sub-1); p=position(q); c,a=cam(q); fw=a-c; fw=fw/np.linalg.norm(fw); rt=np.cross(fw,(0,0,1)); rt/=np.linalg.norm(rt); up=np.cross(rt,fw); v=p-c; z=v@fw
        x=W/2+fx*(v@rt)/z+M-.5; y=H/2-fx*(v@up)/z+M-.5; I=light(p,q,ver)*level/sub; hide=(np.abs(p[:,0])<.0648)&(p[:,1]>0)&(p[:,2]<.841)&(p[:,2]>.66)
        rp=RAD*fx/z; coc=dist*.1*np.abs(z-focus)/z/focus/.036*W/2; R=np.hypot(rp,coc); E=I*(np.pi*rp**2)[:,None]; E[hide]=0; j=np.digitize(R,np.sqrt(np.array(rad[:-1])*np.array(rad[1:])))
        x0,y0=np.floor(x).astype(int),np.floor(y).astype(int); ok=(x0>=0)&(y0>=0)&(x0<W+2*M-1)&(y0<H+2*M-1)&(E.sum(1)>0); u,w=x-x0,y-y0
        for dx,dy,k in((0,0,(1-u)*(1-w)),(1,0,u*(1-w)),(0,1,(1-u)*w),(1,1,u*w)): np.add.at(bins,(j[ok],y0[ok]+dy,x0[ok]+dx),(E*k[:,None])[ok])
        Eh=(I*.5/(1+.0*z[:,None]))*(KIND<2)[:,None]; np.add.at(hz,(y0[ok],x0[ok]),Eh[ok])
    for b,r in zip(bins,rad):
        if b.any(): k=disc(r); out+=np.stack([fftconvolve(b[...,c],k,'same') for c in range(3)],-1)
    if haze:                                                    # faint body: the same droplets, widely blurred and broken up by drifting noise
        from scipy.ndimage import gaussian_filter as G
        s=W*.011; h=np.stack([.6*G(hz[...,c],s)+.4*G(hz[...,c],s*2.6) for c in range(3)],-1); r=np.random.default_rng(9); yy,xx=np.mgrid[0:H+2*M,0:W+2*M]/W; n=0
        for i in range(16): k=r.normal(0,1,2); k/=np.hypot(*k); wl=np.geomspace(.22,.03,16)[i]; n=n+np.sin(2*np.pi*(xx*k[0]+yy*k[1]*1.3)/wl+r.uniform(0,7)+f*r.uniform(-.05,.05))*wl**.6
        n=np.clip(.55+n/n.std()*.30,0.05,1.6); out+=h*n[...,None]*haze*.055*(1920/W)**0
    return np.maximum(out[M:-M,M:-M],0)
def shaft(f,W,cam,lens=100):
    """the beam itself, barely visible in the damp air (dark version only)"""
    from scipy.ndimage import gaussian_filter as G
    H=W*9//16; r=np.random.default_rng(21); n=60000; s=r.uniform(.0,1.25,n); d=BEAM_AIM-BEAM_A; L=np.linalg.norm(d); d=d/L; u=np.cross(d,(0,0,1)); u/=np.linalg.norm(u); w=np.cross(u,d); q=BEAM_R*s*np.sqrt(r.uniform(0,1,n)); a=r.uniform(0,2*np.pi,n); p=BEAM_A+d*(s*L)[:,None]+(u*np.cos(a)[:,None]+w*np.sin(a)[:,None])*q[:,None]
    e=1.7*s*ss(.02,.45,s)*(1-ss(.85,1.25,s))*(.75+.25*np.sin(p@np.array([9.,4,13])+f*.03)); c,t=cam(f); fw=t-c; fw=fw/np.linalg.norm(fw); rt=np.cross(fw,(0,0,1)); up=np.cross(rt,fw); v=p-c; z=v@fw; fx=lens/36*W; x=W/2+fx*(v@rt)/z; y=H/2-fx*(v@up)/z
    h,_,_=np.histogram2d(y,x,bins=(H+400*W//1920,W+400*W//1920),range=((-200*W//1920,H+200*W//1920),(-200*W//1920,W+200*W//1920)),weights=e); h=G(h,W*.007); m=200*W//1920; h=h[m:m+H,m:m+W]; return h[...,None]*(W/1920)**2*np.array([1,.40,.24])*.12
