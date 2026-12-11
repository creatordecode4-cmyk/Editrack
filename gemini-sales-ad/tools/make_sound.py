"""Synthesised sound bed for GeminiSalesAd30s (no samples, no copyrighted audio).
Cue times come straight from the Remotion timeline (frames / 30).
Writes public/audio/gemini_ad_mix.wav (48 kHz stereo) and public/audio/cue_sheet.txt
"""
import math
import sys
import wave

import numpy as np

SR = 48000
DUR = 30.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
ROOT = sys.argv[1]


def fr(frame):
    return frame / 30.0


def svf_band(x, fc, q=0.9):
    """Chamberlin state-variable band-pass with per-sample cutoff (array or scalar)."""
    fc = np.broadcast_to(np.asarray(fc, dtype=float), x.shape)
    low = band = 0.0
    out = np.empty_like(x)
    damp = 1.0 / q
    for i in range(len(x)):
        f = 2 * math.sin(math.pi * min(fc[i], SR / 6) / SR)
        high = x[i] - low - damp * band
        band += f * high
        low += f * band
        out[i] = band
    return out


def svf_low(x, fc, q=0.7):
    fc = np.broadcast_to(np.asarray(fc, dtype=float), x.shape)
    low = band = 0.0
    out = np.empty_like(x)
    damp = 1.0 / q
    for i in range(len(x)):
        f = 2 * math.sin(math.pi * min(fc[i], SR / 6) / SR)
        high = x[i] - low - damp * band
        band += f * high
        low += f * band
        out[i] = low
    return out


def env_bell(n, peak_frac, attack_pow=2.0, release_pow=2.5):
    t = np.linspace(0, 1, n)
    e = np.where(t < peak_frac, (t / peak_frac) ** attack_pow, ((1 - t) / (1 - peak_frac)) ** release_pow)
    return e


def place(bus, sig, t_start, gain_db, pan=0.0):
    """pan: -1 left .. +1 right (array or scalar); equal-power, mid-friendly."""
    i0 = int(t_start * SR)
    if i0 < 0:
        sig = sig[-i0:]
        if np.ndim(pan):
            pan = pan[-i0:]
        i0 = 0
    n = min(len(sig), N - i0)
    g = 10 ** (gain_db / 20)
    p = np.broadcast_to(np.asarray(pan, dtype=float), sig.shape)[:n]
    l = np.cos((p + 1) * math.pi / 4)
    r = np.sin((p + 1) * math.pi / 4)
    bus[0, i0:i0 + n] += sig[:n] * g * l * math.sqrt(2)
    bus[1, i0:i0 + n] += sig[:n] * g * r * math.sqrt(2)


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


# ------------------------------------------------------------------ sounds
def whoosh_deep(d=0.75, peak=0.6):
    n = int(SR * d)
    x = rng.standard_normal(n)
    t = np.linspace(0, 1, n)
    fc = 220 + 1500 * np.sin(np.pi * np.clip(t / peak, 0, 1) / 2) ** 2 * (1 - 0.6 * np.clip((t - peak) / (1 - peak), 0, 1))
    y = svf_low(x, fc, 0.8)
    sub = np.sin(2 * np.pi * np.cumsum(70 - 25 * t) / SR) * 0.35
    return norm((y + sub) * env_bell(n, peak, 2.2, 1.8))


def reverse_swell(d=0.9):
    n = int(SR * d)
    x = rng.standard_normal(n)
    t = np.linspace(0, 1, n)
    y = svf_band(x, 400 + 5200 * t ** 2, 1.4)
    shimmer = svf_band(rng.standard_normal(n), 8500, 3.0) * (0.5 + 0.5 * np.sin(2 * np.pi * 28 * t)) * 0.35
    e = t ** 3
    e[-int(0.04 * SR):] *= np.linspace(1, 0, int(0.04 * SR))
    return norm((y + shimmer) * e)


