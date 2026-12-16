"""Premium product ad (game controller, 30 s, 9:16) - v2: SaaS-motion UI SFX on top of the same beats (no music, no VO).

Palette: a low room-tone bed, air whooshes on real camera moves, energy swells on the two colour
transforms, deep impacts only on the 4 big reveals, real water drops on every floor ripple, a few
tactile mechanical clicks on the close-ups. Same rules as Nod v2: sync on the real attack, no
Mixkit file twice, sliced single takes for drops/tinks, small human drift, one shared room.

Usage: python3 -I ad_sfx_mix_v2.py <mixkit_w48_dir> <index_ok.json> <unused> <out_dir>
"""
import sys, os, json, numpy as np, soundfile as sf, librosa, pyloudnorm as pyln
from scipy.signal import resample_poly, butter, sosfilt, lfilter
from scipy.ndimage import minimum_filter1d

W, IDXF, VOF, OUT = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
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
    if mode == 'hit':                      # first point where the 1 ms envelope reaches 50 % of peak
        e = np.convolve(np.abs(y.mean(1)), np.ones(48) / 48, 'same')
        return int(np.argmax(e >= e.max() * 0.5))
    e = env(y.mean(1))
    return int(e.argmax()) if mode == 'pk' else int(np.argmax(e > e.max() * 0.1))

STEMS = {s: np.zeros((N, 2), np.float32) for s in ['hits', 'whoosh', 'ui', 'keys', 'accent', 'bed', 'room']}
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
KEYIDS = ['1386']
KP = {n: pool(i) for n, i in zip('A', KEYIDS)}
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
TP = {'glass': hits_pool(['2834', '172', '2836'], 0.45), 'drop': hits_pool(['2399'], 0.6)}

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

# ============================ CUE SHEET v2 (controller ad, 30 s) - SaaS motion UI style ============================
# Same picture beats as v1, new language: the ad is "played" like a product UI.
#   camera push/pull = UI zoom in/out, whips = UI swipes, reveals = pop + confirm tone (+ a soft sub, not a trailer boom),
#   colour change = "loading -> applied", ripples = water-UI blips, end = app closes.
# Rules kept: sync on the real attack, no Mixkit file twice, nothing named magic/fairy/game/cartoon/sparkle/glitter.
H = 'hit'

# BED: same dark room tone, 3 dB lower than v1 (UI sounds need air around them)
place(0.0, '1177', 'bed', -29, 'on', 'BED: deep room tone (whole ad)', start=3.0, length=30.0, fade=1.2, hum=False)

# 1 BOOT + REVEAL 0-2.9
place(0.55, '2574', 'ui', -26, H, 'UI BOOT: software start as the first light rises', length=1.6, fade=0.6)
tick(0.18, 'glass', 'ui', -31, 'blue rim light glint', st=5)
place(1.40, '2619', 'whoosh', -23, 'pk', 'UI ZOOM OUT: camera pulls back to reveal')
place(2.00, '3005', 'ui', -23, H, 'REVEAL: pop + light whoosh as the controller is shown')
place(2.02, '2151', 'hits', -28, H, 'soft sub thump under the reveal', lp=1800, layer=True)
place(2.10, '2867', 'accent', -26, H, 'CONFIRM tone: product on screen', length=0.8, fade=0.3, layer=True)

# 2 CLOSE-UPS 2.9-6.2
place(3.03, '2617', 'whoosh', -24, 'pk', 'UI ZOOM IN: push to the touchpad')
place(3.15, '1120', 'ui', -29, H, 'CLICK: touchpad close-up lands')
place(4.55, '2620', 'whoosh', -21, 'pk', 'UI ZOOM OUT: snap pull-back')
place(4.64, '2577', 'ui', -30, H, 'CLICK: front view locks')
place(6.03, '2627', 'whoosh', -21, 'pk', 'UI SWIPE: whip to the tilted angle')
place(6.12, '3124', 'ui', -29, H, 'SELECT: new angle settles')

# 3 BLACK -> WHITE = "loading -> applied" 8.3-9.6
place(8.40, '2529', 'accent', -26, H, 'LOADING: light starts painting the shell', length=1.0, fade=0.3)
place(9.02, '2621', 'whoosh', -26, 'pk', 'UI zoom-in swell into the change', layer=True)
place(9.35, '2356', 'ui', -25, H, 'POP: controller is WHITE')
place(9.36, '2520', 'accent', -29, H, 'APPLIED: high-tech confirmation', length=0.4, layer=True)
place(9.37, '2299', 'hits', -29, H, 'soft sub under the change', lp=1500, length=0.6, fade=0.3, layer=True)

# 4 WHITE world 10-15.3
place(10.55, '2602', 'accent', -31, H, 'light pillars power up', length=1.8, fade=1.0)
place(13.00, '1533', 'whoosh', -21, 'pk', 'UI SLIDE: whip around to the front')
place(13.80, '2626', 'whoosh', -28, 'pk', 'rings sweep around', sweep=(-0.4, 0.4))

