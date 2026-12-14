"""Transition report: every /cam-* command with its timestamp, so a move can be retimed by name.
  python3 report.py [src=anim]   ->  out/gate3/transition_report.md (or out/final/ for the final)
"""
import os, sys
import animate as an, vfx

HERE = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else 'anim'
out_dir = os.path.join(HERE, 'out', 'gate3' if src == 'anim' else 'final'); os.makedirs(out_dir, exist_ok=True)


def nxt_win(a): return an._win(next(s for s in an.SHOTS if s['a'] == a))


def tc(f): return '%d:%05.2f' % (f // (60 * an.FPS), (f % (60 * an.FPS)) / float(an.FPS))


L = ['# PULSE: transition report', '',
     '30 fps, %d frames, %.2f s. Frame numbers are the arguments of the functions in `camera_moves.py` / `animate.SHOTS`.' % (an.NF, an.NF / float(an.FPS)), '',
     '| Time | Frames | Command | How it joins the next move |', '|---|---|---|---|']
for i, (a, b, cmd) in enumerate(an.PLAN):
    if b in an.KICKS: join = 'pulse-kick at f%d: the beat swings the camera to the next angle (f%d-%d), real motion blur' % (b, b - nxt_win(b)[0], b + nxt_win(b)[1])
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
      '- Hard cuts: none. The four angle changes inside the product moments (f%s) are pulse-kicks: about 4 frames before the beat the camera launches, it is fastest on the beat and eases out over the next 10 frames. It travels on an arc round the product (direction slerp, distance and lens blended geometrically), rolls a few degrees into the swing and back, and the set lights sink and relight with the heartbeat. One bell curve of speed per kick.' % ', '.join(str(k) for k in an.KICKS),
      '- Camera rattle: a small decaying shake (%s) after the trigger thuds and the shockwaves.' % ', '.join('f%d %.2f deg' % kv for kv in sorted(an.SHAKE.items())),
      '- Black to white, f%d-%d: a colour wave that spreads over the body from the light bar. It is rendered in the 3D scene; there is no matte and no cut.' % an.WAVE,
      '- White to red, f%d-%d: whip-spin. From f%d the white set turns red (pillars, rims, backdrop); the camera rolls 180 degrees and the pillar streaks line up on both sides of the seam at f480.' % (an.WHIP[0], an.WHIP[1], an.BLEED[0]),
      '- Red hero to console, f570-630: fly-through over the red controller towards the pulse arch with the console inside it; the set sweeps from red to blue, back first; the camera lands at the orbit\'s own speed.',
      '- Line-up to end card, f%d-%d: glow-morph, a light-bar strip grows into the plate. The plate is 3D; only the text and the fade are added afterwards.' % an.MORPH, '',
      '## VFX (all in the 3D scene, `vfx.py`)', '',
      'Additive emission seen by the camera only: it does not relight the product and casts no shadow.', '',
      '- Shock ring: a light ring that rides the mercury ripple on the floor (%.2f m/s) at %s; the big beats add a fast flash ring.' % (vfx.RIPPLE_SPEED, ', '.join('f%d' % e['f'] for e in vfx.SHOCK)),
      '- Energy ribbons: three spinning ribbons climb round the hero during the colour wave (f%d-%d) and the red reveal (f%d-%d), and round the console as it appears (f%d-%d).' % tuple(v for e in vfx.RIBBON for v in (e['a'], e['b'])),
      '- Sparks: bursts at %s, ballistic with real motion blur.' % ', '.join('f%d (%d)' % (e['f'], e['n']) for e in vfx.SPARK),
      '- Warp streaks: static specks along the fly-through corridor (f%d-%d); the camera speed turns them into streaks.' % vfx.WARP, '',
      '## Finishing pass', '',
      'A soft lens glow (bloom) on the brightest pixels is added after the render; `python3 postfx.py %s --nobloom` removes it without a new render.' % src,
      'The other 2D edit effects (punch flash and RGB split, whip blur, light leak) stay off; `--fx` turns them on.', '']
open(os.path.join(out_dir, 'transition_report.md'), 'w').write('\n'.join(L))
print('wrote', os.path.join(out_dir, 'transition_report.md'))
