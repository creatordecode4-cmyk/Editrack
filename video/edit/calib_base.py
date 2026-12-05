"""Make a still that renders back to the exact master colours.
The Remotion render shifts a still's colours a little (about 5 luma levels), which shows as a jump at a cut.
This measures the shift per channel (still value -> rendered value) and writes a still that lands on the master frame.
usage: python3 edit/calib_base.py MASTER MASTER_FRAME RENDER RENDER_FRAME STILL.png   (render, run, re-render: two passes get it under 1 level)"""
import subprocess, sys
import numpy as np
from PIL import Image

def rgb(path, n):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f"select=eq(n\\,{n}),scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24",
                        '-fps_mode', 'passthrough', '-frames:v', '1', '-f', 'rawvideo', '-'], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(1080, 1920, 3).astype(float)

master, rend = rgb(sys.argv[1], int(sys.argv[2])), rgb(sys.argv[3], int(sys.argv[4]))
base = np.asarray(Image.open(sys.argv[5]).convert('RGB')).astype(float)
new = base.copy()
for c in range(3):
    b, r = base[..., c].ravel(), rend[..., c].ravel()
    xs, ys = [], []
    for v in range(256):
        m = b == v
        if m.sum() > 30: xs.append(v); ys.append(np.median(r[m]))
    ys = np.maximum.accumulate(np.array(ys)) + np.arange(len(ys)) * 1e-6
    new[..., c] = np.interp(master[..., c], ys, np.array(xs, float))
Image.fromarray(np.clip(new, 0, 255).round().astype(np.uint8)).save(sys.argv[5])
print('mean error before', round(abs(master - rend).mean(), 2))
