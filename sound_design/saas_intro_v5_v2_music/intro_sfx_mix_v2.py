"""SaaS Intro v5 (transitions) - UI SFX under an existing voice-over.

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

Usage: python3 -I intro_sfx_mix_v1.py <mixkit_w48_dir> <index_ok.json> <voiceover.wav> <out_dir>
"""
import sys, os, json, numpy as np, soundfile as sf, librosa, pyloudnorm as pyln
from scipy.signal import resample_poly, butter, sosfilt, lfilter
from scipy.ndimage import minimum_filter1d

W, IDXF, VOF, OUT = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
IDX = json.load(open(IDXF))
SR = 48000; DUR = 96.6; N = int(SR * DUR)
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

# tonal SFX tuned into the music key (A minor): st = semitones
# extra typing pools for a long video
KP['E'] = pool('1387'); KP['F'] = pool('2532'); USED['1387'] = USED['2532'] = 'typing'

# ============================ CUE SHEET (SaaS Intro v5) ============================
# Families (one per element, different take each time):
#  WHOOSH  real camera moves only      | SLIDE   carousel steps (1533,3120,2605,2622)
#  CARD    windows / cards appear      : paper + soft interface (1530,2380,2574,2578,913,1105,2383,1104)
#  CHIP    small pills / tags          : pops (2356,2357,2358,2364,2365,3005,1124,2925,2580,2579,2585)
#  CLICK   real cursor / send presses  : 1111,1113,2997,1117,275,1109,2577
#  RESULT  "done" chips after a prompt : high-tech bleeps (2519,2521,2520,2866)
#  CHECK   terminal steps              : 1120,1119
#  STEP    style panels swap           : paper pages (1101,1106,1108,2386,1381)
#  SEG     progress segments           : single keys (2533,2534,3124,2541)
#  STAMP   stickers that slap on       : 2995 stapler, 2167 slap
#  TONE    good / bad answers          : 2870 correct, 2867 confirm, 2569 negative, 1110 error
#  HIT     the 5 big reveals only      : 2299,2303,2655,2151,772

# 1 HOOK "Two videos." 0-9.5
place(0.27, '2625', 'whoosh', -20, 'pk', 'WHOOSH: title pulls out of blur')
place(0.95, '2619', 'whoosh', -24, 'pk', 'title floats up to the top')
place(1.90, '1530', 'ui', -21, 'pk', 'CARD: editor video card lands')
place(2.45, '2356', 'ui', -24, 'on', 'CHIP: Pro video editor', length=0.3, pan=-0.35)
place(3.78, '2357', 'ui', -23, 'on', 'CHIP: 9 hours', length=0.3, pan=-0.3)
place(5.12, '2380', 'ui', -21, 'pk', 'CARD: Claude video card slides in', pan=0.35)
place(6.30, '2358', 'ui', -24, 'on', 'CHIP: Claude', length=0.35, pan=0.3)
place(7.32, '2364', 'ui', -23, 'on', 'CHIP: 8 minutes', length=0.25, pan=0.35)
place(8.00, '1380', 'ui', -24, 'on', '8 -> 10 minutes (number flip)', pan=0.35)
place(9.70, '2365', 'ui', -25, 'on', 'labels A and B pop', length=0.2)

# 2 QUIZ -> REVEAL 11.5-15.3
place(12.60, '1111', 'ui', -19, 'on', 'CLICK: cursor picks video B', length=0.12, fade=0.02, pan=0.35)
place(12.78, '2870', 'accent', -21, 'on', 'TONE: Edited by Claude = correct answer', length=0.7, pan=0.3)
place(12.80, '2299', 'hits', -22, 'on', 'HIT 1: answer reveal (short bass)', length=0.7, fade=0.3, layer=True)
place(13.03, '2627', 'whoosh', -18, 'pk', 'WHOOSH: camera pushes into video B')
place(13.40, '810', 'ui', -22, 'on', 'scrubber bar extends (tape measure)', layer=True)

