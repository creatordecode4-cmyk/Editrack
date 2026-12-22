"""Cut the real label artwork into pop-up layers (RGBA). Only masks are made; pixels are the label's own.
Small areas that were hidden behind a front layer are filled by inpainting so no hole shows."""
import cv2, numpy as np, sys, os
T = sys.argv[1]; F = cv2.imread(T+"/label_flat.png"); H0, W0 = F.shape[:2]
k = 1210/W0; a = cv2.resize(F, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); h, w = a.shape[:2]
def poly(p): m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.int32(p)-[0, 7]], 255); return m
def cut(p, band=11):
    m = poly(p); e = np.ones((band, band), np.uint8); g = np.full((h, w), cv2.GC_BGD, np.uint8)
    g[cv2.dilate(m, e) > 0] = cv2.GC_PR_BGD; g[m > 0] = cv2.GC_PR_FGD; g[cv2.erode(m, e, iterations=2) > 0] = cv2.GC_FGD
    cv2.grabCut(a, g, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    r = np.where((g == 1) | (g == 3), 255, 0).astype(np.uint8); r = cv2.morphologyEx(r, cv2.MORPH_OPEN, np.ones((3, 3)))
    n, l, s, _ = cv2.connectedComponentsWithStats(r); return np.where(l == 1+np.argmax(s[1:, 4]), 255, 0).astype(np.uint8)
panel = poly([(181,772),(1037,772),(1037,785),(1052,803),(1078,808),(1078,1112),(1054,1122),(1045,1148),(175,1148),(166,1125),(140,1112),(140,808),(166,800)])
woman = cut([(663,432),(692,400),(703,330),(712,280),(735,235),(770,212),(810,206),(850,215),(880,250),(890,300),(893,350),(905,390),(925,425),(945,460),(965,520),(985,560),(1000,580),(1025,620),(1043,655),(1040,690),(1030,712),(1028,772),(634,772),(640,730),(660,690),(690,625),(672,612),(650,590),(635,550),(628,500),(630,465),(645,440)])
tiger = cut([(268,632),(285,590),(292,565),(330,540),(345,512),(362,532),(420,525),(510,505),(570,512),(635,530),(680,600),(690,640),(640,722),(560,730),(520,750),(505,772),(400,772),(402,755),(425,700),(432,660),(380,650),(340,662),(310,672),(290,650)])
tiger[woman > 0] = 0
veg = poly([(128,631),(244,631),(244,748),(128,748)])
sun = np.zeros((h, w), np.uint8); cv2.circle(sun, (384, 358), 60, 255, -1)
b, g, r = [a[..., i].astype(int) for i in range(3)]; hsv = cv2.cvtColor(a, cv2.COLOR_BGR2HSV); hue = hsv[..., 0]
yy = np.arange(h)[:, None]; xx = np.arange(w)[None]
bees = np.zeros((h, w), np.uint8)
for x0, y0, x1, y1 in ((130,335,190,407), (273,418,348,492), (998,512,1076,581)):
    s = np.zeros((h, w), bool); s[y0-7:y1-7, x0:x1] = True
    m = (s & ((r-b > 18) | (hsv[..., 2] < 60) | ((x0 > 900) & (hsv[..., 2] > 195) & (hsv[..., 1] < 50) & (yy < 545) & (xx < 1066))) & ~((g > r+10))).astype(np.uint8)*255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7))); n, l, st, _ = cv2.connectedComponentsWithStats(m)
    for i in range(1, n):
        if st[i, 4] > 60: bees[l == i] = 255
art = (xx > 87) & (xx < 1124)
purple = (hue > 128) & (hue < 160) & (hsv[..., 1] > 60)
rest = art & (yy > 196) & (yy < 806) & ~(panel > 0) & ~(woman > 0) & ~(tiger > 0) & ~(sun > 0) & ~(bees > 0) & ~(veg > 0)
isgreen = (g > r+12) & (g > b+12)
mount = (rest & ~purple & ~isgreen & (yy < 560) & (b > g-6) & (b > r+4)).astype(np.uint8)*255
mount[(yy+0*xx > 196) & ((xx-384)**2+(yy-358)**2 < 118**2) & (xx > 330) & (hsv[..., 1] < 130) & (yy < 440)] = 0
mount[((xx-384)**2+(yy-358)**2 < 101**2) & (yy < 440) & ~((r < 90) & (b > 100))] = 0
mount = cv2.morphologyEx(mount, cv2.MORPH_OPEN, np.ones((3, 3)))
fol = (rest & ~purple & ~(mount > 0) & (isgreen | (yy > 520))).astype(np.uint8)*255
fol = cv2.morphologyEx(fol, cv2.MORPH_OPEN, np.ones((3, 3)))
fol[(yy+0*xx >= 772) & (yy+0*xx < 868) & (((xx > 88) & (xx < 146)) | ((xx > 1072) & (xx < 1122))) & isgreen & (g > 70)] = 255
bd = cv2.dilate(bees, np.ones((13, 13))); clean = cv2.inpaint(a, bd, 7, cv2.INPAINT_TELEA)      # what is behind the bees: neighbouring art
left = (xx < 215) & (bd > 0); mount[left] = 255; a_nobee = np.where(left[..., None], clean, a)
def extend(m, front, r=34):              # continue a layer a little way under the layer in front
    f = cv2.dilate(m, cv2.getStructuringElement(2, (2*r+1,)*2)) & front; return m | f
