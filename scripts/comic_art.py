"""Draw the comic artwork for Sam's introduction (part C) -> frames/c/art/*.png (2x). Original designs. Usage: comic_art.py"""
import numpy as np, os, cv2, svg
BLUE, NAVY, SKY, YEL, AMB, PAPER, INK = "#1A5194", "#10284D", "#8DB6DF", "#F8C63F", "#EFA52B", "#FBF4E2", "#0E1526"
D = "frames/c/art/"; rng = np.random.default_rng(4); items = {}
def dots(x0, y0, x1, y1, r, step=13, ang=20):
    """halftone: r(x, y) gives the dot radius"""
    c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang)); n = int(max(x1-x0, y1-y0)/step) + 4; cx, cy = (x0+x1)/2, (y0+y1)/2; o = []
    for i in range(-n, n):
        for j in range(-n, n):
            x, y = cx + step*(i*c - j*s), cy + step*(i*s + j*c)
            if x0 <= x <= x1 and y0 <= y <= y1 and (q := r(x, y)) > .8: o.append(f"M{x-q:.1f} {y:.1f}a{q:.1f} {q:.1f} 0 1 0 {2*q:.1f} 0a{q:.1f} {q:.1f} 0 1 0 {-2*q:.1f} 0")
    return "".join(o)
def letter(ch, w=460, h=680):
    t = lambda extra, dx=0, dy=0: f"<text x='{w/2+dx}' y='{h-82+dy}' text-anchor='middle' font-family='Anton' font-size='600' {extra}>{ch}</text>"
    ext = "".join(t(f"fill='{NAVY}' stroke='{NAVY}' stroke-width='18' stroke-linejoin='round'", d, d) for d in range(0, 25, 3))
    return w, h, f"<defs><clipPath id='k'>{t('')}</clipPath></defs>{ext}{t(f'''fill='{PAPER}' stroke='{INK}' stroke-width='16' stroke-linejoin='round' paint-order='stroke' ''')}<g clip-path='url(#k)'><path fill='{SKY}' d='{dots(0, 250, w, h, lambda x, y: min(8.6, max(0, (y-300)/36)))}'/><path fill='{BLUE}' d='{dots(0, 430, w, h, lambda x, y: min(6.2, max(0, (y-450)/26)))}'/></g>"
for c in "SAM": items[D + f"L_{c}.png"] = letter(c)
def splash(seed, col, n=13, w=640):
    r = np.random.default_rng(seed); th = np.linspace(0, 2*np.pi, 900, endpoint=False); R = 150 + 12*np.sin(3*th + seed) + 8*np.sin(7*th + 2*seed)
    for a in np.linspace(0, 2*np.pi, n, endpoint=False) + r.uniform(-.17, .17, n): d = (th - a + np.pi) % (2*np.pi) - np.pi; L = r.uniform(50, 150); wd = r.uniform(.045, .09); R += L*np.exp(-np.abs(d/wd)**1.6) + .0*L
    P = np.c_[w/2 + R*np.cos(th), w/2 + R*np.sin(th)]; path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in P) + "Z"; drops = ""
    for _ in range(15): a, q, s = r.uniform(0, 2*np.pi), r.uniform(225, 305), r.uniform(4, 15); drops += f"<ellipse cx='{w/2+q*np.cos(a):.0f}' cy='{w/2+q*np.sin(a):.0f}' rx='{s*1.5:.1f}' ry='{s:.1f}' transform='rotate({np.degrees(a):.0f} {w/2+q*np.cos(a):.0f} {w/2+q*np.sin(a):.0f})'/>"
    return w, w, f"<g fill='{col}' stroke='{INK}' stroke-width='7' stroke-linejoin='round'><path d='{path}'/>{drops}</g>"
for i, c in enumerate((YEL, YEL, YEL)): items[D + f"splash{i}.png"] = splash(11 + 7*i, c)
def box(lines, fs, fill, w):
    """caption box; lines = [(text, number)]. Capital letters are about .72 of fs high"""
    lh = fs*.93; h = int(lh*(len(lines) - 1) + fs*1.16); m = 16; W, H = w + 2*m, h + 2*m; y0 = h/2 - lh*(len(lines) - 1)/2 + fs*.355
    T = "".join(f"<text x='{w/2}' y='{y0 + i*lh:.1f}' text-anchor='middle' font-family='Bangers' font-size='{fs}' letter-spacing='1.5' fill='{INK}' xml:space='preserve'>{a}<tspan fill='{BLUE}'>{b}</tspan></text>" for i, (a, b) in enumerate(lines))
    return W, H, f"<g transform='translate({m} {m})'><path d='M9 9 L{w+9} 6 L{w+7} {h+9} L7 {h+7}Z' fill='{NAVY}'/><path d='M0 3 L{w} 0 L{w-3} {h} L2 {h-2}Z' fill='{fill}' stroke='{INK}' stroke-width='5' stroke-linejoin='round'/>{T}</g>"
