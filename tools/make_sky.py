"""HDRI (Poly Haven, CC0) -> compact display-range equirect used by the sky dome. usage: make_sky.py in.hdr out.webp"""
import sys, cv2, numpy as np
from PIL import Image
a = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED)[..., ::-1]; l = a @ [.21, .72, .07]; print('size', a.shape, 'pct', np.percentile(l, [1, 25, 50, 75, 95, 99.9])); k = np.percentile(l[: a.shape[0] // 2], 60)
x = np.clip(a / k * .55, 0, None); x = x / (1 + np.clip(x - .6, 0, None)); Image.fromarray((np.clip(x, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(sys.argv[2], quality=84)
