"""Trace the sheet: silhouettes, the blue/white border and the outlines of the sole -> frames/shoe/trace.npz, all in millimetres.
Shoe space: X 0 = toe tip .. 300 = heel, Y = left/right (-Y is the side seen in the side view), Z up, ground = 0."""
import cv2, numpy as np
MS, GX, GZ = 300/1655., 53., 910.                   # side view (4x crop): mm per px, toe tip column, ground row
MT, TX, TY = 300/1626., 355., 45.                   # top view: mm per px, centre column, toe row
side = lambda px, py: ((np.asarray(px, float) - GX)*MS, (GZ - np.asarray(py, float))*MS)                 # -> X, Z
top = lambda px, py: ((np.asarray(py, float) - TY)*MT, (np.asarray(px, float) - TX)*MT)                  # -> X, Y
def mask(n, thr=9):
    """shoe or background: saturation for the blue, difference from the grey for the white"""
    im = cv2.imread(f"frames/shoe/{n}.png"); h, w = im.shape[:2]; L = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); m = np.full((h, w), cv2.GC_PR_BGD, np.uint8); bg = np.median(np.r_[L[:12].reshape(-1, 3), L[-12:].reshape(-1, 3)], 0); d = np.linalg.norm(L - bg, axis=2); m[d > thr] = cv2.GC_PR_FGD; m[(L[..., 2] < 108)] = cv2.GC_FGD; m[:10] = m[-10:] = 0; m[:, :10] = m[:, -10:] = 0
    a, b = np.zeros((1, 65)), np.zeros((1, 65)); cv2.grabCut(im, m, None, a, b, 5, cv2.GC_INIT_WITH_MASK); f = ((m == 1) | (m == 3)).astype(np.uint8); n_, l, s, _ = cv2.connectedComponentsWithStats(f); f = (l == 1 + s[1:, 4].argmax()).astype(np.uint8); c, _ = cv2.findContours(f, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); return cv2.drawContours(np.zeros((h, w), np.uint8), c, -1, 255, -1)
if __name__ == "__main__":
    o = {}
    for n in ("side", "front", "back", "top", "sole"): m = mask(n); cv2.imwrite(f"frames/shoe/mask_{n}.png", m); im = cv2.imread(f"frames/shoe/{n}.png"); c, _ = cv2.findContours(m, 0, 1); cv2.drawContours(im, c, -1, (0, 0, 255), 2); cv2.imwrite(f"frames/shoe/trace_{n}.png", im); x, y, w, h = cv2.boundingRect(m); print(n, "box", x, y, x + w, y + h)
    im = cv2.imread("frames/shoe/side.png"); hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); blue = ((hsv[..., 1] > 120) & (hsv[..., 0] > 95) & (hsv[..., 0] < 125)).astype(np.uint8); m = cv2.imread("frames/shoe/mask_side.png", 0) > 0; T = []
    for x in range(60, 1706, 5):
        yb = np.where(blue[560:, x])[0]; ys = np.where(m[:, x])[0]; T.append((x, 560 + yb.min() if len(yb) else 0, ys.min(), ys.max()))
    T = np.array(T, float); o["side_x"] = (T[:, 0] - GX)*MS; o["sole_top"], o["sil_top"], o["sil_bot"] = [(GZ - T[:, i])*MS for i in (1, 2, 3)]
    for n in ("top", "sole"):
        m = cv2.imread(f"frames/shoe/mask_{n}.png", 0) > 0; R = np.array([(y, np.where(m[y])[0].min(), np.where(m[y])[0].max()) for y in range(1720) if m[y].any()], float); o[n + "_rows"] = R
    np.savez("frames/shoe/trace.npz", **o)
    for i in range(0, len(T), 18): print("px %4d  sole top %4d  silhouette %4d %4d" % tuple(T[i]))
    for n in ("top", "sole"): print(n, [tuple(map(int, r)) for r in o[n + "_rows"][::120]])
