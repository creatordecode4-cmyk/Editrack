# PULSE: transition report

30 fps, 900 frames, 30.00 s. Frame numbers are the arguments of the functions in `camera_moves.py` / `animate.SHOTS`.

| Time | Frames | Command | How it joins the next move |
|---|---|---|---|
| 0:00.00 - 0:03.00 | 0 - 90 | `/cam-pullback-open` | hard cut at f90 (same product, new angle) |
| 0:03.00 - 0:04.50 | 90 - 135 | `/cam-multi-angle A: macro touchpad (pulse-cut in)` | hard cut at f135 (same product, new angle) |
| 0:04.50 - 0:06.00 | 135 - 180 | `/cam-multi-angle B: front 1.6x (pulse-cut in)` | hard cut at f180 (same product, new angle) |
| 0:06.00 - 0:08.00 | 180 - 240 | `/cam-multi-angle C: wide, other side, R2 press (pulse-cut in)` | continuous camera, speed matched |
| 0:08.00 - 0:13.00 | 240 - 390 | `/cam-arc-dolly + in-scene colour wave from the light bar black -> white (244-302)` | hard cut at f390 (same product, new angle) |
| 0:13.00 - 0:15.00 | 390 - 450 | `/cam-cutaway (pulse-cut in)` | continuous camera, speed matched |
| 0:15.00 - 0:17.00 | 450 - 510 | `/cam-whip-spin white -> cosmic red, 180 deg roll through the pillar streaks` | whip seam at f480, hidden in the motion blur |
| 0:17.00 - 0:19.00 | 510 - 570 | `/cam-arc-dolly low-angle hero` | continuous camera, speed matched |
| 0:19.00 - 0:21.00 | 570 - 630 | `/cam-fly-through over the red controller into the pulse arch` | continuous camera, speed matched |
| 0:21.00 - 0:26.00 | 630 - 780 | `/cam-tilt-orbit` | continuous camera, speed matched |
| 0:26.00 - 0:30.00 | 780 - 900 | `/cam-glow-morph -> end card` | fade to black f880-899 |

## Pulse

One function, `animate.pulse(f)`, drives the light-bar emission, the trigger depth, the camera push, the fog and the floor ripples.
Beats (frames): 0, 30, 60, 90, 135, 180, 240, 270, 300, 330, 360, 390, 420, 450, 480, 510, 540, 570, 600, 630, 660, 690, 720, 750, 780, 810, 840, 870.
Big beats: f240 x1.5, f480 x1.4, f720 x2.4, f870 x1.2.

## Background

One set for all three layers: a ring of 44 thin light pillars and a half ring (the pulse arch) on the floor behind the hero and the console; the mirror floor completes it to a full ring.
On every beat a bright front runs round the pillar ring from the arch outwards (`animate.bg_look`). Camera and reflection rays only: the set does not relight the product.

## Scene changes

- Hard cuts: f90 (0:03.00), f135 (0:04.50), f180 (0:06.00), f390 (0:13.00). All four are inside one product moment (multi-angle coverage), not scene changes.
  Each is a pulse-cut: the set lights fall in the 3 frames before the cut, only the light bar keeps glowing, and the heartbeat on the cut relights the new angle. Rendered in the scene.
- Black to white, f244-302: a colour wave that spreads over the body from the light bar. It is rendered in the 3D scene; there is no matte and no cut.
- White to red, f450-510: whip-spin. From f454 the white set turns red (pillars, rims, backdrop); the camera rolls 180 degrees and the pillar streaks line up on both sides of the seam at f480.
- Red hero to console, f570-630: fly-through over the red controller towards the pulse arch with the console inside it; the set sweeps from red to blue, back first; the camera lands at the orbit's own speed.
- Line-up to end card, f780-900: glow-morph, a light-bar strip grows into the plate. The plate is 3D; only the text and the fade are added afterwards.

2D edit effects (punch-cut flash and RGB split, whip blur, light leak) are off. `python3 postfx.py anim --fx` turns them on without a new render.
