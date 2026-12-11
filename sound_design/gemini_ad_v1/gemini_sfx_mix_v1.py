"""Gemini ad v1 - SFX-only sound design from Mixkit samples.
Usage: python3 -I mix.py <scratch_dir> <video> <out_dir>
"""
import sys, os, json, numpy as np, soundfile as sf, librosa, pyloudnorm as pyln
from scipy.signal import resample_poly, butter, sosfilt

SD, VIDEO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
SR = 48000; DUR = 30.0; N = int(SR * DUR)
W = os.path.join(SD, 'mixkit/w48')
IDX = json.load(open(os.path.join(SD, 'mixkit/index.json')))
rng = np.random.default_rng(7)

_cache = {}
def load(i):
    if i not in _cache:
        y, sr = sf.read(f'{W}/{i}.wav', always_2d=True)
        _cache[i] = y.astype(np.float32)
    return _cache[i]

def env(m):
    return np.convolve(np.abs(m), np.ones(240) / 240, 'same')

def anchor_of(y, mode):
    e = env(y.mean(1))
    if mode == 'pk':
        return int(e.argmax())
    return int(np.argmax(e > e.max() * 0.1))      # 'on' = attack

# ---------- key pool: single keys sliced from Mixkit laptop typing (1387) ----------
def key_pool():
    y = load('1387'); m = y.mean(1)
    on = librosa.onset.onset_detect(y=m, sr=SR, units='samples', backtrack=True)
    keys = []
    for a, b in zip(on[:-1], on[1:]):
        if (b - a) / SR < 0.085: continue
        s = y[a:a + int(0.085 * SR)].copy()
        s[-int(0.012 * SR):] *= np.linspace(1, 0, int(0.012 * SR))[:, None]
        S = np.abs(np.fft.rfft(s.mean(1), 4096)); f = np.fft.rfftfreq(4096, 1 / SR)
        keys.append((np.abs(s).max(), (S * f).sum() / S.sum(), s))
    keys.sort(key=lambda k: -k[0])
    keys = keys[:60]
    keys.sort(key=lambda k: k[1])
    space = [k[2] for k in keys[:6]]          # darkest = space bar
    normal = [k[2] for k in keys[15:]]
    return normal, space
KEYS, SPACE = key_pool()

STEMS = {s: np.zeros((N, 2), np.float32) for s in ['hits', 'whoosh', 'ui', 'keys', 'sparkle', 'bed']}
CUES = []

def place(t, src, stem, db, align='on', st=0.0, pan=None, start=0.0, length=None,
          fade=0.05, rev=False, hp=None, lp=None, note='', mono=False):
    """Put a sound so its attack ('on') or loudest point ('pk') lands at time t (s)."""
    if isinstance(src, np.ndarray):
        y = src.copy(); name = 'key'
    else:
        y = load(src).copy(); name = f'mixkit-{src}'
    a0 = int(start * SR)
    y = y[a0:a0 + int(length * SR)] if length else y[a0:]
    if rev: y = y[::-1].copy()
    if fade and len(y) > int(fade * SR) * 2:
        n = int(fade * SR); y[-n:] *= np.linspace(1, 0, n)[:, None]
    if st:
        r = 2 ** (st / 12); up, down = 1000, int(round(1000 * r))
        y = resample_poly(y, up, down, axis=0).astype(np.float32)
    if hp: y = sosfilt(butter(2, hp, 'hp', fs=SR, output='sos'), y, axis=0).astype(np.float32)
    if lp: y = sosfilt(butter(2, lp, 'lp', fs=SR, output='sos'), y, axis=0).astype(np.float32)
    if mono or pan is not None:
        m = y.mean(1); y = np.stack([m, m], 1)
    if pan is not None:   # turn the far side down only
        y[:, 0] *= min(1.0, 1 - pan); y[:, 1] *= min(1.0, 1 + pan)
    y *= 10 ** (db / 20) / (np.abs(y).max() + 1e-9)   # db = peak level in dBFS
    an = anchor_of(y, align)
    s = int(t * SR) - an
    if s < 0: y = y[-s:]; s = 0
    e = min(N, s + len(y)); STEMS[stem][s:e] += y[:e - s]
    CUES.append((t, stem, name, IDX.get(str(src), ['key'])[0] if not isinstance(src, np.ndarray) else 'laptop key (sliced from Mixkit 1387)', db, align, st, pan, note))

