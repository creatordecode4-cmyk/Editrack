# Grok Bot 60s promo: asset table (gate 2)

| ID | What | Scene | Route | Status |
|---|---|---|---|---|
| B1 | Official Grok Bot logo (SVG, or PNG at 2000 px+ with alpha) | S12 (end card) | User supplies -> `assets/brand/logo.svg` | MISSING, blocks S12 |
| B2 | Official brand colours (hex), including the real accent | all (ACCENT token) | User supplies -> `assets/brand/colours.json` | MISSING, `#00E5FF` placeholder in use |
| B3 | Real product screenshots (optional) | none planned, all UI is mock | User supplies | Not needed, mock UI in code |
| B4 | Brand font (optional, if Grok Bot has one) | all | User supplies | Using Inter + JetBrains Mono + Instrument Serif Italic |
| T1 | Tagline "Your work, handled." | S12 | User's own line, `TAGLINE_UNOFFICIAL` | Unofficial, confirm before publishing |
| D1 | Glowing chat bubble, 48 f loop | S2, S11 | Blender | To do (gate 5) |
| D2 | Bubble shatter into 4-8 shards | S3 | Blender | To do |
| D3 | Low-poly phone on a bed, day-to-night light | S6, S7 | Blender | To do |
| D4 | Glass bot head, accent eyes (1 render, tinted in code) | S8 | Blender | To do |
| D5 | Background plates: gradient + glow, floor grid, bokeh layer | all | Blender | To do |
| C1 | Mock UI: inbox, calendar, flights, notes, desktop + browser, clock, phone screen, draft card + Send, bot grid, cursor, stylised finger | S3-S11 | Code (generic data: "Alex", "Team sync", "Flight A to B") | To do (gate 4) |
| C2 | Text animations + camera transitions | all | Code (text-animation-library, camera-transitions) | To do |
