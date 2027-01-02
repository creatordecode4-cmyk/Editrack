"""Mia's glass notifications for part A: texts, timing, motion, artwork and the glass itself. Used by comp_part_a.py. Run it once to draw the artwork."""
import numpy as np, cv2, os
MSG = [dict(f=8, text="Where are you?"), dict(f=35, text="What time will you get here?"), dict(f=62, text="How much longer??"), dict(f=84, text="You're late.")]
for k_, m_ in enumerate(MSG): m_.update(w=856, h=164, y=511) if k_ < 3 else m_.update(w=856, h=200, y=527)                   # size of each pill (px) and its height on the screen
XC, UP = 520, 174                                              # centre of the safe area (x 80-960); how far an old one moves up
IN, END, OUT = 7, 112, 7                                       # fade-in length; the last one is fully visible until END, gone OUT frames later
ss = lambda x: (lambda t: t*t*(3 - 2*t))(np.clip(x, 0, 1)); eo = lambda x: 1 - (1 - np.clip(x, 0, 1))**3
def state(k, f):
    """-> None or dict(x, y, s, a, b): centre, size, opacity, blur in px. No spring, no overshoot."""
    m = MSG[k]; t = f - m["f"]; last = k == len(MSG) - 1
    if t < 0: return None
    a = ss((t + 1)/IN); y = m["y"] + 24*(1 - eo((t + 1)/(IN + 3))); b = 9*(1 - ss((t + 1)/IN)); s = 1.
    if not last:
        nxt = MSG[k+1]["f"]; gone = MSG[k+2]["f"] - nxt if k + 2 < len(MSG) else 26; g = f - nxt + 1; u = ss((g + 3)/9.); v = ss(g/9.); w = ss((g - (gone - 10))/10.); y -= UP*u; s *= 1 - .05*u; a *= (1 - .65*v)*(1 - w); b += 5*w      # starts to rise 3 frames early, so the two texts never cross; gone before a third one comes
    else: u = ss((f - END)/OUT); a *= 1 - u; b += 7*u; y -= 8*u
    return None if a <= .002 else dict(x=XC, y=y, s=s, a=float(a), b=float(b))
def pulse(f): return max([0.] + [min((f - m["f"] + 1)/3., 1)*np.exp(-max(f - m["f"] - 3, 0)/7.5)*np.clip((m["f"] + 31 - f)/12., 0, 1)*(1.2 if k == 3 else 1) for k, m in enumerate(MSG) if f >= m["f"]])
def shake(f):
    for k, m in enumerate(MSG):
        t = f - m["f"]
        if 0 <= t < 10: a = (2. if k == 3 else 1.5)*(1 - t/10.)**.6; return a*[1, -1][t % 2], .45*a*[1, 1, -1, -1][t % 4]
    return 0., 0.
zoom = lambda f: 1.04 - .04*(.5 - .5*np.cos(np.pi*min(f/120., 1)))
AVATAR = """<g transform='translate(78 78)'><clipPath id='c'><circle r='57'/></clipPath><circle r='59.5' fill='#fff' fill-opacity='.22'/><g clip-path='url(#c)'><rect x='-60' y='-60' width='120' height='120' fill='#F2B66D'/><circle cx='30' cy='-34' r='46' fill='#F7C98B'/>
<path d='M-36 62 C-44 18 -42 -42 0 -44 C42 -42 44 18 36 62 Z' fill='#3A2230'/><path d='M-46 66 C-44 36 -22 30 0 30 C22 30 44 36 46 66 Z' fill='#1A5194'/><path d='M-10 12 h20 v18 c0 10 -20 10 -20 0 Z' fill='#D99A78'/>
<path d='M-24 -10 C-24 -36 24 -36 24 -10 C24 14 12 26 0 26 C-12 26 -24 14 -24 -10 Z' fill='#EDB595'/><path d='M-28 -4 C-30 -40 28 -46 29 -2 C22 -10 16 -20 12 -26 C2 -16 -16 -12 -28 -4 Z' fill='#4A2C3C'/>
<circle cx='-9.5' cy='-1' r='2.9' fill='#33202B'/><circle cx='9.5' cy='-1' r='2.9' fill='#33202B'/><path d='M-14 -8 q4.500 -3.500 9 -1 M5 -9 q4.500 -2.500 9 1' stroke='#4A2C3C' stroke-width='2.200' fill='none' stroke-linecap='round'/><path d='M-7 12.500 q7 6.500 14 0' stroke='#B4504E' stroke-width='3' fill='none' stroke-linecap='round'/><circle cx='-15' cy='7' r='4.500' fill='#E78F78' opacity='.55'/><circle cx='15' cy='7' r='4.500' fill='#E78F78' opacity='.55'/></g>
<g transform='translate(42 40)'><circle r='22' fill='#20242A'/><circle r='19' fill='#2FB65D'/><path d='M-9 -8.500 h18 a3.500 3.500 0 0 1 3.500 3.500 v7 a3.500 3.500 0 0 1 -3.500 3.500 h-9.500 l-5.500 5 v-5 h-3 a3.500 3.500 0 0 1 -3.500 -3.500 v-7 a3.500 3.500 0 0 1 3.500 -3.500 Z' fill='#fff'/><circle cx='-5' cy='-1.500' r='1.700' fill='#2FB65D'/><circle cx='0' cy='-1.500' r='1.700' fill='#2FB65D'/><circle cx='5' cy='-1.500' r='1.700' fill='#2FB65D'/></g></g>"""
def art():
    """message text: 52 px (15 % bigger than before); the last one 84 px bold (1.6x)"""
    import svg; os.makedirs("frames/a/notify", exist_ok=True); esc = lambda s: s.replace("'", "&#8217;"); J = {}
    for k, m in enumerate(MSG):
        w, h, big = m["w"], m["h"], k == 3; av = f"<g transform='translate({96-78*1.2:.1f} {100-78*1.2:.1f}) scale(1.2)'>{AVATAR}</g>" if big else f"<g transform='translate(4 4)'>{AVATAR}</g>"; x = 188 if big else 162
        J[f"frames/a/notify/n{k}.png"] = (w, h, av + f"<g font-family='Inter Display,Inter' fill='#fff'><text x='{x}' y='{72 if big else 66}' font-size='{56 if big else 50}' font-weight='{600 if big else 700}' letter-spacing='-.2'>Mia</text><text x='{x-2}' y='{160 if big else 128}' font-size='{84 if big else 52.3}' font-weight='{800 if big else 500}' letter-spacing='{-1.2 if big else -.5}' fill-opacity='{1 if big else .95}'>{esc(m['text'])}</text><text x='{w-46}' y='{68 if big else 63}' text-anchor='end' font-size='{36 if big else 32}' font-weight='500' fill-opacity='.72'>Now</text></g>")
    svg.render(J, 2)
