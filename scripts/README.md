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
| `s67_jar.py` | scene 6 (528-647) jar landing + honey crown, scene 7 (648-719) end card (`--plate`, `--border`) |
| `post.py` | edit: frame map, scene 5 freeze + fast-forward montage, transitions, upscale, bloom, vignette, grain, titles, H.264 encode, contact sheet, cue sheet, QC |
| `render_all.sh` | renders every scene in order; re-running resumes where it stopped |

```
python3 scripts/textures.py                      # label + meadow textures
python3 scripts/s4_flower.py -- --frames 336,396,455 --scale 50 --samples 20 --out output/test   # 3 test frames
bash scripts/render_all.sh                       # full render (CPU budget: 960x540, 12-14 spp + denoise)
SCALE=100 S_A=128 S_B=128 bash scripts/render_all.sh   # same film at native 1080p / 128 spp on a GPU box
python3 scripts/post.py --encode --sheet --cues --qc   # -> output/nectara_ad_30s.mp4 and friends
```
Every scene script accepts `--save` to write its `.blend` into `blend/`.

## Deliverables

| File | What |
|---|---|
| `output/nectara_ad_30s.mp4` | Master, H.264 CRF 16, 1920x1080, 24 fps, 720 frames (132 MB, not in git: over the 100 MB file limit) |
| `output/nectara_ad_30s_web.mp4` | Same picture re-encoded at CRF 21 (28 MB) for sharing and review |
| `output/nectara_contact_sheet.jpg` | One frame per scene plus the palette |
| `output/sound_cue_sheet.md` / `.csv` | Sound-design timing sheet (no music generated) |
| `output/qc_report.txt` | Frame count, black-frame and luma checks |
| `output/nectara_ad_30s_sound.mp4` | Master picture + sound design + voice-over (AAC 320k); 128 MB, not in git |
| `output/nectara_ad_30s_sound_web.mp4` | Web copy with the sound design + voice-over (28 MB) |
| `output/nectara_sound_mix.wav` | The stereo sound mix (effects + voice) on its own (48 kHz / 24 bit) |
| `output/sound_cue_sheet_mixed.md` | Voice-over script with timings, and every sound as mixed: time, frame, layer, source |
| `audio/vo/vo_*.wav` | The nine generated voice-over lines (24 kHz mono) |
| `output/sound_sources_mixkit.md` | Mixkit files used and their licence note |

## Sound design

`scripts/sound_design.py --fetch --mix --mux` downloads the Mixkit sound effects into `audio/mixkit/` (git-ignored: the
Mixkit licence does not allow passing the raw files on), builds the mix (real recordings at natural pitch, no music, no
tape effects) and puts it on the video.

Voice-over: a female voice reads nine short lines that follow the picture (script and timings are `VO_LINES` in the
script and the first table of `output/sound_cue_sheet_mixed.md`). The lines in `audio/vo/` were generated offline with
the open Kokoro-82M text-to-speech model (Apache-2.0, voice `af_heart`). `scripts/sound_design.py --voice` regenerates
them after a change to the script: it needs `pip install kokoro-onnx` and downloads the two model files (350 MB) into
`audio/kokoro/` (git-ignored). While she speaks the effects step back 7 dB (whooshes 11 dB).
Stems are written to `output/sound_stems/` (git-ignored, rebuilt by `--mix`).
