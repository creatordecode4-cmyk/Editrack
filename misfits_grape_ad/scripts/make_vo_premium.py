"""Build the voice-over track from the recorded premium voice lines in assets/vo_premium/ (one MP3 per script line).

The lines were generated once with the vidIQ voiceover tool (voice "Laura", a paid text-to-speech voice) from the
texts in vo_script.json; this script does not call any service. It only trims each line, cuts a two-part line at its
longest pause, matches levels and places every piece at its film time. The recordings arrive mastered, so the
finishing is deliberately light: rumble filter, level match, short fades. No compression, no added room.
If you change a line's text in vo_script.json, record that line again and replace assets/vo_premium/<id>.mp3.
Output: output/vo.wav (48 kHz stereo, 38.0 s, voice only) and work/vo/<id>_<k>.wav.
Usage: python3 scripts/make_vo_premium.py      then: python3 scripts/make_music_mix.py --vo
"""
import os, sys, json, glob, wave, subprocess
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib.vo_rules import check

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
SR, FPS, TOTAL = 48000, 24, 912
N = int(SR * TOTAL / FPS)
LINE_RMS_DB = -20.0                                               # every piece is matched to this before the final gain

cfg = json.load(open(P('vo_script.json')))
check(cfg)
src = P(*cfg['premium_voice']['dir'].split('/'))


def decode(path):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).astype(np.float64)


def env(x, win=0.012):
    w = int(win * SR)
    return np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'same'))


def trim(x, thr=0.03, pad=0.02, tail=0.16):
    """Cut to the spoken part: starts `pad` before the first sound, so a part's film time is when she starts speaking."""
    e = env(x); k = np.nonzero(e > thr * e.max())[0]
    s, t = max(0, k[0] - int(pad * SR)), min(len(x), k[-1] + int(tail * SR))
    y = x[s:t].copy(); f = int(0.008 * SR)
    y[:f] *= np.linspace(0, 1, f); y[-f * 8:] *= np.linspace(1, 0, f * 8)
    return y


def split_at_pauses(x, n_parts):
    """Cut a line into n_parts at its longest internal pauses (the sentence breaks)."""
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
    if len(runs) < n_parts - 1 or min(r[0] for r in runs) < 0.2 * SR:
        raise SystemExit('could not find %d clear pauses in a line' % (n_parts - 1))
    cuts = [0] + [(r[1] + r[2]) // 2 for r in runs] + [len(x)]
    return [trim(x[cuts[k]:cuts[k + 1]]) for k in range(n_parts)]


def highpass(x, lo=70.0):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (lo / np.maximum(f, 1e-6)) ** 6), n=len(x))


def f0_range(x):
    hop, n = int(0.01 * SR), int(0.04 * SR); f = []
    for i in range(0, len(x) - n, hop * 2):
        fr = x[i:i + n] * np.hanning(n)
        if np.sqrt((fr ** 2).mean()) < 0.06 * np.abs(x).max(): continue
        ac = np.correlate(fr, fr, 'full')[n - 1:]; ac /= ac[0] + 1e-9
        lo, hi = int(SR / 400), int(SR / 110); k = lo + np.argmax(ac[lo:hi])
        if ac[k] > 0.45: f.append(SR / k)
    if len(f) < 5:
        return 0.0
    st = 12 * np.log2(np.array(f) / np.median(f)); return float(np.percentile(st, 95) - np.percentile(st, 5))


os.makedirs(P('work', 'vo'), exist_ok=True); os.makedirs(P('output'), exist_ok=True)
for old in glob.glob(P('work', 'vo', '*.wav')):                    # pieces of an earlier script version
    os.remove(old)
out = np.zeros(N + SR); rows = []; prev_end = 0.0; allv = []
for ln in cfg['lines']:
    path = os.path.join(src, ln['id'] + '.mp3')
    if not os.path.exists(path):
        raise SystemExit('missing recording %s for line "%s"' % (os.path.relpath(path, ROOT), ln['text']))
    y = highpass(decode(path)); allv.append(y)
    for k, (seg, start) in enumerate(zip(split_at_pauses(y, len(ln['parts'])), ln['parts'])):
        loud = seg[np.abs(seg) > 0.02 * np.abs(seg).max()]
        seg = seg * 10 ** (LINE_RMS_DB / 20) / np.sqrt((loud ** 2).mean())
        i0 = int((start - 0.02) * SR); n = min(len(seg), len(out) - i0); out[i0:i0 + n] += seg[:n]
        end = start + len(seg) / SR - 0.02 - 0.16
        rows.append(('%s.%d' % (ln['id'], k + 1), ln['shot'], start, end, start - prev_end)); prev_end = end
        with wave.open(P('work', 'vo', '%s_%d.wav' % (ln['id'], k + 1)), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(seg, -1, 1) * 32767).astype('<i2').tobytes())
out = out[:N]
out *= 0.7 / np.abs(out).max()
with wave.open(P('output', 'vo.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([out, out], 1) * 32767).astype('<i2').tobytes())
pv = cfg['premium_voice']
print('voice %s (%s), pitch range %.1f semitones' % (pv['name'], pv['service'], f0_range(np.concatenate(allv))))
for r in rows:
    print('%-5s shot %d  %6.2f - %6.2f s  gap before %5.2f s%s' % (r[0], r[1], r[2], r[3], r[4], '   <-- OVERLAP' if r[4] < 0.05 else ''))
print('wrote output/vo.wav, %d lines, %d words, speaking %.1f of %.1f s' %
      (len(cfg['lines']), sum(len(l['text'].split()) for l in cfg['lines']), sum(r[3] - r[2] for r in rows), N / SR))
