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