def key(t, db=-24, space=False, pan=0.0, note='type'):
    pool = SPACE if space else KEYS
    k = pool[rng.integers(len(pool))]
    place(t + rng.normal(0, 0.006), k, 'keys', db + rng.uniform(-1.2, 1.2), 'on',
          st=rng.uniform(-0.35, 0.35), pan=pan, fade=0.01, note=note)

# =====================================================================
# 1) HOOK  0.0-2.0  "Hi there, what should we solve today?"
place(0.05, '2672', 'sparkle', -30, 'on', length=2.6, fade=1.2, lp=6000, note='soft intro shimmer swell')
words = [0.25, 0.47, 0.60, 0.73, 0.90, 1.07, 1.20]
for j, t in enumerate(words):          # word pops: light pop, round robin, small pitch walk
    src = ['2997', '2357'][j % 2]
    place(t + 0.02, src, 'ui', -25 + (2 if j == 6 else 0), 'on', st=-2 + j * 0.5,
          pan=-0.3 + j * 0.1, fade=0.03, length=0.25, note=f'hook word {j+1}')
place(1.88, '2521', 'whoosh', -21, 'pk', note='text pulls back (UI zoom out)')
# light streak draws L->R, ends at the send button
place(2.30, '871', 'sparkle', -17, 'pk', note='pink light streak draws across')
place(2.70, '168', 'whoosh', -13, 'pk', note='WHIP 1 into prompt bar')
place(2.71, '2153', 'hits', -17, 'on', lp=400, note='sub knock under whip')

# 2) PROMPT BAR 2.8-6.4
place(3.12, '902', 'ui', -17, 'on', pan=-0.35, length=0.2, note='cursor clicks into prompt bar')
text = "I have Rs10,000 and 30 days. Help me start a side business."
t0, t1 = 3.22, 5.66
nk = 27
for j in range(nk):
    t = t0 + (t1 - t0) * j / (nk - 1)
    ch = text[int(len(text) * j / nk)]
    key(t, -23 if j % 5 else -21, space=(ch == ' '), pan=-0.4 + 0.6 * j / nk)
key(5.74, -21, space=True, note='last key')
place(5.86, '2624', 'whoosh', -24, 'on', note='camera pushes in to send button')
place(6.13, '902', 'ui', -13, 'on', pan=0.2, length=0.2, note='SEND click (mouse)')
place(6.19, '2364', 'ui', -18, 'on', pan=0.2, length=0.3, note='send button press pop')
place(6.37, '3082', 'sparkle', -18, 'pk', rev=True, length=0.7, fade=0.0, note='suck-in into the orb (reversed sparkle)')
# 3) THINKING 6.37-9.0
place(6.39, '2149', 'hits', -15, 'on', note='HIT: cut to Gemini orb (bass hit)')
place(6.40, '2153', 'hits', -18, 'on', lp=300, note='sub under the cut')
place(6.66, '3116', 'sparkle', -17, 'on', length=1.2, fade=0.6, note='orb glass chime')
for t, p, st in [(6.80, -0.5, 0), (6.85, 0.45, 2), (6.90, 0.35, 4), (6.95, -0.2, -2)]:
    place(t, '2997', 'ui', -24, 'on', st=st, pan=p, length=0.2, note='orb pops in')
place(6.86, '1104', 'ui', -24, 'on', pan=0.5, note='prompt chip slides in (paper slide)')
place(7.02, '2635', 'sparkle', -24, 'on', hp=300, note='Thinking... computing texture')
for j, t in enumerate(np.arange(7.15, 8.6, 0.3)):   # loader ticks (Gemini pattern)
    place(t, '1125', 'ui', -29 - (j % 2), 'on', st=4 + (j % 3), length=0.12, note='Thinking loader tick')
place(8.75, '3083', 'sparkle', -21, 'pk', note='sparkle leaves orb')
place(9.10, '2624', 'whoosh', -20, 'on', note='glass card grows (UI zoom in)')
place(9.12, '1104', 'ui', -22, 'on', st=-3, note='card glass slide')
place(9.60, '1469', 'whoosh', -15, 'pk', note='WHIP 2: 3D swing to plan card')
# 4) PLAN CARD 9.6-13.3
place(9.86, '2364', 'ui', -18, 'on', length=0.3, note='title: Here is your 30-day launch plan')
for j, t in enumerate([9.98, 10.57, 11.17]):
    place(t, '2925', 'ui', -19, 'on', st=j * 2, pan=-0.2, length=0.25, note=f'week row {j+1} lands')
    place(t + 0.01, '1119', 'ui', -27, 'on', st=j * 2, length=0.2, note='row number badge tick')
