# STYLE.md — "AI se Video Editing" (16:9 SaaS motion edit)

> v2: format changed to **16:9, 1920×1080** on the user's request ("16:9 chahiye, saas motion jaisa aesthetic").

Base style: **saas-motion Style A rules + Style E UI pieces, re-skinned on a LIGHT rose/peach mesh-gradient canvas** (light canvas + dark ink = premium, per design principles).
Voice only. No music, no SFX.

---

## 1. Canvas & timing
| Item | Value |
|---|---|
| Size | 1920 × 1080 (16:9) |
| FPS | 30 |
| Duration | 169.4 s = **5082 frames** (exact length of `duet-enhanced-v2.mp3`) |
| Visual change | every 3–5 s; nothing static > 2 s (min 1–3 % drift / push on every frame) |
| Sync | every caption word lands on its Whisper word-start, ±1 frame |

## 2. Palette — rose / peach / cream (v3: from the user's 3 BG references), 60-30-10
| Role | Share | Colour | Use |
|---|---|---|---|
| **Primary (60 %)** — soft mesh gradient | 60 | rose `#B5615E` · light rose `#E7B4A6` · blush `#F2C8B7` · peach `#FCD1BA` · cream `#F6E6D7` · white glow `#FFFBF8` | animated blurred mesh-gradient BGs |
| **Secondary (30 %)** — glass + ink | 30 | warm white glass `rgba(255,255,255,0.62)` + 1.5 px white border + warm shadow `rgba(90,40,35,0.16)`; ink `#2A1517` (deep cocoa), muted `#7A5550` | cards, pills, body text |
| **Accent (10 %)** — vermilion | 10 | `#D9452B` core, glow `#FFB09A` | keywords ONLY: **Claude, Anti-Gravity, Remotion, Hyperframes, free, Pro, limits** |
| Support | <3 | deep rose `#B5615E` | icons, progress fills, code tokens |
| Negative | <2 | `#B3261E` | "limit hit", "bekaar quality", ✗ |

Dark beat (1×): maroon `#2B1013 → #6E2A2C` "dusk" mesh for the "Warning: not as easy" beat.

## 3. Fonts (all free, bundled via npm `@fontsource/*`, no CDN at render time)
| Font | Weights | Role | Share |
|---|---|---|---|
| **Sora** | 300 Light / 600 SemiBold / 700 Bold | Main sans: captions, headlines, UI | ~80 % |
| **Instrument Serif** *Italic* | 400 | ONE special word per line (e.g. *"completely wrong"*, *"best part"*, *"style"*) | ~8 % |
| **JetBrains Mono** | 500 | code snippet, file names (`final.mp4`, `<Sequence>`), frame counters | ~7 % |
| **Poppins** (Devanagari subset) | 500 / 700 | only if captions stay in Devanagari (Sora has no Devanagari glyphs) | fallback |

## 4. Text sizes & hierarchy (1920 × 1080)
| Level | Size | Weight | Tracking | Example |
|---|---|---|---|---|
| Keyword hero | 120–170 px | Sora Bold, orange glow | −0.03 em | **Claude**, **FREE** |
| Headline line | 72–96 px | Sora SemiBold | −0.02 em | "AI editing" |
| Caption word (word-to-word) | 52–60 px | Sora SemiBold (current word) / Light (past words @ 55 % ink) | −0.01 em | normal speech |
| Serif accent | 1.15 × line size | Instrument Serif Italic | 0 | *wrong* |
| Card body / labels | 26–32 px | Sora SemiBold | 0 | "Limit reached" |
| Code | 26–30 px | JetBrains Mono | 0 | `renderMedia()` |
Max 2 lines per caption group, max ~4 words per line. Numbers tabular.

