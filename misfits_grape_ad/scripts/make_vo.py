"""Generate the female voice-over from vo_script.json with the Kokoro text-to-speech model (runs locally, free).

Model files (about 350 MB, Apache-2.0) are downloaded once into work/tts/. Each take is synthesised as one flowing
thought, finished like a studio voice (EQ, light compression, a small room), split at its pauses and placed at its
film times, so the read keeps a natural melody and still stays locked to the picture.
Output: output/vo.wav (48 kHz stereo, 38.0 s, voice only) and work/vo/<id>.wav.
Usage: python3 scripts/make_vo.py [--voice af_heart:0.55,af_sarah:0.45] [--speed 1.0]      (needs: pip install kokoro-onnx)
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
    if len(re.findall(r"india'?s first", low)) != len(re.findall(r"india's first prebiotic soda", low)):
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


def env(x, win=0.012):
    w = int(win * SR)
    return np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'same'))


def trim(x, thr=0.03, pad=0.03, tail=0.14):
    e = env(x); k = np.nonzero(e > thr * e.max())[0]
    s, t = max(0, k[0] - int(pad * SR)), min(len(x), k[-1] + int(tail * SR))
    y = x[s:t].copy(); f = int(0.01 * SR)
    y[:f] *= np.linspace(0, 1, f); y[-f * 5:] *= np.linspace(1, 0, f * 5)
    return y


def split_at_pauses(x, n_parts):
    """Cut a take into n_parts at its longest internal pauses (the sentence breaks)."""
    if n_parts == 1:
        return [trim(x)]
    e = env(x); quiet = e < 0.04 * e.max(); runs = []; i = 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if i > 0.15 * SR and j < len(quiet) - 0.15 * SR:      # internal pauses only
                runs.append((j - i, i, j))
            i = j
        else:
            i += 1
    runs = sorted(sorted(runs, reverse=True)[:n_parts - 1], key=lambda r: r[1])
    if len(runs) < n_parts - 1:
        raise SystemExit('could not find %d pauses in a take' % (n_parts - 1))
    cuts = [0] + [(r[1] + r[2]) // 2 for r in runs] + [len(x)]
    return [trim(x[cuts[k]:cuts[k + 1]]) for k in range(n_parts)]


def eq(x):
    """Voice finishing: rumble out, a little chest warmth and presence, the fizzy top tamed."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (85.0 / np.maximum(f, 1e-6)) ** 6)
    bell = lambda fc, q, db: 10 ** (db / 20 * np.exp(-0.5 * (np.log2(np.maximum(f, 1e-6) / fc) / q) ** 2))
    g = g * bell(190, 0.7, 1.8) * bell(3200, 0.6, 1.5) * bell(7800, 0.5, -2.0)
    return np.fft.irfft(X * g, n=len(x))


def compress(x, thr_db=-24.0, ratio=2.5):
    e = env(x, 0.03); db = 20 * np.log10(e + 1e-9)
    gain = np.where(db > thr_db, (thr_db + (db - thr_db) / ratio) - db, 0.0)
    k = int(0.05 * SR); gain = np.convolve(gain, np.ones(k) / k, 'same')
    return x * 10 ** (gain / 20)


def room(x, wet=0.07, seed=3):
    """A small, soft room around the voice so it is not a bone-dry booth read."""
    r = np.random.RandomState(seed); n = int(0.22 * SR); t = np.arange(n) / SR
    ir = r.randn(n) * np.exp(-t / 0.045); ir[:int(0.006 * SR)] = 0
    I = np.fft.rfft(ir); f = np.fft.rfftfreq(n, 1 / SR); I *= 1 / (1 + (300 / np.maximum(f, 1e-6)) ** 4) / (1 + (f / 5000) ** 4)
    ir = np.fft.irfft(I, n=n); ir /= np.sqrt((ir ** 2).sum())
    w = np.convolve(x, ir)
    y = np.zeros(len(w)); y[:len(x)] = x; return y + wet * w


def voice_style(spec):
    if ':' not in spec:
        return spec
    tot = None; wsum = 0.0
    for part in spec.split(','):
        name, w = part.split(':'); w = float(w); st = tts.get_voice_style(name.strip()) * w
        tot = st if tot is None else tot + st; wsum += w
    return tot / wsum


def f0_range(x):
    hop, n = int(0.01 * SR), int(0.04 * SR); f = []
    for i in range(0, len(x) - n, hop * 2):
        fr = x[i:i + n] * np.hanning(n)
        if np.sqrt((fr ** 2).mean()) < 0.02 * np.abs(x).max() * 3: continue
        ac = np.correlate(fr, fr, 'full')[n - 1:]; ac /= ac[0] + 1e-9
        lo, hi = int(SR / 400), int(SR / 110); k = lo + np.argmax(ac[lo:hi])
        if ac[k] > 0.45: f.append(SR / k)
    if len(f) < 5:
        return 0.0
    st = 12 * np.log2(np.array(f) / np.median(f)); return float(np.percentile(st, 95) - np.percentile(st, 5))


style = voice_style(a.voice)
out = np.zeros(N + SR); rows = []; prev_end = 0.0; allv = []
for ln in cfg['lines']:
    sp = a.speed * ln.get('speed', 1.0)
    y, sr = tts.create(ln['text'], voice=style, speed=sp, lang=cfg.get('language', 'en-us'))
    y = resample(np.asarray(y, np.float64).ravel(), sr)
    y = compress(eq(y)); y *= 10 ** (-20 / 20) / np.sqrt((y[np.abs(y) > 0.02 * np.abs(y).max()] ** 2).mean())
    allv.append(y)
    parts = split_at_pauses(y, len(ln['parts']))
    for k, (seg, start) in enumerate(zip(parts, ln['parts'])):
        seg = room(np.tanh(seg * 2.0) / 2.0)
        i0 = int(start * SR); n = min(len(seg), len(out) - i0); out[i0:i0 + n] += seg[:n]
        end = start + (len(seg) - int(0.22 * SR)) / SR
        rows.append(('%s.%d' % (ln['id'], k + 1), ln['shot'], start, end, start - prev_end)); prev_end = end
        with wave.open(P('work', 'vo', '%s_%d.wav' % (ln['id'], k + 1)), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(seg, -1, 1) * 32767).astype('<i2').tobytes())
out = out[:N]
out *= 0.7 / np.abs(out).max()
os.makedirs(P('output'), exist_ok=True)
with wave.open(P('output', 'vo.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([out, out], 1) * 32767).astype('<i2').tobytes())
print('voice %s, speed %.2f, pitch range %.1f semitones' % (a.voice, a.speed, f0_range(np.concatenate(allv))))
for ln in cfg['lines']:
    print('%-3s %s' % (ln['id'], ln['text']))
for r in rows:
    print('%-5s shot %d  %6.2f - %6.2f s  gap before %5.2f s%s' % (r[0], r[1], r[2], r[3], r[4], '   <-- OVERLAP' if r[4] < 0.05 else ''))
print('wrote output/vo.wav, %d takes, %d words' % (len(cfg['lines']), sum(len(l['text'].split()) for l in cfg['lines'])))
