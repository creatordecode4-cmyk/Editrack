"""S6: does a floating note touch the bottle or cap, does the cap touch anything but its collar and actuator, and which parts are keyed? check_spray.py [step]
SAVE=file.blend also saves the scene."""
import sys,os,bpy,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import spray as S
from mathutils.bvhtree import BVHTree
st=int(sys.argv[1]) if len(sys.argv)>1 else 1; s=S.build(1,320,1); B=bpy.data.objects
if os.environ.get('SAVE'): s.frame_set(352); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'],compress=True)
def tree(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m=e.to_mesh(); V=[o.matrix_world@v.co for v in m.vertices]; t=BVHTree.FromPolygons(V,[p.vertices[:] for p in m.polygons]); e.to_mesh_clear(); return t,V
name=[o for o in B if o.type=='MESH' and o.name[:4] in('BTL_','LBL_','CAP_')]; keyed=[o.name for o in name if o.animation_data and o.animation_data.action]; still=[o for o in name if o.name not in keyed]; mv=[o for o in B if o.name in('ING_Thread1','ING_Petal1','ING_Shaving')]; cap=[o for o in name if o.name[:3]=='CAP']
print('objects:',[o.name for o in name]); print('keyed bottle parts:',keyed,' notes:',[o.name for o in mv]); W0={o.name:np.array(o.matrix_world) for o in still}; T={o.name:tree(o)[0] for o in still}; hit={}; ch={}; gap={}; bad=set(); n=0; seat={}
for f in range(S.A0,S.A1+1,st):
    s.frame_set(f); bpy.context.view_layer.update(); K={o.name:tree(o) for o in name if o.name in keyed}; n+=1
    for o in mv:
        if o.hide_render: continue
        t,V=tree(o)
        for k,b in [*T.items(),*((k,v[0]) for k,v in K.items())]:
            if t.overlap(b): hit.setdefault((o.name,k),[]).append(f)
            g=min((b.find_nearest(v)[3] or 9) for v in V[::7]); gap[o.name]=min(gap.get(o.name,(9,0,'')),(round(g,3),f,k))
    for c in cap:
        for k,b in T.items():
            if k[:3]!='CAP' and K[c.name][0].overlap(b): ch.setdefault((c.name,k),[]).append(f)
    for o in still:
        if np.abs(np.array(o.matrix_world)-W0[o.name]).max()>1e-6: bad.add(o.name)
    if f in(S.A0,S.A1): seat[f]=[tuple(round(x,5) for x in c.location) for c in cap]
span=lambda d:{k:(v[0],v[-1],len(v)) for k,v in d.items()}
print(f'S6 frames checked: {n}; notes touching bottle or cap (first, last, frames):',span(hit)); print('smallest gap of each note (H):',gap); print('cap touching other parts (first, last, frames):',span(ch)); print('cap place at the first and last frame:',seat); print('still parts that moved:',sorted(bad))