place(11.69, '2997', 'ui', -24, 'on', st=5, pan=0.5, length=0.2, note='Rs0 counter appears')
place(12.05, '1468', 'whoosh', -15, 'pk', note='WHIP 3 to chart')
for j, t in enumerate(np.cumsum([0, .045, .045, .05, .05, .055, .06, .065, .07, .08, .09])+11.80):
    place(t, '1125', 'ui', -30, 'on', st=2 + j * 0.6, pan=0.45, length=0.1, note='counter rolling tick')
for j, t in enumerate([12.20, 12.30, 12.40, 12.50]):
    place(t, '2357', 'ui', -23, 'on', st=-3 + j * 2, pan=0.1 + j * 0.1, length=0.25, note=f'bar {j+1} grows')
place(12.78, '1119', 'ui', -21, 'on', st=3, pan=0.4, note='counter locks Rs40,000')
place(12.80, '3116', 'sparkle', -26, 'on', length=0.6, fade=0.3, note='lock shimmer')
place(12.80, '2521', 'whoosh', -22, 'pk', note='camera pulls back')
place(13.02, '2583', 'sparkle', -19, 'on', start=1.25, length=0.5, fade=0.2, pan=0.4, note='star sparkle appears')
place(13.33, '2909', 'whoosh', -17, 'pk', start=0.25, length=0.75, fade=0.15, note='star wipe swells to white')
place(13.34, '2297', 'hits', -14, 'pk', length=2.2, fade=1.4, note='HIT: white flash (trailer whoosh-hit)')
place(13.35, '2153', 'hits', -18, 'on', lp=300, note='sub under flash')
# 5) "Not just answers." 13.5-15.4
place(13.70, '3083', 'sparkle', -27, 'on', note='feature words fade in (glitter)')
for j, (t, st) in enumerate([(14.00, 0), (14.17, 2), (14.33, 4)]):
    place(t + 0.02, '2364' if j == 2 else '2357', 'ui', -20 if j == 2 else -22, 'on', st=st, length=0.3, note=['Not', 'just', 'answers.'][j])
place(14.36, '3082', 'sparkle', -25, 'on', length=0.8, fade=0.4, note='gradient word shimmer')
place(15.70, '1492', 'whoosh', -15, 'pk', note='WHIP 4 pan to features')
# 6) FEATURE CAROUSEL
place(16.00, '2925', 'ui', -19, 'on', st=-2, pan=0.0, note='Create images card + title lands')
place(16.55, '2353', 'sparkle', -18, 'pk', note='image renders (glitter)')
place(16.68, '2997', 'ui', -24, 'on', st=3, length=0.2, note='CHAI sign lights')
place(17.50, '174', 'whoosh', -15, 'pk', note='WHIP 5 (quick swoosh accent)')
place(17.50, '3115', 'whoosh', -20, 'pk', note='air layer on whip 5')
place(17.68, '2925', 'ui', -19, 'on', st=0, note='Write & fix code card lands')
for j, t in enumerate(np.arange(17.80, 18.50, 1 / 11)):
    key(t, -27, space=(j % 5 == 4), pan=0.0, note='code typing')
place(18.62, '1119', 'ui', -19, 'on', st=2, pan=0.3, note='bug fixed badge (check click)')
place(18.65, '2995', 'ui', -26, 'on', pan=0.3, note='fixed: positive beep (soft)')
place(19.03, '1469', 'whoosh', -16, 'pk', st=-2, note='WHIP 6 (lower)')
place(19.20, '2925', 'ui', -19, 'on', st=2, note='Talk it out card lands')
place(19.25, '1117', 'ui', -21, 'on', note='mic switches on')
place(19.35, '3201', 'sparkle', -24, 'on', length=1.3, fade=0.6, note='live voice swell under waveform')
place(19.55, '2357', 'ui', -26, 'on', st=5, length=0.2, note='transcript line appears')
place(20.60, '168', 'whoosh', -15, 'pk', st=1, note='WHIP 7 (fast sweep)')
place(20.80, '1104', 'ui', -18, 'on', note='PDF card slides in (paper)')
place(20.84, '2925', 'ui', -21, 'on', st=4, note='Understand any file title')
for j, t in enumerate(np.arange(20.95, 21.40, 0.09)):
    place(t, '1125', 'ui', -30, 'on', st=j, length=0.1, note='progress bar tick')