## 5. Safe zones & layout (16:9)
- Title-safe: **96 px** left/right, **72 px** top/bottom. Nothing important outside 1728 × 936 centre box.
- Default layout = **visual on top 2/3 (y 110–720), word-to-word caption strip on the lower third (y 760–980)**, centred.
- Two-object beats: **horizontal split**: left half (x 96–912) and right half (x 1008–1824); contrast only on the highlighted one.
- Keyword hero beats: the word alone in the centre box, visual garnish blurred in the corners (3×3 grid outer squares).
- Max caption width 1500 px, max 2 lines.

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

## 9. Transitions (camera-transitions) — each special move used ONCE, always on a sentence break
| # | Transition | Where (time) |
|---|---|---|
| T1 | **Whip-spin** (roll + motion blur + flash) | Hook → Problem / Claude Pro (0:04.7) |
| T2 | **Star-matte reveal** (4-point star grows, glowing rim) | Tools → "what if I tell you" (0:17.3) |
| T3 | **Whip-pan** (1500 px slide, streak blur) | Teaser → Proof: 1/3 time (0:30.9) |
| T4 | **Push-window** (push in, next scene opens from a window) | Giveaway → "AI exactly kaise edit karta hai?" (0:57.9) |
| T5 | **Fly-through** (camera passes through, next scene rises from depth) | Question → Laptop myth (1:02.1) |
| T6 | **Tilt-orbit** (rotateY orbit) | Myth → Reveal: Hyperframes/Remotion (1:20.3) |
| T7 | **Glow morph** (bloom + blur) | Reveal → Website scroll (1:29.1) |
| T8 | **Light-leak** (peach/orange leak sweep) | Frames merge → FREE (1:54.7) |
| T9 | **Scale-through zoom** | FREE → Warning, dark beat (2:01.8) |
| T10 | **Container morph** (clip-inset card morph) | Warning → Style skill (2:14.8) |
| T11 | **Circle reveal** (glowing ring mask) | Style doc → References (2:42.9) |
Six other boundaries are soft blur-cuts (8 frames) inside the same beat family (Problem→Tools, Proof→Giveaway, Website→Export→Frames, Skill→Hire→Style doc) — under the "≤ 1 hard cut in 3" budget.

## 10. Signature element — "the Sora orb"
A glossy glass orb (white→peach→terracotta→rose, specular highlight, 90–180 px) that appears in every beat: it is the cursor, the progress playhead, the frame-merge point, the mask of the last transition, and it pulses on every keyword. Plus a small 4-point orange sparkle ✦ that rides the newest keyword.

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

## 12. Backgrounds (Blender headless bpy → soft mesh gradients, like the user's refs)
Emission-only plane, looping 4D noise + domain warp → 5-stop colour ramp; rendered 480×270, 150 f (5 s seamless loop), then ffmpeg gblur σ14 + bicubic upscale to 1920×1080 + 3 % film grain.
| BG | Look (ref) | Beats |
|---|---|---|
| `rose` | dusty-rose swirls + cream (ref 1) | Teaser, References |
| `peach` | cream centre, peach vignette (ref 2) | Proof, Myth |
| `blush` | peach diagonal with white corner glows (ref 3) | Giveaway, Website, Export, Frames |
| `dusk` | maroon → rose (dark version of ref 1) | Warning only |
| `silk` | 3D satin fabric waves, cream/rose (Pinterest "silk wave" trend), sine-wave vertex animation, DoF | Hook, Question, FREE |
| `reeded` | fluted / reeded glass over moving colour blobs (Pinterest "reeded glass" trend) | Reveal, Style skill |
| `aura` | grainy aura gradient: 4 soft glows drifting on loops + grain (Pinterest "aura gradient" trend) | Problem, Tools, Hire, Style doc |

Note: Pinterest itself could not be opened from this session (search request refused, pin images blocked), so these three are built from well-known Pinterest background trends, not from specific pins.

## 13. QA rules
3×3 grid overlay check on 6 stills; no text in safe-zone margins; contrast ≥ 4.5:1 for ink on glass; caption word timing ±1 frame vs Whisper; export H.264 CRF 18, `-preset veryfast`, AAC 256 k, original voice only.
