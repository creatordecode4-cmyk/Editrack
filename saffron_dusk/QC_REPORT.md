# QC report: saffron_dusk_30s_1080p.mp4

H.264, yuv420p, 1920x1080, 24 fps, 720 frames, 30.00 s, AAC 48 kHz. Render: Cycles, 24 samples, noise threshold 0.02, OpenImageDenoise, AgX, seed 7.

| Check | Result | Verdict |
|---|---|---|
| Frames under mean luma 8/255 | 0 (darkest 8.2, in S6) | pass |
| Sudden jumps between frames | none that is not planned | pass |
| Spikes, all looked at | f11-13: light sweep over the label. f401: cap comes down into the picture | planned |
| Brightness wobble of single frames | median 0.05 of 255, largest 2.2 at f11 (the sweep) | pass |
| Loudness on the MP4 | -14.0 LUFS, true peak -2.4 dBTP | pass (target -14, under -1.5) |
| Silence f480-508 | about 23 dB under the hero music | pass |
| Label by OCR | f466: all seven words read. f32, f600, f700: most words. f95, f290: some | see below |
| Label by eye, full-size crops | "SECRET ALCHEMIST / CLEAN PERFUMERY(TM) / Saffron Dusk / Parfum \| 50ml" correct and unwarped wherever the camera is still | pass |
| Bottle transform | no keys on the bottle body; does not move in any set-up (all 798 rendered frames) | pass |
| Keyed parts | only cap, actuator and spray hole, in S6; cap returns to exactly its start place | as planned |
| Touch test (BVH, every frame) S3, S4, S7 | nothing touches the bottle; nearest gaps 0.205, 0.195, 0.086 H | pass |
| Touch test S6 | notes do not touch the bottle; nearest is the petal, 0.028 H at f398 | pass |
| Moving objects in S1, S2, S5, S9 | none, only camera and light (water aside) | pass |
| Added text inside x 660-1260 | yes, all three cards | pass |
| 9:16 centre crop, one per shot | S1-S4, S6, S9, S10 work | S5 and S7 do not, see below |

## Notes
- S6, f339-341: the saffron thread and the lifted cap overlap by a hair, both above the top of the picture. Not visible.
- S6, f319-320 and f403-408: the hollow inside of the cap brushes the pump sleeve. It is inside the opaque cap. Not visible.
- f245 has no label in the picture; f290 is a macro that OCR reads badly, by eye it is correct.
- During the camera flights the label is motion-blurred on purpose.

## Open points
1. **9:16:** the label plate is outside x 660-1260 in S7/S8 (x 608-838) and in the S5 macro (x 553-1367). A plain centre crop cuts the brand name there. A vertical version needs a crop that follows the bottle in S7 and a scaled S5. The 16:9 film is not affected.
2. **Sound** was measured, not heard. Listen once on a phone and on headphones.
3. **Mixkit** files were not received; the mix uses built sounds plus two CC0 recordings. Swapping later needs no new render.
4. **Limiter:** the wood crack is still limited by 4.9 dB at f434.
5. The brand has not given permission. Keep "Unofficial concept ad" on screen.
