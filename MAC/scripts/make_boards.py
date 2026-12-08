"""Phase 1 boards (Pillow): technical profile drawing, turnaround sheet, reference-comparison board.

Real-photo references: this cloud workspace cannot reach photo sites, so the reference
column shows the user's uploaded photos from references/real/ when present, otherwise
clearly-labelled empty slots (never a fake or AI image passed off as a real photo).
"""
import glob, math, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
R = os.path.join(ROOT, "renders", "phase1")
FONTS = os.path.join(ROOT, "assets", "fonts")
INTER = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
INTER_B = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
MICH = os.path.join(FONTS, "Michroma-Regular.ttf")
BG, CARD, LINE = (14, 14, 17), (24, 25, 29), (60, 62, 68)
TXT, SUB, ORANGE = (236, 236, 232), (150, 152, 158), (255, 90, 31)

# the profile lives in build_can.py, but importing it needs bpy; parse the literal instead
src = open(os.path.join(ROOT, "scripts", "build_can.py")).read()
PROFILE = eval(src.split("PROFILE = ")[1].split("]\n")[0] + "]")


def f(path, size):
    return ImageFont.truetype(path, size)


def capacity_ml():
    """Brim-full volume inside the outer profile (wall thickness ~0.1 mm ignored)."""
    outer = [p for p in PROFILE if p[1] >= 0]
    # inner volume = solid of revolution of the wall side minus the dome push-up
    i_top = max(i for i, (r, z) in enumerate(PROFILE) if r > 24.2 and z < 129)
    i_ring = min(range(len(PROFILE)), key=lambda i: PROFILE[i][1])
    side = PROFILE[i_ring:i_top + 1]
    dome = PROFILE[:i_ring + 1]
    def vol(pts):   # sum of frustums between consecutive (r, z)
        v = 0.0
        for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
            v += math.pi * (z1 - z0) * (r0 * r0 + r0 * r1 + r1 * r1) / 3.0
        return v
    v_side = vol(side)                               # under the outer wall, from ring to lid
    v_dome = -vol(dome)                              # push-up volume (dome rises inward)
    return (v_side - v_dome) / 1000.0


def profile_drawing(w=900, h=1100):
    im = Image.new("RGB", (w, h), CARD); d = ImageDraw.Draw(im)
    s = 6.2                                    # px per mm
    cx, base = w // 2, h - 170
    pts_r = [(cx + r * s, base - z * s) for r, z in PROFILE]
    pts_l = [(cx - r * s, base - z * s) for r, z in PROFILE]
    d.line(pts_r, fill=TXT, width=3); d.line(pts_l, fill=TXT, width=3)
    d.line([(cx, base + 20), (cx, base - 136 * s)], fill=LINE, width=1)
    # printed band
    for z in (2.0, 127.0):
        d.line([(cx - 29 * s, base - z * s), (cx + 29 * s, base - z * s)], fill=(120, 60, 30), width=1)
    # dims
    fy = base + 60
    d.line([(cx - 26.5 * s, fy), (cx + 26.5 * s, fy)], fill=ORANGE, width=2)
    for x in (cx - 26.5 * s, cx + 26.5 * s):
        d.line([(x, fy - 12), (x, fy + 12)], fill=ORANGE, width=2)
    d.text((cx, fy + 30), "Ø 53.0 mm", font=f(INTER_B, 30), fill=ORANGE, anchor="mm")
    fx = cx + 26.5 * s + 70
    d.line([(fx, base), (fx, base - 134 * s)], fill=ORANGE, width=2)
    for y in (base, base - 134 * s):
        d.line([(fx - 12, y), (fx + 12, y)], fill=ORANGE, width=2)
    d.text((fx + 20, base - 67 * s), "134.0 mm", font=f(INTER_B, 30), fill=ORANGE, anchor="lm")
    d.text((cx - 29 * s - 16, base - 64.5 * s), "printed band\n2–127 mm", font=f(INTER, 20), fill=(190, 110, 70), anchor="rm")
    cap = capacity_ml()
    d.text((40, 36), "LATHE PROFILE · TRUE SCALE", font=f(MICH, 24), fill=TXT)
    d.text((40, 76), f"Brim-full capacity of the model ≈ {cap:.0f} ml (a 250 ml slim can is filled\nto 250 ml with ~20 ml headspace, so ~265–275 ml brim-full is right).",
           font=f(INTER, 20), fill=SUB)
    return im, cap


def fit(im, w, h):
    im = im.copy(); im.thumbnail((w, h), Image.LANCZOS)
    c = Image.new("RGB", (w, h), (0, 0, 0)); c.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return c


