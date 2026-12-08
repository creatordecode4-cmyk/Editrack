#!/usr/bin/env python3
"""MAC Energy - 60 s animatic TEMP AUDIO (music + SFX), fully synthesized.

Output : temp_audio.wav  (exactly 60.000 s, 48 kHz, stereo, 24-bit PCM)
         cue_sheet.txt   (time, frame, sound, level)
Needs  : python3 + numpy, ffmpeg on PATH (used only to measure EBU R128 loudness).
Run    : python3 make_temp_audio.py            (writes next to this script)

Timeline: 30 fps, 1800 frames. Music 128 BPM; the bar grid is offset so the DROP
(beat 0, a downbeat) lands exactly on frame 361 (t = 361/30 s = 12.0333 s).
VO is not recorded yet: the music is ducked ~6 dB (SFX ~3 dB) at 0:16, 0:33, 0:47.
Everything is generated from sines and noise in code (no samples, no downloads).
"""
import os
import re
import subprocess
import sys
import wave

import numpy as np

# --------------------------------------------------------------------------- setup
SR = 48000
FPS = 30
DUR = 60.0
N = int(round(SR * DUR))               # 2,880,000 samples = exactly 60.000 s
BPM = 128.0
BEAT = 60.0 / BPM                      # 0.46875 s = 14.0625 frames
BAR = 4 * BEAT
DROP_F = 361
T_DROP = DROP_F / FPS                  # 12.0333 s, beat 0 = downbeat
TARGET_LUFS = -14.0
TP_CEIL_DB = -1.3                      # limiter ceiling (true-peak estimate)

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_WAV = os.path.join(OUT_DIR, "temp_audio.wav")
OUT_CUE = os.path.join(OUT_DIR, "cue_sheet.txt")

rng = np.random.default_rng(20261208)
SQ2 = np.sqrt(2.0)


def bt(k):
    """Time (s) of beat k on the 128 BPM grid (beat 0 = drop downbeat at f361)."""
    return T_DROP + k * BEAT


def fr(f):
    return f / FPS


def ns(d):
    return max(1, int(round(d * SR)))


def tt(n):
    return np.arange(n) / SR


def dbg(x):
    return 10.0 ** (x / 20.0)


