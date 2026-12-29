"""Every frame, no rendering: bottle transform never changes, moving objects never touch the bottle/cap or each other."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,numpy as np,film,shots as K
from mathutils.bvhtree import BVHTree
from mathutils import Matrix
F=film.Film(); vl=bpy.context.view_layer
def bvh(o): m=o.matrix_world; return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
O=bpy.data.objects; body=[o for o in O if o.type=='MESH' and o.name[:4]=='BTL_' ]; still={o.name:bvh(o) for o in body}
mov=[F.thread,F.neroli,F.ced0,F.ced1,F.ced2,F.chip,*F.petals]; hits={}; moved=[]; low={}; x=[1e9,-1e9]; capz=[]
from bpy_extras.object_utils import world_to_camera_view as w2c
for f in range(1,721):
    F.pose(min(f,656)); vl.update()
    for n,m in F.rest.items():
        d=max(abs(a-b) for r,s in zip(O[n].matrix_world,m) for a,b in zip(r,s))
        if d>1e-7: moved.append((f,n,d))
    capz.append(F.cap.location.z); act=[o for o in mov if not o.hide_render]
    if not act: continue
    T={o.name:bvh(o) for o in act}; T2=dict(still); T2['CAP_Stone']=bvh(F.cap)
    if f==253 or f==469: T2['ING_Crocus']=bvh(F.crocus)
    for a in T:
        for b in T2:
            if T[a].overlap(T2[b]): hits.setdefault((a,b),[]).append(f)
        for b in T:
            if a<b and T[a].overlap(T[b]): hits.setdefault((a,b),[]).append(f)
    for o in act:
        z=min((o.matrix_world@v.co).z for v in o.data.vertices); low[o.name]=min(low.get(o.name,9),z)
        if o.name.startswith('ING_Cedar'):
            for v in o.data.vertices: q=w2c(F.sc,F.cam,o.matrix_world@v.co).x*1920; x=[min(x[0],q),max(x[1],q)]
print('bottle parts moved:',moved[:3] or 'none'); print('cap start/end z',capz[0],capz[467],'max',round(max(capz),3))
print('overlaps:',{k:(v[0],v[-1],len(v)) for k,v in hits.items()} or 'none'); print('lowest z',{k:round(v,4) for k,v in low.items()}); print('cedar screen x',[round(v) for v in x])
