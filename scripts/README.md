# NECTARA "Rewind to the flower" - 30 s product ad (headless Blender / bpy)

All scenes are built procedurally by the scripts in this folder (no downloaded models or HDRIs).
Scale: 1 Blender unit = 10 cm. Engine: Cycles + OpenImageDenoise, Filmic view transform.

| File | What it does |
|---|---|
| `common.py` | render setup, node helper, materials (honey, glass, wax, paper, wood, travertine), lights, camera + hand-held shake, easing |
| `assets.py` | jar, label patch, lid, dipper, honey strand/drop profiles, slab, daisy (with line-art -> 3D wipe shader), bee (hair fuzz, wings), honeycomb chunks |
| `textures.py` | PIL-generated label ("NECTARA / Raw Wildflower Honey - 500 g") and meadow backplate |
| `s12_drop.py` | scenes 1-2, frames 0-215: drop falls, freezes, rewinds up the dipper and into the jar |
| `s3_tunnel.py` | scene 3, frames 216-335: geometry-nodes honeycomb tunnel fly-through |
| `s4_flower.py` | scene 4, frames 336-455: ink daisies turn real, bee lands (time still running backwards) |
| `s67_jar.py` | scene 6 (528-647) jar landing + honey crown, scene 7 (648-719) end card (`--plate`, `--border`); `--box` renders a native-1080p inset of the jar for scene 6 |
| `post.py` | edit: frame map, scene 5 freeze + fast-forward montage, transitions, upscale + detail sharpening, native-resolution jar inset, bloom, vignette, grain, titles, H.264 encode, contact sheet, cue sheet, QC |
| `render_all.sh` | renders every scene in order; re-running resumes where it stopped |

```
python3 scripts/textures.py                      # label + meadow textures
python3 scripts/s4_flower.py -- --frames 336,396,455 --scale 50 --samples 20 --out output/test   # 3 test frames
bash scripts/render_all.sh                       # full render (CPU budget: 960x540, 12-14 spp + denoise)
python3 scripts/s67_jar.py -- --frames 540-647 --samples 12 --out output/frames/s6 --box 0.39,0.70,0.28,0.78   # jar + label again at native 1080p
SCALE=100 S_A=128 S_B=128 bash scripts/render_all.sh   # same film at native 1080p / 128 spp on a GPU box
python3 scripts/post.py --encode --sheet --cues --qc   # -> output/nectara_ad_30s.mp4 and friends
```
Every scene script accepts `--save` to write its `.blend` into `blend/`.

Picture resolution: scenes 1-6 are rendered at 960x540 and upscaled to 1080p with detail sharpening; in the product shot
(22.5-27 s) the jar, lid and label are rendered a second time at native 1080p and laid over the upscaled frame, and the
end card is native 1080p.

## Deliverables

| File | What |
|---|---|
| `output/nectara_ad_30s.mp4` | Master, H.264 CRF 16, 1920x1080, 24 fps, 720 frames (132 MB, not in git: over the 100 MB file limit) |
| `output/nectara_ad_30s_web.mp4` | Same picture re-encoded at CRF 19 for sharing and review |
| `output/nectara_contact_sheet.jpg` | One frame per scene plus the palette |
| `output/sound_cue_sheet.md` / `.csv` | Sound-design timing sheet (no music generated) |
| `output/qc_report.txt` | Frame count, black-frame and luma checks |
| `output/nectara_ad_30s_sound.mp4` | Master picture + music + sound design + voice-over (AAC 320k); 128 MB, not in git |
| `output/nectara_ad_30s_sound_web.mp4` | Web copy with music, sound design and voice-over (28 MB) |
| `output/nectara_sound_mix.wav` | The stereo sound mix (music + effects + voice) on its own (48 kHz / 24 bit) |
| `output/sound_cue_sheet_mixed.md` | Voice-over script with timings, and every sound as mixed: time, frame, layer, source |
| `audio/vo/vo_*.wav` | The six generated voice-over lines (24 kHz mono) |
| `output/sound_sources_mixkit.md` | Mixkit music and effects used, with their licence notes |

## Sound design

`scripts/sound_design.py --fetch --mix --mux` downloads the Mixkit sound effects into `audio/mixkit/` and the music track
into `audio/mixkit_music/` (both git-ignored: the Mixkit licences do not allow passing the raw files on), builds the mix
and puts it on the video.

- **Effects:** real recordings at natural pitch, no tape effects.
- **Music:** "Our Journey" by Michael Ramir C. (Mixkit music #1073, 120 BPM). The ad cuts are on whole seconds, so every
  cut is on a beat: quiet intro 0-3 s, silence on "Wait.", intro again from 4 s, the fuller section at 14 s (meadow),
  silence 19-22 s (freeze + fast-forward), full section on the flash at 22 s, the track's own last chord at 29 s.
  Mixkit Stock Music Free License: online ads, social video and YouTube are allowed; TV/radio broadcast, CD/DVD and
  video games are not, and the track may not be registered with a Content ID service.
- **Voice-over:** a female voice says six short lines, only where the picture needs words (`VO_LINES` in the script,
  first table of `output/sound_cue_sheet_mixed.md`). The lines in `audio/vo/` were generated offline with the open
  Kokoro-82M text-to-speech model (Apache-2.0, voice `af_heart`) at her natural pace, with no levelling.
  `scripts/sound_design.py --voice` regenerates them: it needs `pip install kokoro-onnx` and downloads the two model
  files (350 MB) into `audio/kokoro/` (git-ignored). While she speaks the music steps back 8.5 dB, the effects 7 dB.
Stems are written to `output/sound_stems/` (git-ignored, rebuilt by `--mix`).
