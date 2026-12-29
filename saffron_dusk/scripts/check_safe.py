"""9:16 safety: screen x range of plate, plate lettering and sun for each shot (safe is 660-1260)"""
import shots as K
from shots import V,project,camera
for n,a,b in K.SHOTS[:9]:
    P=[];T=[];Z=[]
    for f in range(a,b+1):
        c=camera(f); 
        for s in(-1,1):
            p,t=project(c,V(s*.136,-.166,.456)),project(c,V(s*.120,-.166,.456))
            if 60<p[1]<1020: P.append(p[0]); T.append(t[0])
        g=K.sunset(f); d=K.disc(f)
        if g is not None: x=project(c,g[0])[0]; Z+=[x-K.D/2,x+K.D/2]
        if d is not None: Z+=[d[0][0]-d[1]/2,d[0][0]+d[1]/2]
    r=lambda L:f'{min(L):.0f}-{max(L):.0f}'+('' if min(L)>=660 and max(L)<=1260 else ' OUT') if L else '-'
    print(f'{n}: plate {r(P)} | lettering {r(T)} | sun {r(Z)}')
