"""All choreography for the film as pure functions of the frame number (1-720). No bpy here.
Units: H = 1. Screen space: 1920x1080, origin top left. Every change against the brief is marked CHANGE."""
import numpy as np
from scipy.interpolate import PchipInterpolator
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
# ---- camera: four continuous takes (v2, camera-led transitions). C1-smooth splines, so the camera never stops and restarts.
# columns: frame | camera azimuth deg, distance from the target axis, z | target x,y,z | lens mm | f-number | focus x,y,z
_N=NEROLI+V(0,0,.06); _C=CROCUS+V(0,0,.18)
TAKES={
 'A':[ # S1+S2: /cam-pullback-open, then a rising arc, then /cam-fly-through into the shadow
  (1,   0,2.56,ZE,  0,0,ZE,  100,4,  0,FRONT,ZE),
  (54,  0,2.42,ZE,  0,0,ZE,  100,4,  0,FRONT,ZE),
  (72,  0,2.90,ZE,  0,0,ZE,  80,4.6, 0,FRONT,ZE),
  (88,  0,4.10,ZE,  0,0,ZE,  54,5.4, 0,FRONT,.5),
  (100, 1.5,4.75,.70,0,0,.585,50,5.6, 0,FRONT,.45),
  (124, 7,5.55,1.10,0,0,.52, 50,5.6, 0,FRONT,.45),
  (150, 12,5.75,1.25,0,0,.50, 50,5.6, 0,FRONT,.45),
  (159, 11,5.40,1.12,-.06,-.04,.36,50,5.6,-.1,FRONT,.3),
  (168, 5,4.10,.78, -.24,-.16,.06,50,5.6,-.3,-.18,.1)],
 'B':[ # S3+S4: the dive comes out over the saffron, then one crane down with the falling blossom, then a push into it
  (169,-9,7.90,3.15,-.20,-.15,.44,105,4, *_C),
  (174,-8.4,7.05,2.84,-.20,-.15,.24,105,4,*_C),
  (180,-7.8,6.68,2.70,-.20,-.15,.18,105,4,*_C),
  (190,-7,6.45,2.62,-.20,-.15,.17,105,4, *_C),
  (238,-2.5,6.10,2.45,-.18,-.15,.18,105,4,*_C),
  (262, 0,5.45,1.75,-.06,-.15,.24,94,3.4, .1,FRONT,.40),
  (284, 1.4,4.95,1.20,.04,-.15,.22,86,2.8, *_N),
  (304, 2.0,4.80,1.13,.05,-.15,.21,85,2.8, *_N),
  (315, 2.6,4.35,.98,.08,-.18,.18,85,2.8, *_N),
  (324, 4.0,3.55,.74,.125,-.24,.135,85,2.8, *_N)],
 'C':[ # S5+S6: the push settles on the glass, then one rise and pull-back from the sunset to the cap, then a drop
  (325, 1.5,2.16,.300,0,0,.300,100,3.5, 0,FRONT,.30),
  (334, 1.0,1.90,.306,0,0,.306,100,3.5, 0,FRONT,.31),
  (384, 0,1.74,.345,0,0,.345,100,3.5, 0,FRONT,.35),
  (394, 0,1.86,.40, 0,0,.40, 100,3.5, 0,FRONT,.40),
  (410, 0,3.10,.74, 0,0,.74, 100,3.8, 0,-.15,.74),
  (424, 0,3.92,.935,0,0,.935,100,4,  0,-.13,.93),
  (444, 0,4.00,.95, 0,0,.95, 100,4,  0,-.13,.95),
  (459, 0,3.97,.948,0,0,.947,100,4,  0,-.13,.92),
  (463, 0,3.98,.94, 0,0,.925,100,4,  0,-.13,.9),
  (466, 0,4.0,.93, 0,0,.835,99,4,  0,-.13,.85),
  (468, 0,4.03,.92, 0,0,.70, 98,4,  0,-.13,.8)],
 'D':[ # S7-S10: the drop lands with the cedar, a very slow push in the silence, then /cam-arc-dolly to the hero view
  (469, 0,6.05,.52, 0,0,1.20, 65,4,  0,FRONT,.5),
  (471, 0,6.03,.515,0,0,.89, 65,4,  0,FRONT,.5),
  (474, 0,6.01,.505,0,0,.655,65,4,  0,FRONT,.5),
  (478, 0,6.0,.50, 0,0,.53, 65,4,  0,FRONT,.5),
  (483, 0,6.0,.50, 0,0,.50, 65,4,  0,FRONT,.5),
  (517, 0,5.94,.50, 0,0,.50, 65,4,  0,FRONT,.5),
  (558,-2,5.76,.50, 0,0,.50, 64,4,  0,FRONT,.5),
  (600,-12,5.36,.50, 0,0,.50, 55,5,  0,FRONT,.5),
  (634,-19,5.04,.50,0,0,.50, 50.4,5.6,0,FRONT,.5),
  (648,-20,5.0,.50,0,0,.50, 50,5.6,0,FRONT,.5)]}
