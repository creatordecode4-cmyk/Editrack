"""Build models/shoe.blend. Every layer is its own collection under SHOE, each with an empty (SHOE_laces, ...) to move it."""
import sys, os, time; sys.path.insert(0, os.path.dirname(__file__)); import bpy, numpy as np, shoe_bl as B, shoe_parts as P, shoe_mats as MM
def build(path, grey=False):
    sc = B.reset(); M = MM.materials(); O = P.build(); root = bpy.data.collections.new("SHOE"); sc.collection.children.link(root); R = bpy.data.objects.new("SHOE_ROOT", None); root.objects.link(R); C = {}; E = {}; n = 0
    for p in ("laces", "tongue", "upper", "insole", "midsole", "strip", "outsole"): C[p] = bpy.data.collections.new("SHOE_" + p); root.children.link(C[p]); E[p] = bpy.data.objects.new("PART_" + p, None); E[p].empty_display_size = .03; C[p].objects.link(E[p]); E[p].parent = R
    for k, d in O.items(): m = d["mat"]; o = B.mesh(k, d["V"], d["F"], [M[x] for x in (m if isinstance(m, list) else [m])], d.get("N"), d.get("attrs"), d.get("uv"), C[d["part"]], d.get("mi")); o.parent = E[d["part"]]; n += len(o.data.polygons)
    for i in bpy.data.images:
        if i.filepath: i.pack()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True); print(len(O), "objects,", n, "faces", os.path.getsize(path)//2**20, "MB")
if __name__ == "__main__": t = time.time(); build(sys.argv[1] if len(sys.argv) > 1 else "models/shoe.blend"); print("%.0f s" % (time.time() - t))
