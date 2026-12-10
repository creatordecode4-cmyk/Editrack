"""Estimate word-level timings from segment timestamps + audio energy.

No speech model is available offline, so each segment's words are spread
over its speech-active time in proportion to their syllable count. Quiet
stretches (pauses) get little weight, so word boundaries fall into them.
Output: src/data/words.json  [{text, start, end, seg}] in seconds.

Optional 4th argument: a display transcript (one line per segment, same
word count per line) whose words replace the timing transcript's words in
the output, e.g. Hinglish captions timed from the Devanagari transcript.
"""
import json, re, subprocess, sys
import numpy as np

AUDIO, TXT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
DISPLAY = open(sys.argv[4], encoding="utf-8").read().strip().splitlines() if len(sys.argv) > 4 else None
SR = 16000
pcm = subprocess.run(["ffmpeg", "-v", "quiet", "-i", AUDIO, "-ac", "1", "-ar", str(SR),
                      "-f", "s16le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
HOP = 160  # 10 ms
rms = np.sqrt(np.convolve(x ** 2, np.ones(400) / 400, "same")[::HOP] + 1e-12)
db = 20 * np.log10(rms)
thr = np.percentile(db, 25) + 6
speech_w = np.where(db > thr, 1.0, 0.12)

def syllables(w):
    if re.search(r"[ऀ-ॿ]", w):
        cons = len(re.findall(r"[क-हक़-य़]", w))
        vows = len(re.findall(r"[अ-औ]", w))
        halant = len(re.findall("्", w))
        return max(1, cons + vows - halant)
    return max(1, len(re.findall(r"[aeiouy]+", w.lower())))

words = []
for si, line in enumerate(open(TXT, encoding="utf-8").read().strip().splitlines()):
    s, e, text = line.split("|", 2)
    s, e = float(s), float(e)
    toks = text.split()
    shown = DISPLAY[si].split() if DISPLAY else toks
    if len(shown) != len(toks):
        sys.exit(f"line {si + 1}: {len(toks)} timing words vs {len(shown)} display words")
    wts = []
    for t in toks:
        w = syllables(t) + 0.5
        if re.search(r"[,.।]$", t):
            w += 0.6  # small trailing pause
        wts.append(w)
    i0, i1 = int(s * 100), int(e * 100)
    sw = speech_w[i0:i1]
    cum_t = np.concatenate([[0], np.cumsum(sw)]) / sw.sum()
    cum_w = np.concatenate([[0], np.cumsum(wts)]) / sum(wts)
    times = s + np.interp(cum_w, cum_t, np.arange(len(cum_t)) / 100)
    for k, t in enumerate(toks):
        words.append({"text": shown[k], "start": round(float(times[k]), 3),
                      "end": round(float(times[k + 1]), 3), "seg": si})
json.dump(words, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(words), "words")