TAKE_OF=dict(S1='A',S2='A',S3='B',S4='B',S5='C',S6='C',S7='D',S8='D',S9='D',S10='D')
_SP={k:(v[0][0],v[-1][0],PchipInterpolator([r[0] for r in v],[r[1:] for r in v])) for k,v in TAKES.items()}
_D1={k:sp.derivative() for k,(_,_,sp) in _SP.items()}
def camera(f,take=None):
    """take: evaluate that take slightly outside its range (motion blur at the joins)"""
    a,b,sp=_SP[take or TAKE_OF[shot(f)]]; g=min(max(f,a),b); q=sp(g)
    if g!=f and b!=648: q=q+_D1[take](g)*(f-g)
    az=radians(q[0]); tg=V(*q[3:6]); loc=V(tg[0]*0+sin(az)*q[1],-cos(az)*q[1],q[2])
    if (take or TAKE_OF[shot(f)])=='D' and 482<=f<500: tg=tg+V(0,0,.016*exp(-(f-482)/3.2)*sin((f-482)*1.9))   # the hit shakes the ground a little
    return loc,tg,float(q[6]),float(q[7]),V(*q[8:11])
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
    return mix((-1.4+2.7*seg(f,1,48),-.8,.8),(1.3,.6,.8),seg(f,62,90))
def sky(f): return keys(f,[(66,0,LIN),(98,.55,E1),(168,.50,LIN),(252,.42,LIN),(253,.36,LIN),(516,.32,LIN),(564,.15,E1),(640,.15,LIN),(656,.05,E1)])
def key(f): return keys(f,[(64,0,LIN),(92,1,E1),(516,.85,LIN),(564,.35,E1),(720,.35,LIN)])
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
Z0=1.02                    # CHANGE from .70: starts above the frame, the crane follows it down
def neroli(f):
    if f<253: return None
    rest=NEROLI+V(0,0,NR*cos(radians(24))+.002); t=seg(f,253,290,FALL); p=mix((NEROLI[0],NEROLI[1],Z0),rest,t); R=slerp(START,REST,min(1,t*1.0))
    if 290<f<306:
        k=(f-290)/16; w=radians(15)*sin(k*4*pi)*(1-bez(E2,k))**.8; R=rotm(_r,w)@R; p=p+V(0,0,abs(w)*NR*.35)
    return p,R
STEM=(.012,.105)           # stem runs along -normal, from r to r
# ---- flower -> sun in the glass
CAM5=camera(324); P=project(CAM5,neroli(324)[0]); D=2*NR*scale(CAM5,neroli(324)[0]); DISC=125.
def sunset(f):
    """centre (on the front glass plane), radius and strength of the refracted sun"""
    if not 325<=f<=416: return None
    c0,c1=camera(325),camera(384); on=lambda c,xy:c[0]+ray(c,xy)*((FRONT-c[0][1])/ray(c,xy)[1])
    a,b=on(c0,P),on(c1,V(960,452)); return mix(a,b,seg(f,325,384)),D/2/scale(c0,a),1-seg(f,396,416)
def disc(f):
    """visible sun: screen centre and diameter"""
    if f<469 or f>720: return None
    y=keys(f,[(469,415,LIN),(516,425,LIN),(564,540,E1)]); c=camera(f)       # CHANGE: starts above the horizon, otherwise it has nowhere to sink in S8
    lv=(c[0],V(c[1][0],c[1][1],c[0][2]),*c[2:]); return project(c,c[0]+ray(lv,V(1180,y))*1000),DISC   # placed on a level view, so it stays in the world when the camera tilts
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
