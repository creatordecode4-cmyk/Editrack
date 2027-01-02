"""Part C checks: text inside x 80-960, y 270-1250, and nothing in front of Sam's face. Usage: check_part_c.py LOCAL_FRAMES"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(__file__)); import comp_part_c as C
fx, fy = np.mgrid[0:1920, 0:1080][1], np.mgrid[0:1920, 0:1080][0]; bad = 0; ext = [9999, 9999, 0, 0]; near = 0
for l in [j for a in sys.argv[1:] for j in (range(*map(int, a.split(":"))) if ":" in a else [int(a)])]:
    C.LOG = []; C.frame(C.A0 + l); s = 1 + .07*C.ss(min(l, 130)/130); sB = 1 + .025*C.ss(min(l, 130)/130)
    face = ((fx - (C.AX + (455 - C.AX)*s))/(112*s))**2 + ((fy - (C.AY + (765 - C.AY)*s))/(140*s))**2 < 1                  # forehead to chin, with a margin
    for k, a in C.LOG:
        m = a > .3
        if k != "text" and (m & face).any(): print("local", l, k, "on the face:", int((m & face).sum()), "px"); bad += 1
        if k in ("text", "box") and m.any() and l < 142:
            ys, xs = np.where(m); z = sB if k == "text" else 1; b = [C.AX + (xs.min() - C.AX)*z, C.AY + (ys.min() - C.AY)*z, C.AX + (xs.max() - C.AX)*z, C.AY + (ys.max() - C.AY)*z]
            if b[0] < 80 or b[1] < 270 or b[2] > 960 or b[3] > 1250: print("local", l, k, "outside:", np.round(b)); bad += 1
            ext = [min(ext[0], b[0]), min(ext[1], b[1]), max(ext[2], b[2]), max(ext[3], b[3])]
print("problems:", bad, "| text and boxes span x %.0f-%.0f, y %.0f-%.0f" % (ext[0], ext[2], ext[1], ext[3]))
