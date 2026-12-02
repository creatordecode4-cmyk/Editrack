import json, sys, importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('asr', '/home/user/Editrack/work/asr.py'); asr = importlib.util.module_from_spec(spec); spec.loader.exec_module(asr)
import sherpa_onnx
out = Path('/home/user/Editrack/work/asr')
audio = asr.load_audio('/home/user/Editrack/media/raw.mp4', str(out / 'audio16k.wav'))
segs = asr.merge_segments(asr.vad_segments(audio))
T = asr.M / 'sherpa-onnx-whisper-turbo'
rec = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=str(T / 'turbo-encoder.int8.onnx'), decoder=str(T / 'turbo-decoder.int8.onnx'), tokens=str(T / 'turbo-tokens.txt'), language='hi', task='transcribe', num_threads=2)
res = []
for i, (s, e) in enumerate(segs):
    a = audio[max(0, int((s - 0.15) * 16000)):int((e + 0.15) * 16000)]
    st = rec.create_stream(); st.set_option('max_tokens_per_second', '40'); st.accept_waveform(16000, a); rec.decode_stream(st)
    res.append({'i': i, 's': round(s, 3), 'e': round(e, 3), 'text': st.result.text.strip()})
    print(f'[{i+1}/{len(segs)}] {s:7.2f}-{e:7.2f} {res[-1]["text"]}', flush=True)
(out / 'segments_turbo.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
