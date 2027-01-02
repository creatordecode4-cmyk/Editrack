"""Checks for output frames 0-332: clock never covered, no card left at 120, cuts without a jump, the freeze returns to the untouched frame."""
import sys, os, json, cv2, numpy as np; sys.path.insert(0, os.path.dirname(__file__)); import cards as cd
I = lambda n: cv2.imread(f"renders/part1/{n:04d}.png").astype(np.float32); worst = []; lo = 9e9; hi = -9e9; side = 9e9
for f in range(120):
    b = json.load(open(f"frames/a/cards/{f:04d}.json"))
    if not b: continue
    a = np.load(f"frames/a/cards/{f:04d}.npy")[..., 3].astype(np.float32); z = cd.zoom(f); yy, xx = np.mgrid[b[1]:b[3], b[0]:b[2]]; cx, cy = 540 + (477-540)*z, 960 + (1170-960)*z
    worst.append((int(((a > .02) & (((xx-cx)/(192*z))**2 + ((yy-cy)/(246*z))**2 < 1)).sum()), f)); xs = np.where((a > .5).any(0))[0]
    if len(xs) and any(f >= m["f"] + 12 and f < (min([q["f"] for q in cd.MSG if q["f"] > m["f"]] + [cd.OUT])) for m in cd.MSG): side = min(side, b[0] + xs[0], 1079 - b[0] - xs[-1]); ys = np.where((a > .5).any(1))[0]; lo = min(lo, b[1] + ys[0]); hi = max(hi, b[1] + ys[-1])
print("clock-face pixels covered, worst frame:", max(worst)); print("settled cards: y %d-%d, side margin %d px" % (lo, hi, side)); print("cards at 119:", json.load(open("frames/a/cards/0119.json")))
bl = lambda a: cv2.GaussianBlur(a, (0, 0), 3)
def step(a, b): d = np.abs(bl(I(a)) - bl(I(b))); return "mean %.2f max %.1f" % (d.mean(), d.max())
for a, b in ((117, 118), (118, 119), (119, 120), (120, 121), (223, 224), (224, 225), (225, 226), (330, 331), (331, 332)): print("step", a, b, step(a, b))
def shift(a, b): return cv2.phaseCorrelate(bl(I(a)).mean(2).astype(np.float64), bl(I(b)).mean(2).astype(np.float64), cv2.createHanningWindow((1080, 1920), cv2.CV_64F))[0]
print("shift 119->120 px", np.round(shift(119, 120), 3)); t = cv2.imread("renders/table/0105.png"); print("225 and 332 identical to freeze:", np.array_equal(t, I(225).astype(np.uint8)), np.array_equal(t, I(332).astype(np.uint8)))
