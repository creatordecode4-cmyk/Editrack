"""Build the effects track from Mixkit sound effects, placed by sound_events.json (no music).

Needs the samples in work/mixkit/ (run scripts/fetch_mixkit.py first) and ffmpeg for decoding.
Every sample is trimmed to its attack, filtered / pitched for its job and mixed at the frame of its cue.
Output: output/sfx.wav (48 kHz stereo, 38.0 s).   Usage: python3 scripts/make_sfx_mixkit.py
"""
import os, json, wave, subprocess
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
SR, FPS, TOTAL = 48000, 24, 912
N = int(SR * TOTAL / FPS)
rs = np.random.RandomState(7)
mix = np.zeros((N, 2), np.float64)
_cache = {}


def t_of(frame):
    return (frame - 1) / FPS


def load(i):
    """Decode a Mixkit file to 48 kHz stereo float (cached)."""
    if i not in _cache:
        p = P('work', 'mixkit', '%d.wav' % i)
        if not os.path.exists(p):
            raise SystemExit('missing %s - run: python3 scripts/fetch_mixkit.py' % p)
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                           capture_output=True, check=True)
        _cache[i] = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)
    return _cache[i].copy()


def envelope(x, win=0.005):
    m = np.abs(x).max(1) if x.ndim == 2 else np.abs(x)
    w = max(1, int(win * SR))
    return np.sqrt(np.convolve(m ** 2, np.ones(w) / w, 'same'))


def onset(x, frac=0.12):
    e = envelope(x)
    return int(np.argmax(e > frac * e.max()))


def peak_t(x):
    return int(np.argmax(envelope(x, 0.02)))


def fade(x, a=0.003, r=0.03):
    x = x.copy(); na, nr = min(len(x), int(a * SR)), min(len(x), int(r * SR))
    if na: x[:na] *= np.linspace(0, 1, na)[:, None]
    if nr: x[-nr:] *= np.linspace(1, 0, nr)[:, None] ** 2
    return x


def cut(x, start, dur, a=0.003, r=0.03):
    s = max(0, int(start * SR))
    return fade(x[s:s + int(dur * SR)], a, r)


def from_onset(i, dur, pre=0.004, r=0.05, frac=0.12):
    x = load(i); o = max(0, onset(x, frac) - int(pre * SR))
    return fade(x[o:o + int(dur * SR)], 0.002, r)


def strike(x, dur, pre=0.012, r=0.05):
    """Cut an impact so its loudest sample sits `pre` seconds in: hits land on their frame, not after it."""
    k = int(np.abs(x).max(1).argmax()); s = max(0, k - int(pre * SR))
    return fade(x[s:s + int(dur * SR)], 0.002, r)


def norm(x, peak=1.0):
    return x * (peak / max(1e-9, np.abs(x).max()))


def band(x, lo=None, hi=None, slope=0.35):
    """Zero-phase FFT filter with soft edges (lo = high-pass corner, hi = low-pass corner, Hz)."""
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR); g = np.ones_like(f)
    if lo: g *= 1 / (1 + (lo / np.maximum(f, 1e-6)) ** (2 / slope))
    if hi: g *= 1 / (1 + (f / hi) ** (2 / slope))
    return np.fft.irfft(X * g[:, None], n=len(x), axis=0)


