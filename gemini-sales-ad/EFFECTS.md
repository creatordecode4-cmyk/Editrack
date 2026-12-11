# EFFECTS.md: GeminiSalesAd30s

Every secondary-motion, bounce and transition effect, with where it appears and its settings.
Timings are at 30 fps (frame / 30 = seconds). Code references are in `src/`.

## Global spring and easing system (`src/theme.ts`)

| Name | Remotion spring config | Damping ratio | Overshoot | Used for |
|---|---|---|---|---|
| `SPRING_UI` (default) | stiffness 170, damping 18, mass 1 | 0.69 | ~5 %, single soft overshoot | every UI entrance: tiles, panel, inner UI, answer blocks, pills |
| `SPRING_TEXT` (gentler) | stiffness 140, damping 16 | 0.68 | ~4 % (of a 56 px slide = 2-3 px) | `/text-slide-in` words |
| Glow-bounce text | stiffness 140, damping 13 | 0.55 | ~12 % of a 32 px drop = 4 px (< 8 % of the 104 px type) | hook headline |
| `SPRING_SNAP` (snappier) | stiffness 260, damping 20 | 0.62 | ~8 % | buttons, small icons |
| `SPRING_CAM` (transitions) | stiffness 170, damping 19 | 0.73 | ~3.5 % of the camera move | push, star-matte landing, carousel pan |

- Exits use ease-in cubic (`exitIn`, `easeInCubic`), with no bounce.
- Camera moves inside a scene use ease-in-out cubic; nothing on UI or text is linear.
- Bounce amplitude is the same family across the whole film (soft overshoot 3.5-5 %, squash 6 %).

## Effects by scene

