"""Nod SaaS Motion Edit v6 - UI SFX under an existing voice-over (no music).  v2: "less AI, more real".

v2 fixes over v1 (the v1 mix sounded synthetic / pasted-on in places):
  * sync on the real hit: every non-whoosh sound is placed by the first point where its
    1 ms envelope reaches 50 % of its peak (v1 used the 10 % point: 21 cues landed more than 50 ms late, worst 0.66 s)
  * synthetic sources out: sci-fi bleeps, pure-sine bass hits, ATM beeps, "futuristic" sweeps and
    tech hums/beds replaced by real objects (glass, paper, mouse clicks, switches, air, soft thumps)
  * small ticks are single real hits sliced from glass / paper / keyboard recordings, each used once
  * human timing: typing with uneven gaps and word pauses; small random level/pitch drift per cue
  * one shared soft room (short reverb send) so every sound sits in the same space
  * 35 whooshes instead of 43 (small pans and lifts now silent), SFX bus 14 LU under the VO (was 12)
  * softer ducking (35 ms in, 350 ms out) so the SFX do not pump around the words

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
    if mode == 'hit':                      # first point where the 1 ms envelope reaches 50 % of peak
        e = np.convolve(np.abs(y.mean(1)), np.ones(48) / 48, 'same')
        return int(np.argmax(e >= e.max() * 0.5))
    e = env(y.mean(1))
    return int(e.argmax()) if mode == 'pk' else int(np.argmax(e > e.max() * 0.1))

STEMS = {s: np.zeros((N, 2), np.float32) for s in ['hits', 'whoosh', 'ui', 'keys', 'accent', 'room']}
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
          st=0.0, pan=None, sweep=None, lp=None, layer=False, hum=True):
    assert i not in USED, f'Mixkit {i} already used at {USED[i]}s (only {note!r} now)'
    USED[i] = t
    if hum and stem in ('ui', 'accent'):   # human drift: no two cues at exactly the same level/pitch
        db += rng.uniform(-1.2, 1.2); st += rng.uniform(-0.25, 0.25)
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
KEYIDS = ['1386', '2540', '1389', '2537', '1387', '2532', '2531', '2536', '2538']
KP = {n: pool(i) for n, i in zip('ABCDEFGHI', KEYIDS)}
for i in KEYIDS: USED[i] = 'typing'
TAKEN = set()

def key(t, p, db, space=False, pan=0.0, note='key'):
    lst = KP[p]['space' if space else 'key']
    free = [d for d in lst if (d['src'], d['k']) not in TAKEN]
    assert free, f'out of key takes in pool {p}'
    d = free[rng.integers(len(free))]; TAKEN.add((d['src'], d['k']))
    put(t + rng.normal(0, 0.004), d['y'].copy(), 'keys', db + rng.uniform(-1, 1), 'hit', pan)
    CUES.append((t, 'keys', f"mixkit-{d['src']}#take{d['k']}", IDX[d['src']][0] + (' (space take)' if space else ''),
                 db, 'on', pan, note))

def typing(text, t0, t1, p, db, pan0, pan1, rate=11.0, note='typing'):
    """Human typing: uneven gaps (log-normal), a short pause after each word, accents on some keys."""
    n = max(2, int((t1 - t0) * rate) + 1)
    chars = [text[min(len(text) - 1, int(len(text) * j / n))] for j in range(n)]
    gaps = rng.lognormal(0, 0.35, n - 1)
    for j in range(1, n):
        if chars[j - 1] == ' ': gaps[j - 1] *= 1.6
    ts = t0 + (t1 - t0) * np.concatenate([[0], np.cumsum(gaps)]) / gaps.sum()
    for j, ch in enumerate(chars):
        acc = 1.5 if (j == 0 or chars[j - 1] == ' ') else rng.uniform(-2.5, 0.5)
        key(ts[j], p, db + acc, space=(ch == ' '), pan=pan0 + (pan1 - pan0) * j / (n - 1), note=f'{note}: "{ch}"')

# ---------- sliced single hits (glass tinks, paper flips): real recordings, each take used once ----------
def hits_pool(ids, ln, min_gap=0.06, rel=0.08):
    out = []
    for i in ids:
        y = load(i); m = y.mean(1); USED[i] = 'sliced pool'
        on = list(librosa.onset.onset_detect(y=m, sr=SR, units='samples', backtrack=True)) + [len(m)]
        for k, (a, b) in enumerate(zip(on[:-1], on[1:])):
            if (b - a) / SR < min_gap: continue
            s = y[a:a + min(int(ln * SR), b - a)].copy(); f = int(0.015 * SR)
            if len(s) < 3 * f: continue
            s[-f:] *= np.linspace(1, 0, f)[:, None]
            out.append(dict(src=i, k=k, y=s, pk=np.abs(s).max()))
    mx = max(d['pk'] for d in out)
    return [d for d in out if d['pk'] > mx * rel]
TP = {'glass': hits_pool(['2834', '172', '2836'], 0.45), 'paper': hits_pool(['1100', '1102', '1103', '1099'], 0.40)}

def tick(t, src, stem, db, note, st=0.0, pan=0.0, lp=None, layer=False):
    """One sliced take from a glass/paper pool or a keyboard pool (A-I), never reused."""
    lst = TP[src] if src in TP else KP[src]['key']
    free = [d for d in lst if (d['src'], d['k']) not in TAKEN]
    assert free, f'out of takes in {src}'
    d = free[rng.integers(len(free))]; TAKEN.add((d['src'], d['k']))
    y = d['y'].copy(); st = st + rng.uniform(-0.3, 0.3); db = db + rng.uniform(-1.0, 1.0)
    if st: y = resample_poly(y, 1000, int(round(1000 * 2 ** (st / 12))), axis=0).astype(np.float32)
    if lp: y = sosfilt(butter(2, lp, 'lp', fs=SR, output='sos'), y, axis=0).astype(np.float32)
    put(t, y, stem, db, 'hit', pan)
    if stem in ('ui', 'hits', 'accent'): UI_TIMES.append((t, layer, note))
    CUES.append((t, stem, f"mixkit-{d['src']}#take{d['k']}", IDX[d['src']][0] + ' (single take)', db, 'hit', pan, note))

# ============================ CUE SHEET v2 (Nod SaaS Motion Edit v6) ============================
# Palette: real objects only. GLASS (clinks, single tinks) + AIR (whooshes) + PAPER/GLASS slides
# + real mouse clicks / switches + soft lowpassed thumps for the 6 reveals. No bleeps, no sci-fi.
# Small ticks (rows, counters, chips, confirms) = single takes sliced from real recordings, never reused.
# Align: 'hit' = the sound's real attack lands on the frame; 'pk' only for whooshes/slides that swell.
H = 'hit'

# 1 OPEN 0-2.6
place(0.66, '2356', 'ui', -23, H, 'CHIP: BREAKING - NEW LAUNCH pill pops')
place(1.80, '2151', 'hits', -21, H, 'HIT 1: Nod logo lands (soft low thump)', lp=2500)
tick(1.81, 'glass', 'accent', -25, 'GLASS: Nod glass logo tink', layer=True)
place(2.27, '1468', 'whoosh', -20.5, 'pk', 'WHOOSH: big flash into the lavender ring')
place(2.45, '3109', 'accent', -29, H, 'ring glows (soft bell chime)', length=1.2, fade=0.5, layer=True)

# 2 pills 4.8-6.6
place(4.87, '2357', 'ui', -24, H, 'CHIP: Book a dinner table', length=0.3, pan=-0.3)
place(5.48, '2925', 'ui', -25, H, 'CHIP: Reply to client emails', pan=0.3)
place(6.30, '1317', 'ui', -25, H, 'CHIP: Order groceries', pan=-0.1)

# 3 agent cards 8.2-13.6
place(8.30, '1489', 'whoosh', -24.5, 'pk', 'WHOOSH: blur to the agent cards')
place(8.62, '1530', 'ui', -24, 'pk', 'CARD: ChatGPT Dots slides in', pan=-0.35)
place(9.77, '1525', 'ui', -25, 'pk', 'CARD: Claude Duet', pan=-0.1)
place(10.88, '1524', 'ui', -25, 'pk', 'CARD: Meta Muse', pan=0.15)
place(12.40, '2605', 'whoosh', -27.5, 'pk', 'cards pan left', sweep=(0.3, -0.3))
place(12.65, '2386', 'ui', -25, 'pk', 'CARD: Grok Bot', pan=0.4, layer=True)
place(13.30, '1471', 'whoosh', -22.5, 'pk', 'WHOOSH: fold transition')

# 4 model dropdown 14-18.4
place(14.10, '2161', 'ui', -25, 'pk', 'CARD: Model Auto dropdown flies in (air puff)')
place(16.37, '1111', 'ui', -19, H, 'CLICK: cursor opens the dropdown', length=0.12, fade=0.02)
tick(16.52, 'A', 'ui', -27, 'TICK: list rows stagger in', layer=True)
tick(16.63, 'B', 'ui', -28, 'TICK: list rows stagger in', layer=True)
tick(16.77, 'C', 'ui', -28, 'TICK: list rows stagger in', layer=True)
place(17.68, '1109', 'ui', -20, H, 'CLICK: select Llama local')

# 5 terminal 18.4-21.7
place(18.43, '1490', 'whoosh', -21.5, 'pk', 'WHOOSH: back to dark space')
place(18.68, '1526', 'ui', -22, 'pk', 'CARD: terminal card slides up (glass)')
typing("$ nod run --model llama-local", 19.40, 20.40, 'D', -31, -0.1, 0.1, rate=11, note='terminal')
key(20.58, 'E', -26, space=True, note='Enter key')
tick(20.76, 'F', 'ui', -29, 'TICK: output line 1')
tick(21.00, 'G', 'ui', -29, 'TICK: output line 2')
place(21.20, '2579', 'ui', -21, H, 'Local model toggle switches ON')
place(21.42, '2580', 'ui', -25, H, 'CHIP: running on your device')
tick(21.64, 'glass', 'ui', -25, 'GLASS: personal agent ready', st=2)

# 6 the orb visits your data 22.5-30.4
place(22.73, '2604', 'whoosh', -22.5, 'pk', 'WHOOSH: ripple transition')
place(23.68, '2936', 'ui', -26, H, 'GLASS: orb touches Scheduled tasks', length=0.6)
place(25.53, '154', 'ui', -27, H, 'GLASS: orb touches Info about you', length=0.6)
place(26.97, '2183', 'ui', -24, H, 'GLASS: orb touches Credit cards', length=0.6)
tick(27.73, 'glass', 'ui', -26, 'GLASS: orb touches Passwords')
place(28.77, '1491', 'whoosh', -24.5, 'pk', 'WHOOSH: push in')
place(28.90, '2358', 'ui', -25, H, 'CHIP: Logging in & doing things...', length=0.3, layer=True)
place(29.98, '931', 'accent', -24, H, 'Done on your behalf (service bell)', length=0.9, fade=0.4)
place(30.40, '2607', 'whoosh', -21.5, 'pk', 'WHOOSH: to dark')

# 7 "Set Nod by N8N step by step" 32-36
place(32.85, '2153', 'hits', -22, H, 'HIT 2: Nod blue box punches in (soft thump)', lp=2200)
place(32.86, '2857', 'ui', -25, H, 'box locks in (gear tap)', layer=True)
place(35.75, '810', 'ui', -26, H, 'progress bar extends (tape measure)')

# 8 laptop problem 36-49
place(36.27, '1481', 'whoosh', -21.5, 'pk', 'WHOOSH: into the keyboard-cube scene')
place(36.50, '1522', 'ui', -25, 'pk', 'CARD: laptop card rises', layer=True)
place(39.88, '2384', 'ui', -25, 'pk', 'CARD: card expands - needs to be turned on')
place(40.83, '2182', 'ui', -24, H, 'laptop lid shuts (muffled wood knock)', lp=1500)
place(42.90, '1482', 'whoosh', -23.5, 'pk', 'WHOOSH: pull back')
place(43.10, '2585', 'ui', -24, H, 'server card powers on (switch)')
place(44.57, '2364', 'ui', -26, H, 'CHIP: 24/7 online', length=0.25)
place(48.05, '3005', 'ui', -25, H, 'CHIP: second chip', length=0.3)
place(48.70, '1461', 'whoosh', -24.5, 'pk', 'WHOOSH: blur into the bubbles scene')

# 9 chapters 50-56.7 (paper flips)
tick(51.08, 'paper', 'ui', -24, 'ROW: 01 How to set it up')
tick(52.58, 'paper', 'ui', -24, 'ROW: 02 Tasks you can give Nod')
tick(55.97, 'paper', 'ui', -24, 'ROW: 03 Is it actually worth it?')

# 10 Nod node + agents 56.7-61
place(56.80, '1464', 'whoosh', -24.5, 'pk', 'WHOOSH: blur')
place(57.15, '1124', 'ui', -24, H, 'orb drops into place (bubble)')
tick(57.42, 'glass', 'ui', -26, 'CHIP: Dots (line connects)', pan=-0.3, st=-1)
tick(57.80, 'glass', 'ui', -26, 'CHIP: Duet', pan=0.3, st=1)
tick(58.22, 'glass', 'ui', -27, 'CHIP: Bot', pan=-0.2)
tick(60.95, 'glass', 'ui', -27, 'CHIP: Muse', pan=0.2, st=2)

# 11 "Let's find that out" -> Hostinger 61-70
place(61.20, '1469', 'whoosh', -21.5, 'pk', 'WHOOSH: to dark')
place(63.20, '1474', 'whoosh', -24.5, 'pk', 'WHOOSH: blur to the browser mockup', length=1.4, fade=0.4)
place(63.45, '1527', 'ui', -25, 'pk', 'CARD: browser window slides up (glass)', layer=True)
place(66.60, '2625', 'whoosh', -24.5, 'pk', 'zoom in')
place(66.92, '2365', 'ui', -26, H, 'CHIP: Link in the description', length=0.25)
place(68.40, '2637', 'whoosh', -26.5, 'pk', 'zoom back out')
place(69.45, '1908', 'ui', -24, 'pk', 'layout rearranges (soft slide)')

# 12 pricing 70-90
place(70.25, '3115', 'whoosh', -23.5, 'pk', 'WHOOSH: into the cubes scene')
place(70.45, '2380', 'ui', -24, H, 'CARD: KVM 1 drops', pan=-0.35, layer=True)
place(70.80, '2383', 'ui', -24, H, 'CARD: KVM 2 drops')
place(71.10, '1105', 'ui', -24, H, 'CARD: KVM 4 drops', pan=0.35)
place(72.95, '1492', 'whoosh', -23.5, 'pk', 'WHOOSH: push in')
place(83.12, '1117', 'ui', -21, H, 'CLICK: KVM 2 chosen', length=0.15)
place(83.95, '333', 'ui', -26, H, 'CHIP: Best for agents badge (soft button)', length=0.3)
tick(85.43, 'H', 'ui', -25, 'TICK: RAM 2 -> 4')
tick(85.55, 'H', 'ui', -25, 'TICK: RAM 4 -> 6', layer=True)
tick(85.69, 'H', 'ui', -24, 'TICK: RAM 6 -> 8 GB', layer=True)
for j, tt in enumerate([86.84, 86.90, 86.95, 87.00, 87.05, 87.11, 87.18, 87.27, 87.38, 87.52]):   # odometer: fast then slowing down
    tick(tt, 'I', 'ui', -28 + j * 0.3, f'TICK: disk counter rolls ({j + 1}/10)', layer=True)
tick(87.65, 'glass', 'ui', -25, 'GLASS: 100 GB lands', st=1, layer=True)
place(88.20, '2632', 'whoosh', -25.5, 'pk', 'camera move')

# 13 choose plan + code 90-99.4
place(90.33, '2997', 'ui', -20, H, 'CLICK: Choose plan', length=0.2)
place(91.40, '168', 'whoosh', -24.5, 'pk', 'pull back')
place(91.97, '1167', 'whoosh', -24.5, 'pk', 'WHOOSH: long wind pass to dark', length=2.6, fade=0.9, layer=True)
place(93.75, '1137', 'ui', -25, H, 'YOUR CODE box snaps in (shutter)')
place(96.27, '2655', 'hits', -22, H, 'HIT 3: deal box pops')
place(96.30, '1939', 'ui', -27, H, 'coins (best deal)', layer=True)
tick(97.80, 'glass', 'ui', -26, 'CHIP: 12 month', pan=-0.2)
tick(98.40, 'glass', 'ui', -26, 'CHIP: 24 month', pan=0.2, st=2)
place(99.40, '167', 'whoosh', -22.5, 'pk', 'WHOOSH: to the billing window', length=1.6, fade=0.4)

# 14 billing 100-107.5
place(100.35, '2577', 'ui', -21, H, 'CLICK: 12 months')
typing("YOURCODE", 102.00, 102.60, 'A', -31, 0.0, 0.15, rate=12, note='coupon')
tick(102.92, 'glass', 'ui', -24, 'GLASS: coupon Applied', st=3)
key(103.42, 'B', -27, space=True, note='dropdown opens (soft thock)')
place(106.55, '1113', 'ui', -20, H, 'CLICK: India')
place(107.70, '2627', 'whoosh', -21.5, 'pk', 'WHOOSH: to dark')

# 15 install? -> cloud server -> app 110-119.5
place(110.03, '2112', 'hits', -23, H, 'HIT 4: install? box pops (soft thump)', lp=1800)
place(110.90, '1493', 'whoosh', -22.5, 'pk', 'WHOOSH: ripple to the cloud server', start=0.9, length=1.3, fade=0.4)
tick(113.43, 'glass', 'ui', -24, 'CHIP: 24/7')
place(114.75, '2608', 'whoosh', -24.5, 'pk', 'blur')
place(115.00, '1101', 'ui', -25, 'pk', 'CARD: app window rises', layer=True)
typing("Nod", 115.40, 115.58, 'C', -31, 0.0, 0.1, rate=12, note='search')
tick(115.66, 'paper', 'ui', -28, 'TICK: result row appears')
place(116.55, '275', 'ui', -21, H, 'CLICK: Nod result row')
place(118.60, '1120', 'ui', -21, H, 'CLICK: Confirm')
place(119.15, '3161', 'whoosh', -22.5, 'pk', 'WHOOSH: to the summary card')
place(119.40, '1104', 'ui', -25, 'pk', 'CARD: KVM 2 - Nod - India summary', layer=True)

# 16 continue, log in, pay 121-130
place(122.40, '1125', 'ui', -21, H, 'CLICK: Continue')
place(122.67, '1473', 'whoosh', -23.5, 'pk', 'WHOOSH: blur to Log in')
tick(123.75, 'glass', 'ui', -25, 'GLASS: Logged into account', st=1)
place(124.40, '1484', 'whoosh', -25.5, 'pk', 'payment card pans in', length=1.0, fade=0.3)
place(124.88, '182', 'ui', -25, 'pk', 'credit card slides in', layer=True)
place(127.00, '1119', 'ui', -21, H, 'CLICK: Pay now')
place(127.43, '175', 'whoosh', -24.5, 'pk', 'push in')
place(127.55, '601', 'accent', -23, H, 'Payment successful (bell)', length=1.2, fade=0.4)
place(127.58, '2003', 'ui', -28, H, 'coins', layer=True)
place(129.60, '174', 'whoosh', -26.5, 'pk', 'zoom out')

# 17 setup wizard 131-142
place(131.25, '1168', 'whoosh', -22.5, 'pk', 'WHOOSH: blur into the setup wizard')
for j, tt in enumerate([134.12, 134.22, 134.33]):
    tick(tt, 'E', 'ui', -28, f'TICK: location option {j + 1} appears', layer=True)
place(135.65, '1366', 'ui', -23, H, 'CLICK: Mumbai, India')
place(137.40, '166', 'whoosh', -24.5, 'pk', 'step -> Operating system')
for j, tt in enumerate([137.85, 137.97, 138.10]):
    tick(tt, 'paper', 'ui', -26, f'CARD: OS tile {j + 1} appears', layer=True)
place(139.15, '2995', 'ui', -24, H, 'CLICK: first OS tile (firm press)', length=0.3)
tick(139.37, 'glass', 'ui', -27, 'GLASS: OS selected', st=2, layer=True)

# 18 application = Nod 142.7-151
place(142.80, '164', 'whoosh', -24.5, 'pk', 'step -> Application')
tick(143.42, 'glass', 'ui', -26, 'GLASS: Nod ring appears', st=-2)
place(145.30, '562', 'hits', -25, H, 'Nod card lights up (soft hand-drum thump)', lp=1500)
place(145.32, '3108', 'accent', -26, H, 'Nod card glow (crystal chime)', length=1.4, fade=0.6, layer=True)
tick(149.65, 'glass', 'ui', -26, 'CHIP: Self-hosted AI agent', st=1)

# 19 password 151-162
place(151.10, '1465', 'whoosh', -23.5, 'pk', 'WHOOSH: step -> Create a password')
typing("**************", 157.20, 157.95, 'F', -32, 0.0, 0.1, rate=12, note='password')
tick(158.05, 'glass', 'ui', -26, 'GLASS: Strong', st=3)
place(159.50, '1131', 'ui', -23, H, 'CLICK: copy password', length=0.15, fade=0.02)
tick(159.68, 'paper', 'ui', -28, 'CHIP: Copied')
place(161.95, '1133', 'ui', -25, H, 'CLICK: Set up (shutter)')

# 20 setting up your VPS 162.2-165.4
place(162.30, '1486', 'whoosh', -22.5, 'pk', 'WHOOSH: into the server scene', length=1.6, fade=0.5)
place(162.60, '558', 'hits', -24, H, 'HIT 5: server icon lands (soft drum thump)', lp=1800)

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
# ---------- v2: tone + one shared soft room ----------
def shelf(x, f0, gdb):                     # high shelf (RBJ), S = 0.7
    A = 10 ** (gdb / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / 2 * np.sqrt((A + 1 / A) * (1 / 0.7 - 1) + 2); c = np.cos(w)
    b = [A * ((A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al)]
    a = [(A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0).astype(np.float32)
hp = butter(2, 140, 'hp', fs=SR, output='sos')
for s in ('ui', 'accent', 'keys'):
    STEMS[s] = shelf(sosfilt(hp, STEMS[s], axis=0).astype(np.float32), 8000, -2.5)   # less digital fizz, no rumble under the VO
# room: 0.5 s decay, 15 ms pre-delay, 300 Hz-7 kHz, L/R decorrelated
from scipy.signal import fftconvolve
rr = np.random.default_rng(3); L = int(0.9 * SR); tt = np.arange(L) / SR
IR = np.stack([rr.standard_normal(L), rr.standard_normal(L)], 1) * np.exp(-6.91 * tt / 0.5)[:, None]
IR = sosfilt(butter(2, [300, 7000], 'bp', fs=SR, output='sos'), IR, axis=0)
IR = np.concatenate([np.zeros((int(0.015 * SR), 2)), IR]); IR /= np.sqrt((IR ** 2).sum(0))
SEND = {'ui': 0.36, 'accent': 0.48, 'keys': 0.16, 'hits': 0.24, 'whoosh': 0.13}
dry = sum(STEMS[s] * g for s, g in SEND.items()).mean(1)
STEMS['room'] = np.stack([fftconvolve(dry, IR[:, c])[:N] for c in (0, 1)], 1).astype(np.float32)
sfx = sum(STEMS.values())
sfx_gain = 10 ** ((-29.0 - meter.integrated_loudness(sfx)) / 20)      # v2: SFX ~14 LU under the VO (subtler = more real)
band = sosfilt(butter(4, [150, 4000], 'bp', fs=SR, output='sos'), vo.mean(1))
h = int(0.01 * SR); nb = len(band) // h
rms = np.sqrt((band[:nb * h].reshape(nb, h) ** 2).mean(1)); db = 20 * np.log10(rms + 1e-9)
act = (db > np.percentile(db, 90) - 22).astype(np.float32)
a, r = np.exp(-1 / (0.035 / 0.01)), np.exp(-1 / (0.35 / 0.01))      # v2: 35 ms in, 350 ms out (less pumping)
sm = np.zeros_like(act); v = 0.0
for k in range(len(act)):
    c = a if act[k] > v else r; v = c * v + (1 - c) * act[k]; sm[k] = v
sm = np.repeat(sm, h); sm = np.concatenate([sm, np.full(N - len(sm), sm[-1])])[:N]
DUCK = {'ui': -3.5, 'keys': -3.5, 'accent': -3.0, 'whoosh': -2.0, 'hits': -2.0, 'room': -4.0}   # transitions keep their push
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
sf.write(OUT + '/Nod_v6_SFX_VO_mix_v2.wav', mix, SR, subtype='PCM_24')
sf.write(OUT + '/stems/voiceover.wav', vo, SR, subtype='PCM_24')
for s in STEMS: sf.write(f'{OUT}/stems/sfx_{s}.wav', STEMS[s], SR, subtype='PCM_24')
lufs = meter.integrated_loudness(mix)
print(f'room send {meter.integrated_loudness(STEMS["room"]):.1f} LUFS'); print(f'cues={len(CUES)} whooshes={whooshes} mixkit_files={len(set(ids))} key_takes={len(TAKEN)}')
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
with open(OUT + '/cue_sheet_v2.txt', 'w') as f:
    f.write('time_s\tstem\tsource\tmixkit_title\tpeak_dBFS_pre_bus\talign\tpan\twhat_on_screen\n')
    for c in sorted(CUES, key=lambda c: c[0]):
        f.write(f'{c[0]:6.2f}\t{c[1]}\t{c[2]}\t{c[3]}\t{c[4]:.1f}\t{c[5]}\t{"" if c[6] is None else c[6]}\t{c[7]}\n')
