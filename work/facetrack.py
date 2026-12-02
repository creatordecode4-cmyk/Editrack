"""Track the speaker's face so the crop inside the speaker card can follow it.
Output: facetrack.json {"fps": 2, "cx": [...], "cy": [...], "size": [...]} normalised 0..1 (size = face height / frame height)."""
import json
import subprocess
import sys

import cv2
import numpy as np

src, out = sys.argv[1], sys.argv[2]
FPS = 2
W, H = 640, 360
proc = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'fps={FPS},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE)
det = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
raw = []
while True:
    buf = proc.stdout.read(W * H)
    if len(buf) < W * H:
        break
    img = np.frombuffer(buf, np.uint8).reshape(H, W)
    faces = det.detectMultiScale(img, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
    if len(faces):
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
        raw.append(((x + w / 2) / W, (y + h / 2) / H, h / H))
    else:
        raw.append(None)
n = len(raw)
found = sum(r is not None for r in raw)
arr = np.full((n, 3), np.nan)
for i, r in enumerate(raw):
    if r:
        arr[i] = r
idx = np.arange(n)
for c in range(3):
    ok = ~np.isnan(arr[:, c])
    arr[:, c] = np.interp(idx, idx[ok], arr[ok, c])
# median (kills outliers) then a wide gaussian (slow, cinematic follow)
def smooth(v, med=7, sigma=5.0):
    pad = med // 2
    vp = np.pad(v, pad, mode='edge')
    v = np.array([np.median(vp[i:i + med]) for i in range(len(v))])
    r = int(sigma * 3)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(v, r, mode='edge'), k, mode='valid')
sm = np.stack([smooth(arr[:, c]) for c in range(3)], axis=1)
json.dump({'fps': FPS, 'cx': [round(float(x), 4) for x in sm[:, 0]], 'cy': [round(float(x), 4) for x in sm[:, 1]], 'size': [round(float(x), 4) for x in sm[:, 2]]}, open(out, 'w'))
print('samples', n, 'detected', found, 'cx range', sm[:, 0].min().round(3), sm[:, 0].max().round(3), 'cy range', sm[:, 1].min().round(3), sm[:, 1].max().round(3), 'size', sm[:, 2].min().round(3), sm[:, 2].max().round(3))
