# PROMPT FOR CLAUDE CODE: Be Clinical "PlumpX Serum" 3D product ad (Blender, 16:9, 36 s)

You are a senior CGI product-ad director and Blender technical artist. Build a photoreal 3D commercial for a skincare serum entirely with Blender's Python API (`bpy`, headless), then composite text and export an MP4. Work in phases and show me stills before any long render. Never claim something was rendered unless you have opened the output frames and checked them.

## 0. Inputs I am giving you
- `ref/plumpx_reference.png`: the product photo. Match its bottle shape, colours, label layout and mood exactly. If the file is missing, stop and ask me for it.
- `ref/ref_perfume.mp4` and `ref/ref_can.mp4` (optional): style references. Their breakdown is in section 3, so you can work without them.

## 1. Locked facts (do not change, do not invent more)
- Brand: **BE CLINICAL** (India). Instagram: @be.clinical. Site: be-clinical.com
- Product name, exactly: **PlumpX Serum**. Never rename, restyle or abbreviate it.
- Price: ₹1,499. Size: 30 ml / 1.05 fl oz.
- Actives: 1.3% Hyaluronic Acid, 12% Pro-Xylane (Hydroxypropyl Tetrahydropyrantriol), 2% Lactobacillus/Soybean Ferment, 2% Licorice Root with 0.2% Purple Rice extract.
- Brand's own claims: plumps and boosts radiance instantly, hydrates up to 24 hours, smooths fine lines, firms skin.
- Brand's own 30-day study, 34 women aged 35 to 65: 24.3% fewer fine lines, 31.3% firmer skin at 4 weeks.
- Free from fragrance, parabens, dyes.
- Use only these claims. No medical words ("cures", "treats", "botox", "filler replacement"). Every statistic on screen carries the footnote in section 5.

