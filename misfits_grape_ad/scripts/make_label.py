"""Build the can label texture.

Priority:
  1. assets/label_flat.png  (flat unwrapped artwork, full 360 degrees)  -> used as is.
  2. otherwise: crop the can front from assets/can_reference.png, un-project the
     cylinder, flatten the baked lighting, remove baked droplets as well as
     possible, upscale, and paste it on the front 180 degrees of a plain purple label.

Output: work/label.png  (+ work/label_source.txt saying where it came from)
The label is only cleaned and resampled. Nothing is redrawn.
"""
import os, sys, json
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda *p: os.path.join(ROOT, *p)
OUT_W, OUT_H = 4096, 3072          # full wrap (166.5 mm) x label height (~125 mm)

# ---- measured on can_reference.png (756x1344) ------------------------------
CX = 378.0            # can axis in the picture
L_BODY, R_BODY = 202.5, 553.0
Y_TOP_C, Y_BOT_C = 247.0, 1104.0   # label top / bottom at the can centre line
SAG = 13.5            # perspective sag of horizontal lines at the silhouette (px)
MAX_DEG = 74.0        # beyond this the crop is too compressed: fade to plain purple
FADE_DEG = 6.0


def edges_for_rows(img):
    """Left/right silhouette per row (the neck narrows near the top)."""
    h = img.shape[0]
    V = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 2].astype(np.float32)
    L = np.full(h, L_BODY, np.float32); R = np.full(h, R_BODY, np.float32)
    for y in range(226, 330):
        xs = np.where(V[y, 150:620] > 60)[0]
        if len(xs) > 50:
            L[y] = max(150 + xs.min(), L_BODY); R[y] = min(150 + xs.max(), R_BODY)
    L[226:330] = cv2.GaussianBlur(L[200:356].reshape(-1, 1), (1, 21), 0).ravel()[26:130]
    R[226:330] = cv2.GaussianBlur(R[200:356].reshape(-1, 1), (1, 21), 0).ravel()[26:130]
    L[:226] = L[226]; R[:226] = R[226]
    return L, R


def superres(img, scale=4):
    """EDSR x4 (faithful, non-generative) if the model and an OpenCV 4.x copy are
    available (see README), else Lanczos."""
    import subprocess
    model = A('work', 'models', 'EDSR_x4.pb'); cv4 = A('work', 'cv4')
    src, dst = A('work', 'can_crop.png'), A('work', 'can_crop_x4.png')
    cv2.imwrite(src, img)
    if os.path.exists(dst) and os.path.getmtime(dst) > os.path.getmtime(A('assets', 'can_reference.png')):
        return cv2.imread(dst), 'EDSR x4'
    if os.path.exists(model) and os.path.isdir(cv4):
        try:
            env = dict(os.environ, PYTHONPATH=cv4)
            subprocess.run([sys.executable, A('scripts', 'sr_edsr.py'), src, dst, model], env=env, check=True)
            return cv2.imread(dst), 'EDSR x4'
        except Exception as e:
            print('EDSR failed:', e)
    return cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_LANCZOS4), 'Lanczos x4'


# regions (normalised x0,y0,x1,y1 on the front half, y down) that hold small artwork
# which must never be treated as a droplet: banner, tagline, (R) mark, sparkles
PROTECT = [(0.30, 0.00, 0.70, 0.085), (0.16, 0.095, 0.84, 0.145), (0.79, 0.155, 0.87, 0.212),
           (0.25, 0.385, 0.32, 0.44)]
LOGO_BAND = (0.14, 0.150, 0.90, 0.365)      # MISFITS letters
BODY_BOX = (0.27, 0.60, 0.80, 1.00)         # character torso: keep its purple line art
# rim-light smears beside the logo that touch real artwork: force back to purple
FORCE_PURPLE = [(0.06, 0.10, 0.165, 0.30), (0.13, 0.085, 0.205, 0.15), (0.845, 0.19, 0.93, 0.30)]


