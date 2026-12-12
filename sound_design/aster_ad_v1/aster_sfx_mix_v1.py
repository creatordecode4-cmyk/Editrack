"""Aster ad v1 - SFX-only, UI-type sound design from Mixkit samples.
Rule: no Mixkit file is used twice; typing keys are distinct takes sliced from
four different keyboard recordings and no take is used twice.
Usage: python3 -I mix_aster.py <mixkit_w48_dir> <index_ok.json> <out_dir>
"""
import sys, os, json, numpy as np, soundfile as sf, librosa, pyloudnorm as pyln
from scipy.signal import resample_poly, butter, sosfilt, lfilter
from scipy.ndimage import minimum_filter1d

W, IDXF, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
IDX = json.load(open(IDXF))
SR = 48000; DUR = 30.0; N = int(SR * DUR)
rng = np.random.default_rng(11)
USED = set()
_cache = {}

def load(i):
    if i not in _cache:
        y, _ = sf.read(f'{W}/{i}.wav', always_2d=True); _cache[i] = y.astype(np.float32)
    return _cache[i]

def env(m): return np.convolve(np.abs(m), np.ones(240) / 240, 'same')
def anchor(y, mode):
    e = env(y.mean(1))
    return int(e.argmax()) if mode == 'pk' else int(np.argmax(e > e.max() * 0.1))

STEMS = {s: np.zeros((N, 2), np.float32) for s in ['hits', 'whoosh', 'ui', 'keys', 'sparkle', 'bed']}
CUES = []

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
          st=0.0, pan=None, sweep=None, hp=None, lp=None):
    assert i not in USED, f'Mixkit {i} used twice'
    USED.add(i)
    y = load(i)[int(start * SR):]
    if length: y = y[:int(length * SR)]
    y = y.copy()
    if fade and len(y) > 2 * int(fade * SR):
        n = int(fade * SR); y[-n:] *= np.linspace(1, 0, n)[:, None]
    if st: y = resample_poly(y, 1000, int(round(1000 * 2 ** (st / 12))), axis=0).astype(np.float32)
    if hp: y = sosfilt(butter(2, hp, 'hp', fs=SR, output='sos'), y, axis=0).astype(np.float32)
    if lp: y = sosfilt(butter(2, lp, 'lp', fs=SR, output='sos'), y, axis=0).astype(np.float32)
    put(t, y, stem, db, align, pan, sweep)
    CUES.append((t, stem, f'mixkit-{i}', IDX.get(i, ['?'])[0], db, align, pan if sweep is None else f'{sweep[0]:+.1f}>{sweep[1]:+.1f}', note))

