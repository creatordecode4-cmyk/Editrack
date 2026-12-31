"""saves one shot as a self-contained .blend and reports what moves in it: save_blend.py SHOT FRAME OUT.blend
Water, grass and other per-frame shapes are set by movie.py, so the file is a snapshot at FRAME; the full motion comes from the script."""
import sys,os,bpy,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import movie as M
sh,f,out=sys.argv[1],int(sys.argv[2]),sys.argv[3]; s=M.Movie(sh,1920,24); B=bpy.data.objects; a,b=M.RANGE[sh]
def at(q): [fn(q) for fn in s.static]; s.sc.frame_set(q); bpy.context.view_layer.update(); return {o.name:np.array(o.matrix_world) for o in B if o.type=='MESH'}
W=at(a); mv=set()
for q in range(a,b+1):
    for n,m in at(q).items():
        if n not in W or np.abs(m-W[n]).max()>1e-6: mv.add(n)
print(sh,f'frames {a}-{b}: meshes that change place:',sorted(mv),'| bottle parts that move:',sorted(n for n in mv if n[:4] in('BTL_','LBL_','CAP_')))
at(f); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out),compress=True)
