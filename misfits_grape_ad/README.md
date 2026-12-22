# Misfits "Mr. Ruckus - Grape" - 38 s CGI product film

A 38.0 second, 16:9, 24 fps product commercial for a 250 ml slim can, built entirely from Python:
Blender (`bpy`, Cycles) for the 3D, Pillow for the text pass, Mixkit sound effects mixed with numpy for the effects track, and ffmpeg for finishing.
Nothing is modelled or keyed by hand, so every frame can be rebuilt from this folder.

## What is in `output/`

| File | What it is |
|---|---|
| `misfits_grape_ad_1080p.mp4` | master with supers, silent, H.264 yuv420p, 1920x1080, 24 fps |
| `misfits_grape_ad_clean_no_text.mp4` | same picture without any text |
| `ad_with_sfx.mp4` | master plus an effects track built from Mixkit sound effects (no music) |
| `ad_with_music.mp4` | master plus music (Mixkit, "Sense" by Diego Nava) and the effects track, -16.5 LUFS |
| `ad_with_vo.mp4` | master plus female voice-over (script version 3), music and the effects track |
| `sfx.wav`, `music_sfx.wav`, `vo.wav`, `vo_music_sfx.wav` | stems: effects, effects + music, voice only, full mix (48 kHz stereo) |
| `animatic_480x270_12fps.mp4` | grey-material animatic used to lock timing and framing |
| `stills/shotN_hero.png` | one frame per shot from the master |
| `stills/final_contact_sheet.jpg` | one frame per second of the master |
| `stills/gate2_can_vs_reference.jpg` | the CG can next to the reference photo |
| `stills/lookdev_*` | look-development stills rendered natively at 1920x1080, 64 samples |

Other files: `copy.json` (all on-screen copy), `sound_cues.md` / `sound_events.json` (every sound cue with its frame),
`render_config.json` (final render settings).

## Environment this was built in

- `bpy` 5.3.1 (the Blender Python module from PyPI) on Python 3.13, headless. There is no `blender` binary here.
- 4 CPU cores, 15 GB RAM, **no GPU**: Cycles runs on the CPU with OpenImageDenoise.
- ffmpeg / ffprobe, Pillow, numpy, OpenCV.
- `download.blender.org` and the Poly Haven API are blocked by the network policy of this environment, so
  **every asset is procedural** (no HDRIs, no scanned models, no downloaded textures).

The scripts branch on the Blender version where the API differs (slotted actions / `fcurve_ensure_for_datablock`,
geometry-nodes modifier inputs, compositor node group, Principled socket names).

## Re-render commands

Run everything from this folder.

```bash
pip install bpy pillow numpy opencv-python-headless        # once

# 0. label texture. Uses assets/label_flat.png if you add one, otherwise crops assets/can_reference.png.
#    Optional: without it the committed assets/label_from_crop_4k.png is used.
python3 scripts/make_label.py

# 1. gate stills of the can asset (front / three-quarter / macro)
python3 scripts/test_can.py front 720 64

# 2. grey animatic of any shot (480x270, every 2nd frame)
python3 scripts/render_shot.py --shot 3 --mode clay

# 3. one look-dev still at full quality
python3 scripts/render_shot.py --shot 6 --mode still --frame 575 --res 1920x1080 --samples 64

# 4. the whole film as resumable PNG sequences in render/final/shotN/  (settings from render_config.json)
python3 scripts/render_all.py                 # 4 single-thread workers; re-run to resume
python3 scripts/render_shot.py --shot 5 --mode final --frames 385-528      # or one shot / range by hand

# 5. text pass, sound cues, effects track
python3 scripts/overlay_text.py               # copy.json -> render/overlay/oXXXX.png
python3 scripts/export_events.py              # -> sound_events.json, sound_cues.md
python3 scripts/fetch_mixkit.py               # Mixkit samples -> work/mixkit/ (not committed, see mixkit_manifest.json)
python3 scripts/make_sfx_mixkit.py            # -> output/sfx.wav
# no network? python3 scripts/make_sfx.py builds a fully synthesised track instead (same cues, same file name)
python3 scripts/make_music_mix.py             # music under the effects -> output/music_sfx.wav, output/ad_with_music.mp4 (run after step 6)
python3 scripts/make_vo_premium.py            # vo_script.json + assets/vo_premium/*.mp3 -> output/vo.wav (recorded female voice)
# free fallback voice instead: pip install kokoro-onnx && python3 scripts/make_vo.py   (same script, same output name)
python3 scripts/make_music_mix.py --vo        # voice + music + effects -> output/ad_with_vo.mp4

# 6. finishing: light sharpen, small grade, text, fine grain, 12-frame fade, phone-safe H.264 (High, level 4.1,
#    CRF 18), ffprobe check, contact sheet. Step 4 writes to render/final by default; the delivered film was
#    rendered with `--out render/final_1080`, so it is assembled from there.
python3 scripts/assemble.py --src render/final_1080
```

