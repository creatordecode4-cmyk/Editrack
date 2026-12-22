# PlumpX Serum ad: voice-over script

English, one calm female voice, about 43 spoken words over 36 seconds. Every claim is one of the brand's
own listed claims. The numbers of the study stay on screen with their footnote; the voice names the study
as the brand's own and does not repeat the figures.

| Shot | Picture | On screen | Voice |
|---|---|---|---|
| 1 (0-4 s) | Bottle on the podium, fade in | (none) | (no voice: music and two soft bubbles) |
| 2 (4-7 s) | Bottle rises, ripple | Skin loses volume with time. | Skin loses volume with time. |
| 3 (7-11 s) | Macro | 1.3% Hyaluronic Acid | PlumpX Serum, with 1.3% hyaluronic acid. |
| 4 (11-15 s) | Spheres, rice, licorice | 12% Pro-Xylane · Licorice Root · Purple Rice | 12% Pro-Xylane, licorice root, and purple rice. |
| 5 (15-19 s) | Dropper, drop, crown splash | Instant plump. 24-hour hydration. | Instant plump. (splash) 24-hour hydration. |
| 6 (19-23 s) | Serum ribbon, dropper back, flash | (none) | It smooths fine lines, and firms skin. |
| 7 (23-28 s) | Stats count up, footnote | 24.3% fewer fine lines · 31.3% firmer skin · in 4 weeks* | In our own study: fewer fine lines, and firmer skin, in four weeks. |
| 8 (28-34 s) | End card | BE CLINICAL · PlumpX Serum · Fragrance-free · Paraben-free · Dye-free · ₹1,499 | BE CLINICAL PlumpX Serum. Fragrance-free, paraben-free, dye-free. |
| 9 (34-36 s) | Fade to black, wordmark | BE CLINICAL | (voice ends at 35.5 s; music rings out) |

## How it was made

- Voice: "Lily" (British English, female) from the vidIQ voice-over tool, one file per line (`audio/vo/line1..8`).
  To make the engine say the name and the numbers correctly, the text sent to it was spelled out:
  "Plump X Serum", "one point three percent", "Twelve percent", "Twenty-four-hour", "Be Clinical".
- Timing: every line is sped up by the same 6%. Line 4 is cut at its own pause so the splash lands between
  "Instant plump." and "24-hour hydration.". Exact start and end times are in `SFX_cue_sheet_built.md`.
- Not said on purpose: the price, the website and the handle (they are on screen), and any word outside the brand's claims.
