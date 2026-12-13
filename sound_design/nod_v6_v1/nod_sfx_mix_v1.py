"""Nod SaaS Motion Edit v6 - UI SFX under an existing voice-over (no music).

Same v2 rules as Aster v2, plus: voice is king (SFX ducked under speech),
no sound on every kinetic-caption word, typing only in real input fields.

Old header: - UI-type SFX only (no music), built from Mixkit samples.

Fixes over v1:
  * every cut is checked: a clip must keep its real transient (no noise-only cuts)
  * no Mixkit file is used twice (hard assert); typing takes never repeat
  * one sound family per UI element (buttons, checks, rows, cards, bars, tones)
  * whooshes cut from 25 to 12, only on real camera moves
  * magic / fairy / game / cartoon sounds removed; real-object sounds instead
  * one key (bell/tone family) for all success and logo sounds
  * overlap check: non-key UI cues closer than 0.12 s must be declared as layers

Usage: python3 -I nod_sfx_mix_v1.py <mixkit_w48_dir> <index_ok.json> <voiceover.wav> <out_dir>
"""
import sys, os, json, numpy as np, soundfile as sf, librosa, pyloudnorm as pyln
from scipy.signal import resample_poly, butter, sosfilt, lfilter
from scipy.ndimage import minimum_filter1d

W, IDXF, VOF, OUT = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
IDX = json.load(open(IDXF))
SR = 48000; DUR = 165.37; N = int(SR * DUR)
rng = np.random.default_rng(11)
USED = {}          # mixkit id -> cue time (no file may appear twice)
PROBLEMS = []      # validation messages
_cache = {}

def load(i):
    if i not in _cache:
        y, _ = sf.read(f'{W}/{i}.wav', always_2d=True); _cache[i] = y.astype(np.float32)
    return _cache[i]

def env(m): return np.convolve(np.abs(m), np.ones(240) / 240, 'same')
def anchor(y, mode):
    e = env(y.mean(1))
    return int(e.argmax()) if mode == 'pk' else int(np.argmax(e > e.max() * 0.1))

STEMS = {s: np.zeros((N, 2), np.float32) for s in ['hits', 'whoosh', 'ui', 'keys', 'accent']}
CUES = []
UI_TIMES = []      # (time, layer_ok) for the overlap check

def put(t, y, stem, db, align, pan=None, sweep=None):
    if pan is not None or sweep is not None:
        m = y.mean(1); y = np.stack([m, m], 1)
        p = np.full(len(y), pan or 0.0) if sweep is None else np.linspace(sweep[0], sweep[1], len(y))
        y[:, 0] *= np.minimum(1, 1 - p); y[:, 1] *= np.minimum(1, 1 + p)   # turn far side down
    y = y * (10 ** (db / 20) / (np.abs(y).max() + 1e-9))
    s = int(t * SR) - anchor(y, align)
    if s < 0: y = y[-s:]; s = 0
    e = min(N, s + len(y)); STEMS[stem][s:e] += y[:e - s]

def place(t, i, stem, db, align='on', note='', start=0.0, length=None, fade=0.04,
          st=0.0, pan=None, sweep=None, lp=None, layer=False):
    assert i not in USED, f'Mixkit {i} already used at {USED[i]}s (only {note!r} now)'
    USED[i] = t
    full = load(i); full_pk = np.abs(full).max()
    y = full[int(start * SR):]
    if length: y = y[:int(length * SR)]
    y = y.copy()
    # transient check: the kept clip must hold at least 6 dB of the file's peak
    kept_pk = np.abs(y).max() + 1e-12
    if 20 * np.log10(kept_pk / full_pk) < -6:
        PROBLEMS.append(f'{t:.2f}s mixkit-{i} ({IDX[i][0]}): kept clip peak {20*np.log10(kept_pk/full_pk):.1f} dB vs file')
    if fade and len(y) > 2 * int(fade * SR):
        n = int(fade * SR); y[-n:] *= np.linspace(1, 0, n)[:, None]
    if st: y = resample_poly(y, 1000, int(round(1000 * 2 ** (st / 12))), axis=0).astype(np.float32)
    if lp: y = sosfilt(butter(2, lp, 'lp', fs=SR, output='sos'), y, axis=0).astype(np.float32)
    put(t, y, stem, db, align, pan, sweep)
    if stem in ('ui', 'hits', 'accent'): UI_TIMES.append((t, layer, note))
    CUES.append((t, stem, f'mixkit-{i}', IDX[i][0], db, align,
                 pan if sweep is None else f'{sweep[0]:+.1f}>{sweep[1]:+.1f}', note))

