"""All choreography for the film as pure functions of the frame number (1-720). No bpy here.
Units: H = 1. Screen space: 1920x1080, origin top left. Every change against the brief is marked CHANGE."""
import numpy as np
from math import *
SHOTS=[('S1',1,72),('S2',73,168),('S3',169,252),('S4',253,324),('S5',325,408),('S6',409,468),('S7',469,516),('S8',517,564),('S9',565,648),('S10',649,720)]
def shot(f): return next(n for n,a,b in SHOTS if a<=f<=b)
ZE,FRONT=.586,-.165
V=lambda *a:np.array(a,float)
# ---- easing
def bez(p,x):
    x1,y1,x2,y2=p; x=min(1,max(0,x)); lo,hi=0.,1.
    for _ in range(40):
        t=(lo+hi)/2; X=3*(1-t)**2*t*x1+3*(1-t)*t*t*x2+t**3
        lo,hi=(t,hi) if X<x else (lo,t)
    return 3*(1-t)**2*t*y1+3*(1-t)*t*t*y2+t**3
E1,E2,E3,LIN=(.45,0,.15,1),(.2,.8,.2,1),(.5,0,1,1),(1/3,1/3,2/3,2/3)
def seg(f,a,b,e=E1): return bez(e,(f-a)/(b-a))
def mix(a,b,t): return np.asarray(a,float)*(1-t)+np.asarray(b,float)*t
def keys(f,ks):
    """ks: [(frame,value,ease into this key)]"""
    if f<=ks[0][0]: return ks[0][1]
    for (a,va,_),(b,vb,e) in zip(ks,ks[1:]):
        if f<=b: return va+(vb-va)*seg(f,a,b,e)
    return ks[-1][1]
# ---- set dressing
CROCUS=V(-.42,-.18,0)      # CHANGE from (-.48,-.20): stayed outside the 9:16 crop at the end of S9
NEROLI=V(.27,-.40,0)       # CHANGE from (.42,-.35): it hid the cedar in S7-S9 and left the 9:16 crop
CEDAR=V(.42,-.04,0)        # CHANGE from (.52,-.05): block centre was at x=1263 in S7
A_NEROLI=degrees(atan2(NEROLI[0],-NEROLI[1]))   # sundial angle follows the flower
NR=.065                    # neroli blossom radius
# ---- camera: loc, target, lens mm, f-number, focus point
def camera(f):
    s=shot(f)
    if s=='S1': return V(0,-2.5,ZE),V(0,0,ZE),100,4,V(0,FRONT,ZE)
    if s=='S2':
        t=seg(f,73,150); loc=mix((0,-4.2,.6),(0,-5.8,1.25),t); tg=mix((0,0,.6),(0,0,.5),t)   # CHANGE end z 1.35->1.25: horizon ran through the text
        if f>150: tg=mix(tg,(-.2,-.15,0),seg(f,150,168,E3))
        return loc,tg,50,5.6,V(0,FRONT,.45)
    if s=='S3': return mix((-.7,-6.2,2.6),(-.3,-6.2,2.6),seg(f,169,252,E2)),V(-.2,-.15,.17),105,4,CROCUS+V(0,0,.18)   # CHANGE lens 85->105: the saffron was only about 110 px tall
    if s=='S4':
        fo=mix((0,FRONT,.45),NEROLI+V(0,0,.06),seg(f,262,288)); return V(.1,-5,1.2),V(.03,-.15,.21),85,2.8,fo   # CHANGE target (.15,.35)->(.03,.21): new flower position, sun point near y=720
    if s=='S5':
        # CHANGE: z .30->.72 left the glass (ends at .586), so the sunset would have been on the cap.
        # Now: slow rise on the glass, then the camera accelerates up over the label into the cut.
        z=.30+.045*seg(f,325,388); T=20; z+=.0119*max(0,f-388)**2/(2*T); x=.05*(1-seg(f,325,388))
        return V(x,-1.75,z),V(0,0,z),100,3.5,V(0,FRONT,z)
    if s=='S6': z=.83+.12*seg(f,409,424,E2); return V(0,-4,z),V(0,0,z),100,4,V(0,-.13,z)
    if s in('S7','S8'): return V(0,-6,.5),V(0,0,.5),65,4,V(0,FRONT,.5)
    y=-5.6+.6*seg(f,565,648,E2); return V(0,y,.5),V(0,0,.5),50,5.6,V(0,FRONT,.5)
