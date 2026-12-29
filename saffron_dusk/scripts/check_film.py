"""does anything that moves in S3, S4, S7 touch the bottle, and does the bottle stay still? check_film.py SHOT step"""
import sys,os,bpy,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import movie as M
from mathutils.bvhtree import BVHTree
sh,st=sys.argv[1],int(sys.argv[2]); s=M.Movie(sh,320,1); B=bpy.data.objects
def tree(o): 
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m=e.to_mesh(); t=BVHTree.FromPolygons([o.matrix_world@v.co for v in m.vertices],[p.vertices[:] for p in m.polygons]); v=np.array([o.matrix_world@v.co for v in m.vertices]); e.to_mesh_clear(); return t,v
bot=[o for o in B if o.type=='MESH' and o.name in('BTL_Glass','CAP_Stone','BTL_Collar')]; T={o.name:tree(o)[0] for o in bot}; W0={o.name:np.array(o.matrix_world) for o in B if o.name[:4] in('BTL_','LBL_','CAP_')}
print('keys on bottle parts:',[o.name for o in B if o.name[:4] in('BTL_','LBL_','CAP_') and o.animation_data and o.animation_data.action])
mv=[o for o in B if o.type=='MESH' and o.name.startswith(('ING_Block','ING_Cedar','ING_Chip','ING_Neroli_','ING_NeroliStem','ING_ThreadHero'))]; hit={}; low={}; near=9
for f in range(M.RANGE[sh][0],M.RANGE[sh][1]+1,st):
    for fn in s.static: fn(f)
    s.sc.frame_set(f); bpy.context.view_layer.update()
    for o in mv:
        if o.hide_render: continue
        t,v=tree(o); near=min(near,float(np.min(np.hypot(np.maximum(np.abs(v[:,0])-.205,0),np.maximum(np.abs(v[:,1])-.16,0))[v[:,2]<1.]))if (v[:,2]<1.).any() else 9)
        for n,b in T.items():
            if t.overlap(b): hit.setdefault(o.name,[]).append((f,n))
        if o.name[4:9] in('Block','Cedar'): d=min(z-s.g(x,y) for x,y,z in v[::37]); low[o.name]=min(low.get(o.name,(9,0)),(round(d,3),f))
print(sh,'touching bottle:',{k:v[:3] for k,v in hit.items()},'nearest gap to the bottle outline',round(near,3)); print('deepest point below rock:',low); print('bottle moved:',[n for n,m in W0.items() if np.abs(np.array(B[n].matrix_world)-m).max()>1e-6])