def box_mask(shape, boxes):
    h, w = shape[:2]; m = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in boxes:
        m[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = True
    return m


def clean_droplets(flat):
    """The artwork is flat colour. Baked droplets show up as light/dark blobs inside
    the flat purple, so the purple is rebuilt as two flat tones (base + the darker
    drop-shadow tone that hugs the logo and character). Line art, text and the
    character are only lightly de-noised, never redrawn."""
    h, w = flat.shape[:2]
    soft = cv2.bilateralFilter(flat, 9, 28, 5)
    hsv = cv2.cvtColor(soft, cv2.COLOR_BGR2HSV)
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    P = (H > 116) & (H < 152) & (S > 85) & (V > 35)
    prot = box_mask(flat.shape, PROTECT); body = box_mask(flat.shape, [BODY_BOX])
    logo = box_mask(flat.shape, [LOGO_BAND])
    # unsaturated / lilac blobs inside the purple are specular specks -> purple.
    # near the silhouette (rim-light streaks) any size goes; elsewhere only small ones.
    notP = (~P).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(notP, 8)
    greenish = (H > 30) & (H < 95) & (S > 80)
    pale = (S < 120) | ((H > 110) & (H < 160))
    for i in range(1, n):
        area = st[i, cv2.CC_STAT_AREA]; big = max(st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT])
        if area > 60000:
            continue
        m = lab == i
        if prot[m].any() or greenish[m].mean() > 0.3:
            continue
        if logo[m].any() and (S[m].mean() < 38 or area > 6000):
            continue        # real white letter parts
        cx = cen[i][0] / w
        edge = (cx < 0.19 or cx > 0.845) and pale[m].mean() > 0.7
        small = area < 2600 and big < 110 and pale[m].mean() > 0.6 and not body[m].any()
        tiny = area < 500 and not body[m].any()
        if edge or small or tiny:
            P[m] = True
    P |= box_mask(flat.shape, FORCE_PURPLE) & ~greenish
    force = box_mask(flat.shape, FORCE_PURPLE)
    Vm = cv2.medianBlur(V, 11)
    base_v = np.median(V[P])
    dark = P & (Vm < 0.80 * base_v)
    art = cv2.dilate((~P).astype(np.uint8), np.ones((31, 31), np.uint8)).astype(bool)
    n, lab, st, _ = cv2.connectedComponentsWithStats(dark.astype(np.uint8), 8)
    keep = np.zeros_like(dark)
    for i in range(1, n):
        m = lab == i
        if body[m].mean() > 0.8:
            keep[m] = st[i, cv2.CC_STAT_AREA] > 50
        elif st[i, cv2.CC_STAT_AREA] > 260 and art[m].mean() > 0.55 and not prot[m].any() and not force[m].any():
            keep[m] = True
    dark = keep
    base = np.median(soft[P & ~dark & (Vm > 0.9 * base_v)], axis=0)
    dcol = np.median(soft[dark & ~body], axis=0) if (dark & ~body).any() else base * 0.7
    two = np.empty_like(soft, dtype=np.float32); two[:] = base
    dm = cv2.GaussianBlur(dark.astype(np.float32), (0, 0), 1.6)[..., None]
    two = two * (1 - dm) + dcol * dm
    tm = cv2.GaussianBlur(P.astype(np.float32), (0, 0), 1.3)[..., None]
    out = soft.astype(np.float32) * (1 - tm) + two * tm
    # white logo letters: even out the droplet mottling
    white = logo & (S < 70) & (V > 140)
    wm = cv2.GaussianBlur(white.astype(np.float32), (0, 0), 1.2)[..., None] * 0.85
    out = out * (1 - wm) + np.array([236, 236, 238], np.float32) * wm
    out = np.clip(out, 0, 255).astype(np.uint8)
    blur = cv2.GaussianBlur(out, (0, 0), 1.8)
    out = cv2.addWeighted(out, 1.35, blur, -0.35, 0)
    return out, base