def midi(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def norm(x, peak=1.0):
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x


def fades(x, fi=0.002, fo=0.01):
    x = np.array(x, dtype=float)
    n = x.shape[-1]
    a, b = min(ns(fi), n), min(ns(fo), n)
    if a > 1:
        x[..., :a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if b > 1:
        x[..., n - b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    return x


def env_ad(n, att, tau):
    t = tt(n)
    e = np.exp(-np.maximum(t - att, 0.0) / tau)
    if att > 0:
        e *= np.sin(np.clip(t / att, 0, 1) * np.pi / 2) ** 2
    return e


def filt(x, lo=None, hi=None, order=2):
    """Zero-phase Butterworth-shaped magnitude filter via FFT (works on last axis)."""
    x = np.asarray(x, float)
    pad = 4096
    n = x.shape[-1] + 2 * pad
    nf = 1 << int(np.ceil(np.log2(n)))
    padw = [(0, 0)] * (x.ndim - 1) + [(pad, nf - x.shape[-1] - pad)]
    X = np.fft.rfft(np.pad(x, padw), axis=-1)
    f = np.fft.rfftfreq(nf, 1 / SR)
    H = np.ones_like(f)
    if hi is not None:
        H /= np.sqrt(1 + (f / hi) ** (2 * order))
    if lo is not None:
        H /= np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    y = np.fft.irfft(X * H, nf, axis=-1)
    return y[..., pad:pad + x.shape[-1]]


def spectral_noise(dur, mag_fn, ch=1, nfft=1024):
    """Noise whose spectrum over time follows mag_fn(t[F,1], f[1,B]) (STFT overlap-add)."""
    hop = nfft // 4
    n = ns(dur)
    nfr = int(np.ceil(n / hop)) + 4
    f = np.fft.rfftfreq(nfft, 1 / SR)[None, :]
    t = (np.arange(nfr) * hop - nfft // 2)[:, None] / SR
    M = np.clip(mag_fn(t, f), 0, None)
    win = np.hanning(nfft)
    out = np.zeros((ch, n))
    for c in range(ch):
        ph = rng.uniform(0, 2 * np.pi, M.shape)
        frames = np.fft.irfft(M * np.exp(1j * ph), nfft, axis=1) * win
        fb = frames.reshape(nfr, 4, hop)
        acc = np.zeros((nfr + 3, hop))
        for j in range(4):
            acc[j:j + nfr] += fb[:, j, :]
        y = acc.ravel()[nfft // 2: nfft // 2 + n]
        out[c, :len(y)] = y
    return norm(out)


def gauss_oct(f, fc, bw_oct):
    return np.exp(-0.5 * (np.log2((f + 1.0) / fc) / (bw_oct / 2.0)) ** 2)


# ------------------------------------------------------------------ mixer / cue log
class Mix:
    def __init__(self):
        self.b = {}
        self.cues = []

    def bus(self, name):
        if name not in self.b:
            self.b[name] = np.zeros((2, N))
        return self.b[name]

    def add(self, bus, sig, t0, gain_db=0.0, pan=0.0, send_db=None, cue=None):
        sig = np.asarray(sig, float)
        if sig.ndim == 1:
            p = np.clip(pan, -1, 1)
            th = (p + 1) * np.pi / 4
            st = np.vstack([sig * np.cos(th) * SQ2, sig * np.sin(th) * SQ2])
        else:
            st = sig.copy()
            if np.ndim(pan) == 0 and pan != 0:      # simple balance for stereo sources
                st[0] *= min(1.0, 1 - pan)
                st[1] *= min(1.0, 1 + pan)
        st *= dbg(gain_db)
        i0 = int(round(t0 * SR))
        s0 = max(0, -i0)
        a = max(0, i0)
        n = min(st.shape[1] - s0, N - a)
        if n <= 0:
            return
        self.bus(bus)[:, a:a + n] += st[:, s0:s0 + n]
        if send_db is not None:
            self.bus(bus + "_send")[:, a:a + n] += st[:, s0:s0 + n] * dbg(send_db)
        if cue:
            pk = 20 * np.log10(np.max(np.abs(st)) + 1e-12)
            self.cues.append(dict(t=t0, sound=cue, bus=bus, gain=gain_db, peak=pk))

    def note(self, t, text, bus="music"):
        self.cues.append(dict(t=t, sound=text, bus=bus, gain=None, peak=None))


mix = Mix()

# =============================================================== INSTRUMENTS (music)


def kick(f0=150, f1=46, ptau=0.03, atau=0.22, dur=0.5, click=0.25, drive=1.8):
    n = ns(dur)
    t = tt(n)
    f = f1 + (f0 - f1) * np.exp(-t / ptau)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / atau)
    cl = filt(rng.standard_normal(n) * np.exp(-t / 0.004), lo=1500)
    s = np.tanh(drive * (body + click * norm(cl))) / np.tanh(drive)
    return norm(fades(s, 0.0005, 0.03))


def hat(open_=False):
    dur = 0.4 if open_ else 0.07
    n = ns(dur)
    t = tt(n)
    m = sum(np.sign(np.sin(2 * np.pi * f * 1.7 * t + rng.uniform(0, 6)))
            for f in (205.3, 304.4, 369.6, 522.7, 540.0, 800.0)) / 6
    s = 0.5 * m + rng.standard_normal(n)
    s = filt(s, lo=6500 if open_ else 7500, order=3)
    s *= env_ad(n, 0.0005, 0.11 if open_ else 0.016)
    return norm(fades(s, 0.0005, 0.01))


def clap():
    n = ns(0.4)
    t = tt(n)
    e = np.zeros(n)
    for d in (0.0, 0.011, 0.022, 0.031):
        e += np.exp(-np.maximum(t - d, 0) / 0.006) * (t >= d)
    e += 0.6 * np.exp(-np.maximum(t - 0.031, 0) / 0.09) * (t >= 0.031)
    s = norm(filt(rng.standard_normal(n) * e, lo=900, hi=5500))
    s += 0.35 * np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05)
    return norm(fades(s, 0.0005, 0.02))


def cymbal(dur=2.5, tau=0.8, ch=2):
    n = ns(dur)
    t = tt(n)
    out = np.zeros((ch, n))
    for c in range(ch):
        s = np.zeros(n)
        for _ in range(40):
            f = np.exp(rng.uniform(np.log(3000), np.log(12000)))
            s += rng.uniform(0.2, 1) * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) \
                * np.exp(-t / (tau * rng.uniform(0.5, 1.2)))
        s = 0.5 * norm(s) + norm(filt(rng.standard_normal(n), lo=4000) * np.exp(-t / (tau * 0.7)))
        out[c] = s * env_ad(n, 0.002, 1e9)
    return norm(fades(out, 0.001, 0.2))


def pluck(f, dur, decay=6.0, bright=1.0, fmax=5000):
    n = ns(dur + 0.04)
    t = tt(n)
    nh = max(1, int(min(60, fmax / f)))
    s = np.zeros(n)
    for k in range(1, nh + 1):
        s += (1.0 / k) * np.sin(2 * np.pi * k * f * t) * np.exp(-t * (decay + 1.6 * k / bright))
    rel = np.clip((dur + 0.04 - t) / 0.04, 0, 1)
    return fades(s * rel, 0.001, 0.005)


def pad_note(f, dur, att=0.6, rel=0.6, fc=1200.0, cents=(-9, 0, 9), pans=(-0.6, 0, 0.6)):
    """Detuned additive 'saw' with a soft spectral roll-off: stereo (2, n)."""
    n = ns(dur)
    t = tt(n)
    out = np.zeros((2, n))
    for c, p in zip(cents, pans):
        fv = f * 2 ** (c / 1200)
        nh = max(1, int(min(48, 3.2 * fc / fv, 15000 / fv)))
        s = np.zeros(n)
        for k in range(1, nh + 1):
            s += (1.0 / k) / np.sqrt(1 + (k * fv / fc) ** 4) * np.sin(2 * np.pi * k * fv * t + rng.uniform(0, 6))
        th = (p + 1) * np.pi / 4
        out[0] += s * np.cos(th)
        out[1] += s * np.sin(th)
    e = np.ones(n)
    a, r = min(ns(att), n), min(ns(rel), n)
    e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    e[n - r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return out * e


def tick(f=4200, amp_noise=0.4):
    n = ns(0.02)
    t = tt(n)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.0025)
    s += amp_noise * norm(filt(rng.standard_normal(n) * np.exp(-t / 0.001), lo=3000))
    return norm(fades(s, 0.0003, 0.004))


def sine_sweep(dur, f0, f1, tau=None, harm=(1.0,), amp=None):
    n = ns(dur)
    t = tt(n)
    if tau is None:   # exponential glide across the whole duration
        f = f0 * (f1 / f0) ** (t / dur)
    else:
        f = f1 + (f0 - f1) * np.exp(-t / tau)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = sum(a * np.sin((k + 1) * ph) for k, a in enumerate(harm))
    return s if amp is None else s * amp


# ==================================================================== SFX generators


def metal_ping(f0, ratios, amps, decays, dur):
    n = ns(dur)
    t = tt(n)
    s = sum(a * np.sin(2 * np.pi * f0 * r * t + rng.uniform(0, 6)) * np.exp(-t / d)
            for r, a, d in zip(ratios, amps, decays))
    return norm(fades(s, 0.0003, 0.02))


def plip(f0=None, dur=None):
    f0 = f0 or rng.uniform(700, 2200)
    dur = dur or rng.uniform(0.02, 0.05)
    n = ns(dur)
    t = tt(n)
    f = f0 * (1 + rng.uniform(0.6, 1.4) * t / dur)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (dur * 0.35))
    return fades(s, 0.0005, 0.004)


def scatter(dur, count, make, tdist=None, amp_fn=None, pan_spread=1.0):
    """Stereo bed of many short events (bubbles, shards, crackles)."""
    n = ns(dur)
    out = np.zeros((2, n + SR))
    for _ in range(count):
        t0 = tdist() if tdist else rng.uniform(0, dur)
        if not (0 <= t0 < dur):
            continue
        s = make()
        a = amp_fn(t0) if amp_fn else 1.0
        a *= rng.uniform(0.3, 1.0)
        p = rng.uniform(-pan_spread, pan_spread)
        th = (p + 1) * np.pi / 4
        i = int(t0 * SR)
        m = min(len(s), out.shape[1] - i)
        out[0, i:i + m] += a * s[:m] * np.cos(th)
        out[1, i:i + m] += a * s[:m] * np.sin(th)
    return norm(out[:, :n])


def whoosh(dur, f0, f1, peak=0.6, bw=1.3, tonal=0.0):
    def mag(t, f):
        u = np.clip(t / dur, 0, 1)
        fc = f0 * (f1 / f0) ** u
        a = np.where(u < peak, (u / peak) ** 2, ((1 - u) / (1 - peak)) ** 1.6)
        return a * gauss_oct(f, fc, bw) * (1 + tonal * gauss_oct(f, fc * 1.5, 0.12))
    s = spectral_noise(dur, mag, ch=1)[0]
    return norm(fades(s, 0.005, 0.03))


def splash(dur=1.4, size=1.0):
    def mag(t, f):
        tp = np.maximum(t, 0)
        e = np.exp(-tp / (0.22 * size)) + 0.15 * np.exp(-tp / (0.8 * size))
        e *= np.clip(t / 0.008, 0, 1)
        sh = (f + 50) ** -0.35 / np.sqrt(1 + (220 / (f + 1)) ** 4) / np.sqrt(1 + (f / 9000) ** 4)
        return e * sh
    body = spectral_noise(dur, mag, ch=2)
    bub = scatter(dur * 0.8, int(45 * size), lambda: plip(rng.uniform(350, 1700)),
                  tdist=lambda: rng.exponential(0.18 * size))
    n = body.shape[1]
    t = tt(n)
    wh = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-t / 0.05) + 55) / SR) * np.exp(-t / (0.1 * size))
    bb = np.zeros_like(body)
    bb[:, :bub.shape[1]] = bub
    s = body + 0.55 * bb + 0.6 * size * wh[None, :]
    return norm(fades(s, 0.001, 0.2))


