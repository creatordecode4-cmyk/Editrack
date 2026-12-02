"""Verbatim word timeline straight from the CTC model (greedy), covering every sample of the audio.
Output asr/ctc_words.json: [{"i":n,"w":"शब्द","s":sec,"e":sec}]"""
import json, importlib.util
from pathlib import Path
import numpy as np
spec = importlib.util.spec_from_file_location('asr', '/home/user/Editrack/work/asr.py'); asr = importlib.util.module_from_spec(spec); spec.loader.exec_module(asr)
out = Path('/home/user/Editrack/work/asr')
audio = asr.load_audio('/home/user/Editrack/media/raw.mp4', str(out / 'audio16k.wav'))
SR = 16000
segs = asr.merge_segments(asr.vad_segments(audio), gap=0.6, max_len=18.0)
# chunk boundaries at the middle of the silences so no audio is skipped
bounds = [0.0] + [(segs[k][1] + segs[k + 1][0]) / 2 for k in range(len(segs) - 1)] + [len(audio) / SR]
al = asr.Aligner()
inv = {v: k for k, v in al.tok.items()}
words = []
for k in range(len(bounds) - 1):
    a0, a1 = bounds[k], bounds[k + 1]
    a = audio[int(a0 * SR):int(a1 * SR)]
    if len(a) < SR * 0.2:
        continue
    lp = al.logprobs(a)
    T = lp.shape[0]
    frame = len(a) / SR / T
    ids = lp.argmax(1)
    cur, cs, ce, prev = '', None, None, -1
    def flush():
        global cur, cs, ce
        if cur:
            words.append({'w': cur, 's': round(a0 + cs * frame, 3), 'e': round(a0 + (ce + 1) * frame, 3)})
        cur, cs, ce = '', None, None
    for t, tid in enumerate(ids):
        tid = int(tid)
        if tid == al.blank:
            prev = tid
            continue
        if tid == prev:
            if tid != al.space:
                ce = t
            continue
        prev = tid
        if tid == al.space:
            flush()
            continue
        sym = inv.get(tid, '')
        if tid <= 3:
            continue
        if cs is None:
            cs = t
        ce = t
        cur += sym
    flush()
    print(k, round(a0, 2), round(a1, 2), flush=True)
for i, w in enumerate(words):
    w['i'] = i
(out / 'ctc_words.json').write_text(json.dumps(words, ensure_ascii=False), encoding='utf-8')
print('words', len(words))
