"""Fallback: synthesise a basic effects track from sound_events.json (numpy only, no samples, no music).

The delivered track is built by make_sfx_mixkit.py from Mixkit samples; use this one when they cannot be fetched.

Every sound is generated from noise and sine partials, so there is nothing downloaded and nothing licensed.
Output: output/sfx.wav (48 kHz stereo, 38.0 s).   Usage: python3 scripts/make_sfx.py
"""
import os, json, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
SR, FPS, TOTAL = 48000, 24, 912
N = int(SR * TOTAL / FPS)
rs = np.random.RandomState(42)
mix = np.zeros((N, 2), np.float64)


def t_of(frame):
    return (frame - 1) / FPS


def env(n, a=0.002, d=0.2, curve=4.0):
    t = np.arange(n) / SR
    e = np.exp(-curve * t / max(d, 1e-4))
    na = max(1, int(a * SR))
    e[:na] *= np.linspace(0, 1, na)
    return e


def onepole(x, fc, hp=False):
    """cheap one-pole filter (vectorised with lfilter-like recursion via cumulative trick is unstable -> loop in blocks)"""
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x); z = 0.0
    for i in range(len(x)):
        z = (1 - a) * x[i] + a * z
        y[i] = z
    return x - y if hp else y


def fft_band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 6) * 1 / (1 + (f / hi) ** 6)
    return np.fft.irfft(X * m, len(x))


def noise(n):
    return rs.normal(0, 1, n)


def put(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N or i < 0:
        return
    sig = sig[:N - i]
    l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    mix[i:i + len(sig), 0] += sig * gain * l
    mix[i:i + len(sig), 1] += sig * gain * r


# ------------------------------------------------------------------ voices
def tink(pitch=1.0):
    """grape on aluminium lid: short inharmonic ring + dull body"""
    n = int(0.45 * SR); t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * pitch * t) * np.exp(-t * d)
            for f, a, d in ((1850, 1.0, 22), (2930, 0.6, 30), (4310, 0.4, 42), (6120, 0.25, 60), (420, 0.5, 40)))
    s += fft_band(noise(n), 2000, 9000) * env(n, 0.0005, 0.02) * 0.6
    return s * 0.35


def thud(strength=1.0):
    """grape on wet stone: soft low knock + tiny wet click"""
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = 150 * np.exp(-t * 18) + 70
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 32)
    s += fft_band(noise(n), 900, 5000) * env(n, 0.0005, 0.012) * 0.35
    return s * 0.5 * min(1.0, 0.25 + 0.3 * strength)


def plip():
    """drop into still water: rising sine blip + soft splash noise"""
    n = int(0.28 * SR); t = np.arange(n) / SR
    f0 = rs.uniform(520, 820)
    f = f0 * (1 + 2.4 * t / 0.12 * (t < 0.12)) + (t >= 0.12) * f0 * 2.4
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 26) * (t > 0.012)
    s += fft_band(noise(n), 1500, 7000) * env(n, 0.001, 0.05) * 0.25
    return s * 0.30


def whoosh(dur=0.6, lo=250, hi=3500, rise=True, gain=0.5):
    n = int(dur * SR); x = noise(n)
    k = 16; seg = n // k; out = np.zeros(n); w = np.hanning(seg * 2)
    for i in range(k - 1):                      # swept band-pass, overlap-add
        u = (i + 0.5) / k
        if not rise:
            u = 1 - u
        fc = lo * (hi / lo) ** u
        chunk = fft_band(x[i * seg:i * seg + 2 * seg], fc * 0.7, fc * 1.4) * w
        out[i * seg:i * seg + 2 * seg] += chunk
    e = np.sin(np.pi * np.arange(n) / n) ** 1.5
    return out * e * gain


