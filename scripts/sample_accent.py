"""Sample the shoe blue from assets/shoe_sheet.png."""
import cv2, numpy as np
im = cv2.imread("assets/shoe_sheet.png")
h, s, v = cv2.split(cv2.cvtColor(im, cv2.COLOR_BGR2HSV))
m = (h > 100) & (h < 118) & (s > 150) & (v > 60)
px = im[m].astype(np.float32)
_, lab, c = cv2.kmeans(px, 4, None, (3, 50, .5), 3, cv2.KMEANS_PP_CENTERS)
cnt = np.bincount(lab.ravel())
hx = lambda b: "#%02X%02X%02X" % tuple(int(round(float(x))) for x in b[::-1])
print("blue px", len(px), "median", hx(np.median(px, 0)))
for i in cnt.argsort()[::-1]: print(hx(c[i]), f"{cnt[i]/len(px):.0%}")
print("bolt patch", hx(np.median(im[395:415, 290:340].reshape(-1, 3), 0)))
