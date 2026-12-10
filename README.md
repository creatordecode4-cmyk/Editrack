# Editrack

## Motion graphics setup (Remotion)

This project uses [Remotion](https://www.remotion.dev/) to make videos with React code.

### Setup

```bash
npm install
```

### Commands

| Command | What it does |
| --- | --- |
| `npm start` | Opens Remotion Studio (live preview in browser) |
| `npm run render` | Renders `HelloMotion` to `out/hello-motion.mp4` |
| `npm run render:ep01` | Renders the Motion Design Ep 01 video to `out/motion-design-ep01.mp4` |
| `npm run typecheck` | Checks TypeScript types |

### Project layout

- `src/index.ts` - entry point
- `src/Root.tsx` - list of compositions (video id, size, fps, length)
- `src/HelloMotion.tsx` - sample motion graphics scene (1920x1080, 30 fps, 5 seconds)
- `remotion.config.ts` - Remotion settings

### Note for cloud/sandbox environments

If Remotion cannot find a browser, pass one explicitly:

```bash
npx remotion render HelloMotion out/hello-motion.mp4 --browser-executable=/path/to/chromium
```


## Motion Design Ep 01 (16:9, 1:32)

Composition id: `MotionDesignEp01`. Liquid-glass UI on the warm gradient backgrounds, 3D objects from Blender, word-by-word captions, voice only (no music or SFX).

| Path | What it is |
| --- | --- |
| `src/MotionVideo.tsx` | The whole video: background, scenes, glass wipe, logo, captions, audio |
| `src/theme.ts` | Colours, fonts, radius system, brand name and tagline |
| `src/components/LiquidGlass.tsx` | Liquid glass panel: SVG edge refraction via backdrop-filter, frost, rim light, sheen |
| `src/components/Captions.tsx` | Word-by-word captions in a glass pill |
| `src/components/Background.tsx` | Background sections, 3D object layouts, glass wipe transition |
| `src/components/Logo.tsx` | "Motion Series" logo intro that docks in the corner |
| `src/scenes/Part1-4.tsx` | Scenes, each element timed to a spoken word with `W(index)` |
| `src/data/words.json` | Word timings (generated) |
| `scripts/transcript.txt` | Transcript segments: `start|end|text` |
| `scripts/align_words.py` | Builds `words.json` from the transcript + audio energy |
| `scripts/render_3d.py` | Blender (bpy) script for the 3D loops in `public/3d` |
| `scripts/stills.mjs` | Renders check stills at given seconds |

### Editing

- **Fix a caption word:** captions show `scripts/transcript_hinglish.txt`; timing comes from the Devanagari
  `scripts/transcript.txt` (same word count per line). Edit the Hinglish line, then run
  `python3 scripts/align_words.py public/audio/voice.mp3 scripts/transcript.txt src/data/words.json scripts/transcript_hinglish.txt`.
  If you add or remove words, change both files and check the `W(n)` indexes in `src/scenes` (each visual is tied to a word index).
- **Brand name / colours:** `src/theme.ts`.
- **Fonts:** Sora for all text. Hero words use Cropar when `public/fonts/Cropar.otf` (or .ttf/.woff2) exists, otherwise Sora.
- **Re-render 3D objects:** `pip install bpy`, then `python3 scripts/render_3d.py`.

### Rendering without glitches

Headless Chrome sometimes draws a liquid-glass frame as a grid of tiny copies. Render to frames, repair, then encode:

```bash
npx remotion render MotionDesignEp01 out/seq --sequence --image-format=jpeg --jpeg-quality=95 --concurrency=4
BROWSER=/opt/pw-browsers/chromium node scripts/repair_frames.mjs out/seq $(python3 scripts/find_tiled_frames.py out/seq)
ffmpeg -framerate 30 -i out/seq/element-%04d.jpeg -i public/audio/voice.mp3 -filter_complex "[1:a]apad[a]" -map 0:v -map "[a]" -t 92.2 \
  -c:v libx264 -crf 22 -preset slow -tune grain -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart out/motion-design-ep01.mp4
```

### Sound design (v1)

Real recorded sounds and a lo-fi bed from Mixkit (free Mixkit licence; the files are downloaded, not committed), cue times read from the scene code:

```bash
python3 scripts/sound/fetch_assets.py
python3 scripts/sound/build_sound.py          # stems, cue_sheet.txt, music_map.txt in out/sound/
ffmpeg -i out/sound/mix_prelimit.wav -af "alimiter=limit=0.708:attack=3:release=60:level=false:latency=1" out/sound/master.wav
ffmpeg -i out/motion-design-ep01.mp4 -i out/sound/master.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k out/Sound_Designed_Video_v1.mp4
```
