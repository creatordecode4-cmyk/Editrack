"""
post.py  -  Edit + finishing for the NECTARA 30 s ad.

Takes the rendered PNG sequences (output/frames/<scene>/) and builds the final 720-frame film:
  * frame map for the 7 scenes, incl. the time-remapped parts (freeze, fast-forward montage)
  * transitions (push into the honey, white-out into the meadow page, flash cut, end-card dissolve)
  * 960x540 -> 1920x1080 upscale, bloom, vignette, fine film grain
  * super titles + end card in the label's serif (Cormorant Garamond), cream / gold / dark brown only
  * H.264 encode (CRF 16) through ffmpeg, contact sheet, QC report, sound-design cue sheet

Usage:
  python3 scripts/post.py --preview 80,150,290        # write single finished frames to output/test/post
  python3 scripts/post.py --encode                     # full film  -> output/nectara_ad_30s.mp4
  python3 scripts/post.py --sheet --cues --qc          # contact sheet, cue sheet, checks
"""
import os, sys, math, argparse, subprocess, functools, json
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textures import font, draw_tracked, tracked_width, draw_bee, BROWN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FR = os.environ.get("NECTARA_FRAMES", os.path.join(ROOT, "output", "frames"))
OUT = os.path.join(ROOT, "output")
W, H, FPS, N = 1920, 1080, 24, 720

# ---- edit points (frames @ 24 fps) -------------------------------------------------------------
S2_LAST = 192            # last rendered frame of scene 2; 193-215 is a 2D push into the honey
S2_PUSH_C = (0.47, 0.62)  # where that push aims (the honey body), normalised x,y from top-left
S3_START, S4_START, S5_START, S6_START, S7_START = 216, 336, 456, 528, 648
FF_START = 480           # scene 5: 456-479 freeze, 480-527 fast-forward
S7_BORDER = (0.565, 0.895, 0.40, 0.84)   # must match s67_jar.py (x0, x1, y0, y1 with y from the bottom)

CREAM_T = (246, 236, 214)
WHITE = np.array([1.0, 0.975, 0.93], np.float32)
ALLOW_MISSING = False


# ---- small maths -------------------------------------------------------------------------------
def clamp01(x):
    return max(0.0, min(1.0, x))


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a * (1 - t) + b * t


