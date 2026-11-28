---
name: "saas-motion"
description: "Use when building SaaS/app motion graphics (promo, launch, explainer, brand ad) in Remotion: dark glass-UI promo, Gen-Z pastel with mascot, Gen Alpha cursor-driven UI loop, Gen Beta talking-head with purple motion graphics, AI ad UI-first product reveal, or long-form YouTube talking-head with lime motion-graphic inserts."
---

# SaaS Motion Graphics

Rulebook for SaaS / app motion graphics. Six styles plus a shared text animation library and shared design principles:
- **Style A - Dark glass-UI promo** (default for B2B SaaS, tools, agencies). Built from vidIQ analysis of three Aasil Khan videos (yBpEuTh85wo, BbwOD26x-74, OlN8Qw2qlBU), mainly the complete 24 s OneForEdits promo at 10:24-10:48 of BbwOD26x-74.
- **Style B - Gen-Z pastel brand ad** (consumer apps, edtech, creator tools, anything "make it for Gen Z"). Built from frame-by-frame study of an Instagram reel by aksh_motion ("CLIENT: Make it for Gen z's"): a ~64 s ad for KAARYA, outro Viron Studio.
- **Style C - Gen Alpha** (cursor-driven UI-metaphor loop ad for consumer apps, AI and creator tools, 15-30 s Reels/Shorts). Built from a vishy_visuals reel ("The sound behind the visuals"), a ~25 s Pinterest-style looping ad.
- **Style D - Gen Beta** (talking head with purple/magenta motion-graphic layers, for tech and AI explainers, course promos, how-to reels with a face on camera). Built from a ~78 s creator reel.
- **Style E - AI ad** (UI-first product reveal: glass prompt pill, dropdowns, file cards, text slides, light-streak and ring transitions, sparkle or ring logo, for AI tools, app launches and short product ads). Built from six reference reels: a Grok-style concept ad, a Spotify-style audio ad, a ChatGPT-style ad, a Gemini 3 ad, a Google Drive ad, and a red-screen AI tool reel (stepan.straufvfx, "20 hours editing for 200 views").
- **Style F - Long-form lime explainer** (the DEFAULT for every long video: YouTube long-form talking head, 16:9, with full-screen lime-on-dark-olive motion-graphic inserts on key ideas). Built from a before/after reel the user shared (Nov 2026, "Had lots of fun editing this long-form video": a coach explaining a 3-video YouTube system, Attract / Nurture / Convert).
- **Text animation library** (works in A to F): 5 glowing text animations from a mayank.videoeditor reel.
- **Design principles** (works in A to F): from Joseph's "17 Design Tips for Video Editors" (youtu.be/Zgf3Fcrnq4E); the user called it the most important lesson. Full rules in the video-design-principles skill.

Numbers are estimates (Style B, C, D, E, F and text values come from phone recordings, so colors are approximate): treat them as starting values and confirm on preview renders. Claude cannot watch video play, so check stills, timings and audio levels in code.

## Style picker
- **Long video (long-form YouTube, a talking head of more than about 1 minute, a course, podcast or explainer recorded on camera) -> Style F, always** (user rule). If the long video is about an AI tool or app, Style F inserts may borrow Style E's UI pieces (glass prompt pill, dropdown, upload card) re-coloured to the Style F palette.
- Audience is businesses, pros, developers, B2B -> Style A.
- Audience is students, young creators, consumers, or the brief says Gen Z / fun / trendy -> Style B.
- Brief says Gen Alpha, short loop, app-icon / cursor / search-bar story, AI-content or Pinterest-like product, or sound-design-led -> Style C.
- Brief says Gen Beta, talking head (short reel), face on camera, tutorial or course explainer reel, purple/pink accent -> Style D.
- Brief says AI ad, AI tool launch, prompt box, UI reveal, text slides, light streaks, or "show the product as a UI" -> Style E.
- If unclear, ask once; otherwise default to Style A for short promos and Style F for long videos.
- Sections for Styles B to F override Style A only where they say so; Order of work, Asset rule, Design principles, Sound loudness, the Text animation library and the Quality checklist apply to all.