ART = {}
def tex(k):
    if k not in ART: a = cv2.imread(f"frames/a/notify/n{k}.png", -1).astype(np.float32)/255; a[..., :3] *= a[..., 3:]; ART[k] = a
    return ART[k]
# ---- glass
FOC = 2482.                                                    # focal length of the shot in output px
def homog(st, f, k):
    """pill plane (px, centred) -> screen"""
    ya, pi, ro = np.radians([13 + 1.2*np.sin(f*.045 + k), -7 + .7*np.cos(f*.04), -1.3]); Ry = np.array([[np.cos(ya), 0, np.sin(ya)], [0, 1, 0], [-np.sin(ya), 0, np.cos(ya)]]); Rx = np.array([[1, 0, 0], [0, np.cos(pi), -np.sin(pi)], [0, np.sin(pi), np.cos(pi)]]); Rz = np.array([[np.cos(ro), -np.sin(ro), 0], [np.sin(ro), np.cos(ro), 0], [0, 0, 1]])
    R = Rz @ Ry @ Rx*st["s"]/np.cos(ya); D = FOC*.55; M = np.c_[R[:, 0], R[:, 1], [0, 0, D]]; return np.array([[D, 0, st["x"]], [0, D, st["y"]], [0, 0, 1.]]) @ M
