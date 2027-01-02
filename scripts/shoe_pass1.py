"""Pass 1: grey shape, outline compared with the sheet. Usage: shoe_pass1.py OUTDIR"""
import sys, os, cv2, numpy as np; sys.path.insert(0, os.path.dirname(__file__)); import shoe_geo as G; from shoe_trace import MS, GX, GZ, MT, TX, TY
def parts(nu=700):
    A, B, P = G.grid(nu, 90); N = G.normals(P); L = G.lining(P, N, G.edge_t(A[:, 0])); U = np.concatenate([P, L], 1); w = np.r_[np.linspace(0, .25, 24), np.linspace(.25, 1, 40)[1:]]; A, B, W = G.grid(nu, len(w), G.sole_wall, w)
    c = W.mean(1); sp = np.stack([np.clip(c[:, 0], 45, 262), 0*c[:, 0] + G.MID], 1); k = np.linspace(0, 1, 30)[1:]; bo = np.stack([np.concatenate([G.mix(W[:, 0, :2], sp, q), (G.zbot(np.clip(G.mix(W[:, 0, 0], sp[:, 0], q), 0, 300)))[:, None]], 1) for q in k], 1); S = np.concatenate([bo[:, ::-1], W, np.stack([np.concatenate([G.mix(W[:, -1, :2], sp, q), G.ztop(G.mix(W[:, -1, 0], sp[:, 0], q))[:, None]], 1) for q in k], 1)], 1)
    u = np.linspace(-1, 1, 81); v = np.linspace(0, 1, 90); uu, vv = np.meshgrid(u, v, indexing="ij"); T, n = G.tongue(uu, vv); th = 3 + 5*G.ss((vv - .45)/.4); D = T - n*(th*np.sqrt(np.clip(1 - np.abs(uu)**6, 0, 1)))[..., None]; return dict(upper=(U, G.quads(nu, U.shape[1])), sole=(S, G.quads(nu, S.shape[1])), tongue=(T, G.quads(81, 90, False)), tongue_in=(D, G.quads(81, 90, False, True)))
def sil(P3, F, view):
    V = P3.reshape(-1, 3); p = {"side": np.c_[V[:, 0]/MS + GX, GZ - V[:, 2]/MS], "top": np.c_[V[:, 1]/MT + TX, V[:, 0]/MT + TY]}[view]; m = np.zeros({"side": (960, 1760), "top": (1720, 720)}[view], np.uint8)
    for q in np.round(p[F]*8).astype(np.int32): cv2.fillConvexPoly(m, q, 255, shift=3)
    return m
if __name__ == "__main__":
    D = sys.argv[1]; Ps = parts(360); o = []
    for v in ("side", "top"):
        im = cv2.imread(f"frames/shoe/{v}.png"); m = np.maximum.reduce([sil(*Ps[k], v) for k in Ps])
        for k, c in (("sole", (0, 160, 255)), ("upper", (0, 0, 255)), ("tongue", (0, 200, 0))): cn, _ = cv2.findContours(sil(*Ps[k], v), 0, 1); cv2.drawContours(im, cn, -1, c, 3)
        if v == "top": r = cv2.imread("frames/shoe/mask_top.png", 0) > 0; print("top view overlap (IoU) %.3f" % ((r & (m > 0)).sum()/(r | (m > 0)).sum()))
        cv2.imwrite(f"{D}/ov_{v}.png", im)