def basis(cam):
    d=cam[1]-cam[0]; d=d/np.linalg.norm(d); r=np.cross(d,V(0,0,1)); r/=np.linalg.norm(r); return r,np.cross(r,d),d
def project(cam,p):
    r,u,d=basis(cam); q=np.asarray(p,float)-cam[0]; k=1920*cam[2]/36; return V(960+k*(q@r)/(q@d),540-k*(q@u)/(q@d))
def ray(cam,xy):
    r,u,d=basis(cam); k=1920*cam[2]/36; return d+r*(xy[0]-960)/k-u*(xy[1]-540)/k          # length 1 along the view axis
def scale(cam,p): return 1920*cam[2]/36/((np.asarray(p)-cam[0])@basis(cam)[2])
# ---- light
def sun(f):
    a=keys(f,[(1,-90,LIN),(168,-67,LIN),(253,-67,LIN),(300,A_NEROLI,E1),(469,A_NEROLI,LIN),(482,84,E2)])
    e=keys(f,[(1,14,LIN),(169,13,LIN),(252,12,LIN),(253,10,LIN),(468,10,LIN),(469,8,LIN),(516,7,LIN),(564,3,E1)])
    return a,e
def exposure(f): return keys(f,[(1,0,LIN),(165,0,LIN),(168,-4,LIN),(171,0,LIN)])
def strip(f):                                    # x,y,z of LGT_Strip
    return V(-1.4+2.7*seg(f,1,48),-.8,.8) if f<=72 else V(1.3,.6,.8)
def sky(f): return keys(f,[(72,0,LIN),(73,.55,LIN),(168,.50,LIN),(252,.42,LIN),(253,.36,LIN),(516,.32,LIN),(564,.15,E1),(640,.15,LIN),(656,.05,E1)])
def key(f): return 0. if f<=72 else keys(f,[(73,1,LIN),(516,.85,LIN),(564,.35,E1),(720,.35,LIN)])
# ---- S3 thread -> S4 stem
def rotm(ax,ang):
    ax=np.asarray(ax,float); ax=ax/np.linalg.norm(ax); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+sin(ang)*K+(1-cos(ang))*K@K
def frame_to(n,roll=0.):
    n=np.asarray(n,float)/np.linalg.norm(n); x=np.cross(V(0,0,1),n); x/=np.linalg.norm(x); y=np.cross(n,x); R=np.c_[x,y,n]; return R@rotm((0,0,1),roll)
CAM4=camera(300)
_face=V(*( -basis(CAM4)[2] )); _face=V(_face[0],_face[1],0); _face/=np.linalg.norm(_face)
REST=frame_to(_face*cos(radians(24))+V(0,0,sin(radians(24))))          # settled: open face toward the camera, tipped up 24 deg
_r,_u,_d=basis(CAM4)
START=frame_to(-(-_r*.62+_u*.78)*.97+_d*-.24,.4)                        # falling: stem points up-left on screen
def slerp(A,B,t):
    R=A.T@B; ang=acos(max(-1,min(1,(np.trace(R)-1)/2)))
    if ang<1e-6: return A
    ax=V(R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1])/(2*sin(ang)); return A@rotm(ax,ang*t)
FALL=(.4,.13,1,1)          # CHANGE: E3 with a small start speed, so it picks up the thread's drift without a stop
def neroli(f):
    if f<253: return None
    rest=NEROLI+V(0,0,NR*cos(radians(24))+.002); t=seg(f,253,290,FALL); p=mix((NEROLI[0],NEROLI[1],.70),rest,t); R=slerp(START,REST,min(1,t*1.0))
    if 290<f<306:
        k=(f-290)/16; w=radians(15)*sin(k*4*pi)*(1-bez(E2,k))**.8; R=rotm(_r,w)@R; p=p+V(0,0,abs(w)*NR*.35)
    return p,R
STEM=(.012,.105)           # stem runs along -normal, from r to r
def stem_px(f): p,R=neroli(f); return [project(camera(f),p-R[:,2]*s) for s in STEM]
_a,_b=stem_px(253); _a2,_=stem_px(254); VEL=_a2-_a
def thread(f):
    """falling saffron thread in S3: its two ends in world space, a little in front of the bottle"""
    if not 205<=f<=252: return None
    c=camera(f); k=253-f; mid=(_a+_b)/2-V(-.4*k,max(VEL[1],5.)*k); h=(_a-_b)/2; an=radians(.55*k); h=V(h[0]*cos(an)-h[1]*sin(an),h[0]*sin(an)+h[1]*cos(an))
    out=[]
    for q in(mid+h,mid-h):
        r=ray(c,q); out.append(c[0]+r*((-.42-c[0][1])/r[1]))
    return out