# ---------- key pools: distinct takes from 4 different keyboard recordings ----------
def pool(i, min_gap=0.08, ln=0.085):
    y = load(i); m = y.mean(1)
    on = librosa.onset.onset_detect(y=m, sr=SR, units='samples', backtrack=True)
    out = []
    for k, (a, b) in enumerate(zip(on[:-1], on[1:])):
        if (b - a) / SR < min_gap: continue
        s = y[a:a + int(ln * SR)].copy(); f = int(0.012 * SR); s[-f:] *= np.linspace(1, 0, f)[:, None]
        S = np.abs(np.fft.rfft(s.mean(1), 4096)); fr = np.fft.rfftfreq(4096, 1 / SR)
        out.append(dict(src=i, k=k, y=s, pk=np.abs(s).max(), cen=(S * fr).sum() / S.sum()))
    out.sort(key=lambda d: -d['pk']); out = out[:max(12, len(out) // 2)]       # loud, clean takes
    out.sort(key=lambda d: d['cen'])
    ns = max(4, len(out) // 6)
    return {'space': out[:ns], 'key': out[ns + 2:]}
KP = {n: pool(i) for n, i in [('A', '1386'), ('B', '2540'), ('C', '1389'), ('D', '2537')]}
for i in ['1386', '2540', '1389', '2537']: USED.add(i)
TAKEN = set()

def key(t, p, db, space=False, pan=0.0, note='key'):
    lst = KP[p]['space' if space else 'key']
    free = [d for d in lst if (d['src'], d['k']) not in TAKEN]
    d = free[rng.integers(len(free))]; TAKEN.add((d['src'], d['k']))
    put(t + rng.normal(0, 0.005), d['y'].copy(), 'keys', db + rng.uniform(-1, 1), 'on', pan)
    CUES.append((t, 'keys', f"mixkit-{d['src']}#take{d['k']}", IDX[d['src']][0] + (' (space bar take)' if space else ' (single key take)'), db, 'on', pan, note))

def typing(text, t0, t1, p, db, pan0, pan1, rate=11.0, note='typing'):
    n = max(2, int((t1 - t0) * rate) + 1)
    for j in range(n):
        ch = text[min(len(text) - 1, int(len(text) * j / n))]
        key(t0 + (t1 - t0) * j / (n - 1), p, db - (0 if j % 4 else -1.5), space=(ch == ' '),
            pan=pan0 + (pan1 - pan0) * j / (n - 1), note=f'{note}: "{ch}"')

# =========================== CUE SHEET ===========================
# 1 HOOK - planet + "What should we solve today?"
place(0.02, '870', 'sparkle', -28, 'on', 'planet floats in the sunset sky', length=2.2, fade=1.0)
for t, i, db, n in [(0.58, '1124', -22, 'What'), (0.75, '2580', -23, 'should'), (0.91, '2073', -23, 'we'),
                    (1.20, '2356', -21, 'today?')]:
    place(t, i, 'ui', db, 'on', f'word: {n}', length=0.3)
place(1.06, '3083', 'sparkle', -22, 'on', 'word: solve (orange italic accent)', length=1.2, fade=0.5)
place(1.12, '2620', 'whoosh', -22, 'pk', 'camera pulls back to app window')
place(1.08, '1527', 'ui', -19, 'pk', 'glass window settles', length=0.8)
place(1.67, '2627', 'whoosh', -17, 'pk', 'CUT: push into prompt bar')
place(1.92, '1117', 'ui', -20, 'on', 'click into "Ask Aster anything"')
# 2 PROMPT TYPING
typing("My cafe's sales dropped 30% this month. What should I fix first?", 2.00, 4.93, 'A', -24, -0.45, 0.35, note='prompt')
place(3.00, '2605', 'whoosh', -21, 'pk', 'CUT: wider angle while typing', length=0.8)
place(4.27, '2632', 'whoosh', -21, 'pk', 'CUT: flower angle while typing')
place(5.33, '1111', 'ui', -15, 'on', 'SEND click (mouse)', length=0.12, fade=0.02, pan=0.45)
place(5.36, '2364', 'ui', -19, 'on', 'send button presses in', length=0.25, pan=0.45)
place(5.58, '166', 'whoosh', -19, 'pk', 'message bubble flies up', sweep=(0.0, 0.5))
place(5.77, '2357', 'ui', -21, 'on', 'bubble lands top-right', pan=0.5)
# 3 THINKING
place(6.13, '2616', 'whoosh', -22, 'pk', 'zoom out to chat window')
place(6.25, '3117', 'sparkle', -29, 'on', 'Thinking... processing texture', lp=6000, fade=0.6)
place(6.67, '1461', 'whoosh', -18, 'pk', 'CUT: close-up of Thinking list')
place(6.85, '1120', 'ui', -18, 'on', 'check 1: Reading your sales numbers', pan=-0.2)
place(7.17, '1366', 'ui', -27, 'on', 'row 2 appears', length=0.12, pan=-0.2)
place(7.33, '2585', 'ui', -19, 'on', 'check 2: Comparing week by week', length=0.15, pan=-0.2)
place(7.83, '2579', 'ui', -27, 'on', 'row 3 appears', pan=-0.2)
place(7.93, '1468', 'whoosh', -18, 'pk', 'CUT: wide chat view')
place(8.12, '2577', 'ui', -19, 'on', 'check 3: Ranking the best fixes', length=0.15, pan=-0.3)
place(8.60, '2622', 'whoosh', -22, 'pk', 'list folds into a glass panel')
place(8.95, '2586', 'sparkle', -26, 'pk', 'light rays through the glass panel', start=0.6, length=1.6, fade=0.6)
# 4 CHART + FIXES
place(9.40, '2625', 'whoosh', -17, 'pk', 'CUT: close-up Weekly sales chart')
for t, i, db, n in [(9.35, '558', -22, 'W1'), (9.52, '2072', -23, 'W2'), (9.68, '3124', -23, 'W3')]:
    place(t, i, 'ui', db, 'on', f'bar {n} grows', length=0.3, pan=-0.35)
place(9.86, '2151', 'ui', -19, 'on', 'bar W4 (the orange drop) lands', pan=-0.2)
place(9.58, '2358', 'ui', -22, 'on', 'title: Fix these first', length=0.3, pan=0.5)
place(10.05, '2568', 'ui', -24, 'on', 'fix 1: Mornings', pan=0.5)
place(10.18, '2569', 'ui', -18, 'on', '-30% badge (bad news tone)', length=0.6, pan=0.2)
place(10.60, '2604', 'whoosh', -19, 'pk', 'CUT: zoom out to full answer', length=1.6, fade=0.6)
place(10.75, '2365', 'ui', -25, 'on', 'fix 2: Repeat visits dropped', length=0.2, pan=0.4)
place(11.10, '3005', 'ui', -24, 'on', 'fix 3: Delivery rating 3.6', pan=0.4)
# 5 STAR WIPE -> "One partner. Every kind of work"
place(13.62, '1516', 'whoosh', -20, 'pk', 'riser into the star wipe', length=1.6)
place(13.62, '869', 'sparkle', -20, 'pk', 'glass star wipe with glowing edge', start=0.8, length=1.2, fade=0.4)
place(13.64, '2299', 'hits', -18, 'on', 'HIT: scene change (soft sub)', length=0.8, fade=0.3)
place(13.70, '2925', 'ui', -21, 'on', 'word: One', length=0.25)
place(13.80, '2573', 'ui', -22, 'on', 'word: partner.', length=0.3)
place(13.88, '873', 'sparkle', -25, 'on', 'orange light streak L->R', sweep=(-0.6, 0.6), length=1.0, fade=0.4)
place(14.00, '1125', 'ui', -25, 'on', 'word: Every (italic)')
place(14.13, '2542', 'ui', -26, 'on', 'word: kind')
place(14.30, '2541', 'ui', -26, 'on', 'word: of')
# 6 FEATURE CAROUSEL
place(15.20, '2626', 'whoosh', -22, 'pk', 'text blurs, push to cards', length=1.2, fade=0.5)
place(15.55, '1530', 'ui', -19, 'pk', 'WRITE card slides in (paper)')
place(15.66, '2848', 'ui', -25, 'on', 'Tone: Friendly chip', length=0.2, pan=0.4)
typing("Hey Priya, your early access is ready", 15.72, 16.85, 'B', -26, -0.2, 0.2, note='write email')
place(16.27, '175', 'whoosh', -19, 'pk', 'CUT: close-up of the email')
place(17.10, '1469', 'whoosh', -16, 'pk', 'WHIP to Code')
place(17.35, '3141', 'ui', -22, 'on', 'CODE card lands', length=0.3)
typing("let trend = ", 17.40, 17.80, 'C', -28, 0.0, 0.0, rate=12, note='code streams')
place(18.17, '2870', 'ui', -22, 'on', '12/12 tests passed', length=0.6, pan=0.35)
place(18.95, '3115', 'whoosh', -16, 'pk', 'WHIP to Analyze')
place(19.20, '2383', 'ui', -21, 'on', 'ANALYZE card + sales_2026.csv chip', length=0.6)
place(19.30, '3194', 'ui', -23, 'on', 'trend line draws (pencil)', start=1.25, length=0.55, fade=0.2)
place(19.35, '2533', 'ui', -27, 'on', 'bars rise', length=0.12)
place(19.55, '1362', 'ui', -27, 'on', 'last bar (orange) rises', length=0.12)
place(19.87, '1489', 'whoosh', -18, 'pk', 'CUT: close-up revenue chart')
place(20.02, '3187', 'ui', -22, 'on', 'Revenue +18% chip (coins)', pan=0.35)
place(20.06, '2867', 'ui', -27, 'on', 'positive confirm under +18%', length=0.6, pan=0.35)
place(20.67, '1471', 'whoosh', -16, 'pk', 'WHIP to Research')
place(21.00, '1113', 'ui', -21, 'on', 'RESEARCH card: click search box', length=0.15)
typing("Best cities to open a cafe", 21.05, 21.35, 'D', -27, 0.0, 0.0, rate=13, note='search query')
for t, i, n in [(21.62, '2997', 'result 1'), (21.78, '1119', 'result 2'), (21.95, '2995', 'result 3')]:
    place(t, i, 'ui', -26, 'on', n, length=0.15)
place(22.02, '1101', 'ui', -23, 'on', 'Read 24 sources (book paging)', length=0.6, pan=0.4)
place(22.62, '2607', 'whoosh', -16, 'pk', 'WHIP to Create')
place(22.78, '1105', 'ui', -22, 'on', 'CREATE: website canvas appears')
place(22.88, '2567', 'ui', -24, 'on', 'Bean There Cafe headline')
place(23.02, '2574', 'ui', -23, 'on', 'hero image block', length=0.6)
place(23.47, '1492', 'whoosh', -16, 'pk', 'CUT: close-up of the website')
place(23.68, '3109', 'sparkle', -19, 'on', 'Published badge (bell chime)', pan=0.5)
# 7 THINK. BUILD. CREATE.
place(24.25, '1474', 'whoosh', -16, 'pk', 'WHIP out of the cards', start=0.3, length=1.6, fade=0.5)
place(24.50, '168', 'whoosh', -20, 'pk', 'Think. slides in from the right', sweep=(0.6, 0.0))
place(24.62, '562', 'hits', -16, 'on', 'Think. lands (warm drum)', length=0.6)
place(25.00, '867', 'sparkle', -28, 'on', 'with Aster fades in', length=1.0, fade=0.5)
place(25.13, '1493', 'whoosh', -19, 'pk', 'Think -> Build morph', start=0.7, length=1.6)
place(25.33, '2182', 'hits', -15, 'on', 'Build. lands (wood hit = build)')
place(25.80, '2951', 'ui', -20, 'on', 'Create. scrambles (CDQ%HU)', length=0.35)
place(25.98, '2950', 'sparkle', -26, 'pk', 'scramble decoding', start=1.0, length=0.5, fade=0.2)
place(26.17, '3082', 'sparkle', -19, 'on', 'Create. resolves', length=1.0, fade=0.5)
place(26.72, '1168', 'whoosh', -17, 'pk', 'camera whips up to the sky', start=0.9, length=0.92, fade=0.25)
# 8 LOGO
place(27.08, '939', 'hits', -16, 'on', 'LOGO: app icon zooms in (warm bell hit)', length=2.2, fade=1.2)
place(27.08, '2153', 'hits', -18, 'on', 'LOGO: low thump under the bell', lp=380)
place(27.16, '2344', 'sparkle', -18, 'on', 'ripple rings around the icon', length=1.6, fade=0.8)
place(27.80, '2619', 'whoosh', -22, 'pk', 'icon shrinks and moves left')
place(27.98, '2633', 'sparkle', -21, 'on', 'Aster wordmark slides out', length=1.4, fade=0.5)
place(28.45, '2629', 'sparkle', -22, 'pk', 'orange light streak R->L', sweep=(0.6, -0.6), length=1.2, fade=0.5)
place(28.68, '3062', 'sparkle', -27, 'on', 'tagline: Your thinking partner for everything', length=1.0, fade=0.5)
place(29.25, '951', 'ui', -21, 'on', 'Try Aster free button pops in', length=0.7, fade=0.3)
place(29.60, '2350', 'sparkle', -26, 'pk', 'shine glides across the button', sweep=(-0.3, 0.3), length=0.4, fade=0.0)

# ---------- bed: leaves rustle + soft field wind (Mixkit 1237 + 2658) ----------
def bed_from(i, a, lp=None, hp=None, rms_db=-46):
    y = load(i)[int(a * SR):int(a * SR) + N].copy()
    if len(y) < N: y = np.concatenate([y, y[:N - len(y)]])
    if hp: y = sosfilt(butter(2, hp, 'hp', fs=SR, output='sos'), y, axis=0)
    if lp: y = sosfilt(butter(2, lp, 'lp', fs=SR, output='sos'), y, axis=0)
    return (y * 10 ** (rms_db / 20) / np.sqrt((y ** 2).mean() + 1e-12)).astype(np.float32)
USED.update({'1237', '2658'})
bed = bed_from('1237', 0.0, lp=7000, rms_db=-47) + bed_from('2658', 5.0, hp=120, lp=1500, rms_db=-49)
g = np.ones(N, np.float32)
def valley(a, b, r=0.08):
    ia, ib, rr = int(a * SR), int(b * SR), int(r * SR)
    g[ia:ib] = 0.15; g[ia - rr:ia] = np.linspace(1, 0.15, rr); g[ib:ib + rr] = np.linspace(0.15, 1, rr)
valley(26.88, 27.04)            # breath before the logo
g[:int(0.4 * SR)] *= np.linspace(0, 1, int(0.4 * SR)); g[-int(1.0 * SR):] *= np.linspace(1, 0, int(1.0 * SR))
STEMS['bed'] += bed * g[:, None]
CUES.append((0.0, 'bed', 'mixkit-1237+2658', 'Wind in the forest + Wind blowing ambience', -47, 'rms', None, 'sunset field air, dips before the logo'))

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
sf.write(OUT + '/Aster_SFX_mix_v1.wav', mix, SR, subtype='PCM_24')
for s in STEMS: sf.write(f'{OUT}/stems/{s}.wav', STEMS[s], SR, subtype='PCM_24')
lufs = meter.integrated_loudness(mix)
print(f'cues={len(CUES)} unique_mixkit_files={len(USED)} key_takes={len(TAKEN)} LUFS={lufs:.2f} '
      f'TP={20*np.log10(np.abs(resample_poly(mix,4,1,axis=0)).max()):.2f}dBTP comp={cgr:.1f}dB')
spots, k = [], 0
while k < len(lim):
    if lim[k] < -1:
        j = k
        while j < len(lim) and lim[j] < -0.2: j += 1
        spots.append((lim[k:j].min(), k / SR, (j - k) / SR * 1000)); k = j
    else: k += 1
for s in sorted(spots)[:8]: print(f'  limiter {s[0]:.1f} dB at {s[1]:.2f}s for {s[2]:.0f} ms')
for a in range(0, 30, 5): print(f'  {a:2d}-{a+5:2d}s: {sum(1 for c in CUES if a <= c[0] < a+5 and c[1] != "bed")} cues')
with open(OUT + '/cue_sheet_v1.txt', 'w') as f:
    f.write('time_s\tstem\tsource\tmixkit_title\tpeak_dBFS\talign\tpan\twhat_on_screen\n')
    for c in sorted(CUES, key=lambda c: c[0]):
        f.write(f'{c[0]:6.2f}\t{c[1]}\t{c[2]}\t{c[3]}\t{c[4]:.1f}\t{c[5]}\t{"" if c[6] is None else c[6]}\t{c[7]}\n')
