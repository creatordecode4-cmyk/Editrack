"""Put the shoe renders on their backgrounds. Usage: compose_shoe.py RENDERDIR OUTDIR -> shoe_five_views.png (sheet above, render below), shoe_three_quarter.png (1080x1920, pure white), shoe_parts.png"""
import cv2, numpy as np, sys, os
R, O = sys.argv[1:3]; lin = lambda x: (x/255)**2.2; fit = lambda a, h: cv2.resize(a, (round(a.shape[1]*h/a.shape[0]), h), interpolation=cv2.INTER_AREA if h < a.shape[0] else cv2.INTER_CUBIC)
def over(v, bg, s=.75):
    a = cv2.imread(f"{R}/{v}.png", -1).astype(float); k = 255/(65535 if a.max() > 255 else 255); al = a[..., 3:]*k/255; q = f"{R}/{v}_shadow.png"; sh = 0*al; bg = np.broadcast_to(np.array(bg, float), a[..., :3].shape)
    if os.path.exists(q): t = cv2.imread(q, -1)[..., 3:].astype(float)*k/255; sh = np.clip(t - .11, 0, 1)*s*1.1
    return np.uint8(np.clip((lin(a[..., :3]*k)*al + np.clip(1 - al - sh, 0, 1)*lin(bg))**(1/2.2)*255 + .5, 0, 255))
def text(im, t, x, y, s=1., c=(60, 60, 60)): cv2.putText(im, t, (x, y), cv2.FONT_HERSHEY_SIMPLEX, s, c, 2, cv2.LINE_AA)
if __name__ == "__main__":
    os.makedirs(O, exist_ok=True); g = (214, 213, 213); cols = []
    for v, h in (("side", 860), ("front", 860), ("back", 860), ("top", 1500), ("sole", 1500)):
        r = fit(cv2.imread(f"frames/shoe/{v}.png"), h); m = over(v, g); m = m[:, ::-1] if v == "sole" else m; cols.append((v, r, cv2.resize(m, (r.shape[1], h), interpolation=cv2.INTER_AREA)))
    pad = 24; row = lambda L: np.hstack([np.pad(x, ((0, 0), (pad//2, pad//2), (0, 0)), constant_values=255) for x in L]); blk = []
    for L in (cols[:3],): a, b = row([c[1] for c in L]), row([c[2] for c in L]); w = a.shape[1]; h1, h2 = np.full((70, w, 3), 255, np.uint8), np.full((70, w, 3), 255, np.uint8); text(h1, "YOUR SHEET", 20, 48, 1.3); text(h2, "3D MODEL", 20, 48, 1.3); blk += [h1, a, h2, b]
    W = blk[0].shape[1]; L = cols[3:]; c = row([L[0][1], L[0][2], L[1][1], L[1][2]]); c = np.pad(c, ((0, 0), ((W - c.shape[1])//2, W - c.shape[1] - (W - c.shape[1])//2), (0, 0)), constant_values=255) if c.shape[1] < W else cv2.resize(c, (W, round(c.shape[0]*W/c.shape[1])), interpolation=cv2.INTER_AREA); h = np.full((80, W, 3), 255, np.uint8); x0 = max(0, (W - row([L[0][1], L[0][2], L[1][1], L[1][2]]).shape[1])//2); xs = np.cumsum([0] + [q.shape[1] + pad for q in (L[0][1], L[0][2], L[1][1])]); [text(h, t, int(x0 + x + 14), 54, 1.2) for t, x in zip(("YOUR SHEET", "3D MODEL", "YOUR SHEET", "3D MODEL (mirrored)"), xs)]; cv2.imwrite(f"{O}/shoe_five_views.png", np.vstack(blk + [h, c]))
    q = over("q", (255, 255, 255), .8); cv2.imwrite(f"{O}/shoe_three_quarter.png", q); cv2.imwrite(f"{O}/shoe_parts.png", over("parts", (233, 229, 227))); print("three-quarter", q.shape, "corners", [tuple(int(v) for v in q[y, x]) for y in (0, -1) for x in (0, -1)])
