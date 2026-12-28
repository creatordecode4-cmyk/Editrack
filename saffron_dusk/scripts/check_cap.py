"""Does the cap touch the pump, collar or glass at any height of the Shot 6 lift?"""
import bpy,sys,os
from mathutils.bvhtree import BVHTree
from mathutils import Matrix
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bpy.ops.wm.open_mainfile(filepath=R+'/bottle.blend')
dg=bpy.context.evaluated_depsgraph_get()
def tree(n,dz=0):
    e=bpy.data.objects[n].evaluated_get(dg); m=e.to_mesh(); M=Matrix.Translation((0,0,dz))@e.matrix_world
    m.calc_loop_triangles(); return BVHTree.FromPolygons([M@v.co for v in m.vertices],[t.vertices[:] for t in m.loop_triangles]),m
for n in('BTL_Pump','BTL_Collar','BTL_Glass'):
    t,_=tree(n); print(n,'overlaps at lift',[z/100 for z in range(0,23) if tree('CAP_Stone',z/100)[0].overlap(t)])
import bmesh
for n in('CAP_Stone','BTL_Glass','BTL_Liquid'):
    b=bmesh.new(); b.from_mesh(tree(n)[1]); print(n,'open edges',sum(not e.is_manifold for e in b.edges),'verts',len(b.verts),'z',round(min(v.co.z for v in b.verts),4),round(max(v.co.z for v in b.verts),4))
