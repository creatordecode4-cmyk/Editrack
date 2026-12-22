"""Flatten the real label out of the supplied jar image. No text or art is redrawn:
pixels are perspective-corrected, enlarged and edge-sharpened. Plain purple margins are
levelled, and the small plain corner hidden by the honeycomb is filled with label colour."""
import cv2, numpy as np, sys, os
src, out = sys.argv[1], sys.argv[2]
im = cv2.bilateralFilter(cv2.imread(src)[:, :, :3], 5, 22, 1.2)
S = 8; W, H = 378, 372
q = np.float32([[190.2,668.2],[566.8,668.2],[565.8,1038.5],[190.6,1038.5]])
M = cv2.getPerspectiveTransform(q, np.float32([[0,0],[W*S,0],[W*S,H*S],[0,H*S]]))
a = cv2.warpPerspective(im, M, (W*S, H*S), flags=cv2.INTER_CUBIC).astype(np.float32)
a = cv2.GaussianBlur(a, (0, 0), 2.4)
b = cv2.GaussianBlur(a, (0, 0), 7); lo = cv2.erode(a, np.ones((9, 9))); hi = cv2.dilate(a, np.ones((9, 9)))
a = np.clip(a + 1.1*(a-b), lo, hi)                   # unsharp, clamped so it cannot ring
a = cv2.GaussianBlur(a, (0, 0), 1.2)
X = lambda v: int(v*2.5)
# corner under the comb: dark green panel / purple margin, both flat colour here
g = np.median(a[X(1000):X(1080), X(1092):X(1114)].reshape(-1, 3), 0)
xs = np.arange(a.shape[1])[None]
poly = np.int32([[X(888),X(1190)],[X(915),X(1157)],[X(1000),X(1156)],[X(1040),X(1150)],[X(1062),X(1147)],
                 [X(1082),X(1131)],[X(1124),X(1108)],[X(1124),X(1190)]])
fade = np.zeros(a.shape[:2], np.float32); cv2.fillPoly(fade, [poly], 1.); fade = cv2.GaussianBlur(fade, (0, 0), 2)[..., None]
a = a*(1-fade) + g*fade
# plain purple margins: same colour across, taken next to the artwork (keeps the white rules)
col = np.median(a[:, X(62):X(82)], axis=1)
col[X(1172):] = col[X(1168)]; col[:X(8)] = col[X(9)]
art0, art1 = X(87.5), X(1123.5)
fl = np.clip((art0-6-xs)/14., 0, 1)[..., None]; fr = np.clip((xs-art1-2)/6., 0, 1)[..., None]
a = a*(1-fl) + col[:, None]*fl; a = a*(1-fr) + col[:, None]*fr
# level the uneven photo lighting on plain purple only (sun glow, art and text stay untouched)
P0 = np.median(a[X(120):X(170), X(300):X(700)].reshape(-1, 3), 0)
d = np.abs(a-P0).max(2, keepdims=True); w = np.clip((48-d)/24., 0, 1)
gx, gy = (xs-X(384))/X(150), (np.arange(a.shape[0])[:, None]-X(365))/X(150)
w *= np.clip((np.sqrt(gx**2+gy**2)-1)/.25, 0, 1)[..., None]
a = a*(1-w) + P0*w
a = np.clip(a, 0, 255).astype(np.uint8)[X(7):X(1184)]
cv2.imwrite(os.path.join(out, "label_flat.png"), a); print(a.shape)
