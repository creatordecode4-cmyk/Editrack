# STYLE.md — "AI se Video Editing" (9:16 SaaS motion edit)

Base style: **saas-motion Style A rules + Style E UI pieces, re-skinned on a LIGHT Sora-poster canvas** (light canvas + dark ink = premium, per design principles).
Voice only. No music, no SFX.

---

## 1. Canvas & timing
| Item | Value |
|---|---|
| Size | 1080 × 1920 (9:16) |
| FPS | 30 |
| Duration | 169.4 s = **5082 frames** (exact length of `duet-enhanced-v2.mp3`) |
| Visual change | every 3–5 s; nothing static > 2 s (min 1–3 % drift / push on every frame) |
| Sync | every caption word lands on its Whisper word-start, ±1 frame |

## 2. Palette — Sora poster gradient, 60-30-10
| Role | Share | Colour | Use |
|---|---|---|---|
| **Primary (60 %)** — gradient field | 60 | `#2F5BFF` blue → `#7CC4FF` sky → `#FFD3B8` peach → `#FF8A3D` orange (diagonal, top-left → bottom-right), softened to 35–55 % over `#F6F3EF` cream base | backgrounds, Blender blobs |
| **Secondary (30 %)** — glass + ink | 30 | Glass card `rgba(255,255,255,0.55)` + 24 px backdrop blur, 1.5 px border `rgba(255,255,255,0.8)`, shadow `0 30px 60px rgba(30,40,90,0.18)`; ink `#0E1530` (text), muted ink `#4A5578` | cards, pills, all body text |
| **Accent (10 %)** — hot orange | 10 | `#FF6A1F` core, glow `#FFB27A` (0 0 18 px @80 %, 0 0 48 px @40 %) | keywords ONLY: **Claude, Anti-Gravity, Remotion, Hyperframes, free, Pro, limits** |
| Support accent | <3 | Electric blue `#2F5BFF` | code tokens, progress fills, cursor |
| Negative | <2 | `#E5484D` | "limit hit", "बेकार quality", ✗ marks |

Dark beat (only 1×): deep navy `#0B1026` for the "Warning: not as easy" beat — contrast reset.

## 3. Fonts (all free, bundled via npm `@fontsource/*`, no CDN at render time)
| Font | Weights | Role | Share |
|---|---|---|---|
| **Sora** | 300 Light / 600 SemiBold / 700 Bold | Main sans: captions, headlines, UI | ~80 % |
| **Instrument Serif** *Italic* | 400 | ONE special word per line (e.g. *"completely wrong"*, *"best part"*, *"style"*) | ~8 % |
| **JetBrains Mono** | 500 | code snippet, file names (`final.mp4`, `<Sequence>`), frame counters | ~7 % |
| **Poppins** (Devanagari subset) | 500 / 700 | only if captions stay in Devanagari (Sora has no Devanagari glyphs) | fallback |

## 4. Text sizes & hierarchy (1080 px wide)
| Level | Size | Weight | Tracking | Example |
|---|---|---|---|---|
| Keyword hero | 150–190 px | Sora Bold, orange glow | −0.03 em | **Claude**, **FREE** |
| Headline line | 88–110 px | Sora SemiBold | −0.02 em | "AI editing" |
| Caption word (word-to-word) | 64–72 px | Sora SemiBold (current word) / Light (past words @ 55 % ink) | −0.01 em | normal speech |
| Serif accent | 1.15 × line size | Instrument Serif Italic | 0 | *wrong* |
| Card body / labels | 30–38 px | Sora SemiBold | 0 | "Limit reached" |
| Code | 32–36 px | JetBrains Mono | 0 | `renderMedia()` |
Max 2 lines per caption group, max ~4 words per line. Numbers tabular.

## 5. Safe zones (Reels / Shorts UI)
- Top: **0–230 px** no text (status bar / title). Bottom: **1540–1920 px** no text (captions UI, buttons). Sides: **72 px** margin; right side **≤ 960 px** for important text (Reels action buttons).
- Hero/visual zone: **y 300–1050** (upper-middle, centre box of 3×3 grid).
- Caption zone: centred on the lower third, **y 1120–1480**.
- Rule: visual in the upper half, words in the lower half; a keyword hero can take the centre box alone.

## 6. Shape system
Radius **28 px** windows/cards, **18 px** sub-cards, **999 px** pills. 1.5 px white border, soft navy shadow. Rounded stroke icons (2.5 px, round caps). One radius system everywhere.

