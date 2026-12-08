# MAC Energy — brand + design sheet (Phase 1)

Original design. No checker pattern, no animals, no sun, no third-party logos or fonts.

## Product
Slim 250 ml aluminium can, Ø 53 × 134 mm (model: 270.8 ml brim-full ✓).
Flavour: ice-cold citrus + electric orange. Concept: MAC = Mach, the speed of sound.

## Palette (60-30-10)
| Role | Name | Hex | Where |
|---|---|---|---|
| 60% | Graphite | `#15161A` | Can body (matte soft-touch ink), backgrounds |
| 30% | Volt orange → Amber | `#FF5A1F` → `#FFB020` | Logo gradient (bottom→top), Mach-cone lines, tab, rim light |
| 10% | Chrome-white | bare aluminium / `#E8E6E1` | Micro text, hairline ring, lid, rims |

## Type
- Logo: **Orbitron Black (wght 900)**, 12° italic shear, vertical, reads bottom→top. Free Google Font (OFL).
  Michroma was tried first. It has only one thin weight, so it could not give a "wide bold" logo,
  and it is kept for secondary display type (board titles, MG layer accents).
- Small text: **Inter** SemiBold, tracking +0.10 em, 1.6 mm caps (40 mm run). Micro line: `MACH 01 · CITRUS VOLT · 250 ml`.

## Graphic: the Mach cone
The can launches **upward**, so the shock cone opens **downward** from an apex just above the logo.
On the unwrapped label a cone line is straight. Both branches wrap round the can and meet at the
back seam near the base. The half-angle works out to ≈ 37.7°, i.e. sin μ = 1/M → **M ≈ 1.6**.
Three nested lines (1.3 / 0.8 / 0.55 mm at 100 / 60 / 35 % ink) read as a primary shock with echoes. They pass
*behind* the logo through a 1.6 mm knockout of the logo's row-hull, so no line gets trapped inside the C's counter. `label_cone.png` is the same artwork as a mask: in shot 4
it drives an emission "charge" running down the lines.

## Print realism
- The print covers z 10.5–127 mm only. The base taper and standing ring stay **bare bright aluminium**, as on real two-piece cans.
- Orange sits on a white basecoat (as on real cans), so it is a gloss dielectric ink (roughness 0.20).
- Graphite is matte soft-touch (roughness ≈ 0.56, specular 0.32), with sub-pixel grain and micro-scratches.
- Chrome-white text is **reverse-printed**: no ink, so the bare aluminium shows (metallic with a hard edge, roughness 0.36).
- Ink density varies ±1.2 % (low frequency) and ±0.6 % (fine). The orange plate is offset 1 px
  (≈0.04 mm) from the graphite plate, which is real press misregistration.

## Lid
Rolled-sheet aluminium (straight grain, anisotropic 0.3), double seam, countersink, panel bead, teardrop opening score
under the tab nose, rivet boss, reinforcement emboss. Tab: volt-orange anodised aluminium with a rolled hem round
the outline and the finger hole, ring end lifted 3°.

## Colour pipeline
Blender colour sockets are **linear**: #FF5A1F is entered as (1.0, 0.102, 0.014). The renders use the **Khronos PBR
Neutral** view transform, which keeps base-colour hue and saturation true. AgX was tried first, and it pushed the
volt orange toward peach and tan.

## Back panel
White-ink barcode block (generic bars, no real code), with `ALU · 250 ml` / `MAC ENERGY` stacked under it, 3 mm clear of the seam.
**The legal / nutrition panel must come from the client.** No claims are invented.

## Hero stills (to render in Phase 4, 4:5, defined with /3d-product-ad-designer)
1. **Packshot** ("Bold Type + Product" family): can at centre, slight 6° turn, giant "MAC" Orbitron
   type behind it in graphite-on-graphite, glowing cone graphic, backlight haze, wet obsidian floor.
2. **Splash** ("Hero Splash Levitation"): can tilted 20°, orange-amber liquid helix wrapping it, ice and
   citrus slices frozen at different depths, orange rim backlight through the liquid.
3. **Vapor-cone launch**: can rising, white condensation cone shearing off the rim, shockwave ring,
   droplets with motion blur, 35 mm low angle.
