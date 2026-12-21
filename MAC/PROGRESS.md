# MAC Energy 60 s — PROGRESS

Legend: ✅ done · 🟡 in progress / waiting · ⬜ not started · ⛔ blocked (needs you)

## Setup
- ✅ Skills loaded: video-design-principles, 3d-product-ad-designer, blender-pro-pipeline, blender-animation, saas-motion, sound-design-expert, colour-grading-expert
- ⛔ `/video-making` is not installed (not in the skills list), so best practice is used for folder structure and export standards
- ✅ Environment: Blender **5.3.0** (headless `bpy` module; there is no `blender` binary), ffmpeg 6.1.1, Node 22.23, Python 3.13, Pillow 13, numpy; 4 CPU cores, 15 GB RAM, **no GPU**
- ✅ Fonts: Orbitron (VF), Michroma (Google Fonts, OFL); Inter (system)
- ⛔ Photo sites (Unsplash/Pexels/Wikimedia/Poly Haven) are blocked from this workspace, so real reference photos must come from you

## Phase 1 — Can model + label still  🟡 waiting for your OK
- ✅ Lathe-profile can, true scale Ø53 × 134 mm, 270.8 ml brim-full (`scripts/build_can.py`); print 10.5–127 mm, bare-alu base
- ✅ Separate ring-pull tab + rivet, lid score line / beads (`scripts/make_lid.py`)
- ✅ 4K label (4096 × 2866) + metal / roughness / cone-mask maps (`scripts/make_label.py`)
- ✅ Materials: matte soft-touch graphite, gloss orange ink, reverse-print bare-alu text, rolled-sheet anisotropic lid, hemmed volt-orange tab
- ✅ Studio: black world + HDRI 0.25 (reflections only), side softbox key, orange edge rims, two strip lights, overhead softbox + white bounce card, cool fill, warm-glow sweep, wet-obsidian floor; Khronos PBR Neutral view (true brand hex)
- ✅ Hero packshot 4:5 (Cycles 128 spp + OIDN), clay pass, 6-view turnaround (128 spp, f/16), true-scale profile drawing
- ✅ Independent review by 2 critic agents (realism + brand/text) → 14 fixes applied (graphite veil, AgX desaturation, bare-alu base, linear-colour tab, tab hem, cone-in-C, micro-text width, hollow chrome letters, rim spill, floor reflections, DOF)
- 🟡 Side-by-side vs **real** reference photos: board built, **4 slots waiting for your photos** (`references/README.md`)
- ⬜ Your feedback

## Phase 2 — Eevee animatic, 13 shots + temp audio  ⬜
- ⬜ Per-shot scenes (one .blend per shot), cameras/focal lengths per the shot list
- ⬜ Condensation (geometry droplets, top 15 % drier), liquid helix/wave (FLIP or metaball fallback), vapor cone, shockwave, ice shatter
- ⬜ Draft at 25 % res → `MAC_animatic.mp4` with a temp beat track (128 BPM, drop at frame 361)

## Phase 3 — Motion-graphics layer (Remotion)  ⬜
- ⬜ 16:9 + 9:16 compositions, kinetic type, claim pills `[CLAIM 1]` `[CLAIM 2]`, logo reveal, end card

## Phase 4 — Final render, sound, grade, deliverables  ⬜
- ⬜ Cycles final per shot (render-time estimate first) · 3 hero stills 4:5
- ⬜ SFX + music + VO mix (−14 LUFS, ≤ −1 dBTP) · ffmpeg grade
- ⬜ `MAC_60s_16x9.mp4`, `MAC_60s_9x16.mp4`, `MAC_15s_cutdown.mp4`, README