## 7. Motion (30 fps) — "smooth & premium" logic
| Motion | Frames | Easing |
|---|---|---|
| Caption word in | 8–10 | rise 18 px + blur 10→0, `cubic-bezier(0.16,1,0.3,1)` |
| Keyword pop | 12–16 | spring (damping 12, mass 0.7) 0.85→1.04→1.0 + orange glow that cools 70 % in 10 f |
| Card entrance | 16–22 | spring (damping 15) 0.9→1.02→1.0, blur 12→0 |
| Micro (click, tick) | 6–8 | ease-out 1→0.95→1 |
| Camera push/drift | whole beat | ease-in-out `cubic-bezier(0.65,0,0.35,1)`, 100→106 % |
| Scene transition | 12–18 | ease-in to the cut, spring out; motion blur on fast moves |
| Exits | 6–10 | faster than entrance, or become the next scene |
Stagger children 3–5 f. Nothing linear. Foreground moves ~5× background.

## 8. Word-to-word text system (text-animation-library, re-coloured orange→white on light canvas: orange→ink)
1. **Glow word** (default captions): each word blur-rises in; current word ink `#0E1530` + soft underline glow; keyword = orange glow that cools to ink.
2. **Right slide-in**: list lines / tool names.
3. **Advance typewriter** (orange caret): prompt box "please edit this video for me", code lines.
4. **Glowing bounce**: "free", "Pro", "limits" moments.
5. **Pixelate / scramble**: "frames", "MP4", "coding" moments.
One animation type per line; keywords always bigger + glow + accent.

## 9. Transitions (camera-transitions) — each used ONCE, always on a sentence break
| # | Transition | Where |
|---|---|---|
| T1 | **Whip-spin** (Z-rotate 0→180° + motion blur) | Hook → Problem (Pro subscription) |
| T2 | **Push-window** (camera pushes into a glass window until it fills) | Problem → "How does AI edit?" |
| T3 | **Tilt-orbit** (3D rotateY orbit around card stack) | Laptop-software myth → Reveal (coding) |
| T4 | **Glow morph** (keyword glow blooms and morphs into next card) | Reveal → Hyperframes/Remotion explain |
| T5 | **Light-leak mix** (peach/orange leak sweeps, cross-mix) | Frames merge → FREE |
| T6 | **Scale-through zoom** | FREE → Warning (dark beat) |
| T7 | **Container morph** (warning card morphs into skill doc) | Warning → Style skill |
| T8 | **Circle reveal** (signature orb grows as mask) | Style skill → References |
Inside a beat: hard cuts on sentence breaks + in-shot moves; no transition repeats.

## 10. Signature element — "the Sora orb"
A glossy glass orb (blue→sky→peach→orange, specular highlight, 90–180 px) that appears in every beat: it is the cursor, the progress playhead, the frame-merge point, the mask of the last transition, and it pulses on every keyword. Plus a small 4-point orange sparkle ✦ that rides the newest keyword.

## 11. Element list (all built in code; NO real logos or characters — tools shown as text pills + generic shapes)
- Glass caption card, pill chips, cursor (orb), click ripple
- Pricing card "Claude Pro" with recurring `$ / month` tag
- Usage meter that fills and hits **"Limit reached"** (red), repeated 2–3× ("बार-बार")
- AI-tool stack: pills "Higgsfield / ElevenLabs / OpenArt" each with a `+ subscription` price tag piling up
- Laptop with generic NLE timeline ("Premiere Pro / DaVinci Resolve" as text labels) → crossed out ✗ ("completely wrong")
- "No download needed" download-arrow with strike
- Code editor glass window: typed Remotion/Hyperframes-style JSX lines
- Website scroll mock (scroll animation) → "visuals = code"
- Film-strip of individual frames (frame 001…120) that **merge** into one `final.mp4` file card
- "FREE ₹0" big gradient type with bounce
- Warning card (dark) + chat prompt typing "please edit this video for me" → low-quality pixelated output ✗
- Editor-hire analogy: person card + "style brief" doc
- Style-skill doc: fonts / colours / preferences swatches filling in
- References moodboard grid (YouTube / Instagram style tiles, generic) → "identify"

## 12. Backgrounds (Blender, headless bpy, Cycles low samples, loopable)
| BG | Mood | Beats |
|---|---|---|
| BG1 "Dawn blobs" | soft blue→peach glass blobs drifting, DoF | Hook, Free |
| BG2 "Floating cards" | rounded translucent cards floating in depth | Problem, Myth |
| BG3 "Code glass" | cooler blue/sky, slow glass ribbon | Reveal, Hyperframes/Remotion, Frames |
| BG4 "Dusk" | darker navy→orange rim, for warning + style skill | Warning, Style skill, References |
Rendered 540×960, 4–6 s seamless loops, upscaled + blurred in Remotion (blur hides low res).

## 13. QA rules
3×3 grid overlay check on 6 stills; no text in safe-zone margins; contrast ≥ 4.5:1 for ink on glass; caption word timing ±1 frame vs Whisper; export H.264 CRF 18, `-preset veryfast`, AAC 256 k, original voice only.
