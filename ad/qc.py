"""Quality checks on the post-FX frames (run before every gate):
  python3 qc.py [src=anim]
- frame count / black frames / glitch detector (min(d(i,i-1), d(i,i+1)) > 2.5 * d(i-1,i+1) + 1)
- hard-cut detection (frame difference > 8x median) compared with the planned cuts
- Farneback optical-flow smoothness per transition (one bell curve; a > 2x neighbour spike = jolt)
- pulse sync: brightness of the light bar in the raw frames against pulse(frame)
- contact sheets at 10 fps around each transition -> out/<src>/qc/
"""
import os, sys, json, math
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import animate as an, sheet

src = sys.argv[1] if len(sys.argv) > 1 else 'anim'
D = os.path.join(HERE, 'out', src); QC = os.path.join(D, 'qc'); os.makedirs(QC, exist_ok=True)
rep = []
def say(s=''):
    print(s); rep.append(s)

files = [os.path.join(D, 'post', 'f_%04d.png' % f) for f in range(an.NF)]
missing = [f for f, p in enumerate(files) if not os.path.exists(p)]
say('frames: %d expected, %d missing' % (an.NF, len(missing)))
if missing: sys.exit('missing frames: %s' % missing[:20])
small = [cv2.cvtColor(cv2.resize(cv2.imread(p), (192, 108), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32) for p in files]
mean = [float(s.mean()) for s in small]
black = [f for f, m in enumerate(mean) if m < 1.0]
say('black frames (mean < 1/255): %s   (the fade ends at frame 899 by design)' % black)
d1 = [float(np.abs(small[i] - small[i - 1]).mean()) for i in range(1, an.NF)]          # d1[i-1] = d(i, i-1)
glitch = []
for i in range(1, an.NF - 1):
    if min(d1[i - 1], d1[i]) > 2.5 * float(np.abs(small[i + 1] - small[i - 1]).mean()) + 1: glitch.append(i)
say('glitch detector: %s' % (glitch or 'no frames flagged'))
med = float(np.median(d1)); cuts = [i + 1 for i, d in enumerate(d1) if d > 8 * med]
say('median frame difference %.2f; frames with a difference > 8x median: %s' % (med, cuts))
say('planned hard cuts: %s. Expected large differences: whip seam 480, pulse-kicks %s (fast camera swings), shockwave 720' % (an.CUTS or 'none', an.KICKS))

# optical flow
def flow_series(a, b):
    out = []
    for f in range(a, b):
        g0 = cv2.resize(cv2.imread(files[f], 0), (480, 270)); g1 = cv2.resize(cv2.imread(files[f + 1], 0), (480, 270))
        fl = cv2.calcOpticalFlowFarneback(g0, g1, None, 0.5, 3, 21, 3, 5, 1.2, 0)
        mag = np.hypot(fl[..., 0], fl[..., 1])
        # the set is mostly dark and flat, where flow reads 0: measure only where there is texture to track
        gr = np.hypot(cv2.Sobel(g0, cv2.CV_32F, 1, 0), cv2.Sobel(g0, cv2.CV_32F, 0, 1))
        m = cv2.dilate((gr > 24).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        out.append(float(np.median(mag[m])) if m.sum() > 400 else float(np.median(mag)))
    return out

say('\noptical flow (median px/frame over textured pixels, 480x270) per transition; J = > 2x both neighbours and > 1 px')
windows = [('/cam-pullback-open', 0, 84), ('pulse-kick 90', 82, 120), ('pulse-kick 135', 127, 165), ('pulse-kick 180', 172, 210),
           ('colour wave + /cam-arc-dolly', 236, 382), ('pulse-kick 390', 380, 424), ('/cam-cutaway ease-out', 420, 450),
           ('/cam-whip-spin', 446, 514), ('/cam-fly-through', 566, 634), ('/cam-tilt-orbit', 630, 780), ('/cam-push-in (ending)', 776, 880)]
for name, a, b in windows:
    s = flow_series(a, min(b, an.NF - 1)); jolts = []
    for i in range(1, len(s) - 1):
        f = a + i
        if any(abs(f + 1 - c) <= 1 for c in an.CUTS + [480]): continue
        if s[i] > 1.0 and s[i] > 2 * s[i - 1] and s[i] > 2 * s[i + 1]: jolts.append(f)
    pk = int(np.argmax(s))
    say('%-28s f%d-%d  peak %.2f px at f%d (= %.0f px/frame, %.0f px streak at 1080p)  mean %.2f  jolts: %s' % (name, a, b, s[pk], a + pk, s[pk] * 4, s[pk] * 2, float(np.mean(s)), jolts or 'none'))
    say('   ' + ' '.join('%.1f' % v for v in s[::3]))

# pulse sync on the raw layer frames, per shot: framing changes the patch's base level, so one number per
# layer mixes shots; the wave window is left out because the body under the patch turns white there
say('\npulse sync per shot (light-bar patch brightness vs pulse(f)); beats at %s ...' % an.BEATS[:8])
allr = []
for a, b, cmd in an.PLAN:
    if a >= 630: continue
    xs, ys = [], []
    for f in range(a, min(b, 630)):
        if an.WAVE[0] - 4 <= f <= an.WAVE[1] + 4: continue
        layer = [k for k, (la, lb) in an.LAYERS.items() if la <= f < lb][0]
        m = json.load(open(os.path.join(D, layer, 'f_%04d.json' % f))); im = cv2.imread(os.path.join(D, layer, 'f_%04d.png' % f))
        x, y = int(m['barR'][0] * im.shape[1]), int(m['barR'][1] * im.shape[0])
        if 4 <= x < im.shape[1] - 4 and 4 <= y < im.shape[0] - 4 and m['barR'][2] > 0:
            xs.append(an.pulse(f)); ys.append(float(im[y - 3:y + 4, x - 3:x + 4, 0].mean()))
    if len(xs) > 20 and np.std(ys) > 0:
        r = float(np.corrcoef(xs, ys)[0, 1]); allr.append(r)
        say('  f%3d-%3d  n=%3d  r = %5.2f   %s' % (a, b, len(xs), r, cmd.split('  ')[0]))
    else:
        say('  f%3d-%3d  bar off-frame or hidden (n=%d)   %s' % (a, b, len(xs), cmd.split('  ')[0]))
if allr: say('  median r over shots = %.2f' % float(np.median(allr)))

# contact sheets at 10 fps
for name, a, b in [('01_open', 0, 96), ('02_multi_angle_kicks', 84, 192), ('03_colour_wave', 234, 312), ('04_arc_kick_cutaway', 372, 456), ('05_whip_spin', 444, 516),
                   ('06_fly_through', 564, 636), ('07_tilt_orbit', 630, 786), ('08_ending', 774, 900)]:
    fr = list(range(a, min(b, an.NF), 3))
    sheet.sheet(os.path.join(QC, 'sheet_%s.png' % name), [files[f] for f in fr], cols=8, w=320, labels=['f%d  %.2fs' % (f, f / 30.0) for f in fr])
open(os.path.join(QC, 'qc_report.txt'), 'w').write('\n'.join(rep))
say('\ncontact sheets + qc_report.txt in ' + QC)