## 2. The product model
Set `BOTTLE_TOP = "dropper"` at the top of the script (the photo shows a dropper). Also build a `"pump"` variant behind the same switch so I can swap it with one word.
- Build at 10x real scale (real bottle is about 33 mm wide, 100 mm tall with dropper) to avoid clipping and precision problems.
- Body: round shouldered bottle, short neck. Matte soft-touch black: base colour about #0C0C0D, roughness 0.5 to 0.6, faint coat 0.1, very fine noise bump so it never looks like flat plastic.
- Collar: black, vertically ribbed (about 60 grooves), slightly glossier (roughness 0.3).
- Bulb: black rubber, rounded tip, roughness 0.65. Inside: a clear glass pipette holding clear serum (IOR 1.36, very slightly viscous look).
- Label is printed directly on the bottle (no sticker edge). Generate it as a 4096 px texture with Pillow, white on transparent, in this order from top to bottom:
  `BE CLINICAL` (wide-tracked serif caps) / `PlumpX` (large serif, bold) / `Serum` / `CORRECTIVE` (small tracked caps) / `Plumps, fills fine lines and visibly defines facial contours` (small, 3 centred lines) / `30 ml/1.05 fl oz`.
  Thin teal chevron outlines (#2FB6C3) pointing inward on the left and right of the product name, as in the photo.
- Fonts: try to download Cormorant Garamond or Playfair Display (Google Fonts, OFL). If the network blocks it, use the best installed serif and tell me which one.
- After building, render a front still and compare it side by side with the photo. Fix proportions until they match. Zoom in and spell-check every label word.

## 3. Style to match (from my two reference ads)
**Reference A, perfume ad (moody world):** fades in from black; bottle sits on a small landscape surrounded by mirror-like water; slow push-in; the bottle levitates and tilts; extreme macro glides along the bottle edge and label with shallow depth of field; ingredient props float and tumble around the bottle; the cap lifts off in mid-air to reveal the mechanism; the bottle settles back into a second, richer set; fade to black.
**Reference B, drink-can ad (clean kinetic):** bright seamless studio with soft window-shadow gobo on the wall; ingredients drop in and bounce with real physics; a water splash wraps the product; macro pans across label claims with droplets on the surface; white flash transitions; product spins in mid-air; final hero with the wordmark above the product; cut to wordmark on black.
**Blend for this ad:** Reference A's slow, premium camera language and floating ingredients, with Reference B's clean set, splash and end card. Every move eases in and out. No hard robotic linear motion.

## 4. World and look
- Palette 60-30-10: blush pink #F3D9D6 to #E8C4C2 (set, backdrop) / matte black #0C0C0D (product) / teal #2FB6C3 (accent, used sparingly).
- Set: glossy blush-pink round podium, a thin film of water on a pink floor with reflections, a tall clear glass slab behind with thick clear serum slowly dripping down it, soft gobo shadow on the back wall.
- "Ingredients" as props: clear hyaluronic gel spheres and bubbles of mixed sizes (IOR 1.34, tiny inner bubbles), a few deep-purple rice grains, thin slices of licorice root. Keep them photoreal, never cute or cartoonish.
- Lighting: large softbox key from upper left; two narrow strip lights behind left and right to draw rim highlights on the black bottle (critical, a black product dies without rims); weak pink bounce from below; low-strength studio HDRI or world gradient for fill; backlight through the glass slab so liquid glows; low-density volume for a soft haze. Contact shadows and caustics-like highlights under the spheres.
- Camera: 85 to 100 mm for hero shots, macro shots closer with f/4 to f/5.6, hero f/2.8 to f/4, animated focus distance, motion blur on, tiny handheld drift (under 0.3 degrees).
- Colour: AgX, medium-high contrast. In post add a light vignette, 2 to 3% film grain, slight bloom on highlights.

## 5. Script and shot list (24 fps, 864 frames, 1920x1080)
On-screen text is 2D overlay added in post, not 3D text. Dark charcoal #1A1A1A text on the pink areas, white on dark areas, teal for the glowing newest word.

| # | Time | Picture | On-screen text (animation) |
|---|---|---|---|
| 1 | 0 to 4 s | Fade in from black. Bottle on podium in the water film, slow push-in, bubbles drifting, serum sliding down the glass slab. | none |
| 2 | 4 to 7 s | Bottle rises off the podium, tilts 12 degrees, ring ripple spreads in the water, gel spheres start to orbit. | `Skin loses volume with time.` (slide-in) |
| 3 | 7 to 11 s | Extreme macro: glide along the matte shoulder, across `BE CLINICAL`, land on `PlumpX Serum` with the teal chevron. Fine droplets on the surface. | `1.3% Hyaluronic Acid` (typewriter) |
| 4 | 11 to 15 s | Gel spheres drop in and bounce on the wet floor; one sphere slowly swells fuller (the "plump" metaphor); rice grains and licorice slices tumble past in the foreground, blurred. | `12% Pro-Xylane · Licorice Root · Purple Rice` (slide-in) |
| 5 | 15 to 19 s | Dropper unscrews and lifts in mid-air, pipette full of serum; one drop falls in slow motion into the water, crown splash. | `Instant plump. 24-hour hydration.` (glow-word) |
| 6 | 19 to 23 s | Clear serum ribbon spirals around the spinning bottle; dropper screws back; ends on a white flash. | none |
| 7 | 23 to 28 s | Clean backdrop, bottle floating on the right third, slow turn. Numbers count up on the left. | `24.3% fewer fine lines` then `31.3% firmer skin` then `in 4 weeks*` (glow-word, count-up) with footnote |
| 8 | 28 to 34 s | Bottle lands on the podium (small squash-free settle, ripple), composition matches the reference photo adapted to 16:9: bottle on the left-centre, copy on the right. | `BE CLINICAL` wordmark, `PlumpX Serum`, `Fragrance-free · Paraben-free · Dye-free`, `₹1,499 · be-clinical.com · @be.clinical` |
| 9 | 34 to 36 s | Fade to black, wordmark stays for the last second. | `BE CLINICAL` |

Footnote, shown small for the whole of shot 7: `*Brand's own 30-day study on 34 women aged 35 to 65. Individual results vary.`

Text rules: one line animating at a time; newest word glows teal then cools to the base colour over 6 to 10 frames; hold each finished line at least 0.8 s; keep all text inside a 5% safe margin; never cover the bottle. Build overlays as transparent PNG sequences with Pillow (or Remotion if it is already installed) and composite with ffmpeg.

## 6. Technical plan
1. Check the machine first: `nproc`, RAM, GPU (`nvidia-smi`), and whether `blender` or the `bpy` pip module is available (install `bpy` with pip if needed). Report what you found and your render-time estimate before rendering anything long.
2. Engine: Cycles. With a GPU: 1920x1080, 128 samples, adaptive sampling, OpenImageDenoise. CPU only: render 1280x720 at 32 to 48 samples with denoise, then upscale to 1080p with ffmpeg lanczos, and tell me honestly how long it will take. If the full ad would take more than about 6 hours, propose trimming to the 30 s cut (drop shot 6) and wait for my answer.
3. Liquids: do not rely on Mantaflow on CPU. Build the splash, drop, ribbon and glass-slab drips procedurally (metaballs, geometry nodes, displacement and shape keys). Use rigid-body physics for the bouncing spheres and bake it.
4. One Python file per stage (`01_model.py`, `02_scene.py`, `03_anim.py`, `04_render.py`, `05_overlay.py`), one `.blend` saved after each stage, absolute paths, one PNG folder per shot so a crashed render can resume from the last frame.
5. Phases, stopping for my approval after each:
   - **A. Look-dev:** 3 stills (hero front, macro label, end card) at full quality plus a side-by-side with the photo.
   - **B. Animatic:** whole ad at 480x270, 8 samples, with text overlays, so I can judge timing.
   - **C. Final:** full render, composite, grade, encode H.264 MP4, yuv420p, CRF 16, 24 fps.
6. Before handing over: run `ffprobe` (must be 1920x1080, about 36 s), extract one frame per shot into a contact sheet, check there is no flicker, clipping or misspelled text, and list anything that is still weak.
7. Sound: deliver the picture silent, plus a short SFX cue sheet with timestamps (ripple, whoosh, drop, splash, soft chime on the end card) so I can add audio later.

## 7. Hard don'ts
No cartoon or clay look, no plastic-looking liquid, no warped or misspelled label, no extra bottles, no other brand's logo, no invented claims or numbers, no neon colours, no flat lighting, no camera move without easing.

Start with step 6.1 (machine check), then phase A.