def fill(m_keep, pick, a=a_nobee):                  # hidden parts get the layer's own flat main colour
    c = np.median(a[(m_keep > 0) & pick].reshape(-1, 3), 0); k = cv2.erode(m_keep, np.ones((3, 3)))
    ww = cv2.GaussianBlur(k, (0, 0), .8)[..., None]/255.; return (a*ww + c*(1-ww)).astype(np.uint8)
def save(n, m, col=None, soft=1.1):
    c = F if col is None else np.where(cv2.resize(cv2.erode(m[1] & ~bd, np.ones((3, 3))), (W0, H0))[..., None] > 250, F, cv2.resize(col, (W0, H0), interpolation=cv2.INTER_CUBIC))
    mm = m if col is None else m[0]
    al = cv2.GaussianBlur(cv2.resize(cv2.erode(mm, np.ones((2, 2))), (W0, H0), interpolation=cv2.INTER_CUBIC), (0, 0), soft*2.5)
    al = np.clip((al.astype(np.float32)-90)*255/75, 0, 255).astype(np.uint8)
    # bleed layer colour outward so the cut edge has no foreign fringe
    core = cv2.erode(mm, np.ones((5, 5))); lo = cv2.resize(c, (w, h), interpolation=cv2.INTER_AREA)
    rim = cv2.dilate(mm, np.ones((9, 9))) & ~core
    bl = cv2.resize(cv2.inpaint(lo, rim, 4, cv2.INPAINT_TELEA), (W0, H0), interpolation=cv2.INTER_CUBIC)
    ew = cv2.GaussianBlur(cv2.resize(core, (W0, H0)), (0, 0), 3)[..., None]/255.
    c = (c*ew + bl*(1-ew)).astype(np.uint8)
    c[cv2.dilate(al, np.ones((31, 31))) == 0] = 0        # keeps files small
    cv2.imwrite(f"{T}/layer_{n}.png", np.dstack([c, al]))
front = woman | tiger | veg | panel | bees
save("7_panel", panel); save("6_bees", bees, soft=.7); save("5_woman", woman | (woman & panel)); save("4_tiger", (extend(tiger, woman), tiger), fill(tiger, (r > 180) & (g > 90) & (b < 60)))
save("3_foliage", (extend(fol, front), fol), fill(fol, isgreen & (r < 60))); save("2_mountains", (extend(mount, front | fol), mount), fill(mount, (r < 80) & (b > 120))); save("1_sun", sun); save("8_veg", veg)
base = a.copy(); hole = cv2.dilate(front | fol | mount | sun, np.ones((9, 9)))
P0 = np.median(a[120:160, 300:700].reshape(-1, 3), 0); G0 = np.median(a[880:1000, 95:130].reshape(-1, 3), 0)
glow = np.exp(-((xx-384)**2+(yy-358)**2)/(2*62.**2))[..., None]*.55
top = P0*(1-glow)+np.array([190, 215, 235])*glow
sky = art & (yy > 196) & (yy < 822)
base = np.where(sky[..., None], top, base); base = np.where((art & (yy >= 822) & (yy < 1144))[..., None], G0, base).astype(np.uint8)
hole = np.where(art & (yy > 196) & (yy < 1144), 255, 0).astype(np.uint8)
B = cv2.resize(base, (W0, H0), interpolation=cv2.INTER_CUBIC); keep = cv2.erode(np.where((hole > 0) | (panel > 0), 0, 255).astype(np.uint8), np.ones((5, 5)))
kw = cv2.GaussianBlur(cv2.resize(keep, (W0, H0)), (0, 0), 2)[..., None]/255.
cv2.imwrite(T+"/layer_0_base.png", (F*kw+B*(1-kw)).astype(np.uint8))