FS = 79
items[D + "b0.png"] = box([("ALARMS IGNORED: ", "7")], FS, YEL, 626); items[D + "b1.png"] = box([("BUSES", ""), ("MISSED: ", "23")], FS, PAPER, 340); items[D + "b2.png"] = box([("EXCUSES:", ""), ("", "143")], FS, PAPER, 282)
def rough(x0, y0, x1, y1, n, amp, seed): r = np.random.default_rng(seed); a = r.standard_normal(n); a = a*.5 + np.convolve(a, np.ones(7)/7, "same")*1.6; return [(x0 + (x1-x0)*i/(n-1), y0 + (y1-y0)*i/(n-1) + amp*a[i]) for i in range(n)]
J = lambda P: "L".join(f"{x:.1f} {y:.1f}" for x, y in P)
def tape(w=1300, h=150):
    a, b = 22, 126; l = [(6 + (i % 2)*13, a + (b-a)*i/10) for i in range(11)]; r = [(w - 6 - (i % 2)*13, b - (b-a)*i/10) for i in range(11)]; path = "M" + J(l) + "L" + J(r) + "Z"
    return w, h, f"<path d='{path}' fill='{INK}' opacity='.45' transform='translate(5 12)'/><clipPath id='t'><path d='{path}'/></clipPath><path d='{path}' fill='{BLUE}'/><g clip-path='url(#t)'><rect x='0' y='{a}' width='{w}' height='9' fill='#3C78C0'/><rect x='0' y='{b-10}' width='{w}' height='10' fill='{NAVY}' opacity='.55'/><path d='{dots(0, a, w, b, lambda x, y: max(0, 1.0 + 2.6*(abs(x-w/2)-470)/180), 12)}' fill='#0F3A70'/></g><path d='{path}' fill='none' stroke='{INK}' stroke-width='5' stroke-linejoin='round'/><text x='{w/2}' y='107' text-anchor='middle' font-family='Anton' font-size='84' letter-spacing='6.500' fill='#fff'>PROFESSIONALLY LATE</text>"
items[D + "tape.png"] = tape()
def paper(w=1240, h=340):
    """a narrow strip torn on both sides, as steep as the blue tape on it: white torn rim, yellow print"""
    sl = 39; e1 = rough(0, 70 + sl, w, 70 - sl, 190, 5., 5); e2 = [(x, y + 13 + 4*abs(np.sin(x*.021) + .6*np.sin(x*.07))) for x, y in rough(0, 70 + sl, w, 70 - sl, 190, 4., 8)]; e3 = rough(0, 274 + sl, w, 274 - sl, 190, 5., 12)[::-1]; e4 = [(x, y - 12 - 4*abs(np.sin(x*.019) + .6*np.sin(x*.06))) for x, y in rough(0, 274 + sl, w, 274 - sl, 190, 4., 13)][::-1]
    o, i = f"M{J(e1)}L{J(e3)}Z", f"M{J(e2)}L{J(e4)}Z"; return w, h, f"<path d='{o}' fill='{INK}' opacity='.5' transform='translate(3 9)'/><path d='{o}' fill='{INK}' opacity='.5' transform='translate(0 -8)'/><path d='{o}' fill='#FFFDF6'/><clipPath id='p'><path d='{i}'/></clipPath><path d='{i}' fill='{YEL}'/><g clip-path='url(#p)'><path fill='{AMB}' d='{dots(0, 150, w, 330, lambda x, y: min(6.6, max(0, (y + (x - w/2)*.063 - 215)/9)), 14, 15)}'/></g>"
items[D + "paper.png"] = paper()
def strokes(seed, w=1080, h=1920):
    """action lines flying off the corners of the title; three drawings that alternate"""
    r = np.random.default_rng(seed); o = ""
    for cx, cy, angs, q in ((880, 420, (-82, -62, -42, -22), 128), (170, 440, (-158, -138, 196), 128)):
        for j, a in enumerate(angs):
            a = np.radians(a + r.uniform(-1.8, 1.8)); L = (62, 96, 78, 60)[j]*r.uniform(.9, 1.1); q2 = q + r.uniform(-3, 3); ca, sa = np.cos(a), np.sin(a); x0, y0, x1, y1 = cx + q2*ca, cy + q2*sa, cx + (q2+L)*ca, cy + (q2+L)*sa; k = 7
            o += f"<path d='M{x0-sa*k:.1f} {y0+ca*k:.1f}L{x1:.1f} {y1:.1f}L{x0+sa*k:.1f} {y0-ca*k:.1f}Z' fill='{YEL}' stroke='{INK}' stroke-width='5' stroke-linejoin='round'/>"
    return w, h, o
for i in range(3): items[D + f"act{i}.png"] = strokes(30 + i)
def zed(fs): return int(fs*1.3), int(fs*1.4), f"<text x='{fs*.65}' y='{fs*1.08}' text-anchor='middle' font-family='Bangers' font-size='{fs}' fill='{YEL}' stroke='{INK}' stroke-width='{fs*.15}' stroke-linejoin='round' paint-order='stroke'>Z</text>"
for i, s in enumerate((56, 72, 92)): items[D + f"z{i}.png"] = zed(s)
if __name__ == "__main__":
    os.makedirs(D, exist_ok=True); svg.render(items, 2)
    for p in items: a = cv2.imread(p, -1)[..., 3]; r = np.where(a.any(1))[0]; c = np.where(a.any(0))[0]; print(os.path.basename(p), a.shape[::-1], "ink box", c[0]//2, r[0]//2, c[-1]//2, r[-1]//2)
