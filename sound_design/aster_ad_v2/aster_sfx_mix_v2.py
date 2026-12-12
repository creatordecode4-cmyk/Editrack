"""Aster ad v2 - UI-type SFX only (no music), built from Mixkit samples.

Fixes over v1:
  * every cut is checked: a clip must keep its real transient (no noise-only cuts)
  * no Mixkit file is used twice (hard assert); typing takes never repeat
  * one sound family per UI element (buttons, checks, rows, cards, bars, tones)
  * whooshes cut from 25 to 12, only on real camera moves
  * magic / fairy / game / cartoon sounds removed; real-object sounds instead
  * one key (bell/tone family) for all success and logo sounds
  * overlap check: non-key UI cues closer than 0.12 s must be declared as layers

Usage: python3 -I mix_aster_v2.py <mixkit_w48_dir> <index_ok.json> <out_dir>
"""
import sys, os, json, numpy as np, soundfile as sf, librosa, pyloudnorm as pyln
from scipy.signal import resample_poly, butter, sosfilt, lfilter
from scipy.ndimage import minimum_filter1d

W, IDXF, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
IDX = json.load(open(IDXF))
SR = 48000; DUR = 30.0; N = int(SR * DUR)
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

STEMS = {s: np.zeros((N, 2), np.float32) for s in ['hits', 'whoosh', 'ui', 'keys', 'accent', 'bed']}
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

# ============================ CUE SHEET v2 ============================
# Families: POP (words) 2356-2358,2364,2365 | CLICK (press) 1111,1113,2997 |
#           CHECK (done) 1117,1119,1120 | ROW (list lands) 2380,1104,1530 |
#           CARD (object) 1530,3141,3194,1101,1105 | BAR (chart) 2533,2534,3124,1362 |
#           TONE (success) 2870,2867,2860 | HIT (scene) 2151,2182,2299,2153 | BELL (logo) 937,3109

# 1 HOOK 0-2.7
place(0.02, '3109', 'accent', -26, 'on', 'planet appears: warm bell chime', length=1.6, fade=0.8)
for t, i, st, n in [(0.58, '2356', 0, 'What'), (0.75, '2357', 2, 'should'), (0.91, '2358', 4, 'we'), (1.20, '2364', 2, 'today?')]:
    place(t, i, 'ui', -22, 'on', f'POP word: {n}', st=st, length=0.3)
place(1.06, '2579', 'ui', -22, 'on', 'orange accent word: solve', length=0.25)
place(1.67, '2627', 'whoosh', -17, 'pk', 'WHOOSH 1: camera push into prompt bar')
place(1.92, '1113', 'ui', -20, 'on', 'CLICK: into "Ask Aster anything"')

# 2 TYPING the problem 2.0-4.9
typing("My cafe's sales dropped 30% this month. What should I fix first?", 2.00, 4.93, 'A', -24, -0.45, 0.35, note='prompt')

# 3 SEND + THINKING 5.3-9
place(5.33, '1111', 'ui', -15, 'on', 'CLICK: SEND', length=0.12, fade=0.02, pan=0.45, layer=True)
place(5.36, '2997', 'ui', -19, 'on', 'CLICK: send press (layer on send)', layer=True, pan=0.45, length=0.25)
place(5.58, '166', 'whoosh', -19, 'pk', 'WHOOSH 2: message bubble flies up', sweep=(0.0, 0.5))
place(5.77, '1107', 'ui', -21, 'on', 'bubble lands top-right (chime)', length=0.5, pan=0.5)
place(6.13, '2616', 'whoosh', -22, 'pk', 'WHOOSH 3: zoom out to chat window')
place(6.25, '3117', 'accent', -29, 'on', 'thinking texture under Thinking...', lp=6000, length=2.5, fade=0.6)
place(6.85, '1117', 'ui', -18, 'on', 'CHECK 1: reading your sales numbers', pan=-0.2)
place(7.17, '1366', 'ui', -22, 'on', 'ROW 2 appears (typewriter hit)', pan=-0.2)
place(7.33, '1120', 'ui', -19, 'on', 'CHECK 2: comparing week by week', pan=-0.2, length=0.15)
place(7.83, '2861', 'ui', -21, 'on', 'ROW 3 appears (announce tone)', pan=-0.2, length=0.5)
place(8.12, '1119', 'ui', -19, 'on', 'CHECK 3: ranking the best fixes', pan=-0.3, length=0.2)
place(8.60, '2622', 'whoosh', -21, 'pk', 'WHOOSH 4: list folds into glass panel')