# ---- flower -> sun in the glass
P=project(CAM4,neroli(324)[0]); D=2*NR*scale(CAM4,neroli(324)[0])
def sunset(f):
    """centre (on the front glass plane) and radius of the refracted sun"""
    if shot(f)!='S5': return None
    c0,c1=camera(325),camera(388); on=lambda c,xy:c[0]+ray(c,xy)*((FRONT-c[0][1])/ray(c,xy)[1])
    a,b=on(c0,P),on(c1,V(960,428)); return mix(a,b,seg(f,325,388)),D/2/scale(c0,a)
def disc(f):
    """visible sun: screen centre and diameter"""
    if f<469 or f>720: return None
    y=keys(f,[(469,415,LIN),(516,425,LIN),(564,540,E1)]); return V(1180,y),D       # CHANGE: starts above the horizon, otherwise it has nowhere to sink in S8
# ---- cap, spray
def cap(f): return .22*(seg(f,417,432) if f<450 else 1-seg(f,450,466))
NOZ=V(.034,.0,.722)
def spray(f,n=420):
    if not 436<=f<=467: return np.zeros((0,3)),np.zeros(0)
    g=np.random.default_rng(7); t0=436+g.uniform(0,10,n); ax=V(.86,.42,.20); ax/=np.linalg.norm(ax)
    s=g.normal(0,.13,(n,3)); d=ax+s; v=g.uniform(.016,.028,n); life=g.uniform(11,18,n); t=f-t0; ok=(t>0)&(t<life)
    k=.13; tr=(1-np.exp(-k*np.maximum(t,0)))/k; p=NOZ+d*(v*tr)[:,None]; p[:,2]-=.00016*np.maximum(t,0)**2
    return p[ok],(.0042*(1-(t/life)**2))[ok]
# ---- cedar: one block, three pre-cut slabs along the grain
BW,BD,BH=.125,.12,.21      # block about 2.5 cm tall next to a 12 cm bottle
def cedar(f):
    """list of (position of the slab's base centre, rotation) for slabs left, middle, right"""
    if f<469: return None
    w=BW/3; z=1.55*(1-seg(f,469,482,E3)); base=[CEDAR+V((i-1)*w,0,z) for i in range(3)]
    if f<=482: return [(b,np.eye(3)) for b in base]
    t=bez(E2,(f-482)/23.); k=min(1,(f-482)/23.); k2=min(1,max(0,f-489)/16.); t2=bez(E2,k2); rk=-radians(7)*sin(k2*pi*3)*(1-k2)**1.5   # middle slab waits until its neighbours are clear
    fall=lambda d:radians(90)*min(1,bez((.45,0,.75,1),min(1,(f-482)/(13.*d))))
    # left slab tips toward the camera, middle one stays up and rocks, right slab tips away
    aL=fall(1.); bounce=radians(7)*max(0,sin((f-495)/6*pi))*exp(-(f-495)/5) if f>495 else 0
    aR=fall(1.1); bR=radians(6)*max(0,sin((f-496)/6*pi))*exp(-(f-496)/5) if f>496 else 0
    L=rotm((1,0,0),aL-bounce); Rr=rotm((1,0,0),-(aR-bR)); yaw=rotm((0,0,1),radians(9)*t); yr=rotm((0,0,1),radians(-5)*t)
    pL=base[0]+V(-.018*t,-BD/2-.012*t,0); pR=base[2]+V(.012*t,BD/2+.02*t,0)
    return [(pL,yaw@L),(base[1]+V(.004*t2,0,abs(sin(rk))*w/2),rotm((0,1,0),rk)@rotm((0,0,1),radians(5)*t2)),(pR,yr@Rr)]
PIV=(V(0,BD/2,0),V(0,0,0),V(0,-BD/2,0))      # slab mesh offset from its pivot edge
SPLASH=V(.30,-.90,-.05)
def chip(f):
    if not 483<=f<=496: return None
    t=(f-482)/14; a=CEDAR+V(-.02,-.05,.08); p=mix(a,SPLASH,t); p[2]+=.62*t*(1-t); return p,rotm((.6,.3,.7),f*.55)
def ripple(f):
    if not 496<=f<=548: return None
    k=(f-496)/52; return .02+.10*bez(E2,k),(1-k)**1.5
def dim(f): return seg(f,640,656)
