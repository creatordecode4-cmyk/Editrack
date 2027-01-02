"""Part C, output frames 225-332: freeze at source 3.5 s, Sam's introduction -> renders/part1/####.png. Usage: comp_part_c.py FRAMES (output numbers)"""
import os, sys, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
A0, A1 = 225, 333; W, H = 1080, 1920; BLUE = np.array([0x94, 0x51, 0x1A])/255.                   # shoe blue #1A5194, BGR
T_IN, T_STOP, L_IN = 234, 248, 260                             # title starts, title stops (low hit), line appears
orig = cv2.imread("renders/table/0105.png").astype(np.float32)/255; clean = cv2.imread("frames/c/clean.png").astype(np.float32)/255; sam = np.load("frames/c/sam.npy")
sm_ = np.clip((cv2.GaussianBlur(sam[..., 3], (0, 0), 3.2) - .53)*2.6 + .5, 0, 1); k_ = np.clip((np.arange(H)[:, None] - 775)/50., 0, 1).astype(np.float32); sam[..., 3] = sam[..., 3]*(1 - k_) + sm_*k_      # below the hair: one smooth edge
lin = lambda a: np.where(a <= .04045, a/12.92, ((np.maximum(a, 0) + .055)/1.055)**2.4).astype(np.float32); srgb = lambda a: np.where(a <= .0031308, a*12.92, 1.055*np.maximum(a, 1e-8)**(1/2.4) - .055)
ss = lambda x: (lambda t: t*t*(3 - 2*t))(np.clip(x, 0, 1)); out5 = lambda x: 1 - (1 - np.clip(x, 0, 1))**4
# what stands in front of Sam: the clock
ck = np.zeros((H, W), np.uint8); cv2.fillPoly(ck, [np.int32([(200,1075),(240,1062),(275,1072),(290,1100),(300,1101),(317,1107),(325,1117),(326,1130),(322,1137),(305,1136),(315,1148),(326,1165),(334,1187),(339,1210),(339,1224),(333,1247),(322,1264),(309,1278),(322,1300),(316,1304),(300,1286),(240,1300),(160,1260),(150,1190),(170,1130)])], 255, cv2.LINE_AA); ck = cv2.GaussianBlur(ck.astype(np.float32)/255, (0, 0), 1.6)
# dark, less colour, slightly blurred room
b = lin(cv2.GaussianBlur(clean, (0, 0), 5.0)); g = b @ np.array([.07, .72, .21], np.float32); DARK = (g[..., None]*.68 + b*.32)*np.array([.33, .29, .27], np.float32)
yy, xx = np.mgrid[0:H, 0:W]; DARK *= (1 - .38*np.clip(np.hypot((xx - 540)/820., (yy - 900)/1250.), 0, 1)**2)[..., None].astype(np.float32); DARK = srgb(DARK).astype(np.float32); CLEAN = clean
# outline: a smooth, even line round the silhouette only
hard = cv2.GaussianBlur(sam[..., 3], (0, 0), 2.0); E = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1)); UP = 2
def outline(r): h = cv2.resize(hard, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC); d = cv2.dilate((h > .45).astype(np.uint8)*255, E(int(r*UP))); return cv2.GaussianBlur(cv2.resize(d, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)/255, (0, 0), .8)
LINE = outline(5); LINE[1236:, :336] = 0                          # no stray bit of line at the clock's foot
def text(t, path, px, track=0, pad=40):
    f = ImageFont.truetype(path, px); w = int(sum(f.getlength(c) + track for c in t)) + 2*pad; im = Image.new("L", (w, int(px*1.5)), 0); d = ImageDraw.Draw(im); x = pad
    for c in t: d.text((x, int(px*1.18)), c, font=f, fill=255, anchor="ls"); x += f.getlength(c) + track
    a = np.array(im); r = np.where(a.any(1))[0]; q = np.where(a.any(0))[0]; return a[r[0]:r[-1]+1, q[0]:q[-1]+1].astype(np.float32)/255
TITLE = text("SAM", "assets/fonts/Anton-Regular.ttf", 800, 8); k_ = 940/TITLE.shape[1]; TITLE = cv2.resize(TITLE, (940, int(TITLE.shape[0]*k_)), interpolation=cv2.INTER_AREA)
SUB = text("Professionally late.", "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", 96, -1)
# --- hand-drawn animation: everything sketched is redrawn every 3 frames ("boil")
LET = []; f_ = ImageFont.truetype("assets/fonts/Anton-Regular.ttf", 800); tot = sum(f_.getlength(c) + 8 for c in "SAM"); x_ = 0
for i, c in enumerate("SAM"):                                  # each letter on its own, in the same place as in TITLE
    n_ = np.zeros_like(TITLE); cc = cv2.connectedComponents((TITLE > .02).astype(np.uint8))[1]; ids = sorted(range(1, cc.max() + 1), key=lambda j: np.where(cc == j)[1].mean()); assert len(ids) == 3; LET.append(TITLE*(cc == ids[i]))
