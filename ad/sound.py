"""Synthesised sound design for PULSE (numpy only, nothing sampled, no copyrighted music).
  python3 sound.py  ->  ad/out/audio/pulse_mix.wav (48 kHz stereo), then normalise to -14 LUFS with ffmpeg loudnorm.
Everything is timed from animate.py: the sub heartbeat follows BEATS (the same list that drives pulse(frame)),
a haptic thud on each trigger press, a whoosh per camera move, risers before the colour wave and into shot 7.
"""
import os, sys, math, wave
import numpy as np
from scipy import signal
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import animate as an

SR = 48000; N = int(SR * an.NF / an.FPS)
rng = np.random.default_rng(11)
L = np.zeros(N + SR); R = np.zeros(N + SR)


def put(x, frame, gain=1.0, pan=0.0):
    i = int(frame / an.FPS * SR); n = min(len(x), len(L) - i)
    if n <= 0: return
    L[i:i + n] += x[:n] * gain * math.sqrt(0.5 * (1 - pan)); R[i:i + n] += x[:n] * gain * math.sqrt(0.5 * (1 + pan))


def t_(dur): return np.arange(int(dur * SR)) / SR
def sweep(f0, f1, dur, k=6.0):
    t = t_(dur); f = f1 + (f0 - f1) * np.exp(-k * t / dur); return np.sin(2 * np.pi * np.cumsum(f) / SR), t
def bp(x, lo, hi): return signal.sosfilt(signal.butter(2, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, hi): return signal.sosfilt(signal.butter(2, hi, 'lowpass', fs=SR, output='sos'), x)


def beat(amp=1.0):
    """lub-dub: sub sine drops + a soft body an octave up so it survives phone speakers."""
    out = np.zeros(int(0.9 * SR))
    for off, a, f0 in ((0.0, 1.0, 68.0), (0.30, 0.58, 58.0)):
        s, t = sweep(f0, f0 * 0.55, 0.42); env = np.exp(-t / 0.11) * (1 - np.exp(-t / 0.004))
        s2, _ = sweep(f0 * 2, f0 * 1.1, 0.42)
        x = (s + 0.28 * s2) * env + lp(rng.standard_normal(len(t)), 900) * np.exp(-t / 0.012) * 0.10
        i = int(off * SR); out[i:i + len(x)] += x * a
    return out * amp


def thud(amp=1.0):
    """haptic thud: a short motor buzz (120 Hz, clipped) on top of a 46 Hz thump."""
    t = t_(0.28); buzz = np.tanh(3 * np.sin(2 * np.pi * 120 * t)) * np.exp(-t / 0.045) * (1 - np.exp(-t / 0.003))
    s, _ = sweep(90, 42, 0.28); return (0.55 * lp(buzz, 700) + s * np.exp(-t / 0.08)) * amp


def click():
    t = t_(0.06); return (np.sin(2 * np.pi * 2100 * t) * np.exp(-t / 0.004) * 0.5 + np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.018))


