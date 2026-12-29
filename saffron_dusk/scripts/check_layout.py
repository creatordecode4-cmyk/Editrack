import shots; from shots import *; _a,_b=shots._a,shots._b
np.set_printoptions(precision=0,suppress=True)
def row(n,f,*pts): print(f'{n:28s} f{f:3d}',' '.join(f'({x:.0f},{y:.0f})' for x,y in (project(camera(f),p) for p in pts)))
print('horizon y:',{f:round(project(camera(f),camera(f)[0]+V(0,1e6,-camera(f)[0][2]))[1]) for f in(73,97,110,125,150)},'cap top y:',{f:round(project(camera(f),(0,0,1))[1]) for f in(73,97,110,125,150)})
row('S1 edge ends',72,(-.21,FRONT,ZE),(.21,FRONT,ZE))
for f in(73,150,252,516,565,648): row('crocus / label L,R',f,CROCUS,(-.136,FRONT,.456),(.136,FRONT,.456))
for f in(324,516,565,648): row('neroli / cedar / glass R',f,NEROLI,CEDAR,(.214,FRONT,0))
print('P,D',P,round(D),' stem px f253',_a,_b,'vel',VEL,'thread px f252',[project(camera(252),q) for q in thread(252)],'f210',[project(camera(210),q) for q in thread(210)])
print('sunset px',{f:(project(camera(f),sunset(f)[0]).round(),sunset(f)[0].round(3).tolist()) for f in(325,360,388,408)})
print('S5 end speed px/f',(camera(408)[0][2]-camera(407)[0][2])*scale(camera(408),(0,FRONT,.45)),'S6 start',(camera(410)[0][2]-camera(409)[0][2])*scale(camera(409),(0,-.13,.8)),'S5 z end',camera(408)[0][2])
print('cap top lifted',project(camera(432),(0,0,1.22)),'nozzle',project(camera(436),NOZ),'spray x max',max((project(camera(f),q)[0] for f in range(437,466,2) for q in spray(f)[0]),default=0))
for f in(469,475,482,490,496,505,516):
    c=cedar(f); pts=[project(camera(f),p+R@(o+V(sx*BW/6,sy*BD/2,sz*BH))) for (p,R),o in zip(c,PIV) for sx in(-1,1) for sy in(-1,1) for sz in(0,1)]
    w=[p+R@(o+V(sx*BW/6,sy*BD/2,sz*BH)) for (p,R),o in zip(c,PIV) for sx in(-1,1) for sy in(-1,1) for sz in(0,1)]
    print('cedar',f,'screen x',round(min(p[0] for p in pts)),round(max(p[0] for p in pts)),'world x min %.3f z min %.3f'%(min(p[0] for p in w),min(p[2] for p in w)))
row('splash / ring edge',496,SPLASH,SPLASH+V(.15,0,0))
print('A_NEROLI',round(A_NEROLI,1))