def from_reference():
    ref = cv2.imread(A('assets', 'can_reference.png'))
    L, R = edges_for_rows(ref)
    # 1) super-resolve the can crop first, then do one resample only
    x0, x1, y0, y1 = 190, 566, 214, 1140
    crop = ref[y0:y1, x0:x1]
    big, how = superres(crop)
    S = big.shape[0] / crop.shape[0]
    # 2) cylinder un-projection for the front half
    fw, fh = OUT_W // 2, OUT_H
    u = (np.arange(fw) + 0.5) / fw
    v = 1.0 - (np.arange(fh) + 0.5) / fh              # row 0 = label top
    th = (u - 0.5) * np.pi
    TH, VV = np.meshgrid(th, v)
    vrel = 1.0 - 2.0 * VV                              # +1 bottom, -1 top
    yc = Y_BOT_C + (Y_TOP_C - Y_BOT_C) * VV
    Y = yc - SAG * vrel * (1.0 - np.cos(TH))
    yi = np.clip(Y, 0, ref.shape[0] - 1)
    Lr = np.interp(yi, np.arange(ref.shape[0]), L); Rr = np.interp(yi, np.arange(ref.shape[0]), R)
    cx = (Lr + Rr) / 2; rad = (Rr - Lr) / 2
    X = cx + rad * np.sin(TH)
    mapx = ((X - x0) * S).astype(np.float32); mapy = ((Y - y0) * S).astype(np.float32)
    front = cv2.remap(big, mapx, mapy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    cv2.imwrite(A('work', 'label_1_unwrapped.png'), front)

    # 3) flatten the baked lighting, using the purple background as a grey card
    hsv = cv2.cvtColor(front, cv2.COLOR_BGR2HSV).astype(np.float32)
    H, Sat, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    purple = ((H > 125) & (H < 150) & (Sat > 110) & (V > 50) & (V < 215)).astype(np.float32)
    k = 301
    num = cv2.GaussianBlur(V * purple, (k, k), 90); den = cv2.GaussianBlur(purple, (k, k), 90)
    illum = num / np.maximum(den, 1e-3)
    target = np.median(V[purple > 0])
    gain = np.clip(target / np.maximum(illum, 1), 0.75, 1.6)
    gain = np.where(den > 0.02, gain, 1.0)
    gain = cv2.GaussianBlur(gain.astype(np.float32), (k, k), 60)
    flat = np.clip(front.astype(np.float32) * gain[..., None], 0, 255).astype(np.uint8)
    cv2.imwrite(A('work', 'label_2_flatlight.png'), flat)

    clean, base = clean_droplets(flat)
    cv2.imwrite(A('work', 'label_3_clean.png'), clean)

    # 5) plain label purple for the back, and fade the compressed edges into it
    full = np.empty((OUT_H, OUT_W, 3), np.float32); full[:] = base
    deg = np.abs(np.degrees(th))
    a = np.clip((MAX_DEG - deg) / FADE_DEG, 0, 1); a = a * a * (3 - 2 * a)
    xs = OUT_W // 4
    full[:, xs:xs + fw] = clean.astype(np.float32) * a[None, :, None] + base * (1 - a[None, :, None])
    full = np.clip(full, 0, 255).astype(np.uint8)
    cv2.imwrite(A('work', 'label.png'), full)
    info = dict(source='crop of assets/can_reference.png', upscale=how,
                front_coverage_deg=2 * MAX_DEG, base_purple_bgr=[float(c) for c in base],
                base_purple_hex='#%02X%02X%02X' % (int(base[2]), int(base[1]), int(base[0])))
    return info


def from_flat():
    img = cv2.imread(A('assets', 'label_flat.png'))
    img = cv2.resize(img, (OUT_W, OUT_H), interpolation=cv2.INTER_LANCZOS4)
    # put the artwork centre on the can front (u = 0.5)
    cv2.imwrite(A('work', 'label.png'), img)
    return dict(source='assets/label_flat.png', upscale='resize', front_coverage_deg=360)


if __name__ == '__main__':
    os.makedirs(A('work'), exist_ok=True)
    info = from_flat() if os.path.exists(A('assets', 'label_flat.png')) else from_reference()
    json.dump(info, open(A('work', 'label_source.json'), 'w'), indent=1)
    print(info)
    prev = cv2.resize(cv2.imread(A('work', 'label.png')), (1365, 1024), interpolation=cv2.INTER_AREA)
    cv2.imwrite(A('work', 'label_preview.jpg'), prev)