def whoosh(dur, peak=0.5, f0=300, f1=2400, f2=500):
    """filtered noise: the band slides f0 -> f1 -> f2 while the level makes one bell curve (like the camera speed)."""
    n = int(dur * SR); t = np.arange(n) / n; x = rng.standard_normal(n); out = np.zeros(n)
    env = np.exp(-((t - peak) / 0.22) ** 2)
    fc = np.where(t < peak, f0 + (f1 - f0) * (t / peak) ** 2, f1 + (f2 - f1) * ((t - peak) / (1 - peak + 1e-9)))
    step = 1024                                                     # piecewise band-pass
    for i in range(0, n, step):
        c = float(fc[min(i + step // 2, n - 1)]); seg = x[max(0, i - step):min(n, i + 2 * step)]
        y = bp(seg, c * 0.6, min(c * 1.6, SR * 0.45)); o = i - max(0, i - step)
        out[i:i + step] = y[o:o + min(step, n - i)]
    return out * env


def riser(dur):
    n = int(dur * SR); t = np.arange(n) / n
    tone = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (2.2 * t ** 1.6)) / SR) + 0.6 * np.sin(2 * np.pi * np.cumsum(165 * 2 ** (2.2 * t ** 1.6)) / SR)
    return (0.35 * tone + whoosh(dur, 0.98, 400, 5000, 5000) * 1.6) * t ** 2.2


def boom(amp=1.0):
    t = t_(2.4); s, _ = sweep(80, 30, 2.4, k=3.0)
    return (s * np.exp(-t / 0.55) + lp(rng.standard_normal(len(t)), 220) * np.exp(-t / 0.25) * 0.5) * amp


# ---- ambient bed: low drone that swells with the story (not a melody)
t = np.arange(N) / SR
bed = sum(a * np.sin(2 * np.pi * f * t + p) * (1 + 0.3 * np.sin(2 * np.pi * lfo * t)) for f, a, p, lfo in
          ((55.0, 0.5, 0, 0.07), (82.4, 0.3, 1, 0.11), (110.0, 0.2, 2, 0.05), (164.8, 0.10, 0.5, 0.13), (220.0, 0.05, 1.7, 0.09)))
swell = np.interp(t, [0, 3, 8, 10, 15, 17, 21, 24, 26, 29.3, 30], [0.0, 0.5, 0.8, 0.55, 0.7, 0.8, 1.0, 1.2, 0.9, 0.6, 0.0])
air = bp(rng.standard_normal(N), 2500, 7000) * 0.012 * swell
put((bed * 0.10 + air) * swell, 0, 1.0, -0.15); put((np.roll(bed, 7000) * 0.10 + np.roll(air, 3111)) * swell, 0, 1.0, 0.15)

# ---- heartbeat on every beat of the master pulse
for b in an.BEATS:
    put(beat(an.BEAT_AMP.get(b, 1.0) ** 0.5), b, 0.9)
put(boom(1.0), 720, 0.9); put(boom(0.55), 240, 0.7); put(boom(0.5), 630, 0.6); put(boom(0.4), 480, 0.6)

# ---- haptics and buttons (same frames as animate.parts)
for f in (184, 540, 720): put(thud(), f, 0.8, 0.25 if f == 184 else 0.0)
for f in (330, 360, 390, 420): put(click(), f, 0.35, 0.3)

# ---- one whoosh per camera move, shaped like the move
put(whoosh(3.0, 0.45, 160, 900, 300), 0, 0.30)                       # /cam-pullback-open
for c in an.CUTS: put(whoosh(0.35, 0.3, 500, 3500, 900), c - 3, 0.5, 0.4 if c % 2 else -0.4)   # /cam-punch-cut
put(riser(2.0), 180, 0.55)                                           # riser before the colour wave
put(whoosh(1.6, 0.25, 600, 4200, 700), 240, 0.45)                    # colour wave black -> white
put(whoosh(3.0, 0.5, 250, 1400, 300), 300, 0.22, -0.3)               # /cam-arc-dolly
put(whoosh(2.0, 0.5, 300, 5200, 400), 450, 0.75)                     # /cam-whip-spin
put(whoosh(2.0, 0.5, 250, 1100, 300), 510, 0.20, 0.3)                # low-angle arc
put(riser(2.0), 570, 0.6); put(whoosh(2.0, 0.72, 300, 4600, 600), 570, 0.6)   # /cam-fly-through + riser into shot 7
put(whoosh(2.6, 0.12, 2200, 2600, 250), 630, 0.35)                   # /cam-tilt-orbit settling
put(whoosh(1.6, 0.5, 900, 6500, 1500), 780, 0.35)                    # /cam-glow-morph shimmer
tt = t_(2.5); put(np.sin(2 * np.pi * 880 * tt) * np.exp(-tt / 0.6) * 0.05 + np.sin(2 * np.pi * 1318.5 * tt) * np.exp(-tt / 0.5) * 0.03, 846, 1.0)   # end-card tone

# ---- space: short synthetic reverb, then master
ir = rng.standard_normal(int(0.9 * SR)) * np.exp(-np.arange(int(0.9 * SR)) / (0.22 * SR)); ir = lp(ir, 4000); ir /= np.abs(ir).sum() ** 0.5 * 6
mix = np.stack([L[:N] + 0.5 * signal.fftconvolve(L, ir)[:N], R[:N] + 0.5 * signal.fftconvolve(R, np.roll(ir, 331))[:N]], 1)
fade = np.ones(N); k = int(0.9 * SR); fade[-k:] = np.linspace(1, 0, k) ** 1.5; fade[:480] = np.linspace(0, 1, 480)
mix = np.tanh(mix * 1.1 / np.abs(mix).max() * 1.4) / 1.4 * fade[:, None]
out = os.path.join(HERE, 'out', 'audio'); os.makedirs(out, exist_ok=True); path = os.path.join(out, 'pulse_mix_raw.wav')
with wave.open(path, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767 * 0.9).astype('<i2').tobytes())
print('wrote', path, '%.2f s' % (N / SR))
