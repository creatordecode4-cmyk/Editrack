"""Phase 0: extract exact 2D layout (mm) of the DualSense from the reference photos.
Outputs ad/cache/layout.npz with masks on a 0.25 mm grid (x right, y up, origin = bbox centre).
"""
import cv2, numpy as np, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
REFS = os.path.join(HERE, '..', 'refs')
CACHE = os.path.join(HERE, 'cache'); os.makedirs(CACHE, exist_ok=True)

PXMM = 409 / 160.0           # black/red photos: 409 px == 160 mm
CX, CY = 223.5, 222.0        # bbox centre in the black/red photos
RES = 0.15                   # mm per grid cell
XMAX, YMAX = 85.8, 57.6
NX, NY = int(round(2 * XMAX / RES)), int(round(2 * YMAX / RES))
K = 0.25 / RES               # kernel sizes below were tuned at 0.25 mm cells

def warp_to_grid(img, interp=cv2.INTER_CUBIC):
    """photo px -> mm grid (row 0 = y=-YMAX, i.e. y up)."""
    # grid (i,j): x = -XMAX + (i+.5)RES ; y = -YMAX + (j+.5)RES ; px = CX + x*PXMM ; py = CY - y*PXMM
    xs = -XMAX + (np.arange(NX) + .5) * RES
    ys = -YMAX + (np.arange(NY) + .5) * RES
    mx = (CX + xs * PXMM).astype(np.float32)[None, :].repeat(NY, 0)
    my = (CY - ys * PXMM).astype(np.float32)[:, None].repeat(NX, 1)
    return cv2.remap(img, mx, my, interp, borderMode=cv2.BORDER_REPLICATE)

def smooth_mask(m, sig=1.6):
    f = cv2.GaussianBlur(m.astype(np.float32), (0, 0), sig * K)
    return f > 0.5

def fill_holes(m):
    m8 = m.astype(np.uint8)
    ff = np.pad(m8, 1).copy()
    cv2.floodFill(ff, None, (0, 0), 2)
    return (ff[1:-1, 1:-1] != 2)

def largest(m):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    return lab == (1 + np.argmax(st[1:, 4]))

def main():
    red = cv2.imread(os.path.join(REFS, 'red.jpg')); blk = cv2.imread(os.path.join(REFS, 'black.jpg'))
    R = warp_to_grid(red).astype(np.float32); B = warp_to_grid(blk).astype(np.float32)
    # --- silhouette: union of both photos' non-white pixels (they are registered to < 1 px)
    def nonwhite(I):
        return (I.min(axis=2) < 215)
    S = largest(fill_holes(smooth_mask(nonwhite(R) & nonwhite(B), 2.0)))
    # symmetrise (the product is mirror-symmetric; averages out JPEG noise)
    S = largest(smooth_mask((S.astype(np.float32) + S[:, ::-1].astype(np.float32)) / 2 > 0.49, 2.0))
    # --- coloured shell region from the red photo: strongly red pixels
    b, g, r = R[..., 0], R[..., 1], R[..., 2]
    redm = (r > 70) & (r > 1.7 * g) & (r > 1.5 * b)
    redm = smooth_mask(redm, 1.2)
    C = fill_holes(cv2.morphologyEx(redm.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)) > 0) & S
    C = smooth_mask((C.astype(np.float32) + C[:, ::-1].astype(np.float32)) / 2 > 0.49, 2.0) & S
    # --- light bar strips from the black photo: saturated blue
    b, g, r = B[..., 0], B[..., 1], B[..., 2]
    LB = (b > 110) & (b > 1.6 * r) & (b > 1.5 * g)
    LB = smooth_mask(LB | LB[:, ::-1], 1.0)
    np.savez_compressed(os.path.join(CACHE, 'layout.npz'), S=S, C=C, LB=LB, RES=RES, XMAX=XMAX, YMAX=YMAX)
    # debug picture
    dbg = np.zeros((NY, NX, 3), np.uint8)
    dbg[S] = (60, 60, 60); dbg[C] = (40, 40, 200); dbg[LB] = (255, 120, 0)
    cv2.imwrite(os.path.join(CACHE, 'layout_debug.png'), dbg[::-1])
    ys, xs = np.where(S)
    print('silhouette mm: x', -XMAX + xs.min() * RES, -XMAX + (xs.max() + 1) * RES, 'y', -YMAX + ys.min() * RES, -YMAX + (ys.max() + 1) * RES)
    ys, xs = np.where(LB)
    print('lightbar mm: x', -XMAX + xs.min() * RES, -XMAX + xs.max() * RES, 'y', -YMAX + ys.min() * RES, -YMAX + ys.max() * RES, 'cells', LB.sum())

if __name__ == '__main__':
    main()