# 3 PROMPTING DEMO 15.3-23.3
place(15.47, '1468', 'whoosh', -19, 'pk', 'WHOOSH: blur into the prompt demo')
place(15.62, '2574', 'ui', -24, 'on', 'CARD: editor + prompt bar appear', length=0.6, layer=True)
typing("Add a glow effect", 15.90, 16.40, 'A', -31, -0.15, 0.05, rate=9, note='prompt 1')
place(16.43, '2925', 'ui', -24, 'on', 'character pops into the frame')
place(16.60, '3108', 'accent', -30, 'on', 'glow switches on (crystal chime)', length=0.8, fade=0.4, st=-1)
place(16.88, '1113', 'ui', -20, 'on', 'CLICK: send prompt 1', pan=0.2)
place(17.12, '2519', 'ui', -25, 'on', 'RESULT: Glow effect chip', length=0.3, pan=0.45, st=-1)
typing("Change the background", 17.70, 18.40, 'B', -31, -0.15, 0.05, rate=9, note='prompt 2')
place(18.85, '2997', 'ui', -21, 'on', 'CLICK: send prompt 2', length=0.25, pan=0.2)
place(19.40, '1124', 'ui', -25, 'on', 'dark shape grows behind character', pan=0.3)
place(19.55, '1527', 'ui', -22, 'pk', 'background wipes across (glass slide)', pan=0.2, layer=True)
place(19.75, '2521', 'ui', -26, 'on', 'RESULT: New background chip', length=0.3, pan=0.45, st=-1)
typing("Add a title", 19.95, 20.40, 'C', -31, -0.15, 0.05, rate=9, note='prompt 3')
place(20.68, '1117', 'ui', -21, 'on', 'CLICK: send prompt 3', length=0.15, pan=0.2)
place(20.85, '1365', 'ui', -22, 'on', 'TITLE stamps onto the frame', layer=True)
place(20.99, '2520', 'ui', -26, 'on', 'RESULT: Title added chip', length=0.25, pan=0.45, st=1)
typing("Send the title behind me", 21.55, 22.40, 'D', -31, -0.15, 0.05, rate=9, note='prompt 4')
place(22.75, '275', 'ui', -21, 'on', 'CLICK: send prompt 4', pan=0.2)
place(22.98, '2576', 'ui', -24, 'on', 'title slides behind the character', length=0.4)
place(23.12, '2866', 'ui', -26, 'on', 'RESULT: Title behind you chip', length=0.25, pan=0.45)

# 4 DIFFERENT STYLES carousel 23.3-31.8
place(23.40, '1469', 'whoosh', -18, 'pk', 'WHOOSH: whip out of the demo')
place(24.45, '2383', 'ui', -20, 'on', 'CARD: style cards slide in from right', pan=0.4)
place(26.40, '2622', 'whoosh', -24, 'pk', 'SLIDE 1: Retro Gradient zooms to front')
place(27.23, '1533', 'whoosh', -24, 'pk', 'SLIDE 2: carousel -> 8-Bit Pixel', sweep=(0.3, -0.2))
place(28.60, '3120', 'whoosh', -26, 'pk', 'SLIDE 3: carousel -> Hand-drawn', sweep=(0.3, -0.2))
place(30.73, '2605', 'whoosh', -24, 'pk', 'SLIDE 4: carousel -> SaaS Explainer', sweep=(0.3, -0.2))

# 5 STAR MATTE -> "Now I'll be honest" 31.8-36.4
place(32.07, '1465', 'whoosh', -19, 'pk', 'WHOOSH: star matte opens', length=1.4, fade=0.3)
place(32.50, '2608', 'whoosh', -21, 'pk', 'iris cut to the honest scene', layer=True)
place(32.90, '1317', 'ui', -25, 'on', 'character pops in (water drop)')
place(36.27, '2569', 'accent', -22, 'on', 'TONE: Not really chip (no!)', length=0.5, pan=-0.1)
place(36.32, '2384', 'ui', -25, 'on', '"replace" gets struck through', layer=True)
place(36.57, '1471', 'whoosh', -18, 'pk', 'WHOOSH: tilt-whip to Better/Faster')

# 6 EDITORS + CLAUDE 37-41
place(37.05, '3005', 'ui', -24, 'on', 'CHIP: Editors', length=0.3, pan=-0.15)
place(37.80, '2580', 'ui', -23, 'on', 'CHIP: + Claude', pan=0.15)
place(38.90, '1105', 'ui', -23, 'pk', 'CARD: Better card rises', pan=-0.3)
place(39.10, '2621', 'ui', -26, 'on', 'quality bar fills', layer=True, pan=-0.3)
place(39.35, '2578', 'ui', -24, 'on', 'CARD: Faster card rises', length=0.5, pan=0.3)
place(39.55, '2369', 'ui', -26, 'on', '9 hrs gets struck out (pencil)', length=0.35, fade=0.1, pan=0.3)
place(39.80, '2867', 'accent', -23, 'on', 'TONE: -> 10 min', length=0.6, pan=0.3)

