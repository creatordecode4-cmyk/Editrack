# Aloe gel cream ad: 60 s, 16:9, fully in code

Status: **still-test stage** (5 test frames per scene). Full renders start only after approval.

## Changes from the original brief (client requests during the session)
1. **Format 16:9**, 1920x1080 (was 9:16). Hero on a third via camera shift; text on the free side.
   Safe zones kept: nothing important in the top 15 % or bottom 20 %.
2. **Bright look** from the client's reference image: an airy sage-green studio, the jar on a podium,
   a crown water splash, flying aloe pieces and gel cubes, droplets, a wet mirror floor and a blurred foreground leaf.
   Only the style is borrowed. No third-party brand, logo or watermark from the reference is used.
3. **Palette** in the bright look: sage tints of the deep green #0B2A1C carry the 60 %
   (`sage #94BA80`, `sage_light #C8E0B4`, `sage_dark #4F7146`); lime gel #B6FF3B 30 %; gold #D4A24C 10 %
   (jar lid, light strip, hairline under the logo, dust, glints). Ice #BFE9F5 only in scene 5.
4. **Text colour**: deep green #0B2A1C with a soft light-and-gold halo. Gold text on a light
   sage background is too low in contrast to read on a phone. Gold is kept for the logo hairline and the glow.
   One line in `EndCard.tsx` changes it back to gold if preferred.

## Files
```
scripts/lib.py          shared: render setup, palette, materials (stone, gel, glass, gold, floors, leaf,
                        water, frost), studio rig, mist cube, particles, aloe leaf, jar, splash, flyers
scripts/scene_01.py ... scene_08.py   one Blender scene each (scene 8 = jar plate for the end card)
scripts/render_all.sh   final renders, resumable
renders/sceneXX/####.png  PNG sequences (git-ignored); renders/stills = test frames; renders/cache = baked stone maps
remotion/src/           AloeAd.tsx (assembly), timeline.ts (scenes, transitions, lines, VO slot),
                        components/Transitions.tsx, GlowLine.tsx, EndCard.tsx, Finish.tsx, theme.ts
out/ad_60s.mp4          final export
docs/VO_NOTES.md        where VO goes, per beat
```

## Shot list (30 fps, each Blender clip has 6 handle frames on both sides for the transitions)
| # | Time | Content | Camera |
|---|---|---|---|
| 1 | 0-5 s | Pale sage stone slab, dry cracks with a faint gold glow | slow push-in to the hero crack junction, 6 deg orbit |
| 2 | 5-12 s | Clear lime gel spreads, cracks turn gold to green under it; ground mist | 10 deg orbit |
| 3 | 12-20 s | Aloe rosette, big soft light circle behind, droplets, floating aloe pieces and gel cubes | lateral dolly, 12 deg |
| 4 | 20-28 s | Cut leaf with a glowing gel bead, clean gradient, backlight only (held, cleanest frame) | 5 % push, 5 deg |
| 5 | 28-36 s | Frost forms on the leaf; background sage to ice to sage | 12 deg orbit |
| 6 | 36-46 s | Jar forms on a sage podium (bottom-to-top dissolve, lime edge); slow-motion crown splash at 3.6 s; green and gold light strips; wet mirror floor | 10 deg orbit + push |
| 7 | 46-53 s | Calm water ripples around the jar on dark wet slate, blurred aloe behind, floor mist | 8 deg orbit |
| 8 | 53-60 s | End card: Blender jar plate + Remotion gradient, glow, logo (right third) | jar turns 12 deg |

Gel emission is animated 0.5 to 3 in every gel shot. It drives a glowing volume inside the gel, so thick gel glows more than thin gel.

## Transitions (Remotion, motion-blurred with 8 sub-frames on a 180-degree shutter, smootherstep easing)
| At | Frames | Command | Direction |
|---|---|---|---|
| 0:05 | 12 | fly-through into the crack, lime glow | forward |
| 0:12 | 12 | glow morph: gel glow swells, condenses into the light circle | expand, then settle up-right |
| 0:20 | 12 | push-window: leaf pushes through a dark-green gap | forward |
| 0:28 | 10 | whip-pan with an ice light leak | right to left |
| 0:36 | 12 | tilt-orbit down onto the jar | downward |
| 0:46 | 10 | whip-spin through the floor | clockwise roll |
| 0:53 | 12 | carry-through with a gold light leak | left |

## On-screen text (max 4 words, no claims)
"Born from aloe." 0:13.3-0:18.7 / "Glow from within." 0:22-0:26.7 / "A cool ritual." 0:29.3-0:34.7 /
"Your daily calm." 0:47-0:52. Logo + "Aloe Vera Gel Cream" on the end card only.

## Audio
Silent. Exported with an empty stereo AAC track (audio-ready). VO slot: `VO_SRC` in `timeline.ts`, see `docs/VO_NOTES.md`.

## Render budget (this machine: 4 CPU cores, no GPU, Cycles CPU + OIDN denoise)
Measured on the test frames, see the table in the chat reply. The plan is to render at 960x540 with 32 samples
(about 0.5 to 1.5 min per frame), denoise, then upscale 2x to 1080p in the assembly. That's about 1,900 frames,
roughly 13-17 h of CPU time. Full 1920x1080 at 64 samples would be about 4-5x longer (about 2.5-3 days).
