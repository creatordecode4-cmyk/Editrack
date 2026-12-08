"""MAC Energy — 4K can label generator (Pillow + numpy).

Outputs (MAC/assets/label/):
  label_color.png   sRGB base colour (what is printed)
  label_metal.png   metallic mask (white = bare aluminium shows through: chrome-white text, ring)
  label_rough.png   roughness map (graphite soft-touch 0.6, orange ink 0.35, bare alu 0.22)
  label_cone.png    Mach-cone line mask (used later as emission mask for the shot-4 light streak)
  label_flat_preview.png  annotated flat preview for review

Label space: the printed band of the can, unwrapped.
  x: 0..W = 0..360 deg around the can (x = W/2 is the FRONT, facing camera)
  y: 0..H = top..bottom of the printed band (z = 127 mm .. 10.5 mm on the can)
Real size: 166.5 mm (circumference of a 53 mm can) x 116.5 mm. The base taper stays bare aluminium.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "assets", "fonts")
OUT = os.path.join(ROOT, "assets", "label")
os.makedirs(OUT, exist_ok=True)

CIRC_MM, BAND_MM = math.pi * 53.0, 116.5     # print stops where the wall turns (z 10.5..127 mm)
W = 4096
H = round(W * BAND_MM / CIRC_MM)          # 2866
PX = W / CIRC_MM                           # ~24.6 px per mm
rng = np.random.default_rng(1)
import sys
BODY = sys.argv[sys.argv.index("--body") + 1] if "--body" in sys.argv else "graphite"
assert BODY in ("graphite", "silver", "pearl"), BODY
SUF = "" if BODY == "graphite" else "_" + BODY

GRAPHITE = np.array([0x15, 0x16, 0x1A], float)
VOLT = np.array([0xFF, 0x5A, 0x1F], float)
AMBER = np.array([0xFF, 0xB0, 0x20], float)
ALU = np.array([0xD6, 0xD8, 0xDB], float)     # bare aluminium tint (metallic)
WHITE_INK = np.array([0xE8, 0xE6, 0xE1], float)

MICHROMA = os.path.join(FONTS, "Michroma-Regular.ttf")
ORBITRON = os.path.join(FONTS, "Orbitron-VF.ttf")
INTER_SB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
INTER_MD = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"


def mm(v):
    return int(round(v * PX))


def text_mask(txt, font_path, size, tracking=0.0, weight=None):
    """Render text to an L mask, tight-cropped. tracking in em. weight for variable fonts."""
    f = ImageFont.truetype(font_path, size)
    if weight:
        f.set_variation_by_axes([weight])
    widths = [f.getlength(c) for c in txt]
    total = sum(widths) + tracking * size * (len(txt) - 1)
    asc, desc = f.getmetrics()
    im = Image.new("L", (int(total + size), asc + desc + size // 2), 0)
    d = ImageDraw.Draw(im)
    x = size * 0.25
    for c, w in zip(txt, widths):
        d.text((x, size * 0.1), c, font=f, fill=255)
        x += w + tracking * size
    return im.crop(im.getbbox())


def shear(im, deg):
    """Italic shear (positive = lean right)."""
    k = math.tan(math.radians(deg))
    w, h = im.size
    nw = int(w + abs(k) * h)
    return im.transform((nw, h), Image.AFFINE, (1, k, -k * h if k > 0 else 0, 0, 1, 0),
                        resample=Image.BICUBIC)


def paste_mask(canvas, m, cx, cy):
    """Paste mask m centred at (cx, cy) into float canvas (max-combine)."""
    a = np.asarray(m, float) / 255.0
    h, w = a.shape
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    cols = (np.arange(w) + x0) % canvas.shape[1]          # wraps round the cylinder seam
    canvas[y0:y0 + h, cols] = np.maximum(canvas[y0:y0 + h, cols], a)


def smooth_noise(shape, scale, seed):
    r = np.random.default_rng(seed)
    small = r.random((max(2, shape[0] // scale), max(2, shape[1] // scale)))
    im = Image.fromarray((small * 255).astype(np.uint8)).resize(shape[::-1], Image.BICUBIC)
    return np.asarray(im, float) / 255.0


# ---------------------------------------------------------------- logo
# "MAC" vertical, reading bottom -> top, wide bold italic: Orbitron Black (wght 900)
# + 12 deg italic shear. (Michroma has only one thin weight, so it is kept for
# secondary display type.)  Logo run ~88 mm tall on the can.
logo = text_mask("MAC", ORBITRON, 900, tracking=0.06, weight=900)
logo = shear(logo, 12)
run_px = mm(82)
s = run_px / logo.size[0]
logo = logo.resize((run_px, int(logo.size[1] * s)), Image.LANCZOS)
logo = logo.rotate(90, expand=True, resample=Image.BICUBIC)   # reads bottom -> top
LOGO_CX, LOGO_CY = W // 2 - mm(3.5), int(H * 0.47)    # lockup (logo + ENERGY) centred on the front
logo_m = np.zeros((H, W))
paste_mask(logo_m, logo, LOGO_CX, LOGO_CY)
lw = logo.size[0]                                       # logo column width in px
print(f"label {W}x{H}, {PX:.1f}px/mm, logo column {lw/PX:.1f} mm wide, {run_px/PX:.0f} mm tall")

# knockout ring around the logo so the cone lines pass *behind* it
# row-wise hull: fills the counters (e.g. the C's opening) so no line gets trapped inside a letter
hull = np.zeros_like(logo_m)
for yy in np.nonzero(logo_m.max(axis=1) > 0.5)[0]:
    xs_ = np.nonzero(logo_m[yy] > 0.5)[0]
    hull[yy, xs_.min():xs_.max() + 1] = 1.0
ko = Image.fromarray((hull * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(mm(1.6) | 1))
ko_m = np.asarray(ko, float) / 255.0

# ---------------------------------------------------------------- Mach cone
# The can launches upward, so the shock cone opens downward from an apex above the logo.
# On the unwrapped cylinder a cone line is straight; both branches wrap round and
# meet at the back seam near the bottom.  tan(angle) = (W/2)/(drop) -> Mach ~1.6.
cone = Image.new("L", (W * 2, H), 0)                  # double width so wrap is seamless
dc = ImageDraw.Draw(cone)
apex_y = int(H * 0.035)
drop = H * 0.93
for i, (dy, width_mm, alpha) in enumerate([(0, 1.3, 255), (mm(3.5), 0.8, 160), (mm(7), 0.55, 90)]):
    ay = apex_y + dy
    for sgn in (-1, 1):
        x0, y0 = W + 0, ay                       # apex at x = W (front in double canvas)
        x1 = x0 + sgn * (W / 2)
        y1 = ay + drop
        # draw as many short segments with fading alpha (bright near apex)
        n = 120
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            a = alpha * (1.0 - 0.55 * t0)
            dc.line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0),
                     (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)],
                    fill=int(a), width=max(1, mm(width_mm)))
cone = cone.filter(ImageFilter.GaussianBlur(0.8))
c2 = np.asarray(cone, float) / 255.0
# fold double canvas back onto W (front of double canvas at x=W -> label x=W/2)
cone_m = np.zeros((H, W))
for off in (0, W):
    seg = c2[:, off:off + W]
    cone_m = np.maximum(cone_m, np.roll(seg, -W // 2 if off == 0 else W // 2, axis=1))
cone_m = np.clip(cone_m * (1 - ko_m), 0, 1)

# ---------------------------------------------------------------- micro text (bare alu = chrome-white)
alu_m = np.zeros((H, W))
micro = text_mask("MACH 01 · CITRUS VOLT · 250 ml", INTER_SB, 120, tracking=0.10)
micro = micro.resize((int(micro.size[0] * mm(1.6) / micro.size[1]), mm(1.6)), Image.LANCZOS)
print(f"micro line {micro.size[0]/PX:.1f} mm wide")
paste_mask(alu_m, micro, W // 2, H - mm(6.0))

energy = text_mask("ENERGY", INTER_SB, 160, tracking=0.55)
energy = energy.resize((int(energy.size[0] * mm(2.6) / energy.size[1]), mm(2.6)), Image.LANCZOS)
energy = energy.rotate(90, expand=True, resample=Image.BICUBIC)
paste_mask(alu_m, energy, LOGO_CX + lw // 2 + mm(4.5), LOGO_CY + run_px // 2 - energy.size[1] // 2)

# hairline bare-alu ring near the bottom of the print
y_ring = H - mm(2.4)
alu_m[y_ring:y_ring + max(2, mm(0.35)), :] = 1.0

# back panel (x ~ 0 / W): white-ink barcode block + ALU mark + volume
back = np.zeros((H, W))
white_m = np.zeros((H, W))
bx, by = W - mm(18), mm(22)       # back panel, upper back (clear of the cone lines)
bar = np.zeros((mm(12), mm(22)))
xs = 0
r2 = np.random.default_rng(7)
while xs < bar.shape[1] - 6:
    wbar = int(r2.integers(1, 4)) * max(2, mm(0.33))
    gap = int(r2.integers(1, 3)) * max(2, mm(0.33))
    bar[:, xs:xs + wbar] = 1
    xs += wbar + gap
pad = mm(1.5)
blk = np.ones((bar.shape[0] + 2 * pad + mm(2.5), bar.shape[1] + 2 * pad))
white_m[by:by + blk.shape[0], bx - blk.shape[1] // 2: bx - blk.shape[1] // 2 + blk.shape[1]] = blk
bar_full = np.zeros_like(white_m)
bar_full[by + pad: by + pad + bar.shape[0], bx - bar.shape[1] // 2: bx - bar.shape[1] // 2 + bar.shape[1]] = bar
for k, line in enumerate(["ALU · 250 ml", "MAC ENERGY"]):
    t = text_mask(line, INTER_MD, 120, tracking=0.10)
    t = t.resize((int(t.size[0] * mm(1.4) / t.size[1]), mm(1.4)), Image.LANCZOS)
    paste_mask(alu_m, t, bx, by + blk.shape[0] + mm(3.5) + k * mm(2.6))

# ---------------------------------------------------------------- compose
# misregistration: orange plate offset ~0.05 mm vs the graphite plate (real press tolerance)
logo_o = np.roll(logo_m, (1, 1), axis=(0, 1))
cone_m = cone_m * (1 - np.clip(white_m + alu_m, 0, 1))
cone_o = np.roll(cone_m, (1, -1), axis=(0, 1))

grad_t = np.clip((np.arange(H)[:, None] - (LOGO_CY + run_px / 2)) / (-run_px), 0, 1)  # 0 bottom -> 1 top
logo_col = VOLT[None, None] * (1 - grad_t[..., None]) + AMBER[None, None] * grad_t[..., None]
cone_col = VOLT * 0.85 + AMBER * 0.15

ink_var = 1.0 + 0.012 * (smooth_noise((H, W), 64, 3) - 0.5) + 0.006 * (smooth_noise((H, W), 8, 4) - 0.5)
img = np.ones((H, W, 3)) * GRAPHITE * ink_var[..., None]
orange_a = np.clip(np.maximum(logo_o, cone_o), 0, 1)
orange_rgb = np.where(logo_o[..., None] >= cone_o[..., None], logo_col, cone_col[None, None])
orange_rgb = orange_rgb * (1.0 + 0.04 * (smooth_noise((H, W), 24, 5)[..., None] - 0.5))
img = img * (1 - orange_a[..., None]) + orange_rgb * orange_a[..., None]
img = img * (1 - alu_m[..., None]) + ALU * alu_m[..., None]
white_only = np.clip(white_m - bar_full, 0, 1)
img = img * (1 - white_only[..., None]) + WHITE_INK * white_only[..., None]
img = np.clip(img, 0, 255).astype(np.uint8)

# orange ink sits on a white basecoat (real can printing) -> dielectric gloss ink;
# only the reverse-printed chrome-white text shows bare aluminium.
metal = ((alu_m > 0.5) & (white_only < 0.5)).astype(float)   # hard edge: no hollow letters
rough = 0.56 + 0.05 * (smooth_noise((H, W), 32, 9) - 0.5)                  # soft-touch graphite
rough = rough * (1 - orange_a) + (0.20 + 0.03 * (smooth_noise((H, W), 16, 10) - 0.5)) * orange_a
rough = rough * (1 - alu_m) + 0.36 * alu_m
rough = rough * (1 - white_only) + 0.45 * white_only

if BODY == "silver":
    # Variant B: unprinted brushed-aluminium body (clear varnish), orange ink as before,
    # small type flips to graphite ink so it still reads on silver.
    SILVER = np.array([0xCF, 0xD1, 0xD4], float)
    hard_alu = (alu_m > 0.5).astype(float)
    img = np.ones((H, W, 3)) * SILVER * (1.0 + 0.01 * (smooth_noise((H, W), 64, 3) - 0.5))[..., None]
    img = img * (1 - orange_a[..., None]) + orange_rgb * orange_a[..., None]
    img = img * (1 - hard_alu[..., None]) + GRAPHITE * hard_alu[..., None]
    img = img * (1 - white_only[..., None]) + WHITE_INK * white_only[..., None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    ink = np.clip(orange_a + hard_alu + white_only, 0, 1)
    metal = 1.0 - ink
    rough = 0.24 + 0.03 * (smooth_noise((H, W), 32, 9) - 0.5)                # varnished brushed alu
    rough = rough * (1 - orange_a) + 0.20 * orange_a
    rough = rough * (1 - hard_alu) + 0.45 * hard_alu
    rough = rough * (1 - white_only) + 0.45 * white_only

if BODY == "pearl":
    # Variant "pearl" (client's light reference): pearl-grey basecoat print under satin varnish
    # (dielectric, evenly lit like the reference), soft peach-orange logo + cone (dielectric ink on white basecoat),
    # small type in white ink. Matches references/target/REF_light_look.jpg.
    PEARL = np.array([0xB8, 0xB6, 0xB4], float)
    SOFT_VOLT = np.array([0xFF, 0x96, 0x76], float)
    SOFT_AMBER = np.array([0xFF, 0xC2, 0xA6], float)
    l_col = SOFT_VOLT[None, None] * (1 - grad_t[..., None]) + SOFT_AMBER[None, None] * grad_t[..., None]
    c_col = SOFT_VOLT * 0.75 + SOFT_AMBER * 0.25
    o_rgb = np.where(logo_o[..., None] >= cone_o[..., None], l_col, c_col[None, None])
    o_rgb = o_rgb * (1.0 + 0.03 * (smooth_noise((H, W), 24, 5)[..., None] - 0.5))
    small = np.clip(alu_m + white_only, 0, 1)
    img = np.ones((H, W, 3)) * PEARL * (1.0 + 0.008 * (smooth_noise((H, W), 64, 3) - 0.5))[..., None]
    img = img * (1 - orange_a[..., None]) + o_rgb * orange_a[..., None]
    img = img * (1 - small[..., None]) + WHITE_INK * small[..., None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    metal = np.zeros((H, W))   # pearl basecoat print: evenly lit like the reference, no reflection bands
    rough = np.full((H, W), 0.35)                                            # even satin: no blotches
    rough = rough * (1 - orange_a) + 0.22 * orange_a
    rough = rough * (1 - small) + 0.42 * small

Image.fromarray(img).save(os.path.join(OUT, f"label_color{SUF}.png"))
Image.fromarray((metal * 255).astype(np.uint8)).save(os.path.join(OUT, f"label_metal{SUF}.png"))
Image.fromarray((np.clip(rough, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, f"label_rough{SUF}.png"))
Image.fromarray((cone_m * 255).astype(np.uint8)).save(os.path.join(OUT, "label_cone.png"))

# ---------------------------------------------------------------- annotated preview
pv = Image.fromarray(img).resize((W // 2, H // 2), Image.LANCZOS).convert("RGB")
d = ImageDraw.Draw(pv)
f = ImageFont.truetype(INTER_MD, 22)
for frac, lab in [(0.0, "BACK SEAM"), (0.25, "LEFT"), (0.5, "FRONT"), (0.75, "RIGHT")]:
    x = int(frac * W / 2)
    d.line([(x, 0), (x, 18)], fill=(120, 120, 120), width=2)
    d.text((x + 6, 2), lab, font=f, fill=(150, 150, 150))
pv.save(os.path.join(OUT, f"label_flat_preview{SUF}.png"))
print("saved", OUT)
