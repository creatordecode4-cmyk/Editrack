"""Do the drifting notes touch the bottle or the cap in any frame, and do they stay inside x 660-1260?"""
import bpy,sys,os,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import spray
from mathutils.bvhtree import BVHTree
s=spray.build(1,320,1); B=bpy.data.objects
def pts(o,dg): e=o.evaluated_get(dg); me=e.to_mesh(); a=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',a); M=np.array(e.matrix_world); a=a.reshape(-1,3)@M[:3,:3].T+M[:3,3]; me.calc_loop_triangles(); return a,[t.vertices[:] for t in me.loop_triangles]
N=['ING_Thread1','ING_Petal1','ING_Shaving']; S=['BTL_Glass','BTL_Collar','BTL_Sleeve','CAP_Stone']; near={n:(9,0,'') for n in N}; hit=[]; xs={n:[9999,0] for n in N}
for f in range(347,421):
    s.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); T={n:BVHTree.FromPolygons(*map(list,(lambda p:(p[0].tolist(),p[1]))(pts(B[n],dg)))) for n in S}; c,a=spray.cam(f)
    for n in N:
        v,F=pts(B[n],dg); t=BVHTree.FromPolygons(v.tolist(),F); 
        for k in S:
            if T[k].overlap(t): hit.append((n,k,f))
            d=min(T[k].find_nearest(tuple(p))[3] for p in v[::max(1,len(v)//60)]); near[n]=min(near[n],(round(d,3),f,k))
        z=v[:,1]-c[1]; x=960+100/36*1920*(v[:,0]-.08-0*z)/z; y=540-100/36*1920*(v[:,2]-c[2])/z; on=(y>0)&(y<1080)
        if on.any(): xs[n]=[min(xs[n][0],int(x[on].min())),max(xs[n][1],int(x[on].max()))]
print('touching:',hit); print('nearest:',near); print('screen x range:',xs)
