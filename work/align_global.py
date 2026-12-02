"""Force-align the creator's own transcript to the audio (banded CTC Viterbi over the whole file).
Output asr/aligned.json: [{"i","w"(original),"s","e","score","blk"}]"""
import json, re, unicodedata
import numpy as np

LAT = {
    'gta': 'जीटीए', '6': 'सिक्स', '13': 'तेरह', '5': 'फाइव', 'gt6': 'जीटीसिक्स', 'pc': 'पीसी', '3d': 'थ्रीडी', '4': 'चार',
    '3-4': 'तीनचार', '2-3': 'दोतीन', 'code': 'कोड', 'character': 'कैरेक्टर', 'game': 'गेम', 'app': 'ऐप', 'repository': 'रिपॉजिटरी',
    'ponytail': 'पोनीटेल', 'cloud': 'क्लॉड', 'chat': 'चैट', 'fix': 'फिक्स', 'step': 'स्टेप', 'walking': 'वॉकिंग', 'style': 'स्टाइल',
    'discussion': 'डिस्कशन', 'object': 'ऑब्जेक्ट', 'bug': 'बग', 'bugs': 'बग्स', 'clone': 'क्लोन', 'ai': 'एआई', 'use': 'यूज',
    'credits': 'क्रेडिट्स', 'github': 'गिटहब', 'install': 'इंस्टॉल', 'chapter': 'चैप्टर', 'wise': 'वाइज', 'prompt': 'प्रॉम्प्ट',
    'models': 'मॉडल्स', 'cube': 'क्यूब', 'curve': 'कर्व', 'quality': 'क्वालिटी', 'notice': 'नोटिस', 'research': 'रिसर्च',
    'fixing': 'फिक्सिंग', 'detail': 'डिटेल', 'plan': 'प्लान', 'copy': 'कॉपी', 'exercise': 'एक्सरसाइज', 'video': 'वीडियो',
    'trend': 'ट्रेंड', 'bonus': 'बोनस', 'point': 'पॉइंट', 'website': 'वेबसाइट', 'security': 'सिक्योरिटी', 'privacy': 'प्राइवेसी',
    'document': 'डॉक्यूमेंट',
}

txt = open('asr/user_transcript.txt', encoding='utf-8').read().split('\n')
ts = re.compile(r'^(\d+):(\d\d)(?:\s*-\s*(\d+):(\d\d))?$')
blocks, cur = [], None
for line in txt:
    line = line.strip()
    m = ts.match(line)
    if m:
        t0 = int(m[1]) * 60 + int(m[2]); t1 = int(m[3]) * 60 + int(m[4]) if m[3] else t0 + 1
        cur = [t0, t1, '']; blocks.append(cur)
    elif cur is not None and line:
        cur[2] += (' ' if cur[2] else '') + line

d = np.load('asr/lp.npz')
lp, tt, cols = d['lp'].astype(np.float64), d['t'], d['cols']
meta = json.load(open('asr/lp_meta.json', encoding='utf-8'))
sym2col = {s: k for k, s in enumerate(meta['syms'])}
T = lp.shape[0]
blank = np.logaddexp(lp[:, 0], lp[:, 1])  # space behaves like blank (optional word gap)

words = []
for bi, (t0, t1, text) in enumerate(blocks):
    for raw in text.split():
        core = raw.strip('।,?!.-…"\'')
        if not core:
            continue
        key = core.lower()
        dev = LAT.get(key, core)
        dev = unicodedata.normalize('NFC', dev)
        chars = [sym2col[c] for c in dev if c in sym2col and sym2col[c] > 1]
        words.append({'w': raw, 'blk': bi, 'chars': chars, 't0': t0, 't1': t1})

ids, owner = [], []
for wi, w in enumerate(words):
    for c in w['chars']:
        ids.append(c); owner.append(wi)
ids = np.array(ids); owner = np.array(owner)
N = len(ids)
S = 2 * N + 1
print('frames', T, 'words', len(words), 'chars', N, flush=True)

# band: each char may only be spoken near its caption block
PAD = 7.0
lo_t = np.array([words[o]['t0'] - PAD for o in owner]); hi_t = np.array([words[o]['t1'] + PAD for o in owner])
lo_f = np.searchsorted(tt, lo_t); hi_f = np.searchsorted(tt, hi_t)
lo = np.zeros(S, dtype=np.int64); hi = np.full(S, T, dtype=np.int64)
lo[1::2] = lo_f; hi[1::2] = hi_f
lo[2::2] = lo_f; hi[2::2] = np.concatenate((hi_f[1:], [T]))
lo[0] = 0; hi[0] = hi_f[0]

tok_state = np.zeros(S, dtype=bool); tok_state[1::2] = True
skip_ok = np.zeros(S, dtype=bool)
skip_ok[3::2] = ids[1:] != ids[:-1]
NEG = -1e30
emit_cols = ids  # column for each token state
prev = np.full(S, NEG); prev[0] = blank[0]; prev[1] = lp[0, ids[0]]
bp = np.zeros((T, S), dtype=np.int8)
ar = np.arange(S)
for t in range(1, T):
    p1 = np.empty(S); p1[0] = NEG; p1[1:] = prev[:-1]
    p2 = np.empty(S); p2[:2] = NEG; p2[2:] = prev[:-2]
    p2 = np.where(skip_ok, p2, NEG)
    cand = np.stack([prev, p1, p2])
    k = cand.argmax(axis=0)
    best = cand[k, ar]
    em = np.empty(S)
    em[0::2] = blank[t]
    em[1::2] = lp[t, emit_cols]
    cur = best + em
    cur[(t < lo) | (t > hi)] = NEG
    bp[t] = k
    prev = cur
    if t % 8000 == 0:
        print('t', t, flush=True)
s = S - 1 if prev[S - 1] >= prev[S - 2] else S - 2
path = np.zeros(T, dtype=np.int64)
for t in range(T - 1, -1, -1):
    path[t] = s
    s -= int(bp[t, s])
first = {}; last = {}; score = {}
for t, st in enumerate(path):
    if st % 2 == 1:
        wi = int(owner[st // 2])
        first.setdefault(wi, t); last[wi] = t
        score.setdefault(wi, []).append(lp[t, ids[st // 2]])
frame = float(np.median(np.diff(tt)))
out = []
for wi, w in enumerate(words):
    if wi in first:
        out.append({'i': wi, 'w': w['w'], 's': round(float(tt[first[wi]]), 3), 'e': round(float(tt[last[wi]]) + frame, 3), 'score': round(float(np.mean(score[wi])), 2), 'blk': w['blk']})
    else:
        out.append({'i': wi, 'w': w['w'], 's': None, 'e': None, 'score': None, 'blk': w['blk']})
json.dump(out, open('asr/aligned.json', 'w'), ensure_ascii=False)
sc = np.array([o['score'] for o in out if o['score'] is not None])
print('aligned', len(sc), 'of', len(out), 'score median', np.median(sc), 'p10', np.percentile(sc, 10), 'final logp', prev.max())
