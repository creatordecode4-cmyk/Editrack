"""Left-to-right viewport wipe: final render -> clay + wireframe of the same frame.
Usage: python wipe.py render.png clay.png wire.png progress(0..1) out.png
"""
import sys
import numpy as np
from PIL import Image

def wipe(render, clay, wire, p):
    r = np.asarray(render.convert('RGB')).astype(np.float32)
    size = render.size
    c = np.asarray(clay.convert('RGB').resize(size, Image.BICUBIC)).astype(np.float32)
    wr = np.asarray(wire.convert('RGBA').resize(size, Image.BICUBIC)).astype(np.float32)
    al = wr[..., 3:4] / 255 * 0.85
    cw = c * (1 - al) + wr[..., :3] * al
    h, w, _ = r.shape
    edge = p * (w + 40) - 20
    x = np.arange(w, dtype=np.float32)[None, :, None]
    m = np.clip((edge - x) / 6 + 0.5, 0, 1)            # 1 = clay side (left of edge)
    out = r * (1 - m) + cw * m
    line = np.exp(-((x - edge) / 2.2) ** 2) * 0.9          # thin bright scan line
    glow = np.exp(-((x - edge) / 22) ** 2) * 0.18
    out = out + (line + glow) * np.array([255, 236, 205])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

if __name__ == '__main__':
    p = float(sys.argv[4]); p = p * p * (3 - 2 * p)
    wipe(Image.open(sys.argv[1]), Image.open(sys.argv[2]), Image.open(sys.argv[3]), p).save(sys.argv[5], quality=95)