# 5 WHITE -> RED = "theme switch" 15.3-17
place(15.72, '2636', 'whoosh', -22, 'pk', 'UI SWEEP: tips over into the red theme')
place(15.90, '3120', 'whoosh', -25, 'pk', 'red light streaks slide past', sweep=(0.5, -0.5), layer=True)
place(16.45, '2365', 'ui', -23, H, 'POP: RED controller lands')
place(16.47, '2519', 'accent', -27, H, 'THEME SWITCHED notification', length=0.4, layer=True)
place(16.48, '2112', 'hits', -28, H, 'soft thump under the red', lp=1500, layer=True)
place(16.95, '902', 'ui', -27, H, 'WATER BLIP: ripple on the floor')

# 6 console stage 18-22
place(18.10, '2605', 'whoosh', -25, 'pk', 'drift back, red rings appear')
place(20.37, '2616', 'whoosh', -23, 'pk', 'UI ZOOM OUT: pull back to the console stage')
place(20.60, '2622', 'whoosh', -27, 'pk', 'neon lines drop in', layer=True)
place(20.95, '1317', 'ui', -27, H, 'WATER: drop at the centre ripple')
place(21.00, '3180', 'accent', -30, H, 'console powers on', layer=True)

# 7 three controllers land 22.4-23.3
place(22.45, '1491', 'whoosh', -24, 'pk', 'red flies in from the bottom right', pan=0.4)
place(22.55, '2357', 'ui', -25, H, 'POP: red lands', pan=0.4, layer=True)
place(22.80, '168', 'whoosh', -26, 'pk', 'black slides in from the left', pan=-0.5)
place(22.86, '2358', 'ui', -27, H, 'POP: black lands', length=0.3, pan=-0.5, layer=True)
place(22.95, '2625', 'whoosh', -24, 'pk', 'white drops from the top', layer=True)
place(23.05, '2364', 'ui', -20, H, 'HERO: white lands (hard pop)', length=0.25)
place(23.06, '558', 'hits', -23, H, 'HERO: soft drum sub under the landing', lp=1600, layer=True)
place(23.10, '2870', 'accent', -23, H, 'HERO: success tone - lineup complete', length=0.9, fade=0.4, layer=True)
place(23.30, '2925', 'ui', -25, H, 'WATER: bubble on the big ripple')

# 8 hero hold: rings pulse like a "live" indicator, then the app closes
for j, tt in enumerate([24.47, 25.53, 26.50, 27.53, 28.43]):
    tick(tt, 'glass', 'ui', -27 - j * 0.9, f'PULSE: ring pulse {j + 1} (soft glass blip)', st=2)
place(29.05, '2576', 'ui', -24, H, 'APP CLOSES: fade to black', length=0.9, fade=0.5)
fi = int(1.0 * SR); STEMS['bed'][:fi] *= np.linspace(0, 1, fi)[:, None]
fo = int(1.0 * SR); STEMS['bed'][int(29.0 * SR):int(29.0 * SR) + fo] *= np.linspace(1, 0, fo)[:, None]; STEMS['bed'][int(30.0 * SR) - 1:] = 0

# ---------- validation ----------
ids = [c[2] for c in CUES if c[2].startswith('mixkit-') and '#' not in c[2]]
dups = {x for x in ids if ids.count(x) > 1}
assert not dups, f'duplicate Mixkit files: {dups}'
BAD = ['magic', 'fairy', 'game', 'cartoon', 'christmas', 'sparkle', 'glitter']
bad_names = [c for c in CUES if any(k in c[3].lower() for k in BAD)]
ui_sorted = sorted(UI_TIMES)
overlaps = [(a[0], a[2], b[0], b[2]) for a, b in zip(ui_sorted, ui_sorted[1:]) if b[0] - a[0] < 0.12 and not (a[1] or b[1])]
whooshes = sum(1 for c in CUES if c[1] == 'whoosh')
meter = pyln.Meter(SR)

