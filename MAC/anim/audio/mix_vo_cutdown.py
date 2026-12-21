"""Voice-over mix for the 15 s cutdown (same method as the 60 s VO mix in make_mixkit_audio.py, MAC_VO=1).

python3 anim/audio/mix_vo_cutdown.py BED.wav OUT.wav
BED = the cut no-VO audio of the cutdown (48 kHz stereo). Each line is normalised to one speech RMS, its speech
onset placed on its time, crest-limited to 10 dB, ridden to 9 dB over the bed (voice +2 dB max, the rest by
ducking the bed); the bed also ducks 6 dB under the voice (80 ms pre-roll). Master: -14 LUFS, TP <= -1.5 dBTP.
"""
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dsp import SR, dbg, fftconv_same, limiter, measure  # noqa: E402

# (speech onset in the cutdown s, VO file, text, tempo)
VO_CUT = [(8.45, "vo_05", "Ice-cold citrus.", 1.0),      # helix (shot 6)
          (11.40, "vo_10", "Break the barrier.", 1.0),   # tagline on screen (shot 12)
          (13.05, "vo_11", "MAC Energy.", 1.08)]         # giant MAC letters
VO_OVER, TARGET, TP_MAX = 9.0, -14.0, -1.5
ns = lambda t: int(round(t * SR))  # noqa: E731


def decode(path, af=None, ch=2):
    cmd = ["ffmpeg", "-v", "error", "-i", path] + (["-af", af] if af else []) + \
          ["-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"]
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    return x.reshape(-1, ch).T.copy()


def env_db(x, w=0.03):
    k = np.ones(ns(w)) / ns(w)
    return 10 * np.log10(np.convolve(np.abs(x).max(axis=0) ** 2, k, "same") + 1e-12)


def main(bed_path, out_path):
    bed = decode(bed_path)
    n = bed.shape[1]
    vo = np.zeros((2, n))
    spans = []
    for t, fn, text, tempo in VO_CUT:
        af = ("highpass=f=90,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=4200:t=q:w=1.2:g=2,"
              "acompressor=threshold=0.08:ratio=3:attack=4:release=90:makeup=1.5")
        if tempo != 1.0:
            af = f"atempo={tempo}," + af
        x = decode(os.path.join(HERE, "vo_lily", fn + ".mp3"), af, ch=1)[0]
        e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, "same"))
        on = np.where(e > e.max() * dbg(-35))[0]
        i0, i1 = int(on[0]), int(on[-1])
        x = x * (dbg(-20.0) / np.sqrt(np.mean(x[i0:i1] ** 2)))
        x[-ns(0.03):] *= np.linspace(1, 0, ns(0.03))
        a = ns(t) - i0
        x = x[:n - a]
        spans.append([t, t + (i1 - i0) / SR, text, a, x])
        vo[:, a:a + len(x)] += x
    # duck the bed under the voice (unit-level VO envelope, 80 ms pre-roll)
    ev = env_db(vo)
    ev = np.r_[ev[ns(0.08):], np.full(ns(0.08), -180.0)]
    k = np.hanning(ns(0.3))
    amt = np.clip(fftconv_same(np.clip((ev + 46.0) / 14.0, 0, 1), k / k.sum()), 0, 1)
    bed = bed * dbg(-6.0 * amt)
    # ride each line
    vo = np.zeros((2, n))
    dip = np.zeros(n)
    for t0, t1, text, a, x in spans:
        s = slice(ns(t0), ns(t1))
        r = 10 * np.log10(np.mean(x[:ns(t1 - t0)] ** 2)) - 10 * np.log10(np.mean(bed[:, s] ** 2) + 1e-12)
        need = VO_OVER - r
        g = float(np.clip(need, -8.0, 2.0))
        extra = float(np.clip(need - 2.0, 0.0, 6.0))
        if extra:
            dip[ns(t0 - 0.08):ns(t1 + 0.12)] = np.minimum(dip[ns(t0 - 0.08):ns(t1 + 0.12)], -extra)
        xl, _ = limiter(x[None, :] * dbg(g), -20.0 + g + 10.0)
        vo[:, a:a + xl.shape[1]] += xl[0]
        print(f"  VO {t0:5.2f}-{t1:5.2f} s  voice {g:+4.1f} dB, bed {-extra:+4.1f} dB -> {r + g + extra:+4.1f} dB over bed  {text}")
    k = np.hanning(ns(0.16))
    mix = bed * dbg(fftconv_same(dip, k / k.sum())) + vo
    gain, ceil = TARGET - measure(mix)[0], TP_MAX - 0.4
    for _ in range(8):
        y, gr = limiter(mix * dbg(gain), ceil)
        I, LRA, TP = measure(y)
        if abs(I - TARGET) <= 0.1 and TP <= TP_MAX:
            break
        if TP > TP_MAX:
            ceil -= TP - TP_MAX + 0.1
        if abs(I - TARGET) > 0.1:
            gain += TARGET - I
    y[:, -ns(0.4):] *= np.linspace(1, 0, ns(0.4))
    i = np.ascontiguousarray(np.round(np.clip(y, -1, 1 - 2 ** -23).T * 8388607).astype("<i4"))
    with wave.open(out_path, "wb") as w:
        w.setnchannels(2), w.setsampwidth(3), w.setframerate(SR)
        w.writeframes(i.view(np.uint8).reshape(-1, 4)[:, :3].tobytes())
    print(f"WROTE {out_path}  I {I:.2f} LUFS  LRA {LRA:.1f}  TP {TP:.2f} dBTP  (limiter max {gr:.1f} dB)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