# 4 CHART + FIXES 9.3-11.2
place(9.35, '2533', 'ui', -22, 'on', 'BAR W1 grows', length=0.3, pan=-0.35)
place(9.52, '2534', 'ui', -23, 'on', 'BAR W2 grows', length=0.4, pan=-0.3)
place(9.68, '3124', 'ui', -23, 'on', 'BAR W3 grows', length=0.4, pan=-0.25)
place(9.86, '1362', 'ui', -20, 'on', 'BAR W4 orange drop lands', pan=-0.2, length=0.3)
place(10.62, '2573', 'ui', -22, 'on', 'title: Fix these first', length=0.3, pan=0.5)
place(10.76, '2568', 'ui', -24, 'on', 'FIX 1: Mornings fell 42%', pan=0.5)
place(10.18, '2569', 'ui', -18, 'on', '-30% badge: bad-news tone', length=0.6, pan=0.2)
place(10.60, '2604', 'whoosh', -19, 'pk', 'WHOOSH 5: zoom out to full answer', length=1.6, fade=0.6)
place(10.92, '2365', 'ui', -25, 'on', 'FIX 2: Repeat visits dropped', length=0.2, pan=0.4)
place(11.10, '3005', 'ui', -24, 'on', 'FIX 3: Delivery rating 3.6', pan=0.4)

# 5 STAR WIPE -> "One partner. Every kind of work." 13.6-14.5
place(13.62, '1465', 'whoosh', -17, 'pk', 'WHOOSH 6: star wipe (vacuum swoosh)', length=1.6, fade=0.3)
place(13.60, '2299', 'hits', -18, 'on', 'HIT: scene change (short bass)', length=0.8, fade=0.3, layer=True)
place(13.70, '1125', 'ui', -21, 'on', 'word: One', length=0.25)
place(13.85, '2576', 'ui', -22, 'on', 'word: partner.', length=0.3)
place(14.00, '1369', 'ui', -25, 'on', 'word: Every (italic)')
place(14.13, '1380', 'ui', -26, 'on', 'word: kind')
place(14.30, '1382', 'ui', -26, 'on', 'word: of')

# 6 FEATURE CARDS 15-24 (each card = own object sound)
place(15.20, '2626', 'whoosh', -22, 'pk', 'WHOOSH 7: text blurs, push to cards', length=1.2, fade=0.5)
place(15.55, '1530', 'ui', -19, 'pk', 'CARD: WRITE (paper slide)')
place(15.80, '2519', 'ui', -25, 'on', 'Tone: Friendly chip', length=0.2, pan=0.4)
typing("Hey Priya, your early access is ready", 15.72, 16.85, 'B', -26, -0.2, 0.2, note='write email')
place(17.10, '1469', 'whoosh', -16, 'pk', 'WHOOSH 8: whip to Code')
place(17.35, '3141', 'ui', -22, 'on', 'CARD: CODE (wood plank drop)', length=0.3)
typing("let trend = ", 17.40, 17.80, 'C', -28, 0.0, 0.0, rate=12, note='code streams')
place(18.17, '2870', 'ui', -22, 'on', 'TONE: 12/12 tests passed', length=0.6, pan=0.35)
place(19.20, '3194', 'ui', -21, 'on', 'CARD: ANALYZE (pencil)', start=1.25, length=0.55, fade=0.2)
place(19.55, '2520', 'ui', -25, 'on', 'Analyze: last bar confirm', length=0.25)
place(20.02, '3187', 'ui', -22, 'on', 'COINS: Revenue +18% chip', pan=0.35)
place(20.16, '2860', 'ui', -27, 'on', 'positive confirm under +18%', length=0.6, pan=0.35)
place(20.67, '1471', 'whoosh', -16, 'pk', 'WHOOSH 9: whip to Research')
place(21.00, '2843', 'ui', -21, 'on', 'CARD: RESEARCH, search box click (keypad)', length=0.15)
typing("Best cities to open a cafe", 21.05, 21.35, 'D', -27, 0.0, 0.0, rate=13, note='search query')
place(21.62, '2844', 'ui', -26, 'on', 'result 1 lands', length=0.15)
place(21.78, '2845', 'ui', -26, 'on', 'result 2 lands', length=0.15)
place(22.02, '1101', 'ui', -23, 'on', 'Read 24 sources (book paging)', length=0.6, pan=0.4)
place(22.62, '2607', 'whoosh', -16, 'pk', 'WHOOSH 10: whip to Create')
place(22.78, '2383', 'ui', -22, 'on', 'CARD: CREATE (website canvas)')
place(23.02, '2574', 'ui', -24, 'on', 'Bean There Cafe hero block', length=0.6)
place(23.68, '2867', 'accent', -20, 'on', 'TONE: Published badge', pan=0.5)

