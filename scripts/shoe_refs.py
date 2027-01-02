"""Crop the five views from assets/shoe_sheet.png -> frames/shoe/{side,front,back,top,sole}.png (4x) and mask_*.png. The star mark of the sheet lies outside every crop."""
import cv2, numpy as np, os
BOX = dict(side=(40, 280, 440, 240), front=(495, 275, 190, 245), back=(695, 275, 185, 245), top=(905, 175, 180, 430), sole=(1100, 175, 190, 430)); K = 4      # x, y, w, h in sheet pixels
if __name__ == "__main__":
    os.makedirs("frames/shoe", exist_ok=True); im = cv2.imread("assets/shoe_sheet.png")
    for n, (x, y, w, h) in BOX.items():
        c = im[y:y+h, x:x+w]; cv2.imwrite(f"frames/shoe/{n}.png", cv2.resize(c, None, fx=K, fy=K, interpolation=cv2.INTER_LANCZOS4))
