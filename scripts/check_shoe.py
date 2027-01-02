"""Check models/shoe.blend: layers, size, faces, textures packed, and how well the outline fits the sheet's side and top views."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); import bpy, numpy as np, cv2
bpy.ops.wm.open_mainfile(filepath=os.path.abspath("models/shoe.blend")); A = []; from shoe_trace import MS, GX, GZ, MT, TX, TY
for c in bpy.data.collections["SHOE"].children:
    o = [x for x in c.objects if x.type == "MESH"]; V = []
    for x in o: v = np.empty(len(x.data.vertices)*3, np.float32); x.data.vertices.foreach_get("co", v); V.append(v.reshape(-1, 3)*1000)
    for x, v in zip(o, V): f = np.empty(len(x.data.loops), np.int32); x.data.loops.foreach_get("vertex_index", f); n = len(x.data.polygons); s = np.empty(n, np.int32); x.data.polygons.foreach_get("loop_start", s); A.append((v, f, s))
    v = np.concatenate(V); print("%-14s %2d objects %8d faces  X %6.1f..%6.1f  Y %6.1f..%5.1f  Z %6.1f..%6.1f mm  parent %s" % (c.name, len(o), sum(len(x.data.polygons) for x in o), *np.c_[v.min(0), v.max(0)].ravel(), {x.parent.name for x in o}), "bad" if not np.isfinite(v).all() else "")
print("images not packed:", [i.name for i in bpy.data.images if i.filepath and not i.packed_file]); v = np.concatenate([a[0] for a in A]); print("whole shoe %.0f x %.0f x %.0f mm" % tuple(np.ptp(v, 0)))
def fill(view):
    m = np.zeros({"side": (960, 1760), "top": (1720, 720)}[view], np.uint8)
    for v, f, s in A:
        p = np.c_[v[:, 0]/MS + GX, GZ - v[:, 2]/MS] if view == "side" else np.c_[v[:, 1]/MT + TX, v[:, 0]/MT + TY]; p = np.int32(np.round(p)); ok = (p >= 0).all(1) & (p[:, 0] < m.shape[1]) & (p[:, 1] < m.shape[0]); m[p[ok, 1], p[ok, 0]] = 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9))); c, _ = cv2.findContours(m, 0, 2); return cv2.drawContours(np.zeros_like(m), c, -1, 255, -1) > 0
t = fill("top"); r = cv2.imread("frames/shoe/mask_top.png", 0) > 0; print("top outline overlap %.1f %%" % (100*(t & r).sum()/(t | r).sum()))
im = cv2.imread("frames/shoe/side.png"); s = fill("side"); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); g = cv2.GaussianBlur(im, (0, 0), 2).astype(float); c, _ = cv2.findContours(np.uint8(s), 0, 1); cv2.drawContours(im, c, -1, (0, 0, 255), 2); cv2.imwrite(sys.argv[1], im)
