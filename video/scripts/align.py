"""Align the corrected Roman-Hinglish script to Whisper word timestamps.

Inputs
  - whisper chunks json: {"segs":[{a,b,text}], "words":[{w,s,e,p}]}  (words may be Devanagari / Latin)
  - script.txt: the corrected script. Markup:
        *word*   keyword (accent glow)      _word_  serif emphasis
        !word!   negative (red)             word@cue  named cue (time of this word)
        |        force a caption-group break
        #scene_name  (standalone token) scene-start cue = time of the NEXT word
Method: transliterate Whisper words to Latin, then character-level alignment (difflib) between the
script and the transliteration; each script word gets the time of the Whisper character it maps to.
Outputs src/data/captions.json and src/data/cues.json
"""
import json, re, sys, difflib, unicodedata

ASR, SCRIPT, OUTDIR = sys.argv[1], sys.argv[2], sys.argv[3]

# --- minimal Devanagari -> Latin transliteration (good enough for alignment)
V = {'अ': 'a', 'आ': 'aa', 'इ': 'i', 'ई': 'ee', 'उ': 'u', 'ऊ': 'oo', 'ए': 'e', 'ऐ': 'ai', 'ओ': 'o', 'औ': 'au', 'ऋ': 'ri', 'ऑ': 'o', 'ॲ': 'e'}
M = {'ा': 'a', 'ि': 'i', 'ी': 'ee', 'ु': 'u', 'ू': 'oo', 'े': 'e', 'ै': 'ai', 'ो': 'o', 'ौ': 'au', 'ृ': 'ri', 'ॉ': 'o', 'ॅ': 'e', 'ं': 'n', 'ँ': 'n', 'ः': 'h', '़': ''}
K = {'क': 'k', 'ख': 'kh', 'ग': 'g', 'घ': 'gh', 'ङ': 'n', 'च': 'ch', 'छ': 'chh', 'ज': 'j', 'झ': 'jh', 'ञ': 'n', 'ट': 't', 'ठ': 'th', 'ड': 'd', 'ढ': 'dh', 'ण': 'n',
     'त': 't', 'थ': 'th', 'द': 'd', 'ध': 'dh', 'न': 'n', 'प': 'p', 'फ': 'f', 'ब': 'b', 'भ': 'bh', 'म': 'm', 'य': 'y', 'र': 'r', 'ल': 'l', 'व': 'v', 'श': 'sh', 'ष': 'sh',
     'स': 's', 'ह': 'h', 'क़': 'k', 'ख़': 'kh', 'ग़': 'g', 'ज़': 'z', 'ड़': 'r', 'ढ़': 'rh', 'फ़': 'f'}


def translit(w):
    w = unicodedata.normalize('NFC', w)
    out, i = [], 0
    while i < len(w):
        ch = w[i]
        nxt = w[i + 1] if i + 1 < len(w) else ''
        if nxt == '़' and ch + nxt in K:
            ch = ch + nxt; i += 1; nxt = w[i + 1] if i + 1 < len(w) else ''
        if ch in K:
            out.append(K[ch])
            if nxt == '्':
                i += 2; continue
            if nxt in M:
                out.append(M[nxt]); i += 2; continue
            # inherent 'a' (dropped at word end)
            if i + 1 < len(w):
                out.append('a')
            i += 1; continue
        if ch in V:
            out.append(V[ch])
        elif ch in M:
            out.append(M[ch])
        elif ch.isascii():
            out.append(ch.lower())
        i += 1
    return ''.join(out)


def norm(s):
    s = s.lower()
    s = re.sub(r'[^a-z0-9]', '', s)
    # collapse vowels that transliteration varies on
    s = re.sub(r'(aa|a)', 'a', s); s = re.sub(r'(ee|i)', 'i', s); s = re.sub(r'(oo|u)', 'u', s)
    s = s.replace('w', 'v').replace('z', 'j').replace('ph', 'f').replace('q', 'k').replace('c', 'k')
    return s


asr = json.load(open(ASR))
W = [w for w in asr['words'] if w['w'].strip()]
# whisper char stream with per-char time
wchars, wtimes = [], []
for w in W:
    t = norm(translit(w['w']))
    n = max(1, len(t))
    for k, ch in enumerate(t):
        wchars.append(ch)
        wtimes.append(w['s'] + (w['e'] - w['s']) * k / n)

