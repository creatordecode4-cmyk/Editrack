"""Cut Sam out of the freeze at source 3.5 s (renders/table/0105.png) and rebuild the room behind him.
Usage: cut_sam.py [--plate]  (--plate: keep the cutout, only redo the room)
-> frames/c/sam.npy (float BGRA, 0-1 display values, NOT premultiplied) and frames/c/clean.png"""
import cv2, numpy as np, os, sys
from pymatting import estimate_alpha_cf, estimate_foreground_ml
os.makedirs("frames/c", exist_ok=True); im = cv2.imread("renders/table/0105.png"); H, W = im.shape[:2]
HEAD = [(366,794),(360,775),(352,755),(346,740),(345,727),(349,712),(352,692),(365,681),(369,664),(387,660),(397,647),(417,642),(430,636),(450,633),(465,637),(476,648),(490,647),(507,654),(522,667),(532,680),(540,702),(539,717),(540,740),(539,754)]
BODY = [(542,765),(544,800),(541,815),(565,811),(590,806),(612,805),(637,806),(665,820),(695,845),(720,874),(737,905),(757,932),(783,953),(807,985),(830,1022),(843,1052),(847,1077),(838,1100),(818,1127),(792,1153),(783,1167),(757,1190),(740,1200),(710,1212),(688,1228),(667,1252),(643,1267),(620,1287),(597,1305),(581,1325),(570,1323),(556,1321),(553,1308),(555,1302),(543,1299),(537,1289),(546,1275),(553,1266),(543,1260),(520,1263),(497,1262),(480,1257),(450,1256),(433,1249),(400,1248),(336,1246),(339,1217),(338,1197),(332,1173),(323,1155),(317,1146),(318,1138),(325,1133),(325,1120),(321,1109),(315,1099),(313,1080),(317,1033),(320,1003),(330,982),(347,963),(363,943),(387,917),(389,903),(407,892),(420,881),(410,862),(402,853),(393,844),(385,841),(372,825),(366,805)]
HOLES = [[(423,1149),(440,1138),(457,1152),(483,1172),(507,1190),(490,1195),(457,1205),(423,1215),(400,1213),(412,1187),(418,1167)],
         [(708,1038),(727,1041),(737,1054),(752,1058),(738,1080),(720,1117),(697,1147),(667,1173),(640,1199),(620,1210),(599,1220),(602,1200),(620,1183),(643,1147),(660,1113),(680,1083)]]
sm = lambda p: np.int32(np.float64(p)*16)
m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [sm(HEAD + BODY)], 255, cv2.LINE_AA, 4)
for h in HOLES: cv2.fillPoly(m, [sm(h)], 0, cv2.LINE_AA, 4)
hard = (m > 127).astype(np.uint8); E = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
hair = np.zeros_like(m); cv2.polylines(hair, [np.int32(HEAD)], False, 255, 34); hair[790:] = 0
fg = np.where(hair > 0, cv2.erode(hard, E(11)), cv2.erode(hard, E(4))); bg = np.where(hair > 0, cv2.dilate(hard, E(12)), cv2.dilate(hard, E(4))) == 0
x0, y0, x1, y1 = 270, 580, 900, 1370; tri = np.full((H, W), .5); tri[fg > 0] = 1; tri[bg] = 0
if "--plate" not in sys.argv:
  c = im[y0:y1, x0:x1, ::-1]/255.; a = estimate_alpha_cf(c, tri[y0:y1, x0:x1], laplacian_kwargs={"epsilon": 1e-5})
  # away from hair the traced edge is trusted, the matte may only soften it
  g = cv2.GaussianBlur(hard.astype(np.float32), (0, 0), 1.3)[y0:y1, x0:x1]; hm = cv2.GaussianBlur((hair > 0).astype(np.float32), (0, 0), 6)[y0:y1, x0:x1]
  a = np.clip((a - .06)/.9, 0, 1); a = hm*a + (1 - hm)*np.clip(.5*a + .5*g, 0, 1)*(g > .02); a = np.clip(a, 0, 1)
  F = estimate_foreground_ml(c, a)
  out = np.zeros((H, W, 4), np.float32); out[..., :3] = im/255.; out[y0:y1, x0:x1, :3] = F[..., ::-1]; out[y0:y1, x0:x1, 3] = a; np.save("frames/c/sam.npy", out)
out = np.load("frames/c/sam.npy")
# room behind him: patch the hole from its surroundings, coarse to fine, with the wall and curtain running straight down
hole = cv2.dilate((out[..., 3] > .02).astype(np.uint8), E(3))                                       # only what he hides: everything else stays real
s = 4; lo = cv2.resize(im, (W//s, H//s), interpolation=cv2.INTER_AREA); lh = (cv2.resize(hole.astype(np.float32), (W//s, H//s), interpolation=cv2.INTER_AREA) > 0).astype(np.uint8); r = cv2.inpaint(lo, lh*255, 9, cv2.INPAINT_TELEA).astype(np.float32)
top = np.array([np.argmax(hole[:, x]) if hole[:, x].any() else -1 for x in range(W)]); ext = im.astype(np.float32).copy()
for x in range(W):
    if top[x] > 20: ext[top[x]:, x] = im[top[x]-16:top[x]-2, x].mean(0)
up = cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC); yy = np.arange(H)[:, None, None]; wv = np.clip((1000 - yy)/120., 0, 1); fill = wv*cv2.GaussianBlur(ext, (0, 0), 3) + (1 - wv)*up
e = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 1.5)[..., None]; cl = im*(1 - np.maximum(e, hole[..., None])) + fill*np.maximum(e, hole[..., None])
n = np.random.default_rng(1).standard_normal((H, W, 1)).astype(np.float32); cv2.imwrite("frames/c/clean.png", np.uint8(np.clip(cl + n*.8*hole[..., None], 0, 255)))