def pitch(x, ratio):
    """Resample: ratio < 1 = lower and longer (tape slow-down), ratio > 1 = higher and shorter."""
    n = max(2, int(len(x) / ratio)); src = np.linspace(0, len(x) - 1, n)
    return np.stack([np.interp(src, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)


def put(sig, t, gain=1.0, pan=0.0):
    i0 = int(round(t * SR))
    if i0 < 0:
        sig = sig[-i0:]; i0 = 0
    n = min(len(sig), N - i0)
    if n <= 0:
        return
    l, r = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414
    mix[i0:i0 + n, 0] += sig[:n, 0] * gain * l
    mix[i0:i0 + n, 1] += sig[:n, 1] * gain * r


def loop_to(x, dur, xf=1.0):
    """Repeat a bed with crossfades until it is `dur` seconds long."""
    n = int(dur * SR); k = int(xf * SR); out = x.copy()
    while len(out) < n:
        a = out[-k:] * np.linspace(1, 0, k)[:, None] + x[:k] * np.linspace(0, 1, k)[:, None]
        out = np.concatenate([out[:-k], a, x[k:]])
    return out[:n]


# ------------------------------------------------------------------ prepared voices
TINK = norm(band(strike(load(2183), 0.45, r=0.2), lo=900))
PUNCH = load(2151)
THUD = norm(band(strike(PUNCH, 0.16, r=0.09), hi=650))          # soft fruit on stone
PLIP = norm(strike(load(1317), 0.30, pre=0.02, r=0.12))
CAVE = norm(band(from_onset(3179, 1.2, r=0.6), lo=500))
_d = load(1879); _e = envelope(_d, 0.004); _thr = 0.25 * _e.max(); DRIPS = []
_i = 0
while _i < len(_e) - int(0.2 * SR):                                                       # slice the single drips
    if _e[_i] > _thr:
        s = max(0, _i - int(0.004 * SR)); DRIPS.append(norm(fade(_d[s:s + int(0.16 * SR)], 0.002, 0.08))); _i += int(0.22 * SR)
    else:
        _i += 48
if not DRIPS:
    DRIPS = [PLIP]
LIFT = norm(from_onset(1461, 1.1, pre=0.03, r=0.5))
SPLIT = norm(from_onset(168, 0.7, pre=0.03, r=0.25))
SWIRL = load(1493)
LOCK = norm(strike(load(2856), 0.5, r=0.25))
STEAM = norm(band(from_onset(1458, 1.2, pre=0.02, r=0.5), lo=1800))
SLIDE = norm(band(from_onset(3115, 0.45, pre=0.02, r=0.2), lo=700))
CUTW = norm(band(from_onset(1464, 0.5, pre=0.01, r=0.3), hi=5000))
AIR = load(167)
SQUEEZE = norm(from_onset(1796, 0.24, r=0.06))
CANOPEN = norm(from_onset(116, 0.9, r=0.4))
POPCL = norm(from_onset(2364, 0.12, r=0.06))
FOAM = load(3181); SODA = load(2833)
SPLASH = load(1311)
PLUNGE = load(1304)
UWN = load(1209); TANK = load(3017); DEEP = load(1321)
DROP_IN = load(1489)
DRUM = load(563)
RIPPLE = norm(band(from_onset(1198, 1.4, pre=0.02, r=0.8), hi=3500))
SPARK = norm(pitch(from_onset(871, 1.2, pre=0.05, r=0.6), 0.8))

# ------------------------------------------------------------------ beds
ev = json.load(open(P('sound_events.json')))['events']
amb = norm(load(2460)[int(1.0 * SR):])
bed = loop_to(amb, TOTAL / FPS, 1.5)
g = np.full(N, 0.085)                                         # dusk ambience level
def duck(f0, f1, level, ramp=0.25):
    a, b, k = int(t_of(f0) * SR), int(t_of(f1) * SR), int(ramp * SR)
    cur = g[a:b].copy(); g[a:b] = level
    g[max(0, a - k):a] = np.linspace(g[max(0, a - k)], level, a - max(0, a - k))
    g[b:b + k] = np.linspace(level, g[min(N - 1, b + k)], len(g[b:b + k]))
duck(265, 385, 0.03)                                          # macro label: closer, quieter air
duck(649, 745, 0.0, 0.05)                                     # bubble world: no outside air
mix += bed * g[:, None]

# ------------------------------------------------------------------ score the events
last_stone = -99
for d in ev:
    f, cue, note, t = d['frame'], d['cue'], d['note'], t_of(d['frame'])
    pan = rs.uniform(-0.5, 0.5)
    if cue == 'grape_hit_lid':
        put(TINK, t - 0.012, 0.55); put(pitch(THUD, 1.5), t - 0.008, 0.18)
    elif cue == 'grape_hit_stone':
        w = note.split()[-1]
        st = float(w) if w.replace('.', '').isdigit() else 1.0
        if f != last_stone:                                   # one hit per frame is enough
            put(pitch(THUD, rs.uniform(0.85, 1.25)), t, 0.07 + 0.05 * min(st, 3.3), pan); last_stone = f
    elif cue == 'water_plip':
        put(pitch(PLIP, rs.uniform(0.9, 1.3)), t, 0.34, pan); put(CAVE, t, 0.16, pan)
    elif cue == 'lift_whoosh':
        put(LIFT, t - 0.12, 0.34)
    elif cue == 'ring_split':
        put(SPLIT, t - 0.10, 0.30)
    elif cue == 'ring_whirr':
        sw = norm(SWIRL); pk = peak_t(sw) / SR                # the swirl peaks where the rings snap shut
        put(fade(sw, 0.2, 0.3), t_of(237) - pk, 0.42)
    elif cue == 'snap_hit':
        put(LOCK, t - 0.012, 0.60); put(pitch(THUD, 0.8), t, 0.25)
    elif cue == 'fizz_puff':
        put(cut(STEAM, 0, 0.7, r=0.4), t, 0.22)
    elif cue == 'droplets_fling':
        for k in range(12):
            put(pitch(DRIPS[rs.randint(len(DRIPS))], rs.uniform(0.9, 1.6)), t + rs.uniform(0.0, 0.55),
                rs.uniform(0.05, 0.16), rs.uniform(-0.9, 0.9))
    elif cue == 'droplet_tick':
        put(DRIPS[0], t, 0.16, 0.15)
    elif cue == 'float_bed':
        air = norm(band(pitch(AIR, 0.7), hi=2500))            # slow, soft air under the orbit
        put(fade(air, 0.4, 2.5), t, 0.16)
    elif cue == 'tab_lift':
        put(SQUEEZE, t + 0.05, 0.30); put(pitch(SQUEEZE, 0.8), t + 0.28, 0.22)
    elif cue == 'tab_crack':
        put(CANOPEN, t, 0.95); put(POPCL, t, 0.45)
        st = norm(band(load(1458), lo=1800)); k = peak_t(st)          # psst: start just before the hiss peaks
        put(fade(st[max(0, k - int(0.06 * SR)):k + int(0.9 * SR)], 0.01, 0.6), t + 0.01, 0.42)
    elif cue == 'fizz':
        body = norm(band(cut(SODA, 0.85, 3.2, 0.04, 2.2), lo=2500))
        tail = norm(band(cut(FOAM, 2.0, 4.6, 0.3, 3.5), lo=2500))
        put(body, t + 0.03, 0.32); put(tail, t + 0.4, 0.22)
    elif cue == 'splash':
        sp = norm(pitch(SPLASH, 0.55))                        # slowed down with the picture
        o = onset(sp); put(fade(sp[max(0, o - 200):], 0.004, 1.2), t, 0.55)
        put(norm(band(pitch(SPLASH, 0.8), lo=1500)), t + 0.25, 0.16, 0.3)
    elif cue == 'cut_wide':
        slow = norm(band(pitch(AIR, 0.6), hi=1800))
        put(fade(slow[:int(3.0 * SR)], 0.05, 2.0), t - 0.2, 0.34)
    elif cue == 'match_cut':
        pl = norm(band(PLUNGE, hi=1600)); o = onset(pl)
        put(fade(pl[max(0, o - 200):], 0.004, 1.0), t - 0.02, 0.55)
    elif cue == 'underwater_bed':
        dur = t_of(745) - t
        put(fade(loop_to(norm(band(UWN, hi=900)), dur, 0.5), 0.15, 0.25), t, 0.14)
        put(fade(norm(band(TANK, hi=2200))[:int(dur * SR)], 0.3, 0.6), t + 0.2, 0.12, -0.2)
        put(fade(norm(band(DEEP, hi=2500))[:int(2.5 * SR)], 0.01, 1.5), t + 0.05, 0.14, 0.25)
    elif cue == 'landing_thud':
        di = norm(band(DROP_IN, hi=4000)); pk = peak_t(di) / SR
        put(fade(di[:int((pk + 0.12) * SR)], 0.1, 0.10), t - pk, 0.30)            # air before the hit
        put(pitch(norm(band(strike(PUNCH, 0.3, r=0.2), hi=900)), 0.6), t - 0.02, 0.60)
        dr = band(DRUM, hi=110); o = onset(dr)
        put(fade(norm(dr[max(0, o - 100):o + int(1.2 * SR)]), 0.003, 0.9), t, 0.40)
        put(TINK, t + 0.005, 0.10)
    elif cue == 'water_ripple':
        put(RIPPLE, t + 0.03, 0.14)
    elif cue == 'grape_bunch_land':
        for k in range(5):
            put(pitch(THUD, rs.uniform(0.8, 1.1)), t + k * 0.02, 0.22, pan)
    elif cue in ('lemon_land', 'flower_land'):
        put(pitch(THUD, 1.3), t, 0.16, pan); put(PLIP, t, 0.10, pan)
    elif cue == 'super_in':
        put(SLIDE, t - 0.02, 0.13, 0.25)
    elif cue == 'endline_in':
        put(SPARK, t, 0.13)
    elif cue == 'cut' and f > 1 and d['shot'] in (3, 4, 5, 6):
        put(CUTW, t - 0.03, 0.14)

# master: fade the last 12 frames with the picture, soft limiter, normalise to -3 dBFS peak
fo = int(12 / FPS * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix[:int(0.05 * SR)] *= np.linspace(0, 1, int(0.05 * SR))[:, None]
mix = np.tanh(mix * 1.3) / 1.3
mix *= 0.708 / max(1e-9, np.abs(mix).max())
os.makedirs(P('output'), exist_ok=True)
with wave.open(P('output', 'sfx.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
rms = 20 * np.log10(np.sqrt((mix ** 2).mean()) + 1e-12)
print('wrote output/sfx.wav  %.3f s, peak %.2f, rms %.1f dBFS, %d events, %d drip slices' %
      (N / SR, np.abs(mix).max(), rms, len(ev), len(DRIPS)))
