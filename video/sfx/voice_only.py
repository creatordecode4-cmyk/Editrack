"""Voice-only master (no SFX, no music): same chain as the SFX mixes so the voice sounds identical.
  python3 sfx/voice_only.py  ->  sfx/voice_master.wav"""
import numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import resample_poly
from scipy.ndimage import minimum_filter1d
SR = 48000
v, sr = sf.read('public/audio.wav', always_2d=True)
assert sr == SR
if v.shape[1] == 1:
    v = np.repeat(v, 2, axis=1)
meter = pl.Meter(SR)
v = v * 10 ** ((-14.0 - meter.integrated_loudness(v)) / 20)
ceil, look, rel = 10 ** (-3.0 / 20), 0.003, 0.08
pk = resample_poly(np.abs(v).max(axis=1), 4, 1).reshape(-1, 4).max(axis=1)[: len(v)]
g = minimum_filter1d(np.minimum(1.0, ceil / np.maximum(pk, 1e-9)), size=2 * int(look * SR) + 1)
a, cur, out = np.exp(-1 / (rel * SR)), 1.0, np.empty_like(g)
for i in range(len(g)):
    cur = g[i] if g[i] < cur else a * cur + (1 - a) * g[i]
    out[i] = cur
v = v * out[:, None]
print(f'limiter max {-20 * np.log10(out.min()):.2f} dB; final {meter.integrated_loudness(v):.2f} LUFS')
sf.write('sfx/voice_master.wav', v.astype(np.float32), SR, subtype='FLOAT')