# 7 GROWING CREATORS 41-47
place(41.20, '1489', 'whoosh', -19, 'pk', 'WHOOSH: blur to creator card')
place(41.62, '913', 'ui', -24, 'on', 'CARD: creator profile opens', length=0.5)
place(41.95, '2368', 'ui', -27, 'on', 'growth line draws (pen)', start=1.9, length=0.4, fade=0.15, layer=True)
place(42.95, '2585', 'ui', -26, 'on', 'CHIPS: Creator / Solo editor', pan=-0.1)
typing("Edits my own videos with Claude", 43.30, 44.50, 'E', -32, -0.2, 0.1, rate=9, note='bio')
place(44.83, '2579', 'ui', -23, 'on', 'Follow button rises', length=0.25)
place(46.20, '2995', 'hits', -20, 'on', 'STAMP: 0 editor fees sticker', pan=0.35)
place(47.13, '2616', 'whoosh', -18, 'pk', 'WHOOSH: zoom through to The full process')

# 8 THE FULL PROCESS 48-63
place(48.95, '3123', 'ui', -26, 'on', 'LIVE pill switches on', length=0.6, fade=0.3, pan=0.25, st=1)
place(50.05, '2575', 'ui', -24, 'on', 'CARD: step 01 card appears', length=0.4)
place(52.55, '2533', 'ui', -26, 'on', 'SEG 1 fills', length=0.25)
place(52.75, '2534', 'ui', -27, 'on', 'SEG 2 fills', length=0.25)
place(52.95, '3124', 'ui', -27, 'on', 'SEG 3 fills', length=0.25)
place(53.15, '2541', 'ui', -26, 'on', 'SEG 4 fills', length=0.25)
place(53.73, '2632', 'whoosh', -22, 'pk', 'WHOOSH (soft): camera pans along path to 02')
place(55.73, '1101', 'ui', -20, 'on', 'STEP 1: Documentary panel', length=0.5, pan=0.35)
place(57.25, '1106', 'ui', -22, 'on', 'STEP 2: Whiteboard explainer', length=0.5, pan=0.35)
place(58.50, '2386', 'ui', -22, 'pk', 'STEP 3: Paper animation', start=0.9, length=0.5, pan=0.35)
place(59.82, '1104', 'ui', -23, 'on', 'STEP 4: Pop art', pan=0.35)
place(60.25, '1381', 'ui', -24, 'on', 'STEP 5: Tech breakdown (last step, return)', start=0.75, length=0.45, pan=0.35)
place(62.97, '3115', 'whoosh', -18, 'pk', 'WHOOSH: whip to By the way')

# 9 CLAUDE CODE TERMINAL 63-69
place(64.20, '2617', 'ui', -24, 'on', 'CARD: terminal window rises')
typing("$ claude", 65.55, 65.85, 'F', -31, 0.0, 0.0, rate=9, note='terminal cmd')
typing("> edit my video in SaaS motion style", 66.00, 66.95, 'A', -32, -0.1, 0.1, rate=9, note='terminal prompt')
place(67.15, '1120', 'ui', -25, 'on', 'CHECK: Reading the voiceover', length=0.15, pan=-0.1)
place(67.45, '1137', 'ui', -27, 'on', 'CHIP: Free plan (shutter tick)', layer=True)
place(67.60, '1119', 'ui', -25, 'on', 'CHECK: Building scenes', length=0.2, pan=-0.1)
place(68.75, '1110', 'accent', -23, 'on', 'TONE: Not available (error)', pan=0.2)
place(69.03, '1461', 'whoosh', -19, 'pk', 'WHOOSH: blur to I recently')

# 10 FREE VIDEO 69.5-74
place(70.05, '1109', 'ui', -24, 'on', 'CARD: old video card rises', length=0.4)
typing("Use Claude Code completely free", 71.20, 72.20, 'B', -32, -0.2, 0.1, rate=9, note='video caption')
place(72.42, '2167', 'hits', -19, 'on', 'STAMP: FREE sticker slaps on', pan=0.35, length=0.5)
place(72.44, '772', 'hits', -25, 'pk', 'HIT 2: FREE impact under the slap', lp=900, layer=True)
place(73.97, '168', 'whoosh', -18, 'pk', 'WHOOSH: whip to Choose')