def boom(dur=3.5, strength=1.0):
    """Sonic boom: N-wave double crack + body + sub drop (stereo)."""
    n = ns(dur)
    t = tt(n)
    crack = np.zeros(n)
    for d, a in ((0.0, 1.0), (0.095, 0.85)):
        m = t >= d
        tp = np.maximum(t - d, 0)
        burst = rng.standard_normal(n) * np.exp(-tp / 0.018) * m
        crack += a * norm(filt(burst, lo=120, hi=9000))
        crack += a * 0.9 * np.sin(2 * np.pi * 62 * tp) * np.exp(-tp / 0.09) * m

    def mag(tq, f):
        tp = np.maximum(tq, 0)
        return np.clip(tq / 0.006, 0, 1) * np.exp(-tp / 0.55) / np.sqrt(1 + (f / (350 + 2500 * np.exp(-tp / 0.12))) ** 4)
    body = spectral_noise(dur, mag, ch=2)
    sub = np.sin(2 * np.pi * np.cumsum(28 + 70 * np.exp(-t / 0.45)) / SR) * np.exp(-t / 1.1)
    sub = np.tanh(1.6 * sub) / np.tanh(1.6)
    s = 0.9 * norm(crack)[None, :] + 0.75 * body + 0.9 * strength * sub[None, :]
    return norm(fades(s, 0.0005, 0.5))


def soft_boom(dur=3.0):
    n = ns(dur)
    t = tt(n)
    sub = np.sin(2 * np.pi * np.cumsum(34 + 40 * np.exp(-t / 0.3)) / SR) * env_ad(n, 0.015, 1.0)

    def mag(tq, f):
        tp = np.maximum(tq, 0)
        return np.clip(tq / 0.03, 0, 1) * np.exp(-tp / 0.7) / np.sqrt(1 + (f / 600) ** 4)
    body = spectral_noise(dur, mag, ch=2)
    return norm(fades(0.9 * sub[None, :] + 0.5 * body, 0.002, 0.6))


def shatter(dur=3.2):
    n = ns(dur)
    t = tt(n)

    def shard():
        f = rng.uniform(2500, 9000)
        d = rng.uniform(0.04, 0.35)
        return metal_ping(f, (1, 2.76, 5.4), (1, 0.5, 0.25), (d, d * 0.6, d * 0.4), d * 4)
    sh = scatter(dur, 110, shard, tdist=lambda: rng.exponential(0.22), amp_fn=lambda x: np.exp(-x / 0.7))
    crunch = norm(filt(rng.standard_normal(n), lo=900, hi=7000) * env_ad(n, 0.001, 0.07))
    crack = norm(filt(rng.standard_normal(n) * np.exp(-t / 0.004), lo=200))
    low = np.sin(2 * np.pi * np.cumsum(35 + 25 * np.exp(-t / 0.3)) / SR) * env_ad(n, 0.004, 0.5)
    s = 0.8 * sh + (0.6 * crunch + 0.7 * crack + 0.8 * low)[None, :]
    return norm(fades(s, 0.0005, 0.3))


# ================================================================ MUSIC: 0:00-0:12
mix.note(0.0, "MUSIC intro: sparse - sub hum (D1), dark low pad, clock ticks on the grid")
d_int = T_DROP - 0.005
n = ns(d_int)
t = tt(n)
hum = (np.sin(2 * np.pi * midi(26) * t) + 0.5 * np.sin(2 * np.pi * midi(38) * t)
       + 0.15 * np.sin(2 * np.pi * midi(45) * t))
hum = np.tanh(1.5 * hum)                                   # harmonics for small speakers
hum *= (0.8 + 0.2 * np.sin(2 * np.pi * 0.15 * t)) * np.clip(t / 2.0, 0, 1)
hum *= 1 + 0.7 * np.clip((t - 9.0) / 3.0, 0, 1)            # swell into the drop
mix.add("music", norm(fades(hum, 0.5, 0.01)), 0.0, -17, send_db=-20)

lowpad = sum(pad_note(midi(m), 9.0, att=3.0, rel=1.5, fc=500) for m in (38, 41, 45))
mix.add("music", norm(lowpad), 3.0, -25, send_db=-8)

# ticks: quarters from ~0.8 s, 8ths from 7 s, 16ths from 10 s (all on the 128 grid)
k = -25.0
while bt(k) < T_DROP - 0.04:
    tk = bt(k)
    step = 1.0 if tk < 7.0 else (0.5 if tk < 10.0 else 0.25)
    if tk >= 0.75:
        on_beat = abs(k - round(k)) < 1e-6
        lvl = -26 + 6 * np.clip((tk - 1) / 11, 0, 1) + (0 if on_beat else -4)
        mix.add("music", tick(4200 if on_beat else 3300), tk, lvl, pan=0.25 if on_beat else -0.25, send_db=-14)
    k += step

# riser 0:10 -> drop (noise band rising + tonal glide), cut 40 ms before the boom
rd = T_DROP - 0.04 - 10.0


def riser_mag(tq, f):
    u = np.clip(tq / rd, 0, 1)
    return (u ** 2.2) * gauss_oct(f, 300 * (8000 / 300) ** u, 1.6)


riser = spectral_noise(rd, riser_mag, ch=2)
n = riser.shape[1]
u = tt(n) / rd
glide = np.zeros(n)
for base in (midi(50), midi(57)):
    ph = 2 * np.pi * np.cumsum(base * 4 ** u) / SR
    glide += sum((1 / h) * np.sin(h * ph) for h in range(1, 8))
glide *= u ** 2
mix.add("music", norm(fades(riser + 0.5 * norm(glide)[None, :], 0.3, 0.004)), 10.0, -8, send_db=-10,
        cue="MUSIC riser (noise + tonal glide) 0:10 -> drop")

