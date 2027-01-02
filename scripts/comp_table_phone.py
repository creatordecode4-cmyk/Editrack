"""Composite the phone layers over the plate in linear light -> renders/table/####.png (1080x1920). Usage: comp_table_phone.py FRAMES (7 or 0:148)"""
import os, cv2, numpy as np, json, sys
d = np.load("frames/a/camera.npz"); W2C, F, C = d["W2C"], float(d["F"]), d["C"]; SC = 1080/718; OFF = (1280*SC - 1920)/2
SHIFT = np.load("frames/a/offset.npy") if os.path.exists("frames/a/offset.npy") else np.zeros((148, 2))   # from refine_slide.py
lin = lambda a: np.where(a <= .04045, a/12.92, ((a + .055)/1.055)**2.4); srgb = lambda a: np.where(a <= .0031308, a*12.92, 1.055*np.maximum(a, 1e-8)**(1/2.4) - .055)
RATIO = np.array([8., 7., 5.7])                                # BGR: sun / room light on the wood
BLUR, GRAIN = 1.45, .9                                          # output px, 8-bit levels, measured on the clock
CONTACT = 2.0                                                  # room-light contact shadow strength, matched to the dark under the clock
def px(i, v): Y = W2C[i, 2, :3] @ np.array([-.056, .09, 0]) + W2C[i, 2, 3]; return F*SC*v/Y
def comp(i, src=None, shake=(0, 0), extra=None, glow=None, grain=True):
    """Defaults give the approved shot. Part A adds: shake (px), extra (the screen's own light, linear), glow (light on the plate, linear), its own plate and grain."""
    src = (cv2.imread(f"frames/a/{i:04d}.png") if src is None else src).astype(np.float32)
    M = np.float32([[SC, 0, .5*SC - .5], [0, SC, .5*SC - .5 - OFF]]); big = np.clip(cv2.warpAffine(src, M, (1080, 1920), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE), 0, 255)
    x0, y0, x1, y1 = json.load(open(f"frames/a/phone/crop_{i:04d}.json")); Ms = np.float32([[1, 0, SHIFT[i, 0] + shake[0]], [0, 1, SHIFT[i, 1] + shake[1]]])
    def rd(p, q="phone"): a = np.nan_to_num(np.load(f"frames/a/{q}/{p}_{i:04d}.npy").astype(np.float32)); return cv2.GaussianBlur(cv2.warpAffine(a, Ms, a.shape[1::-1], flags=cv2.INTER_LINEAR), (0, 0), BLUR, borderType=cv2.BORDER_CONSTANT)
    env, sun = rd("env"), rd("sun"); h, w = env.shape[:2]; pl = lin(big[y0:y0+h, x0:x0+w]/255.)
    # how sunlit is the wood under each pixel: red channel, knots closed, softened
    pad = int(px(i, .012)) | 1; red = lin(big[max(0, y0-pad*2):y0+h+pad*2, max(0, x0-pad*2):x0+w+pad*2, 2]/255.).astype(np.float32)
    red = cv2.morphologyEx(cv2.GaussianBlur(red, (0, 0), 1.5), cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (pad, max(3, pad//2) | 1))); red = cv2.GaussianBlur(red, (0, 0), max(1, pad*.12))
    oy, ox = y0 - max(0, y0-pad*2), x0 - max(0, x0-pad*2); t = np.clip((red[oy:oy+h, ox:ox+w] - .15)/(.48 - .15), 0, 1); m = (t*t*(3 - 2*t))[..., None]
    k = m*RATIO/(1 + m*RATIO); ph = env[..., :3] + m*sun[..., :3] + (0 if not extra else extra*rd("screen", "phone_screen")[..., :3]); pk = ph.max(2, keepdims=True); ph = ph*np.where(pk > .5, (.5 + .38*(1 - np.exp(-(pk - .5)/.38)))/np.maximum(pk, 1e-6), 1)   # soft highlight roll-off, keeps the warm hue
    res = pl*((1 - k)*np.maximum(1 - env[..., 3:], 0)**CONTACT + k*(1 - sun[..., 3:])) + ph
    al = np.maximum(env[..., 3:], sun[..., 3:]*m); g = np.random.default_rng(i).standard_normal((h, w, 1)); g = cv2.GaussianBlur(g, (0, 0), .9)[..., None]; g *= GRAIN/g.std()
    o = big.copy()
    if glow is not None: o = srgb(np.clip(lin(o/255.) + glow, 0, 1))*255; res = res + glow[y0:y0+h, x0:x0+w]*(1 - env[..., 3:])
    o[y0:y0+h, x0:x0+w] = srgb(np.clip(res, 0, 1))*255 + (g*al if grain else 0); return np.uint8(np.clip(o + .5, 0, 255)) if grain else o
if __name__ == "__main__":
    os.makedirs("renders/table", exist_ok=True)
    for i in [j for a in sys.argv[1:] for j in (range(*map(int, a.split(':'))) if ':' in a else [int(a)])]: cv2.imwrite(f"renders/table/{i:04d}.png", comp(i))
