# Lists every scene with its output frame range (mirrors src/Main.tsx).  python3 edit/scenes.py [--ends|--mids]
import json, re, sys, math
d = json.load(open('src/data/captions.json')); caps = d['caps']; FPS = 30; TOTAL = round(d['total'] * FPS)
src = open('src/storyboard.ts').read()
story = [(float(a), b) for a, b in re.findall(r"\{i: ([\d.]+), type: '(\w+)'", src)]
def cue(c):
    k = max(0, min(int(math.floor(c)), len(caps) - 1)); cp = caps[k]
    return (cp['s'] + (c - k) * (cp['e'] - cp['s'])) * FPS
starts = [0 if k == 0 else max(0, round(cue(i)) - 3) for k, (i, t) in enumerate(story)]
rows = []
for k, (i, t) in enumerate(story):
    end = starts[k + 1] if k < len(story) - 1 else TOTAL
    rows.append((k, i, t, starts[k], end))
if '--ends' in sys.argv: print(' '.join(str(max(s, e - 4)) for k, i, t, s, e in rows))
elif '--mids' in sys.argv: print(' '.join(str((s + e) // 2) for k, i, t, s, e in rows))
else:
    for k, i, t, s, e in rows: print(f'{k:3d} cap {i:<7} {t:13s} {s:6d}-{e:6d}  {s/30:7.2f}s  dur {(e-s)/30:5.2f}s')