# ================================================================ MUSIC: DROP 12.03-40.0
mix.note(T_DROP, "MUSIC DROP on downbeat (beat 0 of 128 BPM grid): kick/bass/hats/clap/pad")
BREAK_T = fr(1200)                                         # 40.000 s
roots_sub = [26, 34, 31, 33]                               # D1 Bb1 G1 A1
roots_mid = [38, 46, 43, 45]                               # D2 Bb2 G2 A2
chords = [(50, 53, 57), (46, 50, 53), (43, 46, 50), (45, 49, 52)]
kick_times = []
k = 0
while bt(k) < BREAK_T - 0.03:
    kick_times.append(bt(k))
    mix.add("drop", kick(), bt(k), -6)
    if k % 4 in (1, 3) and k >= 4:
        mix.add("drop", clap(), bt(k), -13, send_db=-10)
    if bt(k + 0.5) < BREAK_T - 0.03:
        mix.add("drop", hat(True), bt(k + 0.5), -19, pan=0.15, send_db=-18)
    if k >= 16:
        for s16, v in ((0.25, -3), (0.75, -3), (0.0, -7)):
            if bt(k + s16) < BREAK_T - 0.03:
                mix.add("drop", hat(False), bt(k + s16), -21 + v + 4, pan=-0.3)
    k += 1
for kc in (0, 16, 32, 44):
    mix.add("drop", cymbal(2.6, 0.9), bt(kc), -17, send_db=-12)

nbars = int(np.ceil((BREAK_T - T_DROP) / BAR))
for b in range(nbars):
    t0 = bt(4 * b)
    bar_len = min(BAR, BREAK_T - t0)
    ci = b % 4
    # sub (sidechained)
    nn = ns(bar_len)
    tb = tt(nn)
    sub = np.tanh(1.3 * np.sin(2 * np.pi * midi(roots_sub[ci]) * tb))
    mix.add("drop_sc", fades(sub, 0.003, 0.003), t0, -11)
    # rolling 16th bass on the 3 off-16ths of every beat
    for bb in range(4):
        for s16 in (1, 2, 3):
            tn = bt(4 * b + bb + s16 / 4)
            if tn >= BREAK_T - 0.03:
                continue
            m = roots_mid[ci] + (12 if (s16 == 3 and bb % 2 == 1) else 0)
            mix.add("drop_sc", norm(pluck(midi(m), BEAT / 4 * 0.9, decay=9, bright=1.2, fmax=3000)), tn, -14)
    # pad chord (sidechained)
    pc = sum(pad_note(midi(m), bar_len, att=0.05, rel=0.08, fc=1400) for m in chords[ci])
    mix.add("drop_sc", norm(pc), t0, -21, send_db=-6)
    # arp in the second half (shots 8-9)
    if b >= 8:
        tones = [m + 12 for m in chords[ci]] + [chords[ci][0] + 24]
        pat = [0, 1, 2, 3, 2, 1, 2, 3, 0, 2, 1, 3, 2, 1, 3, 2]
        for i16, pi in enumerate(pat):
            tn = bt(4 * b + i16 / 4)
            if tn >= BREAK_T - 0.03:
                continue
            br = 0.8 + 0.08 * (b - 8)
            mix.add("drop_sc", norm(pluck(midi(tones[pi]), BEAT / 4, decay=14, bright=br, fmax=6000)), tn,
                    -24 + 0.4 * (b - 8), pan=0.35 if i16 % 2 else -0.35, send_db=-6)
mix.note(bt(32), "MUSIC arp layer enters (shot 8 beat-cut section)")

# sidechain envelope from the kick times
sc = np.ones(N)
pump = 1 - 0.8 * env_ad(ns(0.3), 0.004, 0.075)
for tk in kick_times:
    i = int(round(tk * SR))
    m = min(len(pump), N - i)
    sc[i:i + m] = np.minimum(sc[i:i + m], pump[:m])

# downlifter into the breakdown
dl = whoosh(2.6, 5000, 180, peak=0.08, bw=1.6)
mix.add("music", dl, BREAK_T - 0.05, -15, send_db=-6, cue="MUSIC downlifter into breakdown")

# ================================================================ MUSIC: BREAKDOWN 40-60
mix.note(BREAK_T, "MUSIC BREAKDOWN: drums stop, calm pad (Dm9 > Bbmaj9 > Gm9 > A7sus4 > Dmaj9 sting chord)")
bd_chords = [
    (40.00, 44.70, (38, 50, 53, 57, 60, 64), 26, 1.6),     # Dm9
    (44.70, 49.40, (46, 50, 53, 57, 60), 34, 1.0),         # Bbmaj9
    (49.40, 53.00, (43, 46, 50, 53, 57), 31, 1.0),         # Gm9
    (53.00, 57.00, (45, 50, 52, 55, 57), 33, 0.6),         # A7sus4
    (57.00, 59.90, (38, 50, 54, 57, 61, 64), 26, 0.25),    # Dmaj9 (lift for the logo)
]
for t0, t1, notes, sroot, att in bd_chords:
    d = t1 - t0 + 0.8
    pc = sum(pad_note(midi(m), d, att=att, rel=1.0 if t1 < 59 else 2.2, fc=1500) for m in notes)
    mix.add("music", norm(pc), t0, -15, send_db=-4)
    nn = ns(d)
    tb = tt(nn)
    sub = np.sin(2 * np.pi * midi(sroot) * tb)
    e = np.ones(nn)
    e[:ns(att)] = np.linspace(0, 1, ns(att))
    e[-ns(1.0):] *= np.linspace(1, 0, ns(1.0))
    mix.add("music", sub * e, t0, -21)
# soft pulse every 2 beats + faint ticks (keeps the clock alive under the VO)
k = np.ceil((42.0 - T_DROP) / BEAT)
while bt(k) < 52.8:
    if int(k) % 2 == 0:
        mix.add("music", kick(f0=80, f1=40, ptau=0.04, atau=0.18, click=0.02), bt(k), -20)
    if bt(k) > 44.0:
        mix.add("music", tick(3800, 0.2), bt(k + 0.5), -31, pan=0.4, send_db=-10)
    k += 1
mix.note(bt(np.ceil((42.0 - T_DROP) / BEAT)), "MUSIC soft sub pulse every 2 beats (42-53 s)")
# reverse pad swell into the final boom (53.0)
rs = whoosh(1.5, 400, 2500, peak=0.97, bw=2.0)
mix.add("music", rs, 53.0 - 1.5 + 0.03, -19, send_db=-8, cue="MUSIC reverse swell into soft boom")