# ---------- typing: keys sliced from 4 keyboard recordings, each take used once ----------
def pool(i, min_gap=0.08, ln=0.085):
    y = load(i); m = y.mean(1)
    on = librosa.onset.onset_detect(y=m, sr=SR, units='samples', backtrack=True)
    out = []
    for k, (a, b) in enumerate(zip(on[:-1], on[1:])):
        if (b - a) / SR < min_gap: continue
        s = y[a:a + int(ln * SR)].copy(); f = int(0.012 * SR); s[-f:] *= np.linspace(1, 0, f)[:, None]
        S = np.abs(np.fft.rfft(s.mean(1), 4096)); fr = np.fft.rfftfreq(4096, 1 / SR)
        out.append(dict(src=i, k=k, y=s, pk=np.abs(s).max(), cen=(S * fr).sum() / S.sum()))
    out.sort(key=lambda d: -d['pk']); out = out[:max(12, len(out) // 2)]
    out.sort(key=lambda d: d['cen'])
    ns = max(4, len(out) // 6)
    return {'space': out[:ns], 'key': out[ns + 2:]}
KEYIDS = ['1386', '2540', '1389', '2537']
KP = {n: pool(i) for n, i in zip('ABCD', KEYIDS)}
for i in KEYIDS: USED[i] = 'typing'
TAKEN = set()

def key(t, p, db, space=False, pan=0.0, note='key'):
    lst = KP[p]['space' if space else 'key']
    free = [d for d in lst if (d['src'], d['k']) not in TAKEN]
    assert free, f'out of key takes in pool {p}'
    d = free[rng.integers(len(free))]; TAKEN.add((d['src'], d['k']))
    put(t + rng.normal(0, 0.005), d['y'].copy(), 'keys', db + rng.uniform(-1, 1), 'on', pan)
    CUES.append((t, 'keys', f"mixkit-{d['src']}#take{d['k']}", IDX[d['src']][0] + (' (space take)' if space else ''),
                 db, 'on', pan, note))

def typing(text, t0, t1, p, db, pan0, pan1, rate=11.0, note='typing'):
    n = max(2, int((t1 - t0) * rate) + 1)
    for j in range(n):
        ch = text[min(len(text) - 1, int(len(text) * j / n))]
        key(t0 + (t1 - t0) * j / (n - 1), p, db - (0 if j % 4 else -1.5), space=(ch == ' '),
            pan=pan0 + (pan1 - pan0) * j / (n - 1), note=f'{note}: "{ch}"')


# ============================ CUE SHEET (Nod SaaS Motion Edit v6) ============================
# Brand look: glass ring, lavender glass orbs, airy space -> palette is GLASS + AIR + soft tech.
# Families (one per element, a different take each time, no file twice):
#  WHOOSH  real camera moves / transitions only (air + futuristic sweeps)
#  GLASS   the orb touching a node / Nod glass logo : 2836, 2936, 154, 2183, 2834
#  CARD    windows / cards / panels appear          : soft interface zooms + glass/door slides
#  CHIP    small pills / tags / badges              : bubble + pop family
#  CLICK   real cursor presses                      : 14 different mouse/button clicks
#  TICK    list rows, counters                      : single keys + ATM key presses
#  ROW     chapter rows                             : page-turn chimes (1107, 1106, 1108)
#  TONE    success / confirm / bad news             : high-tech bleeps + confirmation tones
#  HIT     the big reveals only                     : Nod logo, Nod box, deal, install?, server
# Kinetic caption words ("just launched", "Let's find that out", "What do you want", "Setting up...")
# get NO pops: the voice already says them. Only the boxed key word gets a hit.

# 1 OPEN: "N8N just launched Nod" 0-2.6
place(0.10, '2133', 'accent', -31, 'on', 'dark space opener: low tech hum under the stars', length=2.0, fade=0.8)
place(0.66, '2356', 'ui', -23, 'on', 'CHIP: BREAKING - NEW LAUNCH pill pops')
place(1.80, '2303', 'hits', -21, 'on', 'HIT 1: Nod logo lands', length=1.0, fade=0.4)
place(1.83, '2836', 'accent', -28, 'pk', 'GLASS: Nod glass logo clinks', length=0.6, layer=True)
place(2.27, '2634', 'whoosh', -18, 'pk', 'WHOOSH: big flash into the lavender ring')
place(2.40, '3108', 'accent', -30, 'on', 'ring glows (crystal chime)', length=1.2, fade=0.5)

# 2 "personal agent" pills 4.8-6.6
place(4.87, '2357', 'ui', -24, 'on', 'CHIP: Book a dinner table', length=0.3, pan=-0.3)
place(5.48, '2925', 'ui', -25, 'on', 'CHIP: Reply to client emails', pan=0.3)
place(6.30, '1317', 'ui', -25, 'on', 'CHIP: Order groceries', pan=-0.1)

# 3 other agents cards 8.2-13
place(8.30, '1489', 'whoosh', -22, 'pk', 'WHOOSH: blur to the agent cards')
place(8.62, '2578', 'ui', -23, 'on', 'CARD: ChatGPT Dots', pan=-0.35)
place(9.77, '2574', 'ui', -24, 'on', 'CARD: Claude Duet', length=0.6, pan=-0.1)
place(10.88, '913', 'ui', -24, 'on', 'CARD: Meta Muse', pan=0.15)
place(12.40, '1533', 'whoosh', -24, 'pk', 'SLIDE: cards pan left', sweep=(0.3, -0.3))
place(12.65, '2618', 'ui', -25, 'on', 'CARD: Grok Bot slides in', pan=0.4)
place(13.30, '2636', 'whoosh', -20, 'pk', 'WHOOSH: fold transition')

# 4 model dropdown 14-18.4
place(14.05, '2621', 'ui', -24, 'on', 'CARD: Model Auto dropdown flies in')
place(16.37, '1111', 'ui', -19, 'on', 'CLICK: cursor opens the dropdown', length=0.12, fade=0.02)
place(16.45, '2616', 'ui', -25, 'on', 'dropdown expands', layer=True)
place(16.57, '2533', 'ui', -30, 'on', 'TICK: list rows stagger in (1)', layer=True)
place(16.69, '2541', 'ui', -31, 'on', 'TICK: list rows stagger in (2)', layer=True)
place(16.81, '2534', 'ui', -31, 'on', 'TICK: list rows stagger in (3)', layer=True, length=0.2)
place(17.68, '1109', 'ui', -20, 'on', 'CLICK: select Llama local')
place(17.84, '2520', 'ui', -26, 'on', 'TONE: Llama local selected', length=0.25)

# 5 terminal: nod run --model llama-local 18.4-21.7
place(18.43, '1490', 'whoosh', -19, 'pk', 'WHOOSH: back to dark space')
place(18.68, '890', 'ui', -24, 'on', 'CARD: terminal card appears')
typing("$ nod run --model llama-local", 19.40, 20.45, 'A', -31, -0.1, 0.1, rate=11, note='terminal')
place(20.58, '1384', 'keys', -27, 'on', 'Enter key (single mechanical hit)')
place(20.75, '903', 'ui', -26, 'on', 'TICK: output line 1', length=0.2)
place(21.00, '902', 'ui', -28, 'on', 'TICK: output line 2', length=0.2)
place(21.20, '2579', 'ui', -21, 'on', 'Local model toggle switches ON')
place(21.30, '2605', 'whoosh', -28, 'pk', 'card lifts', layer=True)
place(21.42, '2580', 'ui', -25, 'on', 'CHIP: running on your device')
place(21.64, '2866', 'ui', -25, 'on', 'TONE: personal agent ready')

# 6 the orb visits your data 22.5-30
place(22.73, '2626', 'whoosh', -20, 'pk', 'WHOOSH: ripple transition')
place(23.33, '2608', 'whoosh', -22, 'pk', 'ripple second wave', layer=True)
place(23.68, '2936', 'ui', -26, 'on', 'GLASS: orb touches Scheduled tasks', length=0.6)
place(25.53, '154', 'ui', -27, 'on', 'GLASS: orb touches Info about you', length=0.6)
place(26.97, '2183', 'ui', -27, 'on', 'GLASS: orb touches Credit cards', length=0.6)
place(27.73, '2834', 'ui', -27, 'on', 'GLASS: orb touches Passwords', length=0.6)
place(28.77, '1491', 'whoosh', -22, 'pk', 'WHOOSH: push in')
place(28.88, '2365', 'ui', -25, 'on', 'CHIP: Logging in & doing things...', layer=True)
place(29.98, '2870', 'accent', -22, 'on', 'TONE: Done on your behalf (check)', length=0.8)
place(30.40, '3114', 'whoosh', -19, 'pk', 'WHOOSH: to dark')

# 7 "Set Nod by N8N step by step" 32-36
place(32.85, '2952', 'hits', -22, 'on', 'HIT 2: Nod blue box punches in (tech impact)')
place(32.87, '1133', 'ui', -25, 'on', 'box snaps shut (shutter)', layer=True)
place(35.75, '810', 'ui', -26, 'on', 'progress bar extends')

# 8 laptop problem 36-49
place(36.27, '1481', 'whoosh', -19, 'pk', 'WHOOSH: into the keyboard-cube scene')
place(36.50, '1526', 'ui', -24, 'pk', 'CARD: laptop card rises (glass slide)')
place(39.88, '2617', 'ui', -24, 'on', 'CARD: card expands - needs to be turned on')
place(40.83, '2575', 'ui', -23, 'on', 'laptop goes to sleep (power down)', st=-2)
place(41.05, '2569', 'accent', -24, 'on', 'TONE: laptop sleeps -> Nod stops', length=0.5)
place(42.90, '1482', 'whoosh', -21, 'pk', 'WHOOSH: pull back')
place(43.10, '3180', 'ui', -25, 'on', 'CARD: server card powers on')
place(44.57, '2364', 'ui', -25, 'on', 'CHIP: 24/7 online', length=0.25)
place(45.87, '2632', 'whoosh', -23, 'pk', 'pan to Virtual Private Server')
place(48.05, '3005', 'ui', -25, 'on', 'CHIP: second chip', length=0.3)
place(48.70, '1461', 'whoosh', -22, 'pk', 'WHOOSH: blur into the bubbles scene')

# 9 chapters 50-56.7
place(51.08, '1107', 'ui', -25, 'on', 'ROW: 01 How to set it up')
place(52.58, '1106', 'ui', -23, 'on', 'ROW: 02 Tasks you can give Nod')
place(55.97, '1108', 'ui', -25, 'on', 'ROW: 03 Is it actually worth it?')

# 10 Nod node + agents 56.7-61
place(56.80, '1464', 'whoosh', -22, 'pk', 'WHOOSH: blur')
place(57.05, '2604', 'whoosh', -26, 'pk', 'orb drops', layer=True)
place(57.22, '3109', 'accent', -27, 'on', 'orb becomes the Nod node (bell chime)', length=1.0, fade=0.4)
place(57.42, '2358', 'ui', -25, 'on', 'CHIP: Dots', length=0.3, pan=-0.3)
place(57.80, '2585', 'ui', -25, 'on', 'CHIP: Duet', pan=0.3)
place(58.22, '1124', 'ui', -25, 'on', 'CHIP: Bot', pan=-0.2)
place(60.95, '900', 'ui', -26, 'on', 'CHIP: Muse', pan=0.2)

# 11 "Let's find that out" -> Hostinger 61-70
place(61.20, '1469', 'whoosh', -19, 'pk', 'WHOOSH: to dark')
place(63.20, '1474', 'whoosh', -22, 'pk', 'WHOOSH: blur to the browser mockup', length=1.4, fade=0.4)
place(63.45, '1527', 'ui', -24, 'pk', 'CARD: browser window slides up (glass)', layer=True)
place(66.60, '2622', 'whoosh', -22, 'pk', 'zoom in')
place(66.92, '221', 'ui', -25, 'on', 'CHIP: Link in the description')
place(68.40, '2619', 'whoosh', -23, 'pk', 'zoom back out')
place(69.45, '182', 'ui', -26, 'pk', 'layout rearranges (soft slide)')

# 12 pricing 70-90
place(70.25, '2607', 'whoosh', -21, 'pk', 'WHOOSH: into the cubes scene')
place(70.45, '2380', 'ui', -24, 'on', 'CARD: KVM 1 drops', pan=-0.35, layer=True)
place(70.80, '2383', 'ui', -24, 'on', 'CARD: KVM 2 drops')
place(71.10, '1105', 'ui', -24, 'on', 'CARD: KVM 4 drops', pan=0.35)
place(72.95, '3115', 'whoosh', -21, 'pk', 'WHOOSH: push in')
place(83.12, '1117', 'ui', -21, 'on', 'CLICK: KVM 2 chosen', length=0.15)
place(83.95, '911', 'ui', -25, 'on', 'CHIP: Best for agents badge')
place(85.45, '2841', 'ui', -27, 'on', 'TICK: RAM 2 -> 4', length=0.15)
place(85.58, '2843', 'ui', -27, 'on', 'TICK: RAM 4 -> 6', length=0.15)
place(85.71, '2844', 'ui', -26, 'on', 'TICK: RAM 6 -> 8 GB', length=0.15)
place(86.85, '1371', 'ui', -26, 'on', 'TICK: disk counter rolls 2 -> 100 GB', length=0.75, fade=0.15)
place(87.65, '2867', 'ui', -26, 'on', 'TONE: 100 GB lands')
place(88.20, '1492', 'whoosh', -22, 'pk', 'camera move')

# 13 choose plan + code 90-99.4
place(90.33, '2997', 'ui', -20, 'on', 'CLICK: Choose plan', length=0.2)
place(91.40, '2635', 'whoosh', -21, 'pk', 'pull back')
place(91.97, '1486', 'whoosh', -22, 'pk', 'WHOOSH: long tunnel transition to dark', length=2.6, fade=0.9, layer=True)
place(93.75, '2857', 'ui', -24, 'on', 'YOUR CODE box locks in')
place(96.27, '2655', 'hits', -22, 'on', 'HIT 3: deal box pops')
place(96.30, '1939', 'ui', -27, 'on', 'coins (best deal)', layer=True)
place(97.80, '3118', 'ui', -25, 'on', 'CHIP: 12 month')
place(98.40, '2860', 'ui', -26, 'on', 'CHIP: 24 month')
place(99.40, '169', 'whoosh', -20, 'pk', 'WHOOSH: to the billing window', length=1.5, fade=0.4)

# 14 billing: 12 months, coupon, location 100-107
place(100.35, '2577', 'ui', -21, 'on', 'CLICK: 12 months')
place(101.75, '2637', 'whoosh', -24, 'pk', 'pan to the coupon field')
typing("YOURCODE", 102.00, 102.60, 'B', -31, 0.0, 0.15, rate=12, note='coupon')
place(102.92, '951', 'ui', -26, 'on', 'TONE: coupon Applied', length=0.6)
place(103.42, '3120', 'ui', -25, 'on', 'dropdown opens (server location)')
place(106.55, '1113', 'ui', -20, 'on', 'CLICK: India')
place(106.72, '2521', 'ui', -27, 'on', 'TONE: field shows India', length=0.3)
place(107.70, '2639', 'whoosh', -19, 'pk', 'WHOOSH: to dark')

# 15 install? -> cloud server -> app 110-119
place(110.03, '772', 'hits', -22, 'on', 'HIT 4: install? box pops')
place(110.90, '1493', 'whoosh', -20, 'pk', 'WHOOSH: ripple to the cloud server', start=0.9, length=1.3, fade=0.4)
place(113.43, '2863', 'ui', -26, 'on', 'CHIP: 24/7')
place(114.75, '2625', 'whoosh', -22, 'pk', 'blur')
place(115.00, '1908', 'ui', -25, 'pk', 'CARD: app window rises', layer=True)
typing("Nod", 115.40, 115.58, 'C', -31, 0.0, 0.1, rate=12, note='search')
place(115.64, '2542', 'ui', -26, 'on', 'TICK: result row appears')
place(116.55, '275', 'ui', -21, 'on', 'CLICK: Nod result row')
place(117.55, '1531', 'whoosh', -25, 'pk', 'pan')
place(118.60, '1120', 'ui', -21, 'on', 'CLICK: Confirm')
place(119.15, '3161', 'whoosh', -20, 'pk', 'WHOOSH: to the summary card')
place(119.40, '1525', 'ui', -25, 'pk', 'CARD: KVM 2 - Nod - India summary', layer=True)

# 16 continue, log in, pay 121-130
place(121.55, '174', 'whoosh', -26, 'pk', 'card lifts')
place(122.40, '1125', 'ui', -21, 'on', 'CLICK: Continue')
place(122.67, '1473', 'whoosh', -21, 'pk', 'WHOOSH: blur to Log in')
place(123.75, '2519', 'ui', -26, 'on', 'TONE: Logged into account', length=0.3)
place(124.40, '1484', 'whoosh', -23, 'pk', 'payment card pans in', length=1.0, fade=0.3)
place(124.88, '1524', 'ui', -24, 'pk', 'credit card slides in', layer=True)
place(127.00, '1119', 'ui', -21, 'on', 'CLICK: Pay now')
place(127.43, '175', 'whoosh', -22, 'pk', 'push in')
place(127.55, '601', 'accent', -23, 'on', 'TONE: Payment successful (bell)', length=1.2, fade=0.4)
place(127.58, '2003', 'ui', -28, 'on', 'coins', layer=True)
place(129.60, '2620', 'whoosh', -23, 'pk', 'zoom out')

# 17 setup wizard: location + OS 131-142
place(131.25, '1465', 'whoosh', -20, 'pk', 'WHOOSH: blur into the setup wizard')
place(134.13, '3124', 'ui', -26, 'on', 'TICK: location options appear')
place(135.65, '2573', 'ui', -21, 'on', 'CLICK: Mumbai, India')
place(137.40, '166', 'whoosh', -22, 'pk', 'step -> Operating system')
place(137.90, '1104', 'ui', -25, 'on', 'CARD: OS tiles appear')
place(139.15, '901', 'ui', -21, 'on', 'CLICK: first OS tile')
place(139.35, '3116', 'ui', -27, 'on', 'TONE: OS selected (check)', length=0.4, layer=True)

# 18 application = Nod 142.7-151
place(142.80, '168', 'whoosh', -22, 'pk', 'step -> Application')
place(143.40, '2529', 'accent', -28, 'on', 'Nod ring loads and spins', length=1.6, fade=0.6)
place(145.30, '938', 'accent', -24, 'on', 'Nod card lights up (uplifting bells)', length=1.4, fade=0.6)
place(145.32, '2151', 'hits', -25, 'on', 'soft punch under the Nod card', layer=True)
place(149.65, '2568', 'ui', -25, 'on', 'CHIP: Self-hosted AI agent')

# 19 password 151-162
place(151.10, '3113', 'whoosh', -21, 'pk', 'WHOOSH: step -> Create a password')
typing("**************", 157.20, 157.95, 'D', -32, 0.0, 0.1, rate=12, note='password')
place(157.42, '2669', 'accent', -30, 'on', 'strength bar fills', length=0.6, fade=0.3)
place(158.02, '952', 'ui', -25, 'on', 'TONE: Strong', length=0.5)
place(159.50, '2846', 'ui', -23, 'on', 'CLICK: copy password', length=0.2)
place(159.66, '3123', 'ui', -27, 'on', 'CHIP: Copied', length=0.5)
place(160.85, '2631', 'whoosh', -24, 'pk', 'camera move to Set up')
place(161.95, '1131', 'ui', -20, 'on', 'CLICK: Set up', length=0.15, fade=0.02)

# 20 setting up your VPS 162.2-165.4
place(162.30, '1468', 'whoosh', -19, 'pk', 'WHOOSH: into the server scene')
place(162.60, '2299', 'hits', -24, 'on', 'HIT 5: server icon lands', length=0.7, fade=0.3)
place(162.85, '3122', 'accent', -31, 'on', 'server setup progress (computing)', length=2.5, fade=1.0)

# ---------- validation ----------
ids = [c[2] for c in CUES if c[2].startswith('mixkit-') and '#' not in c[2]]
dups = {x for x in ids if ids.count(x) > 1}
assert not dups, f'duplicate Mixkit files: {dups}'
BAD = ['magic', 'fairy', 'game', 'cartoon', 'christmas', 'sparkle', 'glitter']
bad_names = [c for c in CUES if any(k in c[3].lower() for k in BAD)]
ui_sorted = sorted(UI_TIMES)
overlaps = [(a[0], a[2], b[0], b[2]) for a, b in zip(ui_sorted, ui_sorted[1:]) if b[0] - a[0] < 0.12 and not (a[1] or b[1])]
whooshes = sum(1 for c in CUES if c[1] == 'whoosh')

# ---------- voice-over: keep it, light comp, make it the loudest thing ----------
vo, vsr = sf.read(VOF, always_2d=True); assert vsr == SR
vo = vo[:N].astype(np.float32)
if len(vo) < N: vo = np.concatenate([vo, np.zeros((N - len(vo), 2), np.float32)])
meter = pyln.Meter(SR)
def comp(x, thr=-20, ratio=2.0, att=0.03, rel=0.25):
    lvl = np.abs(x).max(1); a, r = np.exp(-1 / (att * SR)), np.exp(-1 / (rel * SR))
    e = np.maximum(lfilter([1 - a], [1, -a], lvl), lfilter([1 - r], [1, -r], lvl))
    gr = -np.maximum(0, 20 * np.log10(e + 1e-9) - thr) * (1 - 1 / ratio)
    return x * (10 ** (gr / 20))[:, None], gr.min()
vo *= 10 ** ((-20.0 - meter.integrated_loudness(vo)) / 20)
vo, vgr = comp(vo, thr=-24, ratio=2.5, att=0.01, rel=0.15)
vo *= 10 ** ((-17.0 - meter.integrated_loudness(vo)) / 20)
# this VO has hard plosive peaks (0 dBFS after levelling): catch them on the voice itself, not on the master
def peak_limit(x, ceil_db=-4.0, look=0.002, rel=0.05):
    pk = np.abs(x).max(1)
    need = minimum_filter1d(np.minimum(1.0, 10 ** (ceil_db / 20) / (pk + 1e-12)), 2 * int(look * SR) + 1)
    gc = np.empty_like(need); r = np.exp(-1 / (rel * SR)); gv = 1.0
    for k in range(len(need)):
        gv = need[k] if need[k] < gv else min(need[k], 1 - (1 - gv) * r); gc[k] = gv
    return x * gc[:, None], 20 * np.log10(gc.min() + 1e-12)
vo, vlim = peak_limit(vo)
vo *= 10 ** ((-17.0 - meter.integrated_loudness(vo)) / 20)

# ---------- SFX bus: set level under the voice, then duck it while words are spoken ----------
sfx = sum(STEMS.values())
sfx_gain = 10 ** ((-27.0 - meter.integrated_loudness(sfx)) / 20)      # SFX alone ~12 LU under the VO
band = sosfilt(butter(4, [150, 4000], 'bp', fs=SR, output='sos'), vo.mean(1))
h = int(0.01 * SR); nb = len(band) // h
rms = np.sqrt((band[:nb * h].reshape(nb, h) ** 2).mean(1)); db = 20 * np.log10(rms + 1e-9)
act = (db > np.percentile(db, 90) - 22).astype(np.float32)
a, r = np.exp(-1 / (0.02 / 0.01)), np.exp(-1 / (0.30 / 0.01))       # 20 ms in, 300 ms out
sm = np.zeros_like(act); v = 0.0
for k in range(len(act)):
    c = a if act[k] > v else r; v = c * v + (1 - c) * act[k]; sm[k] = v
sm = np.repeat(sm, h); sm = np.concatenate([sm, np.full(N - len(sm), sm[-1])])[:N]
DUCK = {'ui': -4.0, 'keys': -4.0, 'accent': -3.0, 'whoosh': -2.0, 'hits': -2.0}   # transitions keep their push
for s in STEMS:
    STEMS[s] *= (sfx_gain * 10 ** (DUCK[s] * sm / 20))[:, None]
sfx = sum(STEMS.values())


# ---------- mix + master ----------
mix = vo + sfx
mix, cgr = comp(mix, thr=-14, ratio=1.6)
mix *= 10 ** ((-16.0 - meter.integrated_loudness(mix)) / 20)
def tp_limit(x, ceil_db=-2.0, look=0.002, rel=0.08):
    tp = np.abs(resample_poly(x, 4, 1, axis=0)).max(1).reshape(-1, 4).max(1)[:len(x)]
    need = minimum_filter1d(np.minimum(1.0, 10 ** (ceil_db / 20) / (tp + 1e-12)), 2 * int(look * SR) + 1)
    gc = np.empty_like(need); r = np.exp(-1 / (rel * SR)); gv = 1.0
    for k in range(len(need)):
        gv = need[k] if need[k] < gv else min(need[k], 1 - (1 - gv) * r); gc[k] = gv
    return x * gc[:, None], 20 * np.log10(gc + 1e-12)
mix, lim = tp_limit(mix)
gpost = 10 ** ((meter.integrated_loudness(mix) - meter.integrated_loudness(vo + sfx)) / 20)
os.makedirs(OUT + '/stems', exist_ok=True)
sf.write(OUT + '/Nod_v6_SFX_VO_mix_v1.wav', mix, SR, subtype='PCM_24')
sf.write(OUT + '/stems/voiceover.wav', vo, SR, subtype='PCM_24')
for s in STEMS: sf.write(f'{OUT}/stems/sfx_{s}.wav', STEMS[s], SR, subtype='PCM_24')
lufs = meter.integrated_loudness(mix)
print(f'cues={len(CUES)} whooshes={whooshes} mixkit_files={len(set(ids))} key_takes={len(TAKEN)}')
print(f'VO {meter.integrated_loudness(vo):.1f} LUFS, SFX bus {meter.integrated_loudness(sfx):.1f} LUFS -> SFX is {meter.integrated_loudness(vo)-meter.integrated_loudness(sfx):.1f} LU under the voice')
print(f'mix LUFS={lufs:.2f} TP={20*np.log10(np.abs(resample_poly(mix,4,1,axis=0)).max()):.2f}dBTP vo_comp={vgr:.1f}dB vo_peak_lim={vlim:.1f}dB bus_comp={cgr:.1f}dB')
print(f'bad names: {len(bad_names)}  UI overlaps <0.12s unflagged: {len(overlaps)}', overlaps[:6])
print('transient problems:', PROBLEMS or 'NONE')
spots, k = [], 0
while k < len(lim):
    if lim[k] < -1:
        j = k
        while j < len(lim) and lim[j] < -0.2: j += 1
        spots.append((lim[k:j].min(), k / SR, (j - k) / SR * 1000)); k = j
    else: k += 1
print(f'limiter spots >1 dB: {len(spots)}; worst:', [f'{s[0]:.1f}dB@{s[1]:.2f}s' for s in sorted(spots)[:5]])
# which hard cues sit on top of spoken words (for the report)
on_vo = [(c[0], c[7]) for c in CUES if c[1] in ('whoosh', 'hits') and sm[int(c[0] * SR)] > 0.5]
print(f'whoosh/hit cues landing on speech: {len(on_vo)} of {sum(1 for c in CUES if c[1] in ("whoosh","hits"))}')
with open(OUT + '/cue_sheet_v1.txt', 'w') as f:
    f.write('time_s\tstem\tsource\tmixkit_title\tpeak_dBFS_pre_bus\talign\tpan\twhat_on_screen\n')
    for c in sorted(CUES, key=lambda c: c[0]):
        f.write(f'{c[0]:6.2f}\t{c[1]}\t{c[2]}\t{c[3]}\t{c[4]:.1f}\t{c[5]}\t{"" if c[6] is None else c[6]}\t{c[7]}\n')