# 11 OPTIONS 74.8-81
place(74.90, '1108', 'ui', -25, 'on', 'CARD: Option 1 card fades in', length=0.5, pan=-0.3)
place(76.45, '1993', 'ui', -24, 'on', 'CHIP: The best option (coins)', length=0.4, pan=-0.3)
place(76.85, '1531', 'ui', -26, 'on', 'CARD: Option 2 card appears', length=0.6, pan=0.3)
place(77.73, '2577', 'ui', -24, 'on', 'video thumbnail pops into card 2', pan=0.35)
place(79.57, '2858', 'ui', -21, 'on', 'CLICK: cursor presses play', length=0.35, pan=0.35)

# 12 GIVEAWAY 81-87
place(81.20, '3161', 'whoosh', -20, 'pk', 'WHOOSH: second star matte', start=0.6, length=1.4, fade=0.4)
place(81.63, '2618', 'whoosh', -22, 'pk', 'iris cut to the giveaway', layer=True)
place(81.95, '2389', 'ui', -26, 'pk', 'gift box + GIVEAWAY card land (wrapping paper)')
place(83.85, '2303', 'hits', -20, 'on', 'HIT 3: Claude Pro reveal', lp=500, length=1.2, fade=0.5)
place(83.87, '933', 'accent', -25, 'on', 'Claude Pro bell (warm)', length=1.6, fade=0.9, layer=True)
place(84.05, '1939', 'ui', -29, 'on', 'CHIP: 1 month', length=0.3, layer=True)
place(85.70, '931', 'accent', -24, 'on', 'CHIP: FREE (service bell ding)', pan=0.3)
place(85.80, '2996', 'ui', -27, 'on', 'confetti bursts (paper)', layer=True)
place(87.63, '1493', 'whoosh', -18, 'pk', 'WHOOSH: spin transition to How to win')

# 13 HOW TO WIN -> LET'S GO 87.8-93
place(87.85, '3118', 'ui', -24, 'on', 'character pops in, waving', length=0.25)
place(90.55, '911', 'ui', -26, 'on', 'CHIP: Revealed later in this video (hint)', length=0.8, fade=0.3, pan=0.3, st=-1)
place(91.67, '2620', 'whoosh', -23, 'pk', 'character shrinks to the corner')
place(92.20, '2151', 'hits', -21, 'on', "HIT 4: Let's get started.", length=0.5)
place(93.17, '1490', 'whoosh', -19, 'pk', 'WHOOSH: blur to Download')

# 14 DOWNLOAD 93-96.6
place(93.35, '2573', 'ui', -24, 'on', 'CARD: app window appears', length=0.35)
place(95.40, '221', 'ui', -24, 'on', 'Download button pops in', length=0.25)
place(96.30, '2843', 'ui', -21, 'on', 'CLICK: Download pressed', length=0.25)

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


# ---------- MUSIC: Mixkit "Pop Track 06" (Lily J), 123 BPM, A minor, edited to the picture ----------
MUSF = os.environ.get('MUSIC_WAV')
BAR = 4 * 60 / 123.03                                   # measured: 123.03 BPM, bar = 1.951 s
G0 = 32.970 - 16 * BAR                                  # grid anchored on the drop kick (bar 16 at 32.970 s in the track)
bar = lambda k: G0 + k * BAR                            # bar 8 = hats in, bar 16 = drop, bar 52 = outro, bar 56 = ending
V_DROP = 32.50                                          # drop lands on the star-matte iris cut
V_SPL1 = V_DROP - 2 * BAR                               # 28.60 s: under carousel slide 3
V_SPL2 = V_SPL1 + (bar(44) - bar(14))                   # 87.12 s: under the spin transition
SEGS = [  # (video_start, track_start, track_end)
    (0.0,    bar(16) - V_SPL1, bar(16)),                # intro; hats (bar 8) come in at 12.99 s on the push-in
    (V_SPL1, bar(14), bar(44)),                         # bars 14-15 played again (10-bar build), DROP, full section
    (V_SPL2, bar(52), bar(57) + 1.0),                   # jump 8 bars to the outro; ending rings out at ~95 s
]
mus_raw, msr = sf.read(MUSF, always_2d=True); assert msr == SR; mus_raw = mus_raw.astype(np.float32)
music = np.zeros((N, 2), np.float32); XF = int(0.03 * SR)    # 30 ms equal-power crossfade that ENDS on the bar line
SPLICES = []
for j, (v0, t0, t1) in enumerate(SEGS):
    pre = 0 if j == 0 else XF
    seg = mus_raw[int(t0 * SR) - pre:int(t1 * SR)].copy()
    if j > 0: seg[:XF] *= np.sin(np.linspace(0, np.pi / 2, XF))[:, None]
    if j < len(SEGS) - 1: seg[-XF:] *= np.cos(np.linspace(0, np.pi / 2, XF))[:, None]
    s0 = int(v0 * SR) - pre; e = min(N, s0 + len(seg)); music[s0:e] += seg[:e - s0]
    if j: SPLICES.append(v0)
