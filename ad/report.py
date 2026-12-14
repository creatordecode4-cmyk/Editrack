"""Transition report: every /cam-* command with its timestamp, so a move can be retimed by name.
  python3 report.py [src=anim]   ->  out/gate3/transition_report.md (or out/final/ for the final)
"""
import os, sys
import animate as an

HERE = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else 'anim'
out_dir = os.path.join(HERE, 'out', 'gate3' if src == 'anim' else 'final'); os.makedirs(out_dir, exist_ok=True)


def tc(f): return '%d:%05.2f' % (f // (60 * an.FPS), (f % (60 * an.FPS)) / float(an.FPS))


L = ['# PULSE: transition report', '',
     '30 fps, %d frames, %.2f s. Frame numbers are the arguments of the functions in `camera_moves.py` / `animate.SHOTS`.' % (an.NF, an.NF / float(an.FPS)), '',
     '| Time | Frames | Command | How it joins the next move |', '|---|---|---|---|']
for i, (a, b, cmd) in enumerate(an.PLAN):
    if b in an.CUTS: join = 'hard cut at f%d (same product, new angle)' % b
    elif b == 480 or (a, b) == an.WHIP: join = 'whip seam at f480, hidden in the motion blur'
    elif b >= an.NF: join = 'fade to black f880-899'
    else: join = 'continuous camera, speed matched'
    L.append('| %s - %s | %d - %d | `%s` | %s |' % (tc(a), tc(b), a, b, cmd.replace('  ', ' '), join))
L += ['', '## Pulse', '',
      'One function, `animate.pulse(f)`, drives the light-bar emission, the trigger depth, the camera push, the fog and the floor ripples.',
      'Beats (frames): ' + ', '.join(str(b) for b in an.BEATS) + '.',
      'Big beats: ' + ', '.join('f%d x%.1f' % (k, v) for k, v in sorted(an.BEAT_AMP.items())) + '.', '',
      '## Background', '',
      'One set for all three layers: a ring of %d thin light pillars and a half ring (the pulse arch) on the floor behind the hero and the console; the mirror floor completes it to a full ring.' % 44,
      'On every beat a bright front runs round the pillar ring from the arch outwards (`animate.bg_look`). Camera and reflection rays only: the set does not relight the product.', '',
      '## Scene changes', '',
      '- Hard cuts: %s. All four are inside one product moment (multi-angle coverage), not scene changes.' % ', '.join('f%d (%s)' % (c, tc(c)) for c in an.CUTS),
      '  Each is a pulse-cut: the set lights fall in the 3 frames before the cut, only the light bar keeps glowing, and the heartbeat on the cut relights the new angle. Rendered in the scene.',
      '- Black to white, f%d-%d: a colour wave that spreads over the body from the light bar. It is rendered in the 3D scene; there is no matte and no cut.' % an.WAVE,
      '- White to red, f%d-%d: whip-spin. From f%d the white set turns red (pillars, rims, backdrop); the camera rolls 180 degrees and the pillar streaks line up on both sides of the seam at f480.' % (an.WHIP[0], an.WHIP[1], an.BLEED[0]),
      '- Red hero to console, f570-630: fly-through over the red controller towards the pulse arch with the console inside it; the set sweeps from red to blue, back first; the camera lands at the orbit\'s own speed.',
      '- Line-up to end card, f%d-%d: glow-morph, a light-bar strip grows into the plate. The plate is 3D; only the text and the fade are added afterwards.' % an.MORPH, '',
      '2D edit effects (punch-cut flash and RGB split, whip blur, light leak) are off. `python3 postfx.py %s --fx` turns them on without a new render.' % src, '']
open(os.path.join(out_dir, 'transition_report.md'), 'w').write('\n'.join(L))
print('wrote', os.path.join(out_dir, 'transition_report.md'))