# parse script
raw = open(SCRIPT).read()
tokens = raw.replace('\n', ' ').split()
words, cues, breaks, pending_scene = [], {}, set(), []
for tok in tokens:
    if tok == '|':
        breaks.add(len(words)); continue
    if tok.startswith('#'):
        pending_scene.append(tok[1:]); continue
    cue = None
    if '@' in tok:
        tok, cue = tok.split('@', 1)
    k = 0
    m = re.match(r'^([*_!])(.+)\1([.,?!…]*)$', tok)
    if m:
        k = {'*': 1, '_': 2, '!': 3}[m.group(1)]
        tok = m.group(2).replace('~', ' ') + m.group(3)
    else:
        tok = tok.replace('~', ' ')
    words.append({'w': tok, 'k': k, 'cue': cue, 'scenes': pending_scene})
    pending_scene = []

schars, sowner = [], []
for i, w in enumerate(words):
    t = norm(w['w'])
    for ch in t:
        schars.append(ch); sowner.append(i)

sm = difflib.SequenceMatcher(None, ''.join(schars), ''.join(wchars), autojunk=False)
s2w = [None] * len(schars)
for a, b, size in sm.get_matching_blocks():
    for j in range(size):
        s2w[a + j] = b + j
# word start time = time of first matched char (interpolate gaps)
first_idx = {}
for ci, wi in enumerate(sowner):
    if wi not in first_idx:
        first_idx[wi] = ci
times = []
for i in range(len(words)):
    ci = first_idx.get(i)
    t = None
    if ci is not None:
        # look ahead within the word for a matched char
        j = ci
        while j < len(schars) and sowner[j] == i and s2w[j] is None:
            j += 1
        if j < len(schars) and sowner[j] == i and s2w[j] is not None:
            t = wtimes[s2w[j]] - (j - ci) * 0.05
    times.append(t)
# fill unknown times by linear interpolation
known = [(i, t) for i, t in enumerate(times) if t is not None]
for i in range(len(times)):
    if times[i] is None:
        prev = max([k for k in known if k[0] < i], default=None, key=lambda x: x[0])
        nxt = min([k for k in known if k[0] > i], default=None, key=lambda x: x[0])
        if prev and nxt:
            times[i] = prev[1] + (nxt[1] - prev[1]) * (i - prev[0]) / (nxt[0] - prev[0])
        elif prev:
            times[i] = prev[1] + 0.3 * (i - prev[0])
        else:
            times[i] = nxt[1] - 0.3 * (nxt[0] - i)
# monotonic
for i in range(1, len(times)):
    times[i] = max(times[i], times[i - 1] + 0.06)
ends = [times[i + 1] - 0.02 for i in range(len(times) - 1)] + [times[-1] + 0.6]

# groups: break on '|', on pause > 0.45 s, on sentence punctuation, or at 7 words
groups, cur = [], []
for i, w in enumerate(words):
    if cur and (i in breaks or times[i] - ends[i - 1] > 0.45 or len(cur) >= 7):
        groups.append(cur); cur = []
    cur.append(i)
    if re.search(r'[.?!]$', w['w']) and len(cur) >= 2:
        groups.append(cur); cur = []
if cur:
    groups.append(cur)
caps = []
for g in groups:
    caps.append({'s': round(times[g[0]], 3), 'e': round(ends[g[-1]], 3),
                 'words': [{'w': words[i]['w'], 's': round(times[i], 3), 'e': round(ends[i], 3), 'k': words[i]['k']} for i in g]})
for i, w in enumerate(words):
    if w['cue']:
        cues[w['cue']] = round(times[i], 3)
    for sc in w['scenes']:
        cues[sc] = round(times[i] - 0.1, 3)
json.dump(caps, open(f'{OUTDIR}/captions.json', 'w'), ensure_ascii=False, indent=0)
json.dump(cues, open(f'{OUTDIR}/cues.json', 'w'), indent=1)
matched = sum(1 for x in s2w if x is not None) / max(1, len(s2w))
print(f'words {len(words)}  groups {len(caps)}  cues {len(cues)}  char-match {matched:.0%}')