# ---- frame access ------------------------------------------------------------------------------
@functools.lru_cache(maxsize=64)
def _read(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(path)
    if im.dtype == np.uint16:
        im = (im / 257.0).astype(np.float32) / 255.0
    else:
        im = im.astype(np.float32) / 255.0
    return np.ascontiguousarray(im[:, :, 2::-1])       # BGR(A) -> RGB


def src(scene, f, prefix="f"):
    p = os.path.join(FR, scene, "%s_%04d.png" % (prefix, f))
    if not os.path.exists(p) and ALLOW_MISSING:          # previews while the render is still running
        have = sorted(int(x[2:6]) for x in os.listdir(os.path.join(FR, scene)) if x.startswith(prefix + "_"))
        if not have:
            return np.full((540, 960, 3), 0.5, np.float32)
        p = os.path.join(FR, scene, "%s_%04d.png" % (prefix, min(have, key=lambda h: abs(h - f))))
    return _read(p)


def up(img):
    """Upscale a 960x540 render to 1920x1080 and put back a little edge contrast."""
    if img.shape[1] == W:
        return img.copy()
    big = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
    d1 = big - cv2.GaussianBlur(big, (0, 0), 1.6)          # edges the 2x upscale softened
    d2 = big - cv2.GaussianBlur(big, (0, 0), 0.8)          # finest detail
    d = 0.55 * d1 + 0.45 * d2
    d = d * (1 - np.clip(np.abs(d) / 0.16, 0, 1) * 0.5)    # ease off on edges that are already hard: no halos
    return np.clip(big + d, 0, 1)


def zoom(img, z, c=(0.5, 0.5), dx=0.0, dy=0.0, interp=cv2.INTER_LINEAR):
    h, w = img.shape[:2]
    cx, cy = c[0] * w, c[1] * h
    M = np.float32([[z, 0, cx * (1 - z) + dx], [0, z, cy * (1 - z) + dy]])
    return cv2.warpAffine(img, M, (w, h), flags=interp, borderMode=cv2.BORDER_REFLECT)


def zoom_blur(img, amt, c=(0.5, 0.5), n=8):
    if amt <= 1e-4:
        return img
    acc = np.zeros_like(img)
    for i in range(n):
        acc += zoom(img, 1 + amt * i / (n - 1), c)
    return acc / n


# ---- scene 5 fast-forward: everything we rewound through, played the right way round, very fast --
FF_TIMELINE = ([("s4", f) for f in range(455, 371, -1)] +
               [("s3", f) for f in range(335, 215, -1)] +
               [("s12", f) for f in range(S2_LAST, 139, -1)])


def fast_forward(n):
    k, total = n - FF_START, S6_START - FF_START
    L = len(FF_TIMELINE) - 1
    p0, p1 = L * (k / total) ** 1.55, L * ((k + 1) / total) ** 1.55      # accelerating
    idx = np.unique(np.linspace(p0, max(p1 - 1, p0), 7).round().astype(int))
    acc = None
    for i in idx:                                  # temporal blur: average the frames this step skips over
        a = src(*FF_TIMELINE[min(L, i)])
        acc = a.copy() if acc is None else acc + a
    img = acc / len(idx)
    speed = (p1 - p0) / 9.0
    img = zoom_blur(img, 0.03 + 0.12 * min(1.0, speed), (0.5, 0.5))
    out = up(img)
    if n >= S6_START - 3:                          # last three frames burn towards the flash cut
        out = lerp(out, WHITE, (0.22, 0.5, 0.8)[n - (S6_START - 3)])
    return out


# ---- scene 6: the jar (lid, glass, label) is rendered again at native 1080p and laid over the upscaled frame ----
S6_BOX = (0.39, 0.70, 0.28, 0.78)           # x0, x1, y0, y1 (y from the bottom) - same box as s67_jar.py --box
S6_HQ_FIRST = 540                           # from the landing on; before it the jar is a motion-blurred streak


@functools.lru_cache(maxsize=1)
def _s6_mask():
    x0, x1, y0, y1 = S6_BOX
    m = np.zeros((H, W), np.float32)
    px0, px1 = int(round(x0 * W)), int(round(x1 * W))
    py0, py1 = int(round((1 - y1) * H)), int(round((1 - y0) * H))
    pad = 30
    m[py0 + pad:py1 - pad, px0 + pad:px1 - pad] = 1.0
    return cv2.GaussianBlur(m, (0, 0), 11)[:, :, None]


def s6_frame(n):
    img = up(src("s6", n))
    hp = os.path.join(FR, "s6", "h_%04d.png" % n)
    if n >= S6_HQ_FIRST and os.path.exists(hp):
        m = _s6_mask()
        img = img * (1 - m) + _read(hp)[:, :, :3] * m
    return img


# ---- scene 7: clean 1080p plate + per-frame drip region, with a slow push and hand-held drift ----
@functools.lru_cache(maxsize=1)
def _s7_mask():
    x0, x1, y0, y1 = S7_BORDER
    m = np.zeros((H, W), np.float32)
    px0, px1 = int(round(x0 * W)), int(round(x1 * W))
    py0, py1 = int(round((1 - y1) * H)), int(round((1 - y0) * H))
    pad = 26
    m[py0 + pad:py1 - pad, px0 + pad:px1 - pad] = 1.0
    return cv2.GaussianBlur(m, (0, 0), 9)[:, :, None]


def s7_frame(n):
    f = max(S7_START, min(N - 1, n))
    plate = _read(os.path.join(FR, "s7", "s7_plate.png"))
    bp = os.path.join(FR, "s7", "b_%04d.png" % f)
    if os.path.exists(bp) or not ALLOW_MISSING:
        m = _s7_mask()
        img = plate * (1 - m) + _read(bp)[:, :, :3] * m
    else:
        img = plate
    t = (f - S7_START) / float(N - 1 - S7_START)
    z = 1.012 + 0.03 * smooth(t)
    dx = 2.2 * math.sin(f * 0.21 + 0.4) + 1.3 * math.sin(f * 0.47 + 2.0)
    dy = 1.8 * math.sin(f * 0.17 + 1.3) + 1.1 * math.sin(f * 0.39 + 0.2)
    return zoom(img, z, (0.62, 0.52), dx, dy, cv2.INTER_CUBIC)


# ---- the edit ----------------------------------------------------------------------------------
def picture(n):
    """Final picture for film frame n (before bloom / titles / grain), float RGB 1920x1080."""
    if n <= S2_LAST:                                            # scenes 1-2 as rendered
        return up(src("s12", n))
    if n < S3_START:                                            # push through the glass into the honey
        t = (n - S2_LAST) / float(S3_START - S2_LAST)
        a = zoom(src("s12", S2_LAST), 1 + 3.4 * t ** 2.2, S2_PUSH_C)
        a = zoom_blur(a, 0.04 + 0.45 * t, S2_PUSH_C)
        if n >= 208:
            a = lerp(a, src("s3", n), smooth((n - 207) / 9.0))
        return up(a)
    if n < S4_START:                                            # scene 3: tunnel, white-out at the exit
        img = up(src("s3", n))
        k = clamp01((n - 323) / 12.0) ** 2
        return lerp(img, WHITE, k) if k > 0 else img
    if n < S5_START:                                            # scene 4: page, daisies, bee
        img = up(src("s4", n))
        k = 1 - smooth((n - (S4_START - 1)) / 10.0)
        return lerp(img, WHITE, k) if k > 0 else img
    if n < FF_START:                                            # scene 5a: freeze, slow 2D push
        t = (n - S5_START + 1) / float(FF_START - S5_START)
        return up(zoom(src("s4", 455), 1 + 0.05 * (1 - (1 - t) ** 2), (0.52, 0.5), interp=cv2.INTER_CUBIC))
    if n < S6_START:                                            # scene 5b: fast-forward blur
        return fast_forward(n)
    k = (n - (S7_START - 4)) / 7.0                              # 6-frame dissolve around the last cut
    if 0 < k < 1:
        return lerp(s6_frame(min(n, S7_START - 1)), s7_frame(n), smooth(k))
    if n < S7_START:                                            # scene 6: the jar lands
        img = s6_frame(n)
        fl = {0: 0.42, 1: 0.2, 2: 0.07}.get(n - S6_START, 0)    # flash decay after the cut
        return lerp(img, WHITE, fl) if fl else img
    return s7_frame(n)


# ---- titles ------------------------------------------------------------------------------------
def _layer(draw_fn, shadow=None, grad=None):
    """Render text with PIL -> dict(rgb, a, bbox). shadow=(rgb, blur, strength). grad=(top rgb, bottom rgb)."""
    mask = Image.new("L", (W, H), 0)
    draw_fn(ImageDraw.Draw(mask))
    a = np.asarray(mask, np.float32) / 255.0
    ys, xs = np.where(a > 0.01)
    pad = 60
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(H, ys.max() + pad), max(0, xs.min() - pad), min(W, xs.max() + pad)
    a = a[y0:y1, x0:x1]
    lay = {"a": a, "box": (x0, y0, x1, y1)}
    if shadow:
        col, blur, strength = shadow
        lay["sh"] = cv2.GaussianBlur(a, (0, 0), blur) * strength
        lay["shc"] = np.array(col, np.float32) / 255.0
    lay["grad"] = grad
    return lay


def _put(img, lay, color, op, dy=0):
    if op <= 0.003:
        return
    x0, y0, x1, y1 = lay["box"]
    y0, y1 = y0 + dy, y1 + dy
    reg = img[y0:y1, x0:x1]
    if "sh" in lay:
        s = (lay["sh"] * op)[:, :, None]
        reg[:] = reg * (1 - s) + lay["shc"] * s
    if lay["grad"]:
        t = np.linspace(0, 1, y1 - y0, dtype=np.float32)[:, None, None]
        ys = np.where(lay["a"].max(axis=1) > 0.05)[0]
        t = np.clip((np.arange(y1 - y0, dtype=np.float32)[:, None, None] - ys.min()) / max(1, ys.max() - ys.min()), 0, 1)
        col = (np.array(lay["grad"][0], np.float32) * (1 - t) + np.array(lay["grad"][1], np.float32) * t) / 255.0
    else:
        col = np.array(color, np.float32) / 255.0
    a = (lay["a"] * op)[:, :, None]
    reg[:] = reg * (1 - a) + col * a


def _centered(text, size, weight, cx, cy, italic=False, tracking=0):
    def fn(d):
        f = font(size, weight, italic)
        if tracking:
            draw_tracked(d, (cx, cy - size * 0.62), text, f, 255, tracking)
        else:
            d.text((cx, cy), text, font=f, fill=255, anchor="mm", features=["lnum", "kern"])
    return fn


@functools.lru_cache(maxsize=1)
def titles():
    T = {}
    T["wait"] = _layer(_centered("Wait.", 168, 500, int(W * 0.70), int(H * 0.44), italic=True))
    T["raw"] = _layer(_centered("Raw. Unfiltered.", 128, 500, W // 2, int(H * 0.80)), shadow=((40, 20, 6), 16, 0.62))
    T["now"] = _layer(_centered("Now taste it.", 150, 500, W // 2, int(H * 0.79), italic=True), shadow=((40, 20, 6), 20, 0.7))
    cx = int(W * 0.275)
    gold = ((233, 196, 118), (190, 138, 52))
    T["bee"] = _layer(lambda d: draw_bee(d, cx, int(H * 0.215), 74, 255, 3), grad=gold)
    T["logo"] = _layer(_centered("NECTARA", 168, 600, cx, int(H * 0.345), tracking=30), grad=gold, shadow=((30, 15, 5), 18, 0.35))
    T["rule"] = _layer(lambda d: d.line([(cx - 92, int(H * 0.452)), (cx + 92, int(H * 0.452))], fill=255, width=2), grad=gold)
    T["tag"] = _layer(_centered("Taste the whole journey.", 70, 500, cx, int(H * 0.512), italic=True),
                      shadow=((30, 15, 5), 14, 0.35))
    T["sub"] = _layer(_centered("Raw Wildflower Honey \u00b7 500 g", 31, 600, cx, int(H * 0.60), tracking=5))
    return T


def fade(n, a, b, c=None, d=None):
    """0 -> 1 between a..b, then (optionally) 1 -> 0 between c..d."""
    v = smooth((n - a) / float(b - a))
    if c is not None:
        v *= 1 - smooth((n - c) / float(d - c))
    return v


def add_titles(img, n):
    T = titles()
    if 66 <= n <= 104:
        o = fade(n, 68, 80, 95, 103)
        _put(img, T["wait"], BROWN, o * 0.94, int(round(10 * (1 - smooth((n - 68) / 14.0)))))
    if 246 <= n <= 320:
        o = fade(n, 248, 262, 306, 319)
        _put(img, T["raw"], CREAM_T, o, int(round(12 * (1 - smooth((n - 248) / 16.0)))))
    if 500 <= n < S6_START:
        o = fade(n, 501, 507, 525, 528)
        x0, y0, x1, y1 = T["now"]["box"]          # the montage swings from cream paper to dark comb:
        k = smooth((float(img[y0:y1, x0:x1].mean()) - 0.56) / 0.10)      # ink flips brown <-> cream with it
        lay = dict(T["now"], sh=T["now"]["sh"] * (1 - k))
        _put(img, lay, tuple(lerp(np.array(CREAM_T, np.float32), np.array(BROWN, np.float32), k)), o)
    if n >= 654:
        for key, t0, col, rise in (("bee", 656, None, 8), ("logo", 660, None, 12), ("rule", 672, None, 0),
                                   ("tag", 676, (236, 214, 166), 10), ("sub", 686, (208, 170, 104), 6)):
            o = fade(n, t0, t0 + 16)
            _put(img, T[key], col, o * (0.92 if key == "sub" else 1.0), int(round(rise * (1 - smooth((n - t0) / 18.0)))))


# ---- finishing ---------------------------------------------------------------------------------
@functools.lru_cache(maxsize=1)
def _vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
    return (1 - 0.24 * r ** 2.4)[:, :, None]


def finish(img, n):
    # bloom: only the hottest highlights, warm, wide and soft (no neon)
    sm = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    lum = sm.max(axis=2, keepdims=True)
    hi = np.clip((lum - 0.80) / 0.20, 0, 1) ** 1.6 * sm
    bl = 0.55 * cv2.GaussianBlur(hi, (0, 0), 7) + 0.45 * cv2.GaussianBlur(hi, (0, 0), 22)
    bl = cv2.resize(bl, (W, H), interpolation=cv2.INTER_LINEAR) * np.array([1.0, 0.93, 0.80], np.float32)
    img = 1 - (1 - img) * (1 - np.clip(0.30 * bl, 0, 1))
    img = img * _vignette()
    add_titles(img, n)
    # fine grain: luminance only, a touch coarser than one pixel, weaker in the highlights
    rng = np.random.default_rng(1000 + n)
    g = rng.standard_normal((H, W), dtype=np.float32)
    g = 0.65 * g + 0.6 * cv2.resize(rng.standard_normal((H // 2, W // 2), dtype=np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    l = img.mean(axis=2)
    img = img + (g * 0.0135 * (1.15 - 0.6 * l))[:, :, None]
    return np.clip(img, 0, 1)


def frame(n):
    return (finish(picture(n), n) * 255.0 + 0.5).astype(np.uint8)


def _job(n):
    f = frame(n)
    return n, f.tobytes(), float(f.mean()) / 255.0


# ---- outputs -----------------------------------------------------------------------------------
def encode(path, jobs=4, keep_frames=False):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
           "-r", str(FPS), "-i", "-", "-an", "-vf", "scale=out_color_matrix=bt709:out_range=tv",
           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-movflags", "+faststart", path]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    lumas = []
    if keep_frames:
        os.makedirs(os.path.join(OUT, "final"), exist_ok=True)
    import multiprocessing as mp
    with mp.Pool(jobs) as pool:
        for n, buf, lu in pool.imap(_job, range(N), chunksize=4):
            ff.stdin.write(buf)
            lumas.append(lu)
            if keep_frames:
                Image.frombuffer("RGB", (W, H), buf).save(os.path.join(OUT, "final", "nectara_%04d.png" % n))
            if n % 48 == 0:
                print("encoded", n, flush=True)
    ff.stdin.close()
    ff.wait()
    json.dump(lumas, open(os.path.join(OUT, "logs", "frame_luma.json"), "w"))
    print("WROTE", path, "frames", len(lumas), "min luma %.3f" % min(lumas), flush=True)


SHEET = [(84, "1  Wait.  0-4 s"), (150, "2  Rewind into the jar  4-9 s"), (292, "3  Raw. Unfiltered.  9-14 s"),
         (428, "4  Back to the flower  14-19 s"), (510, "5  Now taste it.  19-22 s"),
         (604, "6  The jar lands  22-27 s"), (712, "7  End card  27-30 s")]


def contact_sheet(path):
    tw, th, m, lab = 640, 360, 28, 54
    cols, rows = 4, 2
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * m, rows * (th + lab) + (rows + 1) * m + 60), (237, 228, 207))
    d = ImageDraw.Draw(sheet)
    d.text((m, m - 4), "NECTARA  \u00b7  Taste the whole journey.  \u00b7  30 s / 720 frames / 24 fps / 1920x1080",
           font=font(34, 600), fill=BROWN, features=["lnum"])
    for i, (n, label) in enumerate(SHEET):
        x = m + (i % cols) * (tw + m)
        y = 60 + m + (i // cols) * (th + lab + m)
        sheet.paste(Image.fromarray(frame(n)).resize((tw, th), Image.LANCZOS), (x, y))
        d.text((x, y + th + 8), label + "   (frame %d)" % n, font=font(30, 500), fill=BROWN, features=["lnum"])
    # last tile: palette
    x = m + 3 * (tw + m)
    y = 60 + m + (th + lab + m)
    for j, (name, col) in enumerate((("cream  #EDE4CF", (237, 228, 207)), ("honey gold  #D9920F", (217, 146, 15)),
                                     ("dark brown  #4A2E17", (74, 46, 23)), ("meadow green  #7FA650", (127, 166, 80)))):
        d.rectangle([x, y + j * 88, x + 150, y + j * 88 + 72], fill=col, outline=BROWN)
        d.text((x + 172, y + j * 88 + 16), name, font=font(32, 500), fill=BROWN, features=["lnum"])
    sheet.save(path, quality=92)
    print("WROTE", path)


CUES = [
    (0.0, 0, "START", "Scene 1 - cream paper, dipper", "Near silence, soft room tone. One slow, sticky honey stretch as the drop leaves the dipper."),
    (3.0, 72, "accent", "Drop freezes above the paper; title 'Wait.'", "Everything stops: tape-stop / air sucked out, 1 s of held breath."),
    (4.0, 96, "BOUNDARY HIT 1", "Rewind starts - drop climbs back up", "Reverse whoosh + low reversed piano/impact tail. Tape-rewind texture begins under it."),
    (5.6, 134, "accent", "Drop rejoins the dipper", "Small wet reverse 'plip'."),
    (7.0, 168, "accent", "Honey pours back into the jar", "Thick viscous pour (reversed), glass resonance as camera nears the jar."),
    (9.0, 216, "BOUNDARY HIT 2", "Through the glass into the honey -> honeycomb tunnel", "Sub drop + muffled underwater plunge, then a warm airy whoosh as the tunnel opens."),
    (10.4, 250, "accent", "Title 'Raw. Unfiltered.'", "Soft low hum of the hive rising; two gentle pulses on the two words."),
    (14.0, 336, "BOUNDARY HIT 3", "White-out at the tunnel end -> paper meadow", "Bright airy bloom / shimmer; hive hum cuts to open-air birdsong and light breeze."),
    (15.0, 360, "accent", "Ink daisies turn real, one by one (15 s, 15.7 s, 17 s)", "Three pencil-scratch-to-petal 'blooms', rising in pitch."),
    (17.0, 408, "accent", "Bee flies in backwards and lands (touch-down 18.3 s)", "Reversed wing buzz that pans right to centre and stops dead on landing."),
    (19.0, 456, "BOUNDARY HIT 4", "Freeze on the flower", "Single soft chime / heartbeat; everything else drops out."),
    (20.0, 480, "accent", "Fast-forward blur: flower, bee, comb, jar; title 'Now taste it.' at 20.9 s", "Accelerating riser + fast-forward tape scrub, bee buzz Doppler through it."),
    (22.0, 528, "BOUNDARY HIT 5", "Jar lands on the stone (impact 22.5 s)", "Flash hit, then a heavy glass-on-stone thud with a short honey splash; riser cuts off."),
    (23.0, 552, "accent", "Honey crown, comb pieces and daisies fall in", "Slow-motion splash tail, soft patter of comb and petals landing."),
    (27.0, 648, "BOUNDARY HIT 6", "End card: jar right, logo + tagline left", "Warm resolving tone / brand sting bed (leave room for music), air settles."),
    (28.75, 690, "accent", "One last drop lands in the jar", "Single clean 'plip' - the button of the spot."),
    (30.0, 720, "END", "Last frame", "Ring out ~0.5 s under the cut."),
]


def cue_sheet():
    md = ["# NECTARA - \"Rewind to the flower\" - sound design cue sheet", "",
          "30.0 s, 24 fps, 720 frames. No music has been generated for this spot; this is the timing sheet only.",
          "Boundary hits sit on the scene changes at 4 s, 9 s, 14 s, 19 s, 22 s and 27 s.", "",
          "| Time (s) | Timecode | Frame | Type | Picture | Suggested sound |", "|---|---|---|---|---|---|"]
    rows = ["time_s,timecode,frame,type,picture,suggested_sound"]
    for t, f, typ, pic, snd in CUES:
        tc = "00:00:%02d:%02d" % (f // FPS, f % FPS)
        md.append("| %.1f | %s | %d | %s | %s | %s |" % (t, tc, f, "**%s**" % typ if "HIT" in typ else typ, pic, snd))
        rows.append('%.2f,%s,%d,%s,"%s","%s"' % (t, tc, f, typ, pic, snd))
    md += ["", "Notes for the mix: keep the palette organic (glass, wood, liquid, wings, paper) - no synthetic risers "
           "louder than the foley; leave 27-30 s open for a voice-over of the tagline \"Taste the whole journey.\""]
    open(os.path.join(OUT, "sound_cue_sheet.md"), "w").write("\n".join(md) + "\n")
    open(os.path.join(OUT, "sound_cue_sheet.csv"), "w").write("\n".join(rows) + "\n")
    print("WROTE cue sheets")


def qc(path):
    """Frame count, size, rate, black frames."""
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                         "stream=nb_read_frames,width,height,r_frame_rate,codec_name,pix_fmt,duration", "-of", "json", path],
                        capture_output=True, text=True)
    st = json.loads(pr.stdout)["streams"][0]
    bd = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-vf", "blackdetect=d=0.03:pix_th=0.08", "-an", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    black = [l for l in bd.splitlines() if "black_start" in l]
    lum = json.load(open(os.path.join(OUT, "logs", "frame_luma.json")))
    rep = ["NECTARA ad QC", "file: %s (%.1f MB)" % (os.path.relpath(path, ROOT), os.path.getsize(path) / 1e6),
           "codec %s %s, %sx%s, %s fps, duration %s s" % (st["codec_name"], st["pix_fmt"], st["width"], st["height"], st["r_frame_rate"], st["duration"]),
           "frame count: %s (expected 720) -> %s" % (st["nb_read_frames"], "PASS" if int(st["nb_read_frames"]) == 720 else "FAIL"),
           "black frames (ffmpeg blackdetect): %d -> %s" % (len(black), "PASS" if not black else "FAIL"),
           "darkest frame mean luma: %.3f at frame %d" % (min(lum), lum.index(min(lum))),
           "brightest frame mean luma: %.3f at frame %d" % (max(lum), lum.index(max(lum)))]
    open(os.path.join(OUT, "qc_report.txt"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", default="")
    ap.add_argument("--encode", action="store_true")
    ap.add_argument("--keep-frames", action="store_true", help="also write the finished 1080p PNG sequence to output/final")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--cues", action="store_true")
    ap.add_argument("--qc", action="store_true")
    ap.add_argument("--allow-missing", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    ALLOW_MISSING = a.allow_missing
    os.makedirs(os.path.join(OUT, "logs"), exist_ok=True)
    mp4 = os.path.join(OUT, "nectara_ad_30s.mp4")
    if a.preview:
        os.makedirs(os.path.join(OUT, "test", "post"), exist_ok=True)
        for n in [int(x) for x in a.preview.split(",")]:
            Image.fromarray(frame(n)).save(os.path.join(OUT, "test", "post", "p_%04d.jpg" % n), quality=92)
            print("preview", n, flush=True)
    if a.encode:
        encode(mp4, a.jobs, a.keep_frames)
    if a.sheet:
        contact_sheet(os.path.join(OUT, "nectara_contact_sheet.jpg"))
    if a.cues:
        cue_sheet()
    if a.qc:
        qc(mp4)