def whirr(dur, f0=90, f1=520):
    """ring spin: rising motor-like tone with flutter"""
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    f = f0 * (f1 / f0) ** (u ** 1.6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = (np.sin(ph) + 0.5 * np.sin(2 * ph + 0.3) + 0.25 * np.sin(3 * ph)) * (0.6 + 0.4 * np.sin(2 * np.pi * 22 * u * t))
    s += fft_band(noise(n), 800, 4000) * 0.25
    return s * (0.15 + 0.85 * u ** 2) * 0.16


def snap():
    n = int(0.3 * SR); t = np.arange(n) / SR
    s = fft_band(noise(n), 1200, 12000) * env(n, 0.0003, 0.015) * 1.4
    s += np.sin(2 * np.pi * (95 * np.exp(-t * 12) + 45) * t) * np.exp(-t * 14) * 0.9
    s += sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 30) * 0.2 for f in (2100, 3350, 5200))
    return s * 0.55


def fizz(dur=1.6, gain=0.4, decay=2.2, lo=3500, hi=14000, crackle=220):
    n = int(dur * SR); t = np.arange(n) / SR
    s = fft_band(noise(n), lo, hi) * np.exp(-t * decay / dur * 2.0)
    # bubble crackle: sparse random clicks
    c = np.zeros(n)
    idx = rs.randint(0, n, int(crackle * dur))
    c[idx] = rs.uniform(0.3, 1.0, len(idx)) * np.exp(-t[idx] * decay / dur)
    s += fft_band(c, 2500, 12000) * 6.0
    e = np.ones(n); na = int(0.004 * SR); e[:na] = np.linspace(0, 1, na)
    return s * e * gain


def crack():
    n = int(0.5 * SR); t = np.arange(n) / SR
    s = fft_band(noise(n), 900, 14000) * env(n, 0.0002, 0.012) * 2.2          # metal crack
    s += np.sin(2 * np.pi * (240 * np.exp(-t * 30) + 110) * t) * np.exp(-t * 26) * 0.9
    s += sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 45) * 0.25 for f in (1650, 2720, 4400))
    s += fft_band(noise(n), 5000, 15000) * (np.exp(-t * 9)) * 0.5 * (t > 0.01)   # psst
    return s * 0.6


def creak():
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 380 + 260 * t / 0.35 + 30 * np.sin(2 * np.pi * 37 * t)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3
    return fft_band(s, 600, 5000) * np.sin(np.pi * t / 0.35) ** 2 * 0.22


def splash(dur=2.2):
    """liquid crown, pitched down (slow motion): low rumble + slow wash"""
    n = int(dur * SR); t = np.arange(n) / SR
    s = fft_band(noise(n), 120, 1400) * np.exp(-t * 1.6) * (1 - np.exp(-t * 30))
    s += fft_band(noise(n), 40, 160) * np.exp(-t * 2.5) * 2.0
    return s * 0.55


def bubble_bed(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = fft_band(noise(n), 60, 420) * 0.9                                     # muffled water
    for _ in range(int(dur * 16)):                                            # bubble blips
        d = rs.uniform(0.04, 0.11); m = int(d * SR); tt = np.arange(m) / SR
        f0 = rs.uniform(260, 900)
        b = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.5 * tt / d)) / SR) * np.sin(np.pi * tt / d) ** 2
        i = rs.randint(0, n - m); s[i:i + m] += b * rs.uniform(0.15, 0.6)
    e = np.minimum(1, t / 0.25) * np.minimum(1, (dur - t) / 0.3)
    return fft_band(s, 50, 1800) * e * 0.22


def room_tone(dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = fft_band(noise(n), 90, 900) * 0.5 + fft_band(noise(n), 2500, 7000) * 0.08
    lap = 0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t + 1.0) * np.sin(2 * np.pi * 0.07 * t)
    return s * lap * 0.030


def pad(dur):
    """airy float bed: two slow detuned fifths through a soft swell (a texture, not a tune)"""
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t + p) * (0.6 + 0.4 * np.sin(2 * np.pi * r * t + p))
            for f, p, r in ((110.0, 0, 0.11), (110.7, 1, 0.07), (164.8, 2, 0.13), (165.6, 3, 0.09), (329.6, 4, 0.05)))
    s += fft_band(noise(n), 3000, 9000) * 0.6
    e = np.minimum(1, t / 1.5) * np.minimum(1, (dur - t) / 1.2)
    return s * e * 0.035


def low_boom():
    n = int(0.9 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (70 * np.exp(-t * 5) + 38) * t) * np.exp(-t * 5.5)
    s += fft_band(noise(n), 200, 2500) * env(n, 0.001, 0.03) * 0.5
    return s * 0.75


