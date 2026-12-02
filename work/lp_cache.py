"""Cache CTC log-probs (Devanagari columns + blank/space) for the whole audio."""
import json, importlib.util
from pathlib import Path
import numpy as np
spec = importlib.util.spec_from_file_location('asr', '/home/user/Editrack/work/asr.py'); asr = importlib.util.module_from_spec(spec); spec.loader.exec_module(asr)
out = Path('/home/user/Editrack/work/asr')
audio = asr.load_audio('/home/user/Editrack/media/raw.mp4', str(out / 'audio16k.wav'))
SR = 16000
segs = asr.merge_segments(asr.vad_segments(audio), gap=0.5, max_len=12.0)
bounds = [0.0] + [(segs[k][1] + segs[k + 1][0]) / 2 for k in range(len(segs) - 1)] + [len(audio) / SR]
al = asr.Aligner()
cols = [0, al.space] + sorted(i for s, i in al.tok.items() if len(s) == 1 and 0x0900 <= ord(s) <= 0x097F)
syms = {i: s for s, i in al.tok.items()}
chunks, times = [], []
for k in range(len(bounds) - 1):
    a0, a1 = bounds[k], bounds[k + 1]
    a = audio[int(a0 * SR):int(a1 * SR)]
    if len(a) < 400:
        continue
    lp = al.logprobs(a)
    T = lp.shape[0]
    frame = (a1 - a0) / T
    chunks.append(lp[:, cols].astype(np.float32))
    times.append(a0 + np.arange(T) * frame)
    print(k, len(bounds) - 1, round(a0, 1), flush=True)
np.savez_compressed(out / 'lp.npz', lp=np.concatenate(chunks), t=np.concatenate(times), cols=np.array(cols))
json.dump({'syms': [syms[c] for c in cols], 'bounds': bounds, 'vad': asr.vad_segments(audio)}, open(out / 'lp_meta.json', 'w'), ensure_ascii=False)
print('frames', sum(len(c) for c in chunks))