# =================================================================== SFX: shot 1
T = fr(60)  # droplet hits the lid
pre = whoosh(0.35, 2500, 7000, peak=0.9, bw=1.0)
mix.add("sfx", pre, T - 0.33, -30, pan=-0.1, cue="SFX droplet fall air (tiny)")
tink = metal_ping(2350, (1, 2.32, 4.25, 6.63, 9.38), (1, .7, .45, .3, .2), (0.7, 0.45, 0.25, 0.15, 0.08), 1.6)
tink = norm(tink + 0.35 * norm(np.pad(plip(1100, 0.03), (0, len(tink) - ns(0.03)))))
mix.add("sfx", tink, T, -9, pan=0.05, send_db=-6, cue="SFX TINK droplet hits chrome lid")

# =================================================================== SFX: shot 2 (3-7 s)
wd = 4.6


def wind_mag(tq, f):
    tp = np.clip(tq, 0, wd)
    fc = 750 * 2 ** (0.6 * np.sin(2 * np.pi * 0.33 * tp) + 0.25 * np.sin(2 * np.pi * 0.9 * tp))
    e = np.sin(np.pi * np.clip(tp / wd, 0, 1)) ** 1.2
    return e * (gauss_oct(f, fc, 1.4) + 0.25 * gauss_oct(f, fc * 2.1, 0.12))


mix.add("sfx", spectral_noise(wd, wind_mag, ch=2), 2.8, -21, send_db=-12, cue="SFX cold wind bed (shot 2)")


def crackle():
    if rng.random() < 0.15:     # deeper frost creak
        return metal_ping(rng.uniform(300, 800), (1, 2.1), (1, .4), (0.02, 0.01), 0.06)
    nn = ns(rng.uniform(0.002, 0.008))
    return filt(rng.standard_normal(nn + 200) * np.exp(-tt(nn + 200) / 0.0015), lo=rng.uniform(2000, 6000))


cr = scatter(4.0, 70, crackle, tdist=lambda: 4.0 * np.sqrt(rng.random()))
mix.add("sfx", cr, 3.0, -17, send_db=-14, cue="SFX ice crackle (density builds through shot 2)")

# =================================================================== SFX: shot 3 (7-10 s)
T_OPEN = fr(235)                                     # 7.833 s
nn = ns(0.4)
imp = np.zeros(nn)
tq = 0.0
while tq < 0.38:
    imp[int(tq * SR)] = rng.uniform(0.5, 1)
    tq += 1.0 / (40 + 200 * tq / 0.38)
creak = filt(np.convolve(imp, metal_ping(1250, (1, 2.4), (1, .5), (.006, .003), 0.02))[:nn], lo=500)
mix.add("sfx", norm(fades(creak, 0.02, 0.03)), T_OPEN - 0.45, -19, cue="SFX tab lift metal creak")
clk = metal_ping(3200, (1, 1.8, 3.1), (1, .6, .4), (0.012, 0.008, 0.005), 0.05)
clk = norm(clk + 0.6 * norm(metal_ping(900, (1,), (1,), (0.015,), 0.05)))
mix.add("sfx", clk, T_OPEN - 0.04, -9, cue="SFX tab click/crack")


def pssht_mag(tq, f):
    tp = np.maximum(tq, 0)
    e = np.clip(tq / 0.008, 0, 1) * np.where(tp < 0.12, 1.0, np.exp(-(tp - 0.12) / 0.3))
    fc_shift = 1 - 0.15 * np.clip(tp, 0, 1)
    sh = (f / (3000 * fc_shift) + 0.05) / (1 + (f / (9000 * fc_shift)) ** 4) / np.sqrt(1 + (1300 / (f + 1)) ** 6)
    return e * sh


mix.add("sfx", spectral_noise(1.2, pssht_mag, ch=2), T_OPEN, -5, send_db=-10, cue="SFX PSSHT can open (CO2 burst)")


def bubble():
    f = rng.uniform(3000, 10000)
    return metal_ping(f, (1,), (1,), (rng.uniform(0.001, 0.003),), 0.008)


fz = scatter(2.6, 380, bubble, tdist=lambda: rng.exponential(0.8), amp_fn=lambda x: np.exp(-x / 1.2))
nn = fz.shape[1]
hiss = filt(rng.standard_normal((2, nn)), lo=5000) * np.exp(-tt(nn) / 1.0)
mix.add("sfx", norm(fz + 0.25 * norm(hiss)), T_OPEN + 0.08, -16, send_db=-14, cue="SFX fizz (carbonation sparkle)")

# =================================================================== SFX: shot 4 (10-12 s)
T4 = fr(300)
d4 = T_DROP - 0.04 - T4
n4 = ns(d4)
t4 = tt(n4)
ramp = (t4 / d4) ** 1.5
am = (0.5 + 0.5 * np.sin(2 * np.pi * (18 + 14 * t4 / d4) * t4)) ** 2
buzz = sum((1 / h) * np.sin(2 * np.pi * 58 * h * t4) for h in range(1, 16)) * am
rattle = filt(rng.standard_normal(n4), lo=1000, hi=4000) * am
mix.add("sfx", norm(fades(norm(buzz) + 0.5 * norm(rattle), 0.2, 0.004) * ramp), T4, -13,
        cue="SFX can vibration buzz/rattle (rising)")
streak = sine_sweep(d4, 300, 2600, harm=(1, .35, .15)) * (t4 / d4) ** 2
streak += 0.3 * norm(filt(rng.standard_normal(n4), lo=3000)) * (t4 / d4) ** 3
mix.add("sfx", norm(fades(streak, 0.3, 0.004)), T4, -15, pan=np.linspace(-0.6, 0.6, n4), send_db=-10,
        cue="SFX light-streak charge (rising sweep, L>R)")
for kb, dub in ((-4, True), (-3, True), (-2, True), (-1.5, False), (-1, True), (-0.75, False), (-0.5, False)):
    hb = kick(f0=95, f1=38, ptau=0.04, atau=0.12, dur=0.35, click=0.05)
    mix.add("sfx", hb, bt(kb), -9 + 2 * (kb + 4) / 4, cue=f"SFX heartbeat kick (beat {kb:+g})")
    if dub:
        mix.add("sfx", hb, bt(kb) + 0.13, -14 + 2 * (kb + 4) / 4)

# =================================================================== SFX: shot 5 BOOM
mix.add("sfx", boom(4.0), T_DROP, -2, send_db=-6, cue="SFX SONIC BOOM (N-wave double crack + body + SUB DROP 98>28 Hz)")
mix.add("sfx", whoosh(0.9, 400, 6000, peak=0.35, bw=1.4), T_DROP + 0.05, -9, pan=np.linspace(0, 0, ns(0.9)),
        send_db=-10, cue="SFX launch whoosh (upward)")
dr = scatter(0.9, 40, plip, tdist=lambda: rng.exponential(0.2))
mix.add("sfx", dr, T_DROP + 0.04, -15, send_db=-10, cue="SFX droplets explode outward")

