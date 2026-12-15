"""Segment-level caption timing.

Whisper's Hindi mode was unreliable on this voice, so we use English-mode Whisper
(small) for timing only: each script line (scripts/script.txt) maps to one ASR
segment, and its Hinglish words are placed on that segment's speech envelope
(piecewise-linear char-fraction -> time, taken from the English word timestamps,
so pauses inside a sentence are kept).

usage: python scripts/distribute.py <en_small.json> scripts/script.txt src/data
"""
import json, re, sys

ASR, SCRIPT, OUT = sys.argv[1:4]
segs = json.load(open(ASR))
lines = [l.split('|', 1)[1].strip() for l in open(SCRIPT, encoding='utf-8')
         if re.match(r'^\d\d\|', l)]
assert len(lines) == len(segs), (len(lines), len(segs))

MARK = {'*': 1, '_': 2, '!': 3}


def parse(tok):
    cue = None
    m = re.search(r'@([a-z0-9_]+)', tok)
    if m:
        cue = m.group(1)
        tok = tok[:m.start()] + tok[m.end():]
    k = 0
    if tok and tok[0] in MARK:
        ch = tok[0]
        last = tok.rfind(ch)
        if last > 0:
            k = MARK[ch]
            tok = tok[1:last].replace(ch, '') + tok[last + 1:]
    tok = tok.replace('~', ' ').rstrip(',.')
    return tok, k, cue


ALIAS = {'cloud': 'claude', 'clod': 'claude', 'klog': 'claude', 'anti-gravity': 'anti', 'antigravity': 'anti',
         'hyperframes': 'hyper', 'hyper': 'hyper', 'higgsfield': 'higgs', 'elevenlabs': '11', 'openart': 'open',
         'davinci': 'davinci', 'mp4': 'mp4', 'one-third': 'third'}


def norm(w):
    w = re.sub(r"[^a-z0-9\-]", '', w.lower())
    return ALIAS.get(w, w)


def anchors(seg, words):
    """Monotonic matches between Hinglish tokens and English-mode words (shared English
    words and names), via difflib; returns token index -> English word start."""
    import difflib
    ws = seg.get('words') or []
    en = [norm(w['w']) for w in ws]
    hi = [norm(w['w'].split()[0]) if w['w'] else '' for w in words]
    sm = difflib.SequenceMatcher(None, hi, en, autojunk=False)
    out = {}
    for b in sm.get_matching_blocks():
        for j in range(b.size):
            tok = hi[b.a + j]
            if len(tok) >= 2 and tok not in {'ki', 'ke', 'ko', 'se', 'ka', 'to', 'of', 'a', 'in'}:
                out[b.a + j] = ws[b.b + j]['s']
    return out


caps, cues = [], {}
for seg, line in zip(segs, lines):
    raw = line.split()
    words, pending, brk = [], [], set()
    for t in raw:
        if t.startswith('#'):
            pending.append(t[1:])
            continue
        if t == '|':
            brk.add(len(words))
            continue
        orig = t
        w, k, cue = parse(t)
        words.append({'w': w, 'k': k, 'cue': cue, 'scenes': pending,
                      'stop': bool(re.search(r'[,.?]["\']?$', orig.split('@')[0]) or re.search(r'[,.?]$', orig))})
        pending = []
    lens = [len(w['w']) + 1 for w in words]
    pos = [sum(lens[:i]) for i in range(len(words) + 1)]  # char positions
    anc = anchors(seg, words)
    # anchor list incl. segment edges, kept strictly increasing in time
    pts = [(0, seg['a'])]
    for i in sorted(anc):
        t = anc[i]
        if t > pts[-1][1] + 0.05 and t < seg['b'] - 0.1:
            pts.append((pos[i], t))
    pts.append((pos[-1], seg['b']))

    def at(x):
        for (x0, t0), (x1, t1) in zip(pts, pts[1:]):
            if x0 <= x <= x1:
                return t0 if x1 == x0 else t0 + (t1 - t0) * (x - x0) / (x1 - x0)
        return pts[-1][1]

    for i, w in enumerate(words):
        w['s'] = at(pos[i])
        w['e'] = at(pos[i + 1] - 1)
    # group: <= 6 words, break after punctuation / on long gaps / '|'
    group = []

    def flush():
        if group:
            caps.append({'s': round(group[0]['s'], 3), 'e': round(group[-1]['e'], 3),
                         'words': [{'w': g['w'], 's': round(g['s'], 3), 'e': round(g['e'], 3), 'k': g['k']} for g in group]})
            group.clear()

    for i, w in enumerate(words):
        if group and (len(group) >= 6 or i in brk or w['s'] - group[-1]['e'] > 0.45):
            flush()
        group.append(w)
        if w['stop'] and len(group) >= 2:
            flush()
        if w['cue']:
            cues[w['cue']] = round(w['s'], 3)
        for sc in w['scenes']:
            cues[sc] = round(max(0, w['s'] - 0.1), 3)
    flush()

# avoid 1-word orphan groups: merge into previous if same segment-ish and close
merged = []
for g in caps:
    if merged and len(g['words']) == 1 and g['s'] - merged[-1]['e'] < 0.3 and len(merged[-1]['words']) < 7:
        merged[-1]['words'] += g['words']
        merged[-1]['e'] = g['e']
    else:
        merged.append(g)

json.dump(merged, open(f'{OUT}/captions.json', 'w'), ensure_ascii=False, indent=0)
json.dump(cues, open(f'{OUT}/cues.json', 'w'), indent=1)
print(f'groups {len(merged)}  words {sum(len(g["words"]) for g in merged)}  cues {len(cues)}')