L_T = [(240, 248), (237, 246), (234, 244)]                     # S, A, M: start and landing frame; M leads because they come from the left
yy0, xx0 = np.mgrid[0:H, 0:W].astype(np.float32); ANG = (np.degrees(np.arctan2(yy0 - 1010, xx0 - 540)) - 150) % 360          # clockwise from the clock
def wob(im, n, amp, sig=26):
    r = np.random.default_rng(77 + n//3); d = [cv2.resize(cv2.GaussianBlur(r.standard_normal((H//8, W//8)).astype(np.float32), (0, 0), sig/8), (W, H), interpolation=cv2.INTER_CUBIC) for _ in (0, 1)]
    return cv2.remap(im, xx0 + d[0]/d[0].std()*amp, yy0 + d[1]/d[1].std()*amp, cv2.INTER_LINEAR)
solid = cv2.morphologyEx((hard > .45).astype(np.uint8), cv2.MORPH_CLOSE, E(60)); d_ = cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5); LOOSE = np.clip(2.2 - np.abs(d_ - 21), 0, 1).astype(np.float32)*np.clip(np.sin(np.radians(ANG*3 + 40))*6 + 2.5, 0, 1).astype(np.float32); LOOSE[1180:, :420] = 0; LOOSE = cv2.GaussianBlur(LOOSE, (0, 0), .7)*np.clip((yy0 - 900)/50, 0, 1)   # not over the title
def ticks(n):
    """short pencil strokes that burst out when the title lands"""
    im = np.zeros((H, W), np.float32); r = np.random.default_rng(9 + n//3); q = out5((n - 248)/7.)
    for (x, y), a, l in [((884, 985), -38, 74), ((906, 1040), -12, 92), ((902, 1105), 14, 70), ((262, 985), 214, 66), ((246, 1040), 190, 80)]:
        a = np.radians(a + r.uniform(-3, 3)); s, e = 10 + 16*q, 10 + 16*q + l*q; x += r.uniform(-2, 2); y += r.uniform(-2, 2); c_, s_ = np.cos(a), np.sin(a)
        for k in np.linspace(0, 1, 40): p = s + (e - s)*k; cv2.circle(im, (int((x + c_*p)*16), int((y + s_*p)*16)), int((1.6 + 2.6*np.sin(np.pi*min(k*.8 + .15, 1)))*16), 1., -1, cv2.LINE_AA, 4)
    return np.clip(im, 0, 1)*min(max(q - .2, 0)*4, 1)
CH = []                                                        # "Professionally late." letter by letter
n_ = cv2.connectedComponentsWithStats((SUB.max(0) > .02).astype(np.uint8)[None], connectivity=4); cols = sorted((n_[2][j][0], n_[2][j][0] + n_[2][j][2]) for j in range(1, n_[0]))
def sub(n, x, y):
    im = np.zeros((H, W), np.float32)
    for j, (a, b) in enumerate(cols):
        q = np.clip((n - L_IN - j*.55)/8., 0, 1)
        if q > 0: im = np.maximum(im, put(SUB[:, a:b], x + a, y + 46*(1 - (1 + 2.2*(q-1)**3 + 1.2*(q-1)**2)))*min(q*2.5, 1))
    return im
def put(shape, x, y): m = np.zeros((H, W), np.float32); return cv2.warpAffine(shape, np.float32([[1, 0, x], [0, 1, y]]), (W, H), flags=cv2.INTER_LINEAR)
def aff(im, s, ax, ay, border=cv2.BORDER_CONSTANT): return cv2.warpAffine(im, np.float32([[s, 0, ax*(1-s)], [0, s, ay*(1-s)]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=border)
TX, TY = 70, 345
def frame(n):
    if n == A1 - 1 or n == A0: return np.uint8(orig*255 + .5)
    u = (n - A0)/(A1 - 9. - A0); back = ss((n - (A1 - 9))/8.); p = ss((n - A0)/9.)*(1 - back)                     # p: how far we are from the untouched frame
    sB, sS = 1 - .045*min(u, 1)*(1 - back), 1 + .06*min(u, 1)*(1 - back)
    room = aff(CLEAN*(1 - p) + DARK*p, sB, 539.5, 959.5, cv2.BORDER_REFLECT_101)
    o = room.copy(); w = (1 - back)
    # title, behind Sam: slides in from the left with its own motion blur
    if n >= T_IN:
        m = np.zeros((H, W), np.float32)
        for L_, (a, b_) in zip(LET, L_T):
            pos = lambda f: TX - 1120*(1 - out5((f - a)/(b_ - a))) + 16*np.exp(-max(f - b_ + 1, 0)/2.2)*(f > b_ - 1)*np.sin((f - b_ + 1)*1.25); v = abs(pos(n + .25) - pos(n - .25))
            if n > a: big = cv2.copyMakeBorder(L_, 0, 0, 200, 200, cv2.BORDER_CONSTANT); m = np.maximum(m, put(cv2.blur(big, (int(v) | 1, 1)) if v > 2 else big, pos(n) - 200, TY))
        sh = cv2.GaussianBlur(np.roll(m, (16, 8), (0, 1)), (0, 0), 22)*.45*w; o *= 1 - sh[..., None]; m = (m*w)[..., None]; shade = (1 - .10*np.clip((yy - TY)/float(TITLE.shape[0]), 0, 1))[..., None]; o = o*(1 - m) + m*np.array([.90, .945, .965])*shade
    # Sam, his outline and a soft shadow that lifts him off the title
    S = aff(np.dstack([sam[..., :3]*sam[..., 3:], sam[..., 3]]), sS, 500, 1240); dr = np.clip((ss((n - A0 - 3)/14.)*400 - ANG)/18., 0, 1).astype(np.float32); d2 = np.clip((ss((n - T_IN)/16.)*400 - ANG)/18., 0, 1).astype(np.float32); L = aff(np.maximum(wob(LINE*dr, n, .9), wob(LOOSE*d2, n, 2.6)*.8), sS, 500, 1240)*w; S = np.clip(S, 0, 1)
    sh = cv2.GaussianBlur(np.roll(S[..., 3], (10, 10), (0, 1)), (0, 0), 18)*.5*p; o *= 1 - (sh*(1 - S[..., 3]))[..., None]
    o = o*(1 - L[..., None]) + L[..., None]*.985; o = o*(1 - S[..., 3:]) + S[..., :3]*(1 + .04*p)
    c = aff(ck, sB, 539.5, 959.5)[..., None]; o = o*(1 - c) + room*c                                            # the clock stays in front of his arm
    if n >= T_STOP: k = (wob(ticks(n), n, .8)*w)[..., None]; o = o*(1 - k) + k*.985
    # line of text in front, lower third, with the single blue accent line
    if n >= L_IN - 4:
        q = out5((n - L_IN)/12.); al = ss((n - L_IN)/7.)*w; y = 1418 + 40*(1 - q); x = (W - SUB.shape[1])/2; gr = np.exp(-((yy - 1485)/150.)**2)*.42*al; o *= 1 - gr[..., None].astype(np.float32)
        m = sub(n, x, 1418); o *= 1 - (cv2.GaussianBlur(np.roll(m, 5, 0), (0, 0), 9)*.6*al)[..., None]; m = (m*w)[..., None]; o = o*(1 - m) + m*.985
        r = out5((n - L_IN - 9)/14.); bw = int(SUB.shape[1]*r)
        if bw > 2: bar = np.zeros((H, W), np.float32); cv2.rectangle(bar, (int(x)*8, 1540*8), ((int(x) + bw)*8, 1552*8), 1., -1, cv2.LINE_AA, 3); bar = (np.clip(bar, 0, 1)*w)[..., None]; o = o*(1 - bar) + bar*BLUE
    h = n - T_STOP                                             # the landing shakes the picture for 7 frames
    if 0 <= h < 7: a = 7*(1 - h/7.)**1.6; z = 1.012 + .010*(1 - h/7.); z = 1 + (z - 1)*(1 - h/7.); o = cv2.warpAffine(o.astype(np.float32), np.float32([[z, 0, 539.5*(1-z) + a*.5*[1, -1][h % 2]], [0, z, 959.5*(1-z) + a*[1, -1, .6, -.6, .3, -.3, 0][h]]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    mixq = min({1: .3, 2: .7}.get(n - A0, 1), {1: .5, 2: .85}.get(A1 - 1 - n, 1))         # soft hand-over from and to the untouched frame
    if mixq < 1: o = o*mixq + orig*(1 - mixq)
    g_ = np.random.default_rng(5000 + n).standard_normal((H, W, 1)).astype(np.float32); g_ = cv2.GaussianBlur(g_, (0, 0), .95)[..., None]; o = o*255 + g_*(1.1*p/g_.std())
    return np.uint8(np.clip(o + .5, 0, 255))
if __name__ == "__main__":
    os.makedirs("renders/part1", exist_ok=True)
    for n in [j for a in sys.argv[1:] for j in (range(*map(int, a.split(":"))) if ":" in a else [int(a)])]: cv2.imwrite(f"renders/part1/{n:04d}.png", frame(n))
