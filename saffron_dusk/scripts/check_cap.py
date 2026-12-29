"""Does the cap touch the pump, collar or glass at any height of the lift? Pump at rest and pressed."""
import bpy,sys,os
from mathutils.bvhtree import BVHTree
from mathutils import Matrix
import bmesh
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import bottle
bpy.ops.wm.read_factory_settings(use_empty=True); bottle.build(); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
def tree(n,dz=0):
    e=bpy.data.objects[n].evaluated_get(dg); m=e.to_mesh(); M=Matrix.Translation((0,0,dz))@e.matrix_world
    m.calc_loop_triangles(); return BVHTree.FromPolygons([M@v.co for v in m.vertices],[t.vertices[:] for t in m.loop_triangles]),m
L=[z/100 for z in range(0,82,2)]; C={z:tree('CAP_Stone',z)[0] for z in L}
for n in('BTL_Actuator','BTL_Orifice','BTL_Sleeve','BTL_Collar','BTL_Glass'): t=tree(n)[0]; print(n,'overlaps at lift',[z for z in L if C[z].overlap(t)])
for n in('BTL_Actuator','BTL_Orifice'): t=tree(n,-.015)[0]; print(n,'pressed: overlaps sleeve',bool(tree('BTL_Sleeve')[0].overlap(t)))
for n in('CAP_Stone','BTL_Glass','BTL_Liquid'):
    b=bmesh.new(); b.from_mesh(tree(n)[1]); print(n,'open edges',sum(not e.is_manifold for e in b.edges),'verts',len(b.verts),'z',round(min(v.co.z for v in b.verts),4),round(max(v.co.z for v in b.verts),4))
# thinnest wall between scoop and hollow
from mathutils import Vector
t=C[0]; w=[]
for i in range(-12,13):
    for z in range(76,85):
        o=Vector((i*.005,-.3,z/100)); h=t.ray_cast(o,Vector((0,1,0)))
        if h[0]:
            k=t.ray_cast(h[0]+Vector((0,.0005,0)),Vector((0,1,0)))
            if k[0]: w.append((k[0].y-h[0].y,round(o.x,3),z/100))
print('thinnest front wall',min(w))