def tick():
    n = int(0.05 * SR)
    return fft_band(noise(n), 3000, 12000) * env(n, 0.0003, 0.006) * 0.3


def shimmer(dur=0.9, f=1320):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (3 + k)) / k for k in (1, 1.5, 2.01, 3.0))
    return s * np.minimum(1, t / 0.06) * 0.05


# ------------------------------------------------------------------ score the events
ev = json.load(open(P('sound_events.json')))['events']
# beds
put(room_tone(27.0), 0.0); put(room_tone(6.4), t_of(745))
last_stone = -99
for d in ev:
    f, cue, note, t = d['frame'], d['cue'], d['note'], t_of(d['frame'])
    pan = rs.uniform(-0.5, 0.5)
    if cue == 'grape_hit_lid':
        put(tink(), t, 1.0)
    elif cue == 'grape_hit_stone':
        st = float(note.split()[-1]) if note.split()[-1].replace('.', '').isdigit() else 1.0
        if f - last_stone >= 1:                       # avoid stacking identical hits on one frame
            put(thud(st), t, 1.0, pan); last_stone = f
    elif cue == 'water_plip':
        put(plip(), t, 1.0, pan)
    elif cue == 'lift_whoosh':
        put(whoosh(0.7, 180, 2400, True, 0.45), t - 0.1)
    elif cue == 'ring_split':
        put(whoosh(0.35, 400, 4000, True, 0.4), t - 0.05); put(tick(), t, 1.2)
    elif cue == 'ring_whirr':
        put(whirr(t_of(237) - t), t)
    elif cue == 'snap_hit':
        put(snap(), t, 1.0)
    elif cue == 'fizz_puff':
        put(fizz(0.7, 0.30, 3.0), t)
    elif cue == 'droplets_fling':
        for k in range(14):
            put(tick(), t + rs.uniform(0.0, 0.5), rs.uniform(0.2, 0.7), rs.uniform(-0.9, 0.9))
    elif cue == 'droplet_tick':
        put(tick(), t, 0.5)
    elif cue == 'float_bed':
        put(pad(t_of(529) - t), t)
    elif cue == 'tab_lift':
        put(creak(), t)
    elif cue == 'tab_crack':
        put(crack(), t, 1.0)
    elif cue == 'fizz':
        put(fizz(4.2, 0.34, 2.0, lo=2200, hi=11000, crackle=160), t)
    elif cue == 'splash':
        put(splash(3.6), t)
    elif cue == 'cut_wide':
        put(whoosh(1.1, 80, 900, False, 0.5), t - 0.15)
    elif cue == 'underwater_bed':
        put(bubble_bed(t_of(745) - t), t)
    elif cue == 'match_cut':
        put(low_boom(), t, 0.8)
    elif cue == 'landing_thud':
        put(low_boom(), t, 0.9); put(thud(3.0), t, 1.4)
    elif cue == 'water_ripple':
        put(whoosh(1.2, 300, 1800, False, 0.14), t)
    elif cue == 'grape_bunch_land':
        for k in range(5):
            put(thud(2.0), t + k * 0.018, 0.8, pan)
    elif cue in ('lemon_land', 'flower_land'):
        put(thud(0.6), t, 0.7, pan); put(tick(), t, 0.4, pan)
    elif cue == 'super_in':
        put(whoosh(0.28, 900, 5000, True, 0.16), t - 0.02, pan=0.3)
    elif cue == 'endline_in':
        put(shimmer(), t)
    elif cue in ('cut', 'inner_cut') and f > 1:
        put(tick(), t, 0.35)

# master: fade the last 12 frames with the picture, soft limiter, normalise to -3 dBFS peak
fo = int(12 / FPS * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
mix[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]
mix = np.tanh(mix * 1.4) / 1.4
mix *= 0.708 / max(1e-9, np.abs(mix).max())
os.makedirs(P('output'), exist_ok=True)
with wave.open(P('output', 'sfx.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote output/sfx.wav  %.3f s, peak %.2f, %d events' % (N / SR, np.abs(mix).max(), len(ev)))
