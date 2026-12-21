# MAC Energy — 60 s photoreal CGI commercial

Everything is built from code: Blender (headless `bpy`), Pillow, and later Remotion, ffmpeg and numpy for audio.
Status: see [PROGRESS.md](PROGRESS.md). Brand + design decisions: [docs/brand_sheet.md](docs/brand_sheet.md).

## Folder layout
```
MAC/
  assets/fonts/      Orbitron, Michroma (OFL)
  assets/label/      label_color/metal/rough/cone.png (4096x3075), lid_height.png
  blend/             can_phase1.blend (saved by the hero render)
  docs/              brand sheet
  references/        README (what to shoot) + real/ (your photos)
  renders/phase1/    hero, clay, turnaround, boards
  scripts/           all generators
```

## Re-render Phase 1
Requirements: Python 3.11+ (3.13 tested), `pip install bpy` (Blender 5.x as a Python module), Pillow, numpy.
With a desktop Blender instead: `blender -b -P scripts/render_phase1.py -- --mode hero --out renders/phase1/x.png`.
```bash
python3 scripts/make_label.py      # 4K label maps
python3 scripts/make_lid.py        # lid bump map
./scripts/run_phase1.sh            # hero (128 spp), clay, 6 turnaround views; skips files that exist
python3 scripts/make_boards.py     # profile drawing, turnaround sheet, comparison board
```
Timing (4-core CPU, no GPU): hero 1080x1350 @128 spp ≈ 2–3 min, each 640x800 view @64 spp ≈ 15–25 s.
On a PC with a GPU, set `sc.cycles.device = "GPU"` in `render_phase1.py` for 10-30x speed.

## Single render options
`scripts/render_phase1.py --mode hero|clay|turn --view front|q34|side|back|top|lid --res W H --samples N --out file.png [--save]`

## Final delivery (Phase 6)
| File | What |
|---|---|
| `renders/final/MAC_60s_16x9.mp4` | 60 s, 1920x1080, 30 fps, H.264 9 Mbit/s, AAC 320 kbps, −14 LUFS / −1.7 dBTP |
| `renders/final/MAC_60s_9x16.mp4` | 60 s, 1080x1920 (per-shot crop of the 16:9 frames), same specs |
| `renders/final/MAC_15s_cutdown.mp4` | 15.00 s from shots 1, 3, 5, 6, 12, cut on the 128 BPM beat grid, −14.1 LUFS |
| `renders/final/stills_4x5/` | 3 hero stills, 1080x1350 PNG + JPG (vapour cone, citrus helix, packshot) |
| `renders/final/*_VO.mp4` | same three videos with the female voice-over (Lily, English), −14.0 LUFS |
| `docs/QC_REPORT.md` | every-frame QC sweep, loudness, format and brief checklist |

### Rebuild the final
```bash
bash scripts/final_render.sh                       # 1800 frames 1920x1080 @32 spp + s9 can matte (resumable, ~60 h on 4 CPU cores)
python3 anim/assemble_final.py --aspect 16x9       # -> MAC_60s_16x9.mp4 (CRF 17 master; rename to *_master.mp4)
python3 anim/assemble_final.py --aspect 9x16 --frames renders/final/frames_16x9 --matte renders/final/matte_16x9
bash scripts/encode_delivery.sh                    # masters -> 9 Mbit/s delivery files
python3 anim/make_cutdown.py                       # 15 s cutdown
bash scripts/render_hero_stills.sh && python3 anim/finish_stills.py   # 4:5 hero stills (~11 min each)
python3 anim/qc_final.py renders/final/MAC_60s_16x9.mp4            # QC
MAC_VO=1 python3 anim/audio/make_mixkit_audio.py   # VO mix -> anim/audio/mac_audio_v3_vo.wav (remux onto the 60 s files)
python3 anim/make_cutdown.py --vo --out renders/final/MAC_15s_cutdown_VO.mp4
```
Per-shot Blender scenes: `python3 anim/run_shot.py --shot N --save` writes `blend/anim/sNN.blend` (the exact
scene the final frames came from: same build code, background, cameras, lights). Open in Blender 5.x.
