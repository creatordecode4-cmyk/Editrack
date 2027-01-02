"""Part C checks: all text inside x 80-960, y 270-1250, nothing in front of Sam's face, caption boxes clear of the face, the title, the strip's words and each other. Usage: check_part_c.py LOCAL_FRAMES"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(__file__)); import comp_part_c as C
fy, fx = np.mgrid[0:1920, 0:1080]; bad = 0; ext = [9999, 9999, 0, 0]
for l in [j for a in sys.argv[1:] for j in (range(*map(int, a.split(":"))) if ":" in a else [int(a)])]:
    C.LOG = []; C.frame(C.A0 + l); s = C.cam(l)[0]; face = ((fx - (C.AX + (455 - C.AX)*s))/(112*s))**2 + ((fy - (C.AY + (765 - C.AY)*s))/(140*s))**2 < 1                  # forehead to chin, with a margin
    M = [(k, a > .3) for k, a in C.LOG]
    for k, m in M:
        if not m.any(): continue
        if (k == "front" or k[:3] == "box") and l <= C.EXIT and (m & face).any(): print("local", l, k, "on the face:", int((m & face).sum()), "px"); bad += 1
        if k != "front":
            ys, xs = np.where(m); b = [xs.min(), ys.min(), xs.max(), ys.max()]; ext = [min(ext[0], b[0]), min(ext[1], b[1]), max(ext[2], b[2]), max(ext[3], b[3])]
            if b[0] < 81 or b[1] < 271 or b[2] > 959 or b[3] > 1249: print("local", l, k, "outside:", b); bad += 1
    bx = [(k, m) for k, m in M if k[:3] == "box"]; rest = [(k, m) for k, m in M if k in ("title", "strip")]
    for i, (k, m) in enumerate(bx):
        for k2, m2 in bx[i+1:] + rest:
            if (m & m2).any(): print("local", l, k, "touches", k2, int((m & m2).sum()), "px"); bad += 1
print("problems:", bad, "| text and boxes span x %.0f-%.0f, y %.0f-%.0f" % (ext[0], ext[2], ext[1], ext[3]))