# =================================================================== SFX: shot 6 (16-22 s)
for t0, d, f0, f1, pk, p0, p1, g, tonal in (
        (16.15, 0.95, 300, 2500, 0.6, -0.8, 0.8, -7, 0.0),
        (17.45, 0.60, 800, 4200, 0.55, 0.7, -0.6, -9, 0.0),
        (18.70, 1.25, 1400, 220, 0.45, -0.3, 0.6, -8, 0.6),   # downward doppler
        (19.95, 0.45, 1600, 6500, 0.7, 0.8, -0.8, -10, 0.0),
        (20.85, 0.90, 450, 2600, 0.6, -0.6, 0.7, -8, 0.3)):
    w = whoosh(d, f0, f1, peak=pk, bw=1.2)
    mix.add("sfx", w, t0, g, pan=np.linspace(p0, p1, len(w)), send_db=-12,
            cue=f"SFX whoosh ({f0}>{f1} Hz, {d:.2f}s, pan {p0:+.1f}>{p1:+.1f})")
mix.add("sfx", splash(1.4, 1.0), 18.20, -8, send_db=-10, cue="SFX splash (orange liquid helix wraps the can)")
for tci, fci in ((19.30, 2900), (20.55, 3400)):
    mix.add("sfx", metal_ping(fci, (1, 2.71, 5.1), (1, .4, .2), (0.25, 0.12, 0.06), 0.8), tci, -16,
            pan=rng.uniform(-.6, .6), send_db=-6, cue="SFX ice cube clink (mid-air)")

# =================================================================== SFX: shot 7 (22-27 s)
T7 = fr(700)                                          # 23.333 s
rc = cymbal(1.6, 0.6)[:, ::-1]
mix.add("sfx", norm(fades(rc, 0.3, 0.004)), T7 - rc.shape[1] / SR, -10, send_db=-10,
        cue="SFX reverse cymbal into shatter (starts)")
mix.add("sfx", shatter(3.2), T7, -3, send_db=-6, cue="SFX ICE SHATTER (glass-like, slow-mo low body)")
drift = scatter(2.6, 18, lambda: metal_ping(rng.uniform(4000, 9000), (1, 2.76), (1, .4), (0.3, 0.15), 0.9))
mix.add("sfx", drift, 24.4, -19, send_db=-3, cue="SFX drifting shard tinkles")

# =================================================================== SFX: shot 8 beat hits
flavors = ["logo macro: metallic shing", "rim/lid macro: bright ting", "liquid wave: splashy",
           "shockwave ring: whump", "drip: plip", "logo macro: shing (low)", "rim/lid: ting (high)"]
for i, kb in enumerate(range(32, 45, 2)):
    th = bt(kb)
    whip = whoosh(0.24, 700, 5000, peak=0.85, bw=1.0)
    mix.add("sfx", whip, th - 0.2, -13, pan=np.linspace(-0.8, 0.8, len(whip)) * (1 if i % 2 else -1))
    mix.add("sfx", kick(f0=130, f1=50, ptau=0.025, atau=0.12, dur=0.35, click=0.4), th, -9)
    snap = filt(rng.standard_normal(ns(0.1)), lo=2000, hi=7000) * env_ad(ns(0.1), 0.0005, 0.02)
    mix.add("sfx", norm(snap), th, -15)
    fl = i % 5
    if fl == 0:
        x = metal_ping(1900 if i == 0 else 1500, (1, 2.32, 4.25), (1, .6, .3), (.45, .3, .15), 0.9)
    elif fl == 1:
        x = metal_ping(4100 if i == 1 else 5200, (1, 2.6), (1, .4), (.25, .1), 0.6)
    elif fl == 2:
        x = splash(0.7, 0.5)
    elif fl == 3:
        x = soft_boom(0.9)
    else:
        x = plip(900, 0.06)
    mix.add("sfx", x, th, -10, send_db=-8,
            cue=f"SFX beat hit {i + 1}/7 on grid beat {kb} (cut ~f{th * FPS:.0f}) - {flavors[i]}")

# =================================================================== SFX: shot 9 (33-40 s)
T9 = fr(1000)
mix.add("sfx", splash(2.6, 2.4), T9, -2, send_db=-6, cue="SFX BIG SPLASH (giant orange wave)")
fly = whoosh(1.4, 200, 3000, peak=0.55, bw=1.5, tonal=0.3)
mix.add("sfx", fly, 34.20, -7, pan=np.linspace(-1, 1, len(fly)), send_db=-10, cue="SFX camera fly-through whoosh")
rain = scatter(2.0, 70, plip, amp_fn=lambda x: np.exp(-x / 1.2))
mix.add("sfx", rain, 34.0, -17, send_db=-10, cue="SFX droplet rain from the splash")
surf = whoosh(1.0, 500, 5000, peak=0.6, bw=1.2)
mix.add("sfx", surf, 35.60, -9, pan=np.linspace(0.7, -0.5, len(surf)), send_db=-10, cue="SFX can surfs out (whoosh)")

# =================================================================== SFX: shot 10 (40-47 s)
T10 = fr(1250)                                       # 41.667 s
thud = kick(f0=110, f1=42, ptau=0.05, atau=0.45, dur=1.4, click=0.15, drive=2.2)
nn = len(thud)
body = filt(rng.standard_normal(nn), hi=300) * env_ad(nn, 0.002, 0.12)
knock = np.sin(2 * np.pi * 180 * tt(nn)) * np.exp(-tt(nn) / 0.06)
mix.add("sfx", norm(thud + 0.5 * norm(body) + 0.3 * knock), T10, -2, send_db=-8,
        cue="SFX HEAVY THUD can lands on podium")
mix.add("sfx", metal_ping(820, (1, 2.4, 3.9, 5.6), (1, .7, .5, .3), (.3, .2, .12, .08), 0.8), T10 + 0.01, -11,
        send_db=-8, cue="SFX metallic clank (can base)")
rip = plip(320, 0.14) + 0.5 * np.pad(plip(520, 0.1), (0, ns(0.14) - ns(0.1)))
mix.add("sfx", norm(rip), T10 + 0.06, -13, send_db=-4, cue="SFX water ripple ring")


def shimmer_mag(tq, f):
    u = np.clip(tq / 1.6, 0, 1)
    return np.sin(np.pi * u) * gauss_oct(f, 3000 * 3 ** u, 0.8)


mix.add("sfx", spectral_noise(1.6, shimmer_mag, ch=2), 42.3, -20, send_db=-4, cue="SFX peach light-sweep shimmer")

# =================================================================== SFX: shot 11 (47-53 s)
air = whoosh(5.6, 300, 900, peak=0.5, bw=1.5)
mix.add("sfx", air, 47.2, -27, pan=np.linspace(-0.7, 0.7, len(air)), cue="SFX turntable air (very low, under VO)")
for ts in (48.5, 50.2, 51.6):
    mix.add("sfx", metal_ping(rng.uniform(6000, 8500), (1, 2.3), (1, .3), (0.12, 0.05), 0.4), ts, -24,
            pan=rng.uniform(-.5, .5), send_db=-3, cue="SFX highlight glint sparkle")
