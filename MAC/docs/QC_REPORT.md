# MAC ENERGY: final QC report (Phase 6)

Date: 20 Dec 2026. Tool: `anim/qc_final.py` (raw results: `renders/final/qc/*.json`).
Every frame of every delivery file was decoded and checked; nothing was sampled.

## Deliverables

| File | Size | Format | Frames | Bitrate |
|---|---|---|---|---|
| `renders/final/MAC_60s_16x9.mp4` | 67 MB | H.264 High, 1920x1080, 30 fps, yuv420p, BT.709 tags, AAC 320 kbps 48 kHz stereo | 1800 (60.00 s) | 9.3 Mbit/s |
| `renders/final/MAC_60s_9x16.mp4` | 67 MB | same, 1080x1920 (crop of the 16:9 frames, per-shot window) | 1800 (60.00 s) | 9.3 Mbit/s |
| `renders/final/MAC_15s_cutdown.mp4` | 20 MB | same as 16:9 | 450 (15.00 s) | 10.8 Mbit/s |
| `renders/final/stills_4x5/MAC_hero_{1,2,3}_*.png/.jpg` | | 1080x1350 (4:5), native render, 64 spp + OIDN, film grade + lens pass (grain 0.6 %), no text | | |

Masters (`MAC_60s_*_master.mp4`, CRF 17, about 58 Mbit/s, about 420 MB each) stay local and are not in git.
The 2 % film grain makes CRF 17 very large, so the delivery files are 2-pass 9 Mbit/s (`scripts/encode_delivery.sh`).
That is above what YouTube, Instagram and TikTok re-encode to. Measured on the 16:9 file, the diff statistics
match the master (median 1.45 vs 1.49, p99 22.5 vs 22.6), so the encode adds no visible change in motion.

## Results

| Check | Target | 16:9 | 9:16 | 15 s |
|---|---|---|---|---|
| Resolution / fps | 1920x1080 (1080x1920) at 30 fps | ✅ | ✅ | ✅ |
| Frame count | 1800 / 450 | ✅ 1800 | ✅ 1800 | ✅ 450 |
| Debug overlay | none | ✅ none (clean build, no `--preview`) | ✅ | ✅ |
| Integrated loudness | −14 LUFS ± 1 | ✅ −14.2 | ✅ −14.2 | ✅ −14.1 |
| True peak | ≤ −1.5 dBTP | ✅ −1.7 | ✅ −1.7 | ✅ −2.9 |
| Loudness range | | 10.2 LU | 10.2 LU | 10.9 LU |
| Near-blank frames (luma SD < 4) | 0 | ✅ 0 (min SD 8.7) | ✅ 0 (min 8.8) | ✅ 0 (min 17.9) |
| Black / white flashes | 0 | ✅ 0 | ✅ 0 | ✅ 0 |
| Sudden jumps inside a shot | 0 | ✅ 0 | ✅ 0 | ✅ 0 |
| Frozen runs (≥ 8 identical frames) | 0 | ✅ 0 | ✅ 0 | ✅ 0 |
| Missing source frames | 0 | ✅ 0 of 1800 | ✅ 0 | ✅ |
| Can matte (can in front of THROUGH) | f1032–1120 | ✅ 88 frames | ✅ 88 frames | n/a |

Every-frame diff sweep, on the first pass of the master: 5 hits, at f812, f839, f923, f924 and f980, all in shot 8.
They were checked frame by frame. All 5 are the planned beat cuts between the six camera set-ups of shot 8
(`anim/shots/s08.py`: 811, 839, 867, 895, 924, 980), not errors. Those cuts are now in the QC cut list, and the
final pass over the delivery files is clean. The largest frame difference in the whole film is at f990,
the hard cut from shot 8 to shot 9.

Render checks:
- 0 Python tracebacks in all 26 worker logs and the matte log.
- 3 container restarts during the render. After each one, every frame was re-opened with PIL: no corrupt or
  truncated PNG was found. Interrupted frames were rendered again.
- Every frame (all 13 shots) was checked for size 1920x1080 and luma SD ≥ 4 right after its shot finished.

## Brief checklist

- ✅ Original design. The MAC name, chevron cone mark, pearl can and peach type do not copy any real brand's
  colours, can art or logo.
- ✅ Claims are taste lines only: "Ice-cold citrus", "Electric orange finish". There is no caffeine, sugar or
  health claim anywhere.
- ✅ CTA "MAC ENERGY · Coming soon". There is no voice-over and no VO text. All sounds and music are from Mixkit
  (`anim/audio/mixkit_manifest.json`).
- ✅ Light look, varied premium backgrounds per shot, shot 3 = mist option A2, can in front of THROUGH (option B).
- ✅ Label wrapped on the can (printed label maps, wrapped lettering readable in shots 1–13).
- ✅ Sonic boom vapour cone (shot 5), liquid breakup / spray (shots 6, 8, 9), physics pass (real gravity per
  slow-motion clock).
- ✅ Photoreal: Cycles path tracing, real focal lengths, 180° shutter motion blur, filmic grade, lens CA,
  vignette and grain.

## Known limits (honest notes)

- Independent critic scores before the final render (photoreal, out of 10) ranged from 6.5 to 7.5 per shot, and
  shot 9 is the weakest (about 6.5). The surf there still reads slightly gel-like at f1056–1080.
- In the 9:16 crop, the can flies in front of the BREAK / THROUGH words, as chosen (option B). For about 0.25 s
  (f1050–1057) it hides part of the word, so the word reads in full only after that.
- Shot 5, f361 (the boom): measured mean luma 151/255 in the final file, so the old blown flash frame is gone.
- 9:16 is a crop of the 16:9 frames (client choice A), not a separate vertical camera.

## Voice-over versions (21 Dec 2026, client request: female VO)

Voice: ElevenLabs "Lily" (British female, velvety), generated through vidIQ (14 credits). There are 13 lines,
one file per line in `anim/audio/vo_lily/`. Each line's speech onset is placed on its frame, and no line plays
over the boom, the shatter, the landing thud or the logo sting.
Mix: `MAC_VO=1 python3 anim/audio/make_mixkit_audio.py` -> `mac_audio_v3_vo.wav` + `cue_sheet_v3_vo.txt`.
- Music ducks 7 dB and the SFX 3 dB under the voice.
- Every line is ridden to +9 dB over the bed: the voice is raised at most 2 dB, and the bed ducks for the rest.
- Speech crest is limited to 10 dB.
The picture is identical to the no-VO files; only the audio is swapped.

| File | Loudness | True peak | Frames | Blank / flash / jumps / frozen |
|---|---|---|---|---|
| `MAC_60s_16x9_VO.mp4` | −14.0 LUFS | −1.8 dBTP | 1800 | 0 / 0 / 0 / 0 ✅ |
| `MAC_60s_9x16_VO.mp4` | −14.0 LUFS | −1.8 dBTP | 1800 | 0 / 0 / 0 / 0 ✅ |
| `MAC_15s_cutdown_VO.mp4` | −14.0 LUFS | −2.0 dBTP | 450 | 0 / 0 / 0 / 0 ✅ |

In the 15 s cutdown, the VO sits +9.0, +7.9 and +6.2 dB over the bed, for "Ice-cold citrus.",
"Break the barrier." and "MAC Energy.". The VO says only the on-screen taste claims; it adds no health or
caffeine claim.