place(21.47, '1119', 'ui', -18, 'on', st=4, note='Summary ready check')
place(21.49, '3116', 'sparkle', -26, 'on', length=0.5, fade=0.25, note='summary shimmer')
for j, t in enumerate([21.62, 21.75, 21.88]):
    place(t, '2357', 'ui', -25, 'on', st=j * 2, length=0.2, note=f'summary bullet {j+1}')
place(22.28, '1474', 'whoosh', -15, 'pk', start=0.3, length=1.7, fade=0.5, note='WHIP 8 zoom-out (tunnel woosh)')
# 7) ONE AI 22.6-25.0
place(22.66, '2364', 'ui', -18, 'on', pan=-0.3, length=0.3, note='One AI')
place(22.86, '3082', 'sparkle', -24, 'on', length=0.7, fade=0.35, note='sparkle icon + for everything you do')
for j, (t, p) in enumerate(zip([22.74, 22.81, 22.88, 22.96, 23.04, 23.12], [-0.5, 0, 0.5, -0.5, 0, 0.5])):
    place(t, '2925', 'ui', -22, 'on', st=-3 + j, pan=p, length=0.25, note=f'feature card {j+1} lands')
place(24.60, '3201', 'whoosh', -18, 'pk', note='riser: push into sparkle')
place(25.05, '2675', 'sparkle', -16, 'pk', start=0.6, length=1.6, fade=0.6, note='star outline blooms (magic whip swell)')
place(25.03, '2408', 'whoosh', -17, 'pk', start=2.6, length=1.3, fade=0.7, note='whoosh into logo')
# 8) LOGO 25.5-30
place(25.50, '2149', 'hits', -16, 'on', note='LOGO SLAM bass hit')
place(25.52, '2153', 'hits', -19, 'on', lp=300, note='logo sub')
place(25.66, '2153', 'hits', -22, 'on', st=-3, note='thump pair 2nd hit')
place(25.53, '3116', 'sparkle', -17, 'on', length=1.6, fade=0.9, note='logo glass chime')
place(25.60, '2672', 'sparkle', -29, 'on', start=0.2, length=4.3, fade=2.0, lp=7000, note='logo shimmer bed (ring-out)')
for j, t in enumerate(np.linspace(25.88, 26.25, 6)):
    place(t, '2997', 'ui', -27, 'on', st=j * 0.7, pan=-0.25 + j * 0.1, length=0.15, note='Gemini letter')
for j, t in enumerate([26.80, 26.90, 26.98, 27.07]):
    place(t, '1125', 'ui', -28, 'on', st=3 + j, length=0.1, note=['Ready', 'when', 'you', 'are.'][j])
place(27.37, '2364', 'ui', -21, 'on', st=-2, length=0.3, note='Try Gemini button pops in')
place(28.42, '1119', 'ui', -27, 'on', st=5, note='hover on button')
place(28.70, '902', 'ui', -14, 'on', length=0.2, note='CLICK Try Gemini')
place(28.74, '2575', 'ui', -22, 'on', fade=0.4, note='button confirm tone')
place(28.76, '3082', 'sparkle', -24, 'on', fade=0.6, note='button glow sparkle')

# ---------- air bed (synthesised pink noise, 180-3200 Hz) with silence valleys ----------
wn = rng.standard_normal((N, 2)).astype(np.float32)
bed = sosfilt(butter(2, [180, 3200], 'bp', fs=SR, output='sos'), wn, axis=0).astype(np.float32)
drift = 0.75 + 0.25 * np.sin(np.linspace(0, 6 * np.pi, N))[:, None]
bed *= drift
g = np.ones(N, np.float32)
def valley(a, b, ramp=0.06):
    ia, ib, r = int(a * SR), int(b * SR), int(ramp * SR)
    g[ia:ib] = 0; g[ia - r:ia] = np.minimum(g[ia - r:ia], np.linspace(1, 0, r)); g[ib:ib + r] = np.minimum(g[ib:ib + r], np.linspace(0, 1, r))
valley(6.30, 6.38)       # tiny breath before the orb hit
g[:int(0.6 * SR)] *= np.linspace(0, 1, int(0.6 * SR))
g[-int(1.2 * SR):] *= np.linspace(1, 0, int(1.2 * SR))
bed *= g[:, None]
bed *= 10 ** (-46 / 20) / np.sqrt((bed ** 2).mean() + 1e-12)
STEMS['bed'] += bed
CUES.append((0.0, 'bed', 'synth', 'air bed pink noise 180-3200 Hz (not Mixkit)', -46, 'rms', 0, None, 'room air under the whole reel'))