## Inputs to collect first
Product name and one-line promise, 3-5 features, proof numbers (users, logos), CTA + URL, brand accent color, logo, real screenshots or URL, voiceover/script (if any), length and format (16:9, 9:16, 1:1). Style B also needs: 8-15 photos of people (stock or AI-generated, photorealistic), a mascot decision (use the default blob mascot or the brand's own), and a conversational script of short lines. Style C also needs: 5 app icons (brand icon + 4 others), 1 photoreal background, 8-12 pastel 3D result images, a search prompt text, 10-14 words for the roller, a hero phrase, and the logo. Style D also needs: the talking-head video (or a plan for one), the spoken script with timestamps, 3-6 key numbers or product names to show, and screenshots of the product UI. Style E also needs: the product's prompt or input text, 3-4 chip or model names for the dropdown, 3-5 short feature lines for the word swap (e.g. Build, Learn, Code), one sample result (image or document), and the logo or sparkle. Style F also needs: the raw talking-head footage (16:9, ideally 4K or 1080p), its audio, the creator's key frameworks or lists (e.g. 3 steps, 3 videos), and any screenshots, thumbnails or logos the creator mentions. If an asset is missing, say so and do not fake it.

## Asset rule (every edit, the user's standing rule)
No edit starts without its assets. List every asset (ID, what, used where, route, status), then get it by one of these routes, in this order:
1. **User supplies** (logo, screenshots, product URL, voice-over, talking-head footage, Drive folder).
2. **Gemini prompt:** copy-ready, fully self-contained prompts (photorealistic 3D render style, the full description written out in every prompt) for photos of people, photoreal backgrounds, pastel 3D result cards, 3D icons, for the user to generate and upload.
3. **Wan video by Claude:** vidIQ `vidiq_generate_video` with model `wan-3` (720p or 1080p, 2-30 s; image-to-video from one start frame, no ingredients) for a living photoreal background or a short b-roll. It spends the user's vidIQ credits: tell the total cost and get a yes first; poll with `vidiq_job_poll`; never regenerate a delivered shot unless asked.
4. **Blender by Claude:** Blender 5.2 runs headless in the workspace as the `bpy` module (Python 3.13; install with `NO_PROXY= no_proxy= python3 -m pip install bpy --break-system-packages --proxy $HTTPS_PROXY`). CPU only (2 cores): Cycles at 640x360, 16 samples is about 4 s per frame; EEVEE is slower here. Use it for 3D extruded hero text, 3D logos, torus/sparkle spins, isometric stacks, devices and glossy 3D props, rendered as PNG sequences with alpha at modest resolution and layered in Remotion.
UI screens, cards, cursors, text, glows, grids and transitions are built in code by Claude and never asked from the user. Never fake a product screen, a logo or proof numbers; say which asset ID is missing.

## Order of work
1. Audio first: if voiceover, transcribe with word timestamps and split into beats; if music only, mark bars (120 BPM = 2 s per bar). Every scene starts on a beat.
2. Brand sheet (see Design principles): palette 60-30-10 from the brand colour, two fonts, shape roundness, animation logic, placement rules.
3. Storyboard: per beat time, scene logic (one-object / two-object / UI), layout (horizontal / vertical / diagonal, grid position), background, 2-4 word headline, hero element, children, transition out, sounds, and the reference it borrows from. Show it and wait for approval.
4. Asset table (see Asset rule): what the user supplies, Gemini prompts, Wan shots with their credit cost, Blender renders. Wait for the assets.
5. theme.ts tokens, components, scenes as <Sequence> from storyboard.json.
6. Transitions built inside scenes (outgoing element becomes incoming).
7. Sound pass, mix to -14 LUFS.
8. Preview hardest 10 s at half res, check stills at every beat (with a 3x3 grid overlay), approval.
9. Final: 1920x1080 or 1080x1920, 30 or 60 fps (60 for text-heavy UI), H.264 CRF 16-18, AAC 256 kbps.

# DESIGN PRINCIPLES (all styles)

## Brand sheet (do once per client, store in theme.ts)
1. **Colours:** start from the brand colour (or the dominant colour of the product UI). Make a vibrant, a dark and a light shade, then use them 60-30-10: 60% primary (backgrounds), 30% secondary (cards, supporting objects), 10% accent (the one thing to look at: key number, active button, cursor). Palette type: adjacent colours on the wheel for calm brands, a Y-shaped triad for funky brands.
2. **Fonts:** check what fonts the client's market uses; pick one high-quality main sans (about 80% of all text: UI, headlines, captions) and one secondary script or serif for highlighted special words only.
3. **Placement rules:** educational/professional = follow the grid rules below; funky = break them on purpose.
4. **Shape properties:** sharp, slightly round or very round; one radius system for every card, pill and button.
5. **Animation logic:** smooth and slow (premium, lets the viewer breathe) or rough, rigid and fast (hype). One logic per brand.

## Scene design
- **Extract the design from the script:** one-object beat = object in the focal zone with the accent colour and colour contrast against the background; two-object beat = balance in opposite halves, secondary colour on both, contrast only on the highlighted one; UI beat = the focus (button + cursor) ends in the centre box.
- **Rule of thirds:** 3x3 grid. Centre square = hero element; outer squares = labels, secondary animations, filler graphics.
- **Balance:** two elements never share one half. Horizontal split for 16:9 full-screen animation, vertical split for 9:16, diagonal for depth (one big, one small; desaturate the back one).
- **Contrast:** direct attention with colour, texture, size or shape, on one element only.
- **Light backgrounds with darker text look more premium** than dark backgrounds with bright things; use light canvases for UI explainers unless the style demands dark (Style A, E and F keep their dark looks, but put the hero on a lighter or accent card).

## Layout recipes
- **16:9 object + text:** object in one half, text in the other, both vertically centred; primary colour for the background, accent/secondary for the elements.
- **16:9 object only:** object in the focal zone slightly raised, text under it. **Asset + detail:** scale the asset (phone, dashboard) past the screen edge so it fills one half, text in the other half.
- **16:9 long-form one-object:** object on one third, text on another; spacious and clean.
- **Person + UI (Style D):** person in one half; darken and blur the other half and put the text/icons there. Top-down layouts: blur and darken the bottom edge.
- **9:16 one-object:** object in the focal point in the accent colour; blurred edge elements in the secondary zones (top-left, bottom-right) for depth; garnish text around it (script for the special word, sans for the rest).
- **9:16 object + text:** object in the upper half, text in the lower half. Speaker + captions: speaker in the upper third, captions on the lower third; half-and-half (speaker / graphic) is trendy.
- **Short-form backgrounds:** thin grid lines or a halftone texture, main object in the centre or on a third in the accent colour.

## Text, icon and UI sizing
- Text 1-2 lines, scaled down (smaller looks more premium). Sentence in the sans, special word in the script.
- Text in its half: vertically centred, equal distance to both edges of that half.
- Icon above text: half the text height, centred, gap = 2x the line spacing. Text + icon on one line: icon under it, small. Icons only: spread evenly, same size.
- Animation or UI card under text: same width as the text (or narrower), then centre the group.
- 9:16 captions: start on the lower third; multi-line captions centred on it; a rectangular UI under the captions moves the group so its centre is on the lower third; an icon overlapping the caption sits bottom-centre or at the left/right side with height = caption height; a long asset (testimonial, review) goes under the text at the same width with its bottom faded out.

## References (steal like an artist)
- Keep a board of good frames grouped by scene type (one-object, two-object, diagonal, UI, captions). Put one reference next to each storyboard beat.
- Break each reference down: assets (background, object, shape, text) -> effects on each (blur, desaturation, halftone, glow) -> animation that introduces each (pop-up fade, constant rotation, letter write-on). Rebuild that recipe in Remotion.

# STYLE A - Dark glass-UI promo

## Structure (30 s promo, about 3-3.5 s per beat)
| Beat | Time in 30 s | Content |
|---|---|---|
| 1 Hook / input | 0-3 s | First action within 2 s (e.g. file-drop card, cursor clicks button). No logo intro |
| 2 Process | 3-7 s | Progress bar 0-100 while headline swaps ("We cut." -> "We motion.") |
| 3 Features | 7-12 s | Isometric stack + word ladder (cut, grade, caption, sound, motion) |
| 4 Flexibility | 12-17 s | One container morphs 9:16 -> 16:9 |
| 5 Proof | 17-22 s | Rolling counter ("1,000+ happy brands") + monochrome logo wall |
| 6 Value pop | 22-24 s | 1-1.5 s full-bleed saturated gradient, one line ("ONE monthly pass.") |
| 7 CTA | last 4-6 s | Logo, one-line promise, pill button, URL. Holds to last frame |
15 s = beats 1,3,5,7. 60 s = split beat 3 into 3 feature beats and add a problem beat after the hook.
Headlines hold readable 1.2-2.0 s. One idea per beat, max 3 supporting items.

## Backgrounds
- Default: dark base #06080E-#121214 + 1-2 glow blobs (120-260 px blur, 30-45% opacity, screen/add) off-center behind and slightly above the hero, in the brand accent.
- Technical beats: 1 px grid or dots at 5-10% opacity, or perspective floor grid.
- Focus: radial vignette, corners 40%+ darker, center tinted with accent.
- Concept/diagram: light canvas #F2F2F2-#F4F4F5 with black nodes (hard cut into it).
- Value pop: full-bleed diagonal gradient, e.g. #1D4ED8 -> #06B6D4.
- Hook reset (once): white flash with colored fluid bloom.
- Blobs drift 1-2% of frame width per beat. Change background only at topic changes. Grain under 3%.

## Color and type
- Canvas #06080E-#121214; card #111625-#18181B or glass (white 5% + 20 px backdrop blur); border 1 px white 8-15%; shadow 0 20px 40px black 45-60%.
- Text #FFFFFF; secondary #94A3B8 or white 60-70%.
- Exactly ONE accent per brand: green #22C55E / lime #D2FF00, or cyan #00E5FF + blue #2563EB, or magenta #E11D88. Accent only for key number, active button, progress fill, cursor. Negative word #EF4444 sparingly.
- Fonts: Inter or Plus Jakarta Sans; JetBrains Mono for code, prompts, file names; plus one secondary script or serif (e.g. Instrument Serif Italic, Playfair Display Italic) only for a highlighted special word.
- Headline Bold-ExtraBold 48-64 px (4.5-6% frame height), tracking -0.02 to -0.03 em. Uppercase statement Black, +0.02-0.05 em. Body Medium 14-18 px on cards. Numbers ExtraBold tabular (tnum), at least 2.5x label size.
- Headlines 2-4 words with a period. Highlight one word in accent (or in the secondary font), never a sentence.

## Product UI showcase
- Rebuild key screens as cards in Remotion or put real screenshots in framed cards. Radius 24 px windows/panels, 16 px sub-cards. Big empty dark margins; 9:16 inside 16:9 gets 120 px+ padding.
- Dashboards enter with slight 3D tilt (rotateX 4deg, rotateY -4 to -6deg) and ease flat while camera zooms to the key button. Isometric stacks tilt 15-28deg (promo ~25deg X, -20deg Y), layers on separate depth planes, staggered.
- Background elements drift ~20% of focused card speed.
- Cursor: vector pointer on smooth curves, slows near target. Click: button 1.0 -> 0.95 -> 1.0 in 6-10 frames + flash or ring ripple + click SFX same frame. Optional name badge pill on cursor. The click target ends in the centre box of the frame.
- Typing: 1 char per 2 frames, blinking | cursor holds 15 frames at line ends.
- Counters roll with strong ease-out (e.g. $0 -> $14,000) with ticks. Progress bars fill smoothly with accent gradient. Grids fill cell by cell in accent.
- Never fully static: 1-2 px/s drift or 100% -> 104% scale over the beat.

## Motion (30 fps)
| Motion | Frames | Easing |
|---|---|---|
| Micro-interaction | 6-10 | quick ease-out, 1.0-0.95-1.0 |
| Card entrance | 14-24 | spring 85% -> 102% -> 100%, or cubic-bezier(0.34,1.3,0.64,1) |
| Headline reveal | 15-20 | masked rise, cubic-bezier(0.16,1,0.3,1) |
| Scene transition | 12-16 | ease-in-out cubic-bezier(0.65,0,0.35,1) |
| Punch zoom | 10-12 | 100% -> 110% |
| Counter roll | 24-45 | strong ease-out |
Stagger children 3-6 frames top-left to bottom-right. One entrance per element. Exits faster than entrances or become the next scene. UI = spring, camera = ease-in-out, never linear. Foreground moves ~5x background. Every pop/click within 1 frame of its SFX.

## Transitions (an element of scene A becomes scene B; keep background continuous)
| Transition | Build | Frames | When |
|---|---|---|---|
| Scale-through zoom | Card scales past camera (~300%) with blur, revealing next element behind | 12-16 | action -> result |
| 3D spatial morph | 2D element tilts and extrudes into next layout (bar -> timeline tracks) | 16-24 | step becomes next step |
| Container morph | Box animates width/height/radius into next layout (9:16 -> 16:9, pill -> browser) | 16-24 | same thing, new form |
| Match rotation | Camera Y-rotates onto next container | 14-20 | next feature, same product |
| Push-into-preview | Camera pushes into preview box until full frame | 14-20 | dashboard -> output |
| Zoom match-cut | Fast push into element center, cut at max zoom to new background | 8-12 | into value pop / big statement |
| Line wipe and expand | Line grows from center, expands into boxes | 16-24 | timeline, steps, list |
| Switch trigger | Toggle flips on, glow expands as mask revealing next screen | 14-20 | unlocking a feature |
| Scale-down recoil | Full-bleed color card shrinks into final layout/logo | 12-16 | value pop -> CTA |
| Theme inversion cut | Hard cut dark -> light canvas on the beat | 0 | concept/diagram |
| Flash / bloom wipe | Exposure to white + colored fluid, reveal next | 8-12 | hook reset, once |
Smoothness: same background, accent and headline position across the cut; motion blur on fast moves (@remotion/motion-blur or 60 fps frame blend); ease-in to the cut, spring out; whoosh + 80 Hz sub drop peaking on the cut frame. Mostly scale-through, container morph, push-into-preview; flash, inversion and value pop at most once each.

## Kinetic type and graphics
- Masked rise (15-20 px, 15-20 frames) for headlines; blur-in rise (blur 10-15 -> 0 px) for softer lines; word swap in place for benefit lists; word ladder staggered 3-5 frames; tracking expansion on big titles; typewriter for prompts/code; word-level accent fill for voiceover captions; translucent highlighter wipe across words in UI. For glowing typewriter, slide, bounce and pixelate lines see the Text animation library.
- Thin stroke icons with rounded caps; 4-point sparkle accent; node diagrams = capsule nodes + dashed Bezier lines drawn with stroke-dashoffset, nodes pop as line arrives; monochrome logo wall staggered; tweet-style proof cards; rounded pills for tags and CTA; single accent bar chart growing on Y with dotted callouts.

## Sound
- Music: minimal electronic/tech-house 118-125 BPM (lo-fi ~85 BPM for calm explainers). Cut on bar or half bar.
- SFX: click pop on every click; soft swoosh (0.2-0.4 s) on card entrances; whoosh + 80 Hz sub on spatial transitions; ticks on counters; key clicks on typing; sub riser + impact into reveal/value pop.
- With voiceover: music ~18 dB under voice, SFX 6-10 dB under voice. Final -14 LUFS, true peak under -1 dBTP. Music resolves on the CTA.

## Components to build
GlassCard, Cursor (path + click), ProgressBar, Counter (tabular), IsometricStack, ContainerMorph, NodeGraph (dashed draw), LogoWall, Headline (masked rise, word swap), GlowBlobs, GridBg, CTA. Tokens in src/theme.ts; scenes in src/scenes driven by storyboard.json. Shared design components: GridOverlay (3x3 debug), HalftoneBg, EdgeBlurElements, SplitDimBlur (darken + blur one half), IconTextStack (icon 0.5x text, gap 2x line spacing), CaptionGroup (centred on the lower third with UI/icon).

# STYLE B - Gen-Z pastel brand ad

The feel: bright, airy, conversational, fast. Light off-white canvas with pastel gradient washes, huge lowercase kinetic words, real photos of people, a cute black blob mascot as the host, and the product shown as clean UI inside tilted devices. Dark scenes appear only for 2-4 dramatic beats.

## Script pattern (each short line = one beat)
Talk to the viewer in second person, lowercase, 2-6 words per line. The reference flow (times from the reel, ad starts at ~2.0 s):
| Time | Beat | Line / visual |
|---|---|---|
| 2-4 s | Interrupt hook | "Sorry to interrupt" oversized gradient text panning across |
| 4-5 s | Mascot question | mascot + bubble "Quick question" |
| 5-9 s | Empathy | "you are working hard", "putting in TIME EFFORT" with photo cut-outs collaging in |
| 9-12.3 s | Twist | "than you see" pulls back into a wall of ~15 small photo cards with $ amounts |
| 12.5-18 s | Doubt | black "but you", "Doubting your own plans" (words scattered around a photo), "whether you are really going to make it?" with a bar chart and a rolling ball |
| 18.5-21 s | Reframe | mascot "WELLLL...", full photo + stacked text "You don't need a better plan" |
| 21-28 s | The idea | "all you need" + cursor, black label "system" with node tags: clear, proven, personalised |
| 28-32 s | Brand reveal | black "that's where" iridescent text, outline logo letters + mascot on pastel, then solid black logo on white |
| 32-40 s | Product demo | landing page in a tilted monitor ("Your skills have a paycheck.", cursor clicks "Start my quiz"), glass form with sliders dragged by cursor, "Generate my plan", "Generating..." loader |
| 40-43 s | Proof | black dot-matrix field, counter 00,000 -> 35,211 -> 40,000 "real success stories" in neon yellow-green |
| 43-53 s | Features | "what actually works" (scramble on black), roadmap page in tilted frame, "To track your Daily Progress" with tilted plan card inside a circle reveal |
| 53-55 s | AI helper | outline "24/7" + mascot bubble "how can I help you today?" |
| 55-61.5 s | Outcome + CTA | photo "To help you earn your first rupee.", "Turn your skills" + skill list picked by cursor, "income" with waveform and rolling $ values, typing-hands photo + "Take the free quiz today!" |
| 62-64 s | Logo | white, logo typed letter by letter + domain + small credit line |
| 64-66.5 s | Studio sting | black, small studio logo |
Pattern: interrupt -> question -> empathy -> twist -> doubt -> reframe -> idea -> brand -> product demo -> proof -> features -> outcome -> CTA -> logo.

## Pacing
- About 28 beats in 64 s: average ~2.3 s per beat, many 1-1.5 s beats. Hard cuts on the music beat are the main transition.
- The camera is never still: slow push or drift on every beat, oversized words pan.

## Backgrounds (Style B)
- Default canvas: off-white #EEEEF0 to #F4F4F6.
- Pastel washes: large blurred gradient fields (300+ px blur) of lavender #C9B8F5, pink #F4B8D0, peach #F9C6A0, pale yellow #F7E7A6, sky #A9C8F0. Use them behind hero words, logos and UI. Full-frame pastel gradient for the logo reveal.
- Photo scenes: full-bleed photo with a clean white panel for text, or photo cards floating on the off-white canvas.
- Dark beats (2-4 per ad only): pure black #000 with either a dot-matrix particle field (dots ~3-4 px, depth falloff) or pastel light streaks. Use for "but you", "that's where", proof counter, "actually".
- Product demo: blurred landscape/photo background behind glass UI.

## Typography (Style B)
- Clean modern grotesk sans (Inter Display, Satoshi, General Sans or SF Pro style), Medium to SemiBold, tracking -0.03 em, mostly lowercase. A script or serif italic may carry one special word per line.
- Hero words are huge: 120-200% of frame width, cropped by the frame, the camera pans along them with motion blur.
- Fills: lavender -> peach gradient inside the letters, or white text on a gradient bar block; iridescent (lavender, pink, yellow, cyan) gradient text on black; dark text #1A1A1A on white for statements.
- Outline (stroke-only) letters for numbers and logo builds ("24/7", logo letters), then fill to solid.
- Key word emphasis by color (e.g. "TIME EFFORT" in gradient caps, "works" in blue) or by a soft gradient highlighter bar under the line.
- Labels as black rectangles with white text ("system") or colored tag chips (blue, orange, purple) for node diagrams.

## Mascot (Style B host)
- A black circle (18-30% of frame height) with two white rounded-rectangle eyes; no mouth. Soft shadow on light backgrounds.
- Emotions only through the eyes: normal (two tall bars), skeptical (one bar + one dash), blink (eye height to ~10% for 3 frames every 2-4 s).
- Pops in with squash and stretch: scale 0 -> 110% -> 100% in about 8 frames; can sit inside a word or logo (it becomes the dot in the brand mark).
- Speech bubble: black rounded pill with white text, two small tail dots toward the mascot, text typed in ("Quick question", "WELLLL......", "how can I help you today?").
- Use 4-6 times as the narrator and continuity anchor; give it the AI-helper beat.

## Photos and collage (Style B)
- Real-looking photos of people (working, studying, worried, celebrating). Cut-outs (background removed) or rounded cards (8-12 px radius) with soft shadow.
- Collage: 2-4 cards layered at small rotations (-6 to +6 deg), popping in on words; photo walls of 12-20 small cards with $ labels for "everyone else is earning".
- Words placed around a central photo (top-left, top-right, bottom-left, bottom-right), appearing one by one.

## Product UI (Style B)
- Landing page inside a tilted monitor or browser (rotateY about -10 deg, rotateX about 5 deg), camera slowly dollies toward the CTA button, cursor clicks.
- Glass form cards (white 60-70%, 20-30 px blur) over a blurred photo; sliders dragged by the cursor with live values; gradient pill buttons.
- Loader: UI defocuses (blur 0 -> 20 px) while a pastel shimmering pill "Generating..." appears.
- Roadmap / plan pages tilted in 3D with soft shadow, slow pan across.

## Transitions (Style B, learned from the reel)
| Transition | Build | Time in reel |
|---|---|---|
| Hard cut on beat | Most changes; next beat starts exactly on the music hit | throughout |
| Oversized text pan | Camera slides along a word wider than the frame, motion blur | 2.0-4.0 s |
| Pull-back reveal | Hero text shrinks while a wall of photo cards appears around it | 9.0-10.4 s |
| Light-streak wipe | Frame darkens, horizontal pastel light streaks sweep across, settle into a black scene | 12.3-13.0 s |
| Mascot interrupt | Blank canvas, mascot pops big with a bubble, then hard cut | 18.4-19.0 s |
| Zoom-out pull | Label/element pulls back to reveal the space for the next diagram | 22.0-22.6 s |
| Iridescent text slide | On black, a gradient word slides in from the right | 28.0-28.8 s |
| Outline-to-solid logo | Stroke letters on pastel resolve to a solid black logo on white | 29.0-31.5 s |
| Blur-to-loader | UI blurs out as a loader pill appears | 39.0-39.6 s |
| Text scramble | On black, letters scramble then decode into the word | 43.5-44.0 s |
| Circle reveal | A circle mask grows from center with the next scene inside, then fills the frame | 49.8-50.5 s |
| Number morph | Outline numerals change (35 -> 24/7) with the mascot in front | 52.8-53.3 s |
| Typed logo | Logo letters type in one by one on white | 62.0-63.0 s |
Keep effects to one per beat; most beats are hard cuts plus in-shot motion.

## Sound (Style B)
- The reel used a slowed trending track ("Imperius (Slowed)" per the reel label); use a trending, beat-heavy track and cut every beat on its hits.
- SFX are not verifiable from the recording; use the Style A SFX palette (pops on mascot and words, clicks, whooshes on streaks and pans, ticks on counters, key clicks on typing).

## Components to build (Style B)
Mascot (eyes states, blink, squash pop), SpeechBubble (typed), OversizedWord (gradient fill, pan), GradientWash, PhotoCard / Cutout, PhotoWall, ScatterWords, BarChartBall, TagNodes, IridescentText, OutlineToSolidLogo, TiltedDevice, GlassForm (slider + cursor), LoaderPill, DotMatrixBg, NeonCounter, ScrambleText, CircleReveal, LightStreaks, TypedLogo.

# STYLE C - Gen Alpha (cursor-driven UI-metaphor loop ad)

Source: vishy_visuals reel "The sound behind the visuals", a ~25 s looping Pinterest-style "AI content" ad with the Premiere Pro audio timeline visible under the video. The recording was silent, so sound guidance comes from the visible timeline.

The feel: the whole ad is a fake operating system. A black cursor drives the story: it picks an app icon, zooms into the icon, the icon becomes a photoreal or 3D world, a glass search bar types a prompt, results appear as cards, a Save click happens, then a kinetic word roller and a huge 3D headline close it. Every micro-interaction has its own sound. The ad loops: the last frame cuts back to the first.

## Timeline (25 s loop, 16:9 visuals)
| Time | Beat | Visual |
|---|---|---|
| 0-4 s | Dock | Light gray #EEE, small glass dock of 5 app icons, black macOS cursor wanders and hover-grows icons |
| 4-6.5 s | Pick | Cursor hovers the target icon (slight scale-up), click |
| 6.5-7.7 s | Icon zoom-through | Icon bursts into pixel squares, scales into a full brand-color circle, concentric rings, white logo glyph holds 0.4 s, glyph disintegrates into white particles |
| 7.7-14 s | Photoreal scene | Photo meadow, blurred foreground, glass search bar with soft glow; cursor enters from top and clicks; push-in; typewriter text with cyan glow on newest letters and blue caret; pull back; click magnifier; pink bloom on the right chip |
| 14-15 s | Result card | Hard cut to white #F7F9FC, one rounded 3D-character card, gradient background hue-cycles blue, orange, pink, lavender in about 0.8 s |
| 15-18.4 s | Pinboard | Masonry grid of pastel 3D cards slides in around the card; cursor hovers, red Save button appears, click, button pulses and turns gray Saved |
| 18.5-20.5 s | Word roller | Hard cut to black with a blurred keyboard photo; vertical list of words, center word sharp with a blue designer selection box and corner handles, others fade and blur; roll speeds up and lands on "Save" |
| 20.5-21.2 s | Typed headline | Cut to #F4F4F4; "Save" in its box, "the_" typed in light italic with underscore cursor; a fast curved cursor streak leaves |
| 21.2-22.7 s | Hero | White canvas, "Save the" small, "Vibe!" in huge heavy black 3D-extruded type, blue 3D flower top-left, pink-red 3D star bottom-right, small image card with handles; slow push-in |
| 22.7-23 s | Exit | Motion-blur zoom through the text into white flash |
| 23-25 s | Logo | Particles swirl and assemble into the brand logo, hold 1 s |
| 25 s | Loop | Hard cut back to the dock |

## Look
- Light UI canvases (#EEE, #F4F4F4, #F7F9FC) alternate with one photoreal scene and one pure-black beat.
- One brand color (red in the reference) for the icon circle, Save button, logo and a 3D star.
- Pastel 3D-render cards (chibi characters, flowers, fluffy creatures) for the pinboard; AI-generated images work.
- Type: clean grotesk (Inter) semibold for UI and roller; the closing hero word is huge, heavy, black with a 3D extrusion; connector words in light italic gray.
- Designer selection box (1 px blue outline, 4 square corner handles) around the focus word and the hero image card.
- The hero frame follows the edge-element rule: hero word centred, 3D garnish elements in the top-left and bottom-right secondary zones (3D flower, star and extruded hero word can be rendered in Blender).

## Cursor and UI mechanics
- Real arrow cursor, rotates along curved paths, hover grows targets 1.0 to 1.08, click pulse 1.0 to 0.95 to 1.0 in 6-10 frames.
- Cursor path is a Bezier with ease-in-out and a motion-blur streak on fast moves.
- Glass search bar: white 60-70% fill, big radius, soft glow, camera chip, magnifier. Typewriter 1 char per 2 frames, newest letters glow cyan, blue caret, text scrolls left as it grows.
- Save button: red pill appears on hover, pulses on click, becomes gray "Saved". Masonry grid slides in around the focus card.
- Hue-cycling card: step the gradient hue 3-4 times in about 0.8 s.

## Transitions (Style C)
| Transition | Build |
|---|---|
| Icon zoom-through | Icon scales into a full-frame color circle with concentric rings, glyph holds, then disintegrates |
| Particle disintegration | Glyph breaks into white sparks that wipe into the next scene |
| Push-in to bar | Camera pushes into the search bar until the text fills the frame, pulls back after typing |
| Hard cut on action | Search click to result card, pinboard to black, black to gray, gray to hero |
| Grid slide-in | Masonry cards slide in around the hero card |
| Pixel dither dissolve | Short pixel dissolve on the saved card |
| Motion-blur zoom through text | Zoom through the hero word into white flash |
| Particle assembly | Particles swirl into the logo |
| Seamless loop | Last frame cuts to the first frame |

## Sound design (the most important layer in Style C)
From the Premiere timeline: 6 audio tracks over 25 s. A1-A5 hold about 30-40 short SFX clips (about 1.3 per second), staggered across tracks, most with fades or volume keyframes. Clusters of very short clips (about 3 per beat) around the Save interaction and the word roller are tick or key-click series. A6 is one continuous music or ambience bed under the whole sequence with a fade out near the end.
- Per action: cursor move (tiny air swish), hover (soft tick), click (crisp pop), icon zoom (whoosh plus rising sweep), particles (sparkle shimmer), typing (key click per char), search click (bubble pop), hue changes (rapid chimes), grid slide (soft whoosh), Save (click plus soft success pluck), word roller (fast ticks that slow down and land with a thud), hero reveal (impact plus sub), logo assembly (shimmer riser into a clean chime).
- SFX 6-12 dB under the music peak, pan whooshes left/right, every sound within 1 frame of its visual. Final -14 LUFS, true peak under -1 dBTP.

## Components to build (Style C)
Dock, Cursor (path, rotation, click, streak), IconZoom, ParticleBurst and ParticleAssemble, GlassSearchBar (typewriter + glow), HueCycleCard, MasonryGrid, SaveButton, WordRoller (blur falloff + selection box), SelectionBox, Hero3DText, PhotoScene, LoopCut.

# STYLE D - Gen Beta (talking head + purple motion-graphic layers)

Source: a creator explainer reel of about 78 s. A webcam talking head in a home studio, with purple and magenta motion graphics layered over it. The reel has voice audio (mean about -22 dB), so cut every graphic to the spoken word.

The feel: a real person talks to camera, and each key phrase is punched by a motion-graphic layer: a numbered badge, a pink counter, a UI card, a pill prompt, or a 3D product card. The face stays on screen most of the time. Graphics take over for 1-3 s at a time, then the frame returns to the talking head.

## Timeline (about 78 s, sampled from contact sheets at 4 fps)
| Time | Beat | Visual |
|---|---|---|
| 0-2.3 s | Phone prep | Recorder panel. Not part of the ad, ignore |
| 2.3-6.5 s | Studio hook | 3D desk render with a monitor; big white words blur in, one word in red-orange |
| 6.5-8.8 s | Purple intro | Purple gradient field; words with floating 3D product cards and particle dots |
| 9.0-12.8 s | Face + inserts | Talking head in a framed panel; creator cut-out in a tilted 3D card; lower-third lines blur in |
| 13.5-15.5 s | Thumbnail burst | Tilted thumbnail cards burst from the center and overlap into a wall |
| 15.75-18.0 s | Big statement | Huge metallic 3D word scales in and out, then a line with one word in pink |
| 18.0-20.0 s | Prompt pill | Glass pill types a prompt, pink cursor clicks, a generated video appears in a rounded card |
| 20.0-24.5 s | Face + pink flash | Talking head with a pink light flash; key words in magenta bold |
| 24.5-26.5 s | Client card | New project pill, then a client card where the budget counts up and digits roll into pink |
| 33.0-37.0 s | Checklist | Pink-dot checklist lines appear one by one, then tilted UI screenshots slide in |

## Look
- Purple gradient field (#2B0A3D to #8A1FA8) with a soft bloom; dark #0B0710 for UI cards.
- One hot accent: pink-magenta #FF2E88 for counters, bold keywords and checkmarks. Red-orange #FF5A1F only for one headline word.
- Talking head: warm home-studio light with a blue rim light on the left. The face is never covered for more than 1 s.
- Typography: heavy grotesk (Inter Black / Poppins Bold) for key words, light weight for the rest. A key word is bigger, pink or blurred-in; never a full sentence in pink.
- Layout: in 9:16 the face sits in the upper third and graphics/captions group on the lower third; in 16:9 side-by-side, the face takes one half and the other half is darkened and blurred for the graphic.
- The 3D desk render and the metallic 3D word can come from Blender (see Asset rule).

## Graphic types (each is one layer over the face)
- Numbered badge: a small pink-outlined number top-right (1, 3, 8 ... 30) with a gauge dial, counting up as the speaker moves through points.
- Pink counter: a budget or number rolls digit by digit into its final value, with a short blur on each digit.
- UI card: dark glass card with a logo pill, a field and a checklist; lines appear one by one.
- Prompt pill: rounded glass input, typed text, pink cursor clicks, output card appears.
- Chat bubbles: rounded pills that type in one by one, about 0.6 s apart.
- Thumbnail burst: 10-20 tilted cards spring out from one point, then settle into a wall.
- Lower third: 1-2 words blur in under the speaker's chin and hold 1-1.5 s.

## Transitions (Style D)
| Transition | Build |
|---|---|
| Blur-in words | Words fade up from blur 12 to 0 px, 8-10 frames each, one after another |
| Pink flash | Full-frame pink light for 0.3-0.5 s over the face, then back to the talking head |
| Split color wipe | Vertical white and magenta bars sweep across (about 6 frames) and reveal the next graphic |
| Blur cut | Hard cut with a 4-frame blur into the next layout |

## Sound design (Style D)
- Voice is the master track. Music is a low purple bed (about 18 dB under voice) with a bass hit on each big graphic.
- Every graphic has one SFX within 1 frame: blur-in word = soft swish; pink counter = tick per digit; UI card = soft click; prompt pill = key clicks per char, then a pop on the cursor click; thumbnail burst = light pops; pink flash = short impact.
- Keep SFX 6-10 dB under voice. Final -14 LUFS, true peak under -1 dBTP.

## Components to build (Style D)
NumberBadge (with gauge), PinkCounter (digit roll), GlassUICard, PromptPill (typed + cursor), ChatBubbles, ThumbnailBurst, LowerThird (blur-in), PurpleBg, PinkFlash, SplitWipe, TalkingHeadFrame.

# STYLE E - AI ad (UI-first product reveal)

Source: six reference reels, 17-30 s each: a Grok-style concept ad (vishy_visuals), a Spotify-style audio ad (qasim.motion), a ChatGPT-style ad (qasim.motion), a Gemini 3 ad (maxmill_ae), a Google Drive ad (madebyext), and a red-screen AI tool reel (stepan.straufvfx, 27 s) that has the light-streak and ring transitions below. Use it for AI tools, app launches and short product ads where a prompt box or UI does the storytelling. The reels have phone quick-settings and recorder panels at the start and end; ignore them.

The feel: the product is shown as a UI: a glass prompt pill, a model dropdown, a file or upload card, a progress pill. Text arrives as short slides and word reveals (2-5 words per line), never as paragraphs. The logo is built from a sparkle, a ring, a numeral, a light streak or particles, not dropped in.

## Timeline pattern (20-30 s)
| Time | Beat | Visual |
|---|---|---|
| 0-2 s | Logo or shape intro | One glowing shape (ring, sparkle, numeral) forms from particles or a light beam; a 3D torus or sparkle may spin |
| 1.5-2.5 s (red-screen reel) | Ring logo | A red-orange glowing ring with a small sparkle and a wordmark inside it wobbles on the screen |
| 2-6 s | Greeting or question | A line such as "Good evening, <name>" slides in above a glass prompt pill |
| 6-12 s | UI action | A chip or dropdown opens (Auto / Fast / Expert / Heavy, or a list of model names), an upload zone or file menu appears, cursor clicks |
| 12-18 s | Typed prompt | Prompt types into the pill ("Generate me a lake photo", "Why is Claude actually so good?"); the pill then shows a dot-grid or "Analyzing..." glow while the result forms |
| 18-24 s | Result | Image or video card expands from the pill to full frame; a document card shows text lines flipping in 3D; upload progress bars fill and a green check says "Success!" |
| 24-30 s | Logo / CTA | The sparkle morphs into the wordmark (numeral "3" dissolves into "Gemini 3"), or a line types out on white: "Keep everything. Share anything." |

## Text slide animations (learned from the reels)
- **Word blur-in slide:** each word starts 40-60 px to the right with blur 10-12 px, settles in 8-10 frames, one word every 3-5 frames ("Global Immersion", "Where should we start?").
- **Letter-by-letter reveal:** characters appear one by one with a blinking cursor. Used for the closing line ("Its an experience") and prompts.
- **Line slide-up with pill chips:** a line rises from 20-30 px while small pill chips beneath it fade in one after another at 2-4 frame gaps.
- **Logo word morph:** a word cross-fades through blur into the next word ("Purity of Motion" -> "Spotify"), letter spacing tightens over 10 frames.
- **Word swap with orange glow (red-screen reel):** one title word ("Code", "Build", "Learn") blurs out upward while the next blur-ins from below; only the newest word glows orange, then cools to cream white over about 6 frames. Hold each word 0.6-0.8 s.
- **Scramble-decode:** letters flicker through random glyphs for 4-6 frames, then lock to the final word.
- **Typed headline with a switch word:** "Save" sits in a box while "the" types after it in light italic; then a line wipes to the next word.

## UI animations (learned from the reels)
- **Glass prompt pill:** dark glass (#0B0D12 at 80%, 1 px white 12% border, soft glow of the brand color), 40-60 px tall, fully rounded. Left: plus icon; middle: typed prompt; right: mic and send button. The pill slides up and grows wider as the prompt gets longer.
- **Model dropdown:** a small chip ("Auto" with caret) opens a panel of 4-5 rows that spring open from the chip (scale 0.9 -> 1.0, 10-12 frames). The cursor hovers and clicks a row; the chip label updates.
- **Cursor clicks on UI:** a black cursor enters from the edge on a curve, clicks the chip or send button; the target scales 1.0 -> 0.95 -> 1.0.
- **Analyzing / thinking loader:** the pill glows blue, a spinning ring or dot grid pulses, the text reads "Analyzing..." or "Thinking about your request" for 1-2 s.
- **Upload zone and progress:** a rounded card shows "Upload Document" or "Upload file / Scan document / Take photo / Upload folder" options; after click, 2-3 progress bars fill green and a check mark pops in with "Success!".
- **New folder dialog:** a small dark dialog with a text field; the title types ("Request a project") and an Upload button glows.
- **Document card flip:** a document card with text lines appears in 3D (rotateX ~20-30 deg), lines flip in one by one, then it squares off.
- **Image expansion:** a small image card in the pill scales up to full frame with a soft blue halo, then sits in a glass window.
- The greeting line sits above the pill at the pill's width or narrower, and the pill + line group is centred; the click target ends in the centre box.

## Transitions (Style E, learned from the reels)
| Transition | Build | Frames (30 fps) |
|---|---|---|
| Light-streak draw | A thin glowing orange curve (a light ribbon, about 2-3 px core with a 20-30 px glow) draws itself across the dark frame from one edge, leaving a glass card or pill where it ends. The card's content (chips, text lines) fades in right behind the streak's head | streak 18-24, card reveal 8-10 after |
| Light-streak to text lines | The streak smears horizontally into 3-5 blurred orange bars, then the bars sharpen into real text lines of a document card (text appears line by line from the streak's wake) | 20-28 |
| Ring portal | A red-orange ring grows from a small point (a sparkle) to fill the frame at a bit above 1.0 scale per frame, with the wordmark inside it; the ring's inner area is then the next scene. Use this when the logo opens into the product | expand 20-28 |
| Ring pulse-in | A dark frame with a small orange sparkle; a thin ring draws around it and thickens, then the wordmark fades in inside the ring | 14-18 |
| Glass card rise | A glass pill or card rises from below the frame with blur 8 -> 0 and settles, then the dropdown springs open | 10-14 |
| Color wipe | White and brand-color vertical bars flash across (about 6 frames), then the next layout | 6 |
| Card expand | A pill or thumbnail grows to full frame; the rest of the layout fades behind it | 12-16 |
| Torus or sparkle spin | A 3D shape spins and grows to fill, then cuts to the next screen (render the torus in Blender for real glass/metal shading) | 16-24 |
| Numeral dissolve | A large numeral dissolves into dots and reforms as a wordmark | 16-22 |
| Blur-to-loader | The UI blurs out as the "Analyzing" pill appears | 8-10 |
| Hard cut to dark | A bright frame cuts to a dark frame with a small sparkle, which starts the next ring | 0 |
| Hard cut to white | Dark frame cuts to a white canvas for the closing line | 0 |
Use at most two ring or streak transitions per ad. Use the light-streak draw as the main "UI appears" transition and the ring portal as the "logo or hero opens" transition.

## Look
- Dark canvas (#0A0B10 to #14161E) with a soft blue or purple glow behind the UI (#1E4FFF or #6B2BD9 at 30-40% opacity). For a warm AI reel, use a red-orange field (#C8201E to #FF5A1F) with the light streaks in #FF8A2A.
- Glass UI: white 6-10% fill, 1 px border, radius 20-28 px, soft shadow.
- One accent per ad: blue (#2563EB) for the Gemini/Drive look, orange-yellow for the ChatGPT look, pink for the audio look, red-orange for the warm look. Everything else white or gray.
- Type: Inter or SF Pro, semibold for UI, light for connector words; the closing line is large black or white with a light gray second line. Warm reels use a serif-like cream type (#FFE9D6) for title words (this is the secondary font; keep it for title words only).

## Sound (Style E)
- The reels are visual references and their audio is not verified. Use a soft ambient pad under the whole ad, with SFX on every click (tick or click), on every dropdown open (soft pop), on each typed key (light key click), on the light-streak draw (soft whoosh with rising pitch), on the ring portal (low swell plus a short chime at full size), on the "Analyzing" start (soft whoosh), on the result reveal (light chime), and on the logo landing (short shimmer).
- Final -14 LUFS, true peak under -1 dBTP.

## Components to build (Style E)
GlassPrompt (typed text + send), ModelDropdown (chip + springing rows), ClickCursor, AnalyzingPill (glow + dot grid), UploadCard (progress bars + check), FolderDialog (typed title), DocFlipCard, ExpandImage, LightStreak (bezier draw with glow), StreakToText, RingPortal (scale-to-fill ring with wordmark), RingPulse, WordSwapGlow (blur up/in, orange then cool), GlassRise, LightBeam, ParticleSparkle, TorusSpin, NumeralDissolve, ColorWipe, WordBlurSlide, LetterReveal, ScrambleText.

# STYLE F - Long-form lime explainer (default for every long video)

Source: a before/after reel the user shared (Nov 2026, phone screen recording, 36 s of a long-form YouTube edit; caption "Had lots of fun editing this long-form video"). Top = After (16:9 edit), bottom = Before (raw webcam). The creator explains a YouTube client system: 3 videos, Attract / Nurture / Convert, a posting calendar, and "THE EXACT BLUEPRINT TO GET CLIENTS FROM YOUTUBE". Sound was not analysed; follow the user's sound instructions per video.

The feel: the talking head carries the video (about 55-65% of screen time). On every key idea the frame cuts to a full-screen motion-graphic insert (1.5-5 s) built from one small reusable design system: dark olive background, translucent olive cards, one neon lime accent, a handwritten script label, a heavy sans title. The same pieces come back again and again (the row of 3 video cards returns with new labels), so the whole long video feels like one designed system, not random graphics.

## Timeline (from the reference, After video time)
| Time | Beat | Visual |
|---|---|---|
| 0-1.6 s | 3-video row | Three olive video cards (number tab 1/2/3 top-left, faded giant "?" watermark, lime play button) with handwritten labels "Attract" and "Nurture" and curved arrows |
| 1.6-2.2 s | Talking head | Hard cut back to the webcam |
| 2.2-3.6 s | Magnet / attract | A lime circle with a magnet icon pops in centre; thin concentric rings expand; small lime people icons orbit and get pulled into the magnet, then vanish |
| 3.75-5.25 s | Cards slide in | The 3 video cards slide in from the left one after another (1, 2, 3), slight tilt that straightens, row settles centred |
| 5.5-7.75 s | Camera along the row | Camera pushes in and pans right card to card; script labels write on per card ("Attract", "Nurture", "Convert") with hand-drawn arrows |
| 8.0-9.6 s | Talking head | |
| 9.6-10.5 s | Progress line | A thin white timeline with a red playhead dot sweeps across the lower third over the talking head (video-length idea) |
| 10.5-11.4 s | PiP shrink | The talking head shrinks into a rounded card (with the red progress line still on it) and drifts right, so the face itself becomes a video card |
| 11.5-12 s | Row returns | The card row slides in from the right |
| 12-17.75 s | Labelled cards | Cards now carry heavy uppercase titles: "WHAT THOSE 3 VIDEOS ARE?", "WHY THEY WORK?", "HOW TO USE THEM?"; each new title arrives with a short glitch/scramble; camera pans right one card per sentence |
| 18-20.5 s | Calendar | A dark glass "This month" calendar card with a lime top bar; day numbers fill with lime circles one by one (posting schedule) |
| 20.75-31.4 s | Talking head | Long hold (10 s) while he explains; no graphics |
| 31.5-34.4 s | Blueprint | "THE EXACT BLUEPRINT" (heavy lime-cream sans, word by word with blur-in) and "TO GET CLIENTS FROM YOUTUBE" (white, smaller) at the top; a lime wave line draws left to right with 3 lime icon circles on its peaks and valleys (magnet, handshake, calendar), big outlined numbers 1, 2, 3 and labels Attract / Nurture / Convert with one small grey subline each |
| 34.5 s+ | Talking head | |

## Look
- Background: dark olive to near-black gradient (#0F100A at the edges to #2A2C0C in a soft glow area), a large blurred lime glow blob behind the hero, very soft vignette. No grid.
- Accent: neon lime about #D9EE2A (glow #EEFF5A); used only for play buttons, icon circles, the wave line, filled calendar days and title highlights (10%).
- Cards: translucent olive (#4A4F12 at 55-70%), 1 px lighter border, radius about 10-12 px, a small lime quarter-circle tab in the top-left corner with the number in dark ink, a giant faded "?" or icon watermark inside at 8-12% opacity (30%).
- Type: heavy geometric sans (e.g. Clash Display / Gilroy / Montserrat ExtraBold) uppercase for titles, white or cream with the key words in lime; a handwritten script (e.g. Caveat / Kalam) in white for labels, always with a hand-drawn curved arrow; a small grey sans for sublines.
- Talking head: graded to the same palette, with the lime practical light in the room kept visible, warm skin, darker background (see colour-grading-expert); the A-roll and the graphics share one colour world.

## Insert recipe (use for every key idea in a long video)
- **Pick from the script:** a list of 3 (cards row), a process (wave line with numbered steps), attraction or growth (magnet with orbiting people), time or consistency (calendar filling), video length or retention (progress line), a big promise (title + diagram). One insert per idea; never decorate small talk.
- **Duration:** 1.5-5 s per insert, 2-3 inserts per minute, talking-head holds of 5-12 s between them. Holds under 1 s are fine for a quick reaction.
- **Reuse the system:** the same card component, same icon circles, same fonts; when an idea returns, bring the same graphic back with new labels (the viewer recognises it).
- **Layout:** one hero group in the centre box; script labels in the outer boxes with arrows pointing at the hero; titles in the top third, diagram in the middle.
- **Text:** short (2-5 words per title, question form works: "WHY THEY WORK?"); label every step with one word + one small subline.

## Transitions (Style F)
| Transition | Build | Frames (30 fps) |
|---|---|---|
| Hard cut A-roll <-> insert | On the spoken keyword, no effect | 0 |
| PiP shrink into a card | Talking head scales to about 55% with rounded corners and drifts aside, becoming a video card in the graphic | 18-24 |
| Slide-in row | Cards slide in from one side one after another (stagger 4-6 frames), slight rotation that straightens, spring settle | 14-20 |
| Camera pan along the row | Camera pushes in 1.2-1.4x and pans card to card on each sentence, smootherstep, motion blur | 16-24 per card |
| Glitch title swap | New title arrives through a 3-5 frame RGB-split scramble | 4-6 |
| Pop + rings | Icon circle scales 0 -> 110% -> 100% with 2-3 thin rings expanding behind it | 10-14 |
| Line draw | Wave/progress line draws left to right; icons pop as the line reaches them | 20-40 |
| Calendar fill | Day circles fill one by one, 2-3 frames apart | 30-60 |
Keep the camera inside an insert always moving slightly (1-3% push or drift); speed-match the pan between cards (story-documentary smoothness rules).

## Sound (Style F)
- The reference audio was not analysed. Voice is the master. If the user asks for sound: soft pop on each card and icon, a short swish on slide-ins and pans, a glitch tick on title swaps, ticks on calendar fills, a light riser into the blueprint, low bed music 18-20 dB under the voice. If the user says no sound, keep only the voice.

## Components to build (Style F)
OliveBg (gradient + lime glow blob), VideoCard (number tab, ? watermark, play button), CardRow (slide-in + pan), ScriptLabel (handwritten write-on + curved arrow), MagnetOrbit (icon circle, rings, orbiting people pulled in), ProgressLine (red playhead sweep), PipShrink (A-roll to card), GlitchTitle, CalendarFill, WaveBlueprint (line draw + numbered steps + icon circles), TitleBlurIn (word by word, key words lime), TalkingHeadGrade.

# TEXT ANIMATION LIBRARY (use in Style A to F)

Source: a mayank.videoeditor reel with 5 text animations on a dark-red glow background. Each one types or reveals a line and gives the newest letter or word a hot orange glow that cools to white as the next one arrives. Pick ONE animation per line and do not animate every line: max 1-2 animated lines per 10 s, none on emotional beats.

## Shared recipe
- Background: near-black #050507 with a soft dark-red/orange radial glow rising from the bottom (#7A1A00 at 30-45% opacity, 300+ px blur).
- Text: white, clean grotesk (Inter/Poppins) Medium-SemiBold, about 5-6% of frame height, centered, tracking -0.01 em.
- Glow: orange #FF8A00 core, #FFB020 highlight; outer glow 0 0 12 px #FF6A00 at 80% plus 0 0 30 px #FF3D00 at 40%.
- Heat cooling: the newest unit (letter or word) is orange with glow, then over 6-10 frames the color lerps to white and the glow fades to 0.
- Hold the finished line 0.6-1.0 s, clear with a 4-6 frame fade, 0.2 s empty beat before the next line.
- Keep lines inside the safe margins (the reference line touched the like button; avoid that).

## The five animations
1. **Advance Typewriter**: letters appear left to right at about 1 char per 2 frames (30 fps) with 1-3 frame random jitter. A glowing orange cursor streak (1.2x cap height, flicker 80-100%) sits at the head with a motion-blur trail over the last 1-2 letters. The newest letter is orange, sheared and blurred, snapping sharp white 3-4 frames later. A 25-char line takes about 1.7 s. SFX: soft key click per char, quiet sizzle.
2. **Glowing Text**: each word fades up as a glowing orange-yellow block (blur 8 -> 0, scale 0.95 -> 1.0, 8-10 frames) with a strong halo, then cools to white while the next word arrives. An orange asterisk/star glyph rides at the edge of the newest word. The line re-centers smoothly as words are added (ease-in-out 8-12 frames). SFX: soft whoosh + shimmer per word, a chime on the last word.
3. **Right Slide In**: each word slides in from the right (offset 40-60 px, cubic-bezier(0.16,1,0.3,1), 8-10 frames) with motion blur and fade 0 -> 100%. Newest word orange with halo, older words white. Line grows to the right from the first word. Word gap 0.2-0.25 s, 5 words about 1.3 s. SFX: tiny swish per word.
4. **Glowing Bounce**: each word drops from 30-40 px above, overshoots 8-10 px below and settles (spring, 12-16 frames) with a -3 to +3 deg rotation that straightens. Newest word yellow-orange #FFB000 with stronger glow; placed words keep bobbing 2-3 px for a few frames. Word gap 0.2 s. SFX: soft pop/boing per landing, ting on the last word.
5. **Pixelate**: terminal-style typing at 1 char per 2 frames. The head is an orange/red PIXEL block cursor (4-8 px squares, 2-3 pixels tall) that flickers like a low-res sprite. Each letter mosaics in (8 px -> 1 px over 3 frames) then resolves crisp white; orange pixel specks trail for 2-3 frames. 15 chars take about 1.6 s. SFX: digital blip per char, crunchy click on the last.

## Where to use
- Style A: Advance Typewriter for prompts/inputs, Right Slide In for headlines; swap orange for the brand accent.
- Style B: Glowing Bounce for fun lines; use the pastel gradient (lavender, pink, peach) as the glow and dark text #1A1A1A on the light canvas.
- Style C: Advance Typewriter for the search bar text, Pixelate for cursor/OS moments, Glowing Text for the hero reveal.
- Style D: Right Slide In for lower thirds, Glowing Text in pink instead of orange for key words.
- Style E: Advance Typewriter inside the glass prompt pill, Glowing Text for the closing line, Glowing Bounce for the feature list, the word swap with orange glow for title words.
- Style F: Glowing Text in lime for blueprint titles, Right Slide In for card titles, Pixelate for the glitch title swap.
- In every style, the special word of a line may switch to the secondary script/serif font while it glows.

## Components to build (text)
TypewriterGlow (head cursor + cooling), GlowWord (fade-blur-up + cool), SlideWord (offset, blur, cool), BounceWord (spring + rotation), PixelType (mosaic resolve + pixel cursor), GlowBackground, LineClear.

## Quality checklist
- [ ] Asset table shown and every asset received (user / Gemini / Wan with approved credit cost / Blender) before building; nothing faked
- [ ] First action within 2 s, no logo intro (Style F: the hook line is spoken on the talking head; first insert within about 10 s)
- [ ] One idea per beat, 2-4 word headline, max 3 supporting items, headline readable 1.2 s+ (Style B: 1 s+ for 2-3 word lines)
- [ ] Brand sheet done: palette 60-30-10 from the brand colour, one main sans (~80%) + one secondary script/serif for special words, one radius system, one animation logic
- [ ] Each beat has a scene logic (one-object / two-object / UI) and a reference; hero in the centre box or on a third; two elements in opposite halves; contrast only on the focus element
- [ ] UI focus (button + cursor) ends in the centre box; text 1-2 lines and small; icon = 0.5x text height with a 2x line-spacing gap; UI under text no wider than the text; 9:16 caption groups centred on the lower third
- [ ] Style A: one accent color only, on key number, active button, progress, cursor. Style B: pastel palette + black, dark beats limited to 2-4. Style C: one brand color + pastel 3D images, one black beat. Style D: one pink accent, purple bed, face on screen 60%+ of the time. Style E: one accent per ad, glass UI, UI shown before any paragraph text, light-streak or ring transition at most two per ad. Style F: talking head 55-65% of the time, 2-3 inserts per minute, one lime accent, inserts reuse the same card/icon system
- [ ] Radius system 16/24 px (Style F 10-12 px), 1 px border, soft shadow
- [ ] Nothing fully static
- [ ] Stagger 3-6 frames; spring for UI, ease-in-out for camera, nothing linear
- [ ] Style A: every beat change is a spatial transition. Style B: cuts land on music beats, one effect per beat at most. Style C: hard cut on every click or action. Style D: each graphic lands on a spoken keyword. Style E: light-streak draw or color wipe between UI screens. Style F: inserts cut in on the spoken keyword; PiP shrink or slide-in for continuity
- [ ] Flash, inversion, value pop at most once each (Style D: pink flash max 1 per 10 s)
- [ ] Tabular counters decelerating into final value
- [ ] Every click/pop/counter/transition has SFX within 1 frame (only when sound is wanted)
- [ ] CTA holds 4 s+ with logo, promise, button, URL (Style C: logo holds ~1 s then loops)
- [ ] Style B: mascot appears 4-6 times with consistent eyes and bubble style
- [ ] Style C: last frame matches first frame; continuous music bed on its own track; a sound for every cursor move, hover, click, key and whoosh
- [ ] Text animations: one per line, newest unit glows then cools to white, glow uses the style's accent, max 1-2 animated lines per 10 s, lines inside safe margins
- [ ] -14 LUFS, true peak under -1 dBTP
- [ ] Stills checked at every beat (with the 3x3 grid overlay): no clipped text (except intentional oversized words), nothing touching edges, readable on phone