"""Stage 5: 2D text overlays and the grade (ffmpeg).

Look-dev use:
  python3 05_overlay.py still --in raw.png --out graded.png [--overlay endcard]
  python3 05_overlay.py compare --render graded_portrait.png --out side_by_side.png
Phase B/C:
  python3 05_overlay.py overlays --tag animatic --res 960 540      # 864 transparent PNGs -> frames/<tag>/overlay/
  python3 05_overlay.py build --tag animatic --res 960 540 --out /abs/animatic.mp4 [--crf 20]
  python3 05_overlay.py sheet --video /abs/animatic.mp4 --out /abs/sheet.jpg
  python3 05_overlay.py preview --frame 600 --in render.png --out check.png   (one composited frame)
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFilter, ImageFont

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


# ============================================================== animated overlays (phase B/C)
FPS, TOTAL = 24, 864
SHOTS = {1: (1, 96), 2: (97, 168), 3: (169, 264), 4: (265, 360), 5: (361, 456),
         6: (457, 552), 7: (553, 672), 8: (673, 816), 9: (817, 864)}
FOOTNOTE = "*Brand's own 30-day study on 34 women aged 35 to 65. Individual results vary."
BLACK_FROM = 840        # same as common.py: the black fade is complete, frames from here are not rendered
COOL = 8                 # frames for the newest word to cool from teal to its resting colour


def c01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def ease_out(x):
    x = c01(x)
    return 1 - (1 - x) ** 3


def mix(c0, c1, t):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c0, c1))


class Canvas:
    """Crisp text layer plus a teal glow layer that is blurred underneath it."""

    def __init__(self, W, H):
        self.W, self.H, self.k = W, H, W / 1920.0
        self.txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.glw = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.dt, self.dg = ImageDraw.Draw(self.txt), ImageDraw.Draw(self.glw)
        self.fill = None                      # full-frame colour (fade / flash), drawn under the text
        self.hot = False

    def text(self, s, f, x, y, alpha=1.0, heat=0.0, base=CHARCOAL, anchor="ls"):
        if alpha <= 0.003 or not s:
            return
        col = mix(base, TEAL, c01(heat))
        self.dt.text((x, y), s, font=f, fill=col + (int(255 * c01(alpha)),), anchor=anchor, features=LNUM)
        if heat > 0.02:
            self.hot = True
            self.dg.text((x, y), s, font=f, fill=TEAL + (int(215 * c01(alpha) * c01(heat)),), anchor=anchor, features=LNUM)

    def result(self):
        out = Image.new("RGBA", (self.W, self.H), self.fill or (0, 0, 0, 0))
        if self.hot:
            g = self.glw.filter(ImageFilter.GaussianBlur(9 * self.k))
            out = Image.alpha_composite(out, g)
            out = Image.alpha_composite(out, g)
        return Image.alpha_composite(out, self.txt)


def words_x(f, text, x0, tracking=0.0):
    """Left x of every word of a line, so words can be drawn one by one without the line shifting."""
    out, pos = [], 0
    for w in text.split(" "):
        out.append((w, x0 + f.getlength(text[:pos], features=LNUM) + tracking * pos))
        pos += len(w) + 1
    return out


def heat_after(fr, landed):
    return 1.0 if fr <= landed else c01(1 - (fr - landed) / float(COOL))


def line_words(cv, fr, f, text, x, y, t0, mode, gap=4, dur=9, fade=1.0, base=CHARCOAL):
    """slide: each word slides in from the left; glow: each word fades up in place. Newest word is teal."""
    k = cv.k
    for i, (w, wx) in enumerate(words_x(f, text, x)):
        st = t0 + i * gap
        if fr < st:
            continue
        p = ease_out((fr - st) / float(dur))
        dx = -(1 - p) * 46 * k if mode == "slide" else 0
        dy = (1 - p) * 10 * k if mode == "glow" else 0
        cv.text(w, f, wx + dx, y + dy, alpha=p * fade, heat=heat_after(fr, st + dur), base=base)
    return t0 + (len(text.split(" ")) - 1) * gap + dur          # frame at which the line is complete


def line_type(cv, fr, f, text, x, y, t0, per=2, fade=1.0, base=CHARCOAL):
    """Typewriter: one character every `per` frames; the word being typed is teal."""
    n = int((fr - t0) // per) + 1 if fr >= t0 else 0
    pos = 0
    for w, wx in words_x(f, text, x):
        shown = max(0, min(len(w), n - pos))
        if shown:
            done = t0 + (pos + len(w) - 1) * per
            cv.text(w[:shown], f, wx, y, alpha=fade, heat=heat_after(fr, done), base=base)
        pos += len(w) + 1
    if 0 < n < len(text) and fade > 0.5:                       # caret
        cx = x + f.getlength(text[:n], features=LNUM) + 3 * cv.k
        cv.dt.rectangle([cx, y - f.size * 0.72, cx + max(2, 3 * cv.k), y + f.size * 0.06], fill=TEAL + (230,))
    return t0 + (len(text) - 1) * per


def fade_out(fr, f0, f1):
    return 1 - c01((fr - f0) / float(f1 - f0))


def overlay_frame(fr, W, H):
    """The complete 2D layer for timeline frame fr (1..864)."""
    cv = Canvas(W, H)
    k = cv.k
    P = lambda sz, wt=600: font(F_PLAYFAIR, sz * k, wt)
    C = lambda sz, wt=600: font(F_CORMORANT, sz * k, wt)
    L = 0.06 * W                                                   # left text edge (5 % safe margin + a little)
    shot = next(n for n, (a, b) in SHOTS.items() if a <= fr <= b)

    if shot == 1:                                                  # fade in from black, no text
        cv.fill = (0, 0, 0, int(255 * (1 - ease_out((fr - 1) / 22.0))))

    elif shot == 2:                                                # slide-in
        fd = fade_out(fr, 160, 168)
        line_words(cv, fr, P(66), "Skin loses volume", L, 0.50 * H, 110, "slide", fade=fd)
        line_words(cv, fr, P(66), "with time.", L, 0.50 * H + 84 * k, 122, "slide", fade=fd)

    elif shot == 3:                                                # typewriter, right pink strip
        fd = fade_out(fr, 256, 264)
        x = 0.635 * W
        line_type(cv, fr, P(118, 700), "1.3%", x, 0.47 * H, 194, per=3, fade=fd)
        line_type(cv, fr, C(62, 600), "Hyaluronic Acid", x + 4 * k, 0.47 * H + 84 * k, 208, per=2, fade=fd)

    elif shot == 4:                                                # slide-in, top left
        fd = fade_out(fr, 352, 360)
        line_words(cv, fr, P(70, 700), "12% Pro-Xylane ·", L, 0.185 * H, 284, "slide", fade=fd)
        line_words(cv, fr, C(58, 600), "Licorice Root · Purple Rice", L, 0.185 * H + 76 * k, 300, "slide", fade=fd)

    elif shot == 5:                                                # glow-word, left
        fd = fade_out(fr, 449, 456)
        line_words(cv, fr, P(72), "Instant plump.", L, 0.44 * H, 374, "glow", gap=8, dur=8, fade=fd)
        line_words(cv, fr, P(72), "24-hour hydration.", L, 0.44 * H + 96 * k, 404, "glow", gap=8, dur=8, fade=fd)

    elif shot == 6:                                                # no text; ends on a white flash
        cv.fill = (255, 255, 255, int(255 * ease_out((fr - 543) / 9.0) ** 1.0)) if fr >= 544 else None

    elif shot == 7:                                                # stats count up on the left, footnote all shot
        if fr <= 566:
            cv.fill = (255, 255, 255, int(255 * (1 - ease_out((fr - 553) / 13.0))))
        fd = fade_out(fr, 665, 672)
        num_f, lab_f = P(124, 700), C(60, 600)
        xr = L + num_f.getlength("24.3%", features=LNUM)            # numbers right-aligned so labels never move
        for (target, label, y, t0) in ((24.3, "fewer fine lines", 0.365, 566), (31.3, "firmer skin", 0.535, 604)):
            if fr >= t0:
                p = ease_out((fr - t0) / 24.0)
                cv.text(f"{target * p:.1f}%", num_f, xr, y * H, alpha=ease_out((fr - t0) / 6.0) * fd,
                        heat=heat_after(fr, t0 + 24), anchor="rs")
                line_words(cv, fr, lab_f, label, xr + 26 * k, y * H, t0 + 24, "glow", gap=4, dur=7, fade=fd)
        line_words(cv, fr, C(60, 600), "in 4 weeks*", L + 6 * k, 0.665 * H, 643, "glow", gap=4, dur=7, fade=fd)
        cv.text(FOOTNOTE, C(31, 600), L + 6 * k, 0.925 * H, alpha=1.0)

    elif shot in (8, 9):                                           # end card, one line at a time, then fade to black
        fd = fade_out(fr, 817, 830)
        cx = W * 0.772
        rows = (("BE CLINICAL", C(50, 600), 0.385, 13, 722), ("PlumpX Serum", P(96, 600), 0.522, 0, 738),
                ("Fragrance-free · Paraben-free · Dye-free", C(38, 600), 0.655, 1.4, 760),
                ("₹1,499 · be-clinical.com · @be.clinical", C(38, 700), 0.722, 1.4, 780))
        for text, f, y, trk, t0 in rows:
            if fr < t0:
                continue
            p = ease_out((fr - t0) / 10.0)
            heat = heat_after(fr, t0 + 10)
            col = mix(CHARCOAL, TEAL, heat) + (int(255 * p * fd),)
            if heat > 0.02:
                cv.hot = True
                tracked(cv.dg, f, text, cx, y * H + (1 - p) * 12 * k, trk * k, TEAL + (int(215 * p * heat * fd),))
            tracked(cv.dt, f, text, cx, y * H + (1 - p) * 12 * k, trk * k, col)
        if fr >= 752:
            g = ease_out((fr - 752) / 10.0)
            cv.dt.line([(cx - 52 * k * g, H * 0.580), (cx + 52 * k * g, H * 0.580)], fill=TEAL + (int(255 * g * fd),),
                       width=max(2, int(3 * k)))
        if shot == 9:
            cv.fill = (0, 0, 0, int(255 * ease_out((fr - 817) / 22.0)))
            a = ease_out((fr - 832) / 10.0)        # comes up once the end-card copy has gone; holds the last second
            if a > 0:                              # (a fully transparent draw would still erase the copy under it)
                tracked(cv.dt, C(64, 600), "BE CLINICAL", W / 2, H * 0.52, 17 * k, WHITE + (int(255 * a),))
    return cv.result()


def make_overlays(tag, W, H):
    folder = os.path.join(ROOT, "frames", tag, "overlay")
    os.makedirs(folder, exist_ok=True)
    for fr in range(1, TOTAL + 1):
        overlay_frame(fr, W, H).save(os.path.join(folder, f"o{fr:04d}.png"), compress_level=1)
    print("OVERLAYS", folder, TOTAL)
    return folder


def build(tag, W, H, out, crf, sharpen=False):
    """frames/<tag>/s1..s9 (+ overlay) -> upscale (lanczos) -> grade -> text -> grain -> H.264."""
    base = os.path.join(ROOT, "frames", tag)
    allf = os.path.join(base, "all")
    os.makedirs(allf, exist_ok=True)
    missing = []
    for shot, (a, b) in SHOTS.items():
        for fr in range(a, b + 1):
            src = os.path.join(base, f"s{shot}", f"f{fr:04d}.png")
            if not os.path.exists(src) and fr >= BLACK_FROM:        # under the full black fade: not rendered
                src = os.path.join(base, "black.png")
                if not os.path.exists(src):
                    first = Image.open(os.path.join(base, "s1", "f0001.png"))
                    Image.new("RGB", first.size, (0, 0, 0)).save(src)
            if not os.path.exists(src):
                missing.append(fr)
                continue
            dst = os.path.join(allf, f"f{fr:04d}.png")
            if not os.path.lexists(dst):
                os.symlink(src, dst)
    if missing:
        raise SystemExit(f"{len(missing)} frames missing, first {missing[:5]}: render them before the build")
    g = GRADE.format(sig=round(16 * W / 1920.0, 1))
    sharp = "unsharp=5:5:0.55:5:5:0.0," if sharpen else ""        # the render is upscaled 2x: win back edge contrast
    fc = (f"[0]scale={W}:{H}:flags=lanczos,{sharp}{g}[gr];[gr][1]overlay=format=auto[ov];"
          f"[ov]{GRAIN},format=yuv420p[v]")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-start_number", "1", "-i", os.path.join(allf, "f%04d.png"),
           "-framerate", str(FPS), "-start_number", "1", "-i", os.path.join(base, "overlay", "o%04d.png"),
           "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print("BUILT", out)


def sheet(video, out, frames=(60, 150, 250, 335, 440, 505, 640, 800, 860)):
    """One frame per shot from the finished file, for the pre-handover check."""
    tmp = out + ".tmp"
    os.makedirs(tmp, exist_ok=True)
    tiles = []
    for i, fr in enumerate(frames):
        pth = os.path.join(tmp, f"{i}.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-vf", f"select=eq(n\\,{fr - 1})", "-frames:v", "1", pth],
                       check=True)
        tiles.append((fr, Image.open(pth).convert("RGB")))
    tw = 640
    th = int(tw * tiles[0][1].height / tiles[0][1].width)
    im = Image.new("RGB", (tw * 3 + 40, (th + 34) * 3 + 10), (245, 245, 245))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 20)
    for i, (fr, t) in enumerate(tiles):
        x, y = 10 + (i % 3) * (tw + 10), 6 + (i // 3) * (th + 34)
        d.text((x, y), f"Shot {i + 1}   frame {fr}   {(fr - 1) / FPS:.1f} s", font=f, fill=(30, 30, 30))
        im.paste(t.resize((tw, th), Image.LANCZOS), (x, y + 26))
    im.save(out, quality=92)
    for n in os.listdir(tmp):
        os.remove(os.path.join(tmp, n))
    os.rmdir(tmp)
    print("SHEET", out)


def preview(fr, src, out, W, H):
    ov = out.replace(".png", "_ov.png")
    overlay_frame(fr, W, H).save(ov)
    g = GRADE.format(sig=round(16 * W / 1920.0, 1))
    fc = f"[0]scale={W}:{H}:flags=lanczos,{g}[gr];[gr][1]overlay=format=auto[ov];[ov]{GRAIN},format=rgb24"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", ov, "-filter_complex", fc, "-frames:v", "1", out], check=True)
    os.remove(ov)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="mode", required=True)
    st = sub.add_parser("still")
    st.add_argument("--in", dest="src", required=True); st.add_argument("--out", required=True)
    st.add_argument("--overlay", choices=["endcard"], default=None)
    cp = sub.add_parser("compare")
    cp.add_argument("--render", required=True); cp.add_argument("--out", required=True)
    for name in ("overlays", "build", "preview", "sheet"):
        q = sub.add_parser(name)
        q.add_argument("--res", nargs=2, type=int, default=[960, 540])
        q.add_argument("--tag", default="animatic")
        q.add_argument("--out"); q.add_argument("--crf", type=int, default=16)
        q.add_argument("--frame", type=int); q.add_argument("--in", dest="src"); q.add_argument("--video")
        q.add_argument("--sharpen", action="store_true")
    a = p.parse_args()
    if a.mode == "overlays":
        make_overlays(a.tag, *a.res)
    elif a.mode == "build":
        build(a.tag, a.res[0], a.res[1], a.out, a.crf, a.sharpen)
    elif a.mode == "sheet":
        sheet(a.video, a.out)
    elif a.mode == "preview":
        preview(a.frame, a.src, a.out, *a.res)
    elif a.mode == "still":
        ov = None
        if a.overlay == "endcard":
            W, H = Image.open(a.src).size
            ov = endcard_overlay(W, H, a.out.replace(".png", "_overlay.png"))
        grade_still(a.src, a.out, ov)
    else:
        compare(a.render, a.out)