# 7 THINK. BUILD. CREATE. 24.2-26.8
place(24.25, '1474', 'whoosh', -16, 'pk', 'WHOOSH 11: out of the cards', start=0.3, length=1.6, fade=0.5)
place(24.62, '2151', 'hits', -17, 'on', 'HIT: "Think." lands', length=0.6, layer=True)
place(25.33, '2182', 'hits', -15, 'on', 'HIT: "Build." lands (wood)', layer=True)
place(25.80, '2951', 'ui', -20, 'on', '"Create." scrambles (glitch decode)', length=0.35)
place(26.17, '3116', 'accent', -19, 'on', '"Create." resolves', length=1.0, fade=0.5)
place(26.72, '1168', 'whoosh', -17, 'pk', 'WHOOSH 12: camera whips up to sky', start=0.9, length=0.92, fade=0.25)

# 8 LOGO 27.0-30
place(27.08, '937', 'accent', -16, 'on', 'LOGO: warm bell hit', length=2.2, fade=1.2, layer=True)
place(27.08, '2153', 'hits', -18, 'on', 'LOGO: low thump under the bell', lp=380, layer=True)
place(27.98, '2575', 'ui', -21, 'on', 'Aster wordmark slides in', length=0.5)
place(28.68, '2577', 'ui', -25, 'on', 'tagline appears (interface click)', length=0.4)
place(29.25, '951', 'ui', -21, 'on', 'CLICK-ish: Try Aster free button pops in', length=0.7, fade=0.3)

# ---------- bed: field wind, dips before the logo ----------
def bed_from(i, a, lp=None, hp=None, rms_db=-46):
    y = load(i)[int(a * SR):int(a * SR) + N].copy()
    if len(y) < N: y = np.concatenate([y, y[:N - len(y)]])
    if hp: y = sosfilt(butter(2, hp, 'hp', fs=SR, output='sos'), y, axis=0)
    if lp: y = sosfilt(butter(2, lp, 'lp', fs=SR, output='sos'), y, axis=0)
    return (y * 10 ** (rms_db / 20) / np.sqrt((y ** 2).mean() + 1e-12)).astype(np.float32)
bed = bed_from('1237', 0.0, lp=7000, rms_db=-47) + bed_from('2658', 5.0, hp=120, lp=1500, rms_db=-49)
g = np.ones(N, np.float32)
def valley(a, b, r=0.08):
    ia, ib, rr = int(a * SR), int(b * SR), int(r * SR)
    g[ia:ib] = 0.15; g[ia - rr:ia] = np.linspace(1, 0.15, rr); g[ib:ib + rr] = np.linspace(0.15, 1, rr)
valley(26.88, 27.04)
g[:int(0.4 * SR)] *= np.linspace(0, 1, int(0.4 * SR)); g[-int(1.0 * SR):] *= np.linspace(1, 0, int(1.0 * SR))
STEMS['bed'] += bed * g[:, None]
USED['1237'] = USED['2658'] = 'bed'

