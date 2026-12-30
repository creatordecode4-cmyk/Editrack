"""One camera for the whole film from frame 49: every set-up is rendered on this path, so a change of scene is only a change of light.
pose(f) -> location, target, lens, focus point, f-stop (Blender value). MOVES: first and last frame of each flight. BLEND: frames in which both set-ups are rendered and mixed."""
import math,numpy as np
from shots import seg,mix,E1,E2
A=lambda *v:np.array(v,float); ZN=None; THREAD=None                # filled in by movie.py / spray.py
ARC=(4.28,2.28); S7C,S7T=(.62,-4.25,.30),(.27,0,.40)
def P2(f): k=seg(f,49,138); return mix((0,-4.2,.6),(0,-5.8,1.35),k),mix((0,0,.6),(0,0,.5),k),50.,A(0,-.165,.45),2.52
def P3(f): k=seg(f,145,204,E2); return mix((-.48,-.75,1.30),(-.48,-.65,1.15),k),A(-.48,-.205,.04),100.,(THREAD(f) if THREAD else A(-.478,-.212,.05)),7.28
def P4(f): return A(.42,-2.2,.25),A(.42,-.35,.10),100.,A(NER[0],NER[1]-.02,.12),1.8
def P5(f): z=.30+.25*seg(f,265,312); return A(0,-1.9,z),A(0,0,z),100.,A(0,-.165,.345),3.2
def P6(f): return A(0,-5.0+.4*seg(f,313,420),ZN),A(.08,0,ZN),100.,A(.08,0,ZN),.95
def P7(f): return A(*S7C),A(*S7T),65.,A(.40,-.20,.3),2.2
def P9(f): a=math.radians(ARC[0]+(ARC[1]-ARC[0])*seg(f,517,624)); return A(5.4*math.sin(a),-5.4*math.cos(a),.70),A(0,0,.5),50.,A(0,-.165,.45),2.52
NER=(.42,-.35)
ORDER=[('S2',P2),('S3',P3),('S4',P4),('S5',P5),('S6',P6),('S7',P7),('S9',P9)]
MOVES=[(118,160),(186,232),(250,278),(298,326),(410,436),(500,546)]
BLEND=[(136,147),(191,203),(259,270),(304,316),(414,425),(510,525)]
def ss(u): u=min(1,max(0,u)); return u*u*u*(u*(6*u-15)+10)
def k_of(i,f): a,b=MOVES[i]; return ss((f-a)/(b-a))
def between(p,q,k):
    """even zoom: the size in frame changes by the same ratio every step, and the target slides at the matching speed"""
    if k<=0: return p
    if k>=1: return q
    (c,t,l,o,n),(C,T,L,O,N)=p,q; d,D=c-t,C-T; m,M=np.linalg.norm(d),np.linalg.norm(D); r=(M/L)/(m/l); j=k if abs(r-1)<.02 else (1-r**k)/(1-r)
    u=d/m; U=D/M; w=math.acos(min(1,max(-1,float(u@U)))); v=u if w<1e-4 else (u*math.sin((1-k)*w)+U*math.sin(k*w))/math.sin(w)
    tt=t+(T-t)*j; return tt+v*m*(M/m)**k,tt,l*(L/l)**k,o+(O-o)*j,n*(N/n)**k
def pose(f):
    i=sum(f>=(a+b)/2 for a,b in MOVES)                              # nearest rest position, then the flight that is on
    for j,(a,b) in enumerate(MOVES):
        if a<f<b: return between(ORDER[j][1](f),ORDER[j+1][1](f),k_of(j,f))
    return ORDER[i][1](f)
def weights(f):
    """[(set-up, share)] for the joining step"""
    for j,(a,b) in enumerate(BLEND):
        if a<=f<=b: k=ss((f-a+1)/(b-a+2)); return [(ORDER[j][0],1-k),(ORDER[j+1][0],k)]
    return [(ORDER[sum(f>b for a,b in BLEND)][0],1.)]
def span(sh): i=[n for n,_ in ORDER].index(sh); return (BLEND[i-1][0] if i else 49),(BLEND[i][1] if i<len(BLEND) else 720)
if __name__=='__main__':
    ZN=.8; prev=None; pk={}
    for f in range(49,721):
        c,t,l,o,n=pose(f); w=np.linalg.norm(c-t)*36/l
        if prev is not None: s=np.linalg.norm(t-prev[1])/w*100; z=abs(math.log(w/prev[2]))*100; j=next((i for i,(a,b) in enumerate(MOVES) if a<=f<=b),None); pk.setdefault(j,[0,0]); pk[j]=[max(pk[j][0],s),max(pk[j][1],z)]
        prev=(c,t,w)
    for j,v in pk.items(): print('move',j,MOVES[j] if j is not None else 'rest','fastest slide %.1f%% of width per frame, zoom %.1f%% per frame'%tuple(v))
    print({n:span(n) for n,_ in ORDER})
