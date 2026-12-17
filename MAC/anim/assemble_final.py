"""Final assembler: frames + MG text layer + mastered audio -> delivery MP4s (no debug overlay).

python3 anim/assemble_final.py --aspect 16x9                 -> clean 1920x1080 30 fps H.264
python3 anim/assemble_final.py --aspect 16x9 --preview       -> same + debug overlay (shot, timecode, frame, safe areas)
python3 anim/assemble_final.py --aspect 9x16                 -> clean 1080x1920 (reframed by crop until the 9:16 renders exist)

--frames DIR picks the source frames (fNNNN.png). Default: renders/final/frames_16x9 (or _9x16) if it holds
frames, else the animatic frames (renders/animatic/frames), which are 480x270 and only serve as a pipeline test.
Missing frames hold the previous frame of the same shot (15 fps pass), else a neutral card.
The debug overlay is drawn ONLY with --preview; the clean files carry nothing but the picture and the MG copy.
--grade (default ON) / --no-grade: natural filmic finishing grade (grade_frame) applied to the RGB picture BEFORE
the MG layer, so the MG text colours are never touched.
MG layer: anim/mg_v2.py (Phase 5 v2: text lanes per aspect, every word on the 128 BPM grid, title-safe).
--matte DIR (default renders/final/matte_<aspect>, used only if it exists): can matte frames (sNN_fFFFF.png or
fFFFF.png, RGBA from run_shot.py --matte). For MG blocks flagged can_front (BREAK / THROUGH in shot 9) the can's
pixels are laid back over the text, so the can flies in front of the word.
--lens (default ON) / --no-lens: real-camera lens finishing (lens_frame, LENS dict: lateral chromatic aberration,
natural vignette, 2 % luma film grain seeded by frame number) at output resolution, after the grade and before the
MG layer, so the text stays clean and sharp.
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import mg_v2  # noqa: E402
FONT_HEAD = os.path.join(ROOT, "assets", "fonts", "Michroma-Regular.ttf")
AUDIO = os.path.join(HERE, "audio", "mac_audio_v2.wav")
FPS, NF = 30, 1800
BEAT_F = 30 * 60 / 128                      # 14.0625 frames


def beat(k):
    """Frame of grid beat k (beat 0 = drop, f361)."""
    return int(round(361 + k * BEAT_F))


SHOTS = [(1, 0, 90, "Droplet tink", 0.45), (2, 90, 210, "Macro glide + mist", 0.50),
         (3, 210, 300, "Tab opens", 0.58), (4, 300, 360, "Charge", 0.50), (5, 360, 480, "SONIC BOOM", 0.50),
         (6, 480, 660, "Spiral + helix", 0.50), (7, 660, 810, "Ice shatter", 0.47), (8, 810, 990, "Beat cuts", 0.62),
         (9, 990, 1200, "Liquid wave", 0.50), (10, 1200, 1410, "Landing", 0.50), (11, 1410, 1590, "Turntable", 0.50),
         (12, 1590, 1710, "Packshot", 0.50), (13, 1710, 1800, "End card", 0.68)]

# MG copy, timing and lanes live in anim/mg_v2.py (SPEC / LANES).


# ------------------------------------------------------------------ finishing grade (picture only, before MG)
# Natural, filmic, not oversaturated. Works on the display-referred frame (already Khronos PBR Neutral):
#   1. gentle hue-preserving S-curve on luma (soft toe / shoulder, pivot at mid-grey)
#   2. saturation x0.92, extra desaturation toward the highlights (like film shoulders)
#   3. a whisper of warmth in the highlights only; shadows stay neutral
#   4. gamut guard: chroma is scaled back per pixel so no channel ever clips; black floor / white ceiling
#      keep the blacks from crushing and the whites from going flat 255.
GRADE = dict(contrast=0.22, pivot=0.45, steep=6.0, floor=0.010, ceil=0.988,
             sat=0.92, hl_desat=0.30, warm=(0.010, 0.002, -0.010))


def _smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def grade_frame(rgb, g=GRADE):
    """rgb: HxWx3 uint8 (or float 0..1) -> graded array of the same dtype."""
    is8 = rgb.dtype == np.uint8
    x = rgb.astype(np.float32) / 255.0 if is8 else rgb.astype(np.float32)
    y = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)                 # Rec.709 luma
    a, p = g["steep"], g["pivot"]
    sig = lambda v: 1.0 / (1.0 + np.exp(-a * (v - p)))
    s0, s1 = sig(0.0), sig(1.0)
    s_curve = (sig(y) - s0) / (s1 - s0)                                     # 0->0, 1->1, slow at both ends
    y2 = y + g["contrast"] * (s_curve - y)                                  # gentle blend = monotonic S
    y2 = g["floor"] + y2 * (g["ceil"] - g["floor"])
    chroma = x - y[..., None]
    k = g["sat"] * (1.0 - g["hl_desat"] * _smooth(0.62, 1.0, y2))
    d = chroma * k[..., None] + _smooth(0.5, 1.0, y2)[..., None] * np.array(g["warm"], np.float32)
    lo, hi = g["floor"], g["ceil"]
    with np.errstate(divide="ignore", invalid="ignore"):
        up = np.where(d > 1e-6, (hi - y2[..., None]) / d, np.inf)
        dn = np.where(d < -1e-6, (y2[..., None] - lo) / -d, np.inf)
    t = np.clip(np.minimum(up, dn).min(axis=-1), 0.0, 1.0)                 # gamut guard: never clip
    out = np.clip(y2[..., None] + d * t[..., None], 0.0, 1.0)
    return (out * 255.0 + 0.5).astype(np.uint8) if is8 else out


def grade_image(im):
    return Image.fromarray(grade_frame(np.asarray(im.convert("RGB"))))


# ------------------------------------------------------------------ lens finishing (picture only, after grade, before MG)
# Real-camera finishing at the OUTPUT resolution (so grain and fringes have the same pixel size in 16:9 and 9:16).
# All sizes are given "at 1080p" and scale with the short side (u = min(W, H) / 1080).
#   1. lateral chromatic aberration: R magnified, B minified about the centre; R-B separation grows as (r/rc)^ca_pow,
#      ca_px at the far corner (rc = centre-to-corner radius), ~0.06 px at the edge of the middle third -> no fringes there
#   2. natural vignette: cos^4-style falloff g = 1/(1+a r^2)^2, (1 - vig) at the far corners; smooth, no ring
#   3. film grain: monochrome (luma) gaussian grain, softened by a ~grain_soft px blur (correlation ~1.3 px), reseeded
#      every frame (seed + frame -> repeatable), std grain_std of full scale in the mid-tones, weighted by
#      (4 y (1-y))^grain_pow so deep shadows and highlights get less.
LENS = dict(ca_px=0.8, ca_pow=2.0,                 # R-B separation in px at the far corners (1080p), radial profile
            vig=0.12,                              # 12 % darker in the far corners
            grain_std=0.020, grain_soft=0.65,      # 2 % std in the mid-tones; blur sigma in px (1080p)
            grain_pow=0.6, seed=1337)
_LENS_CACHE = {}
_LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def _lens_geom(W, H, L):
    key = (W, H, L["ca_px"], L["ca_pow"], L["vig"])
    g = _LENS_CACHE.get(key)
    if g is not None:
        return g
    u = min(W, H) / 1080.0
    cx, cy = (W - 1) / 2.0, (H - 1) / 2.0
    xx = (np.arange(W, dtype=np.float32) - cx)[None, :]
    yy = (np.arange(H, dtype=np.float32) - cy)[:, None]
    rc = np.sqrt(cx * cx + cy * cy)
    rn = np.sqrt(xx * xx + yy * yy) / rc                                # 0 centre .. 1 far corner
    # each of R and B moves half the R-B separation radially: |d| = 0.5 ca_px u rn^ca_pow (R out, B in, G fixed).
    # Output R at p samples the source at p - d (toward the centre, = magnified), B at p + d.
    dmag = 0.5 * L["ca_px"] * u * rn ** (L["ca_pow"] - 1.0) / rc        # |d| per unit of radius
    wx = np.ascontiguousarray(dmag * np.abs(xx), np.float32)             # |dx|, |dy| <= ~0.5 px -> 2-tap linear
    wy = np.ascontiguousarray(dmag * np.abs(yy), np.float32)
    a = (1.0 - L["vig"]) ** -0.5 - 1.0                                   # g(rn=1) = 1 - vig
    vig = (1.0 / (1.0 + a * rn * rn) ** 2).astype(np.float32)
    g = dict(u=u, wx=wx, wy=wy, mx=int(np.ceil(cx)), my=int(np.ceil(cy)), vig=vig)
    _LENS_CACHE[key] = g
    return g


def _ca_channel(c, g, inward):
    """Radial sub-pixel resample of one channel (2-tap linear interpolation along x, then y).
    inward=True samples toward the centre (channel magnified), False away from it (minified)."""
    c = np.ascontiguousarray(c)
    wx, wy, m, n = g["wx"], g["wy"], g["mx"], g["my"]
    o = c.copy()                                                         # x pass (columns)
    if inward:   # left half samples the +1 neighbour, right half the -1 neighbour
        o[:, :m] += wx[:, :m] * (c[:, 1:m + 1] - c[:, :m])
        o[:, m:] += wx[:, m:] * (c[:, m - 1:-1] - c[:, m:])
    else:
        o[:, 1:m] += wx[:, 1:m] * (c[:, :m - 1] - c[:, 1:m])
        o[:, m:-1] += wx[:, m:-1] * (c[:, m + 1:] - c[:, m:-1])
    c, o = o, o.copy()                                                   # y pass (rows)
    if inward:
        o[:n] += wy[:n] * (c[1:n + 1] - c[:n])
        o[n:] += wy[n:] * (c[n - 1:-1] - c[n:])
    else:
        o[1:n] += wy[1:n] * (c[:n - 1] - c[1:n])
        o[n:-1] += wy[n:-1] * (c[n + 1:] - c[n:-1])
    return o


def _soft_noise(rng, H, W, sigma):
    """Unit-std, near-gaussian grain: two uniform byte fields summed (triangular), then a separable 3-tap blur
    (kernel variance 2k = sigma^2 -> ~1.3 px correlation at sigma 0.65). Much faster than standard_normal."""
    n = np.frombuffer(rng.bytes(H * W), np.uint8).reshape(H, W).astype(np.float32)
    n += np.frombuffer(rng.bytes(H * W), np.uint8).reshape(H, W)
    n -= 255.0
    k = min(0.33, 0.5 * sigma * sigma)
    for ax in (0, 1):
        s = np.moveaxis(n, ax, 0)
        o = s * (1 - 2 * k)
        o[1:] += k * s[:-1]
        o[:-1] += k * s[1:]
        o[0] += k * s[0]
        o[-1] += k * s[-1]
        n = np.moveaxis(o, 0, ax)
    # var(triangular sum) = 2 (256^2 - 1) / 12; each blur pass scales the variance by (1-2k)^2 + 2k^2
    return n * np.float32(1.0 / (np.sqrt(2 * (256 ** 2 - 1) / 12.0) * ((1 - 2 * k) ** 2 + 2 * k * k)))


def lens_frame(rgb, f, L=LENS):
    """rgb: HxWx3 uint8 at output resolution, f: frame number (grain seed) -> uint8, same shape."""
    H, W = rgb.shape[:2]
    g = _lens_geom(W, H, L)
    x = rgb.astype(np.float32)
    x *= np.float32(1.0 / 255.0)
    if L["ca_px"] > 0:
        x[..., 0] = _ca_channel(x[..., 0], g, inward=True)                # R magnified (fringe outward)
        x[..., 2] = _ca_channel(x[..., 2], g, inward=False)               # B minified
    if L["vig"] > 0:
        x *= g["vig"][..., None]
    if L["grain_std"] > 0:
        n = _soft_noise(np.random.default_rng(L["seed"] + int(f)), H, W, L["grain_soft"] * g["u"])
        y = x @ _LUMA
        w = y * (1.0 - y)
        w *= 4.0
        np.clip(w, 0.0, 1.0, out=w)
        w **= L["grain_pow"]
        w *= n
        w *= L["grain_std"]
        x += w[..., None]                                                # mono (luma) grain, same on R, G, B
    x *= 255.0
    x += 0.5
    np.clip(x, 0.0, 255.0, out=x)
    return x.astype(np.uint8)


def lens_image(im, f, L=LENS):
    return Image.fromarray(lens_frame(np.asarray(im.convert("RGB")), f, L))


def shot_of(f):
    for s in SHOTS:
        if s[1] <= f < s[2]:
            return s
    return SHOTS[-1]


def load_matte(mdir, f, sid, size, crop=None):
    """Alpha of the can matte for frame f as float HxW at the output size, or None."""
    if not mdir:
        return None
    for name in (f"s{sid:02d}_f{f:04d}.png", f"f{f:04d}.png"):
        p = os.path.join(mdir, name)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            m = Image.open(p)
            a = m.getchannel("A") if m.mode in ("RGBA", "LA") else m.convert("L")
            if crop:
                a = a.crop(crop)
            a = a.resize(size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(0.6 * min(size) / 1080))
            return np.asarray(a, np.float32)[..., None] / 255.0
    return None


def can_front(f):
    return any(b.get("can_front") and b["t_in"] - 4 <= f < b["t_out"] for b in mg_v2.SPEC)


def debug_overlay(im, f, vertical):
    W, H = im.size
    u = (H if not vertical else W) / 1080
    d = ImageDraw.Draw(im, "RGBA")
    fb = ImageFont.truetype(FONT_HEAD, int(22 * u))
    sid, _, _, name, _ = shot_of(f)
    d.rectangle([0, 0, W, int(40 * u)], fill=(0, 0, 0, 130))
    tc = f"{f // 30 // 60:02d}:{f // 30 % 60:02d}:{f % 30:02d}"
    d.text((int(14 * u), int(9 * u)), f"SHOT {sid:02d} {name}", font=fb, fill=(255, 255, 255))
    d.text((W - int(14 * u), int(9 * u)), f"{tc} f{f:04d} PREVIEW", font=fb, fill=(255, 255, 255), anchor="ra")
    for frac, col in ((0.05, (120, 200, 255, 110)), (0.10, (255, 200, 120, 130))):   # action / title safe
        d.rectangle([W * frac, H * frac, W * (1 - frac), H * (1 - frac)], outline=col, width=max(1, int(2 * u)))
    lanes = [b["id"] for b in mg_v2.SPEC if b["t_in"] <= f < b["t_out"]]
    if lanes:
        d.text((int(14 * u), H - int(36 * u)), "MG lane: " + " / ".join(lanes), font=fb,
               fill=(255, 214, 170))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aspect", choices=["16x9", "9x16"], default="16x9")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--frames")
    ap.add_argument("--out")
    ap.add_argument("--matte")
    ap.add_argument("--crf", type=int, default=17)
    ap.add_argument("--range", nargs=2, type=int, default=[0, NF])
    ap.add_argument("--grade", action=argparse.BooleanOptionalAction, default=True,
                    help="natural filmic finishing grade before the MG layer (default on; --no-grade = raw renders)")
    ap.add_argument("--lens", action=argparse.BooleanOptionalAction, default=True,
                    help="lens finishing after the grade, before the MG layer: chromatic aberration, vignette, "
                         "2%% film grain (default on; --no-lens = off)")
    a = ap.parse_args()
    vertical = a.aspect == "9x16"
    W, H = (1080, 1920) if vertical else (1920, 1080)
    fr = a.frames or os.path.join(ROOT, "renders", "final", f"frames_{a.aspect}")
    if not (os.path.isdir(fr) and os.listdir(fr)):
        fr = os.path.join(ROOT, "renders", "animatic", "frames")
    # 9:16 output from landscape frames (no 9:16 renders yet): crop a 9:16 window per shot (decided per frame below)
    out = a.out or os.path.join(ROOT, "renders", "final",
                                f"MAC_60s_{a.aspect}{'_PREVIEW' if a.preview else ''}.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    mg = mg_v2.MG(W, H, vertical)
    mdir = a.matte or os.path.join(ROOT, "renders", "final", f"matte_{a.aspect}")
    if not os.path.isdir(mdir):
        mdir = None
    n_matte = 0
    f0, f1 = a.range
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-framerate", str(FPS), "-i", "pipe:0"]
    if os.path.exists(AUDIO):
        cmd += ["-ss", f"{f0 / FPS:.6f}", "-t", f"{(f1 - f0) / FPS:.6f}", "-i", AUDIO,
                "-c:a", "aac", "-b:a", "320k", "-ar", "48000"]
    cmd += ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-profile:v", "high", "-crf", str(a.crf),
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-r", str(FPS), "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    last, missing = None, 0
    for f in range(f0, f1):
        path = os.path.join(fr, f"f{f:04d}.png")
        sid = shot_of(f)[0]
        if not (os.path.exists(path) and os.path.getsize(path) > 0):
            if last is not None and f - last[0] <= 2 and shot_of(last[0])[0] == sid:
                path = last[1]
            else:
                path = None
        if path:
            src = Image.open(path).convert("RGB")
            if path.endswith(f"f{f:04d}.png"):
                last = (f, path)
        else:
            missing += 1
            src = Image.new("RGB", (W, H), (110, 96, 88))
        crop = None
        if vertical and src.size[0] > src.size[1]:          # landscape source -> 9:16 window per shot
            sw, sh = src.size
            cw = sh * 9 / 16
            cx = shot_of(f)[4] * sw
            x0 = min(max(cx - cw / 2, 0), sw - cw)
            crop = (int(x0), 0, int(x0 + cw), sh)
            src = src.crop(crop)
        if a.grade:                                         # pointwise: grade at source res (cheaper), before MG
            src = grade_image(src)
        im = src.resize((W, H), Image.LANCZOS) if src.size != (W, H) else src
        if a.lens:                                          # at output res (grain/CA pixel size), before MG text
            im = lens_image(im, f)
        pic = im
        im = mg.draw(im, f)
        if mdir and can_front(f):                           # can in front of the word (option B)
            m = load_matte(mdir, f, sid, (W, H), crop)
            if m is not None:
                n_matte += 1
                im = Image.fromarray((np.asarray(pic, np.float32) * m
                                      + np.asarray(im, np.float32) * (1 - m) + 0.5).astype(np.uint8))
        if a.preview:
            im = debug_overlay(im, f, vertical)
        p.stdin.write(im.tobytes())
        if f % 150 == 0:
            print(f"  f{f}", flush=True)
    p.stdin.close()
    p.wait()
    print(f"WROTE {out}  (source {fr}, missing {missing}, can-matte frames {n_matte}, grade {'on' if a.grade else 'off'}, "
          f"lens {'on' if a.lens else 'off'})")


if __name__ == "__main__":
    main()
