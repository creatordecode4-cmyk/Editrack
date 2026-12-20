"""Build every shot (no rendering) and export the animation events that drive sound:
   sound_events.json  (machine readable, used by scripts/make_sfx.py)
   sound_cues.md      (human readable cue sheet, every cue with its frame and time)
Usage: python3 scripts/export_events.py
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib.common import P, FPS, SHOTS
from lib import shots as SH

NAMES = {1: 'Hook', 2: 'Grape rain', 3: 'Ring spin', 4: 'Macro label', 5: 'Ingredient orbit', 6: 'Crack',
         7: 'Bubble world', 8: 'Lockup'}
events = []
for s in range(1, 9):
    x = SH.BUILDERS[s]()
    events.append(dict(frame=SHOTS[s][0], shot=s, cue='cut', note='cut to shot %d: %s' % (s, NAMES[s])))
    for f, cue, note in x.events:
        events.append(dict(frame=int(f), shot=s, cue=cue, note=note))
    for f in SH.INNER_CUTS.get(s, []):
        events.append(dict(frame=f, shot=s, cue='inner_cut', note='cut inside shot %d' % s))
# text events come from copy.json
cfg = json.load(open(P('copy.json')))
for sp in cfg['supers']:
    txt = sp['text'].replace('{FIBRE_LINE}', cfg['FIBRE_LINE'])
    events.append(dict(frame=sp['in'], shot=sp['shot'], cue='super_in', note='super "%s" slides in' % txt))
e = cfg['end_card']
events.append(dict(frame=e['in'], shot=8, cue='endline_in', note='end line "%s" fades up' % e['line']))
events.append(dict(frame=901, shot=8, cue='fade_out', note='picture fades to black over the last 12 frames'))
events.sort(key=lambda d: (d['frame'], d['cue']))
json.dump(dict(fps=FPS, total_frames=912, events=events), open(P('sound_events.json'), 'w'), indent=1)

lines = ['# Sound cues - Misfits Mr. Ruckus Grape, 38 s film', '',
         'Frames are 1-based at 24 fps. The master (`output/misfits_grape_ad_1080p.mp4`) is silent by design; '
         '`output/ad_with_sfx.mp4` carries an effects pass built from this same list with Mixkit sound effects '
         '(`scripts/make_sfx_mixkit.py`, sources in `mixkit_manifest.json`). No music is included. A sound designer should treat every row as a hit point.', '']
for s in range(1, 9):
    f0, f1 = SHOTS[s]
    lines += ['## Shot %d - %s  (frames %d-%d, %.2f-%.2f s)' % (s, NAMES[s], f0, f1, (f0 - 1) / FPS, f1 / FPS), '',
              '| Frame | Time (s) | Cue | Note |', '|---:|---:|---|---|']
    # collapse the many identical grape bounces into readable rows
    for d in [d for d in events if d['shot'] == s]:
        lines.append('| %d | %.2f | `%s` | %s |' % (d['frame'], (d['frame'] - 1) / FPS, d['cue'], d['note']))
    lines.append('')
lines += ['## Beds (continuous)', '',
          '| From | To | Bed |', '|---:|---:|---|',
          '| 1 | 648 | quiet dusk room tone: soft air, very light water lap |',
          '| 169 | 237 | ring whirr rising in pitch to the snap |',
          '| 385 | 528 | airy float pad under the ingredient orbit (no melody) |',
          '| 548 | 648 | fizz tail after the crack, pitched down as the picture goes slow-motion |',
          '| 649 | 744 | muffled underwater bubble bed |',
          '| 745 | 900 | dusk room tone returns, fades with picture |', '']
open(P('sound_cues.md'), 'w').write('\n'.join(lines))
print('wrote sound_events.json (%d events) and sound_cues.md' % len(events))
