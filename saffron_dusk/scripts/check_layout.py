"""Framing and camera speed as numbers, no rendering."""
import numpy as np, shots as K
from shots import V,project,camera,FRONT,ZE
r=lambda p:f'({p[0]:.0f},{p[1]:.0f})'
print('gold line y / horizon y:',{f:(round(project(camera(f),(0,FRONT,ZE))[1]),round(project(camera(f),camera(f)[0]+V(0,1e6,-camera(f)[0][2]))[1])) for f in(54,72,80,88,97,110,125,150)})
print('cap top y in text 1:',{f:round(project(camera(f),(0,0,1))[1]) for f in(97,110,125,150)})
print('blossom:',{f:r(project(camera(f),K.neroli(f)[0])) for f in(253,258,264,270,280,290,306,324)},'P',r(K.P),'D',round(K.D),'at 306:',round(2*K.NR*K.scale(camera(306),K.neroli(306)[0])))
print('glass sun:',{f:(r(project(camera(f),K.sunset(f)[0])),round(2*K.sunset(f)[1]*K.scale(camera(f),K.sunset(f)[0]))) for f in(325,334,360,384,396,408)})
print('disc:',{f:r(K.disc(f)[0]) for f in(469,474,482,516,564,565,648)})
for n,q,fs in(('crocus',K.CROCUS+V(0,0,.12),(97,150,190,240,517,600,648)),('neroli',K.NEROLI,(300,517,600,648)),('cedar',K.CEDAR,(517,600,648))): print(n,{f:r(project(camera(f),q)) for f in fs})
# screen speed of the point the camera looks at (px per frame): one smooth bell per move, matched at the joins
def speed(f,take): c=camera(f-.5,take); return np.linalg.norm(project(camera(f+.5,take),c[1])-project(c,c[1]))
v=[]
for f in range(1,657): t=K.TAKE_OF[K.shot(f)]; c=camera(f,t); w=[V(*c[1])+d for d in(V(-.2,0,.2),V(.2,0,-.2),V(0,0,0))]; v.append(np.mean([np.linalg.norm(project(camera(f+.5,t),q)-project(camera(f-.5,t),q)) for q in w]))
v=np.array(v); print('speed at joins 168|169 %.0f %.0f  324|325 %.0f %.0f  468|469 %.0f %.0f'%tuple(v[i-1] for i in(168,169,324,325,468,469)))
print('peaks',[(i+1,round(v[i])) for i in range(1,655) if v[i]>v[i-1] and v[i]>=v[i+1] and v[i]>6]); print('jolts',[(i+1,round(v[i-1],1),round(v[i],1)) for i in range(1,656) if i+1 not in(169,325,469) and abs(v[i]-v[i-1])>6 and max(v[i],v[i-1])>2*min(v[i],v[i-1])])