def air_swish(d=0.38, peak=0.45):
    n = int(SR * d)
    x = rng.standard_normal(n)
    t = np.linspace(0, 1, n)
    y = svf_band(x, 1800 + 2600 * np.sin(np.pi * t), 1.1)
    return norm(y * env_bell(n, peak, 1.6, 2.2))


def flutter_sweep(d=0.7, peak=0.55):
    n = int(SR * d)
    x = rng.standard_normal(n)
    t = np.linspace(0, 1, n)
    y = svf_band(x, 500 + 3800 * t ** 1.5, 2.2)
    flutter = 0.75 + 0.25 * np.sin(2 * np.pi * (9 + 14 * t) * t * d)
    return norm(y * flutter * env_bell(n, peak, 1.8, 2.0))


def doppler_by(d=0.8, peak=0.5):
    n = int(SR * d)
    x = rng.standard_normal(n)
    t = np.linspace(0, 1, n)
    fc = 2600 - 1500 * t  # pitch falls as it passes
    y = svf_band(x, fc, 1.3) + 0.4 * svf_low(rng.standard_normal(n), 500, 0.7)
    return norm(y * env_bell(n, peak, 2.0, 2.0))


def click():
    n = int(SR * 0.12)
    t = np.arange(n) / SR
    tick = rng.standard_normal(n) * np.exp(-t / 0.0012)
    tick = tick - svf_low(tick, 1500)  # keep it crisp
    body = np.sin(2 * np.pi * 210 * t) * np.exp(-t / 0.018) * 0.55
    rel = np.zeros(n)
    i = int(0.065 * SR)
    rel[i:] = (rng.standard_normal(n - i) * np.exp(-(t[i:] - t[i]) / 0.0008)) * 0.35
    return norm(np.tanh(1.6 * (tick + body + rel)))


def thud(d=0.45, f0=105, f1=42):
    n = int(SR * d)
    t = np.arange(n) / SR
    fsweep = f1 + (f0 - f1) * np.exp(-t / 0.06)
    s = np.sin(2 * np.pi * np.cumsum(fsweep) / SR) * np.exp(-t / 0.12)
    trans = svf_low(rng.standard_normal(n), 900) * np.exp(-t / 0.012) * 0.5
    return norm(np.tanh(1.3 * (s + trans)))


def shimmer(d=1.2):
    n = int(SR * d)
    t = np.linspace(0, 1, n)
    y = svf_band(rng.standard_normal(n), 7200, 2.5) + 0.5 * svf_band(rng.standard_normal(n), 4300, 3.0)
    return norm(y * env_bell(n, 0.35, 1.5, 2.5))


def pad():
    t = np.arange(N) / SR
    notes = [130.81, 196.0, 293.66, 329.63, 392.0]  # C3 G3 D4 E4 G4 (Cadd9) - calm, open
    sig = np.zeros(N)
    for k, f in enumerate(notes):
        for det in (-0.12, 0.12):
            ph = rng.uniform(0, 2 * np.pi)
            sig += np.sin(2 * np.pi * f * (1 + det / 100) * t + ph) * (0.5 if k else 0.8)
            sig += 0.12 * np.sin(2 * np.pi * 2 * f * (1 + det / 100) * t + ph)
    lfo = 0.8 + 0.2 * np.sin(2 * np.pi * 0.09 * t)
    fade_in = np.clip(t / 2.0, 0, 1) ** 2
    ring = np.clip((DUR - t) / 2.2, 0, 1) ** 1.5  # ring-out over the end hold, no hard cut
    air = svf_band(rng.standard_normal(N), 2400, 0.6) * 0.18
    return norm(sig * lfo + air) * fade_in * ring