`render_config.json` holds the delivered settings: native 1920x1080, 16 samples (24 in shot 6, 48 in shot 7) with
the denoiser, 8 bounces, apertures stopped down 2.5x for deeper focus, a 0.25 shutter for less motion blur, and no
lens distortion or dispersion. On a GPU machine raise `samples` to 128 and `noise` to 0.02 and run steps 4-6 again.
The earlier, faster 1280x720 settings are `{"res": [1280, 720], "samples": 16, "noise": 0.05, "bounces": 8}`.

## Changing the copy

Edit `copy.json`, then run steps 5 and 6 (no 3D re-render needed).

- `FIBRE_LINE` (default `"7 G PREBIOTIC FIBRE"`) is the super in shot 5.
- `SUGAR_LINE` is empty by default. If you set it to `"0 G ADDED SUGAR"`, the line
  `"Contains naturally occurring sugars"` is shown under it for the same frames. The script enforces this.
- `overlay_text.py` refuses to build if a line contains wording the brief rules out ("zero sugar", "no sugar",
  "high fibre", "healthy", "gut friendly", "natural", "naturally sweetened", vitamin / immunity / digestion claims,
  "real grape juice", "made with real fruit") or if a super is longer than four words.
- No MISFITS logo is typeset anywhere. The band above the end line is left clear for the real wordmark asset.

## How the film is put together

```
scripts/
  make_label.py      label texture from the reference crop (un-wrap, flatten light, remove baked drops, EDSR x4)
  test_can.py        gate stills of the can asset
  render_shot.py     build + render one shot (final / clay / still)
  render_all.py      resumable multi-worker driver
  overlay_text.py    Pillow text pass (two animation styles)
  export_events.py   animation events -> sound cue sheet
  fetch_mixkit.py    downloads the Mixkit sound effects listed in mixkit_manifest.json
  make_sfx_mixkit.py effects track from the Mixkit samples, placed by sound_events.json
  make_sfx.py        fallback: numpy effects synthesis, no samples
  make_music_mix.py  lines the music's beat grid up with the cuts, mixes it under the effects, muxes ad_with_music.mp4
  make_vo_premium.py voice track from the recorded lines in assets/vo_premium/, cut and placed by vo_script.json
  make_vo.py         free fallback voice: Kokoro text-to-speech from the same script (downloads the model to work/tts/)
  assemble.py        ffmpeg finishing + verification
  lib/
    common.py        scene helpers, baking, easing, version shims
    can.py           the can: lathe body in three ring sections, lid, score, rivet, tab, condensation (geometry nodes)
    props.py         grapes, halves, bunch, chicory flower + root, lemon wedge
    diorama.py       wet stone, mossy rocks, pebbles, plants, still water with ripple normals, fog cards
    fx.py            clock (time-warp), ballistic droplets, splash crown, liquid / bubble / mist materials
    lighting.py      key / strip / rim rig, dusk gradient world with leaf-shadow gobo, camera with depth of field
    render.py        Cycles + AgX setup, compositor (bloom, vignette; lens distortion and dispersion are available but set to 0), frame writer
    shots.py         the eight shots
```

All animation is baked from Python functions of the frame number (one key per frame), so timing is exact and
repeatable. Effects that need time (droplets, the crown, bubbles) read a "clock" object, which is how the slow motion
in shot 6 is done without a fluid simulation.

## Honest notes

- **The label is a crop of the reference photo**, not flat artwork. See the final report in the hand-over message
  and `scripts/make_label.py`. It covers the front 148 degrees; the back is plain label purple, and every camera
  stays within 50 degrees of the front (the ring spin in shot 3 is the one place the plain back is seen, in motion).
