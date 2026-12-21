"""Stage 5: 2D text overlays and the grade (ffmpeg).

Look-dev use:
  python3 05_overlay.py still --in raw.png --out graded.png [--overlay endcard]
  python3 05_overlay.py compare --render graded_portrait.png --out side_by_side.png
Phase B/C adds the per-shot animated overlays and the final encode.
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFont

ROOT = "/home/user/Editrack/plumpx_ad"
FONTS = os.path.join(ROOT, "fonts")
F_CORMORANT = os.path.join(FONTS, "CormorantGaramond-VF.ttf")
F_PLAYFAIR = os.path.join(FONTS, "PlayfairDisplay-VF.ttf")
CHARCOAL, TEAL, WHITE = (26, 26, 26), (47, 182, 195), (255, 255, 255)

# grade: deeper blacks, soft highlight bloom, light vignette; grain goes on last, over the text too
GRADE = ("format=rgb24,curves=all='0/0 0.10/0.058 0.32/0.30 0.62/0.635 1/1',"
         "colorbalance=rs=-0.035:gs=-0.01:bs=0.015,format=yuv444p,eq=saturation=1.14,format=gbrp,split[g1][g2];"
         "[g2]curves=all='0/0 0.74/0 1/1',gblur=sigma={sig}[glow];"
         "[g1][glow]blend=all_mode=screen:all_opacity=0.20,vignette=angle=PI/11")
GRAIN = "noise=alls=6:allf=t+u"          # about 2.5 % film grain


def font(path, size, weight):
    f = ImageFont.truetype(path, int(round(size)))
    f.set_variation_by_axes([weight])
    return f


LNUM = ["lnum"]      # lining figures: Cormorant's default old-style "1" reads like a capital I


def tracked(draw, f, text, cx, y, tracking, fill, anchor_mid=True):
    w = f.getlength(text, features=LNUM) + tracking * (len(text) - 1)
    x0 = cx - w / 2 if anchor_mid else cx
    for i, ch in enumerate(text):
        draw.text((x0 + f.getlength(text[:i], features=LNUM) + tracking * i, y), ch, font=f, fill=fill,
                  anchor="ls", features=LNUM)
    return w


def endcard_overlay(W, H, path, alpha=1.0):
    """Shot 8 copy block: right column, never over the bottle. Kept inside the 5 % safe margin."""
    k = W / 1920.0
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = W * 0.772
    a8 = int(255 * alpha)
    col = CHARCOAL + (a8,)
    tracked(d, font(F_CORMORANT, 50 * k, 600), "BE CLINICAL", cx, H * 0.385, 13 * k, col)
    tracked(d, font(F_PLAYFAIR, 96 * k, 600), "PlumpX Serum", cx, H * 0.522, 0, col)
    d.line([(cx - 52 * k, H * 0.580), (cx + 52 * k, H * 0.580)], fill=TEAL + (a8,), width=max(2, int(3 * k)))
    tracked(d, font(F_CORMORANT, 38 * k, 600), "Fragrance-free · Paraben-free · Dye-free", cx, H * 0.655, 1.4 * k, col)
    tracked(d, font(F_CORMORANT, 38 * k, 700), "₹1,499 · be-clinical.com · @be.clinical", cx, H * 0.722, 1.4 * k, col)
    im.save(path)
    return path


def grade_still(src, dst, overlay=None):
    W, H = Image.open(src).size
    g = GRADE.format(sig=round(16 * W / 1920.0, 1))
    if overlay:
        fc = f"[0]{g}[gr];[gr][1]overlay=format=auto[ov];[ov]{GRAIN},format=rgb24"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", src, "-i", overlay, "-filter_complex", fc, "-frames:v", "1", dst]
    else:
        fc = f"[0]{g}[gr];[gr]{GRAIN},format=rgb24"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", fc, "-frames:v", "1", dst]
    subprocess.run(cmd, check=True)
    print("GRADED", dst)


def compare(render, out):
    ref = Image.open(os.path.join(ROOT, "ref", "plumpx_reference.png")).convert("RGB")
    r = Image.open(render).convert("RGB")
    h = 1344
    r = r.resize((int(r.width * h / r.height), h), Image.LANCZOS)
    pad, top = 24, 70
    sheet = Image.new("RGB", (ref.width + r.width + pad * 3, h + top + pad), (245, 245, 245))
    sheet.paste(ref, (pad, top)); sheet.paste(r, (ref.width + pad * 2, top))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 34)
    d.text((pad, 18), "Reference photo", font=f, fill=(30, 30, 30))
    d.text((ref.width + pad * 2, 18), "Blender render (Cycles)", font=f, fill=(30, 30, 30))
    sheet.save(out, quality=93)
    print("COMPARE", out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="mode", required=True)
    st = sub.add_parser("still")
    st.add_argument("--in", dest="src", required=True); st.add_argument("--out", required=True)
    st.add_argument("--overlay", choices=["endcard"], default=None)
    cp = sub.add_parser("compare")
    cp.add_argument("--render", required=True); cp.add_argument("--out", required=True)
    a = p.parse_args()
    if a.mode == "still":
        ov = None
        if a.overlay == "endcard":
            W, H = Image.open(a.src).size
            ov = endcard_overlay(W, H, a.out.replace(".png", "_overlay.png"))
        grade_still(a.src, a.out, ov)
    else:
        compare(a.render, a.out)
