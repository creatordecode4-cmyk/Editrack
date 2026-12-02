"""Turn edl.py + the aligned transcript into the actual cut.

Outputs (into ../edit/public and ../edit/src/data):
  cut.mp4    the talking head with every retake / false start removed (no audio)
  cut.wav    the matching voice track (original voice only, 8 ms fades at joins to avoid clicks)
  edit.json  frames, pieces, caption words on the edited timeline, markers, face track
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from edl import EDL  # noqa: E402

ROOT = Path('/home/user/Editrack')
RAW = ROOT / 'media/raw.mp4'
PUB = ROOT / 'edit/public'
DATA = ROOT / 'edit/src/data'
FPS = 30
MAX_PAUSE = 0.62   # longer silences inside a kept run are tightened (shorter ones stay, fewer jump cuts)
PRE, POST = 0.10, 0.16

A = json.load(open(ROOT / 'work/asr/aligned.json', encoding='utf-8'))
speech = np.load(ROOT / 'work/asr/speech10ms.npy')
PUNCT = '।,?!.…"\''


def norm(t):
    return t.strip(PUNCT)


keys = [norm(w['w']) for w in A]

# ── 1. resolve every K() against the transcript
cursor = 0
caps = []      # caption entries: {t, i0, i1, k}
marks_src = {}  # marker -> caption index
errors = []
for k, (orig, cap) in enumerate(EDL):
    toks = [norm(t) for t in orig.split()]
    n = len(toks)
    pos = -1
    for p in range(cursor, len(keys) - n + 1):
        if keys[p:p + n] == toks:
            pos = p
            break
    if pos < 0:
        errors.append(f'K#{k} not found after word {cursor}: {orig[:60]}')
        continue
    cursor = pos + n
    src = pos
    pending = []
    for tok in cap.split():
        m = re.fullmatch(r'\{(\w+)\}', tok)
        if m:
            pending.append(m[1])
            continue
        span = 1
        while tok.endswith('+'):
            tok = tok[:-1]
            span += 1
        if src + span > pos + n:
            errors.append(f'K#{k} caption has too many words: {cap[:70]}')
            break
        if tok != '-':
            for name in pending:
                marks_src[name] = len(caps)
            pending = []
            caps.append({'t': tok.replace('_', ' '), 'i0': src, 'i1': src + span - 1, 'k': k})
        src += span
    else:
        if src != pos + n:
            errors.append(f'K#{k} caption covers {src - pos} of {n} words: {cap[:70]}')
        if pending:
            errors.append(f'K#{k} dangling marker {pending}')
if errors:
    print('\n'.join(errors))
    sys.exit(1)

kept = sorted({i for c in caps for i in range(c['i0'], c['i1'] + 1)} | set())
# words that are spoken inside a K but hidden still have to stay in the audio
kept_all = set()
cursor = 0
for orig, _ in EDL:
    toks = [norm(t) for t in orig.split()]
    n = len(toks)
    for p in range(cursor, len(keys) - n + 1):
        if keys[p:p + n] == toks:
            kept_all.update(range(p, p + n))
            cursor = p + n
            break
kept = sorted(kept_all)
print('kept words', len(kept), 'of', len(A), '| caption words', len(caps), '| markers', len(marks_src))

# ── 2. pieces of source time
_a16, _sr16 = None, 16000


def _db(t):
    """Short-time level (dB) of the source audio around t."""
    global _a16
    if _a16 is None:
        import soundfile as sf
        _a16, _ = sf.read(str(ROOT / 'work/asr/audio16k.wav'), dtype='float32')
    x = _a16[int(max(0, t - 0.012) * _sr16):int((t + 0.012) * _sr16)]
    return 10 * np.log10(float((x ** 2).mean()) + 1e-10) if len(x) else -60.0


def energy_min(lo, hi, prefer):
    """Quietest point in [lo, hi], gently biased towards `prefer`, so cuts land between syllables."""
    lo = max(0.0, lo)
    hi = max(lo + 0.01, hi)
    best, bt = 1e9, min(max(prefer, lo), hi)
    t = lo
    while t <= hi + 1e-6:
        cost = (_db(t) + 60.0) / 5.0 + 9.0 * abs(t - prefer)
        if cost < best:
            best, bt = cost, t
        t += 0.01
    return bt


runs = []
for i in kept:
    w = A[i]
    if runs and runs[-1][-1] == i - 1 and w['s'] - A[i - 1]['e'] <= MAX_PAUSE:
        runs[-1].append(i)
    else:
        runs.append([i])

pieces = []
for r in runs:
    a, b = A[r[0]], A[r[-1]]
    lower = A[r[0] - 1]['e'] + 0.02 if r[0] > 0 else 0.0
    upper = A[r[-1] + 1]['s'] - 0.02 if r[-1] + 1 < len(A) else b['e'] + 0.4
    start = energy_min(max(lower, a['s'] - 0.22), a['s'] - 0.03, a['s'] - PRE) if a['s'] - 0.03 > lower else max(lower, a['s'] - 0.03)
    end = energy_min(b['e'] + 0.05, min(upper, b['e'] + 0.30), b['e'] + POST) if upper > b['e'] + 0.05 else max(b['e'] + 0.03, upper)
    f0 = int(round(start * FPS))
    f1 = max(f0 + 2, int(round(end * FPS)))
    if pieces and f0 < pieces[-1]['f1']:
        f0 = pieces[-1]['f1']
    pieces.append({'f0': f0, 'f1': f1, 'words': r})

out = 0
word_out = {}
for p in pieces:
    p['out'] = out
    for i in p['words']:
        s = out / FPS + (A[i]['s'] - p['f0'] / FPS)
        e = out / FPS + (A[i]['e'] - p['f0'] / FPS)
        lo, hi = out / FPS, (out + p['f1'] - p['f0']) / FPS
        word_out[i] = (min(max(s, lo), hi), min(max(e, lo), hi), len(pieces) and p['out'])
    out += p['f1'] - p['f0']
total = out
print('pieces', len(pieces), '| frames', total, '| duration', round(total / FPS, 1), 's  (source', round(A[-1]['e'], 1), 's)')

# ── 3. caption words on the edited timeline
words = []
for ci, c in enumerate(caps):
    s = word_out[c['i0']][0]
    e = word_out[c['i1']][1]
    words.append({'t': c['t'], 's': round(s, 3), 'e': round(max(e, s + 0.06), 3), 'k': c['k']})
# low-confidence phrases: spread the words evenly (by length) instead of trusting weak alignment
by_k = {}
for wi, c in enumerate(caps):
    by_k.setdefault(c['k'], []).append(wi)
fixed = 0
for k, idxs in by_k.items():
    sc = np.mean([A[i]['score'] for wi in idxs for i in range(caps[wi]['i0'], caps[wi]['i1'] + 1)])
    if sc < -4.0 and len(idxs) > 1:
        # split at piece boundaries so words never drift across a cut
        groups, cur = [], [idxs[0]]
        for wi in idxs[1:]:
            if word_out[caps[wi]['i0']][2] == word_out[caps[cur[-1]]['i0']][2]:
                cur.append(wi)
            else:
                groups.append(cur); cur = [wi]
        groups.append(cur)
        for g in groups:
            t0, t1 = words[g[0]]['s'], words[g[-1]]['e']
            lens = np.array([len(words[wi]['t']) + 2 for wi in g], dtype=float)
            edges = t0 + (t1 - t0) * np.concatenate(([0], np.cumsum(lens) / lens.sum()))
            for n, wi in enumerate(g):
                words[wi]['s'] = round(float(edges[n]), 3)
                words[wi]['e'] = round(float(edges[n + 1]), 3)
        fixed += 1
# keep words strictly ordered
for a, b in zip(words[:-1], words[1:]):
    if b['s'] < a['s'] + 0.04:
        b['s'] = round(a['s'] + 0.04, 3)
    if a['e'] > b['s']:
        a['e'] = b['s']
    b['e'] = max(b['e'], round(b['s'] + 0.05, 3))
for w, c in zip(words, caps):
    last_of_k = caps.index(c) == by_k[c['k']][-1]
    if last_of_k and re.search(r'[.?!:]$', w['t']):
        w['br'] = True
print('phrases re-spread (low confidence):', fixed)
marks = {name: round(words[ci]['s'], 3) for name, ci in marks_src.items()}

# ── 4. face track on the edited timeline (one sample every 6 frames)
ft = json.load(open(ROOT / 'work/facetrack.json'))
src_frame = np.concatenate([np.arange(p['f0'], p['f1']) for p in pieces])
ts = src_frame[::6] / FPS
fi = np.clip(ts * ft['fps'], 0, len(ft['cx']) - 1)
face = {'step': 6, 'cx': [round(float(np.interp(x, np.arange(len(ft['cx'])), ft['cx'])), 4) for x in fi],
        'cy': [round(float(np.interp(x, np.arange(len(ft['cy'])), ft['cy'])), 4) for x in fi],
        'size': [round(float(np.interp(x, np.arange(len(ft['size'])), ft['size'])), 4) for x in fi]}
cuts = [p['out'] for p in pieces[1:]]

DATA.mkdir(parents=True, exist_ok=True)
PUB.mkdir(parents=True, exist_ok=True)
json.dump({'fps': FPS, 'frames': total, 'words': [{k: v for k, v in w.items() if k != 'k'} for w in words], 'marks': marks,
           'cuts': cuts, 'face': face}, open(DATA / 'edit.json', 'w'), ensure_ascii=False)
json.dump([{'f0': p['f0'], 'f1': p['f1'], 'out': p['out']} for p in pieces], open(ROOT / 'work/pieces.json', 'w'))

if '--data-only' in sys.argv:
    sys.exit(0)

# ── 5. audio: original voice only, spliced at frame boundaries
SR = 48000
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(RAW), '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
au = np.frombuffer(raw, np.float32).reshape(-1, 2)
spf = SR // FPS
fade = int(SR * 0.008)
ramp = np.linspace(0, 1, fade, dtype=np.float32)[:, None]
chunks = []
for p in pieces:
    seg = au[p['f0'] * spf:p['f1'] * spf].copy()
    need = (p['f1'] - p['f0']) * spf
    if len(seg) < need:
        seg = np.concatenate([seg, np.zeros((need - len(seg), 2), np.float32)])
    seg[:fade] *= ramp
    seg[-fade:] *= ramp[::-1]
    chunks.append(seg)
cut = np.concatenate(chunks)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', str(PUB / 'cut.wav')], input=cut.tobytes(), check=True)
print('audio written', round(len(cut) / SR, 2), 's')

# ── 6. video: keep exactly the same frames
W, H = 1280, 720
keep = np.zeros(max(p['f1'] for p in pieces) + 1, dtype=bool)
for p in pieces:
    keep[p['f0']:p['f1']] = True
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(RAW), '-an', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-g', '15', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(PUB / 'cut.mp4')], stdin=subprocess.PIPE)
size = W * H * 3 // 2
n = written = 0
last = None
while True:
    buf = dec.stdout.read(size)
    if len(buf) < size:
        break
    if n < len(keep) and keep[n]:
        enc.stdin.write(buf)
        written += 1
    last = buf
    n += 1
while written < total and last is not None:   # source ended a frame or two early
    enc.stdin.write(last)
    written += 1
enc.stdin.close()
enc.wait()
print('video frames written', written, 'expected', total)