# ---------- mix + master ----------
stem_gain = {'hits': 0, 'whoosh': 0, 'ui': 0, 'keys': 0, 'sparkle': 0, 'bed': 0}
mix = sum(STEMS[s] * 10 ** (stem_gain[s] / 20) for s in STEMS)

def comp(x, thr_db=-20, ratio=2.0, att=0.03, rel=0.25):
    lvl = np.abs(x).max(1); a, r = np.exp(-1 / (att * SR)), np.exp(-1 / (rel * SR))
    e = np.zeros_like(lvl); v = 0.0
    from scipy.signal import lfilter
    # one-pole follower (attack approx via max of two)
    ea = lfilter([1 - a], [1, -a], lvl); er = lfilter([1 - r], [1, -r], lvl)
    e = np.maximum(ea, er)
    edb = 20 * np.log10(e + 1e-9); over = np.maximum(0, edb - thr_db)
    gr = -over * (1 - 1 / ratio)
    return x * (10 ** (gr / 20))[:, None], gr.min()

mix, comp_gr = comp(mix)
meter = pyln.Meter(SR)
target = -16.0
mix *= 10 ** ((target - meter.integrated_loudness(mix)) / 20)

def tp_limit(x, ceil_db=-3.0, look=0.002, rel=0.08):
    ceil = 10 ** (ceil_db / 20)
    up = resample_poly(x, 4, 1, axis=0); tp = np.abs(up).max(1).reshape(-1, 4).max(1)[:len(x)]
    need = np.minimum(1.0, ceil / (tp + 1e-12))
    L = int(look * SR)
    from scipy.ndimage import minimum_filter1d
    need = minimum_filter1d(need, 2 * L + 1)
    gcur = np.ones_like(need); r = np.exp(-1 / (rel * SR)); gv = 1.0
    for i in range(len(need)):
        gv = need[i] if need[i] < gv else min(need[i], 1 - (1 - gv) * r)
        gcur[i] = gv
    return x * gcur[:, None], gcur

mix, glim = tp_limit(mix)
lim_db = 20 * np.log10(glim + 1e-12)
worst = np.argsort(lim_db)[:1]
os.makedirs(OUT + '/stems', exist_ok=True)
sf.write(OUT + '/Gemini_SFX_mix_v1.wav', mix, SR, subtype='PCM_24')
for s in STEMS:
    sf.write(f'{OUT}/stems/{s}.wav', STEMS[s], SR, subtype='PCM_24')

# report
lufs = meter.integrated_loudness(mix)
up = resample_poly(mix, 4, 1, axis=0)
print(f'cues={len(CUES)}  events/s={len(CUES)/DUR:.2f}  LUFS={lufs:.2f}  TP={20*np.log10(np.abs(up).max()):.2f} dBTP')
print(f'compressor max GR {comp_gr:.1f} dB; limiter max {lim_db.min():.1f} dB at {worst[0]/SR:.2f}s; >1dB limiting for {(lim_db<-1).sum()/SR*1000:.0f} ms')
for a, b in [(0, 5), (5, 10), (10, 15), (15, 20), (20, 25), (25, 30)]:
    print(f'  {a:2d}-{b:2d}s: {sum(1 for c in CUES if a <= c[0] < b and c[1] != "bed")} cues')
with open(OUT + '/cue_sheet_v1.txt', 'w') as f:
    f.write('time_s\tstem\tsource\tmixkit_title\tpeak_dBFS\talign\tpitch_st\tpan\twhat_on_screen\n')
    for c in sorted(CUES):
        f.write(f'{c[0]:6.2f}\t{c[1]}\t{c[2]}\t{c[3]}\t{c[4]:.1f}\t{c[5]}\t{c[6]:+.2f}\t{"" if c[7] is None else f"{c[7]:+.2f}"}\t{c[8]}\n')
json.dump({'lufs': lufs}, open(OUT + '/stats.json', 'w'))
# where does the limiter work hardest?
spots=[]; i=0
while i < len(lim_db):
    if lim_db[i] < -1:
        j=i
        while j < len(lim_db) and lim_db[j] < -0.2: j+=1
        spots.append((lim_db[i:j].min(), i/SR, (j-i)/SR*1000)); i=j
    else: i+=1
for s in sorted(spots)[:12]: print(f'  limiter {s[0]:.1f} dB at {s[1]:.2f}s for {s[2]:.0f} ms')