def turnaround_sheet():
    views = [("front", "FRONT 0°"), ("q34", "¾ LEFT 45°"), ("side", "SIDE 90°"), ("back", "BACK 180°"), ("top", "TOP ¾"), ("lid", "LID DETAIL")]
    cw, ch = 520, 650
    W, H = 3 * cw + 4 * 30, 2 * ch + 3 * 30 + 140
    sh = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(sh)
    d.text((30, 40), "MAC ENERGY · CAN TURNAROUND · PHASE 1", font=f(MICH, 34), fill=TXT)
    d.text((30, 92), "Cycles 64 spp + OIDN · 100 mm lens · same studio light rig as the hero still", font=f(INTER, 24), fill=SUB)
    for k, (v, lab) in enumerate(views):
        p = os.path.join(R, "turnaround", f"view_{v}.png")
        x, y = 30 + (k % 3) * (cw + 30), 140 + (k // 3) * (ch + 30)
        if os.path.exists(p):
            sh.paste(fit(Image.open(p).convert("RGB"), cw, ch), (x, y))
        d.text((x + 16, y + ch - 40), lab, font=f(INTER_B, 22), fill=TXT)
    sh.save(os.path.join(R, "MAC_turnaround_sheet.png")); print("turnaround sheet ok")


def compare_board(prof):
    W, H = 2400, 1500
    b = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(b)
    d.text((50, 40), "PHASE 1 · CAN MODEL + LABEL vs REAL REFERENCE", font=f(MICH, 36), fill=TXT)
    d.text((50, 96), "Left: our Blender render. Middle: real-world references (your photos). Right: true-scale geometry check.",
           font=f(INTER, 24), fill=SUB)
    hero = os.path.join(R, "MAC_hero_packshot_4x5.png")
    if os.path.exists(hero):
        b.paste(fit(Image.open(hero).convert("RGB"), 880, 1100), (50, 160))
    d.text((60, 1280), "OUR RENDER · hero packshot 4:5", font=f(INTER_B, 24), fill=TXT)
    # real references
    refs = sorted(glob.glob(os.path.join(ROOT, "references", "real", "*.*")))
    slots = ["REF-01 slim can, studio, dark bg", "REF-02 can lid + ring-pull, macro",
             "REF-03 can covered in condensation", "REF-04 matte black can, side light"]
    sx, sy, sw, shh = 960, 160, 440, 540
    for k, lab in enumerate(slots):
        x, y = sx + (k % 2) * (sw + 20), sy + (k // 2) * (shh + 20)
        if k < len(refs):
            b.paste(fit(Image.open(refs[k]).convert("RGB"), sw, shh), (x, y))
            d.text((x + 12, y + shh - 34), os.path.basename(refs[k])[:34], font=f(INTER, 18), fill=TXT)
        else:
            d.rectangle([x, y, x + sw, y + shh], fill=CARD, outline=LINE, width=2)
            d.text((x + sw // 2, y + shh // 2 - 20), "AWAITING REAL PHOTO", font=f(INTER_B, 24), fill=SUB, anchor="mm")
            d.text((x + sw // 2, y + shh // 2 + 18), lab, font=f(INTER, 19), fill=SUB, anchor="mm")
    d.text((sx, 1280), "REAL REFERENCES · references/real/ (upload needed: see references/README.md)",
           font=f(INTER_B, 22), fill=TXT)
    b.paste(prof.resize((520, 636), Image.LANCZOS), (1860, 160))
    # checklist
    chk = ["✓ Ø53 × 134 mm, standing ring, dome, neck, double seam, countersink",
           "✓ Label: 4K, Orbitron Black italic logo, Mach-cone, micro text spelled right",
           "✓ Print realism: ink density noise, 0.05 mm plate misregistration",
           "✓ Matte soft-touch graphite, gloss orange ink, bare-alu chrome-white text",
           "✓ Lid: radial-brushed anisotropic alu, score line, rivet, orange tab",
           "• Condensation, liquid, ice, citrus: Phase 2 (per shot)",
           "• Side-by-side against REAL photos: waiting for your upload"]
    for k, line in enumerate(chk):
        d.text((1860, 830 + k * 44), line[:2], font=f(INTER_B, 22), fill=ORANGE if line[0] == "•" else (120, 220, 140))
        d.multiline_text((1890, 830 + k * 44), line[2:], font=f(INTER, 19), fill=TXT)
    b.save(os.path.join(R, "MAC_phase1_compare_board.png")); print("compare board ok")


if __name__ == "__main__":
    prof, cap = profile_drawing()
    prof.save(os.path.join(R, "MAC_profile_true_scale.png"))
    print(f"capacity {cap:.1f} ml")
    turnaround_sheet()
    compare_board(prof)