mix.note(47.0, "MUSIC calm pad bed continues under shot 11 (turntable)")

# =================================================================== SFX: shot 12-13
T12 = fr(1590)                                       # 53.0 s
mix.add("sfx", soft_boom(3.0), T12, -5, send_db=-5, cue="SFX SOFT FINAL BOOM (packshot)")
nn = ns(3.4)
glow = np.sin(2 * np.pi * midi(62) * tt(nn)) * (0.8 + 0.2 * np.sin(2 * np.pi * 5 * tt(nn)))
mix.add("sfx", fades(glow, 0.8, 0.8), 53.4, -31, send_db=-6, cue="SFX cone glow tone (faint)")

T13 = fr(1710)                                       # 57.0 s
mix.add("sfx", whoosh(0.6, 1500, 9000, peak=0.98, bw=1.5), T13 - 0.6, -15, send_db=-8,
        cue="SFX reverse swell into logo sting")
nb = ns(2.9)
tb = tt(nb)
bells = np.zeros((2, nb))
for i, (m, p) in enumerate(((74, -0.5), (78, 0.4), (81, -0.2), (88, 0.6))):     # D5 F#5 A5 E6
    d = 0.025 * i
    tp = np.maximum(tb - d, 0)
    f = midi(m)
    idx = 0.4 + 2.6 * np.exp(-tp / 0.25)
    s = np.sin(2 * np.pi * f * tp + idx * np.sin(2 * np.pi * 1.4 * f * tp)) * np.exp(-tp / 1.0) * (tb >= d)
    s *= np.clip(tp / 0.002, 0, 1)
    th = (p + 1) * np.pi / 4
    bells[0] += s * np.cos(th)
    bells[1] += s * np.sin(th)
bells = norm(fades(bells, 0.0005, 0.6))
subhit = kick(f0=70, f1=37, ptau=0.05, atau=0.6, dur=2.0, click=0.0)
mix.add("sfx", bells, T13, -6, send_db=-3, cue="SFX LOGO STING (FM bell chord D-F#-A-E)")
mix.add("sfx", subhit, T13, -9, cue="SFX logo sting sub hit (D)")


def sting_sh(tq, f):
    tp = np.maximum(tq, 0)
    return np.clip(tq / 0.05, 0, 1) * np.exp(-tp / 0.7) * gauss_oct(f, 9000, 1.0)


mix.add("sfx", spectral_noise(2.5, sting_sh, ch=2), T13, -18, send_db=-3, cue="SFX logo sting shimmer")

# ======================================================================== BUS ASSEMBLY
print("assembling buses ...", flush=True)
cut = np.ones(N)
i_cut = ns(BREAK_T)
cut[i_cut - ns(0.03):i_cut] = np.linspace(1, 0, ns(0.03))
cut[i_cut:] = 0.0
for b in ("drop_sc", "drop_sc_send"):
    mix.bus(b)[:] *= sc
drop = (mix.bus("drop") + mix.bus("drop_sc")) * cut
drop_send = (mix.bus("drop_send") + mix.bus("drop_sc_send")) * cut
music = mix.bus("music") + drop
music_send = mix.bus("music_send") + drop_send
sfx = mix.bus("sfx")
sfx_send = mix.bus("sfx_send")


def reverb_ir(rt=2.2, length=3.2):
    def mag(tq, f):
        tp = np.maximum(tq, 0)
        rtf = rt / (1 + (f / 4000) ** 1.2)
        return np.exp(-6.91 * tp / rtf) * np.clip(tq / 0.004, 0, 1) / np.sqrt(1 + (150 / (f + 1)) ** 4)
    ir = spectral_noise(length, mag, ch=2)
    ir = np.pad(ir, ((0, 0), (ns(0.018), 0)))                 # pre-delay
    return ir / np.sqrt(np.sum(ir ** 2, axis=1, keepdims=True))


def convolve(x, ir):
    nf = 1 << int(np.ceil(np.log2(x.shape[1] + ir.shape[1])))
    y = np.fft.irfft(np.fft.rfft(x, nf, axis=1) * np.fft.rfft(ir, nf, axis=1), nf, axis=1)
    return y[:, :x.shape[1]]


IR = reverb_ir()
music_wet = convolve(music_send, IR) * dbg(-3)
sfx_wet = convolve(sfx_send, IR) * dbg(-3)

# ---- VO ducking (music ~ -6 dB, SFX ~ -3 dB)
VO = [(16.0, 2.6, "Some drinks wake you up."),
      (33.0, 2.8, "MAC breaks you through."),
      (47.0, 4.4, "Feel the speed of sound. MAC. Break the barrier.")]


def duck_env(depth_db):
    g = np.zeros(N)                                     # in dB
    tn = tt(N)
    for t0, d, _ in VO:
        a0, a1 = t0 - 0.35, t0 - 0.1                      # duck in before the line
        r0, r1 = t0 + d, t0 + d + 0.45                    # recover after
        seg = np.interp(tn, [a0, a1, r0, r1], [0, depth_db, depth_db, 0], left=0, right=0)
        g = np.minimum(g, seg)
    return dbg(g)


for t0, d, line in VO:
    mix.cues.append(dict(t=t0, sound=f'VO SLOT (empty, music ducked -6 dB / SFX -3 dB for {d:.1f}s): "{line}"',
                         bus="vo", gain=None, peak=None))
master = (music + music_wet) * duck_env(-6.0) + (sfx + sfx_wet) * duck_env(-3.0)

# ---- vacuum gap: 1 frame of near-silence right before the boom (suck-in)
g = np.ones(N)
tn = tt(N)
g *= np.interp(tn, [T_DROP - 0.045, T_DROP - 0.035, T_DROP - 0.004, T_DROP], [1, 0.03, 0.03, 1])
master *= g
del tn, g

# ---- clean-up: HPF 25 Hz, short fade-in, clean end (fade 59.0 -> 59.95, then digital silence)
master = filt(master, lo=25, order=3)
fade = np.ones(N)
i0, i1 = ns(59.0), ns(59.95)
fade[i0:i1] = np.cos(np.linspace(0, np.pi / 2, i1 - i0)) ** 2
fade[i1:] = 0.0
fade[:ns(0.01)] = np.linspace(0, 1, ns(0.01))
master *= fade


