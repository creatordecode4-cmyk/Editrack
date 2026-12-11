"""Extract QA frames from the rendered MP4 and overlay the 120 px safe margin + 3x3 grid."""
import subprocess, sys
from PIL import Image, ImageDraw
root = sys.argv[1]
mp4 = f"{root}/out/gemini_sales_ad_30s_16x9.mp4"
times = {"01s": 1.0, "04s": 4.0, "10s": 10.0, "15s": 15.0, "18s": 18.0, "24s": 24.0, "29s": 29.0,
         "peak_panel_13.1s": 13.1, "peak_click_17.93s": 17.93, "peak_pill1_22.5s": 22.5,
         "peak_pill2_23.33s": 23.33, "peak_pill3_24.0s": 24.0, "peak_cta_27.1s": 27.1, "peak_logo_9.83s": 9.83}
import os; os.makedirs(f"{root}/out/qa", exist_ok=True)
for name, t in times.items():
    raw = f"{root}/out/qa/{name}_raw.png"
    # frame-accurate: select by frame number (t*30)
    n = int(round(t * 30))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-vf", f"select=eq(n\\,{n})", "-vframes", "1", raw], check=True)
    im = Image.open(raw).convert("RGB"); d = ImageDraw.Draw(im)
    d.rectangle((120, 120, 1800, 960), outline=(255, 60, 60), width=2)
    for k in (1, 2):
        d.line((640 * k, 0, 640 * k, 1080), fill=(255, 255, 0), width=1)
        d.line((0, 360 * k, 1920, 360 * k), fill=(255, 255, 0), width=1)
    im.save(f"{root}/out/qa/{name}.png")
print("ok")
