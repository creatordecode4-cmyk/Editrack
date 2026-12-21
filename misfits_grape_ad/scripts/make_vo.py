"""Generate the female voice-over from vo_script.json with the Kokoro text-to-speech model (runs locally, free).

Model files (about 350 MB, Apache-2.0) are downloaded once into work/tts/. Each line is synthesised on its own,
trimmed, levelled and placed at its start time, so the read stays locked to the picture.
Output: output/vo.wav (48 kHz stereo, 38.0 s, voice only) and work/vo/<id>.wav.
Usage: python3 scripts/make_vo.py [--voice af_heart] [--speed 1.0]      (needs: pip install kokoro-onnx)
"""
import os, json, wave, argparse, subprocess, re
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
SR, FPS, TOTAL = 48000, 24, 912
N = int(SR * TOTAL / FPS)
REL = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
BANNED = ['zero sugar', 'no sugar', 'high fibre', 'high fiber', 'healthy', 'gut friendly', 'gut-friendly', 'natural',
          'vitamin', 'immunity', 'immune', 'digestion', 'digestive', 'heals', 'real grape juice', 'real fruit', 'detox']

cfg = json.load(open(P('vo_script.json')))
ap = argparse.ArgumentParser()
ap.add_argument('--voice', default=cfg.get('voice', 'af_heart')); ap.add_argument('--speed', type=float, default=cfg.get('speed', 1.0))
a = ap.parse_args()

for ln in cfg['lines']:                                           # same claims rules as the on-screen copy
    low = ln['text'].lower()
    for b in BANNED:
        if b in low:
            raise SystemExit('voice-over line %s uses banned wording "%s"' % (ln['id'], b))
    if re.search(r"india'?s first", low) and low.strip(' .') != "india's first prebiotic soda":
        raise SystemExit('the on-pack line may only be read word for word (%s)' % ln['id'])

os.makedirs(P('work', 'tts'), exist_ok=True); os.makedirs(P('work', 'vo'), exist_ok=True)
for f in ('kokoro-v1.0.onnx', 'voices-v1.0.bin'):
    if not os.path.exists(P('work', 'tts', f)):
        subprocess.run(['curl', '-sS', '-L', '-f', '-m', '900', '-o', P('work', 'tts', f), REL + f], check=True)
from kokoro_onnx import Kokoro
tts = Kokoro(P('work', 'tts', 'kokoro-v1.0.onnx'), P('work', 'tts', 'voices-v1.0.bin'))


def resample(x, sr):
    n = int(len(x) * SR / sr)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)


def trim(x, thr=0.02, pad=0.03):
    e = np.abs(x); w = int(0.01 * SR); e = np.convolve(e, np.ones(w) / w, 'same')
    k = np.nonzero(e > thr * e.max())[0]
    s, t = max(0, k[0] - int(pad * SR)), min(len(x), k[-1] + int(0.12 * SR))
    y = x[s:t].copy(); f = int(0.01 * SR)
    y[:f] *= np.linspace(0, 1, f); y[-f * 4:] *= np.linspace(1, 0, f * 4)
    return y


def highpass(x, fc=85.0):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (fc / np.maximum(f, 1e-6)) ** 6), n=len(x))


out = np.zeros(N); rows = []; prev_end = 0.0
for ln in cfg['lines']:
    y, sr = tts.create(ln['text'], voice=a.voice, speed=a.speed, lang=cfg.get('language', 'en-us'))
    y = highpass(trim(resample(np.asarray(y, np.float64).ravel(), sr)))
    y *= 10 ** (-20 / 20) / np.sqrt((y ** 2).mean())             # every line at the same level
    y = np.tanh(y * 2.2) / 2.2                                    # gentle peak control
    i0 = int(ln['start'] * SR); n = min(len(y), N - i0); out[i0:i0 + n] += y[:n]
    end = ln['start'] + len(y) / SR
    rows.append((ln['id'], ln['shot'], ln['start'], end, ln['text'], ln['start'] - prev_end))
    with wave.open(P('work', 'vo', ln['id'] + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes())
    prev_end = end
out *= 0.7 / np.abs(out).max()
os.makedirs(P('output'), exist_ok=True)
with wave.open(P('output', 'vo.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([out, out], 1) * 32767).astype('<i2').tobytes())
print('voice %s, speed %.2f' % (a.voice, a.speed))
for r in rows:
    print('%-4s shot %d  %6.2f - %6.2f s  gap before %5.2f s  %s' % (r[0], r[1], r[2], r[3], r[5], r[4]))
print('wrote output/vo.wav, %d lines, %d words' % (len(rows), sum(len(r[4].split()) for r in rows)))