def glass(o, k, f):
    """o: 0-255 BGR float picture. Returns it with pill k floating in front."""
    st = state(k, f)
    if st is None: return o
    Hm = homog(st, f, k); hw, hh = MSG[k]["w"]/2, MSG[k]["h"]/2; hr, wr = o.shape[:2]; y0, y1 = max(0, int(st["y"] - 260)), int(st["y"] + 300); o = o.copy(); sub = o[y0:y1]; yy, xx = np.mgrid[y0:y1, 0:wr].astype(np.float64)
    p = np.stack([xx, yy, np.ones_like(xx)], -1) @ np.linalg.inv(Hm).T; u, v = (p[..., 0]/p[..., 2]).astype(np.float32), (p[..., 1]/p[..., 2]).astype(np.float32)
    qx = np.maximum(np.abs(u) - (hw - hh), 0); L = np.hypot(qx, v); sd = L - hh; nx, ny = np.sign(u)*qx/np.maximum(L, 1e-3), v/np.maximum(L, 1e-3)                    # signed distance to the edge, edge normal
    sc = st["s"]; sd = sd*sc; B = lambda x: cv2.GaussianBlur(x, (0, 0), st["b"]) if st["b"] > .3 else x; a = st["a"]; red = k == 3
    M = B(np.clip(.5 - sd, 0, 1)); sh = cv2.GaussianBlur(cv2.warpAffine(np.clip(.5 - sd, 0, 1), np.float32([[1, 0, 8], [0, 1, 30]]), (wr, y1 - y0)), (0, 0), 24); sub *= (1 - .46*a*sh*(1 - .6*M))[..., None]
    if red: g = np.exp(-np.maximum(sd, 0)/27.)*.46*a; g = (B(g)*(1 - M))[..., None]; sub[:] = sub*(1 - g) + np.array([46, 44, 226])*g
    # what you see through it: blurred room, bent at the rounded rim
    bl = cv2.GaussianBlur(o[max(0, y0-60):y1+60], (0, 0), 19); e = np.clip(1 + sd/26., 0, 1)**2; rx = cv2.remap(bl, np.float32(xx + nx*e*46), np.float32(yy - max(0, y0-60) + ny*e*46), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    gy = np.clip(v/hh*.5 + .5, 0, 1); P = rx*(.50 + .10*e)[..., None] + np.array([26, 23, 21])*.55 + ((1 - gy)**2*16)[..., None]; P += (np.exp(-((u*.5 + v*1.6 + 250)/120.)**2)*9)[..., None]          # smoke, light from above, one soft sheen
    lit = np.clip(-(nx*.45 + ny*.89), -1, 1); rim = np.exp(-((sd + 1.5)/1.25)**2)*(.34 + .62*np.maximum(lit, 0)**1.3 + .26*np.maximum(-lit, 0)**3) + np.exp(-((sd + 5)/4.5)**2)*(.05 + .12*np.maximum(lit, 0)); col = np.array([150, 150, 255.]) if red else np.array([255, 251, 246.]); rim = rim[..., None]*(1.15 if red else 1)
    P = P*(1 - np.clip(rim, 0, 1)) + col*np.clip(rim, 0, 1)
    t = tex(k); T = Hm @ np.array([[.5, 0, -hw], [0, .5, -hh], [0, 0, 1]]); T = np.array([[1, 0, 0], [0, 1, -y0], [0, 0, 1.]]) @ T; c = cv2.warpPerspective(cv2.GaussianBlur(t, (0, 0), .7), T, (wr, y1 - y0), flags=cv2.INTER_LINEAR); P = B(np.float32(P)); c = B(c); cs = cv2.GaussianBlur(np.roll(c[..., 3], 2, 0), (0, 0), 4)*.35
    P = P*(1 - cs[..., None]); P = P*(1 - c[..., 3:]) + c[..., :3]*255; m = (M*a)[..., None]; sub[:] = sub*(1 - m) + P*m; return o
# ---- reflection on the phone's glass
SCREEN = np.float32([(363, 1427), (693, 1451), (627, 1728), (228, 1695)])                                              # glass corners at frame 0
def _plane(): return cv2.getPerspectiveTransform(np.float32([(0, 0), (710, 0), (710, 1470), (0, 1470)]), SCREEN)      # 0.1 mm on the glass -> output px
m_ = np.zeros((1470, 710), np.uint8); cv2.rectangle(m_, (100, 30), (610, 1440), 255, -1); cv2.rectangle(m_, (30, 100), (680, 1370), 255, -1); [cv2.circle(m_, c, 70, 255, -1) for c in ((100, 100), (610, 100), (100, 1370), (610, 1370))]
GLASSMASK = cv2.GaussianBlur(cv2.warpPerspective(m_, _plane(), (1080, 1920), flags=cv2.INTER_AREA).astype(np.float32)/255, (0, 0), 1.2)
VEIL = cv2.warpPerspective((np.clip(1 - np.abs(np.linspace(0, 1, 1470) - .42)/.52, 0, 1)**.8)[:, None].repeat(710, 1).astype(np.float32), _plane(), (1080, 1920))      # glass reflects most in a soft band, nothing at the near end
def reflection(f):
    """light to add on the phone (0-255 BGR). What a mirror would show: the whole pill upside down, in the phone's perspective, wider than the glass so its edges cut it off,
    with no outline and no readable text: only soft shapes, more blurred the further they are from the glass"""
    out = np.zeros((1920, 1080, 3), np.float32)
    for k in range(4):
        st = state(k, f)
        if st is None: continue
        w, h = MSG[k]["w"], MSG[k]["h"]; s = 1010/(2*w)*st["s"]; cy = 560 + (511 - st["y"])*2.1; A = np.float64([[s, 0, 372 - 505*st["s"]], [0, -s*2.3, cy + s*2.3*h], [0, 0, 1]])                       # a higher pill reflects lower down the glass
        t = tex(k); y, x = np.mgrid[0:2*h, 0:2*w].astype(np.float32); sd = np.hypot(np.maximum(np.abs(x - w) - (w - h), 0), y - h) - h; body = np.clip(.5 - sd/9, 0, 1)[..., None]
        tint = np.array([58, 60, 122.]) if k == 3 else np.array([84, 80, 76.]); src = body*tint*(.75 + .5*(y/(2*h)))[..., None]*(1 - .6*t[..., 3:]) + t[..., :3]*255*.62; src = cv2.GaussianBlur(np.float32(src), (0, 0), sigmaX=15 + st["b"], sigmaY=11 + st["b"])
        out += cv2.warpPerspective(src, _plane() @ A, (1080, 1920), flags=cv2.INTER_AREA)*st["a"]*.40
    return cv2.GaussianBlur(out, (0, 0), 4.5)*(VEIL*GLASSMASK)[..., None]
if __name__ == "__main__": art()