# ------------------------------------------------------------------ cue sheet (frames from the timeline)
CUES = [
    # (label, start_seconds, sound, gain_db, pan)
    ("hook shimmer (sparkle grows)", fr(1), shimmer(), -30, 0.0),
    ("sparks converge - air swish (peak f12)", max(fr(12) - 0.17, 0.0), air_swish(), -27, 0.0),
    ("badge pop Email (f118)", fr(118), click(), -31, -0.4),
    ("badge pop Reports (f128)", fr(128), click(), -31, 0.0),
    ("badge pop Slides (f138)", fr(138), click(), -31, 0.4),
    ("PUSH INTO UI WINDOW - deep swoosh (peak f86)", fr(86) - 0.45, whoosh_deep(), -19, 0.0),
    ("STAR-MATTE REVEAL - reverse swell (peak f246)", fr(246) - 0.9, reverse_swell(), -20, 0.0),
    ("sparkle flatten - low thud (f292)", fr(292) - 0.005, thud(), -21, 0.0),
    ("TILT-ORBIT - air swish (peak f390)", fr(390) - 0.17, air_swish(), -22, None),
    ("cursor press - click (f537)", fr(537) - 0.002, click(), -20, 0.35),
    ("Analyzing glow pill - soft shimmer (f541-556)", fr(541), shimmer(0.7), -29, 0.0),
    ("GLOW PILL MORPH - flutter sweep (peak f660)", fr(660) - 0.385, flutter_sweep(), -23, -0.2),
    ("MOTION-BLUR CAROUSEL PAN - doppler fly-by (peak f777)", fr(777) - 0.4, doppler_by(), -20, None),
    ("CTA light ring draws - shimmer (f782)", fr(782), shimmer(1.0), -30, 0.0),
    ("CTA pill landing - low thud (f810)", fr(810) - 0.005, thud(0.4, 120, 48), -22, 0.0),
]

mixbus = np.zeros((2, N))
lines = ["time_s  frame  gain_dB  cue"]
for label, ts, sig, g, pan in CUES:
    if pan is None:  # moving pans: L -> R across the sound
        pan = np.linspace(-0.6, 0.6, len(sig))
    place(mixbus, sig, ts, g, pan)
    lines.append(f"{ts:6.2f}  {int(round(ts * 30)):5d}  {g:6.1f}  {label}")
place(mixbus, pad(), 0.0, -28, 0.0)
lines.append(f"{0.0:6.2f}  {0:5d}  {-28.0:6.1f}  ambient pad bed (Cadd9), fade-in 2 s, ring-out over the final hold")

# master: makeup gain into a look-ahead peak limiter (ceiling -3 dBFS sample peak; true peak checked on the MP4)
def limiter(x, ceiling_db=-3.0, makeup_db=0.0, look=0.004, release=0.09):
    x = x * 10 ** (makeup_db / 20)
    ceil = 10 ** (ceiling_db / 20)
    blk = 96
    nb = int(np.ceil(x.shape[1] / blk))
    pad = np.zeros((2, nb * blk)); pad[:, :x.shape[1]] = np.abs(x)
    peaks = pad.reshape(2, nb, blk).max(axis=(0, 2))
    la = int(look * SR / blk) + 1
    ahead = np.array([peaks[i:i + la + 1].max() for i in range(nb)])
    target = np.minimum(1.0, ceil / np.maximum(ahead, 1e-9))
    g = np.empty(nb); cur = 1.0
    rel = math.exp(-blk / (release * SR))
    for i in range(nb):
        cur = target[i] if target[i] < cur else target[i] + (cur - target[i]) * rel
        g[i] = cur
    gs = np.interp(np.arange(x.shape[1]), np.arange(nb) * blk + blk / 2, g)
    print(f"limiter max reduction {-20 * math.log10(g.min()):.1f} dB at {np.argmin(g) * blk / SR:.2f} s")
    return np.clip(x * gs, -ceil, ceil)

peak = np.max(np.abs(mixbus))
mixbus = mixbus / peak * 10 ** (-3.0 / 20)
mixbus = limiter(mixbus, ceiling_db=-4.5, makeup_db=3.5)

pcm = (np.clip(mixbus.T, -1, 1) * 32767).astype("<i2")
with wave.open(f"{ROOT}/public/audio/gemini_ad_mix.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
open(f"{ROOT}/public/audio/cue_sheet.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
