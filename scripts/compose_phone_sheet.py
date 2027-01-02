"""Join the five views into one sheet. Usage: compose_phone_sheet.py INDIR OUT.png"""
import sys, cv2, numpy as np
d, out = sys.argv[1:3]; r = lambda n: cv2.imread(f"{d}/{n}.png")
cv2.imwrite(out, np.vstack([np.hstack([r("front"), r("back"), r("side_l"), r("side_r")]), np.hstack([r("quarter"), r("flat")])]))