# ---------- tone: no rumble/fizz on the small stuff ----------
def shelf(x, f0, gdb):
    A = 10 ** (gdb / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / 2 * np.sqrt((A + 1 / A) * (1 / 0.7 - 1) + 2); c = np.cos(w)
    b = [A * ((A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al)]
    a = [(A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0).astype(np.float32)
hp = butter(2, 140, 'hp', fs=SR, output='sos')
for s in ('ui', 'accent'):
    STEMS[s] = shelf(sosfilt(hp, STEMS[s], axis=0).astype(np.float32), 9000, -2.0)
STEMS['bed'] = sosfilt(butter(2, [40, 2500], 'bp', fs=SR, output='sos'), STEMS['bed'], axis=0).astype(np.float32)

# ---------- one shared space: v2 = a tighter, cleaner room (0.7 s) so UI sounds stay crisp ----------
from scipy.signal import fftconvolve
rr = np.random.default_rng(5); L = int(1.2 * SR); tt = np.arange(L) / SR
IR = np.stack([rr.standard_normal(L), rr.standard_normal(L)], 1) * np.exp(-6.91 * tt / 0.7)[:, None]
IR = sosfilt(butter(2, [250, 6000], 'bp', fs=SR, output='sos'), IR, axis=0)
IR = np.concatenate([np.zeros((int(0.025 * SR), 2)), IR]); IR /= np.sqrt((IR ** 2).sum(0))
SEND = {'ui': 0.20, 'accent': 0.18, 'hits': 0.13, 'whoosh': 0.07}
dry = sum(STEMS[s] * g for s, g in SEND.items()).mean(1)
STEMS['room'] = np.stack([fftconvolve(dry, IR[:, c])[:N] for c in (0, 1)], 1).astype(np.float32)

# ---------- mix + master (no VO: -15 LUFS, -1.5 dBTP so the AAC file stays under -1) ----------
def comp(x, thr=-20, ratio=2.0, att=0.03, rel=0.25):
    lvl = np.abs(x).max(1); a, r = np.exp(-1 / (att * SR)), np.exp(-1 / (rel * SR))
    e = np.maximum(lfilter([1 - a], [1, -a], lvl), lfilter([1 - r], [1, -r], lvl))
    gr = -np.maximum(0, 20 * np.log10(e + 1e-9) - thr) * (1 - 1 / ratio)
    return x * (10 ** (gr / 20))[:, None], gr.min()
mix = sum(STEMS.values())
mix *= 10 ** ((-17.0 - meter.integrated_loudness(mix)) / 20)
mix, cgr = comp(mix, thr=-12, ratio=1.8, att=0.02, rel=0.2)
mix *= 10 ** ((-15.0 - meter.integrated_loudness(mix)) / 20)   # -15 keeps the hits' punch (platforms normalise anyway)
def tp_limit(x, ceil_db=-1.5, look=0.002, rel=0.08):
    tp = np.abs(resample_poly(x, 4, 1, axis=0)).max(1).reshape(-1, 4).max(1)[:len(x)]
    need = minimum_filter1d(np.minimum(1.0, 10 ** (ceil_db / 20) / (tp + 1e-12)), 2 * int(look * SR) + 1)
    gc = np.empty_like(need); r = np.exp(-1 / (rel * SR)); gv = 1.0
    for k in range(len(need)):
        gv = need[k] if need[k] < gv else min(need[k], 1 - (1 - gv) * r); gc[k] = gv
    return x * gc[:, None], 20 * np.log10(gc + 1e-12)
mix, lim = tp_limit(mix)
fo = int(0.05 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
gall = 10 ** ((meter.integrated_loudness(mix) - meter.integrated_loudness(sum(STEMS.values()))) / 20)
os.makedirs(OUT + '/stems', exist_ok=True)
sf.write(OUT + '/Ad_SFX_mix_v2.wav', mix, SR, subtype='PCM_24')
for s in STEMS: sf.write(f'{OUT}/stems/sfx_{s}.wav', STEMS[s] * gall, SR, subtype='PCM_24')
print(f'cues={len(CUES)} whooshes={whooshes} mixkit_files={len(set(ids))} takes={len(TAKEN)}')
print(f'mix LUFS={meter.integrated_loudness(mix):.2f} TP={20*np.log10(np.abs(resample_poly(mix,4,1,axis=0)).max()):.2f}dBTP bus_comp={cgr:.1f}dB')
print(f'bed {meter.integrated_loudness(STEMS["bed"]*gall):.1f} LUFS, room {meter.integrated_loudness(STEMS["room"]*gall):.1f} LUFS')
print(f'bad names: {len(bad_names)}  UI overlaps <0.12s unflagged: {len(overlaps)}', overlaps[:6])
print('transient problems:', PROBLEMS or 'NONE')
spots, k = [], 0
while k < len(lim):
    if lim[k] < -1:
        j = k
        while j < len(lim) and lim[j] < -0.2: j += 1
        spots.append((lim[k:j].min(), k / SR, (j - k) / SR * 1000)); k = j
    else: k += 1
print(f'limiter spots >1 dB: {len(spots)}; worst:', [f'{s[0]:.1f}dB@{s[1]:.2f}s' for s in sorted(spots)[:6]])
with open(OUT + '/cue_sheet_v2.txt', 'w') as f:
    f.write('time_s\tstem\tsource\tmixkit_title\tpeak_dBFS_pre_bus\talign\tpan\twhat_on_screen\n')
    for c in sorted(CUES, key=lambda c: c[0]):
        f.write(f'{c[0]:6.2f}\t{c[1]}\t{c[2]}\t{c[3]}\t{c[4]:.1f}\t{c[5]}\t{"" if c[6] is None else c[6]}\t{c[7]}\n')