- The 3D frames are rendered natively at 1920x1080 (no upscale) with 16 samples (shot 6: 24, shot 7: 48) and the
  OpenImageDenoise denoiser. That is still a low sample count: fine texture is partly reconstructed by the denoiser.
  Focus is deeper and motion blur shorter than in the first 720p version, and lens distortion and dispersion are
  off, so the picture is sharp edge to edge. Fast movers (falling grapes, the can dropping in at the start of shot 8)
  still carry motion blur. There is no 4K version.
- Measured final render: 912 frames, about 77 CPU-hours, about 19 hours of wall time on 4 CPU cores (4 single-thread
  workers) in 13 resumable runs. Per frame on one core: shot 7 about 2 minutes, most shots 4-6 minutes, shot 6 about
  9 minutes (splash peak frames 12-15 minutes). The first 720p version took about 5.8 hours.
- Finishing adds a light sharpen (`unsharp=5:5:0.30`), a small grade (`eq=contrast=1.06:saturation=1.18`) and fine
  grain (`--grain 3`). Encode is libx264 preset slow, CRF 18, High profile, level 4.1, 4 reference frames, peaks
  capped at 16 Mbit/s, yuv420p, bt709 tags, faststart, so phone hardware decoders play it; each film is about 60 MB.
- The macro in shot 4 is limited by the label source (a crop of the reference photo): the droplets and the can are
  sharp, the printed artwork is soft at that zoom. Only the original label print file would fix that.
- In shot 6 the back lights run at 25 % (key at 55 %) until the cut to the wide, because the close-up looks straight
  down onto the bare lid and the full rim light clipped it to white.
- The effects track uses 28 sounds from mixkit.co (list and what each is used for: `mixkit_manifest.json`), under the
  Mixkit Sound Effects Free License: free for commercial use, no attribution needed, but the files may not be
  redistributed on their own, so the raw samples are downloaded by `scripts/fetch_mixkit.py` and are not in this repo.
  The sounds were chosen by title and by measuring their waveforms, and placed to the frame; nobody has listened to
  the mix yet, so levels are a first pass.
- The music is "Sense" by Diego Nava from mixkit.co (Mixkit Stock Music Free License). It is free for online ads,
  social posts and YouTube, but that licence does NOT cover TV or radio broadcast, CDs/DVDs or video games; a
  broadcast version needs a different track or a paid licence. The track is 120.00 BPM and every cut in the film
  is on a whole second, so the cuts land on beats without any time-stretching: the beat enters on the cut to shot 2,
  the track's own breakdown sits under the tab lift and the crack, and its real last bar ends under the end card.
  Like the effects, it was chosen and placed by measurement, not by ear. The original brief said no music; it was
  added later on request, and `ad_with_sfx.mp4` is still the music-free version.
- The voice-over (`vo_script.json`, version 3: 7 lines, 33 words, speaking for 14.7 of the 38 s) is a synthetic
  voice, not a human recording: the paid text-to-speech voice "Laura" (American English, female) from the vidIQ
  voiceover tool, generated once and kept in `assets/vo_premium/` (one MP3 per line). The script is cut down to the
  main points only: hook, flavour, character, the one number, the fizz, the attitude, the end line; shot 2 has no
  voice so the beat drop and the grape rain carry it. The recordings are used almost as delivered (rumble filter,
  level match, short fades); two lines are cut at their pause so the words sit on the supers, and "But make it
  misfit" ends 0.26 s before the snap hit. It follows the same claims rules as the on-screen copy: the only product
  fact spoken is "seven grams of prebiotic fibre", and the on-pack line is read once, word for word, over the end
  card. Measured: voice about 12 dB above the ducked music and effects, full mix -16.6 LUFS. Nobody has listened to
  it yet, and there is no Indian-English voice in that tool's list; if the accent matters, record a human or use
  another voice with the same script. `scripts/make_vo.py` is the free local fallback (Kokoro); script versions 1
  and 2 are in git history. Changing a line's text means recording that line again.
- Liquid, fizz and bubbles are faked (parametric sheet + ballistic instances), there is no fluid simulation.
- Whole grapes are flavour imagery only. The drink contains natural grape flavour, not grape juice, and no copy
  says otherwise.
