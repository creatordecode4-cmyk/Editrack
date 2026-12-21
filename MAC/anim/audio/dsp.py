"""Shared DSP for the MAC audio scripts: 4x oversampled true-peak limiter and ffmpeg EBU R128 measurement."""
import re
import subprocess

import numpy as np

SR = 48000


def dbg(db):
    return 10 ** (np.asarray(db) / 20)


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
    pk = true_peak_env(x)
    r = np.minimum(1.0, dbg(ceil_db) / np.maximum(pk, 1e-12))
    if r.min() >= 1.0:
        limiter.last_gain = np.ones(x.shape[1])
        return x, 0.0
    w = 2 * L + 1
    m = sliding_min(r, w)
    k = np.hanning(w + 2)[1:-1]
    mp = np.pad(m, (w, w), constant_values=1.0)
    gm = np.minimum(fftconv_same(mp, k / k.sum())[w:w + len(m)], 1.0)
    limiter.last_gain = gm
    return x * gm, 20 * np.log10(gm.min())


def measure(x):
    raw = np.ascontiguousarray(x.T.astype("<f4")).tobytes()
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "2",
                        "-i", "pipe:0", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       input=raw, capture_output=True)
    s = p.stderr.decode(errors="replace")
    s = s[s.rfind("Summary:"):]
    return (float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1)),
            float(re.search(r"LRA:\s+(-?[\d.]+) LU", s).group(1)),
            float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", s).group(1)))