## Look options (waiting for the client's choice)
- C · dark studio + graphite can (the brief's spec, current default)
- A · light studio + graphite can: `MAC_LOOK=highkey`
- B · light studio + silver can: `MAC_LOOK=highkey MAC_BODY=silver` (this departs from the brief's graphite body; the silver finish still needs a cleaner, less mottled surface)
- Board: renders/phase1/options/MAC_look_options.png

## Client choice: LIGHT look matching the client's reference (in progress)
- Client said: make it exactly like the reference image (references/target/REF_light_look.jpg), remove the dark colours, keep the name MAC ENERGY.
- The reference is our own early over-exposed test render; we rebuilt that look on purpose, photoreal (no clipped highlights).
- Recipe: `MAC_LOOK=light MAC_BODY=pearl python3 scripts/render_phase1.py --mode hero ...`
  - label: `python3 scripts/make_label.py --body pearl` (pearl-grey metallic-flake basecoat #949392, soft peach logo #FAA488 -> #FFDCBA, white small type)
  - scene tunables: scripts/look_light.json (warm taupe backdrop with a right-side hotspot, glossy warm floor, peach rims light-linked to the can only)
- Matched over 15 measured passes plus 2 rounds of independent critics (colour, light, realism).
- Output: renders/phase1/light/MAC_hero_light_4x5.png and MAC_light_vs_reference.png
- Brief deviation (client-approved direction): graphite body -> light pearl-grey; orange -> soft peach. Update brand_sheet once the client gives the final OK.

## FIX PROMPT (review fixes) — client answers
- Look: **keep the light look** (graphite / no-peach colour requests of the fix prompt are skipped; realism fixes are done).
- Claims: taste lines only — CLAIM 1 "Ice-cold citrus", CLAIM 2 "Electric orange finish" (no caffeine / sugar / health claims).
- CTA: "MAC ENERGY · Coming soon" (no website or handle).
- VO: **no voice and no VO text**. The VO-tied MG word "WAKE" is dropped with it.
- Sounds: **Mixkit** only. Backgrounds: varied premium per-shot designs (Phase 2 of the fix prompt).

### Fix Phase 1 — technical  ✅ approved ("Ok")
- ✅ Clean assembler `anim/assemble_final.py`: 1920×1080 / 1080×1920, 30 fps, H.264 High CRF 17, yuv420p, bt709 tags, AAC 320 kbps 48 kHz. **No debug overlay** in the clean files.
- ✅ Separate preview with overlays (`--preview`): shot, timecode, frame, action/title-safe boxes, MG lane label.
- ✅ Placeholders replaced: claims, BREAK / THROUGH (on grid beats 46 / 47), tagline "Break the Barrier." (beat 88), end card "MAC ENERGY" (beat 96 = f1711) + "Coming soon" (beat 98). All copy inside 80 % title-safe.
- ✅ Audio v2 from Mixkit only (`anim/audio/make_mixkit_audio.py`, files listed in `mixkit_manifest.json`, download with `fetch_mixkit.py`; raw files not in git):
  - music "Karma" (Michael Ramir C.), measured 128.00 BPM; its drop downbeat sits on f361; edit = intro (low-passed until the riser) → drop → breakdown bars 36–43 → last bar with the final hit on the end card (f1711)
  - 57 SFX cues on picture frames (cue_sheet_v2.txt), sidechain ducking under every SFX, no VO slots
  - **measured (ffmpeg ebur128 peak=true): WAV −14.1 LUFS, TP −1.9 dBTP; inside the MP4 (AAC): −14.2 LUFS, TP −1.7 dBTP, LRA 10.2 LU** (spec −14 LUFS, TP ≤ −1.5 dBTP ✅). Limiter max 5.3 dB (on the boom).
- ✅ Pipeline test files (animatic frames upscaled, NOT final quality): `renders/final/pipeline_test/` 16x9, 16x9 PREVIEW, 9x16 (centre-crop reframe). ffprobe: 1920×1080, 30/1, 1800 frames, 60.000 s.
- ⬜ 9:16 final: needs its own camera per shot at the final render (≈ 2× render time). Crop of 16:9 is only the test / lighter fallback.

### Fix Phase 2 — premium backgrounds per shot + natural grade + tab metal  ✅ approved
System "MAC ATELIER": 7 light-look set designs in `anim/backgrounds/` (auto-applied after each shot build; `MAC_BG=off` = old world). Built, then judged by independent critics, reworked, re-checked (2 rounds).
| Shots | Design | Status |
|---|---|---|
| 1–3 | fluted plaster alcove + frosted window | shot 2 strong; shot 1 only a pearl→peach corner glow (100 mm macro on the lid, ~6 % of frame is background); shot 3 soft glow left (camera limit) |
| 4–5 | ribbed travertine colonnade, light slots, f361 pulse | ✅ critic pass 8/10; f470 floor stripes calmed |
| 6–7 | arched rotunda of light windows | ✅ arches clear; light-box capped under the can |
| 8 | beat-cut gallery swatches | E/F clearly new; some cuts still subtle; s08 has 5 camera set-ups, so swatches F/G switch on the beat |
| 9 | gateways on the orange sea + sun arch | ✅ critic pass 8/10; BREAK THROUGH zone calm |
| 10–11 | travertine apse + halo arc on landing | ✅ arc frames the can; end of 11 quieter (100 mm push-in) |
| 12–13 | cove gallery / lit niche | 13 ✅ lit niche right, left half calm for end card; 12 limited — giant letters hide the wall, only top band, M notch and reflections change |
- Boards: `renders/bg_design/BOARD_round2_A.png`, `BOARD_round2_B.png` (old top / new bottom). Render cost 2.4–5.4 s/frame at 480×270 8 spp.
- Tab: anodised brushed aluminium with soft peach tint (`lib._tab_metal`), `renders/look/tab_old_vs_new.png`.
- Grade: filmic S-curve, saturation ~0.92, warm highlights, in `assemble_final.py --grade` (default on), `renders/look/grade_before_after.png`.

#### Fix Phase 2 — creative pass and final choice  ✅ approved ("Ok")
Creative pass (3 creative directors, 2 judges, build + independent critic + fix). Big idea: "Break the Barrier: ice-cold citrus, built to scale", with sets that react to the 128 BPM beat. No set passed the strict critic; the last fixes were blocked (Claude subscription payment issue). Client said "jo sahi vo karo", so the best version per set was kept:
| Shots | Kept | Why |
|---|---|---|
| 1–3 | creative: condensation glass that pulses on the tink, drops slip on the beat | at least as good as round 2, adds beat life |
| 4–5 | creative: frost louvre barrier, blown open on the boom | strongest story beat of the film |
| 6–7 | round 2: arched rotunda | creative gyroscope rings read as tangled hoses |
| 8 | round 2: gallery swatches | creative blade barely visible, parts looked cheaper |
| 9 | creative: travertine ring on the orange sea + citrus sun | poster frame |
| 10–11 | round 2: apse + halo arc | peel twist read as screws through the blur |
| 12–13 | round 2: cove gallery + lit niche | clearer and calmer for tagline/end card |
- Board: `renders/bg_design/CHOSEN_backgrounds.png`; comparison boards `FINAL_creative_A/B.png`. Restored round-2 modules re-rendered and checked against the r2 stills (mean diff ≤ 0.06/255).

### Fix Phase 3 — realism, shot by shot  🔄 in progress
- Step 1 (now): shots 2, 5, 9 (client wants old vs new for these before the full render): item 12 printed wrapped label, item 14 sonic boom (vapour cone, shock rings, droplets, shake, speed ramp), item 18 wave foam/breakup/surf. Light look kept (colour items of the fix prompt were declined by the client).
- Step 2 (approved "Ok", done; waiting for the client's OK): shots 1, 3, 6, 7, 8, 10, 11, 12, 13. Shots 1 (tab in lib) and 10 (shared podium) go first, then 3, 11, 6, 12, 7, 13, 8. Each: old stills, fix, new stills, critic, one refix.
- Step 1 result (shots 2, 5, 9), boards in renders/phase3/boards/:
  - Shot 2 (item 12): no overlay existed; the print now has translucent ink over the pearl flake plus a thin satin coat, beads get a softbox highlight, trails are a soft film, rime is finer. Gain is modest; ink still reads fairly flat on the H. Status: partly.
  - Shot 5 (item 14): vapour cone is now a self-shadowed cloud collar that forms over ~5 frames; 3 refractive ring fronts; old glowing discs and white flash blob removed; mixed drops. Cone still looks a bit like cotton puffs. Status: mostly done.
  - Shot 9 (item 18): drink colour back to saturated orange, torn lip highlights at f1050, launch spray thinned out of the BREAK THROUGH zone. Foam and crest breakup are subtle. Status: partly.
  - First critic round failed all three; one refix round ran; the refix was not re-judged by a critic.
  - Waiting for the client's OK before step 2.
- Step 2 result (shots 1, 3, 6, 7, 8, 10, 11, 12, 13), boards in renders/phase3/boards/ (top row old, bottom row new). Critic scores are from round 1 (photoreal / fix items met, out of 10); every shot failed round 1, got one refix, and the refix was not re-scored.
  - Shot 1 (6/5): tab sharp with finger hole and rivet, clearer falling drop, crown with jets, flat sessile drop. Crown is hand-animated, not a fluid sim. Better.
  - Shot 3 (4/3, critic said worse than old): tab flex barely visible; mist changed from the big peach cloud to a small off-white plume that fades fast. Lid opening now readable. Weakest shot; the pop moment lost drama. Needs another pass.
  - Shot 6 (5/5): helix is a ragged translucent sheet with drops and ligaments, amber drops, juicier citrus, new wedges. Better.
  - Shot 7 (7/5.5): frosted ice cube with milky core and bubbles; shatter has white shards, chips and ice dust. Clearly better.
  - Shot 8 (6.5/6): wave crest at f880 crisper (shorter shutter in mini-shot C); drop landing (f975) reframed closer to the can with a reflection. Floor switch at f980 still visible. Better, modest.
  - Shot 10 (6/6): marble podium with wet film and beads; neon ripple ring removed; contact reflection weaker at f1300. Modest.
  - Shot 11 (5/6): condensation beads, running drips and the strip glint now read; dark trail lines gone. Beads partly break up the MAC logo at f1570. Better.
  - Shot 12 (6.5/6.5): giant MAC letters are now sharp, behind the can, self-lit, switching on letter by letter; neon is a fan of real tubes behind the can, no floor slicing. Clearly better.
  - Shot 13 (7/7.5): wet reflective floor, crisp can and podium reflection, can on the right third with clean left half for the CTA. Can is smaller in frame than before.
  - Shared code check: s01 tab change re-rendered in s03, s05, s10; s10 podium in s11-s13; smoke renders of s04, s05, s09 build and render after all step-2 changes.

- Client chose option A for shot 3 (keep the new tab, bring back the big old mist in off-white/grey instead of peach). Running: fix, critic, one refix, final critic score. Phase 4 waits for the client's OK after this.
- Shot 3 option A result (volumetric puff mist): critic round 1 photoreal 4, refix, final score photoreal 5 / targets 5, FAIL. Better than step 2, not better than old: the cloud is about half the old size (8.5% vs 20% of frame at f270), soft and defocused, and not rooted in the opening. Board: renders/phase3/boards/BOARD_s03_old_step2_A.png. The agent rebuilt the mist as a volume instead of bringing back the old one.
- Shot 3 option A2 started: restore the exact Phase 2 puff-card mist (git c129b8b) on top of the new tab and lid, recoloured off-white/grey by keeping the warm and peach lights off the cards. Stills go to renders/phase3/s03/a2/. Phase 4 still waits for the client's OK.
- Shot 3 option A2 result: the Phase 2 puff cards are back on the new tab (anim/shots/s03.py only). Every light skips the cards; two neutral fog lights of their own light them. Card colour goes from off-white tops to grey bellies.
  - Critic round 1: photoreal 6. Problems: blown-out white puff, blue core, beige veils.
  - Refix: clipping 0%, no blue core. Thin veils still read a little warm, because the out-of-focus taupe set shows through them.
  - Final score: photoreal 6, FAIL. Better than A: yes. Better than old: no. Not peach: yes. Tab readable: yes.
  - Main must-fix: size. At f270 the cloud covers about 14% of the frame vs 22% for old. Also the pop is faint at f244-246, and the cloud floats a little above the opening.
  - Cost 3.5-8 s/frame at 480x270, 8 spp. s04 still builds.
  - Board: renders/phase3/boards/BOARD_s03_old_step2_A_A2.png.
  - Waiting for the client: accept A2 as is, or one more round to make it bigger. Phase 4 still waits for the client's OK.
- Client said "Thik hai woi karo": shot 3 is locked as option A2 (as is), and Phase 4 starts.

### Fix Phase 4 — lighting and camera  ✅ done, waiting for the client's OK
Items 23-25 of the fix prompt, plus the notes left over from Phase 3.
- Lens finishing in post (`anim/assemble_final.py`, applied before the MG text): 2% film grain, soft vignette, subtle lateral chromatic aberration at the edges.
- Shots 1-5:
  - Light check: softbox key upper-left, peach-orange rim from behind, strip highlight on the can.
  - Real focal lengths: shot 4 goes from 70 mm to 85 mm.
  - DOF limited so the product stays sharp.
  - Shot 3 mist (A2) is locked.
- Shots 6-9:
  - Caustics through the liquid and ice (Cycles shadow caustics, with a lighter fallback if too slow).
  - Orange rim reads on the liquid.
  - Remove the excessive blur in shot 8.
  - Fix the shader-closure warning in shot 9.
- Shots 10-13:
  - Same light check.
  - Remove the background blur in shot 12.
  - Shot 13 goes from 135 mm to 100 mm, keeping the can size.
  - Stronger contact reflection in shot 10.
  - Beads in shot 11 should not break up the logo.
- Motion blur stays tied to a 180-degree shutter (0.5 frame), as now.
- Process for each group: fix, an independent critic, one refix if needed, then one final score of all 13 shots. Before/after boards go in renders/phase4/boards/.

**Result (independent final score, photoreal / lighting / camera out of 10):**

| Shot | Score | Better than before? | Note |
|---|---|---|---|
| 1 | 7.5 / 7.5 / 8 | yes | Best shot. Lid reads as real aluminium. Caustic is a texture fallback. |
| 2 | 7 / 7 / 7.5 | yes | Beads excellent; right side near white at f120/f165. |
| 3 | 6 / 6 / 7 | locked | A2 unchanged; lid still peach, so it no longer matches shot 1. |
| 4 | 6.5 / 6.5 / 7 | yes | Real 85 mm. Peach glow halo at f355. |
| 5 | 5.5 / 6 / 6.5 | small | Can pale at f380-458, soft at f360-366; vapour still like cotton. |
| 6 | 6.5 / 7 / 7 | yes | Logo readable, helix amber; caustic only a soft wash. |
| 7 | 6 / 6.5 / 7 | no | Dark streaks and specks on the logo (condensation beads shade dark). Must fix. |
| 8 | 6 / 6.5 / 7 | yes | Item 25 done on the product; liquid sheet in mini-shot C (f870-890) still smeared. |
| 9 | 4.5 / 5 / 5.5 | no | Almost unchanged. Wave looks like orange jelly. Weakest shot. |
| 10 | 6.5 / 6.5 / 7 | yes | Neutral metal; podium reflection blotchy. |
| 11 | 7 / 7 / 7.5 | yes | Metal and beads convincing. |
| 12 | 6.5 / 7 / 8 | yes | Item 25 done: background blur removed, MAC set letters crisp. |
| 13 | 7 / 7 / 7.5 | yes | Real 100 mm, can on the right third, left half clean for the CTA. |

- Lens finishing: OK. Vignette 12% at the corners, 0.8 px chromatic aberration at the corners, 2% luma grain that changes every frame. Text stays clean. Costs about 0.09 s per frame. Switch off with `--no-lens`. Grain is strong on the flat packshot (shots 12-13); 1.5% is an option there.
- Encoding: grain raises the bitrate (CRF 17 is about 57 Mbit/s). Plan CRF 19-20 for delivery.
- Focal lengths are now real on every shot; motion blur is a true 180° shutter.
- Caustics (item 23): Cycles MNEE was too slow or noisy, so only fallbacks are in (texture decal in shot 1, soft wash in shots 6, 7 and 9). The client will barely see them.
- Render cost: same as before (0.95x to 1.05x).
- Still open before the final render:
  - shot 7 streaks on the logo;
  - shot 9 wave;
  - the shot 1 / shot 3 lid colour jump;
  - the peach rim reads like an outline or glow on shots 4, 5, 7, 10, 11 and 13;
  - the smeared liquid in shot 8, mini-shot C.


### Phase 4 fix round (option A): done, but not ready for Phase 5
Two parallel tracks, each run as fix, critic and refix, followed by one independent final score. Total time was about 3 h 25 min.
Boards are in `renders/phase4b/boards/BOARD_sNN_old_vs_new.png`.

Scores are photoreal / lighting / camera.

| Shot | Before | After | Result |
|---|---|---|---|
| 3 | 6 / 6 / 7 | 7.5 / 7.5 / 7.5 | Lid is now neutral aluminium with a copper tab, matching shot 1. Mist unchanged (mean difference 1.4/255 against A2). |
| 4 | 6.5 / 6.5 / 7 | 7 / 7 / 7 | Sticker outline and f355 halo removed. The can is soft at f355 during the charge push. |
| 5 | 5.5 / 6 / 6.5 | 6.5 / 6.5 / 6 | Can reads as metal. f360 logo bloom and f362 shake smear remain. |
| 7 | 6 / 6.5 / 7 | 7.5 / 7 / 7.5 | Dark streaks gone, beads clean, grey shard smudge fixed (transparent bounces set to 64). |
| 9 | 4.5 / 5 / 5.5 | 5.5 / 5.5 / 5.5 | Can is bigger and sharp, settle has ripples and a mirror sea. Surf frames still look like gel or paint. Story change: the can now floats at the end. |
| 10 | 6.5 / 6.5 / 7 | 6.5 / 6 / 7.5 | Outline gone, but at f1290-1300 a peach sweep band crosses the logo. **Must-fix.** |
| 11 | 7 / 7 / 7.5 | 7.5 / 7.5 / 8 | Outline removed, clean. |
| 13 | 7 / 7 / 7.5 | 7.5 / 7.5 / 7.5 | Outline removed, clean end card. |

Shots 1, 2 and 8 are unchanged. The 1→2→3→4 cuts are continuous.

Still open:
- s10 sweep band on the logo.
- s05 f360/f362 bloom and smear.
- s09 surf realism: needs a change to the shared liquid material.
- s09 floating ending: the client must decide.
- s08 lid is still peach; it should match the neutral lid of shots 1 and 3.
- From earlier: s08 mini-shot C smear, grain on s12-s13, CRF at delivery.

### Phase 4 fix round 2: done, one small item left before Phase 5

Workflow: two groups in parallel (fix, critic, refix), then one final score. No agent errors.

| Shot | Before (photoreal) | After | What changed |
|---|---|---|---|
| s05 | 6.5 | 7 | f360 bloom removed (shot-local, s04 untouched), can still on hold frame, f362 smear eased, strip is a thin specular line |
| s08 | 7 | 6.5 | Lid now neutral aluminium + copper tab, matches s01/s03 (BOARD_lid_continuity). New must-fix found: opened drinking hole is a flat brown shape |
| s09 | 5.5 | 6.5 | Paint streaks, smoke band, panel reflection gone; crown is clear amber; settle sea f1128-1199 has can reflection and glints (~7); floating ending kept |
| s10 | 6.5 | 7.5 | Peach sweep band through logo removed; logo crisp f1240-1410 |

- Shared code (liquid_surf.py, lib.py, backgrounds) untouched. Dependents re-rendered and match: s06 f560, s04 f340, s11 f1500, s12 f1650, s13 f1760 (mean diff 1-3/255).
- Render cost about 1.0x on every changed shot.
- 9 -> 10 cut reads as an intentional hard cut.
- ready_for_phase5 = false, only because of the s08 hole.

Open items:
1. MUST: s08 f839-866 drinking hole: add a recess, curled rim edge and glossy dark drink surface (shot-local).
2. s09 f1000-1010: can looks bent through refraction; a few pinkish zig-zag glints.
3. s09 f1056-1080: spray partly reads as flakes; f1050 still two-tone.
4. s09 settle: no meniscus at the waterline; sea slightly opaque rust-orange.
5. s05 f361: one blown flash frame (works as a boom flash; client decision).

Boards: renders/phase4c/boards/.

### Phase 4 fix round 3 (option A): done, ready for Phase 5

| Shot | Fix | Check |
|---|---|---|
| s08 B close-up (f839-866) | Opening is now real: boolean cut in the split lid, rolled rim tube, lacquered inner wall, dark-amber drink surface, small inside light linked to the inside parts only | Other mini-shots unchanged (mean diff 0.1-1.1/255); board renders/phase4d/boards/BOARD_s08_opening.png |
| s09 surf f995-1042 | SURF_LIFT (can rides 7 cm higher / 2 cm out), softer caustic, thinner can film, face strip eased: can no longer looks bent through refraction | f1150/f1190 pixel-identical; board BOARD_s09_can.png |
| s09 climb f1035-1050 (found in this round, pre-existing) | Can teleported 17 cm toward camera at f1044->1045 (face crossing switched to the outer lip) and was seen split through the out-of-focus lip at f1042-1044, plus a white aeration blob. New C1 CLIMB_EXIT path out of the barrel mouth onto the unchanged launch point, smooth camera into f1050, BARREL_CLEAR removes the lip-underside aeration | Independent critic rendered EVERY frame 990-1199: no pops (only the intended whip-in at f991-995), max can accel 21 -> 3.9 cm/f^2, f990-1030 and f1118-1199 unchanged, cost 1.0x; board renders/phase4e/boards/BOARD_s09_climb.png, preview renders/phase4e/s09/preview_1030_1060_old_vs_new.mp4 |

Known minor items (not blocking): faint pale streak left of the can at f1045; can glides 9-15 cm in front of the barrel at f1040-1046 (not visible from this camera); spray at f1056-1080 partly flake-like; s05 f361 one-frame boom flash (client decision).
Lesson: sampled boards missed a pop; Phase 6 QC will do an every-frame diff sweep of all 1800 frames.

## Phase 5 — Motion graphics (MG v2)  ✅ approved (option B: can in front of THROUGH)
- `anim/mg_v2.py`: text lanes per aspect (16:9 / 9:16), every word on the 128 BPM grid, all copy inside 80 % title safe; 9:16 also clears social-app UI zones.
- Kinetic vocabulary: mask rise per word (expo-out 9 f), peach rule draw, BREAK slam, barrier line that splits when THROUGH punches up through it, tracking settle on MAC ENERGY, mask-drop / fast-fade exits.
- Timing: 01 TASTE "Ice-cold" b34 f839, "citrus" b35; 02 FINISH "Electric" b40 f924, "orange" b41, "finish" b42; BREAK b48 f1036, THROUGH b49 f1050 = the can's launch; tagline "Break / the / Barrier." b88-90 f1598; MAC ENERGY b96 f1711 (final hit), "Coming soon" b98 f1739, hold to the end.
- Tones measured per lane: espresso text on the light shot 8 lanes, cream on shots 9/12/13; tagline sits on a soft bottom scrim.
- Board: `renders/phase5/BOARD_mg_design_v1.png` (`scripts/make_mg_board.py`). 9:16 frames are a centre-crop mock; final 9:16 gets its own cameras.
- Open: THROUGH nearly touches the can top at f1056 in 16:9 (option: render a can matte so the can flies in front of the word).

### Phase 5 step 2: board approved, option B chosen, animated 60 s preview
- Client approved the board and chose **option B**: the can flies in front of THROUGH.
- `run_shot.py --matte`: can-only pass (CAN_Root + children render, every other object is a holdout, transparent film). The assembler lays the can back over blocks flagged `can_front` (the BREAK/THROUGH block, f1032-1120). The matte is cut by anything in front of the can.
- `assemble_final.py` now draws `mg_v2` (old MGLayer removed). `--matte DIR` (default `renders/final/matte_<aspect>`). 9:16 crops the matte with the picture.
- Change after review: claim 2 is stacked in three lines (Electric / orange / finish), so "orange" no longer touches the can at f932-948.
- Preview picture: every frame of all 13 shots at 480x270, 4 spp (current look), about 75 min of render; upscaled, graded, lens, MG at 1080p, then 720p for review.
  - `renders/phase5/MAC_MG_preview_v1_16x9_720p.mp4`
  - `renders/phase5/MAC_MG_preview_v1_9x16_mock_720p.mp4` (centre-crop mock; final 9:16 gets its own cameras)
- Audio: -14.2 LUFS, -1.7 dBTP with the 320 kbps AAC used for delivery. Note: re-encoding the audio at 192 kbps pushed true peak to +0.2 dBTP, so always keep the 320 kbps track.
- Known: at f1050-1057 the T of THROUGH is fully behind the can (about 0.25 s), then it shows; from f1059 the can's top overlaps only the T's edge.
- Phase 6 needs the matte at final resolution with more samples (4 spp edge is slightly noisy at 480x270).

## Phase 6 — Physics pass + final render  ✅ delivered, waiting for the client's OK

### Physics pass (client: "how fast the drops fall and move")
Each shot is one high-speed camera with a fixed slow-motion factor k; real gravity on that clock is
g = 9.81 / (30 k)^2 m per frame^2. Audit done with `anim/tools/motion_probe.py` (per-frame world motion of every object).
| Shot | Before | Now |
|---|---|---|
| s01 hero drop | almost constant speed (~60x), satellites ~14x | g on a 30x clock (~900 fps): 0.05 -> 0.73 mm/f at contact (0.66 m/s real, a 22 mm fall) |
| s07 shatter | shards, chips, drops flew in straight lines | gravity on a ~20x clock |
| s08 drip E | crown fell at ~8x, drip at ~12.5x | crown on the drip's clock |
| s09 can hop | spray at ~7x while the can falls on the speed ramp | spray on the can's clock (identical before launch) |
| s05, s04, s06, s10-s13 | coherent / no free fall | unchanged |
Checked old vs new at 480x270 (s01, s07, s08 E, s09): no pops, no drops inside the liquid, claim lanes clear.

### Final render settings (client chose A + 9:16 crop)
- 1920x1080, 32 samples + OIDN, Cycles CPU; `scripts/final_render.sh` (2 workers x 2 threads, resumable).
- Benchmark per frame (4 cores): s07 196 s, s12 112 s, s09 57 s -> about 45-60 h for 1800 frames.
- 9:16 = crop of the 16:9 frames (no extra render); can matte s09 f1032-1120 rendered at the end.

### Final render: done (20 Dec 2026, 08:59 UTC)
- All 1800 frames at 1920x1080, 32 spp + OIDN, plus the s9 can matte (89 frames). 3 container restarts, no frame lost, 0 tracebacks.
- Assembly: `MAC_60s_16x9.mp4`, `MAC_60s_9x16.mp4` (crop) from CRF 17 masters (about 58 Mbit/s because of the grain, kept local)
  -> 2-pass 9 Mbit/s delivery files (`scripts/encode_delivery.sh`).
- `MAC_15s_cutdown.mp4`: shots 1, 3, 5, 6, 12, every cut on the beat grid, exactly 450 frames, loudness re-matched (`anim/make_cutdown.py`).
- 3 hero stills, native 4:5 1080x1350 at 64 spp (`scripts/render_hero_stills.sh` with `--keep-vfov`, `anim/finish_stills.py`):
  vapour cone (s5 f376), citrus helix (s6 f560), packshot (s12 f1680). Overview: `renders/final/stills_4x5/MAC_hero_stills_overview.jpg`.
- QC: every frame of all three videos (`anim/qc_final.py`, `docs/QC_REPORT.md`): −14.2 LUFS / −1.7 dBTP (15 s: −14.1 / −2.9),
  0 near-blank frames, 0 flashes, 0 unplanned jumps, 0 frozen runs. The 5 hits in shot 8 on the first pass are its planned beat cuts.
- Open: how to hand over the 13 shot .blend files (546 MB, s09 alone 149 MB, over GitHub's 100 MB file limit). They can be rebuilt
  with `python3 anim/run_shot.py --shot N --save`.

## Voice-over (21 Dec 2026, client: "script likho aur female voice over karo")
- Script: 13 short English lines placed on the beats and the on-screen copy. They are taste and attitude only; no health or caffeine claim.
- Voice: Lily (ElevenLabs, British female), chosen by the client; vidIQ cost 14 credits.
- 60 s mix: `mac_audio_v3_vo.wav`, −14.0 LUFS / −1.9 dBTP; every line rides +9 dB over the bed; cue sheet `anim/audio/cue_sheet_v3_vo.txt`.
- Delivered `MAC_60s_16x9_VO.mp4`, `MAC_60s_9x16_VO.mp4` and `MAC_15s_cutdown_VO.mp4`. The cutdown lines are "Ice-cold citrus.", "Break the barrier." and "MAC Energy.". All three pass QC.
- The no-VO files stay as they were (the earlier client decision), so both versions are available.
