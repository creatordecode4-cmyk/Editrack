"""Draws the graphics atlas (signs, whiteboard, labels, wafer), palette, floor and ceiling textures. Text facts on the board come from india-minerals-and-chip-labs.md"""
import numpy as np, math, random, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F = '/usr/share/fonts/opentype/inter/'
def fnt(s, w='SemiBold'): return ImageFont.truetype(f'{F}Inter-{w}.otf', s)
def make(out, PAL, GF):
    S = 2048; im = Image.new('RGB', (S, S), (240, 240, 238)); d = ImageDraw.Draw(im); cur = {}
    def rect(n, x, y, w, h, bg=(255, 255, 255)): d.rectangle((x, y, x + w - 1, y + h - 1), fill=bg); GF[n] = ((x + 1.5) / S, 1 - (y + h - 1.5) / S, (x + w - 1.5) / S, 1 - (y + 1.5) / S); return x, y
    def T(x, y, s, size, c=(20, 22, 26), w='SemiBold', a='la'): d.text((x, y), s, font=fnt(size, w), fill=c, anchor=a)
    # whiteboard 1400x700
    x, y = rect('board', 0, 0, 1400, 700, (246, 248, 248)); random.seed(4)
    for _ in range(26):
        a, b = random.randint(0, 1200), random.randint(0, 640); d.line((a, b, a + random.randint(60, 200), b + random.randint(-14, 14)), fill=(236, 239, 240), width=random.randint(10, 26))
    bl, rd, gr, bk = (28, 62, 150), (190, 36, 36), (24, 122, 66), (32, 34, 40); I = 'MediumItalic'
    T(40, 28, 'MISSION: India me Nvidia-class AI chip?', 50, bk, 'BoldItalic'); d.line((40, 92, 1010, 88), fill=rd, width=5)
    st = [('Quartz', 'hai', gr), ('MG-Si', '98-99%', gr), ('Poly-Si', '11N ?', rd), ('Wafer', '300 mm ?', rd), ('Litho', '180 nm', bl), ('Package', 'OSAT', gr)]
    for i, (a, b, c) in enumerate(st):
        X = 46 + i * 224; d.rounded_rectangle((X, 128, X + 176, 226), 16, outline=bk, width=4); T(X + 88, 160, a, 34, bk, I, 'mm'); T(X + 88, 200, b, 27, c, I, 'mm')
        if i < 5: d.line((X + 182, 178, X + 216, 178), fill=bk, width=4); d.polygon([(X + 220, 178), (X + 206, 169), (X + 206, 187)], fill=bk)
    T(46, 268, 'H100 = 80 billion transistors, TSMC 4N', 33, bl, I); T(46, 316, 'SCL Mohali = 180 nm, 8-inch', 33, bk, I); T(46, 364, 'Dholera = 28-110 nm, 2028 (target)', 33, bk, I); T(46, 424, 'EUV sirf ASML banata hai !!', 36, rd, 'BoldItalic')
    T(46, 500, 'Aaj:', 34, bk, 'BoldItalic')
    for i, a in enumerate(('wafer ki SEM image', 'oxide thickness (ellipsometer)', 'furnace run #14')): d.rectangle((130, 506 + i * 52, 156, 532 + i * 52), outline=bk, width=4); T(176, 500 + i * 52, a, 32, bk, I)
    d.line((132, 516, 142, 530), fill=gr, width=6); d.line((142, 530, 166, 498), fill=gr, width=6)
    ox, oy = 900, 640; d.line((ox, oy, ox, 300), fill=bk, width=4); d.line((ox, oy, 1350, oy), fill=bk, width=4); T(ox + 8, 270, 'yield', 28, bk, I); T(1350, 652, 'die area', 28, bk, I, 'ra')
    p = [(ox + 10 + t * 4.2, oy - 300 * math.exp(-t / 34) + random.uniform(-2, 2)) for t in range(0, 101, 3)]; d.line(p, fill=rd, width=6, joint='curve'); T(1130, 380, 'Y = e^(-A.D)', 34, rd, 'BoldItalic')
    # poster + signs in the right column
    x, y = rect('poster', 1408, 0, 460, 644, (18, 52, 78)); T(x + 30, y + 30, 'Crystal purity', 44, (255, 255, 255), 'Bold'); T(x + 30, y + 92, 'kitne "9" chahiye?', 28, (180, 214, 226), 'Medium')
    for i, (a, b) in enumerate((('Solar', '6N - 9N'), ('Chip', '9N - 11N'))): T(x + 30, y + 470 + i * 70, a, 34, (180, 214, 226)); T(x + 430, y + 470 + i * 70, b, 40, (255, 214, 120), 'Bold', 'ra')
    for i in range(5):
        for j in range(5):
            cx, cy = x + 90 + i * 70, y + 180 + j * 62
            if i < 4: d.line((cx, cy, cx + 70, cy), fill=(120, 170, 190), width=5)
            if j < 4: d.line((cx, cy, cx, cy + 62), fill=(120, 170, 190), width=5)
    for i in range(5):
        for j in range(5): cx, cy = x + 90 + i * 70, y + 180 + j * 62; k = (i, j) == (2, 2); d.ellipse((cx - 17, cy - 17, cx + 17, cy + 17), fill=(240, 120, 60) if k else (214, 230, 236))
    x, y = rect('notice', 0, 708, 1000, 634, (150, 116, 82))
    for (a, b, w, h, c, t, s) in ((30, 30, 280, 360, (250, 250, 246), 'Lab rules', ('Apron + goggles', 'Khana mana hai', 'HF: 2 log saath', 'Log book bharo', 'Hood sash niche')), (340, 24, 300, 210, (255, 243, 178), 'SEM booking', ('10:00  free', '11:00  wafer A3', '14:00  service')), (340, 260, 300, 340, (232, 243, 250), 'Emergency', ('Fire  101', 'Ambulance  108', 'Eye wash: sink', 'Gas alarm: bahar')), (670, 40, 290, 380, (250, 250, 246), 'Shift chart', ('Mon  A', 'Tue  B', 'Wed  A', 'Thu  C', 'Fri  B')), (40, 420, 260, 180, (255, 214, 214), 'Lost: tweezers', ('ESD wali, neeli',))):
        d.rectangle((x + a + 6, y + b + 8, x + a + w + 6, y + b + h + 8), fill=(120, 90, 62)); d.rectangle((x + a, y + b, x + a + w, y + b + h), fill=c); T(x + a + 18, y + b + 20, t, 30, w='Bold'); d.ellipse((x + a + w / 2 - 9, y + b - 6, x + a + w / 2 + 9, y + b + 12), fill=(196, 40, 40))
        for i, q in enumerate(s): T(x + a + 18, y + b + 74 + i * 44, q, 25, (60, 62, 70), 'Regular')
    x, y = rect('wafer', 1008, 708, 512, 512, (96, 102, 118)); cxy = 256
    for i in range(16):
        for j in range(16):
            a, b = 8 + i * 31, 8 + j * 31
            if max((a + u - 256) ** 2 + (b + v - 256) ** 2 for u in (0, 29) for v in (0, 29)) < 244 ** 2:
                h = (i * .05 + j * .035); c = tuple(int(110 + 62 * math.sin(6.28 * (h + q))) for q in (0, .33, .66)); d.rectangle((x + a, y + b, x + a + 28, y + b + 28), fill=c); d.rectangle((x + a + 4, y + b + 4, x + a + 13, y + b + 24), fill=tuple(int(q * .72) for q in c)); d.rectangle((x + a + 16, y + b + 4, x + a + 25, y + b + 12), fill=tuple(min(255, int(q * 1.25)) for q in c))
    def sign(n, x, y, w, h, bg, l, tc=(255, 255, 255), al='mm'):
        rect(n, x, y, w, h, bg)
        for i, (t, s) in enumerate(l): T(x + w / 2, y + h * (i + .5 + .15 * 0) / len(l), t, s, tc, 'Bold', 'mm')
    sign('banner', 0, 1350, 1300, 160, (22, 70, 110), [('MATERIALS & DEVICE RESEARCH LAB', 62)]); sign('exit', 1308, 1230, 210, 146, (14, 120, 62), [('EXIT', 58), ('bahar', 40)])
    sign('warn', 1528, 660, 300, 400, (244, 200, 30), [('!', 170), ('HOT', 62), ('1100 °C', 54)], (20, 20, 20)); sign('ppe', 1528, 1068, 300, 412, (24, 84, 160), [('GOGGLES', 50), ('GLOVES', 50), ('APRON', 50), ('zaroori', 40)])
    sign('doorsign', 1308, 1384, 210, 27, (14, 120, 62), [('LAB', 22)]); sign('semlabel', 0, 1520, 440, 140, (246, 246, 244), [('FE-SEM', 82)], (28, 60, 110)); sign('hood', 448, 1520, 700, 100, (252, 252, 250), [('FUME HOOD 2   sash niche rakho', 40)], (180, 30, 30))
    for i, (a, c, tc) in enumerate((('N2', (236, 236, 230), (20, 20, 20)), ('Ar', (90, 130, 190), (255, 255, 255)), ('O2', (240, 240, 240), (20, 20, 20)), ('H2', (190, 36, 36), (255, 255, 255)))): sign(f'gas{i}', 1156 + i * 108, 1520, 100, 140, c, [(a, 50), ('5N', 28)], tc)
    for i, a in enumerate(('TUBE 1  dry oxide', 'TUBE 2  wet oxide', 'TUBE 3  anneal')): sign(f'tube{i}', 0 + i * 470, 1668, 462, 52, (250, 250, 248), [(a, 32)], (30, 32, 38))
    sign('label', 1600, 1520, 200, 120, (250, 250, 246), [('A-17', 34), ('12/26', 26)], (30, 32, 38))
    for n, X, Y, w, h in (('gauge', 1836, 660, 200, 200), ('meter', 1836, 870, 200, 120)):
        rect(n, X, Y, w, h, (248, 248, 242)); cx, cy, r = X + w / 2, Y + h * (.5 if n == 'gauge' else .95), w * .42
        for q in range(0, 11): a = math.radians(215 - q * 25) if n == 'gauge' else math.radians(160 - q * 14); d.line((cx + math.cos(a) * r * .8, cy - math.sin(a) * r * .8, cx + math.cos(a) * r, cy - math.sin(a) * r), fill=(20, 20, 20), width=5 if q % 5 == 0 else 3)
        a = math.radians(110); d.line((cx, cy, cx + math.cos(a) * r * .8, cy - math.sin(a) * r * .8), fill=(200, 30, 30), width=6); d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=(20, 20, 20))
    im.save(out + 'gfx.png')
    for i in range(6): c, r = i % 3, i // 3; GF[f'scr{i}'] = ((c + .004) / 3, 1 - (r + .996) / 2, (c + .996) / 3, 1 - (r + .004) / 2)
    # palette
    a = np.zeros((32, 32, 3), np.uint8); o = np.zeros((32, 32, 3), np.uint8)
    for i, (c, r, m) in enumerate(PAL.values()): y, x = i // 8, i % 8; a[y * 4:y * 4 + 4, x * 4:x * 4 + 4] = c; o[y * 4:y * 4 + 4, x * 4:x * 4 + 4] = (255, int(r * 255), int(m * 255))
    Image.fromarray(a).save(out + 'pal.png'); Image.fromarray(o).save(out + 'pal_orm.png')
    # ESD vinyl floor, 2 m tile: chips, 1 m welded sheets, scuffs
    rng = np.random.default_rng(5); N = 1024; img = Image.new('RGB', (N, N), (176, 182, 184)); dd = ImageDraw.Draw(img)
    for _ in range(26000):
        x, y = rng.integers(0, N, 2); r = rng.choice([1, 1, 2, 2, 3]); g = int(rng.choice([150, 162, 190, 200, 206, 120], p=[.2, .25, .25, .15, .1, .05])); c = (g, g + 4, g + 5)
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                if -4 < x + ox < N + 4 and -4 < y + oy < N + 4: dd.ellipse((x + ox - r, y + oy - r * .7, x + ox + r, y + oy + r * .7), fill=c)
    img = img.filter(ImageFilter.GaussianBlur(.5)); dd = ImageDraw.Draw(img)
    for q in (0, 512): dd.line((q, 0, q, N), fill=(140, 147, 150), width=2); dd.line((0, q, N, q), fill=(140, 147, 150), width=2)
    def noise(s, seed):
        z = np.random.default_rng(seed).random((s, s)); z = np.tile(z, (3, 3)); q = Image.fromarray((z * 255).astype(np.uint8)).resize((N * 3, N * 3), Image.BICUBIC); return np.asarray(q)[N:2 * N, N:2 * N] / 255.
    n = noise(6, 1) * .5 + noise(18, 2) * .3 + noise(60, 3) * .2; f = np.asarray(img).astype(float) * (0.95 + .09 * n)[..., None]; img = Image.fromarray(f.clip(0, 255).astype(np.uint8)); img.save(out + 'floor.png')
    sc = Image.new('L', (N, N), 0); ds = ImageDraw.Draw(sc)
    for _ in range(140): x, y = rng.integers(0, N, 2); a = rng.random() * 6.28; l = rng.integers(20, 130); ds.line((x, y, x + math.cos(a) * l, y + math.sin(a) * l), fill=int(rng.integers(40, 130)), width=int(rng.integers(1, 4)))
    sc = np.asarray(sc.filter(ImageFilter.GaussianBlur(1.2))) / 255.; ro = np.clip(.23 + .16 * (n - .5) + .25 * sc, .08, 1); seam = np.zeros((N, N)); seam[:, :2] = seam[:2] = seam[512:514] = seam[:, 512:514] = 1; ro = np.maximum(ro, seam * .6)
    Image.fromarray(np.stack([np.full((N, N), 255.), ro * 255, np.zeros((N, N))], -1).astype(np.uint8)).save(out + 'floor_orm.png')
    c = Image.new('RGB', (512, 512), (232, 232, 228)); dc = ImageDraw.Draw(c); r2 = np.random.default_rng(8)
    for _ in range(1500): x, y = r2.integers(0, 512, 2); dc.point((x, y), fill=(196, 196, 192))
    for q in (0, 256): dc.rectangle((q - 5, 0, q + 5, 512), fill=(214, 215, 214)); dc.rectangle((0, q - 5, 512, q + 5), fill=(214, 215, 214)); dc.line((q + 6, 0, q + 6, 512), fill=(150, 150, 150)); dc.line((0, q + 6, 512, q + 6), fill=(150, 150, 150))
    dc.rectangle((507, 0, 512, 512), fill=(214, 215, 214)); dc.rectangle((0, 507, 512, 512), fill=(214, 215, 214)); c.save(out + 'ceil.png')
