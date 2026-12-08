"""Assemble the Phase 2 animatic: frames + burn-in (shot #, timecode, VO/MG placeholders) + temp audio.

python3 anim/assemble_animatic.py            -> renders/animatic/MAC_animatic_v1.mp4 (960x540, 30 fps)
Missing frames are filled with a labelled grey card so timing always stays 60.000 s.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
FR = os.path.join(ROOT, "renders", "animatic", "frames")
OUTF = os.path.join(ROOT, "renders", "animatic", "burned")
AUDIO = os.path.join(HERE, "audio", "temp_audio.wav")
OUT = os.path.join(ROOT, "renders", "animatic", os.environ.get("ANIMATIC_NAME", "MAC_animatic_v1.mp4"))
W, H = 960, 540
FONT_B = os.path.join(ROOT, "assets", "fonts", "Michroma-Regular.ttf")
FONT_S = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"

SHOTS = [(1, 0, 90, "Droplet tink"), (2, 90, 210, "Macro glide + mist"), (3, 210, 300, "Tab opens"),
         (4, 300, 360, "Charge"), (5, 360, 480, "SONIC BOOM"), (6, 480, 660, "Spiral + helix"),
         (7, 660, 810, "Ice shatter"), (8, 810, 990, "Beat cuts"), (9, 990, 1200, "Liquid wave"),
         (10, 1200, 1410, "Landing"), (11, 1410, 1590, "Turntable"), (12, 1590, 1710, "Packshot"),
         (13, 1710, 1800, "End card")]
# (start, end, text, kind): VO subtitles and MG placeholders (real MG comes in Phase 3)
OVERLAYS = [
    (480, 560, 'VO: "Some drinks wake you up."', "vo"), (500, 600, "MG: WAKE", "mg"),
    (840, 885, "MG: [CLAIM 1]", "mg"), (930, 975, "MG: [CLAIM 2]", "mg"),
    (990, 1070, 'VO: "MAC breaks you through."', "vo"), (1010, 1120, "MG: BREAK THROUGH", "mg"),
    (1410, 1530, 'VO: "Feel the speed of sound. MAC. Break the barrier."', "vo"),
    (1600, 1710, 'MG: logo reveal + "Break the Barrier."', "mg"),
    (1710, 1800, "MG: Now available · [website / @handle]", "mg"),
]


def shot_of(f):
    for s in SHOTS:
        if s[1] <= f < s[2]:
            return s
    return SHOTS[-1]


def main():
    os.makedirs(OUTF, exist_ok=True)
    fb = ImageFont.truetype(FONT_B, 15); fs = ImageFont.truetype(FONT_S, 18); fm = ImageFont.truetype(FONT_B, 20)
    missing = 0; last = None
    for f in range(1800):
        p = os.path.join(FR, f"f{f:04d}.png")
        sid, s0, s1, name = shot_of(f)
        if not (os.path.exists(p) and os.path.getsize(p) > 0) and last is not None and f - last[0] <= 2 \
                and shot_of(last[0])[0] == sid:
            p = last[1]                                        # 15 fps pass: hold the previous frame
        if os.path.exists(p) and os.path.getsize(p) > 0:
            im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
            if p.endswith(f"f{f:04d}.png"):
                last = (f, p)
        else:
            missing += 1
            im = Image.new("RGB", (W, H), (96, 84, 78))
            ImageDraw.Draw(im).text((W // 2 - 140, H // 2 - 10), f"SHOT {sid} NOT RENDERED", font=fm, fill=(230, 230, 230))
        d = ImageDraw.Draw(im, "RGBA")
        d.rectangle([0, 0, W, 26], fill=(0, 0, 0, 120))
        tc = f"{f // 30 // 60:02d}:{f // 30 % 60:02d}:{f % 30:02d}"
        d.text((10, 5), f"SHOT {sid:02d} · {name}", font=fb, fill=(255, 255, 255))
        d.text((W - 250, 5), f"{tc}  ·  f{f:04d}  ·  ANIMATIC", font=fb, fill=(255, 255, 255))
        y = H - 44
        for a, b, t, kind in OVERLAYS:
            if a <= f < b:
                col = (255, 214, 170) if kind == "mg" else (255, 255, 255)
                tw = d.textlength(t, font=fs)
                d.rectangle([W / 2 - tw / 2 - 10, y - 4, W / 2 + tw / 2 + 10, y + 24], fill=(0, 0, 0, 140))
                d.text((W / 2 - tw / 2, y), t, font=fs, fill=col)
                y -= 34
        im.save(os.path.join(OUTF, f"b{f:04d}.png"))
    print("missing frames:", missing)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(OUTF, "b%04d.png")]
    if os.path.exists(AUDIO):
        cmd += ["-i", AUDIO, "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT]
    subprocess.run(cmd, check=True)
    print("WROTE", OUT)


if __name__ == "__main__":
    main()