# ---------- validation ----------
ids = [c[2] for c in CUES if c[2].startswith('mixkit-') and '#' not in c[2]]
dups = {x for x in ids if ids.count(x) > 1}
assert not dups, f'duplicate Mixkit files: {dups}'
bad_names = [c for c in CUES if any(k in c[3].lower() for k in ['magic', 'fairy', 'game', 'cartoon', 'christmas', 'sparkle', 'glitter'])]
ui_sorted = sorted(UI_TIMES)
overlaps = [(a[0], a[2], b[0], b[2]) for a, b in zip(ui_sorted, ui_sorted[1:]) if b[0] - a[0] < 0.12 and not (a[1] or b[1])]
whooshes = sum(1 for c in CUES if c[1] == 'whoosh')

# ---------- mix + master ----------
mix = sum(STEMS.values())
def comp(x, thr=-20, ratio=2.0, att=0.03, rel=0.25):
    lvl = np.abs(x).max(1); a, r = np.exp(-1 / (att * SR)), np.exp(-1 / (rel * SR))
    e = np.maximum(lfilter([1 - a], [1, -a], lvl), lfilter([1 - r], [1, -r], lvl))
    gr = -np.maximum(0, 20 * np.log10(e + 1e-9) - thr) * (1 - 1 / ratio)
    return x * (10 ** (gr / 20))[:, None], gr.min()
mix, cgr = comp(mix)
meter = pyln.Meter(SR); mix *= 10 ** ((-16.0 - meter.integrated_loudness(mix)) / 20)
def tp_limit(x, ceil_db=-3.0, look=0.002, rel=0.08):
    tp = np.abs(resample_poly(x, 4, 1, axis=0)).max(1).reshape(-1, 4).max(1)[:len(x)]
    need = minimum_filter1d(np.minimum(1.0, 10 ** (ceil_db / 20) / (tp + 1e-12)), 2 * int(look * SR) + 1)
    gc = np.empty_like(need); r = np.exp(-1 / (rel * SR)); gv = 1.0
    for k in range(len(need)):
        gv = need[k] if need[k] < gv else min(need[k], 1 - (1 - gv) * r); gc[k] = gv
    return x * gc[:, None], 20 * np.log10(gc + 1e-12)
mix, lim = tp_limit(mix)
os.makedirs(OUT + '/stems', exist_ok=True)
sf.write(OUT + '/Aster_SFX_mix_v2.wav', mix, SR, subtype='PCM_24')
for s in STEMS: sf.write(f'{OUT}/stems/{s}.wav', STEMS[s], SR, subtype='PCM_24')
lufs = meter.integrated_loudness(mix)
print(f'cues={len(CUES)} whooshes={whooshes} mixkit_files={len(set(ids))} key_takes={len(TAKEN)} '
      f'LUFS={lufs:.2f} TP={20*np.log10(np.abs(resample_poly(mix,4,1,axis=0)).max()):.2f}dBTP comp={cgr:.1f}dB')
print(f'magic/fairy/game/cartoon names: {len(bad_names)}')
print(f'UI overlaps under 0.12s without layer flag: {len(overlaps)}', overlaps[:5])
print('transient problems:', PROBLEMS or 'NONE')
spots, k = [], 0
while k < len(lim):
    if lim[k] < -1:
        j = k
        while j < len(lim) and lim[j] < -0.2: j += 1
        spots.append((lim[k:j].min(), k / SR, (j - k) / SR * 1000)); k = j
    else: k += 1
for s in sorted(spots)[:5]: print(f'  limiter {s[0]:.1f} dB at {s[1]:.2f}s for {s[2]:.0f} ms')
with open(OUT + '/cue_sheet_v2.txt', 'w') as f:
    f.write('time_s\tstem\tsource\tmixkit_title\tpeak_dBFS\talign\tpan\twhat_on_screen\n')
    for c in sorted(CUES, key=lambda c: c[0]):
        f.write(f'{c[0]:6.2f}\t{c[1]}\t{c[2]}\t{c[3]}\t{c[4]:.1f}\t{c[5]}\t{"" if c[6] is None else c[6]}\t{c[7]}\n')
