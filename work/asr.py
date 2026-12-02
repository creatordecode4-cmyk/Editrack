"""Word-level transcription for the raw talking video.

Pipeline (all local, CPU):
  1. ffmpeg -> 16 kHz mono wav
  2. Silero VAD -> speech segments (<= 28 s each)
  3. Whisper large-v3 (sherpa-onnx) -> text per segment
  4. Omnilingual CTC (onnxruntime) -> frame logits; CTC forced alignment of the
     Whisper text gives a start/end time for every word.

Output: words.json  [{"w": str, "s": float, "e": float, "seg": int}, ...]
        segments.json [{"i": int, "s": float, "e": float, "text": str}, ...]
"""
import json
import subprocess
import sys
import unicodedata
from pathlib import Path

import numpy as np
import onnxruntime as ort
import sherpa_onnx
import soundfile as sf

M = Path('/home/user/Editrack/work/models')
WHISPER = M / 'sherpa-onnx-whisper-large-v3'
OMNI = M / 'sherpa-onnx-omnilingual-asr-1600-languages-1B-ctc-int8-2025-11-12'
SR = 16000


def load_audio(src: str, wav: str) -> np.ndarray:
    if not Path(wav).exists():
        subprocess.run(
            ['ffmpeg', '-y', '-v', 'error', '-i', src, '-ac', '1', '-ar', str(SR), '-c:a', 'pcm_s16le', wav],
            check=True,
        )
    audio, sr = sf.read(wav, dtype='float32')
    assert sr == SR
    return audio


def vad_segments(audio: np.ndarray, max_len: float = 24.0):
    cfg = sherpa_onnx.VadModelConfig()
    cfg.silero_vad.model = str(M / 'silero_vad.onnx')
    cfg.silero_vad.threshold = 0.4
    cfg.silero_vad.min_silence_duration = 0.35
    cfg.silero_vad.min_speech_duration = 0.15
    cfg.silero_vad.max_speech_duration = max_len
    cfg.sample_rate = SR
    vad = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=120)
    win = cfg.silero_vad.window_size
    out = []
    i = 0
    while i + win <= len(audio):
        vad.accept_waveform(audio[i:i + win])
        i += win
        while not vad.empty():
            seg = vad.front
            out.append((seg.start / SR, (seg.start + len(seg.samples)) / SR))
            vad.pop()
    vad.flush()
    while not vad.empty():
        seg = vad.front
        out.append((seg.start / SR, (seg.start + len(seg.samples)) / SR))
        vad.pop()
    return out


def merge_segments(segs, gap=0.6, max_len=20.0):
    """Join neighbouring VAD pieces so Whisper sees whole phrases."""
    merged = []
    for s, e in segs:
        if merged and s - merged[-1][1] <= gap and e - merged[-1][0] <= max_len:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    return [(s, e) for s, e in merged]


def whisper_texts(audio, segs, language='hi'):
    rec = sherpa_onnx.OfflineRecognizer.from_whisper(
        encoder=str(WHISPER / 'large-v3-encoder.int8.onnx'),
        decoder=str(WHISPER / 'large-v3-decoder.int8.onnx'),
        tokens=str(WHISPER / 'large-v3-tokens.txt'),
        language=language,
        task='transcribe',
        num_threads=4,
    )
    texts = []
    for n, (s, e) in enumerate(segs):
        pad = 0.15
        a = audio[max(0, int((s - pad) * SR)):int((e + pad) * SR)]
        st = rec.create_stream()
        # Devanagari needs many more Whisper tokens per second than English does.
        st.set_option('max_tokens_per_second', '40')
        st.accept_waveform(SR, a)
        rec.decode_stream(st)
        texts.append(st.result.text.strip())
        print(f'[{n + 1}/{len(segs)}] {s:7.2f}-{e:7.2f} {texts[-1]}', flush=True)
    return texts


