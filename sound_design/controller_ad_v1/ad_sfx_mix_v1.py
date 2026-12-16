"""Premium product ad (game controller, 30 s, 9:16) - cinematic SFX only, no music, no voice-over.

Palette: a low room-tone bed, air whooshes on real camera moves, energy swells on the two colour
transforms, deep impacts only on the 4 big reveals, real water drops on every floor ripple, a few
tactile mechanical clicks on the close-ups. Same rules as Nod v2: sync on the real attack, no
Mixkit file twice, sliced single takes for drops/tinks, small human drift, one shared room.

Usage: python3 -I ad_sfx_mix_v1.py <mixkit_w48_dir> <index_ok.json> <unused> <out_dir>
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

# ============================ CUE SHEET v1 (controller ad, 30 s) ============================
# Story: dark reveal (black) -> push/pull close-ups -> light paints it WHITE -> pillars of light
#        -> whip into a RED world -> pull out to the console -> 3 controllers land -> hero, rings pulse -> fade.
# Premium = restraint: 4 deep hits only (black reveal, white, red, hero landing), everything else soft.
H = 'hit'
TP['drop'] = sorted(TP['drop'], key=lambda d: -d['pk'])[:25]     # only the cleanest single drops

# BED: low room tone under the whole ad (dark stage), fades in and out with the picture
place(0.0, '1177', 'bed', -26, 'on', 'BED: deep cinematic room tone (whole ad)', start=3.0, length=30.0, fade=1.2, hum=False)

# 1 DARK REVEAL 0-2.9
tick(0.18, 'glass', 'ui', -30, 'blue rim light glints in the dark', st=5)
place(2.00, '1170', 'accent', -22, 'pk', 'RISER: wind swell builds out of the dark into the reveal', start=4.8, length=3.0, fade=0.03, layer=True)
place(1.40, '2604', 'whoosh', -26, 'pk', 'slow pull-out reveals the controller')
place(2.00, '774', 'hits', -19, H, 'HIT 1: full black controller revealed (space impact)', length=3.5, fade=1.5)
place(2.02, '677', 'accent', -24, H, 'glossy shine on the reveal (glass hit)', length=2.5, fade=1.2, layer=True)

# 2 CLOSE-UPS 2.9-6
place(3.03, '1492', 'whoosh', -19, 'pk', 'WHOOSH: fast push-in to the touchpad')
place(3.14, '2857', 'ui', -27, H, 'TACTILE: precision click as the camera lands on the close-up')
place(4.55, '1468', 'whoosh', -19, 'pk', 'WHOOSH: snap pull-back to the front view')
place(4.62, '2580', 'ui', -29, H, 'TACTILE: soft button click on the front view', layer=True)
place(6.03, '2627', 'whoosh', -19, 'pk', 'WHOOSH: whip to the tilted dark angle')
place(6.08, '2151', 'hits', -25, H, 'low body thud under the whip', lp=2000, layer=True)

# 3 BLACK -> WHITE transform 7.5-9.5
place(9.00, '1445', 'accent', -29, 'pk', 'tension swell before the transform', start=1.4, length=2.2, fade=0.3)
place(9.05, '2589', 'accent', -21, 'pk', 'ENERGY: white light flows across the shell', length=3.0, fade=1.0, layer=True)
place(9.35, '2908', 'hits', -20, H, 'HIT 2: controller is fully WHITE', length=3.0, fade=1.2)
tick(9.37, 'glass', 'ui', -26, 'clean glass shine on the white finish', st=3, layer=True)

# 4 WHITE world 10-15.3
place(10.55, '2602', 'accent', -29, H, 'pillars of light power up behind', length=2.0, fade=1.0)
place(13.00, '1481', 'whoosh', -19, 'pk', 'WHOOSH: whip around to the front')
place(13.80, '2632', 'whoosh', -27, 'pk', 'light rings sweep around', sweep=(-0.4, 0.4))

# 5 WHITE -> RED 15.3-17
place(15.72, '2919', 'whoosh', -19, 'pk', 'RISER-HIT: controller tips over into the red world')
place(15.90, '1474', 'whoosh', -24, 'pk', 'red light streaks fly past', length=1.4, fade=0.4, sweep=(0.5, -0.5), layer=True)
place(16.45, '2909', 'hits', -20, H, 'HIT 3: RED controller swings in and settles', length=2.0, fade=1.2)
tick(16.95, 'drop', 'ui', -28, 'WATER: ripple on the floor under the red controller')

# 6 RED -> console stage 18-22
place(18.10, '2605', 'whoosh', -24, 'pk', 'camera drifts back, red rings appear')
place(20.37, '1486', 'whoosh', -20, 'pk', 'WHOOSH: blur pull-out to the console stage', length=2.0, fade=0.6)
place(20.60, '1467', 'whoosh', -26, 'pk', 'neon lines fall around the console', layer=True)
tick(20.95, 'drop', 'ui', -24, 'WATER: drop at the centre, rings spread')
place(20.97, '2297', 'accent', -30, 'on', 'console presence: low hum under the stage', length=2.6, fade=1.5, layer=True)

# 7 THREE CONTROLLERS LAND 22.2-23.4
place(22.45, '3115', 'whoosh', -22, 'pk', 'red controller flies in from the bottom right', pan=0.4)
place(22.55, '558', 'hits', -23, H, 'red lands (soft thump)', lp=1800, pan=0.4, layer=True)
tick(22.57, 'drop', 'ui', -27, 'WATER: ripple under the red one', pan=0.4, layer=True)
place(22.80, '168', 'whoosh', -24, 'pk', 'black controller slides in from the left', pan=-0.5)
place(22.85, '2112', 'hits', -25, H, 'black lands (soft thump)', lp=1600, pan=-0.5, layer=True)
place(22.95, '2625', 'whoosh', -21, 'pk', 'white controller drops from the top', layer=True)
place(23.05, '781', 'hits', -19, H, 'HIT 4: white lands in front of the console - HERO', length=4.0, fade=2.0)
place(23.07, '498', 'hits', -21, H, 'deep heartbeat under the hero landing', layer=True)
tick(23.30, 'drop', 'ui', -24, 'WATER: big ripple from the hero landing')

# 8 HERO: the rings pulse like a heartbeat, then fade 23.4-30
for j, tt in enumerate([24.47, 25.53, 26.50, 27.53, 28.43]):
    tick(tt, 'drop', 'ui', -27 - j * 0.8, f'WATER: ring pulse {j + 1}', st=-1)
place(29.05, '2901', 'hits', -25, H, 'closing low boom as the picture fades to black', lp=3000, length=0.95, fade=0.6)
fi = int(1.0 * SR); STEMS['bed'][:fi] *= np.linspace(0, 1, fi)[:, None]          # bed fades in with the first light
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

# ---------- one shared space: a dark hall (1.4 s decay) for a product-on-a-stage feel ----------
from scipy.signal import fftconvolve
rr = np.random.default_rng(5); L = int(2.2 * SR); tt = np.arange(L) / SR
IR = np.stack([rr.standard_normal(L), rr.standard_normal(L)], 1) * np.exp(-6.91 * tt / 1.4)[:, None]
IR = sosfilt(butter(2, [250, 6000], 'bp', fs=SR, output='sos'), IR, axis=0)
IR = np.concatenate([np.zeros((int(0.025 * SR), 2)), IR]); IR /= np.sqrt((IR ** 2).sum(0))
SEND = {'ui': 0.40, 'accent': 0.30, 'hits': 0.22, 'whoosh': 0.12}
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
sf.write(OUT + '/Ad_SFX_mix_v1.wav', mix, SR, subtype='PCM_24')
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
with open(OUT + '/cue_sheet_v1.txt', 'w') as f:
    f.write('time_s\tstem\tsource\tmixkit_title\tpeak_dBFS_pre_bus\talign\tpan\twhat_on_screen\n')
    for c in sorted(CUES, key=lambda c: c[0]):
        f.write(f'{c[0]:6.2f}\t{c[1]}\t{c[2]}\t{c[3]}\t{c[4]:.1f}\t{c[5]}\t{"" if c[6] is None else c[6]}\t{c[7]}\n')