| # | Effect | Scene / time | Settings |
|---|---|---|---|
| 1 | Sparkle grow + bloom | HOOK 0.0-0.7 s (f0-20) | scale 0 → 1 with `SPRING_UI`; glow PNG 660 px, opacity 0.5 ± 0.08 pulse |
| 2 | Sparkle main spin | HOOK 0-3.3 s | Blender turntable, 4° → 50°, ease-out cubic; neighbouring renders (1.5° apart) cross-blended for sub-frame smoothness |
| 3 | Sparkle wobble (secondary rotation) | HOOK + REVEAL until 8.7 s | rotateZ = 3° · sin(2π · 0.42 Hz · t), fades out before the flatten |
| 4 | `/text-glow-bounce` | HOOK "Your next idea," f6/10/14, "started already." f20/25 | drop 32 px, rotate -3° → 0, spring 140/13, newest word Gemini-blue glow cools to white over 10 f |
| 5 | PUSH INTO UI WINDOW | 2.6-3.5 s (f78-104) | `SPRING_CAM`; window scale 0.34 → 1.0 (lands with ~2.3 % overshoot = 3.5 % of the move); hook sparkle scale 1 → 3.6, text 1 → 4.2 (foreground moves faster); motion blur f79-100 (`CameraMotionBlur`, 180° shutter, 8 samples) |
| 6 | Glass tiles lag + overshoot | PROBLEM f81/83/85 | each tile follows the camera with `SPRING_UI` delayed 3 / 5 / 7 f; depth scale 0.18 → 1, ~5 % overshoot on settle |
| 7 | Glass tiles depth drift | PROBLEM 3.2-8.3 s | y ± 7 px, scale ± 1.4 %, rotateY ± 2.5°, rotateX ± 3°, different phase per tile; contact shadow follows |
| 8 | Tabs popping in ("too many tabs") | PROBLEM f110-150 | 10 extra tabs, one every 4 f, `SPRING_UI` from the tab base |
| 9 | `/text-typewriter` + caret bounce | PROBLEM "Too many tabs." f112 (2 f/char), "Too little time." f148 | newest char glows blue for 3 f; caret blinks every 15 f, each blink-on pops scaleY 0.82 → 1 (spring 260/14) |
| 10 | STAR-MATTE REVEAL | 7.5-8.4 s (f226-252) | mask = the supplied sparkle silhouette, size 0 → 4600 px with smootherstep; gradient edge glow from the pre-blurred sparkle (opacity 0.95, fades over the last 8 f); outgoing scene keeps pushing 1 → 1.08 and dims 45 %; incoming content lands 1.08 → 1.0 with `SPRING_CAM` (~3.5 % overshoot) |
| 11 | Sparkle anticipation | REVEAL f262-268 (8.7-8.9 s) | pull-back scale 1 → 0.95 over 6 f, then back to 1 over the flatten |
| 12 | Sparkle flatten | REVEAL f268-291 (8.9-9.7 s) | 24 Blender renders: tilt 14° → 0, thickness and bevel → 0 (smootherstep) |
| 13 | Logo landing thud | REVEAL f292-305 | 5 f cross-fade from the last flatten render to the 2D logo; scale 1 → 1.045 → 0.99 → 1 (3 / 8 / 13 f) |
| 14 | Logo refraction sweep | REVEAL f296-316 | soft white band (55 %) masked to the logo shape, screen blend |
| 15 | `/text-slide-in` (spring overshoot) | REVEAL "Meet Gemini." f288 (6 f gap); sub-line f304 (3 f gap) | 56 px slide, `SPRING_TEXT`, blur 8 → 0 over 8 f, newest word glows then cools |
| 16 | TILT-ORBIT | 12.6-13.6 s (f378-408) | outgoing: rotateY 0 → -38°, translateX -300 px, ease-in, faded by f390; incoming panel: perspective 1200 px, rotateX -22° → 0, rotateY 18° → 0, scale 0.6 → 1.0 with `SPRING_UI` (peaks ~1.02 = 2 % overshoot) |
| 17 | Panel inner wave | DEMO f388-406 | top bar, sparkle + greeting, 3 suggestion rows, Chat/Task, prompt pill: 4 f after the panel, 3 f stagger top to bottom, translateY 18 → 0 with `SPRING_UI` |
| 17b | Send button swap | DEMO f454-466 | round waveform button (72 px, #192967) turns into the blue up-arrow (#1F3B9C) with `SPRING_SNAP` and a 12 % pop; arrow rises 10 px into place; mic stays |
| 18 | Prompt `/text-typewriter` | DEMO f452-507 (15.1-16.9 s) | 1.1 f per char (50 chars), caret blink bounce as #9 |
| 19 | In-scene camera push | DEMO f450-530, back f540-572 | scale 1 → 1.025 around the Generate button, ease-in-out cubic |
| 20 | 3D cursor move + trail | DEMO f510-526 | quadratic Bézier arc, ease-in-out cubic; ghost trail (4 copies, opacity 0.22 → 0) only while speed > 8 px/f |
| 21 | Cursor follow-through | DEMO f526-533 | tip drifts 3 px past the target along the travel direction and returns (half-sine) |
| 22 | Cursor anticipation | DEMO f533-536 | scale 1 → 1.03 and 3 px pull-back up-left |
| 23 | Cursor click squash | DEMO f537-547 (click at 17.9 s) | 0.92 for 2 f (f537-538) → 1.0 (f539) → 1.04 (f541, 4 % overshoot) → 0.99 → 1.0 (f547); shadow tightens while pressed |
| 24 | Button press + ripple | DEMO f537-555 | button 1 → 0.95 → 1 (`SPRING_SNAP`); ring 0 → 160 px, opacity 0.85 → 0 over 18 f |
| 24b | Analyzing glow pill (from the Gemini 3 reference ad) | DEMO f541-563 | blue pill 380×92 pops in with `SPRING_SNAP` (0.85 → 1), spinner 26°/f, bloom 40 → 90 px + 120 px halo, dot-matrix field behind; screen floor glow lifts 35 %; exits ease-in (scale −12 %, fade) f556-563 |
| 25 | Answer blocks drop + shadow shift | DEMO f560 / 566 / 572 (6 f stagger) | drop 48 px with `SPRING_UI`; shadow y 40 → 14 px, blur 56 → 26 px as they land |
| 26 | Glow word reveal | DEMO from f568, 2 f per word | blur 8 → 0, scale 0.95 → 1; keywords stay lit (light blue, SemiBold, blue glow) |
| 27 | Cursor exit | DEMO f630-656 (21-21.9 s) | ease-in cubic to off-screen, trail on, no bounce |
| 28 | GLOW PILL MORPH | 21.6-22.4 s (f648-672) | panel recedes (scale 1 → 0.94, ease-in, gone by f659); Generate pill → benefit pill: position smootherstep, width/height ease-out cubic (72×72 → 1040×124), glow sin-bell up to 60 px, one light sweep f658-672 |
| 29 | Benefit pill squash-and-stretch | BENEFITS lands f672 / 697 / 717 | stretch 0.96 × 1.06 in flight, squash 1.06 × 0.94 on contact (6 %), recover 0.98 × 1.03, jiggle 1.01 × 0.99, settle by +18 f; pills 2-3 also drop 90 px with `SPRING_UI` |
| 30 | `/text-slide-in` benefit lines | BENEFITS f672 / 695 / 715 | as #15, 4 f word gap |
| 31 | MOTION-BLUR CAROUSEL PAN | 25.5-26.7 s (f766-800) | camX 0 → 2100 px with `SPRING_CAM` (~3.5 % overshoot = ~70 px, then back); shared by both groups (speed match); motion blur f767-794 (180° shutter, 8 samples) |
| 32 | CTA URL pill landing (thud) | CTA f802-828 | drop 70 px with `SPRING_UI`, squash/jiggle as #29 (contact f810) |
| 33 | CTA light sweep | CTA f826-848 | 22 % white band across the pill |
| 34 | CTA glow pulse | CTA f770-855 | glow 500 px, opacity 0.5 ± 0.07, pulse decays to still by f855 |
| 35 | Final hold | f855-899 (1.5 s) | `driftFrame` freezes every ambient motion; the frame is static |

## Rules check

- **At most 3 secondary effects at once.** Busiest moments: PROBLEM (tile drift, tabs popping, caret bounce) and DEMO f526-547 (follow-through/squash, button press, ripple).
- **Headline readable for at least 1.5 s per scene:** Hook 1.6 s (f35-84), Problem 1.5 s (f180-226), Reveal 2.6 s (f300-378), Demo answer 1.7 s (f600-650), Benefits 1.6 s (f725-772), CTA 2.5 s (f826-899).
- **Motion settles by the end of each scene:** every spring has settled at least 10 f before the next transition starts.

## Sound sync (`tools/make_sound.py`, `public/audio/cue_sheet.txt`)

| Cue | Frame | Level (pre-master) |
|---|---|---|
| Hook shimmer | f1 | -30 dB |
| Push: deep swoosh, peak mid-move | peak f86 | -19 dB |
| Star-matte: reverse swell into the reveal | peak f246 | -20 dB |
| Sparkle flatten: low thud | f292 | -21 dB |
| Tilt-orbit: air swish, L → R | peak f390 | -22 dB |
| Cursor press: click | f537 | -20 dB |
| Glow pill morph: flutter sweep | peak f660 | -23 dB |
| Carousel: doppler fly-by, L → R | peak f777 | -20 dB |
| CTA pill landing: low thud | f810 | -22 dB |
| Ambient pad (Cadd9) | 0-30 s, ring-out over the hold | -28 dB |

Master: -19.3 LUFS integrated (kept low on purpose; there is no voice-over), look-ahead limiter at most 5 dB (on the click).

## Background (all scenes)
| Effect | Settings |
|---|---|
| Horizon glow | radial ellipse 70 × 38 % at the bottom edge, #1E4FFF 30 % → #142664 16 % → navy; breathes ±2 % |
| Depth sparkles | 5 Blender sparkle renders, 30-120 px, blur 4-9 px, opacity 0.18-0.32, in the outer grid squares; rotate within 0-50° and drift ≤10 px; frozen in the CTA hold |
| Film grain | static fractal noise, overlay at 5 %, stops gradient banding |

## Liquid glass (all glass elements)
`src/components/LiquidGlass.tsx`: Chromium `backdrop-filter: url(#svg) blur() saturate(1.7) brightness(1.06)`. The SVG filter is an `feDisplacementMap` driven by a rounded-rect normal map (convex profile, power 2.2) generated on a canvas, so the backdrop bends at the rim like thick glass. Light: bright inset rim top-left (key), softer rim bottom-right, 1 px light edge, inner glow, top specular sheen, contact shadow.

| Element | Scene | Size | Bezel / refraction / frost / tint | What it refracts |
|---|---|---|---|---|
| App tiles (Email, Reports, Slides) | PROBLEM 3-8 s | 436×300, r 34 | 34 / 56 / 3 px / 0.24 | red, green, yellow app glows + light lines in the window |
| App screen bezel | DEMO 13-22 s | 1600×812, r 56 | 20 / 48 / 5 px / 0.12 | background horizon glow and depth sparkles |
| Benefit pills | BENEFITS 22-26 s | 1040×124, r 62 | 40 / 70 / 4 px / 0.30 | the big slow-turning Blender sparkle (940 px) + Gemini light |
| CTA pill | CTA 26-30 s | 620×108, r 54 | 36 / 64 / 4 px / 0.26 | Gemini-colour light band behind it |

## Dot-matrix glow (from the Gemini 3 reference ad)
| Where | Settings |
|---|---|
| HOOK 0-3 s | 760 px field behind the sparkle, dots 2.2 px every 15 px, #8AB4F8, opacity 0.5, expands 0.55 → 1.05 (ease-out, 45 f) |
| DEMO Analyzing | 700 px field behind the pill, opacity 0.35 |
| CTA 26-30 s | 720 px halo behind the logo, opacity 0.42, grows with `SPRING_UI` |

## Creative layer: the "Gemini thread" (`src/components/Creative.tsx`)
| Effect | Scene / frames | Settings |
|---|---|---|
| Converging sparks | HOOK f0-38 | 56 sparks in the 4 brand colours spiral in (ease-in cubic, radius 520-1040 px, 1.6 rad unwind), meet at f12 with a white flash; sparkle grows from f9; every third spark pops back out (ease-out, 24 f) |
| Notification badges | PROBLEM f118 / 128 / 138 | red badges pop with `SPRING_SNAP`, counts roll (ease-out, 70 f): Email 3 → 99+, Reports 1 → 27, Slides 2 → 14; 8 % tick bounce per number |
| Running Gemini border | DEMO f452-568 | conic gradient (blue, green, yellow, red) rotating 6°/f, 3 px ring + 22 px bloom at 55 %, fades out after "Analyzing…" |
| Orbiting app chips | BENEFITS from f676 | 6 glass chips (generic mail, doc, sheet, calendar, slides, chat glyphs) on a 700 × 210 ellipse, 0.022 rad/f; back ones smaller (0.62×) and blurred; seen through the liquid-glass pills |
| Light ring orbit | CTA f782-855 | tilted (−10°) 290 × 64 px ellipse; back half behind the logo, front half in front; draws in 28 f, white comet head 14 px/f; frozen in the final hold |

## Cursor: the "Gemini pointer" (`src/components/Cursor3D.tsx`, built in code)
| Part | Settings |
|---|---|
| Body | rounded arrow, 96 px box, white → #C9D8F5 glass gradient, 2.6-unit Gemini gradient rim (blue, green, yellow, red), left-edge highlight, small four-colour sparkle set into the body, blue glow 14 px + shadow that tightens when pressed |
| Comet trail | 9 samples, 0.6 f apart, while moving only; tapered 16 → 2 px four-colour segments, blur 3 px |
| "You" tag | blue pill, Sora Semibold 28, shown while travelling, tucks away (scale 0.6, fade) f520-526 before the click |
| Click burst | f537-553: 8 four-point stars (22/32 px, brand colours) fly out 22 → 132 px (ease-out cubic), rotate 90°, fade; plays with the ripple and the squash keys |
