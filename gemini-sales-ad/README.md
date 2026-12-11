# Gemini sales ad: 30 s, 16:9 (Remotion + Blender)

Composition: **`GeminiSalesAd30s`**, 1920×1080, 30 fps, 900 frames (30.0 s).

## Outputs

| File | What |
|---|---|
| `out/gemini_sales_ad_30s_16x9.mp4` | H.264 (CRF 16, yuv420p) + AAC 320k |
| `out/poster_12s.png` | Poster frame at 12.0 s (frame 360) |
| `out/qa/` | QA frames (1, 4, 10, 15, 18, 24, 29 s + bounce peaks) with a 120 px safe-margin overlay |

## Commands

```bash
npm install
npm run dev                       # Remotion Studio preview
npm run render                    # -> out/gemini_sales_ad_30s_16x9.mp4
npm run poster                    # -> out/poster_12s.png (frame 360)

# 3D assets (headless Blender via the bpy module; Cycles CPU)
python3 tools/prep_logo.py "$PWD"                # key the white background off the supplied logo
python3 blender/build_assets.py sparkle_spin 0 92
python3 blender/build_assets.py sparkle_spin 200 239
python3 blender/build_assets.py sparkle_flat
python3 blender/build_assets.py cursor
python3 blender/build_assets.py tile_front
python3 tools/make_sound.py "$PWD"               # synthesised SFX + pad -> public/audio
```

`remotion.config.ts` points at the container's pre-installed headless Chromium. On another machine, delete the `setBrowserExecutable` line.

## Scene list

| Time | Scene | Transition in | Content |
|---|---|---|---|
| 0.0-3.0 s | HOOK | (opens on the sparkle growing at frame 0) | 3D sparkle grows from the centre with bloom, slow spin + 3° wobble; `/text-glow-bounce` "Your next idea," / "started already." |
| 3.0-8.0 s | PROBLEM | PUSH INTO UI WINDOW (2.6-3.5 s, motion blur) | crowded workspace window (tabs keep popping in); three Blender glass tiles "Email", "Reports", "Slides" drifting in depth; `/text-typewriter` "Too many tabs. / Too little time." |
| 8.0-13.0 s | REVEAL | STAR-MATTE REVEAL (7.5-8.4 s) | the 3D sparkle turns to face camera, anticipates, flattens into the 2D logo (lands 9.7 s, thud + refraction sweep); `/text-slide-in` "Meet Gemini." + "Your AI for work and ideas." |
| 13.0-22.0 s | PRODUCT DEMO | TILT-ORBIT (12.6-13.6 s) | Gemini app screen rebuilt from the supplied screenshot (black screen + blue floor glow, "Ready when you are", 3 suggestion rows, Chat/Task, prompt pill; 2 % overshoot, staggered inner wave); round send button turns into the blue up-arrow (from the user's reference) as typing starts; prompt typed 15.1-16.9 s; "Gemini pointer" cursor clicks the send button at 17.9 s; "Analyzing…" glow pill 18.0-18.8 s; answer blocks drop at 18.7 / 18.9 / 19.1 s with glow-word keywords; cursor exits 21-21.9 s |
| 22.0-26.0 s | BENEFITS | GLOW PILL MORPH (21.6-22.4 s) | the Generate pill becomes pill 1; three glass pills with squash-and-stretch: "Faster drafts", "Clearer summaries", "Works across your apps." |
| 26.0-30.0 s | CTA | MOTION-BLUR CAROUSEL PAN (25.5-26.7 s) | centred logo with gradient glow, "Try Gemini today.", URL pill (lands 27.0 s); static hold 28.5-30.0 s |

Effect-by-effect settings: see [EFFECTS.md](EFFECTS.md).

## Asset paths

| Asset | Path | Source |
|---|---|---|
| Logo (supplied) | `public/img/gemini-sparkle.png` | user upload (600×600, opaque white background) |
| Logo, background removed | `public/img/gemini-sparkle-clean.png` | `tools/prep_logo.py`: silhouette traced from the supplied file, original pixels kept (no recolour) |
| Logo glow | `public/img/sparkle-glow.png` | blurred copy of the clean logo (bloom and star-matte edge) |
| Sora Light / SemiBold / Bold | `public/fonts/Sora-*.ttf` | official Sora files from Google Fonts (SIL OFL); no font files were in uploads |
| 3D sparkle turntable | `public/3d/sparkle/spin_###.png` | Blender, 640 px, Cycles 24 spp + denoise; 1.5° per render |
| 3D sparkle flatten | `public/3d/sparkle/flat_00-23.png` | Blender |
| 3D cursor | `public/3d/cursor.png` (+ `cursor.json`, tip pixel) | Blender, original arrow design |
| Glass tile | `public/3d/tiles/tile_front.png` | Blender (frosted transmission, transparent glass) |
| Shared rig | `blender/build_assets.py` → `base_scene()` | 85 mm camera, key area light top-left, cool rim back-right, low fill, navy world |
| Sound | `public/audio/gemini_ad_mix.wav`, `public/audio/cue_sheet.txt` | synthesised in `tools/make_sound.py` (no samples) |
| App screenshot (supplied) | `reference/gemini_app_screenshot.jpg` | user upload; the DEMO UI is rebuilt in code from it (layout, copy, sampled colours), landscape for 16:9 |
| Send button reference (supplied) | `reference/send_button_ref.jpg` | blue round up-arrow button, colour #1F3B9C |
| Background depth sparkles | `public/3d/sparkle/spin_000-034.png` | the same Blender turntable renders, small + blurred in the outer grid squares |
| Copy | `src/copy.ts` | every on-screen line, placeholders included |

## Open placeholders

| Placeholder | Where | File |
|---|---|---|
| `[CLAIM]` ×3 | right-hand chip on each benefit pill (22.4-26.7 s): metric for "Faster drafts", "Clearer summaries", "Works across your apps." | `src/copy.ts` → `benefits[].claim` |
| `[URL]` | CTA pill "Get started at [URL]" (27.0-30.0 s) | `src/copy.ts` → `cta.button` |
| Sample answer content | the three answer blocks are illustrative copy, not product claims | `src/copy.ts` → `demo.answers` |

## Change from the brief

- The sparkle finishes flattening at **9.7 s**, inside the Reveal scene, instead of exactly at 13 s. This lets "Meet Gemini." sit next to the finished logo for about 3 s before the 13 s tilt-orbit, and the brief's Reveal scene itself calls for the flatten.

## Notes

- **Sora only:** `src/fonts.ts` loads the three weights and throws (failing the render) if any is missing. Every on-screen character was checked against the font files' character maps.
- The 3D sparkle spins only through 0-50°. Between -33° and -6° the face mirrors the key light and blows out to white, which hides the brand gradient.
- **Licence:** Remotion can need a paid company licence for commercial work (see remotion.dev/license). Sora is SIL OFL.

## Design references used
- `reference/gemini_app_screenshot.jpg` (user): the DEMO app screen.
- Liquid glass mockups (user, 2 images): thick glass with rim refraction → `LiquidGlass` on tiles, bezel, pills and CTA pill.
- Gemini 3 SaaS reel (user screen recording): the "Analyzing…" glow pill and the blue dot-matrix glow. Pattern borrowed, nothing copied.
