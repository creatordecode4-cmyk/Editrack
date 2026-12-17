# Voice-over slot (optional)

The ad is exported silent, with an empty (silent) stereo AAC track so any editor can drop VO in.
To add VO in code: put the file in `remotion/public/vo.wav`, set `VO_SRC = 'vo.wav'` in
`remotion/src/timeline.ts`, and re-render. No music, no SFX anywhere.

| Time | Scene | Beat | VO window (keep lines short, no medical claims) |
|---|---|---|---|
| 0:00-0:05 | 1 Sage stone, gold cracks | dry crack | 0:01.0-0:04.0, one short line |
| 0:05-0:12 | 2 Gel spreads, cracks turn green | gel heals the stone (visual only) | 0:06.0-0:11.0 |
| 0:12-0:20 | 3 Leaf + green moon | leaf | 0:13.0-0:18.5 (text "Born from aloe." 0:13.3-0:18.7) |
| 0:20-0:28 | 4 Backlit leaf, gel bead | inner glow (hold, keep VO sparse) | 0:21.5-0:26.0 (text "Glow from within." 0:22.0-0:26.7) |
| 0:28-0:36 | 5 Frost, ice-blue tint | cooling frost | 0:29.0-0:34.5 (text "A cool ritual." 0:29.3-0:34.7) |
| 0:36-0:46 | 6 Jar forms on mirror floor | jar reveal | 0:37.5-0:45.0 (product name moment) |
| 0:46-0:53 | 7 Wet slate, ripples | calm water | 0:47.0-0:52.0 (text "Your daily calm." 0:47.0-0:52.0) |
| 0:53-1:00 | 8 End card, logo + gold rule | logo | 0:54.5-0:58.5 (brand name read out) |

Leave 0.3-0.5 s of air on both sides of every transition (0:05, 0:12, 0:20, 0:28, 0:36, 0:46, 0:53).
Mix target if VO is added: -14 LUFS integrated, true peak below -1 dBTP.