class Aligner:
    def __init__(self):
        so = ort.SessionOptions()
        so.intra_op_num_threads = 4
        self.sess = ort.InferenceSession(str(OMNI / 'model.int8.onnx'), so, providers=['CPUExecutionProvider'])
        self.tok = {}
        for line in (OMNI / 'tokens.txt').read_text(encoding='utf-8').split('\n'):
            if not line.strip('\n'):
                continue
            sym, idx = line.rsplit(' ', 1)
            self.tok[sym] = int(idx)
        self.blank = 0
        self.space = self.tok.get(' ', 4)

    def logprobs(self, a: np.ndarray) -> np.ndarray:
        a = a.astype(np.float32)
        a = (a - a.mean()) / (a.std() + 1e-7)
        lg = self.sess.run(None, {'x': a[None, :]})[0][0]
        lg = lg - lg.max(axis=1, keepdims=True)
        return lg - np.log(np.exp(lg).sum(axis=1, keepdims=True))

    def encode_word(self, w: str):
        w = unicodedata.normalize('NFC', w.lower())
        return [self.tok[c] for c in w if c in self.tok and self.tok[c] > 3 and c != ' ']

    def align(self, a: np.ndarray, words):
        """Return [(start, end)] in seconds (relative to `a`) for each word."""
        lp = self.logprobs(a)
        T = lp.shape[0]
        frame = len(a) / SR / T
        ids, owner = [], []
        for wi, w in enumerate(words):
            enc = self.encode_word(w)
            if not enc:
                continue
            if ids:
                ids.append(self.space)
                owner.append(-1)
            for t in enc:
                ids.append(t)
                owner.append(wi)
        if not ids:
            return [(0.0, len(a) / SR)] * len(words), frame
        # CTC trellis: states = blank, tok0, blank, tok1, ...
        S = 2 * len(ids) + 1
        ext = np.full(S, self.blank, dtype=np.int64)
        ext[1::2] = ids
        NEG = -1e30
        dp = np.full((T, S), NEG, dtype=np.float64)
        bp = np.zeros((T, S), dtype=np.int8)
        dp[0, 0] = lp[0, ext[0]]
        dp[0, 1] = lp[0, ext[1]]
        skip_ok = np.zeros(S, dtype=bool)
        skip_ok[3::2] = ext[3::2] != ext[1:-2:2]
        for t in range(1, T):
            stay = dp[t - 1]
            prev1 = np.concatenate(([NEG], dp[t - 1, :-1]))
            prev2 = np.concatenate(([NEG, NEG], dp[t - 1, :-2]))
            prev2 = np.where(skip_ok, prev2, NEG)
            cand = np.stack([stay, prev1, prev2])
            k = cand.argmax(axis=0)
            dp[t] = cand[k, np.arange(S)] + lp[t, ext]
            bp[t] = k
        s = S - 1 if dp[T - 1, S - 1] >= dp[T - 1, S - 2] else S - 2
        path = np.zeros(T, dtype=np.int64)
        for t in range(T - 1, -1, -1):
            path[t] = s
            s -= int(bp[t, s])
        first, last = {}, {}
        for t, st in enumerate(path):
            if st % 2 == 1:
                wi = owner[st // 2]
                if wi >= 0:
                    first.setdefault(wi, t)
                    last[wi] = t
        out = []
        for wi in range(len(words)):
            if wi in first:
                out.append((first[wi] * frame, (last[wi] + 1) * frame))
            else:
                out.append(None)
        # words with no alignable characters inherit a sliver from neighbours
        for wi, v in enumerate(out):
            if v is None:
                prev_e = next((out[j][1] for j in range(wi - 1, -1, -1) if out[j]), 0.0)
                out[wi] = (prev_e, prev_e + 0.05)
        return out, frame


def main():
    src, outdir = sys.argv[1], Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    audio = load_audio(src, str(outdir / 'audio16k.wav'))
    print('audio seconds', len(audio) / SR, flush=True)
    segs = merge_segments(vad_segments(audio))
    print('segments', len(segs), flush=True)
    seg_file = outdir / 'segments.json'
    if seg_file.exists():
        segments = json.loads(seg_file.read_text(encoding='utf-8'))
    else:
        texts = whisper_texts(audio, segs)
        segments = [{'i': i, 's': round(s, 3), 'e': round(e, 3), 'text': t} for i, ((s, e), t) in enumerate(zip(segs, texts))]
        seg_file.write_text(json.dumps(segments, ensure_ascii=False, indent=1), encoding='utf-8')
    al = Aligner()
    words = []
    for seg in segments:
        ws = seg['text'].split()
        if not ws:
            continue
        pad = 0.2
        a0 = max(0.0, seg['s'] - pad)
        a = audio[int(a0 * SR):int((seg['e'] + pad) * SR)]
        spans, _ = al.align(a, ws)
        for w, (s, e) in zip(ws, spans):
            words.append({'w': w, 's': round(a0 + s, 3), 'e': round(a0 + e, 3), 'seg': seg['i']})
        print('aligned', seg['i'], flush=True)
    (outdir / 'words.json').write_text(json.dumps(words, ensure_ascii=False, indent=0), encoding='utf-8')
    print('words', len(words))


if __name__ == '__main__':
    main()
