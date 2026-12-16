"""Premium product ad (game controller, 30 s, 9:16) - v4: FUTURISTIC sound language + background music (no VO).

Palette: a deep sci-fi machine hum bed (+ a quiet computer ambience once the shell powers up), sci-fi sweeps
and warp slides on every camera move, energy power-ups on the colour transforms, tech/space/shockwave impacts
on the 4 reveals with a designed sub-drop under each, servo + HUD-scan details on the close-ups, digital
confirms on every landing, sonar pings on the ring pulses and a glitch-rewind power-down at the end.
Same rules as v2: sync on the real attack, no Mixkit file twice, small human drift, one shared room.

Usage: MUSIC_WAV=<Mixkit music 464 as 48 kHz stereo wav> python3 -I ad_sfx_music_mix_v4.py <mixkit_w48_dir> <index_ok.json> <unused> <out_dir>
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
    if mode == 'start': return 0                # synth layers: the first sample is the cue time
    if mode == 'hit':                      # first point where the 1 ms envelope reaches 50 % of peak
        e = np.convolve(np.abs(y.mean(1)), np.ones(48) / 48, 'same')
        return int(np.argmax(e >= e.max() * 0.5))
    e = env(y.mean(1))
    return int(e.argmax()) if mode == 'pk' else int(np.argmax(e > e.max() * 0.1))

STEMS = {s: np.zeros((N, 2), np.float32) for s in ['hits', 'whoosh', 'ui', 'keys', 'accent', 'bed', 'room']}   # + 'music' (built in the tail)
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
# ============================ CUE SHEET v4 (controller ad, 30 s) - FUTURISTIC + MUSIC (SFX same as v3, pings retuned) ============================
# Same picture beats, new world: the controller is a piece of sci-fi hardware booting up.
#   camera moves = sci-fi sweeps / warp slides, close-ups = servo + HUD scan, colour changes = energy power-up,
#   reveals = tech impact + designed sub-drop + digital confirm, ring pulses = sonar pings, end = glitch power-down.
# Synth layers (sub-drops, risers, pings, power-down) are designed in code and always sit UNDER a real recording.
H = 'hit'
srng = np.random.default_rng(23)

def synth_put(t, y, stem, db, note, align='hit', pan=None, layer=True):
    put(t, y.astype(np.float32), stem, db, align, pan)
    if stem in ('ui', 'hits', 'accent'): UI_TIMES.append((t, layer, note))
    CUES.append((t, stem, 'synth', 'designed in code (no file)', db, align, pan, note))

def st2(y, d_ms=0.0):                       # mono -> stereo, optional tiny right-side delay for width
    d = int(d_ms * SR / 1000); r = np.concatenate([np.zeros(d), y])[:len(y)]
    return np.stack([y, r], 1)

def synth_sub(t, f0, f1, dur, db, note):
    """Sub-drop: exponential sine sweep, 5 ms attack, exponential decay, light tanh so phones hear it."""
    n = int(dur * SR); tt = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (tt / dur); ph = 2 * np.pi * np.cumsum(f) / SR
    e = np.minimum(1, tt / 0.005) * np.exp(-tt / (dur * 0.33))
    y = np.tanh(1.6 * np.sin(ph) * e) / np.tanh(1.6)
    synth_put(t, st2(y), 'hits', db, note)

def synth_riser(t_end, dur, db, note, f0=110, f1=880):
    """Riser: two detuned saws sweeping up + airy noise, squared ramp, cut sharp on the hit."""
    n = int(dur * SR); tt = np.arange(n) / SR; r = tt / dur
    f = f0 * (f1 / f0) ** r
    saws = [2 * ((np.cumsum(f * d) / SR) % 1) - 1 for d in (0.994, 1.006)]
    saw = sosfilt(butter(2, 2400, 'lp', fs=SR, output='sos'), np.stack(saws, 1), axis=0)
    noi = sosfilt(butter(2, [2500, 9000], 'bp', fs=SR, output='sos'), srng.standard_normal((n, 2)), axis=0)
    y = (0.6 * saw + 0.5 * noi) * (r ** 2)[:, None]
    k = int(0.004 * SR); y[-k:] *= np.linspace(1, 0, k)[:, None]
    synth_put(t_end - dur, y, 'whoosh', db, note, align='start')

def synth_ping(t, f, db, note):
    """Sonar ping: sine with a slight FM wobble + a quiet 2.01x partial, 0.35 s decay, 0.6 ms stereo offset."""
    dur = 0.9; n = int(dur * SR); tt = np.arange(n) / SR
    f = f * 2 ** (srng.uniform(-0.08, 0.08) / 12)
    mod = 1 + 0.004 * np.sin(2 * np.pi * 6.5 * tt)
    y = np.sin(2 * np.pi * np.cumsum(f * mod) / SR) + 0.18 * np.sin(2 * np.pi * 2.01 * f * tt) * np.exp(-tt / 0.08)
    y *= np.minimum(1, tt / 0.002) * np.exp(-tt / 0.35)
    synth_put(t, st2(y, 0.6), 'accent', db + srng.uniform(-0.8, 0.8), note, layer=False)

def synth_powerdown(t, dur, db, note):
    """Power-down: sine falling 600 -> 50 Hz, level falls with it."""
    n = int(dur * SR); tt = np.arange(n) / SR
    f = 600 * (50 / 600) ** (tt / dur); y = np.tanh(1.3 * np.sin(2 * np.pi * np.cumsum(f) / SR))
    y *= np.minimum(1, tt / 0.01) * (1 - tt / dur) ** 1.5
    synth_put(t, st2(y, 0.4), 'accent', db, note, align='start')

# BED: sci-fi machine hum the whole ad; a quiet computer ambience joins once the shell has powered up (9.4 s)
place(0.0, '2137', 'bed', -32, 'on', 'BED: sci-fi machine deep hum (whole ad)', start=2.0, length=30.0, fade=1.2, hum=False)
place(9.40, '2507', 'bed', -40, 'on', 'BED: computer ambience - the hardware is now ON', length=20.0, fade=1.5, hum=False)

# 1 BOOT + REVEAL 0-2.9
place(0.18, '903', 'ui', -29, H, 'blue rim light glint: fast sci-fi bleep', pan=0.3)
place(0.55, '2602', 'accent', -28, H, 'POWER UP: electronics boot as the first light rises', length=1.45, fade=0.5)
synth_riser(2.00, 1.5, -28, 'riser into the reveal')
place(1.40, '2626', 'whoosh', -24, 'pk', 'futuristic zoom move: camera pulls back')
place(2.00, '2303', 'hits', -22, H, 'REVEAL: futuristic bass hit')
synth_sub(2.00, 80, 35, 1.4, -24, 'REVEAL: designed sub-drop')
place(2.08, '3116', 'accent', -27, H, 'SYSTEM ONLINE: cybernetic affirmation', length=1.2, fade=0.4, layer=True)

# 2 CLOSE-UPS 2.9-6.2 (hardware inspection)
place(3.03, '3114', 'whoosh', -23, 'pk', 'fast sci-fi sweep: push into the touchpad')
place(3.15, '3118', 'ui', -28, H, 'LOCK-ON: alien tech button as the touchpad fills frame')
place(3.35, '3122', 'accent', -34, H, 'HUD SCAN: computer calculations over the close-up', length=1.1, fade=0.4)
place(4.55, '2639', 'whoosh', -23, 'pk', 'metal sweep: snap pull-back')
place(4.64, '900', 'ui', -29, H, 'sci-fi click: front view locks')
place(6.03, '3113', 'whoosh', -23, 'pk', 'WARP SLIDE: whip to the tilted angle')
place(6.05, '1022', 'accent', -32, H, 'glitch flicker on the whip', layer=True)
place(6.18, '3117', 'ui', -28, H, 'SERVO: mechanical movement as the angle settles', length=1.2, fade=0.4)

# 3 BLACK -> WHITE = energy power-up 7.3-9.6
place(9.30, '2589', 'whoosh', -25, 'pk', 'ENERGY flowing as light paints the shell', length=2.6, fade=0.6)
synth_riser(9.35, 1.3, -28, 'riser into the white', f0=90, f1=1200)
place(8.60, '2600', 'accent', -30, H, 'static power-up crackle on the shell', length=0.8, fade=0.3)
place(9.35, '2952', 'hits', -22, H, 'IMPACT: tech impact - shell is WHITE', start=0.2)
synth_sub(9.35, 70, 32, 1.2, -26, 'WHITE: designed sub-drop')
place(9.37, '2520', 'accent', -28, H, 'CONFIRM: high-tech bleep', length=0.5, layer=True)
place(9.50, '2951', 'ui', -31, H, 'digital glitch break tail', length=0.4)

# 4 WHITE world 10-15.3
place(10.45, '2133', 'accent', -31, 'on', 'light pillars rise: technological hum', length=2.2, fade=1.0)
place(13.00, '1533', 'whoosh', -24, 'pk', 'futuristic slide: whip around to the front')
place(13.80, '2631', 'whoosh', -27, 'pk', 'digital sweep: rings sweep around', sweep=(-0.5, 0.5))

# 5 WHITE -> RED 15.0-17
synth_riser(15.72, 0.9, -29, 'short riser into the red world', f0=200, f1=1600)
place(15.72, '2636', 'whoosh', -22, 'pk', 'metal sweep: tips over into the red world')
place(15.74, '2595', 'accent', -32, H, 'small electric glitch as the world switches', layer=True)
place(15.90, '1467', 'whoosh', -25, 'pk', 'laser swoosh: red streaks slide past', sweep=(0.5, -0.5))
place(16.20, '2527', 'accent', -30, H, 'SERVO DOOR: red controller swings in', start=0.8)
place(16.45, '774', 'hits', -22, H, 'IMPACT: RED controller lands (space impact)', length=2.5, fade=1.0)
synth_sub(16.45, 85, 38, 1.0, -27, 'RED: designed sub-drop')
place(16.50, '3121', 'accent', -29, H, 'RED ALERT: technology alert transition', length=1.2, fade=0.5, layer=True)
place(16.95, '902', 'ui', -27, H, 'water sci-fi bleep: floor ripple')

# 6 console stage 17.8-22
place(17.80, '2634', 'whoosh', -28, 'on', 'slow futuristic sweep: drift with the red rings', length=2.0, fade=0.6)
place(20.37, '169', 'whoosh', -23, 'pk', 'sweep pass-by: blur pull-out to the console stage', length=1.6, fade=0.5)
place(20.39, '2594', 'accent', -33, H, 'electric buzz glitch on the pull-out', layer=True)
place(20.60, '2596', 'whoosh', -27, 'pk', 'electric whoosh: neon lines fall')
place(20.95, '3180', 'accent', -28, H, 'MACHINE ACTIVATION: console powers on', length=1.3, fade=0.5)
place(20.96, '1317', 'ui', -29, H, 'water drop at the centre ripple', layer=True)

# 7 three controllers land 22.2-23.4
place(22.45, '3120', 'whoosh', -24, 'pk', 'tech slide: red flies in from the bottom right', pan=0.4)
place(22.55, '901', 'ui', -25, H, 'robot click: red lands', pan=0.4)
place(22.56, '2299', 'hits', -29, H, 'short bass under the red landing', lp=1500, length=0.6, fade=0.3, layer=True)
place(22.80, '2635', 'whoosh', -25, 'pk', 'cinematic sweep: black slides in from the left', pan=-0.5)
place(22.86, '3124', 'ui', -26, H, 'select: black lands', pan=-0.5)
place(22.95, '1531', 'whoosh', -24, 'pk', 'warp slide: white drops from the top')
place(23.05, '2599', 'hits', -22, H, 'HERO: heavy electric shockwave (its own build starts 0.8 s early)', start=2.6, length=3.0, fade=1.2, layer=True)
synth_sub(23.05, 90, 30, 2.0, -25, 'HERO: long designed sub-drop')
place(23.10, '3123', 'accent', -24, H, 'LINEUP COMPLETE: technology notification', length=1.2, fade=0.4, layer=True)
place(23.30, '2365', 'ui', -26, H, 'electric pop on the big ripple')

# 8 hero hold: the rings pulse = sonar pings tuned into the music (D6 D6 E6 D6 A5; track centre = A), then a glitch power-down
for j, (tt, f) in enumerate(zip([24.47, 25.53, 26.50, 27.53, 28.43], [1174.7, 1174.7, 1318.5, 1174.7, 880.0])):
    synth_ping(tt, f, -27 - j * 1.0, f'SONAR PING: ring pulse {j + 1}')
place(29.00, '1093', 'ui', -27, 'on', 'GLITCH REWIND: hardware powers down to black', length=1.0, fade=0.6)
synth_powerdown(29.00, 0.9, -31, 'power-down sweep under the fade')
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

# ---------- one shared space: v3 = a bigger, darker sci-fi space (0.9 s) so sweeps and pings hang in the air ----------
from scipy.signal import fftconvolve
rr = np.random.default_rng(5); L = int(1.2 * SR); tt = np.arange(L) / SR
IR = np.stack([rr.standard_normal(L), rr.standard_normal(L)], 1) * np.exp(-6.91 * tt / 0.9)[:, None]
IR = sosfilt(butter(2, [250, 6000], 'bp', fs=SR, output='sos'), IR, axis=0)
IR = np.concatenate([np.zeros((int(0.025 * SR), 2)), IR]); IR /= np.sqrt((IR ** 2).sum(0))
SEND = {'ui': 0.18, 'accent': 0.22, 'hits': 0.11, 'whoosh': 0.08}
dry = sum(STEMS[s] * g for s, g in SEND.items()).mean(1)
STEMS['room'] = np.stack([fftconvolve(dry, IR[:, c])[:N] for c in (0, 1)], 1).astype(np.float32)

# ---------- mix + master (no VO: -15 LUFS, -1.5 dBTP so the AAC file stays under -1) ----------
def comp(x, thr=-20, ratio=2.0, att=0.03, rel=0.25):
    lvl = np.abs(x).max(1); a, r = np.exp(-1 / (att * SR)), np.exp(-1 / (rel * SR))
    e = np.maximum(lfilter([1 - a], [1, -a], lvl), lfilter([1 - r], [1, -r], lvl))
    gr = -np.maximum(0, 20 * np.log10(e + 1e-9) - thr) * (1 - 1 / ratio)
    return x * (10 ** (gr / 20))[:, None], gr.min()
# ---------- MUSIC (new in v4): Mixkit 464 "Sci-Fi Score" (Arulo), dark sci-fi score, tonal centre A ----------
# Edit to picture, measured on the track (no listening):
#   track 10.357 s = its low end comes in  -> lands on the REVEAL at 2.00 (intro pads play under the dark opening)
#   video 22.55-22.85 music pulls out (trailer trick: a gap before the big hit; the shockwave build fills it)
#   track 30.515 s = a strong low accent    -> lands on the HERO at 23.05 (second segment)
#   video 29.00 tape-stop: the music winds down with the glitch-rewind power-down, silent by 29.8
MUSF = os.environ['MUSIC_WAV']
mus, _ = sf.read(MUSF, always_2d=True); mus = mus.astype(np.float32)
music = np.zeros((N, 2), np.float32)
def mseg(v0, v1, t0, fin, fout):
    a = int(v0 * SR); x = mus[int(t0 * SR):int(t0 * SR) + int(v1 * SR) - a].copy()
    if fin: n = int(fin * SR); x[:n] *= np.linspace(0, 1, n)[:, None]
    if fout: n = int(fout * SR); x[-n:] *= np.linspace(1, 0, n)[:, None]
    music[a:a + len(x)] += x
T_ENTRY, T_HERO, PRE = 10.357, 30.515, 0.012
mseg(0.0, 22.85, T_ENTRY - 2.00, 0.8, 0.30)
mseg(23.05 - PRE, 29.0, T_HERO - PRE, 0.004, 0)
# tape-stop 29.00 -> 29.80: playback speed falls 1 -> 0, the pitch drops with it
TS = 0.8; n = int(TS * SR); tt = np.arange(n) / SR
pos = np.cumsum((1 - tt / TS) ** 1.6)                         # read position in source samples
src = mus[int((T_HERO + 29.0 - 23.05) * SR):][:int(pos.max()) + 2]
ts = np.stack([np.interp(pos, np.arange(len(src)), src[:, c]) for c in (0, 1)], 1).astype(np.float32)
ts[-int(0.08 * SR):] *= np.linspace(1, 0, int(0.08 * SR))[:, None]
music[int(29.0 * SR):int(29.0 * SR) + n] = ts; music[int(29.0 * SR) + n:] = 0
# tone: 30 Hz HP, -2.5 dB at 3 kHz (where the UI clicks and pings live)
music = sosfilt(butter(2, 30, 'hp', fs=SR, output='sos'), music, axis=0).astype(np.float32)
def peq(x, f0, gdb, q):
    A = 10 ** (gdb / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q)
    b = [1 + al * A, -2 * np.cos(w), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w), 1 - al / A]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0).astype(np.float32)
music = peq(music, 3000, -2.5, 0.9)
# level: music sits 4 LU under the whole SFX bus (SFX are still the story)
sfx_lufs = meter.integrated_loudness(sum(STEMS.values()))
music *= 10 ** ((sfx_lufs - 4.0 - meter.integrated_loudness(music)) / 20)
# automation (measured, no listening):
#   intro 0-1.7 s sits 5 dB lower and opens up into the reveal (the track's own breath at 1.5-2.0 s stays)
#   each of the 4 impacts dips the music 4 dB for an instant, recovering with a 0.35 s time constant
tv = np.arange(N) / SR
auto = np.where(tv < 1.7, -5.0, np.where(tv < 1.95, -5.0 * (1.95 - tv) / 0.25, 0.0))
for ti in (2.00, 9.35, 16.45, 23.05):
    auto += np.where(tv >= ti, -4.0 * np.exp(-(tv - ti) / 0.35), 0.0)
duck_db = auto
music *= (10 ** (auto / 20))[:, None]
STEMS['music'] = music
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
sf.write(OUT + '/Ad_SFX_Music_mix_v4.wav', mix, SR, subtype='PCM_24')
for s in STEMS: sf.write(f'{OUT}/stems/sfx_{s}.wav', STEMS[s] * gall, SR, subtype='PCM_24')
print(f'cues={len(CUES)} whooshes={whooshes} mixkit_files={len(set(ids))} takes={len(TAKEN)}')
print(f'mix LUFS={meter.integrated_loudness(mix):.2f} TP={20*np.log10(np.abs(resample_poly(mix,4,1,axis=0)).max()):.2f}dBTP bus_comp={cgr:.1f}dB')
print(f'bed {meter.integrated_loudness(STEMS["bed"]*gall):.1f} LUFS, room {meter.integrated_loudness(STEMS["room"]*gall):.1f} LUFS')
print(f'bad names: {len(bad_names)}  UI overlaps <0.12s unflagged: {len(overlaps)}', overlaps[:6])
print(f'music {meter.integrated_loudness(STEMS["music"]*gall):.1f} LUFS ({sfx_lufs - meter.integrated_loudness(music):.1f} LU under the SFX bus), automation min {duck_db.min():.1f} dB')
print('transient problems:', PROBLEMS or 'NONE')
spots, k = [], 0
while k < len(lim):
    if lim[k] < -1:
        j = k
        while j < len(lim) and lim[j] < -0.2: j += 1
        spots.append((lim[k:j].min(), k / SR, (j - k) / SR * 1000)); k = j
    else: k += 1
print(f'limiter spots >1 dB: {len(spots)}; worst:', [f'{s[0]:.1f}dB@{s[1]:.2f}s' for s in sorted(spots)[:6]])
with open(OUT + '/cue_sheet_v4.txt', 'w') as f:
    f.write('time_s\tstem\tsource\tmixkit_title\tpeak_dBFS_pre_bus\talign\tpan\twhat_on_screen\n')
    for c in sorted(CUES, key=lambda c: c[0]):
        f.write(f'{c[0]:6.2f}\t{c[1]}\t{c[2]}\t{c[3]}\t{c[4]:.1f}\t{c[5]}\t{"" if c[6] is None else c[6]}\t{c[7]}\n')