fi = int(0.3 * SR); music[:fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(0.25 * SR); music[-fo:] *= np.linspace(1, 0, fo)[:, None]
# EQ pocket for the voice: -3 dB bell at 2.5 kHz
def peq(x, f0, gdb, q):
    A = 10 ** (gdb / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q)
    b = [1 + al * A, -2 * np.cos(w), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w), 1 - al / A]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0).astype(np.float32)
music = peq(music, 2500, -3.0, 1.0)
music *= 10 ** ((-29.0 - meter.integrated_loudness(music)) / 20)
# automation: small dip for the "honest" beat, back up on the whip to Better/Faster
auto = np.zeros(N, np.float32)
def ramp_db(a, b, db, rin=0.4, rout=0.15):
    ia, ib = int(a * SR), int(b * SR); ri, ro = int(rin * SR), int(rout * SR)
    auto[ia:ib] = np.minimum(auto[ia:ib], db)
    auto[ia - ri:ia] = np.minimum(auto[ia - ri:ia], np.linspace(0, db, ri)); auto[ib:ib + ro] = np.minimum(auto[ib:ib + ro], np.linspace(db, 0, ro))
ramp_db(33.2, 36.35, -3.0)
# duck under the voice: -3 dB, slower than the SFX duck (80 ms in, 400 ms out)
a8, r4 = np.exp(-1 / (0.08 / 0.01)), np.exp(-1 / (0.40 / 0.01)); sm2 = np.zeros_like(act); v = 0.0
for k in range(len(act)):
    c = a8 if act[k] > v else r4; v = c * v + (1 - c) * act[k]; sm2[k] = v
sm2 = np.repeat(sm2, h); sm2 = np.concatenate([sm2, np.full(N - len(sm2), sm2[-1])])[:N]
music *= (10 ** ((auto - 3.0 * sm2) / 20))[:, None]

# ---------- mix + master ----------
mix = vo + sfx + music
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
gpost = 10 ** ((meter.integrated_loudness(mix) - meter.integrated_loudness(vo + sfx + music)) / 20)
os.makedirs(OUT + '/stems', exist_ok=True)
sf.write(OUT + '/stems/music.wav', music, SR, subtype='PCM_24')
sf.write(OUT + '/SaaS_Intro_v5_SFX_VO_Music_mix_v2.wav', mix, SR, subtype='PCM_24')
sf.write(OUT + '/stems/voiceover.wav', vo, SR, subtype='PCM_24')
for s in STEMS: sf.write(f'{OUT}/stems/sfx_{s}.wav', STEMS[s], SR, subtype='PCM_24')
lufs = meter.integrated_loudness(mix)
print(f'cues={len(CUES)} whooshes={whooshes} mixkit_files={len(set(ids))} key_takes={len(TAKEN)}')
print(f'VO {meter.integrated_loudness(vo):.1f} LUFS, SFX bus {meter.integrated_loudness(sfx):.1f} LUFS -> SFX is {meter.integrated_loudness(vo)-meter.integrated_loudness(sfx):.1f} LU under the voice')
print(f'music {meter.integrated_loudness(music):.1f} LUFS -> {meter.integrated_loudness(vo)-meter.integrated_loudness(music):.1f} LU under the voice; splices at', [round(x,2) for x in SPLICES])
print(f'mix LUFS={lufs:.2f} TP={20*np.log10(np.abs(resample_poly(mix,4,1,axis=0)).max()):.2f}dBTP vo_comp={vgr:.1f}dB bus_comp={cgr:.1f}dB')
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
with open(OUT + '/cue_sheet_v2.txt', 'w') as f:
    f.write('time_s\tstem\tsource\tmixkit_title\tpeak_dBFS_pre_bus\talign\tpan\twhat_on_screen\n')
    for c in sorted(CUES, key=lambda c: c[0]):
        f.write(f'{c[0]:6.2f}\t{c[1]}\t{c[2]}\t{c[3]}\t{c[4]:.1f}\t{c[5]}\t{"" if c[6] is None else c[6]}\t{c[7]}\n')