# ============================================================ LIMITER + LOUDNESS LOOP
def true_peak_env(x, os_=4):
    n = x.shape[1]
    pk = np.zeros(n)
    for c in range(x.shape[0]):
        X = np.fft.rfft(x[c])
        Xp = np.zeros((n * os_) // 2 + 1, complex)
        Xp[:len(X)] = X
        y = np.fft.irfft(Xp, n * os_) * os_
        pk = np.maximum(pk, np.abs(y).reshape(n, os_).max(axis=1))
        pk = np.maximum(pk, np.abs(x[c]))
    return np.maximum(pk, np.roll(pk, 1))


def sliding_min(r, w):
    h = w // 2
    extra = (-(len(r) + 2 * h)) % w
    p = np.pad(r, (h, h + extra), constant_values=1.0)
    blk = p.reshape(-1, w)
    pre = np.minimum.accumulate(blk, axis=1).ravel()
    suf = np.minimum.accumulate(blk[:, ::-1], axis=1)[:, ::-1].ravel()
    i = np.arange(len(r))
    return np.minimum(suf[i], pre[i + w - 1])


def fftconv_same(x, k):
    nf = 1 << int(np.ceil(np.log2(len(x) + len(k))))
    y = np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(k, nf), nf)
    h = len(k) // 2
    return y[h:h + len(x)]


def limiter(x, ceil_db, L=1200):
    """Look-ahead brickwall on a 4x-oversampled peak estimate; smooth gain (~25 ms)."""
    pk = true_peak_env(x)
    r = np.minimum(1.0, dbg(ceil_db) / np.maximum(pk, 1e-12))
    if r.min() >= 1.0:
        return x, 0.0
    w = 2 * L + 1
    m = sliding_min(r, w)
    k = np.hanning(w + 2)[1:-1]
    mp = np.pad(m, (w, w), constant_values=1.0)          # pad with unity gain (no edge dip)
    gm = np.minimum(fftconv_same(mp, k / k.sum())[w:w + len(m)], 1.0)
    limiter.last_gain = gm
    return x * gm, 20 * np.log10(gm.min())


def measure(x):
    raw = np.ascontiguousarray(x.T.astype("<f4")).tobytes()
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "2",
                        "-i", "pipe:0", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       input=raw, capture_output=True)
    txt = p.stderr.decode(errors="replace")
    s = txt[txt.rfind("Summary:"):]
    I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1))
    LRA = float(re.search(r"LRA:\s+(-?[\d.]+) LU", s).group(1))
    TP = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", s).group(1))
    return I, LRA, TP


print("loudness / limiter passes ...", flush=True)
gain_db = 0.0
I0, _, _ = measure(master)
gain_db = TARGET_LUFS - I0
ceil = TP_CEIL_DB
for it in range(6):
    y, gr = limiter(master * dbg(gain_db), ceil)
    I, LRA, TP = measure(y)
    print(f"  pass {it}: gain {gain_db:+.2f} dB, max GR {gr:.2f} dB -> I {I:.2f} LUFS, TP {TP:.2f} dBTP", flush=True)
    ok_i = abs(I - TARGET_LUFS) <= 0.1
    ok_tp = TP <= -1.0
    if ok_i and ok_tp:
        break
    if not ok_tp:
        ceil -= (TP + 1.0) + 0.1
    if not ok_i:
        gain_db += TARGET_LUFS - I
y[:, ns(59.95):] = 0.0
gr_regions = []
if getattr(limiter, "last_gain", None) is not None:
    gdb = 20 * np.log10(limiter.last_gain + 1e-12)
    for sec in range(60):
        v = gdb[ns(sec):ns(sec + 1)].min() if sec < 59 else gdb[ns(59):].min()
        if v < -1.0:
            gr_regions.append(f"{sec}-{sec + 1}s: {v:.1f} dB")
    print("  limiter GR > 1 dB in: " + (", ".join(gr_regions) or "none"), flush=True)


# ================================================================================ WRITE
def write_wav24(path, x):
    x = np.clip(x, -1.0, 1.0 - 1.0 / 8388608)
    i = np.ascontiguousarray(np.round(x.T * 8388607).astype("<i4"))
    b = i.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(b)


write_wav24(OUT_WAV, y)

# ------------------------------------------------------------------------- cue sheet
lines = []
lines.append("MAC Energy 60 s animatic - TEMP AUDIO cue sheet")
lines.append(f"File: temp_audio.wav | 48 kHz stereo 24-bit | {N} samples = {N / SR:.3f} s | 30 fps (1800 frames)")
lines.append(f"Music grid: 128 BPM, 1 beat = {BEAT * FPS:.4f} frames; beat 0 (downbeat) = frame {DROP_F} "
             f"(t = {T_DROP:.4f} s). Grid beat k is at t = {T_DROP:.4f} + k*{BEAT:.5f} s.")
lines.append(f"Master: gain {gain_db:+.2f} dB, limiter max gain reduction {gr:.2f} dB (ceiling {ceil:.2f} dBTP est.)")
lines.append(f"Measured (ffmpeg ebur128, in-script): Integrated {I:.1f} LUFS | LRA {LRA:.1f} LU | True peak {TP:.1f} dBTP")
lines.append("Level column = approximate peak of that element in the final mix (dBFS, after master gain, before "
             "limiter/ducking). '--' = section marker.")
lines.append("")
lines.append(f"{'time':>9}  {'frame':>7}  {'level':>7}  sound")
lines.append("-" * 110)
for c in sorted(mix.cues, key=lambda d: d["t"]):
    tsec = c["t"]
    mm, ss = divmod(tsec, 60)
    lvl = "--" if c["peak"] is None else f"{c['peak'] + gain_db:6.1f}"
    lines.append(f"{int(mm):d}:{ss:06.3f}  f{tsec * FPS:6.1f}  {lvl:>7}  {c['sound']}")
lines.append("")
lines.append("Notes")
lines.append("- Shot 8 beat hits sit on the 128 BPM grid (every 2 beats from beat 32): frames "
             + ", ".join(f"{bt(kb) * FPS:.1f}" for kb in range(32, 45, 2))
             + ". For a tight sync, cut on these frames (the shot list says ~every 28 frames from f810).")
lines.append("- Breakdown starts at f1200 (40.000 s): drum bus is cut over the last 30 ms; reverb tails ring on.")
lines.append("- One frame of near-silence (vacuum) right before the boom: 11.990-12.029 s.")
lines.append("- VO slots are ducked but empty; replace with real VO later and re-balance.")
lines.append("- Ending: master fades 59.00-59.95 s, last 50 ms is digital silence.")
with open(OUT_CUE, "w") as f:
    f.write("\n".join(lines) + "\n")

print(f"wrote {OUT_WAV}")
print(f"wrote {OUT_CUE}")
print(f"FINAL: I {I:.2f} LUFS, LRA {LRA:.2f} LU, TP {TP:.2f} dBTP, gain {gain_db:+.2f} dB, max GR {gr:.2f} dB")
