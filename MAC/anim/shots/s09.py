"""Shot 9 (f990-1200, 0:33-0:40) "Liquid wave surf" (MG later: "BREAK THROUGH").

A giant orange liquid wave rises out of a calm orange sea under the warm-taupe sky (floor hidden):
swell -> steepening face -> the lip pitches forward -> collapse. The can surfs the face, climbing
toward the lip (half submerged, leaning into its line), and on beat 49 (f1050) it bursts out
through the lip: spray burst, a liquid tail tears off behind it. A speed ramp (fast launch ->
slow-mo hop) carries it up out of the crest and down onto the settled drink in front of the collapsed
wave (phase 4b): it plunges, bobs and floats IN the drink, logo to camera, ripple rings running out,
the set (ring + citrus sun) beyond -> shot 10 (landing on the podium). The 24 mm camera rides ~0.4 m
from the surfing can, rises with the burst, whips round as the can flies over its left shoulder and
settles low over the drink. Opens with a whip-in from above (shot 8 ends on a whip-tilt down).

Wave: one closed liquid body (profile x extrusion) whose cross-section is a spline through
17 control points keyed in 5 phases (swell / steep / pitching / thrown / collapsed); the break
peels along the crest; ripples along the normal; baked as a shape-key flipbook (shots.s08.animated_mesh).
Spray: analytic ballistic droplets in geometry nodes (shots.s08.ballistic_drops).

Phase 3 fix item 18 (realism; light look unchanged):
  - liquid: fx.liquid_surf.mat_drink_wave: dense orange drink (transmission + absorption + light volume
    scatter = turbidity / subsurface glow) instead of a clear glass block that refracted the empty world
    as streaks; capillary chop + crest-parallel draw lines in the bump, a small glossy strip key for
    broken specular; foam / aeration driven by per-vertex data carried on a helper flipbook.
  - foam field (Wave.foam): thin crest line that spills as the lip pitches, a narrow torn lip edge, foam
    streaks dragged down the face, whitewater on the collapse (dissolves as the wave lights go off);
    aeration (milky, less transmission) in the throat / churn.
  - contact (Wave.contact): the can rides 28 mm off the face (was 34 mm = hovering), the face is deformed
    around it (meniscus collar, bow wave, trough) and carries a carved wake with foam edges; mesh columns
    are 8.5 mm apart over the surf / launch zone and the flipbook is keyed every frame through the launch.
  - spray: rooster tail + peeling bow sheet off the can, crest breakup (flattened sheet fragments +
    ligaments + droplets, fx.liquid_surf.shard_drops), torn lip sheet at the launch. Every new drop (and
    the lip spindrift) is rejected if it would cross the BREAK THROUGH claim zone (top-left, f1006-1122).

Round 2 (critic must-fix):
  - colour: saturated drink orange again (no turbidity milk), absorption 14, inner glow 0.12 (mat_wave);
    sharper skin + stronger bump; the glint key is a long thin strip (highlight lines, no white chips).
  - crest foam: narrow (h 0.97-0.995) until the lip breaks, clumped along the crest, lace-dominated shader
    (solid white only where F > 0.5); torn-lip foam only once the lip has thrown (the pre-break steep face
    made isolated chips); no baseline milk on the face; crest foam fades inside the claim box f1008-1050.
  - contact: collar 18 mm (liquid climbs the wall), thin broken meniscus foam instead of a white halo,
    the can's lower third sits IN the drink up to a broken foamy water line (FX_S9_CanFilm), the wake only
    marks the face it carved; the can tears a real notch (geometry) in the lip at the exit f1050-1062.
  - breakup: crest fragments 4-10 mm born just off the lip, spume off the crest top (silhouette), drops die
    when they fall back into the liquid (no dark specks inside the body); per-frame in-view counts printed.
  - spray: clear amber drink drops (fx.liquid_surf.mat_drop); the launch burst and the foreground drops are
    re-drawn when they would spread into the claim box (they may hug the can, which crosses the box edge).
  - cost: emission light sampling off for the glow materials, dense columns only where the can surfs
    (-0.95..0.15), flipbook every frame to f1064 then every 2nd, spray ico subdiv 2.

Phase 4b (critic, photoreal 4.5: "orange jelly", "f1050 the can tiny and smeared", "no caustics / amber backlight",
"f1150 the can floats over a blurred orange bed"):
  - drink look: the flat inner glow 0.12 -> 0.03 (EMIT; the same glow at every depth was the jelly cue); a light
    table under the drink (under_glow: emitting disc 0.62 m under the sea, radial falloff, seen by transmission
    rays only, no light sampling) colours the body by path length (calm sea saturated orange, thin lip / sheets
    amber, thick body deep orange); absorption 14 -> 12; mm capillary ripples in the bump (MICRO); the big key
    softbox mirrors on the face (glossy on), the long glint strip stays on through the surf.
  - can: camera ~0.40 m from it while surfing (was ~0.7 m; can ~35 % of the frame height, was ~20 %); the launch
    accelerates over 4 frames (tau table) instead of jumping to full speed on f1050; smooth burst kick instead of
    per-sample random jitter (smear under motion blur); f/5.6.
  - hop + float: real slow-mo arc (~0.45x g through the speed ramp; the old arc was ~10x floaty) to a touchdown at
    LAND_F; plunge / bob / sway; Wave.float_contact: meniscus collar, crater + travelling rim, a ripple-ring train,
    broken contact foam; touchdown crown (FX_S9_Crown); a glossy-only low back panel mirrored in the sea shows the
    rings and the can's reflection; the wave lights / foam no longer go off at f1095-1138; the front of the profile
    continues at 1 cm (extend_front) instead of a 2 cm step onto one 1.8 m quad.
  - caustics (gobo fallback, MNEE too slow): a moving amber net on the riding can (LGT_P4b_S9_SurfCaustic) and the
    sea bounce on its lower body from the touchdown (LGT_P4_S9_SeaCaustic).
  - spray: rounder shards and less geometric stretch (the orange "flakes"), drop glow 0.16 -> 0.07; the launch burst
    is thrown up / sideways / back (not across the logo); foreground and spindrift drops end before the touchdown.

Phase 4b round 2 (critic 5.0/10; every cause below was isolated by hiding / switching one element in a test build):
  - white "smoke" sheets beside the can f1040-1056 = the big key softbox mirrored in the thin lip (key_glossy off);
    rainbow "blister dome" f1050-1056 = the 1.2 m lip-glint panel mirrored in the torn-lip notch (removed).
  - liquid: tint / absorption retuned (WAVE_TINT, WAVE_ABSORB, ABSORB 12 -> 7: thick drink deep orange, thin sheets
    amber, no tomato red); bump 0.8 -> 0.35 (the strong chop brushed every highlight into a smeared band); a hard
    4 m x 4 cm strip kept per frame at the face's mirror angle from the riding camera (long sharp speculars along the
    face); a soft amber card behind the crest seen through the liquid only (BACK_GLOW); the back rim moved behind the
    crest at lip height; f/8; crest foam fades with its circle of confusion (focus_mask) and the cap / torn tip are
    thinner (LIP_FOAM); whiter foam colour.
  - launch: the surf camera is the can's position + a keyed offset (it interpolated absolute keys and the climb
    f1037-1050 ran away from it), the aim leads the can by its follow lag (AIM_LEAD): f1046 sharp and in frame.
  - tail: round 16-sided rope with parallel-transported frames (the twisting rings made a flat leaf), clear amber
    (density 34 -> 10), gone at +20 where it pinches into beads that fly on.
  - spray: rooster tail thrown up the face instead of at the lens (it defocused into haze), half the drops; shards
    -40 %, rounder, stretch 0.3 / 1.5, density 40 -> 14, pale-gold see-through pass, one glossy catch-light (DROP_SPEC);
    nothing from the surf survives past LAND_F + 8 (defocused crest fragment on the ring at f1150).
  - settle: thinner, whiter contact foam (FLOAT_FOAM), ring amplitude 4.5 -> 2.5 mm, pan 25 -> 110, under glow 0.55:
    the sea mirrors the panel, the rings and the can's reflection read; rim lights 0.6 -> 0.3 (the even peach outline).
  - caustics: the gobo energies were ~20x too low to show on the metallic can (measured); a caustic net on the lower
    ring at the waterline from f1095 (RING_GOBO; ring position solved as in the background module).

Phase 4c (critic 5.5/10; causes isolated by hiding / switching single elements in test builds, shared code untouched):
  - f1030 "smoky white strip band", f1050 "white serrated paint streaks", f1150 "glitter haze": the shader bump (chop +
    crest draw-lines + mm capillary MICRO) varied the normal below the pixel, so every strip reflection smeared into a
    white haze / torn white plates (bump 0 gave crisp lines). WAVE_BUMP 0.35 -> 0.06, MICRO off: the geometry ripples
    carry the detail, highlights are sharp lines that break on them; the refraction through the face shows depth.
  - face highlight: the 4 m x 4 cm hard area strip -> a 1.8 m soft-gradient emissive strip (soft_strip, glossy rays only)
    on the same per-frame mirror pose, dimmed through the launch (f1050).
  - colour: more orange in the skin tint, absorption 7 -> 4.5 with less green taken out: the thick wave deep orange
    instead of red, thin sheets orange-gold instead of pale yellow (the f1050 red-over-yellow layering).
  - touchdown crown (f1120 "brown chips"): a thin clear liquid crown SHEET (FX_S9_CrownSheet, closed 1.8 -> 0.6 mm wall,
    flaring, fingers) + round clear beads pinching off the finger tips; the flat sheet shards are gone. crown_mat: clear
    drink (IOR 1.34, amber absorption scaled to mm, no emission, no TIR traps). The spray uses the same clear drink.
  - f1120 frame-wide smear: the aim followed the plunge / bob under the 180-degree shutter; it now eases onto the float
    line before the touchdown (AIM_SETTLE).
  - settle (f1110 on; "flat matte orange, pale rectangular reflection, no can reflection, peach outline"): the 6 x 1.6 m
    glossy panel is replaced by a curved feathered reflector band low over the horizon (soft_reflector) + two small soft
    strips mirror-placed so their reflections are glints on the ripple rings; deeper drink (absorption keyed 4.5 -> 32)
    over a shallower, dimmer light table -> a deep orange glossy body on which the can's reflection reads; peach rims
    faded to 5 % after the landing; thinner contact foam (the milky collar was a yellow band at the base); sea caustic
    gobo 6 -> 3 (a yellow blotch on the logo).

Phase 4c round 2 (critic 5.8/10; each cause isolated by hiding single objects in test builds):
  - tray-like slab edge / dark horizon band (f1110-1199): the glossy-only emitters were opaque, so where their emission
    window falls to 0 they mirrored as BLACK. soft_reflector / soft_strip (and the transmission-only light cards
    under_glow / back_glow) are now Emission + Transparent weighted (1 - window) (_see_through, _see_through_mr).
  - face strip "neon zig-zag" (f1000, f1046-1056): wider, dimmer, broken strip (feathered gaps along it), off from
    f1046 through the launch.
  - dark olive "worm" marbling on the face (f1000-1040): the back-glow card's falloff refracted through the rippled
    crest (gone with the card hidden). The card is off during the surf; a short launch card (BACK_GLOW_LIP, f1040-1060)
    and a wide flat-core card for the airborne spray (f1057-1098) backlight the beads; WAVE_ABSORB less green.
  - airborne spray "brown chips" (f1056-1080): round beads (SHARD_FL), paler (SPRAY_ABS 60 -> 25), backlit by the
    spray card, a small hard catch-light (DROP_SPEC 0.06 m / 150 W).
  - settled drink: absorption 32 -> 30 with less green kept, colour (1, .62, .18), light table raised 0.42 -> 0.52 m
    and 0.30 -> 0.45 (rust-brown body, olive can base); the can stops its plunge within ~2 frames (PLUNGE); meniscus collar 6 -> 8.5 mm (MENISCUS). Settle reflector / ripple strips ramp in after the touchdown
    (LAND_F+2 .. +10: at f1110 the half-lit strips were a pale blurred patch). Spray buffeting ends by f1110 (the can
    smeared at f1116-1123). Surfing-can contact foam x 0.3 (SURF_COLLAR_FOAM: a milky lower third at f1030).

Phase 4d (reviewer: "f1000-1010 the can's lower body looks bent / crumpled", "pinkish zig-zag glints on the face"):
  - bent can: early in the ride the can sat on the face's gentle toe with its lower half ~10 cm deep in the drink (surf
    depth print f995: base gap -0.103 m) and the riding camera saw it THROUGH the refracting face - the broken-straw kink
    (traced: lines of sight from the camera to the can's silhouette ran through the liquid up to ~42 % of the can height
    at f1000, 20 % at f1030). SURF_LIFT: the can rides 7 cm higher and 2 cm further out of the face at the start, eased
    out over f995-1042 (smoothstep, so no pop; the climb to the lip f1037-1050, the launch, hop, landing and float are
    unchanged); the camera rides with it (same framing on the can). Base gap -0.027 m through the ride, seen-through
    ~12-15 % (only the base, in the collar).
  - the drink film on the can (FX_S9_CanFilm) then stood above the real water line as a pale blotchy lace band round the
    base (isolated by hiding it): FILM_SURF scales its height (x 0.55) and its lace foam (x 0.5).
  - the surf caustic net (LGT_P4b_S9_SurfCaustic, 10 W) drew bright wavy cells over the lower third / the "M" that read
    as dents in the aluminium (isolated by hiding it, f1000 / f1030 at 960x540): SURF_CAUSTIC keeps it at 0.25 through
    the ride, ramping (linear) to full for the climb f1034-1046; the launch frames and the step off at f1053 unchanged.
  - pinkish zig-zag glints f1000-1010 = the face strip (FX_P4c_S9_FaceStrip, isolated by hiding it) mirrored in the
    rippled face: FACE_STRIP mesh_keys 0.2 of its strength f990-1014, back to full by f1032 (the long face highlight
    the critic asked for stays through the climb).

Phase 4e (reviewer: "f1042-1044 the can is seen through a big blurry lip sheet and reads split, white blob left of it",
"f1044 -> 1045 the composition jumps"):
  - root cause 1 (split can): over the can's column the lip is a hook (barrel) that hardly changes f1040-1050: tip
    ~(q 0.52, z 0.40), underside / roof at z ~0.40, inner face below. The can rode the INNER face of the barrel and the
    riding camera, 0.34 m in front at can height, rose past the tip: f1042-1044.5 every line of sight to the can's
    upper half ran through the throwing lip ~15-20 cm in front of the lens (defocused, refracting) -> split can.
  - root cause 2 (jump): can_center took Wave.face_q at the can height; once that height passed the barrel roof
    (z > ~0.41) the inner-face crossing no longer exists and face_q returned the OUTER lip surface: q 0.35 -> 0.51
    between f1044.5 and f1045, a 17 cm teleport toward the camera (2nd difference 0.21 m / frame^2, ~25x the ride);
    the camera, rigidly attached, jumped with it. Plus a smaller velocity kink at the launch (pre: face speed; post:
    the launch velocity).
  - fix (CLIMB_EXIT, _hermite): the can rides the face as before until CLIMB_EXIT[0] (f1035), then leaves it on one
    C1 cubic path (wave frame q / z through the waypoints, x on a single span): out through the barrel mouth below the
    tip, up in front of the lip tip (the lip passes BEHIND the can, nothing between it and the lens) and onto the lip at
    the unchanged launch point P_L, arriving with the launch velocity V_L * tau'(0+) (no kink). The launch, hop,
    landing and float are untouched. The camera keeps riding with the can (+ CAM_SURF offset); a small linear
    correction over f1044-1050 matches its velocity to the post-launch spline (CAM_KEYS unchanged, so the camera
    after the launch is the phase 4d one).
  - the BREAK THROUGH claim-zone test of the RNG-drawn launch burst / foreground drops (keep()) runs on the phase 4d
    reference path (ride / cam_path_ref / AIM_REF): the same random draws are kept, so the spray after the launch is
    the same drops as before (only the can-attached surf spray moves with the can). The calm-zone / near-lens
    filters remove what the new OR the reference camera would show crossing the claim box / passing the lens.
  - white blob left of the can (f1036-1045): the milky lip-underside aeration (Wave.foam "over", A = 0.3 x over) on
    the barrel's roof / inner wall, seen from the low riding camera through the barrel mouth (isolated in test builds:
    gone with only "over" = 0; unchanged with the face streaks, lights, cards, spray and every FX object hidden).
    BARREL_CLEAR takes it off the profile points > 1-3 cm past the lip tip (underside, roof, inner wall) f1031-1058
    (smoothstep in / out); the lip tip, the falling curtain, the crest foam and everything from f1058 on are untouched.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import lib
from fx import liquid_surf as LS
from shots import s01, s04, s06, s08
from shots.s08 import bake, smooth

SHOT = dict(id=9)
LEAN_X = 6.0                    # deg, surfing lean (+ = top toward the camera side / out of the face)

LAUNCH_F = 1050                 # beat 49 (361 + 49 * 14.0625 = 1050.1)
# phase 4b: launch hop -> touchdown on the settled sea -> float
LAND_F = 1118                   # touchdown, just ahead of beat 54 (f1120.4)
LAND_XY = (-0.20, -1.38)        # in front of the collapsed wave, left of the camera (flat drink from f1110 on)
HOP = 0.27                      # apex above the launch point (m)
SUBMERGE = 0.042                # floating: base ~4 cm under the surface
PLUNGE = (1.2, 0.004)           # r2: plunge stop (frames, critically damped) + residual bob amplitude (m); None = round 1
BOB_P, BOB_TAU = 26.0, 8.0      # bob period / damping (frames, slow-mo)
SLIDE_K, DRIFT = 5.0, 0.0004    # skid after touchdown (frames), drift with the sea (m / frame)
AIM_LEAD = 3.0                  # round 2: frames of lead on the aim follow through the climb / launch
AIM_UP = 0.10                   # settled framing: aim above the can (can lower-middle, set above)
AIM_SETTLE = (16.0, 2.0)        # phase 4c: frames before LAND_F over which the aim eases onto the float line
CAM_FSTOP = 8.0                 # round 2: f/8 (5.6 left the crest foam as defocused white smoke)
SPRAY_ABS = 25.0                # phase 4c: spray / fragments absorption (mm-cm beads: pale amber, no red rims)
CLEAR_SPRAY = True              # phase 4c: spray drops in the clear crown drink (crown_mat), not the glowing gold bead
CROWN_N = 140                   # phase 4c: touchdown crown drops (360 incl. flat sheet shards = "brown chips")
CROWN_FINGERS = 15              # phase 4c: fingers on the crown sheet's rim (two beads pinch off each)
CROWN_LIFE = 16                 # phase 4c: crown sheet frames after the touchdown
CROWN_HMAX = 0.034              # phase 4c: crown sheet peak height (m, fingers up to ~1.2x)
CROWN_ABS = ((1.0, 0.72, 0.22), 60.0)   # phase 4c: clear drink for mm-thin sheets / beads: amber, never opaque
# round 2 (critic: "flat red-orange jelly / tomato paint"): lighter tint, less green absorbed -> thick drink deep
# amber, thin sheets pale gold; bump 0.8 -> 0.35 (the strong chop smeared every highlight into a brushed band)
# phase 4c (critic: "flat red-over-yellow layering", f1050): more of the orange in the skin tint, less absorption with
# less green taken out -> the thick body deep orange instead of red, the thin sheets orange-gold instead of pale yellow
WAVE_TINT = ((1.0, 0.82, 0.55), (1.0, 0.75, 0.45))       # round 2: (1.0, 0.90, 0.72), (1.0, 0.80, 0.55)
WAVE_ABSORB = (1.0, 0.76, 0.24)                         # round 2: (1.0, 0.82, 0.26)
WAVE_BUMP = 0.06                # phase 4c: 0.35 -> 0.06. The shader chop / draw-lines / mm capillary bump varied the
                                # normal below the pixel: every strip highlight smeared into white smoke (f1030) or
                                # serrated paint streaks (f1050), a glitter haze on the settled sea (isolated: bump 0
                                # gives crisp lines). The real ripples are geometry (Wave.verts rip, rings)
ABSORB = 4.5                    # wave absorption density (phase 4c; round 2: 7, round 1: 12, round 0: 14)
GLINT_SURF = (0.012, 0.0)       # r2: LGT_S9_Glint width (m) / energy (W) f990-1098: OFF (50 W: white wire squiggles;
                                # 0.15 m / 40 W tested: broad white blobs)
SURF_COLLAR_FOAM = 0.30         # r2: contact foam round the surfing can (x 0.40 line / 0.30 bow): the lower third of
                                # the can read milky and ghostly through the face collar at f1030
SEE_THROUGH_CARDS = True        # r2: under / back glow cards transparent where their glow has faded (see _see_through_mr)
MENISCUS = 0.0085               # r2: meniscus collar on the floating can (m; 0.006 before)
FLOAT_RIPPLE = 0.0025           # round 2: ring amplitude (4.5 mm: slopes ~0.5 rad broke the can's reflection apart)
FLOAT_FOAM = (0.06, 0.40)       # contact line / touchdown churn foam (phase 4c 0.22 -> 0.06: the milky collar read as a
                                # pale yellow band round the can base; round 2: 0.45 / 0.65: frosted sleeve)
TAIL_END, TAIL_DENSITY = 20, 10.0   # round 2: tail life after the launch (34 before), absorption (34: olive leaf)
NEAR_LENS = 0.24                # round 2: m, no surf drop closer to the riding camera (bokeh blisters)
SURF_SPRAY_N = 520              # round 2: rooster-tail drops (1100)
DROP_DENSITY = 8.0              # round 2: spray absorption (40: flat orange lentils / wood chips)
SPRAY_STRETCH = (0.3, 1.5)      # round 2: velocity stretch, max (0.5-0.7 / 2.5 before)
SHARD_FL = (0.95, 1.00)         # phase 4c: flatness of the sheet fragments (1 = round; round 2 0.62-0.88: flakes)
LIP_FOAM = (0.6, 0.45, 0.016)    # round 2: crest cap / torn-tip foam gain, tip band width (1, 1, 0.028: the torn lip
                                 # read as white translucent plastic sheets around the can at f1046-1054)
FOCUS_FADE = (0.30, 0.70, 0.85)  # round 2: crest foam fades from CoC 0.30 to 0.70 (relative) by 85 %
FACE_FOAM = 0.25                # phase 4c: foam streaks dragged down the face (0.45: white vertical drips at f1050)
MICRO = 0.0                     # phase 4c: off (was 0.30: mm capillary bump = the sub-pixel smear above)
EMIT = 0.03                    # wave inner glow (was 0.12: the self-lit glow was the flat "orange jelly" cue)
# camera offsets from the can while surfing, then world keys after the launch
CAM_SURF = [(990, (0.25, -0.34, 0.035)), (1020, (0.23, -0.34, 0.02)), (1042, (0.21, -0.34, 0.01)),
            (1050, (0.22, -0.35, 0.04))]
# the can flies over the camera's left shoulder: the camera rises with the burst, whips round to the left and
# settles low on the wave side looking out over the open sea (the set, ring + sun, beyond the floating can)
CAM_POST = [(1068, (0.19, -0.97, 0.56)), (1086, (0.20, -1.00, 0.50)), (1102, (0.16, -1.01, 0.33)),
            (1118, (0.10, -1.02, 0.20)), (1135, (0.07, -1.03, 0.165)), (1150, (0.06, -1.04, 0.16)),
            (1200, (0.03, -1.08, 0.21))]
CAN_ROT_Z = -0.14
# phase 4d: extra centre height (m), extra offset out of the face (m) while surfing, eased out smoothly from frame a to b
# (0 well before the climb to the lip / the launch): the lower half no longer sits deep in the face's toe and is no
# longer seen bent through the refracting drink (f1000-1030)
SURF_LIFT = (0.07, 0.020, 995.0, 1042.0)
FILM_SURF = (0.55, 0.5)         # phase 4d: drink film on the surfing can: height, lace foam (x; 1, 1 = phase 4c)
# phase 4d: surf caustic net (LGT_P4b_S9_SurfCaustic) energy factor keys, linear: its bright wavy cells on the lower
# third read as dents / crumples in the aluminium at f1000-1030 (isolated by hiding it); full again for the climb
SURF_CAUSTIC = [(990, 0.25), (1034, 0.25), (1046, 1.0)]
# phase 4e: the climb leaves the face at CLIMB_EXIT[0] and goes round the lip tip to the launch point:
# [(frame, q = distance toward the camera in the wave frame (m), centre height z (m))] waypoints, C1 cubic through
# them (out through the barrel mouth under the tip, up in front of it, onto the lip at P_L with the launch velocity)
# phase 4e: the lip-underside aeration (Wave.foam "over") is taken off the barrel's inside (profile points > 1-3 cm past
# the lip tip: underside, roof, inner wall) while the can climbs in front of the barrel mouth: seen from the low riding
# camera through the mouth it was the white blob left of the can (f1036-1045; isolated: gone with only "over" = 0,
# unchanged with the face streaks, every light, card, spray and FX object hidden). (in from, full, out from, off) frames
BARREL_CLEAR = (1031.0, 1036.0, 1050.0, 1058.0)
CLIMB_EXIT = (1035.0, [(1040.5, 0.45, 0.255), (1043.5, 0.57, 0.30), (1046.5, 0.585, 0.42)])
Y0, VW = 0.0, 0.0015            # wave frame: world y = Y0 - VW*(f-990) - q   (q: toward the camera)

# ------------------------------------------------------------------ wave profile (q, z), back -> front
PHASES = [
    (990, [(-2.5, 0), (-1.2, 0.03), (-0.7, 0.14), (-0.38, 0.33), (-0.15, 0.47), (0.02, 0.53), (0.12, 0.52),
           (0.20, 0.48), (0.26, 0.43), (0.30, 0.38), (0.34, 0.32), (0.38, 0.26), (0.43, 0.19), (0.50, 0.12),
           (0.65, 0.05), (0.9, 0.015), (2.0, 0)]),
    (1018, [(-2.5, 0), (-1.2, 0.03), (-0.7, 0.15), (-0.38, 0.37), (-0.12, 0.55), (0.06, 0.63), (0.18, 0.63),
            (0.27, 0.59), (0.32, 0.53), (0.32, 0.47), (0.31, 0.41), (0.31, 0.34), (0.33, 0.25), (0.39, 0.15),
            (0.55, 0.06), (0.85, 0.02), (2.0, 0)]),
    (1046, [(-2.5, 0), (-1.2, 0.03), (-0.7, 0.16), (-0.38, 0.40), (-0.10, 0.59), (0.12, 0.66), (0.32, 0.62),
            (0.46, 0.51), (0.52, 0.38), (0.46, 0.35), (0.38, 0.41), (0.29, 0.37), (0.25, 0.25), (0.32, 0.12),
            (0.50, 0.05), (0.85, 0.02), (2.0, 0)]),
    (1100, [(-2.5, 0), (-1.2, 0.03), (-0.7, 0.15), (-0.38, 0.36), (-0.08, 0.52), (0.15, 0.57), (0.40, 0.52),
            (0.58, 0.38), (0.64, 0.20), (0.57, 0.17), (0.47, 0.27), (0.34, 0.28), (0.28, 0.18), (0.33, 0.09),
            (0.48, 0.04), (0.85, 0.02), (2.0, 0)]),
    (1190, [(-2.5, 0), (-1.2, 0.02), (-0.7, 0.09), (-0.38, 0.20), (-0.08, 0.29), (0.15, 0.32), (0.38, 0.30),
            (0.55, 0.24), (0.66, 0.16), (0.70, 0.12), (0.74, 0.09), (0.78, 0.07), (0.82, 0.05), (0.88, 0.04),
            (0.98, 0.03), (1.2, 0.01), (2.0, 0)]),
]
NV_ACT = 230                    # profile samples on the active part (arc-length spaced)
# phase 4b: the active profile ended in a 2 cm step onto ONE 1.8 m quad (the front flat), exactly where the can
# now lands and floats: 1 cm samples continue it, easing to the sea level over EXT_L (contact, rings, wake)
NE_EXT, EXT_L = 80, 0.80
BACK_FLAT = [-16.0, -9.0, -5.5, -3.6]
FRONT_FLAT = [2.8, 4.2, 6.5, 11.0]


def ctrl_at(f):
    """Control polygon at (fractional) frame f: smoothstep blend between neighbouring phases."""
    if f <= PHASES[0][0]:
        return np.array(PHASES[0][1], float)
    for (fa, pa), (fb, pb) in zip(PHASES[:-1], PHASES[1:]):
        if f <= fb:
            u = smooth(fa, fb, f)
            return (1 - u) * np.array(pa, float) + u * np.array(pb, float)
    return np.array(PHASES[-1][1], float)


def catmull(P, n_per=24):
    """Centripetal Catmull-Rom through P (k,2) -> dense polyline."""
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = t0 + np.linalg.norm(p1 - p0) ** 0.5 + 1e-6
        t2 = t1 + np.linalg.norm(p2 - p1) ** 0.5 + 1e-6
        t3 = t2 + np.linalg.norm(p3 - p2) ** 0.5 + 1e-6
        for t in np.linspace(t1, t2, n_per, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(P[-2])
    return np.array(out)


def profile_at(f):
    """Arc-length resampled active profile (NV_ACT, 2) between control points 1 and 15."""
    C = ctrl_at(f)
    D = catmull(C[1:16])
    seg = np.linalg.norm(np.diff(D, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    ss = np.linspace(0, s[-1], NV_ACT)
    q = np.interp(ss, s, D[:, 0]); z = np.interp(ss, s, D[:, 1])
    return np.stack([q, z], axis=1)


def extend_front(P):
    """(..., NV, 2) active profile(s) -> + NE_EXT samples continuing the front at 1 cm, easing to z 0."""
    qe, ze = P[..., -1:, 0], P[..., -1:, 1]
    u = np.linspace(1.0 / NE_EXT, 1.0, NE_EXT)
    k = 1.0 - u * u * (3 - 2 * u)
    Pe = np.stack([qe + EXT_L * u, ze * k], axis=-1)
    return np.concatenate([P, Pe], axis=-2)


def _hermite(keys):
    """Phase 4e: piecewise cubic Hermite through keys [(frame, Vector, tangent per frame or None)]; a None tangent
    is the non-uniform Catmull-Rom one (C1 everywhere)."""
    T = []
    for i, (f, p, v) in enumerate(keys):
        T.append(v if v is not None else (keys[i + 1][1] - keys[i - 1][1]) / (keys[i + 1][0] - keys[i - 1][0]))

    def fn(f):
        for i in range(len(keys) - 1):
            fa, pa, _ = keys[i]; fb, pb, _ = keys[i + 1]
            if f <= fb or i == len(keys) - 2:
                h = fb - fa; u = min(max((f - fa) / h, 0.0), 1.0); u2, u3 = u * u, u * u * u
                return (pa * (2 * u3 - 3 * u2 + 1) + T[i] * ((u3 - 2 * u2 + u) * h) + pb * (3 * u2 - 2 * u3)
                        + T[i + 1] * ((u3 - u2) * h))
    return fn


def _ss(a, b, x):
    """Vectorised smoothstep (a > b allowed: falling edge)."""
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def column_x(dense=(-0.95, 0.15), dx=0.0085, grow=1.12, reach=7.4):
    """Column positions along the crest: 8.5 mm spacing where the can surfs / launches (contact
    detail, wake, collar), geometric growth outward to +-7.4 m (the far sea only needs the silhouette)."""
    xs = list(np.arange(dense[0], dense[1] + 1e-9, dx))
    step = dx
    while xs[-1] < reach:
        step = min(step * grow, 0.6); xs.append(min(xs[-1] + step, reach))
    step = dx
    while xs[0] > -reach:
        step = min(step * grow, 0.6); xs.insert(0, max(xs[0] - step, -reach))
    return np.array(xs)


class Wave:
    """Precomputed profile bank over phase time; columns along X sample it with a peel offset.

    Fix item 18: per vertex and frame it also produces the data the drink shader needs (foam / aeration
    amount, the can's wake, the arc-length surface coordinate) and it deforms the face around the surfing
    can (meniscus collar, bow wave ahead, trough + wake behind)."""

    def __init__(self, f0, f1):
        self.f0, self.f1 = f0, f1
        self.bank_f = np.arange(f0 - 30, f1 + 31, 1.0)
        self.bank = np.array([profile_at(f) for f in self.bank_f])          # (nb, NV, 2)
        self.x = column_x()
        self.nu = len(self.x)
        self.peel = -16.0 * np.clip(self.x, -1.5, 1.5)                       # frames: the break peels toward -x
        self.hs = np.clip(1.0 - 0.10 * (self.x / 1.2) ** 2, 0.45, 1.0)
        rnd = np.random.default_rng(9)
        self.ph = rnd.uniform(0, 6.28, 16)
        self.can_pose = None             # f -> (centre, axis, travel dir) world, set by build()
        self.land_f = None               # phase 4b: frame the can touches down on the settled sea (float contact)
        self.calm_mask = None            # (f, X, Yw, Z) -> 0..1 inside the BREAK THROUGH claim box, set by build()
        self.focus_mask = None           # round 2: (f, X, Yw, Z) -> 1 near the focus plane .. 0.15 far out of it
        self.data = {}                   # f -> (N, 3) float32 (foam coverage, aeration, s)

    def column_profiles(self, f):
        """(nu, NV, 2) active profiles at frame f."""
        fx = np.clip(f + self.peel, self.bank_f[0], self.bank_f[-1])
        i = np.clip(np.searchsorted(self.bank_f, fx) - 1, 0, len(self.bank_f) - 2)
        w = (fx - self.bank_f[i])[:, None, None]
        P = (1 - w) * self.bank[i] + w * self.bank[i + 1]
        P = P.copy()
        P[:, :, 1] *= self.hs[:, None]
        return P

    def shift(self, f):
        return Y0 - VW * (f - 990.0)

    # ---------------------------------------------------------------- foam / aeration field
    def foam(self, f, X, q, z, nz, s, front, Yw):
        x = self.x[:, None]; ph = self.ph
        fc = (f + self.peel)[:, None]
        br = _ss(1022.0, 1046.0, fc)                                          # lip pitching -> breaking
        col = _ss(1078.0, 1128.0, fc)                                         # collapse -> whitewater
        zmax = np.maximum(z.max(axis=1, keepdims=True), 1e-3)
        h = z / zmax
        # crest cap: a narrow band (h 0.97-0.995) until the lip is really breaking, widening as it spills,
        # broken along the crest into clumps (never one continuous stripe)
        lo = 0.97 - 0.05 * _ss(0.5, 0.9, br)
        clump = _ss(0.45, 0.70, 0.5 + 0.5 * np.sin(x * 37 + ph[8]) * np.sin(x * 11 + 0.03 * f + ph[9]))
        clump = clump * (0.55 + 0.45 * _ss(0.3, 0.7, 0.5 + 0.5 * np.sin(x * 97 + ph[10] - 0.05 * f)))
        cap = _ss(lo, 0.995, h) * (0.04 + 0.96 * br * br) * (0.10 + 0.90 * clump) * LIP_FOAM[0]
        over = _ss(0.15, -0.45, nz) * _ss(0.22, 0.42, h) * br                 # lip underside / falling curtain
        # torn lip edge: only once the lip has really thrown (tip near crest height); on the steep pre-break
        # face the front-most point jumps between ripple crests column to column -> isolated chips (removed)
        jt = np.argmax(np.where(h > 0.40, q, -9.0), axis=1)
        ar = np.arange(len(jt))
        s_t = s[ar, jt][:, None]; h_t = h[ar, jt][:, None]
        thrown = _ss(0.80, 0.93, h_t) * _ss(1030.0, 1046.0, fc)
        rag = 0.25 + 0.75 * _ss(0.35, 0.65, 0.5 + 0.5 * np.sin(x * 53 + ph[11]) * np.sin(x * 17 - 0.02 * f + ph[12]))
        tip = np.exp(-((s - s_t) / LIP_FOAM[2]) ** 2) * br * thrown * rag * LIP_FOAM[1]
        if BARREL_CLEAR[0] < f < BARREL_CLEAR[3]:                              # phase 4e: no milk inside the barrel
            wb = smooth(BARREL_CLEAR[0], BARREL_CLEAR[1], f) * (1.0 - smooth(BARREL_CLEAR[2], BARREL_CLEAR[3], f))
            over = over * (1.0 - wb * _ss(0.01, 0.03, s - s_t))               # past the tip: underside, roof, wall
        drift = 0.012 * f
        st = (0.5 + 0.22 * np.sin(x * 61 + ph[3]) + 0.18 * np.sin(x * 143 + drift + ph[4])
              + 0.20 * np.sin(x * 23 - 0.6 * drift + ph[5]))
        st = np.clip((st - 0.42) / 0.5, 0.0, 1.0)                              # discrete streaks along x
        br_l = _ss(1034.0, 1058.0, fc)                                        # streaks only once the lip has thrown
        face = front * _ss(0.16, 0.55, h) * (1 - _ss(0.90, 0.98, h)) * st * (FACE_FOAM * br_l)
        wn = 0.5 + 0.5 * np.sin(x * 19 + s * 11 + ph[6] + 0.02 * f) * np.sin(x * 7.3 - s * 17 + ph[7])
        # whitewater on the collapsed wave; phase 4b: lacy, 0.4x (seen up close behind the floating can the full
        # cover read as a pale sandy rock)
        white = 0.4 * col * front * _ss(0.015, 0.09, z) * _ss(0.15, 0.75, wn)
        F = np.maximum(cap, tip) + face + white
        if self.focus_mask is not None:                                       # round 2: crest foam far out of
            fm = self.focus_mask(f, X, Yw, z)                                 # focus read as white smoke clouds
            if fm is not None:
                F = np.maximum(cap, tip) * fm + face * fm + white
        if self.calm_mask is not None:                                        # BREAK THROUGH claim box f1008-1050
            mk = self.calm_mask(f, X, Yw, z)
            if mk is not None:
                F = F * (1.0 - 0.92 * mk)
        far = np.clip(2.2 - np.abs(x) / 2.0, 0.0, 1.0)                        # far columns sit in the haze
        # phase 4b: the camera now stays on the drink to the end (the can floats in it): the foam no longer
        # dissolves with the (old) wave-lights-off at f1095-1118
        # aeration (milky, no white foam) only in the throat / falling curtain and the churned collapse;
        # the open face stays clear drink (no baseline milk)
        A = np.maximum(0.30 * over, 0.5 * white)
        return np.clip(F * far, 0.0, 1.0), np.clip(A * far, 0.0, 1.0)

    # ---------------------------------------------------------------- can contact
    def contact(self, f, X, Yw, z, front):
        """-> (normal displacement, wake foam) on the active part."""
        disp = np.zeros_like(z); W = np.zeros_like(z)
        if self.can_pose is None:
            return disp, W
        R, H2 = lib.CAN_R, lib.CAN_H / 2
        ph = self.ph
        wc = 1.0 - smooth(LAUNCH_F - 3, LAUNCH_F + 3, f)
        if wc > 0:
            c, a, vd = self.can_pose(f)
            vx, vy, vz = X - c.x, Yw - c.y, z - c.z
            t = vx * a.x + vy * a.y + vz * a.z
            rx, ry, rz = vx - t * a.x, vy - t * a.y, vz - t * a.z
            d = np.sqrt(rx * rx + ry * ry + rz * rz) + 1e-9
            win = _ss(H2 + 0.012, H2 - 0.004, np.abs(t)) * front
            lead = np.clip((rx * vd.x + ry * vd.y + rz * vd.z) / d, -1.0, 1.0)
            e1 = (vd - a * vd.dot(a)); e1 = e1.normalized() if e1.length > 1e-6 else Vector((1, 0, 0))
            e2 = a.cross(e1)
            ang = np.arctan2(rx * e2.x + ry * e2.y + rz * e2.z, rx * e1.x + ry * e1.y + rz * e1.z)
            # the liquid piles up around the can and climbs its wall (~16 mm at the sides, more on the
            # leading side), bow wave ahead, trough behind
            collar = 0.018 * np.exp(-((d - R - 0.008) / 0.012) ** 2)
            bow = 0.008 * np.exp(-((d - R - 0.012) / 0.016) ** 2) * np.clip(lead, 0, 1) ** 1.5
            trough = -0.008 * np.exp(-((d - R - 0.006) / 0.020) ** 2) * np.clip(-lead, 0, 1)
            disp += wc * win * (collar + bow + trough)
            # contact foam: a thin BROKEN meniscus line + a few bubbles on the bow, no halo
            brk = np.clip(0.2 + 0.8 * np.sin(ang * 5 + 0.7 * f + ph[13]) * np.sin(ang * 3 - 0.4 * f + ph[14]), 0, 1)
            brk2 = np.clip(0.5 + 0.5 * np.sin(ang * 9 - 0.9 * f + ph[15]), 0, 1)
            W = np.maximum(W, wc * win * SURF_COLLAR_FOAM * (0.40 * np.exp(-((d - R - 0.002) / 0.005) ** 2) * (0.3 + 0.7 * brk)
                                          + 0.30 * np.exp(-((d - R - 0.022) / 0.010) ** 2)
                                          * np.clip(lead, 0, 1) * brk2))
        post = 1.0 - smooth(LAUNCH_F + 8, LAUNCH_F + 45, f)
        for k in range(2, 44, 2):                                              # wake: carved line + broken foam edges
            fk = f - k
            if fk > LAUNCH_F or fk < self.f0 - 14 or post <= 0:
                continue
            ck, _, _ = self.can_pose(fk)
            dy = np.maximum(np.abs(Yw - ck.y) - 0.06, 0.0)                     # only ON the face it carved
            dk = np.sqrt((X - ck.x) ** 2 + (z - ck.z) ** 2 + dy * dy)
            rk = 0.024 + 0.0016 * k
            age = np.exp(-k / 22.0) * post
            core = 0.06 * np.exp(-(dk / rk) ** 2)
            wa = np.arctan2(z - ck.z, X - ck.x)
            bk = np.clip(0.15 + 0.85 * np.sin(wa * 4 + k * 0.9 + ph[13]) * np.sin(wa * 7 - k * 0.5), 0, 1)
            edge = 0.55 * np.exp(-((dk - rk) / 0.006) ** 2) * bk
            W = np.maximum(W, front * age * np.maximum(core, edge))
            if k <= 14:
                disp -= front * 0.0045 * np.exp(-(dk / 0.022) ** 2) * np.exp(-k / 6.0) * post
        if LAUNCH_F - 1 <= f < LAUNCH_F + 40:                                   # the can tears a hole in the lip
            c, _, _ = self.can_pose(LAUNCH_F)
            dy = np.maximum(np.abs(Yw - c.y) - 0.05, 0.0)
            dl = np.sqrt((X - c.x) ** 2 + (z - c.z) ** 2 + dy * dy)
            u = (f - LAUNCH_F) / 40.0
            rh = 0.035 + 0.025 * float(np.clip((f - LAUNCH_F) / 10.0, 0.0, 1.0))
            amp = 0.026 * smooth(LAUNCH_F - 1, LAUNCH_F + 1, f) * (1.0 - smooth(LAUNCH_F + 6, LAUNCH_F + 16, f))
            disp -= front * amp * np.exp(-(dl / rh) ** 2)                     # real notch (geometry), not a decal
            wa = np.arctan2(z - c.z, X - c.x)
            bk = np.clip(0.25 + 0.75 * np.sin(wa * 6 + ph[14]) * np.sin(wa * 11 - 0.3 * f), 0, 1)
            W = np.maximum(W, front * (1 - u) * 0.85 * np.exp(-((dl - rh) / 0.012) ** 2) * bk)   # torn foam rim
        if self.land_f is not None and f >= self.land_f - 1.0:
            d_, W_ = self.float_contact(f, X, Yw, z)
            disp += d_; W = np.maximum(W, W_)
        return disp, W

    def float_contact(self, f, X, Yw, z):
        """Phase 4b: the can floating IN the settled drink after the landing: meniscus collar climbing the
        wall, impact crater + travelling rim, a train of ripple rings running out from the bobbing can,
        broken foam on the contact line and a short-lived churned patch where it hit."""
        R, H2 = lib.CAN_R, lib.CAN_H / 2
        ph = self.ph
        t = f - self.land_f
        c, a, _ = self.can_pose(f)
        az = a.z if abs(a.z) > 0.2 else 0.2
        k = (z - c.z) / az                                                  # axis parameter at the surface level
        rx = X - (c.x + a.x * k); ry = Yw - (c.y + a.y * k)
        d = np.sqrt(rx * rx + ry * ry) + 1e-9
        r = np.maximum(d - R, 0.0)
        ang = np.arctan2(ry, rx)
        pres = smooth(self.land_f - 1.0, self.land_f + 1.0, f)
        win = _ss(H2 + 0.010, H2 - 0.004, np.abs(k)) * pres                 # the surface crosses the can
        tp = max(t, 0.0)
        # meniscus: the drink climbs the wetted wall (~6 mm, resolved by the 8.5 mm / 1 cm mesh as a collar)
        # r2: 6 -> 8.5 mm (the waterline read as a hard straight cut; the raised collar catches a curved highlight)
        disp = MENISCUS * np.exp(-((r - 0.002) / 0.009) ** 2) * win
        # impact: crater around the can, then a rim running outward
        disp -= 0.022 * np.exp(-(r / 0.030) ** 2) * np.exp(-tp / 3.5) * pres
        disp += 0.010 * np.exp(-((r - 0.018 - 0.0065 * tp) / 0.016) ** 2) * np.exp(-tp / 7.0) * pres
        # ripple train (lambda 4.5 cm, 4.5 mm / frame slow-mo phase speed) behind a front, fed by the bob
        lam, cr = 0.045, 0.0045
        fr = 0.02 + cr * tp
        amp = FLOAT_RIPPLE * (0.40 + 0.60 * np.exp(-tp / 60.0)) / np.sqrt(1.0 + r / 0.05)
        disp += amp * np.sin(2 * np.pi * (r / lam - tp * cr / lam)) * np.exp(-r / 0.30) * _ss(fr + 0.03, fr - 0.01, r) * pres
        # foam: thin broken contact line + a churned patch where it hit (lace comes from the shader)
        brk = np.clip(0.25 + 0.75 * np.sin(ang * 6 + 0.3 * f + ph[13]) * np.sin(ang * 4 - 0.2 * f + ph[14]), 0, 1)
        # round 2 (critic: "a dirty yellow frosted sleeve around the can base"): a thin broken white line on the
        # wetted wall only, the churned patch short-lived (the clear drink wall and the collar carry the contact)
        W = FLOAT_FOAM[0] * np.exp(-((r - 0.0015) / 0.0035) ** 2) * (0.20 + 0.80 * brk) * win
        W = np.maximum(W, FLOAT_FOAM[1] * np.exp(-((r - 0.012 - 0.004 * tp) / 0.018) ** 2) * np.exp(-tp / 9.0)
                       * (0.2 + 0.8 * brk) * pres)
        return disp, W

    def verts(self, f):
        P = extend_front(self.column_profiles(f))                             # (nu, NV + NE_EXT, 2)
        nu, nv = P.shape[0], P.shape[1]
        # 2D normals of the profile (pointing out of the liquid: up/front)
        dq = np.gradient(P[:, :, 0], axis=1); dz = np.gradient(P[:, :, 1], axis=1)
        L = np.sqrt(dq ** 2 + dz ** 2) + 1e-9
        nq, nz = -dz / L, dq / L
        X = np.repeat(self.x[:, None], nv, axis=1)
        q, z = P[:, :, 0], P[:, :, 1]
        ph = self.ph; t = f
        rip = (0.0026 * np.sin(X * 23 + q * 17 - 0.09 * t + ph[0]) + 0.0022 * np.sin(X * 41 - q * 31 + 0.12 * t + ph[1])
               + 0.0012 * np.sin(X * 83 + q * 67 - 0.2 * t + ph[2]))
        rip *= np.clip(z / 0.05, 0.3, 1.0)                                    # calmer on the flat sea
        q = q + nq * rip; z = z + nz * rip
        # arc length along the profile + front side (past the crest top)
        seg = np.sqrt(np.diff(q, axis=1) ** 2 + np.diff(z, axis=1) ** 2)
        s = np.concatenate([np.zeros((nu, 1)), np.cumsum(seg, axis=1)], axis=1)
        jc = np.argmax(z, axis=1)
        s_c = s[np.arange(nu), jc][:, None]
        front = 1.0 / (1.0 + np.exp(-(s - s_c) / 0.012))
        F, A = self.foam(f, X, q, z, nz, s, front, self.shift(f) - q)
        disp, W = self.contact(f, X, self.shift(f) - q, z, front)
        F = np.clip(F + W, 0.0, 1.0); A = np.clip(A + 0.3 * W, 0.0, 1.0)
        q = q + nq * disp; z = z + nz * disp
        # flats + bottom closure
        bq = np.array(BACK_FLAT); fq = np.array(FRONT_FLAT)
        Q = np.concatenate([np.repeat(bq[None], nu, 0), q, np.repeat(fq[None], nu, 0),
                            np.repeat(np.array([[fq[-1], fq[-1] * 0 + bq[0]]]), nu, 0)], axis=1)
        Z = np.concatenate([np.zeros((nu, len(bq))), z, np.zeros((nu, len(fq))), np.full((nu, 2), -0.8)], axis=1)
        Xa = np.repeat(self.x[:, None], Q.shape[1], axis=1)
        Yw = self.shift(f) - Q
        V = np.stack([Xa, Yw, Z], axis=2).reshape(-1, 3)
        # shader data on the full loop (flats: no foam, s continues outward)
        zf = np.zeros((nu, len(fq)))
        Fd = np.concatenate([np.zeros((nu, len(bq))), F, zf, np.zeros((nu, 2))], axis=1)
        Wd = np.concatenate([np.zeros((nu, len(bq))), A, zf, np.zeros((nu, 2))], axis=1)
        Sd = np.concatenate([-(q[:, :1] - bq[None]), s, s[:, -1:] + (fq[None] - q[:, -1:]), np.zeros((nu, 2))], axis=1)
        self.data[f] = np.stack([Fd, Wd, Sd], axis=2).reshape(-1, 3).astype(np.float32)
        return V

    def loop_len(self):
        return len(BACK_FLAT) + NV_ACT + NE_EXT + len(FRONT_FLAT) + 2

    def faces(self):
        nl = self.loop_len()
        F = []
        for i in range(self.nu - 1):
            a0, b0 = i * nl, (i + 1) * nl
            for j in range(nl):
                j2 = (j + 1) % nl
                F.append((a0 + j, a0 + j2, b0 + j2, b0 + j))
        return F

    def face_q(self, f, x, z_level):
        """q of the FRONT face (below the lip) at height z_level, at column x."""
        P = profile_at(np.clip(f + float(np.interp(x, self.x, self.peel)), self.bank_f[0], self.bank_f[-1]))
        hs = float(np.interp(x, self.x, self.hs))
        q, z = P[:, 0], P[:, 1] * hs
        # walk from the front (end) backward: first crossing of z_level
        for j in range(len(z) - 1, 0, -1):
            if (z[j] - z_level) * (z[j - 1] - z_level) <= 0 and z[j - 1] != z[j]:
                u = (z_level - z[j]) / (z[j - 1] - z[j])
                return q[j] + u * (q[j - 1] - q[j])
        return q[np.argmax(z)]

    def crest(self, f, x):
        P = profile_at(np.clip(f + float(np.interp(x, self.x, self.peel)), self.bank_f[0], self.bank_f[-1]))
        hs = float(np.interp(x, self.x, self.hs))
        j = int(np.argmax(P[:, 1]))
        return P[j, 0], P[j, 1] * hs

    def lip_points(self, f, with_dir=False):
        """World points along the lip tip (front-most active profile point above z 0.15) per column
        (+ the profile tangent there, pointing toward the tip, if with_dir)."""
        P = self.column_profiles(f)
        out = []
        for i in range(self.nu):
            q, z = P[i, :, 0], P[i, :, 1]
            m = z > 0.15
            if not m.any():
                continue
            j = int(np.argmax(np.where(m, q, -9)))
            p = (self.x[i], self.shift(f) - q[j], z[j])
            if with_dir:
                j0 = max(j - 3, 0)
                tq, tz = q[j] - q[j0], z[j] - z[j0]
                n = math.hypot(tq, tz) + 1e-9
                out.append((p, (0.0, -tq / n, tz / n)))
            else:
                out.append(p)
        return out

    def surf_z(self, f, x, y):
        """Liquid surface height (upper envelope, extended front, no chop) at world (x, y)."""
        P = extend_front(profile_at(np.clip(f + float(np.interp(x, self.x, self.peel)), self.bank_f[0], self.bank_f[-1])))
        hs = float(np.interp(x, self.x, self.hs))
        q0 = self.shift(f) - y
        zs = [P[j, 1] * hs for j in range(len(P) - 1) if (P[j, 0] - q0) * (P[j + 1, 0] - q0) <= 0]
        return max(zs) if zs else 0.0

    def height_at(self, f, x, y):
        """Max liquid height over (x, y) (upper envelope) - for camera clearance checks."""
        P = profile_at(np.clip(f + float(np.interp(x, self.x, self.peel)), self.bank_f[0], self.bank_f[-1]))
        hs = float(np.interp(x, self.x, self.hs))
        q0 = self.shift(f) - y
        zs = [P[j, 1] * hs for j in range(len(P) - 1) if (P[j, 0] - q0) * (P[j + 1, 0] - q0) <= 0]
        return max(zs) if zs else 0.0


def mat_wave():
    """Big-body orange drink (fix item 18): dense drink (transmission + strong amber absorption + inner glow)
    instead of a clear glass block, capillary chop + crest-parallel draw lines in the bump, lacy foam /
    aeration from the carried per-vertex data, aerial perspective (the far sea melts into the taupe sky).

    Round 2 (critic): saturated drink orange, not pastel salmon. The volume scatter (turbidity) lit the body
    with the taupe sky (refraction blocks direct light), which was the milk: it is gone (also -1 s/frame).
    Absorption 8 -> 14 with less green absorbed (orange, not tomato red): the thick body goes deep orange
    with soft internal depth, the thin lip glows amber; inner glow 0.12 (the old value, constant: the
    settled sea at the end keeps the old vivid orange). Sharper skin (roughness 0.012), stronger bump."""
    m = LS.mat_drink_wave("MAT_S9_Wave", frames=(990, 1200), haze=((0.30, 0.19, 0.145), 3.0, 11.0),
                          tint=WAVE_TINT[0], pale=WAVE_TINT[1],
                          absorb=WAVE_ABSORB, absorb_density=ABSORB, scatter_density=0.0,
                          emit=(1.0, 0.62, 0.14), emit_strength=EMIT,
                          rough=0.012, bump_strength=WAVE_BUMP, bump_dist=0.004, lace=True, micro=MICRO,
                          foam_col=(1.0, 0.95, 0.89))        # round 2: whiter foam (was 1.0, 0.88, 0.72: dirty yellow)
    _slim_deep_clone(m)
    return m


def _slim_deep_clone(m):
    """Phase 4: 'Maximum number of closures exceeded: 68 > 64' came from this material (3 Principled BSDFs + 2
    emissions; Cycles reserves the closures of every Principled lobe). The third Principled is only the cheap
    clone used for deep transmission bounces / shadow rays / glossy-seen liquid: a plain clear Principled
    (transmission 1, constant tint / roughness / IOR + the 0.12 inner glow). It becomes the equivalent
    Glass BSDF + Emission (same microfacet dielectric with Fresnel; same glow) -> well under the limit, the
    camera-seen shader (liquid + lacy foam) is untouched."""
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for b in list(N):
        if b.bl_idname != "ShaderNodeBsdfPrincipled":
            continue
        tw = b.inputs["Transmission Weight"]
        if tw.is_linked or tw.default_value < 0.999 or b.inputs["Base Color"].is_linked or b.inputs["Normal"].is_linked:
            continue
        g = N.new("ShaderNodeBsdfGlass"); g.distribution = "MULTI_GGX"
        g.inputs["Color"].default_value = b.inputs["Base Color"].default_value
        g.inputs["Roughness"].default_value = b.inputs["Roughness"].default_value
        g.inputs["IOR"].default_value = b.inputs["IOR"].default_value
        em = N.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = b.inputs["Emission Color"].default_value
        es = b.inputs["Emission Strength"]
        if es.is_linked:
            L(es.links[0].from_socket, em.inputs["Strength"])
        else:
            em.inputs["Strength"].default_value = es.default_value
        ad = N.new("ShaderNodeAddShader"); L(g.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
        for lk in list(b.outputs[0].links):
            L(ad.outputs[0], lk.to_socket)
        N.remove(b)


# round 2: hard face strip (mirror-placed per frame), back rim right behind the crest at lip height
FACE_STRIP = dict(len=4.0, w=0.04, energy=45.0, dist=1.7, dx=-0.12, dz=0.05,
                  # phase 4c: soft-gradient mesh strip in place of the area light (which stays built, hidden)
                  # r2: 0.08 m / 40 -> 0.30 m / 10, broken along its length (one thin line mirrored in the rippled face
                  # = a neon zig-zag scribble, f1000); off through the launch (0.12 drew the zig-zag at f1046-1056)
                  mesh_len=1.8, mesh_w=0.30, mesh_e=10.0, mesh_break=7.0,
                  # phase 4d: 0.2 f990-1014 (at full strength its broken glints on the rippled toe were pinkish zig-zag
                  # strokes beside the can, f1000-1010), full again from f1032 (phase 4c: 1.0 from f990)
                  mesh_keys=[(990, 0.2), (1014, 0.2), (1032, 1.0), (1040, 1.0), (1046, 0.0), (1080, 0.0)])
BACK_RIM = dict(loc=(-0.45, 1.5, 0.62), tgt=(-0.45, -0.3, 0.50), size=1.2, energy=140.0, color=(1.0, 0.66, 0.40))
P4_S9 = dict(key=2.0, rim=0.3, strip=1.0, backrim_tr=1.0,
             # item 23 caustics, gobo fallback: light bounced off the rippling settled sea dancing on the can's
             # lower body (rig space: can base origin, camera along -Y); on f1095 -> end
             # round 2: dark cells (lo 0), thin lines, ~3x bigger cells, energies 3 / 7 -> 6 / 10 (measured: the old
             # nets were invisible; 40-110 W washed the logo out); the surf net comes from camera-left onto the lower
             # third (it was overhead and only grazed the lid), the logo stays clean
             gobo=dict(loc=(0.06, -0.30, -0.05), tgt=(0.0, 0.0, 0.035), energy=3.0,   # 4c: 6 -> 3 (blotch on the logo)
                       color=(1.0, 0.70, 0.40),
                       cone_deg=16.0, scale=18.0, lo=0.0, hi=3.0, width=0.035, rate=0.05),
             surf_gobo=dict(loc=(-0.20, -0.12, 0.10), tgt=(0.0, 0.0, 0.03), energy=10.0, color=(1.0, 0.74, 0.46),
                            cone_deg=22.0, scale=12.0, lo=0.0, hi=3.0, width=0.035, rate=0.09))
P4B = dict(pan_dist=6.0, pan_z=2.2, pan_hit=0.45, pan_w=6.0, pan_h=1.6, pan_e=110.0, pan_col=(1.0, 0.93, 0.86),
           under_c=(-0.30, -0.90), under_z=-0.62, under_r=(2.2, 4.5), under_e=0.55, under_col=(1.0, 0.94, 0.84),
           key_glossy=False)     # round 2: the key softbox mirrored in the thin lip = white sheets f1040-1056
# round 2: pan 25 -> 110 (the settled sea mirrors it: the ring train and the can's reflection read), under glow
# 0.7 -> 0.55; soft amber card behind the crest (BACK_GLOW, transmission only); a small glossy-only key on the spray
# (DROP_SPEC); caustic gobo on the lower ring from f1095 (RING_GOBO)
# phase 4c settle (f1110 on): soft reflector band + ripple strips (mirror-placed from the camera at `at`), deeper drink,
# shallower / dimmer light table, peach rims faded on the floating can
SETTLE = dict(at=1170.0, refl_r=7.0, refl_span=80.0, refl_el=(1.5, 14.0), refl_peak=0.35, refl_e=1.0,
              refl_col=(1.0, 0.93, 0.85), strips=[(0.18, 0.05, 1.0), (0.30, -0.20, 0.7)],
              strip_dist=2.4, strip_len=1.2, strip_w=0.06, strip_e=12.0,
              # r2: 32 / (1, .85, .22) / 0.42 m / 0.30 -> 30 / (1, .62, .18) / 0.52 m / 0.45: the body read rust-brown
              # and the submerged can base olive-yellow (too much green kept; the light table now ~10 cm under)
              absorb=30.0, absorb_col=(1.0, 0.62, 0.18), under_dz=0.52, under_e=0.45, rim=0.05)
# r2: ON ONLY for the airborne spray (f1057-1098): during the surf its falloff refracted through the rippled crest drew
# the dark olive "worm" marbling on the face (isolated by hiding it, f1000 / f1030); a wide card with a flat core
# (10 x 3 m, core 0.65) backlights the flying beads pale amber (they read as brown chips against the taupe set);
# off before the settled sea comes into view (the card cuts through the drink: the sea turned flat coral). The
# round-2 card (3.6 x 1.0 m, BACK_GLOW_LIP) stays for the launch only (f1040-1060: the crest spray pale gold)
BACK_GLOW = dict(c=(-0.35, 1.1, 0.60), size=(10.0, 3.0), core=0.65, e=1.2,
                 keys=((990, 0.0), (1057, 0.0), (1063, 1.0), (1088, 1.0), (1098, 0.0)), col=(1.0, 0.74, 0.44))
BACK_GLOW_LIP = dict(c=(-0.35, 1.1, 0.60), size=(3.6, 1.0), core=0.25, e=1.2,
                     keys=((990, 0.0), (1038, 0.0), (1044, 1.0), (1054, 1.0), (1060, 0.0)), col=(1.0, 0.74, 0.44))
# r2: 0.30 m / 45 W -> 0.06 m / 150 W: a small hard source, one pinpoint catch-light per bead (brown-chip cue at f1080)
DROP_SPEC = dict(loc=(-1.2, -1.6, 2.4), tgt=(-0.1, -0.6, 0.5), size=0.06, energy=150.0)
RING_GOBO = dict(back=5.0, z=0.08, aim_z=0.8, cone=70.0, blend=0.6, scale=25.0, energy=1100.0, lo=0.1, hi=3.0,
                 color=(1.0, 0.74, 0.46), rate=0.03, on=1095)


def soft_reflector(name, center, az0, radius, az_span, el_lo, el_hi, strength, col, peak=0.3, nu=48, nv=14):
    """Phase 4c: curved, feathered emissive band seen by GLOSSY rays only (no light-tree entry): a cylinder arc around
    `center` (sea level), azimuth az0 +- az_span / 2 (rad, 0 = +Y), elevation el_lo..el_hi (rad) seen from `center`.
    Emission: a smooth window across (feathered sides) and a vertical profile brightest at `peak` (0 bottom .. 1 top),
    falling smoothly to 0 at both edges: the studio's curved diffusion scrim, whose reflection in the rippled drink is
    a soft gradient broken by the rings, never a hard-edged rectangle. -> (object, strength socket)."""
    me = bpy.data.meshes.new(name)
    V, F, UV = [], [], []
    for j in range(nv + 1):
        v = j / nv
        el = el_lo + (el_hi - el_lo) * v
        for i in range(nu + 1):
            u = i / nu
            az = az0 + (u - 0.5) * az_span
            V.append((center[0] + radius * math.sin(az), center[1] + radius * math.cos(az),
                      center[2] + radius * math.tan(el)))
            UV.append((u, v))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            F.append((a, a + 1, a + nu + 2, a + nu + 1))
    me.from_pydata(V, [], F)
    uvl = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = UV[me.loops[li].vertex_index]
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new("MAT_" + name); m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for nd in list(N):
        N.remove(nd)
    out = N.new("ShaderNodeOutputMaterial")
    uvn = N.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"
    sp = N.new("ShaderNodeSeparateXYZ"); L(uvn.outputs[0], sp.inputs[0])

    def mr(val, a, b):
        n = N.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHERSTEP"; n.clamp = True
        L(val, n.inputs["Value"])
        n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b
        return n.outputs["Result"]

    def math_(op, a, b):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        return n

    cx = math_("ABSOLUTE", math_("SUBTRACT", sp.outputs[0], 0.5).outputs[0], 0.0)
    w = math_("MULTIPLY", mr(cx.outputs[0], 0.5, 0.15),
              math_("MULTIPLY", mr(sp.outputs[1], 0.0, peak), mr(sp.outputs[1], 1.0, peak)).outputs[0])
    st = math_("MULTIPLY", w.outputs[0], strength)
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1)
    L(st.outputs[0], em.inputs["Strength"])
    _see_through(N, L, em, w.outputs[0], out, math_)
    me.materials.append(m)
    for attr in ("visible_camera", "visible_diffuse", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
        setattr(o, attr, False)
    return o, st.inputs[1]


def _see_through(N, L, em, w, out, math_):
    """Phase 4c r2: the glossy-only emitter is OPAQUE to the glossy rays that hit it, so wherever its emission window
    falls to 0 it mirrored as BLACK in the drink (the tray-like slab edge / dark horizon band, f1110-1199; the dark
    outlines round the face-strip glints). Emission + Transparent weighted (1 - window): outside the window the
    rays pass on to whatever is behind it (the set, the haze)."""
    tr = N.new("ShaderNodeBsdfTransparent")
    inv = math_("SUBTRACT", 1.0, w)
    cmb = N.new("ShaderNodeCombineXYZ")
    for k in range(3):
        L(inv.outputs[0], cmb.inputs[k])
    L(cmb.outputs[0], tr.inputs["Color"])
    ad = N.new("ShaderNodeAddShader"); L(em.outputs[0], ad.inputs[0]); L(tr.outputs[0], ad.inputs[1])
    L(ad.outputs[0], out.inputs["Surface"])


def soft_strip(name, length, width, strength, col=(1.0, 0.95, 0.88), end_fade=0.3, breakup=0.0):
    """Phase 4c: a strip softbox as the camera sees it in a reflection - an emissive plane (local X = length, Y = width)
    seen by GLOSSY rays only, brightest along its centre line and falling smoothly to 0 at both long edges (diffusion
    gradient), the ends feathered over `end_fade` of the length. Its reflection is a sharp highlight line with soft
    edges and fading ends, never a clipped white bar. -> (object, strength socket)."""
    me = bpy.data.meshes.new(name)
    hl, hw = length / 2, width / 2
    me.from_pydata([(-hl, -hw, 0), (hl, -hw, 0), (hl, hw, 0), (-hl, hw, 0)], [], [(0, 1, 2, 3)])
    uvl = me.uv_layers.new(name="UVMap")
    for li, uv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uvl.data[li].uv = uv
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new("MAT_" + name); m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for nd in list(N):
        N.remove(nd)
    out = N.new("ShaderNodeOutputMaterial")
    uvn = N.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"
    sp = N.new("ShaderNodeSeparateXYZ"); L(uvn.outputs[0], sp.inputs[0])

    def math_(op, a, b):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        return n

    def mr(val, a, b):
        n = N.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHERSTEP"; n.clamp = True
        L(val, n.inputs["Value"])
        n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b
        return n.outputs["Result"]

    across = mr(math_("ABSOLUTE", math_("SUBTRACT", sp.outputs[1], 0.5).outputs[0], 0.0).outputs[0], 0.5, 0.0)
    along = mr(math_("ABSOLUTE", math_("SUBTRACT", sp.outputs[0], 0.5).outputs[0], 0.0).outputs[0], 0.5, 0.5 - end_fade)
    win = math_("MULTIPLY", across, along)
    if breakup > 0:
        # r2: a broken scrim (feathered dark gaps along the length): one continuous line mirrored in the rippled face
        # was a neon-wire zig-zag; the broken strip gives a run of separate glints along the ripples
        nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "1D"
        nz.inputs["Scale"].default_value = breakup; nz.inputs["Detail"].default_value = 1.0
        L(sp.outputs[0], nz.inputs["W"])
        win = math_("MULTIPLY", win.outputs[0], mr(nz.outputs["Fac"], 0.42, 0.58))
    st = math_("MULTIPLY", win.outputs[0], strength)
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1)
    L(st.outputs[0], em.inputs["Strength"])
    _see_through(N, L, em, win.outputs[0], out, math_)
    me.materials.append(m)
    for attr in ("visible_camera", "visible_diffuse", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
        setattr(o, attr, False)
    return o, st.inputs[1]


def crown_h(tt):
    """Phase 4c: crown sheet height (m) tt frames after the touchdown: fast rise (~2 frames), slow collapse."""
    return CROWN_HMAX * (1.0 - math.exp(-tt / 0.9)) * math.exp(-tt / 8.0) / 0.69


def crown_mat(name="MAT_P4c_S9_Crown", density=None):
    """Phase 4c: clear drink for the touchdown crown sheet and its beads - the same drink as the sea (IOR 1.34,
    near-mirror skin) with an amber absorption scaled to mm thicknesses (a 1-2 mm wall / bead is pale amber and
    see-through, the curled rim and finger tips where the path runs along the sheet go deeper orange). No
    transparent short-cut and no emission: every tint comes from the light refracted through it."""
    m, b = lib._principled(name)
    nt = m.node_tree
    b.inputs["Base Color"].default_value = (1.0, 0.96, 0.88, 1)
    b.inputs["Roughness"].default_value = 0.01
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.34
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (*CROWN_ABS[0], 1)
    va.inputs["Density"].default_value = CROWN_ABS[1] if density is None else density
    nt.links.new(va.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    # rays trapped by total internal reflection inside the mm-thin wall ran out of bounces (black streaks / dark
    # outlines on the fingers): after one refraction through a wall or one reflection the light passes on, tinted
    lp = nt.nodes.new("ShaderNodeLightPath")
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 1.5
    nt.links.new(lp.outputs["Transmission Depth"], gt.inputs[0])
    gg = nt.nodes.new("ShaderNodeMath"); gg.operation = "GREATER_THAN"; gg.inputs[1].default_value = 0.5
    nt.links.new(lp.outputs["Glossy Depth"], gg.inputs[0])
    gx = nt.nodes.new("ShaderNodeMath"); gx.operation = "MAXIMUM"
    nt.links.new(gt.outputs[0], gx.inputs[0]); nt.links.new(gg.outputs[0], gx.inputs[1])
    gt = gx
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1.0, 0.86, 0.62, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(gt.outputs[0], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def _see_through_mr(N, L, em, src, a, b, out):
    """Phase 4c r2: same as _see_through for the transmission-only light cards (under_glow / back_glow): a window
    1 -> 0 over the same falloff (a .. b) as the emission; Transparent weighted (1 - window), so the refracted rays
    that reach the card where its glow has faded pass through instead of seeing BLACK (the dark olive "worm"
    marbling on the backlit crest, f1000-1040, was the faded edge of the back-glow card seen through the ripples)."""
    wn = N.new("ShaderNodeMapRange"); wn.interpolation_type = "SMOOTHSTEP"; wn.clamp = True
    L(src, wn.inputs["Value"])
    wn.inputs["From Min"].default_value = a; wn.inputs["From Max"].default_value = b
    wn.inputs["To Min"].default_value = 0.0; wn.inputs["To Max"].default_value = 1.0     # = 1 - window
    tr = N.new("ShaderNodeBsdfTransparent")
    cmb = N.new("ShaderNodeCombineXYZ")
    for k in range(3):
        L(wn.outputs["Result"], cmb.inputs[k])
    L(cmb.outputs[0], tr.inputs["Color"])
    ad = N.new("ShaderNodeAddShader"); L(em.outputs[0], ad.inputs[0]); L(tr.outputs[0], ad.inputs[1])
    L(ad.outputs[0], out.inputs["Surface"])


def under_glow(c, z, r, strength, col, name="FX_P4b_S9_UnderGlow"):
    """Emitting disc under the drink, visible to transmission rays only (no light-tree entry)."""
    me = bpy.data.meshes.new(name)
    n = 64
    V = [(c[0], c[1], z)] + [(c[0] + r[1] * math.cos(2 * math.pi * i / n), c[1] + r[1] * math.sin(2 * math.pi * i / n), z)
                             for i in range(n)]
    me.from_pydata(V, [], [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)])
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new("MAT_" + name); m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for nd in list(N):
        N.remove(nd)
    out = N.new("ShaderNodeOutputMaterial")
    geo = N.new("ShaderNodeNewGeometry")
    d = N.new("ShaderNodeVectorMath"); d.operation = "DISTANCE"; L(geo.outputs["Position"], d.inputs[0])
    d.inputs[1].default_value = (c[0], c[1], z)
    mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.clamp = True
    L(d.outputs["Value"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = r[0]; mr.inputs["From Max"].default_value = r[1]
    mr.inputs["To Min"].default_value = strength; mr.inputs["To Max"].default_value = 0.0
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1)
    L(mr.outputs["Result"], em.inputs["Strength"])
    if SEE_THROUGH_CARDS:
        _see_through_mr(N, L, em, d.outputs["Value"], r[0], r[1], out)
    else:
        L(em.outputs[0], out.inputs["Surface"])
    me.materials.append(m)
    for attr in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_volume_scatter", "visible_shadow"):
        setattr(o, attr, False)
    o.visible_transmission = True
    return o


def back_glow(c, size, strength, col, name="FX_P4b_S9_BackGlow", core=0.25, keys=None):
    """Round 2: the amber back light of a liquid shot, behind the crest at lip height. A soft-edged emitting card
    (elliptical smoothstep falloff, no hard edge) facing the camera side (-Y), seen by transmission rays only (no
    light-tree entry): the thin crest / lip / sheets in front of it glow backlit amber, the thick body absorbs it."""
    hw, hh = size[0] / 2, size[1] / 2
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, hh), (-hw, 0, hh)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = Vector(c)
    m = bpy.data.materials.new("MAT_" + name); m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for nd in list(N):
        N.remove(nd)
    out = N.new("ShaderNodeOutputMaterial")
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0 / hw, 1.0, 1.0 / hh)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    sp = N.new("ShaderNodeSeparateXYZ"); L(mp.outputs[0], sp.inputs[0])
    cb = N.new("ShaderNodeCombineXYZ"); L(sp.outputs[0], cb.inputs[0]); L(sp.outputs[2], cb.inputs[1])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(cb.outputs[0], ln.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.clamp = True
    L(ln.outputs["Value"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = core; mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = strength; mr.inputs["To Max"].default_value = 0.0
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1)
    L(mr.outputs["Result"], em.inputs["Strength"])
    if SEE_THROUGH_CARDS:
        _see_through_mr(N, L, em, ln.outputs["Value"], core, 1.0, out)
    else:
        L(em.outputs[0], out.inputs["Surface"])
    if keys:
        # r2: faded in and out as a whole (0 = fully transparent, not a dark card): (frame, 0..1) keys
        src = out.inputs["Surface"].links[0].from_socket
        mx = N.new("ShaderNodeMixShader"); tr0 = N.new("ShaderNodeBsdfTransparent")
        L(tr0.outputs[0], mx.inputs[1]); L(src, mx.inputs[2]); L(mx.outputs[0], out.inputs["Surface"])
        for f_, v_ in keys:
            mx.inputs["Fac"].default_value = v_; mx.inputs["Fac"].keyframe_insert("default_value", frame=f_)
    me.materials.append(m)
    for attr in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_volume_scatter", "visible_shadow"):
        setattr(o, attr, False)
    o.visible_transmission = True
    return o


# ------------------------------------------------------------------ build
def build(ctx):
    s, e, _ = lib.SHOT_TABLE[9]             # 990, 1200
    sc = ctx.sc
    ctx.floor.hide_render = True            # the orange sea replaces the studio table
    s04.cold_can(ctx, density=0.35)          # same sweating can (mostly washed off by the surf)
    s04.open_can(ctx)
    # light look: widen the warm-taupe sky glow and lift its dark edge (sea reflections look there)
    s01.world_glow(center=(0.5, 0.62), spread=1.5)
    s08.warm_edge()
    can = ctx.can
    sc.render.motion_blur_position = "START"

    wave = Wave(s, e)

    # ---------------------------------------------------------- can: surf -> launch -> slow-mo hop -> lands, floats
    # phase 4b (critic: "f1050 the can is tiny and smeared", "f1150 the can floats over a blurred orange bed"):
    # the launch hop is a real slow-mo ballistic arc (gravity ~0.45x real g through the 0.42x speed ramp, not the
    # old 10x-floaty arc to 1.1 m), the can comes down on the settled sea in front of the collapsed wave at
    # LAND_F, plunges, bobs and floats IN the drink (base ~4 cm under: meniscus, ripple rings, reflection).
    # speed ramp after launch: the can accelerates through the lip over ~4 frames (phase 4b: the old instant
    # full-speed start smeared it on the launch frame), full speed for the burst, easing into ~0.42x slow-mo
    TAU_DT = 0.05
    tau_tab = [0.0]
    for i in range(int(200 / TAU_DT)):
        t_ = (i + 0.5) * TAU_DT
        rate = (0.42 + 0.58 * math.exp(-t_ / 22.0)) * (0.30 + 0.70 * smooth(0.0, 4.0, t_))
        tau_tab.append(tau_tab[-1] + rate * TAU_DT)

    def tau(f):
        t = f - LAUNCH_F
        if t <= 0:
            return t
        i = min(int(t / TAU_DT), len(tau_tab) - 2)
        u = t / TAU_DT - i
        return tau_tab[i] * (1 - u) + tau_tab[i + 1] * u

    def surf_xz(f):
        """The can rides along the face toward camera-right, climbing toward the lip."""
        u = (f - s) / (LAUNCH_F - s)
        x = -0.78 + 0.70 * (0.6 * u + 0.4 * u * u)
        z = 0.13 + 0.10 * smooth(0, 0.8, u) + 0.28 * smooth(0.78, 1.0, u)   # low in the barrel, then up through the lip
        return x, z

    H2 = lib.CAN_H / 2
    xL, zL = surf_xz(LAUNCH_F)
    qL = wave.face_q(LAUNCH_F, xL, zL)
    P_L = Vector((xL, wave.shift(LAUNCH_F) - qL - 0.034, zL))
    T_LD = tau(LAND_F)
    z_td = wave.surf_z(LAND_F, *LAND_XY) + H2 - 0.004                 # centre height when the base touches
    D_ = z_td - P_L.z
    s_ = (math.sqrt(2 * HOP) + math.sqrt(2 * HOP - 2 * D_)) / T_LD      # sqrt(g): apex HOP above the launch
    G = -s_ * s_
    V_L = Vector(((LAND_XY[0] - P_L.x) / T_LD, (LAND_XY[1] - P_L.y) / T_LD, math.sqrt(2 * HOP * -G)))
    dtau_ld = tau(LAND_F + 0.5) - tau(LAND_F - 0.5)
    V_TD = Vector((V_L.x, V_L.y, V_L.z + G * T_LD)) * dtau_ld          # touchdown velocity, m / frame
    Z_FLOAT = H2 - SUBMERGE
    B0 = z_td - (wave.surf_z(LAND_F, *LAND_XY) + Z_FLOAT)
    W_B, TD_B = 2 * math.pi / BOB_P, BOB_TAU
    # ---- Phase 6 physics: ONE clock for the can and its spray.
    # The spray was keyed in real frames with g = 0.00020 m/f^2 (a ~7x slow-motion camera) while the can hops on
    # the speed-ramp clock tau (g = G per tau^2, ramp 0.30 -> 0.9 -> 0.45): after the launch the drops hung in the
    # air while the can fell 2-5x faster. The spray now runs on the spray clock C(f): before the launch C advances
    # R0 = sqrt(0.00020 / -G) per frame (= 0.29, so every drop before the launch moves EXACTLY as before), after it
    # C follows tau (which starts at 0.30): the burst speeds up with the can's fast launch and eases into the same
    # slow motion. Drops keep their designed paths (v, drag, stretch converted to clock units).
    R0 = math.sqrt(0.00020 / -G)

    def C(f):
        t = f - LAUNCH_F
        return LAUNCH_F + (tau(f) if t > 0 else R0 * t)

    def spos(d, f, drag=0.0):
        """Position of spray drop d at frame f on the spray clock (d in the designed real-frame units)."""
        dtc = C(f) - C(d["t0"])
        dc = drag / R0
        k = (1 - math.exp(-dc * dtc)) / dc if dc > 0 else dtc
        return Vector(d["p"]) + Vector(d["v"]) * (k / R0) + Vector((0, 0, 0.5 * G * dtc * dtc))

    def to_clock(dl):
        """Copies of the drops in spray-clock units for the geometry nodes (t0, life, v)."""
        out = []
        for d in dl:
            c = dict(d)
            t0 = d["t0"]
            c["t0"] = C(t0)
            c["life"] = C(t0 + d.get("life", 999.0)) - C(t0)
            c["v"] = tuple(x / R0 for x in d["v"])
            out.append(c)
        return out

    def clock_nodes(obj):
        """Swap the drops' scene-frame input for the spray clock C(f), keyed every frame."""
        md = next(m_ for m_ in obj.modifiers if m_.type == "NODES")
        ng = md.node_group
        tm = next(n_ for n_ in ng.nodes if n_.bl_idname == "GeometryNodeInputSceneTime")
        val = ng.nodes.new("ShaderNodeValue"); val.name = val.label = "SprayClock"
        for lk in list(tm.outputs["Frame"].links):
            ng.links.new(val.outputs[0], lk.to_socket)
        for f_ in range(s - 2, e + 3):
            val.outputs[0].default_value = C(f_)
            val.outputs[0].keyframe_insert("default_value", frame=f_)
        for fc in lib._fcurves(ng.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    print("S9 hop: g %.5f /tau^2, launch v %s, touchdown v %s m/f" % (-G, tuple(round(v, 4) for v in V_L),
                                                                   tuple(round(v, 4) for v in V_TD)))

    def float_xy(f):
        t = max(f - LAND_F, 0.0)
        sl = SLIDE_K * (1 - math.exp(-t / SLIDE_K))
        return (LAND_XY[0] + V_TD.x * sl, LAND_XY[1] + V_TD.y * sl - DRIFT * t)

    def bob(t):
        if PLUNGE is None:
            return math.exp(-t / TD_B) * (B0 * math.cos(W_B * t) + ((V_TD.z + B0 / TD_B) / W_B) * math.sin(W_B * t))
        # r2 (critic: "f1116-1123 the can is vertically smeared, the logo unreadable"): the underdamped bob kept the can
        # plunging at 1.7 cm / frame two frames after contact (and 8 cm deep). The drink's drag + buoyancy stop it
        # within ~2 frames (critically damped onto the float line, same touchdown position and velocity), then a
        # small slow bob keeps it alive (~0.7 cm / frame at f1120 -> ~3 px of shutter blur instead of ~9)
        tp_, ab_ = PLUNGE
        v0_ = V_TD.z - ab_ * W_B
        return (B0 + (v0_ + B0 / tp_) * t) * math.exp(-t / tp_) + ab_ * math.exp(-t / 40.0) * math.sin(W_B * t)

    def face_off(f):
        """Can axis offset in front of the undisturbed face: 28 mm while surfing, easing to 34 mm at the launch."""
        return 0.028 + 0.006 * smooth(LAUNCH_F - 10, LAUNCH_F, f)

    zs_cache = {}

    def float_z(f):
        k_ = round(f * 4) / 4
        if k_ not in zs_cache:
            x_, y_ = float_xy(k_)
            zs_cache[k_] = wave.surf_z(k_, x_, y_)
        return zs_cache[k_]

    def surf_lift(f):
        """Phase 4d: (extra height, extra offset out of the face) while surfing, 0 from SURF_LIFT[3] on."""
        w_ = 1.0 - smooth(SURF_LIFT[2], SURF_LIFT[3], f)
        return SURF_LIFT[0] * w_, SURF_LIFT[1] * w_

    def ride(f):
        """Riding IN the face (base + collar in the liquid); phase 4e: only up to CLIMB_EXIT[0] (above the barrel roof
        face_q jumps to the outer lip surface) - kept as the phase 4d reference path."""
        x, z = surf_xz(f)
        dz_, dq_ = surf_lift(f)
        z += dz_
        q = wave.face_q(f, x, z) + face_off(f) + dq_
        return Vector((x, wave.shift(f) - q, z))

    # phase 4e: exit route f CLIMB_EXIT[0] -> LAUNCH_F in the wave frame (x, q, z), C1 at both ends
    def to_wq(p, f):
        return Vector((p.x, wave.shift(f) - p.y, p.z))

    FX0, EXW = CLIMB_EXIT
    ex_a = to_wq(ride(FX0), FX0)
    ex_va = (to_wq(ride(FX0 + 0.01), FX0 + 0.01) - to_wq(ride(FX0 - 0.01), FX0 - 0.01)) / 0.02
    V_L0 = V_L * (tau(LAUNCH_F + 1e-3) / 1e-3)                            # m / frame leaving the lip
    ex_e = to_wq(P_L, LAUNCH_F)
    ex_ve = Vector((V_L0.x, -VW - V_L0.y, V_L0.z))
    EX_X = _hermite([(FX0, Vector((ex_a.x, 0, 0)), Vector((ex_va.x, 0, 0))),
                     (LAUNCH_F, Vector((ex_e.x, 0, 0)), Vector((ex_ve.x, 0, 0)))])
    EX_QZ = _hermite([(FX0, Vector((0, ex_a.y, ex_a.z)), Vector((0, ex_va.y, ex_va.z)))]
                     + [(f_, Vector((0, q_, z_)), None) for f_, q_, z_ in EXW]
                     + [(LAUNCH_F, Vector((0, ex_e.y, ex_e.z)), Vector((0, ex_ve.y, ex_ve.z)))])

    def can_center(f):
        if f <= LAUNCH_F:
            if f < FX0:
                return ride(f)
            w_ = EX_QZ(f)
            return Vector((EX_X(f).x, wave.shift(f) - w_.y, w_.z))
        if f <= LAND_F:
            t = tau(f)
            return P_L + V_L * t + Vector((0, 0, 0.5 * G * t * t))
        x_, y_ = float_xy(f)
        return Vector((x_, y_, float_z(f) + Z_FLOAT + bob(f - LAND_F)))

    # ---------------------------------------------------------- camera path (24 mm)
    # phase 4b: the camera rides with the can at ~0.40 m (was ~0.7 m: the can filled 20 % of the frame height,
    # now ~35 %), ahead of it on its line and a little below the lip, then climbs with the burst, follows the
    # hop down and settles low over the drink, ~0.43 m from the floating can (lens 24 mm kept)
    # round 2 (critic: "f1046 the can is a vertical smear, its top cut off"): while surfing the camera IS the can's
    # position + a smoothly keyed offset (it used to interpolate absolute positions keyed at 990/1020/1042/1050, so
    # the can's climb through the lip f1037-1050 ran away from the camera); world keys only after the launch
    def surf_off(f):
        ks = CAM_SURF
        if f <= ks[0][0]:
            return Vector(ks[0][1])
        for (fa, oa), (fb, ob) in zip(ks[:-1], ks[1:]):
            if f <= fb:
                u = smooth(fa, fb, f)
                return Vector(oa) * (1 - u) + Vector(ob) * u
        return Vector(ks[-1][1])

    # phase 4e: the f1044 key (it only shapes the post-launch spline's tangent) stays the phase 4d one
    CAM_KEYS = [(LAUNCH_F - 6, ride(LAUNCH_F - 6) + surf_off(LAUNCH_F - 6)),
                (LAUNCH_F, can_center(LAUNCH_F) + surf_off(LAUNCH_F))]
    CAM_KEYS += [(f_, Vector(p_)) for f_, p_ in CAM_POST]

    # phase 4e: velocity mismatch at the launch (riding: can + offset; after: the spline's tangent), taken out linearly
    # over the last 6 riding frames -> the camera path is C1 through the launch (it had a kink there)
    CAM_DV = 0.5 * (CAM_KEYS[2][1] - CAM_KEYS[0][1]) / (CAM_KEYS[2][0] - CAM_KEYS[1][0]) - V_L0

    def cam_path(f, ref=False):
        ks = CAM_KEYS
        if f <= LAUNCH_F:
            if ref:                                                     # phase 4d reference (claim-zone RNG tests)
                return ride(f) + surf_off(f)
            return can_center(f) + surf_off(f) + CAM_DV * ((f - LAUNCH_F) * smooth(LAUNCH_F - 6, LAUNCH_F, f))
        for i in range(len(ks) - 1):
            fa, pa = ks[i]; fb, pb = ks[i + 1]
            if f <= fb:
                u = (f - fa) / (fb - fa)
                p0 = ks[max(i - 1, 0)][1]; p3 = ks[min(i + 2, len(ks) - 1)][1]
                u2, u3 = u * u, u * u * u
                return 0.5 * ((2 * pa) + (-p0 + pb) * u + (2 * p0 - 5 * pa + 4 * pb - p3) * u2
                              + (-p0 + 3 * pa - 3 * pb + p3) * u3)
        return ks[-1][1].copy()

    def cam_az(f):
        d = cam_path(f) - can_center(f)
        return math.atan2(d.x, -d.y)

    def can_rot_m(f):
        az = cam_az(f)
        if f <= LAUNCH_F:
            u = (f - s) / (LAUNCH_F - s)
            lean_x = math.radians(LEAN_X + 3 * math.sin((f - s) / 11))   # rides upright, base in the face
            lean_y = math.radians(14 - 4 * u)                            # top toward the travel
            rz = CAN_ROT_Z + az + math.radians(-28)                     # 3/4: logo + lid lip to camera
            R = Matrix.Rotation(rz, 4, "Z")
            T = Matrix.Rotation(lean_y, 4, "Y") @ Matrix.Rotation(lean_x, 4, "X")
            return T @ R
        if f <= LAND_F:
            t = min(1.0, tau(f) / tau(LAND_F - 4))
            lean_x = math.radians(-14) * (1 - smooth(0, 1, t))
            lean_y = math.radians(10) * (1 - smooth(0, 1, t))
            spin = -2 * math.pi * (1 - smooth(0, 0.8, t))                # one turn in the burst, then logo-on
            rz = CAN_ROT_Z + az + math.radians(-28) * (1 - smooth(0, 1, t)) + spin
        else:                                                            # touchdown rock, then the swell's sway
            t = f - LAND_F
            dmp = math.exp(-t / 11.0)
            lean_x = math.radians(8.0 * dmp * math.sin(2 * math.pi * t / 24) + 1.2 * math.sin(t / 15) * (1 - dmp))
            lean_y = math.radians(-5.0 * dmp * math.sin(2 * math.pi * t / 24 + 0.9) + 0.9 * math.sin(t / 19 + 1) * (1 - dmp))
            rz = CAN_ROT_Z + az + math.radians(5.0) * (1 - math.exp(-t / 25.0))
        T = Matrix.Rotation(lean_y, 4, "Y") @ Matrix.Rotation(lean_x, 4, "X")
        return T @ Matrix.Rotation(rz, 4, "Z")

    MID = Vector((0, 0, lib.CAN_H / 2))

    def can_pose(f):
        """(centre, axis, travel direction) for the wave's contact deformation / wake."""
        c = can_center(f)
        a = can_rot_m(f).to_3x3() @ Vector((0, 0, 1))
        v = can_center(f + 0.5) - can_center(f - 0.5)
        return c, a.normalized(), (v.normalized() if v.length > 1e-7 else Vector((1, 0, 0)))

    wave.can_pose = can_pose
    wave.land_f = LAND_F
    # ---------------------------------------------------------- camera: 24 mm
    # f/5.6 (was f/4): at 0.4 m a 24 mm f/4 holds ~7 cm of depth; the bed around the floating can stays readable
    cam, aim = lib.camera_rig(ctx, lens=24.0, fstop=CAM_FSTOP)
    cam.data.clip_start = 0.01

    # aim smoothing: lagged follow of the can (operator), whip-in from above at the head
    def aim_table(cc):
        """Phase 4e: the lagged aim follow as a function of the can path (cc), so the phase 4d reference table can be
        built as well (claim-zone RNG tests)."""
        AIM = {}
        a1 = a2 = cc(s)
        f2 = s * 2
        while f2 <= e * 2 + 2:
            f = f2 / 2
            tgt = cc(f) + Vector((0, 0, 0.02 if f < LAUNCH_F else 0.0))
            if f < LAUNCH_F:          # frame the wave too: look a bit above / behind the can (the curl)
                # round 2: lead the follow by its own lag (~3.5 frames for the 2-pole filter) through the climb to the
                # lip (f1036-1050: ~3 cm / frame up), so the can stays centred instead of leaving at the frame top
                ld = AIM_LEAD * smooth(1030, 1040, f)
                tgt = cc(f + ld) + Vector((0, 0, 0.02))
                tgt = tgt + Vector((-0.05, 0.03, 0.06)) * (1 - smooth(1025, LAUNCH_F, f))
            else:                     # flight: look ahead on the hop (the lagged follow left the can at the frame top
                # on the launch); settled: the can in the lower middle, the sea and the set above it
                tgt = cc(f + 3.0 * (1 - smooth(LAND_F - 12, LAND_F, f)))
                # phase 4c (f1120 was smeared frame-wide: the aim followed the plunge and bob, a fast tilt under the
                # 180-degree shutter): the operator settles on the float line before the touchdown, the can drops into
                # the frame and bobs in it
                w_ = smooth(LAND_F - AIM_SETTLE[0], LAND_F - AIM_SETTLE[1], f)
                if w_ > 0:
                    x_, y_ = float_xy(f)
                    tgt = tgt * (1 - w_) + Vector((x_, y_, float_z(f) + Z_FLOAT)) * w_
                tgt = tgt + Vector((0, 0, AIM_UP)) * smooth(LAND_F - 10, LAND_F + 20, f)
            a1 = a1 + (tgt - a1) * 0.22
            a2 = a2 + (a1 - a2) * 0.22
            AIM[f2] = a2.copy()
            f2 += 1
        return AIM

    AIM = aim_table(can_center)
    AIM_REF = aim_table(lambda f: ride(f) if f <= LAUNCH_F else can_center(f))

    def shake(f, amp, seed):
        return Vector((math.sin(f * 1.9 + seed) + 0.5 * math.sin(f * 4.3 + 2 * seed),
                       math.sin(f * 2.3 + 1.7 * seed) + 0.5 * math.sin(f * 3.7 + seed),
                       math.sin(f * 1.6 + 2.3 * seed) + 0.5 * math.sin(f * 5.1 + 0.3 * seed))) * (amp / 1.5)

    def cam_loc(f, ref=False):
        c = cam_path(f, ref)
        t = f - LAUNCH_F
        if 0 <= t < 5:                                            # short burst kick (smooth, no per-sample jitter
            c = c + shake(f, 0.0025, 1.0) * math.sin(math.pi * t / 5)   #  -> no smear under motion blur)
        if 1056 <= f < 1125:                                      # buffeting in the spray
            c = c + shake(f, 0.0010, 3.0) * smooth(1056, 1062, f) * (1 - smooth(1100, 1110, f))
        return c

    def aim_loc(f, ref=False):
        a = (AIM_REF if ref else AIM)[round(max(f, s) * 2)].copy()
        if f < s + 5:                                             # whip-in from above (continues shot 8's tilt)
            a += Vector((0, 0, 0.9 * math.exp(-(f - s) / 1.1)))
        return a

    bake(cam, "location", cam_loc, s, e)
    bake(aim, "location", aim_loc, s, e)
    foc = bpy.data.objects.new("CAM_S9_Focus", None); sc.collection.objects.link(foc)
    bake(foc, "location", lambda f: can_center(f), s, e)
    cam.data.dof.focus_object = foc

    # ---------------------------------------------------------- screen-space claim zone (BREAK THROUGH)
    sw = cam.data.sensor_width; tan_h = 0.5 * sw / cam.data.lens; tan_v = tan_h * 9.0 / 16.0

    def to_screen(p, f, ref=False):
        """Window coords (x right, y up, 0..1) of world point p at frame f, analytic (track-to rig)."""
        c = cam_loc(f, ref); fw = (aim_loc(f, ref) - c).normalized()
        rt = fw.cross(Vector((0, 0, 1))).normalized(); up = rt.cross(fw)
        d = Vector(p) - c; zf = d.dot(fw)
        if zf <= 1e-4:
            return None
        return 0.5 + 0.5 * d.dot(rt) / (zf * tan_h), 0.5 + 0.5 * d.dot(up) / (zf * tan_v)

    can_scr = {}

    def crosses_calm(d, drag=0.0, box=(0.0, 0.57, 0.47, 1.0), frames=(1006, 1122), near_can=0.0, ref=False):
        """True if drop d enters the claim box. near_can > 0: a drop still within that screen radius
        (width units, aspect-corrected) of the can does not count - the can itself flies through the
        box's right edge at the launch, so the burst may hug it but must not spread into the box."""
        p0, v0, t0 = Vector(d["p"]), Vector(d["v"]), d["t0"]
        f = max(t0, frames[0])
        while f <= min(t0 + d.get("life", 999), frames[1]):
            dt = f - t0
            k = (1 - math.exp(-drag * dt)) / drag if drag > 0 else dt
            p = spos(d, t0 + dt, drag)
            sxy = to_screen(p, f, ref)
            if sxy and box[0] <= sxy[0] <= box[1] and box[2] <= sxy[1] <= box[3]:
                if near_can <= 0:
                    return True
                if (f, ref) not in can_scr:
                    can_scr[(f, ref)] = to_screen(ride(f) if ref and f <= LAUNCH_F else can_center(f), f, ref)
                cs = can_scr[(f, ref)]
                if cs is None or math.hypot(sxy[0] - cs[0], (sxy[1] - cs[1]) * 9.0 / 16.0) > near_can:
                    return True
            f += 2.0
        return False

    def calm_mask(f, X, Yw, Z):
        """Soft 0..1 weight of wave vertices inside the BREAK THROUGH claim box (top-left, x < 0.57,
        y-up > 0.47) while the text is being set up (f1008-1050, eased in/out): the crest foam fades there."""
        tw = smooth(998, 1008, f) * (1.0 - smooth(1050, 1062, f))
        if tw <= 0:
            return None
        c = cam_loc(f); fw = (aim_loc(f) - c).normalized()
        rt = fw.cross(Vector((0, 0, 1))).normalized(); up = rt.cross(fw)
        dx, dy, dz = X - c.x, Yw - c.y, Z - c.z
        zf = np.maximum(dx * fw.x + dy * fw.y + dz * fw.z, 1e-4)
        sx = 0.5 + 0.5 * (dx * rt.x + dy * rt.y + dz * rt.z) / (zf * tan_h)
        sy = 0.5 + 0.5 * (dx * up.x + dy * up.y + dz * up.z) / (zf * tan_v)
        return tw * _ss(0.63, 0.55, sx) * _ss(0.41, 0.49, sy)

    wave.calm_mask = calm_mask

    def focus_mask(f, X, Yw, Z):
        """Round 2: crest / lip / streak foam fades with its circle of confusion (|1 - focus / depth|): the foam
        far beyond the riding can was rendered as large white smoke clouds; whitewater on the collapse is kept."""
        if f > LAUNCH_F + 40:
            return None
        c = cam_loc(f); fw = (aim_loc(f) - c).normalized()
        fd = max((can_center(f) - c).dot(fw), 0.05)
        zf = np.maximum((X - c.x) * fw.x + (Yw - c.y) * fw.y + (Z - c.z) * fw.z, 1e-3)
        coc = np.abs(1.0 - fd / zf)
        return 1.0 - FOCUS_FADE[2] * _ss(FOCUS_FADE[0], FOCUS_FADE[1], coc)

    wave.focus_mask = focus_mask

    # shape keys: every frame while the can carves the face and tears the lip (contact features move
    # ~12 mm / frame), every 2nd frame once the can has left (the wake / hole only fade, slowly)
    frames = list(range(s - 1, LAUNCH_F + 15)) + list(range(LAUNCH_F + 16, e + 2, 2))
    juice = mat_wave()
    wo = s08.animated_mesh("FX_S9_Wave", wave.faces(), frames, wave.verts, juice)
    wo.visible_shadow = False
    wo.data.update()
    nrm = wo.data.polygons[0].normal                    # first quad: top of the far back sea
    if nrm.z < 0:
        wo.data.flip_normals()
    LS.carry_point_data(wo, "FX_S9_WaveData", frames, lambda f: wave.data[f], attr="fx")
    wave.data.clear()
    # report how deep the can's top / base sit in the face while surfing (q > 0 = outside, metres)
    for f in (995, 1015, 1035, 1049):
        R = can_rot_m(f).to_3x3(); c = can_center(f)
        out = []
        for zz in (-0.06, 0.0, 0.06):
            pnt = c + R @ Vector((0, 0, zz))
            x_ = pnt.x; q_ = wave.shift(f) - pnt.y
            out.append(round(q_ - wave.face_q(f, x_, pnt.z) - lib.CAN_R, 3))
        print("S9 surf depth f%d base/mid/top gap:" % f, out)

    def can_loc(f):
        R = can_rot_m(f)
        return can_center(f) - (R.to_3x3() @ MID)

    bake(can, "location", can_loc, s, e)
    prev = [None]

    def can_eul(f):
        eu = can_rot_m(f).to_euler("XYZ", prev[0]) if prev[0] is not None else can_rot_m(f).to_euler("XYZ")
        prev[0] = eu
        return eu

    bake(can, "rotation_euler", can_eul, s, e)
    lib.lights_follow(ctx)
    # the studio rig keeps its look relative to the camera (it was built for a camera at -Y)
    bake(ctx.rig, "rotation_euler", lambda f: (0.0, 0.0, cam_az(f)), s, e)
    # phase 4 item 23: the studio rig (can only, turns with the camera) gets the shots 6-8 layout: large softbox
    # key upper-left, peach rims behind, one long strip camera-right (shots.s06.p4_rig)
    s06.p4_rig(ctx, key_gain=P4_S9["key"], rim_gain=P4_S9["rim"], strip_gain=P4_S9["strip"])
    card = bpy.data.objects.get("SET_Card_Overhead")
    if card:
        card.hide_render = True              # its reflection would sit in the open sea
    print("S9 launch point", tuple(round(v, 3) for v in P_L), "end", tuple(round(v, 3) for v in can_center(e)))

    # ---------------------------------------------------------- wet water line on the can (contact)
    # a thin drink film over the can's lower third while it surfs: high on the face side and the leading
    # side (the liquid climbs the wall there), low and broken on the camera side, a lacy foam line on top;
    # it drains off in the first frames of the launch
    NA, VR = 72, [0.0, 0.30, 0.55, 0.72, 0.84, 0.92, 0.97, 1.0]
    RF = lib.CAN_R + 0.0007
    film_ph = [random.Random(31).uniform(0, 6.28) for _ in range(4)]

    def film_verts(f):
        c, a, vd = can_pose(f)
        ef = Vector((0, 1, 0)) - a * a.y; ef.normalize()                   # toward the face (+y)
        eb = a.cross(ef)
        el = vd - a * vd.dot(a); el = el.normalized() if el.length > 1e-6 else Vector((1, 0, 0))
        base = c - a * (lib.CAN_H / 2)
        drain = 1.0 - smooth(LAUNCH_F, LAUNCH_F + 6, f)
        V = []
        for v in VR:
            for i in range(NA):
                phi = 2 * math.pi * i / NA
                dr = ef * math.cos(phi) + eb * math.sin(phi)
                face_side = 0.5 + 0.5 * math.cos(phi)
                hw = (0.016 + 0.032 * face_side ** 1.5 + 0.012 * max(0.0, dr.dot(el)) ** 2
                      + 0.0035 * math.sin(5 * phi + 0.55 * f + film_ph[0]) + 0.0025 * math.sin(11 * phi - 0.9 * f + film_ph[1])
                      + 0.0015 * math.sin(23 * phi + 1.3 * f + film_ph[2]))
                hw = max(hw * FILM_SURF[0], 0.006) * drain            # phase 4d: x 0.55 (the can rides higher)
                z0 = 0.004 * drain
                rf = RF + 0.0035 * (1.0 - v) ** 2 * drain               # the liquid is thicker at the base
                V.append(tuple(base + a * (z0 + v * max(hw - z0, 0.0)) + dr * rf))
        return np.array(V)

    FF = []
    for j in range(len(VR) - 1):
        for i in range(NA):
            i2 = (i + 1) % NA
            FF.append((j * NA + i, j * NA + i2, (j + 1) * NA + i2, (j + 1) * NA + i))
    film = s08.animated_mesh("FX_S9_CanFilm", FF, list(range(s - 1, LAUNCH_F + 8)), film_verts,
                             LS.mat_film("MAT_S9_CanFilm", frames=(s, LAUNCH_F + 10), glow=0.4))
    # phase 4d: shot-local scale on the film's lace foam (the Mix with the foam Diffuse): x FILM_SURF[1]
    fnt = film.active_material.node_tree
    n_ff = 0
    for nd in list(fnt.nodes):
        if (nd.bl_idname == "ShaderNodeMixShader" and nd.inputs[0].is_linked and nd.inputs[2].is_linked
                and nd.inputs[2].links[0].from_node.bl_idname == "ShaderNodeBsdfDiffuse"):
            mf = fnt.nodes.new("ShaderNodeMath"); mf.operation = "MULTIPLY"; mf.inputs[1].default_value = FILM_SURF[1]
            fnt.links.new(nd.inputs[0].links[0].from_socket, mf.inputs[0]); fnt.links.new(mf.outputs[0], nd.inputs[0])
            n_ff += 1
    print("S9 film foam scaled x%.2f on %d mix node(s)" % (FILM_SURF[1], n_ff))
    fu = []
    for v in VR:
        for i in range(NA):
            fu.append((2 * math.pi * i / NA * lib.CAN_R, v, v))
    at_ = film.data.attributes.new("fu", "FLOAT_VECTOR", "POINT")
    at_.data.foreach_set("vector", np.asarray(fu, np.float32).ravel())
    film.visible_shadow = False
    lib.show_between(film, s - 5, LAUNCH_F + 7)

    # ---------------------------------------------------------- spray
    rnd = random.Random(99)
    # clear, lightly tinted drink drops (water-drop optics + amber volume absorption): colour from the path
    # length (1-3 mm drops pale gold and see-through, cm-size fragments / the tail saturated orange)
    # round 2: density 40 -> DROP_DENSITY (small drops clear gold with a specular dot, not orange lentils)
    jdrop = LS.mat_drop("MAT_S9_Drops", density=DROP_DENSITY, emit_strength=0.04, tint=(1.0, 0.94, 0.82))
    for nd in jdrop.node_tree.nodes:             # shot-local instance: the straight-through pass after the first
        if nd.bl_idname == "ShaderNodeBsdfTransparent":       # interface is a pale gold wash (was 1.0, 0.80, 0.52:
            nd.inputs["Color"].default_value = (1.0, 0.90, 0.70, 1)   # brown chips against the taupe set)
    if CLEAR_SPRAY:
        # phase 4c: the spray / fragments / tail beads use the crown's clear drink (full refraction, amber absorption
        # scaled to mm, no glow): against the taupe set they were opaque gold flecks (confetti cue)
        jdrop = crown_mat("MAT_P4c_S9_Drops", density=SPRAY_ABS)
    drops = []

    def keep(d, near_can=0.0):
        # phase 4e: on the phase 4d reference path -> the same random draws are kept (RNG stream unchanged)
        return not crosses_calm(d, near_can=near_can, ref=True)

    # (1) launch burst: from the lip around the exit point, up + toward the camera; drops that would cross
    # the BREAK THROUGH claim box are re-drawn (the burst opens toward screen-right / down instead)
    n_ok, tries = 0, 0
    while n_ok < 480 and tries < 6000:
        tries += 1
        a = rnd.uniform(0, 2 * math.pi); r = abs(rnd.gauss(0, 0.05))
        p = P_L + Vector((r * math.cos(a), -0.02, 0.02 + r * math.sin(a) * 0.6))
        # phase 4b: thrown up / sideways / back off the lip (was mostly toward the camera, across the logo)
        d = Vector((rnd.gauss(0.30, 0.55), rnd.gauss(0.05, 0.35), abs(rnd.gauss(1.0, 0.35)))).normalized()
        spd = rnd.uniform(0.005, 0.034) * (0.6 + 0.4 * rnd.random())
        dr = dict(p=tuple(p), v=tuple(d * spd), t0=LAUNCH_F + rnd.uniform(-0.5, 3.0), life=65,   # 4b: gone by the settle
                  r=rnd.uniform(0.0006, 0.0030) ** 1.0 * (1.0 if rnd.random() < 0.8 else 2.4))
        if keep(dr, near_can=0.12):
            drops.append(dr); n_ok += 1
    print("S9 launch burst kept %d of %d" % (n_ok, tries))
    # (1b) surf spray: a fan thrown off behind the can while it rides the face
    for i in range(170):
        f0 = rnd.uniform(s - 4, LAUNCH_F)
        c = can_center(f0)
        v = Vector((-rnd.uniform(0.002, 0.007), -rnd.uniform(0.0, 0.004), rnd.uniform(0.003, 0.010)))
        drops.append(dict(p=tuple(c + Vector((-0.015, -0.02, -0.03))), v=tuple(v), t0=f0, life=45,
                          r=rnd.uniform(0.0007, 0.0028)))
    # (2) spindrift off the lip along the crest (continuous)
    for i in range(380):
        f0 = rnd.uniform(1020, 1110)                       # phase 4b: none drifting through the settled frames
        lips = wave.lip_points(f0)
        lips = [p for p in lips if abs(p[0]) < 1.6]
        if not lips:
            continue
        x, y, z = lips[rnd.randrange(len(lips))]
        v = Vector((rnd.gauss(0, 0.001), -rnd.uniform(0.002, 0.007), rnd.uniform(0.002, 0.009)))
        drops.append(dict(p=(x, y, z), v=tuple(v), t0=f0, life=70, r=rnd.uniform(0.0008, 0.004), calm=True))
    # (3) big foreground drops that the camera flies through (placed along the camera path; re-drawn if
    # they would cross the claim box)
    n_ok, tries = 0, 0
    while n_ok < 70 and tries < 2000:
        tries += 1
        f0 = rnd.uniform(1052, 1092)                       # phase 4b: gone before the touchdown
        c_ = cam_path(f0 + 4) + Vector((rnd.gauss(-0.05, 0.08), rnd.uniform(0.06, 0.30), rnd.gauss(0.05, 0.08)))
        dr = dict(p=tuple(c_), v=(rnd.gauss(0, 0.001), rnd.gauss(-0.002, 0.001), rnd.uniform(-0.001, 0.003)),
                  t0=f0, life=30, r=rnd.uniform(0.0015, 0.004))
        if keep(dr):
            drops.append(dr); n_ok += 1
    print("S9 foreground drops kept %d of %d" % (n_ok, tries))


    # liquid tail torn off behind the can at the launch (tapered tube along the recent path)
    # round 2 (critic: "one flat opaque olive leaf", f1060-1070): the rings used tdir.orthogonal(), whose axis
    # flips as the path turns -> twisted, flattened quads; now parallel-transported frames (round, 16 sides), a
    # thinner rope (9 mm root) that necks into beads, a clear amber drink (density 34 -> 10), gone at +20 where it
    # breaks into droplets (TAIL_BEADS, added to the fine spray)
    TN_R, TN_S = 32, 16

    def tail_spine(f):
        age = f - LAUNCH_F
        L = min(1.0, max(0.0, age / 5.0)) * (1 - smooth(LAUNCH_F + TAIL_END - 6, LAUNCH_F + TAIL_END, f))
        pts = []
        for k in range(TN_R):
            u = k / (TN_R - 1)
            ff = f - u * 8.0 * max(L, 0.02)
            pts.append(can_center(max(ff, LAUNCH_F - 2)) - (can_rot_m(ff).to_3x3() @ MID) * 0.85)
        return pts, L

    def tail_rad(u, f, L):
        neck = 0.5 + 0.5 * math.cos(u * 22.0 - f * 0.6)                     # beads forming along the rope
        brk = smooth(LAUNCH_F + TAIL_END - 10, LAUNCH_F + TAIL_END, f)       # pinches off into the droplets
        r = (0.009 * (1 - u) ** 0.8 + 0.0015) * max(L, 0.001)
        return r * (1.0 - (0.35 + 0.55 * brk) * (1 - neck))

    def tail_verts(f):
        pts, L = tail_spine(f)
        V = []
        a = None
        for k in range(TN_R):
            u = k / (TN_R - 1)
            tdir = pts[min(k + 1, TN_R - 1)] - pts[max(k - 1, 0)]
            tdir = tdir.normalized() if tdir.length > 1e-7 else Vector((0, 0, 1))
            if a is None:
                a = tdir.cross(Vector((0.0, 0.0, 1.0)) if abs(tdir.z) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized()
            else:                                                            # parallel transport: no twist
                a = (a - tdir * a.dot(tdir)); a = a.normalized() if a.length > 1e-7 else tdir.orthogonal().normalized()
            b = tdir.cross(a).normalized()
            rad = tail_rad(u, f, L)
            for j in range(TN_S):
                ang = 2 * math.pi * j / TN_S
                V.append(tuple(pts[k] + (a * math.cos(ang) + b * math.sin(ang)) * rad))
        return np.array(V)

    TF = []
    for k in range(TN_R - 1):
        for j in range(TN_S):
            j2 = (j + 1) % TN_S
            TF.append((k * TN_S + j, k * TN_S + j2, (k + 1) * TN_S + j2, (k + 1) * TN_S + j))
    tail = s08.animated_mesh("FX_S9_Tail", TF, [LAUNCH_F + 0.5 * i for i in range(0, 2 * TAIL_END + 4)], tail_verts,
                             LS.mat_drop("MAT_S9_Tail", density=TAIL_DENSITY, tint=(1.0, 0.92, 0.76), emit_strength=0.02))
    tail.visible_shadow = False
    lib.show_between(tail, LAUNCH_F, LAUNCH_F + TAIL_END)
    # the rope's beads fly on as droplets when it pinches off
    tail_beads = []
    fb_ = LAUNCH_F + TAIL_END - 2.0
    pts_b, L_b = tail_spine(fb_)
    rb = random.Random(77)
    for k in range(1, TN_R - 1, 2):
        u = k / (TN_R - 1)
        vb = (pts_b[max(k - 1, 0)] - pts_b[min(k + 1, TN_R - 1)]) * 0.0
        ff = fb_ - u * 8.0 * max(L_b, 0.02)
        vel = (can_center(ff + 0.5) - can_center(ff - 0.5)) * rb.uniform(0.25, 0.45) + vb
        vel += Vector((rb.gauss(0, 0.0008), rb.gauss(0, 0.0008), rb.gauss(0, 0.0008)))
        rr = max(tail_rad(u, fb_, L_b), 0.0012) * rb.uniform(0.8, 1.1)
        tail_beads.append(dict(p=tuple(pts_b[k]), v=tuple(vel), t0=fb_, life=40, r=rr))

    # ---------------------------------------------------------- fix 18: breakup + surf spray (new RNG stream)
    r2 = random.Random(1809)
    sd, sh = list(tail_beads), []            # small ligament drops, flattened sheet shards (+ the tail's beads)
    n_face = Vector((0.0, -0.8, 0.6)).normalized()
    R = lib.CAN_R
    # (4) surf spray off the can: rooster tail from the trailing contact line, sheet peeling off the bow
    # round 2: the rooster tail was thrown along the face normal, i.e. at the riding camera 0.4 m away: ~1100 drops
    # flew through the near defocus and read as white smoke sheets beside the can (f1040-1054, isolated by hiding
    # the spray). Now ~1/2 the drops, a little bigger, thrown back along the line and UP the face (n_up), so they
    # stay near the focus plane as discrete beads
    n_up = Vector((0.0, -0.30, 0.95)).normalized()
    for i in range(SURF_SPRAY_N):
        f0 = r2.uniform(s - 3, LAUNCH_F - 1)
        c, a, vd = can_pose(f0)
        p = c - vd * (R + 0.002) + a * r2.uniform(-0.030, 0.015) + n_face * r2.uniform(0.016, 0.026)   # off the collar
        v = (-vd * r2.uniform(0.003, 0.009) + n_up * r2.uniform(0.002, 0.006)
             + Vector([r2.gauss(0, 0.0006) for _ in range(3)]))
        sd.append(dict(p=tuple(p), v=tuple(v), t0=f0, life=r2.uniform(12, 24), r=r2.uniform(0.0012, 0.0035)))
    for i in range(230):                     # round 2: shard counts -40 %, rounder (fl 0.4-0.7 read as lentils)
        f0 = r2.uniform(s - 3, LAUNCH_F - 1)
        c, a, vd = can_pose(f0)
        side = r2.choice((-1.0, 1.0))
        p = c + vd * R * 0.6 + n_face * (R * 0.8 + 0.008) + a * r2.uniform(-0.03, 0.01)
        v = (vd * r2.uniform(0.001, 0.004) + n_up * r2.uniform(0.003, 0.007))
        sh.append(dict(p=tuple(p), v=tuple(v), t0=f0, life=r2.uniform(10, 20), r=r2.uniform(0.0018, 0.0042),
                       fl=r2.uniform(*SHARD_FL), roll=r2.uniform(0, math.pi)))
    # (5) crest breakup: the pitching lip tears into sheet fragments + ligaments + droplets
    lip_cache = {}

    def lips_at(fi):
        if fi not in lip_cache:
            lip_cache[fi] = [(p, d) for (p, d) in wave.lip_points(fi, with_dir=True)
                             if abs(p[0]) < 1.4 and fi + float(np.interp(p[0], wave.x, wave.peel)) > 1032]
        return lip_cache[fi]

    # (sizes up: 4-10 mm sheet fragments, 1.2-4 mm ligaments / drops, so they read at 1 m through a 24 mm;
    # most of them while the lip throws in frame, f1036-1072)
    for i in range(2000):
        f0 = r2.uniform(1036, 1072) if r2.random() < 0.6 else r2.uniform(1028, 1135)
        L_ = lips_at(int(f0))
        if not L_:
            continue
        (x, y, z), (tx, ty, tz) = L_[r2.randrange(len(L_))]
        t_ = Vector((tx, ty, tz))
        v = (t_ * r2.uniform(0.004, 0.012) + Vector((r2.gauss(0, 0.0012), -r2.uniform(0.0, 0.004), r2.uniform(0.002, 0.008))))
        big = r2.random() < 0.24
        rr = r2.uniform(0.004, 0.010) if big else r2.uniform(0.0012, 0.004)
        # born just OFF the lip (radius + a few mm along the throw), never inside the liquid body
        p = tuple(Vector((x + r2.gauss(0, 0.004), y, z)) + t_ * (rr + 0.004) + Vector((0, -0.002, 0.003)))
        if big:
            sh.append(dict(p=p, v=tuple(v), t0=f0, life=70, r=rr, fl=r2.uniform(*SHARD_FL), roll=r2.uniform(0, math.pi),
                           crest=True))
        else:
            sd.append(dict(p=p, v=tuple(v), t0=f0, life=80, r=rr, crest=True))
    # (5b) spume off the crest TOP: as the lip throws, the crest ridge tears into ligaments and droplets
    # that fly up / back and fall behind - seen against the sky on the silhouette, where breakup reads
    top_cache = {}

    def crest_tops(fi):
        if fi not in top_cache:
            P = wave.column_profiles(fi)
            out = []
            for i in range(wave.nu):
                x = wave.x[i]
                if not (-1.0 < x < 0.35) or fi + wave.peel[i] < 1036:
                    continue
                j = int(np.argmax(P[i, :, 1]))
                out.append((x, wave.shift(fi) - P[i, j, 0], P[i, j, 1]))
            top_cache[fi] = out
        return top_cache[fi]

    for i in range(1300):
        f0 = r2.uniform(1038, 1078)
        T_ = crest_tops(int(f0))
        if not T_:
            continue
        x, y, z = T_[r2.randrange(len(T_))]
        lig = r2.random() < 0.18
        rr = r2.uniform(0.0025, 0.006) if lig else r2.uniform(0.0010, 0.0035)
        v = Vector((r2.gauss(0.0015, 0.0015), r2.uniform(0.0, 0.005), r2.uniform(0.004, 0.011)))
        p = (x + r2.gauss(0, 0.003), y + r2.gauss(0, 0.004), z + rr + 0.003)
        if lig:
            sh.append(dict(p=p, v=tuple(v), t0=f0, life=60, r=rr, fl=r2.uniform(*SHARD_FL), roll=r2.uniform(0, math.pi),
                           crest=True))
        else:
            sd.append(dict(p=p, v=tuple(v), t0=f0, life=60, r=rr, crest=True))
    # (6) the lip sheet the can rips open at the launch: flattened fragments thrown with the burst
    for i in range(140):
        a_ = r2.uniform(0, 2 * math.pi); rr = abs(r2.gauss(0, 0.035))
        p = P_L + Vector((rr * math.cos(a_), -0.015, 0.01 + rr * math.sin(a_) * 0.6))
        d = Vector((r2.gauss(0.3, 0.5), -abs(r2.gauss(0.35, 0.3)), abs(r2.gauss(0.9, 0.4)))).normalized()
        sh.append(dict(p=tuple(p), v=tuple(d * r2.uniform(0.004, 0.022)), t0=LAUNCH_F + r2.uniform(-1.0, 2.5), life=120,
                       r=r2.uniform(0.003, 0.006), fl=r2.uniform(*SHARD_FL), roll=r2.uniform(0, math.pi)))
    # (7) phase 4b touchdown: a broken crown torn out of the crater rim + droplets (own object: slow-mo gravity
    # of the hop, 0.45x g, not the floaty spray constant), each dies when it falls back to the surface
    crown = []
    c0 = can_center(LAND_F); zs0 = wave.surf_z(LAND_F, *LAND_XY)
    G_CR = G * dtau_ld * dtau_ld                                  # m / frame^2 (negative)
    vh = Vector((V_TD.x, V_TD.y, 0.0))
    # phase 4c (critic: "the touchdown crown reads as brown chips"): the crown is now a thin clear liquid SHEET
    # (FX_S9_CrownSheet, below) whose finger tips pinch off into round clear droplets; the flattened 2.5-5.5 mm
    # "sheet" shards (the chips) are gone, the loose drops are fewer, round and clear (CROWN_MAT)
    crown_fingers = []
    nfg = CROWN_FINGERS
    for k in range(nfg):
        crown_fingers.append((2 * math.pi * (k + r2.uniform(-0.3, 0.3)) / nfg, r2.uniform(0.75, 1.15)))
    for i in range(CROWN_N):
        if i < 2 * nfg:                                           # two beads pinch off each finger tip
            a_, gk = crown_fingers[i % nfg]
            tip = True
        else:
            a_ = r2.uniform(0, 2 * math.pi); gk = 1.0; tip = False
        out = Vector((math.cos(a_), math.sin(a_), 0.0))
        lead = max(0.0, out.dot(vh.normalized())) if vh.length > 1e-6 else 0.0
        if tip:
            tb = LAND_F + 2.5 + (i // nfg) * 1.8 + r2.uniform(0.0, 1.0)
            tt = tb - LAND_F
            rb_ = R + 0.012 + 0.0055 * tt
            hh = crown_h(tt) * (0.55 + 0.50 * gk) * (0.8 + 0.4 * lead)
            p = Vector((c0.x, c0.y, zs0 - 0.006)) + out * (rb_ + 0.45 * hh) + Vector((0, 0, hh + 0.0010))
            vz = r2.uniform(0.0016, 0.0032) * (0.8 + 0.4 * lead)
            v = out * r2.uniform(0.0010, 0.0022) + Vector((0, 0, vz))
            rad = r2.uniform(0.0011, 0.0019)
        else:
            rr = R + r2.uniform(0.010, 0.022)
            vz = r2.uniform(0.0020, 0.0050) * (0.7 + 0.6 * lead)
            v = out * r2.uniform(0.0012, 0.0040) * (0.7 + 0.8 * lead) + Vector((0, 0, vz)) + vh * 0.2
            tb = LAND_F + r2.uniform(0.5, 4.0)
            p = Vector((c0.x, c0.y, zs0 + 0.004)) + out * rr
            rad = r2.uniform(0.0005, 0.0013)
        life = max(3.0, 2.0 * vz / -G_CR)
        crown.append(dict(p=tuple(p), v=tuple(v), t0=tb, life=life, r=rad, fl=1.0, roll=0.0))
    # drops that fall back INTO the wave die there (inside the dense body they rendered as dark specks)
    def inside_liquid(f, x, y, z):
        """Point-in-liquid test on the profile (vertical ray up: an odd number of surface crossings above
        the point = inside; the open barrel under the throwing lip has two -> outside)."""
        hs = float(np.interp(x, wave.x, wave.hs))
        fx = float(np.clip(f + np.interp(x, wave.x, wave.peel), wave.bank_f[0], wave.bank_f[-1]))
        i = int(np.clip(np.searchsorted(wave.bank_f, fx) - 1, 0, len(wave.bank_f) - 2))
        w = fx - wave.bank_f[i]
        P = (1 - w) * wave.bank[i] + w * wave.bank[i + 1]
        q0 = wave.shift(f) - y
        dq = P[:, 0] - q0
        k = np.where(dq[:-1] * dq[1:] <= 0)[0]
        if not len(k):
            return z < 0.0
        u = dq[k] / (dq[k] - dq[k + 1] + 1e-12)
        zc = (P[k, 1] + u * (P[k + 1, 1] - P[k, 1])) * hs
        return int(np.sum(zc > z)) % 2 == 1

    def clip_life(dl, drag=0.0):
        n = 0
        for d in dl:
            p0, v0, t0, r = Vector(d["p"]), Vector(d["v"]), d["t0"], d["r"]
            dt = 2.0
            while dt <= d.get("life", 999):
                k = (1 - math.exp(-drag * dt)) / drag if drag > 0 else dt
                p = spos(d, t0 + dt, drag)
                if inside_liquid(t0 + dt, p.x, p.y, p.z + r):
                    d["life"] = dt; n += 1
                    break
                dt += 1.0
        return n

    print("S9 drops ending in the liquid: fine %d, shards %d" % (clip_life(sd), clip_life(sh, 0.015)))

    # keep the BREAK THROUGH claim zone calm (top-left, f1008-1120): drop anything that would cross it
    # (the new spray + the lip spindrift, whose emitters moved with the denser crest columns)
    # round 2: nothing from the surf / crest drifts through the settled frames (a defocused crest fragment sat on
    # the ring at f1150): every drop / fragment is dead by LAND_F + 8 (the touchdown crown is its own object)
    for dl_ in (drops, sd, sh):
        for d_ in dl_:
            d_["life"] = min(d_.get("life", 999.0), LAND_F + 8 - d_["t0"])
    drops = [d_ for d_ in drops if d_["life"] >= 3]
    n0 = len(sd) + len(sh) + len(drops)
    # phase 4e: the calm-zone / near-lens filters drop what crosses / nears the new camera OR the phase 4d one: nothing
    # that phase 4d removed comes back (the spray after the launch stays the phase 4d spray minus the few drops that
    # would cross the claim box / pass the lens in the new climb framing)
    drops = [d for d in drops if not (d.get("calm") and (crosses_calm(d) or crosses_calm(d, ref=True)))]
    # round 2: no surf drop passes within NEAR_LENS of the riding camera (0.4 m from the can) before the launch: those
    # rendered as big smeared white bokeh blisters in the lower right of f1030
    cam_cache = {}

    def near_lens(d, drag=0.0):
        p0, v0, t0 = Vector(d["p"]), Vector(d["v"]), d["t0"]
        f = t0
        while f <= min(t0 + d.get("life", 999), LAUNCH_F + 4):
            dt = f - t0
            k = (1 - math.exp(-drag * dt)) / drag if drag > 0 else dt
            p = spos(d, f, drag)
            fi = int(round(f))
            if fi not in cam_cache:
                cam_cache[fi] = (cam_loc(fi), cam_loc(fi, True))
            if min((p - cam_cache[fi][0]).length, (p - cam_cache[fi][1]).length) < NEAR_LENS:
                return True
            f += 1.0
        return False

    nl0 = len(drops) + len(sd) + len(sh)
    drops = [d for d in drops if not near_lens(d)]
    sd = [d for d in sd if not near_lens(d)]
    sh = [d for d in sh if not near_lens(d, 0.015)]
    print("S9 near-lens surf drops removed: %d" % (nl0 - len(drops) - len(sd) - len(sh)))
    spray = s08.ballistic_drops("FX_S9_Spray", to_clock(drops), jdrop, gravity=G, stretch=SPRAY_STRETCH[0] * R0,
                                 subdiv=2)
    clock_nodes(spray)
    sd = [d for d in sd if d["life"] >= 3 and not (crosses_calm(d) or crosses_calm(d, ref=True))]  # (life < 3: died
    sh = [d for d in sh if d["life"] >= 3                                                           #  in the liquid
          and not (crosses_calm(d, drag=0.015) or crosses_calm(d, drag=0.015, ref=True))]           #  at birth)
    print("S9 fix18 calm-zone + dead-at-birth rejects: %d" % (n0 - len(sd) - len(sh) - len(drops)))
    spray_s = LS.shard_drops("FX_S9_SprayFine", to_clock(sd), jdrop, gravity=G, stretch=SPRAY_STRETCH[0] * R0,
                             max_stretch=SPRAY_STRETCH[1], subdiv=2)
    shards = LS.shard_drops("FX_S9_Shards", to_clock(sh), jdrop, gravity=G, stretch=SPRAY_STRETCH[0] * R0,
                            max_stretch=SPRAY_STRETCH[1], subdiv=2, drag=0.015 / R0)
    clock_nodes(spray_s); clock_nodes(shards)
    print("S9 fix18 drops %d shards %d" % (len(sd), len(sh)))
    cmat = crown_mat()
    crown_o = LS.shard_drops("FX_S9_Crown", crown, cmat, gravity=G_CR, stretch=0.30, max_stretch=1.6, subdiv=3)
    print("S9 touchdown crown drops %d (gravity %.5f m/f^2)" % (len(crown), G_CR))

    # phase 4c: the crown sheet itself - a thin (1.8 -> 0.6 mm) closed liquid wall rising out of the crater rim
    # around the can, flaring outward, its top edge drawn up into fingers (the droplets above pinch off them),
    # then falling back into the drink. Clear drink material: transmission + strong amber absorption, so the
    # thin wall reads as a backlit amber sheet with sharp highlights (no flat colour, no chips)
    CNA, CNV = 96, 7
    cxy0 = Vector((c0.x, c0.y))

    def crown_verts(f):
        tt = max(f - LAND_F, 0.0)
        fx_, fy_ = float_xy(f)
        cc = cxy0 * 0.5 + Vector((fx_, fy_)) * 0.5                  # half-way between impact and the sliding can
        zb = zs0 - 0.006 - 0.016 * math.exp(-tt / 3.5)            # the base stays under the crater wall
        h0 = crown_h(tt)
        rb_ = R + 0.012 + 0.0055 * tt
        V = []
        outer, inner = [], []
        for j in range(CNV + 1):
            v = j / CNV
            for i in range(CNA):
                th = 2 * math.pi * i / CNA
                out = Vector((math.cos(th), math.sin(th)))
                lead = max(0.0, out.dot(vh.to_2d().normalized())) if vh.length > 1e-6 else 0.0
                fg = 0.0
                for (ak, gk) in crown_fingers:
                    da = (th - ak + math.pi) % (2 * math.pi) - math.pi
                    fg = max(fg, gk * math.exp(-(da / 0.16) ** 2))
                hth = h0 * (0.8 + 0.4 * lead) * (0.55 + 0.50 * fg + 0.06 * math.sin(7 * th + 1.3))
                rr = rb_ + 0.45 * hth * v ** 1.5
                thk = (0.0018 - 0.0012 * v) * (0.4 + 0.6 * math.exp(-tt / 10.0))
                z = zb + hth * v
                outer.append((cc.x + out.x * (rr + thk * 0.5), cc.y + out.y * (rr + thk * 0.5), z))
                inner.append((cc.x + out.x * (rr - thk * 0.5), cc.y + out.y * (rr - thk * 0.5), z))
        # loop per column: outer bottom -> top, inner top -> bottom
        for j in range(CNV + 1):
            V.extend(outer[j * CNA:(j + 1) * CNA])
        for j in range(CNV, -1, -1):
            V.extend(inner[j * CNA:(j + 1) * CNA])
        return np.array(V)

    CF = []
    nring = 2 * (CNV + 1)
    for j in range(nring):
        j2 = (j + 1) % nring
        for i in range(CNA):
            i2 = (i + 1) % CNA
            CF.append((j * CNA + i, j * CNA + i2, j2 * CNA + i2, j2 * CNA + i))
    crown_s = s08.animated_mesh("FX_S9_CrownSheet", CF, [LAND_F + 0.5 * k for k in range(-1, 2 * CROWN_LIFE + 2)],
                                crown_verts, cmat)
    crown_s.visible_shadow = False
    lib.show_between(crown_s, LAND_F, LAND_F + CROWN_LIFE)

    def in_view(dl, f, drag=0.0):
        n = 0
        for d in dl:
            dt = f - d["t0"]
            if dt < 0 or dt > d.get("life", 999):
                continue
            k = (1 - math.exp(-drag * dt)) / drag if drag > 0 else dt
            p = spos(d, f, drag)
            sxy = to_screen(p, f)
            if sxy and 0 <= sxy[0] <= 1 and 0 <= sxy[1] <= 1:
                n += 1
        return n

    crest_sd = [d for d in sd if d.get("crest")]
    crest_sh = [d for d in sh if d.get("crest")]
    print("S9 crest fragments: %d, median life %.0f frames" % (len(crest_sh), float(np.median([d["life"] for d in crest_sh]))))
    for f in (1040, 1045, 1050, 1055, 1060):
        print("S9 crest breakup in view f%d: drops %d, sheet fragments %d"
              % (f, in_view(crest_sd, f), in_view(crest_sh, f, 0.015)))

    # clearance report (camera must never enter the liquid)
    worst = 9.0
    for f in range(s, e + 1, 3):
        c = cam_loc(f)
        h = wave.height_at(f, c.x, c.y)
        worst = min(worst, c.z - h)
    print("S9 camera min clearance above liquid: %.3f m" % worst)

    # ---------------------------------------------------------- big-scale wave lighting
    def area(name, loc, target, size, energy, color, size_y=None):
        ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color
        if size_y:
            ld.shape = "RECTANGLE"; ld.size = size; ld.size_y = size_y
        else:
            ld.size = size
        o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o)
        o.location = Vector(loc)
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = False
        return o

    # round 2: the back rim sits directly behind the crest at lip height (it was high and wide at (-1.2, 2.0, 1.4):
    # nothing reached the lip); the strip is placed per frame at the mirror angle of the face (below)
    big = [area("LGT_S9_SkyKey", (-1.4, -1.8, 2.6), (-0.3, -0.4, 0.3), 2.5, 70.0, (1.0, 0.93, 0.86)),
           area("LGT_S9_BackRim", BACK_RIM["loc"], BACK_RIM["tgt"], BACK_RIM["size"], BACK_RIM["energy"],
                BACK_RIM["color"]),
           area("LGT_S9_Strip", (1.9, -0.2, 0.6), (-0.3, -0.4, 0.35), FACE_STRIP["len"], FACE_STRIP["energy"],
                (1.0, 0.93, 0.86), size_y=FACE_STRIP["w"]),
           # fix 18: glossy-only keys (the big softboxes stay glossy-invisible): long THIN strips, whose
           # reflections are highlight lines that follow the curvature and break up on the chop (a 6 cm wide
           # key mirrored in the defocused face read as flat white chips)
           area("LGT_S9_Glint", (-0.5, -1.9, 1.95), (0.0, -0.45, 0.3), 1.8, 50.0, (1.0, 0.95, 0.88), size_y=0.012)]
    # round 2: the lip glint (a 1.2 m panel mirrored in the torn-lip notch) was the rainbow-fringed "blister dome"
    # left of the can at f1050-1056: removed
    big[3].visible_diffuse = False
    big[2].visible_diffuse = False

    # round 2 (critic: "no long sharp specular along the face, f1000-1046"): one hard strip softbox (4 m x 4 cm)
    # kept at the mirror angle of the face as seen from the riding camera: a point on the face 8-12 cm above /
    # beside the can, its normal from the profile; the strip lies along the crest (local X = world X), so its
    # reflection is one long highlight line along the face that bends with the curl and breaks on the chop
    def strip_pose(f):
        fs = min(f, LAUNCH_F + 4.0)
        c = can_center(fs); cm = cam_path(fs)
        xs = c.x + FACE_STRIP["dx"]
        zt = c.z + FACE_STRIP["dz"]
        q0 = wave.face_q(fs, xs, zt)
        dq = wave.face_q(fs, xs, zt + 0.01) - wave.face_q(fs, xs, zt - 0.01)
        nq, nzz = 0.02, -dq                                                     # outward normal in (q, z)
        ln = math.hypot(nq, nzz); nq, nzz = nq / ln, nzz / ln
        n = Vector((0.0, -nq, nzz))
        P = Vector((xs, wave.shift(fs) - q0, zt))
        d = (P - cm).normalized()
        r = (d - 2 * d.dot(n) * n).normalized()
        L = P + r * FACE_STRIP["dist"]
        zax = (L - P).normalized()
        xax = Vector((1.0, 0.0, 0.0)) - zax * zax.x; xax.normalize()
        yax = zax.cross(xax)
        M = Matrix((xax, yax, zax)).transposed().to_4x4(); M.translation = L
        return M

    st_o = big[2]
    # phase 4c: the 4 m x 4 cm hard area strip is replaced by a shorter soft-gradient strip mesh (glossy only) on the
    # same per-frame mirror pose: one sharp highlight line with soft edges and fading ends along the face
    fsm, fsm_k = soft_strip("FX_P4c_S9_FaceStrip", FACE_STRIP["mesh_len"], FACE_STRIP["mesh_w"], FACE_STRIP["mesh_e"],
                          breakup=FACE_STRIP["mesh_break"])
    st_o.hide_render = True
    for f_ in range(s, e + 1):
        M = strip_pose(f_)
        st_o.location = M.translation; st_o.rotation_euler = M.to_euler("XYZ")
        st_o.keyframe_insert("location", frame=f_); st_o.keyframe_insert("rotation_euler", frame=f_)
        fsm.location = M.translation; fsm.rotation_euler = M.to_euler("XYZ")
        fsm.keyframe_insert("location", frame=f_); fsm.keyframe_insert("rotation_euler", frame=f_)
    for f_, v_ in FACE_STRIP["mesh_keys"]:
        fsm_k.default_value = FACE_STRIP["mesh_e"] * v_; fsm_k.keyframe_insert("default_value", frame=f_)

    # light linking: the studio rig (follows the can) lights only the can -> no softbox reflections
    # floating on the open sea; the big wave lights light only the liquid -> the can keeps its look
    def descendants(o):
        out = [o]
        for c in o.children:
            out += descendants(c)
        return out

    can_coll = bpy.data.collections.new("LL_S9_Can")
    for o in descendants(can):
        if o.type in ("MESH", "CURVE"):
            can_coll.objects.link(o)
    liq_coll = bpy.data.collections.new("LL_S9_Liquid")
    for o in (wo, spray, tail, spray_s, shards, film, crown_o, crown_s):
        liq_coll.objects.link(o)
    can_coll.objects.link(film)              # the film sits on the can: lit by both rigs
    for l in ctx.lights:
        l.light_linking.receiver_collection = can_coll
    for l in big:
        l.light_linking.receiver_collection = liq_coll
    fsm.light_linking.receiver_collection = liq_coll
    for l in big[:2]:
        l.visible_glossy = False             # no big softbox mirrors on the sea, the strip gives the crest glint
    # glint keys are flagged off where their only reflection in frame is a defocused smooth patch of the
    # trough (f1012-1040: white chips right of the can) or where they only make a patch on the lip above
    # the can (lip glint before the launch); fades of 4-8 frames under a moving camera
    # phase 4b: the long glint strip stays on through the surf (with the closer camera and the mm capillary bump its
    # reflection is a broken highlight line along the face, the old defocused white chip is gone)
    glint_keys = {"LGT_S9_Glint": [(s, 1.0)]}
    for l in big:                            # wave lights only while the wave is in frame
        l.visible_transmission = False
    # phase 4 item 23: a dim twin of the peach-orange back rim reaches the camera THROUGH the liquid (refraction
    # rays only), so the thin lip / spray / tail glow backlit amber; the full-power rim seen through the face
    # blew it out to pink-white under the PBR-Neutral view (tested), so the twin carries P4_S9["backrim_tr"]
    br = big[1]
    tw = area("LGT_P4_S9_BackTr", tuple(br.location), BACK_RIM["tgt"], BACK_RIM["size"],
              br.data.energy * P4_S9["backrim_tr"], tuple(br.data.color))
    for attr in ("visible_diffuse", "visible_glossy", "visible_volume_scatter"):
        setattr(tw, attr, False)
    thin = bpy.data.collections.new("LL_S9_ThinLiquid")     # round 2: spray / tail / fine spray / shards only
    for o in (spray, tail, spray_s, shards, crown_o, crown_s):   # (the thick wave body stays deep orange)
        thin.objects.link(o)
    tw.light_linking.receiver_collection = thin
    big.append(tw)
    # round 2: a small hard key (glossy only, thin liquid only): every drop / bead / tail gets one sharp catch-light
    sp_ = area("LGT_P4b_S9_DropSpec", DROP_SPEC["loc"], DROP_SPEC["tgt"], DROP_SPEC["size"], DROP_SPEC["energy"],
               (1.0, 0.96, 0.90))
    for attr in ("visible_diffuse", "visible_transmission", "visible_volume_scatter"):
        setattr(sp_, attr, False)
    sp_.light_linking.receiver_collection = thin
    big.append(sp_)
    for l in big:
        e0 = l.data.energy
        keys = [(f, e0 * v) for f, v in glint_keys.get(l.name, [(s, 1.0)])]
        # phase 4b: no lights-off at f1095-1118 any more (the camera stays on the drink: the can floats in it)
        for f, v in keys:
            l.data.energy = v; l.data.keyframe_insert("energy", frame=f)
    # r2: the 1.8 m x 12 mm glint mirrored in the rippled foreground sheet drew the white "neon wire" squiggles at
    # f1030 / f1050 (isolated: gone with it off). Off through the surf, the launch and the flight (the face strip
    # carries the face highlight); back on (thin hard line) for the ring glints on the settled sea
    gl_ = big[3].data
    for f_, w_, e_ in ((s, GLINT_SURF[0], GLINT_SURF[1]), (1098, GLINT_SURF[0], GLINT_SURF[1]), (1104, 0.012, 50.0)):
        gl_.size_y = w_; gl_.keyframe_insert("size_y", frame=f_)
        gl_.energy = e_; gl_.keyframe_insert("energy", frame=f_)
    # phase 4 round 2 (item 23 caustics, gobo fallback): light bounced off the rippling settled sea dances on the
    # can's lower body once it hangs above the calm sea (MNEE / shadow-ray nets: nothing readable at 24 mm)
    gb = s06.p4_caustic_gobo(ctx, None, [(s, 0.0), (LAND_F - 6, 1.0)], name="LGT_P4_S9_SeaCaustic", **P4_S9["gobo"])
    gb.light_linking.receiver_collection = can_coll
    # phase 4b (critic: "no caustics during the surf"): the key light refracted through the lip / crest above-left
    # of the riding can lands on its body as a moving amber caustic net (rig space, gobo fallback), surf only
    # phase 4d: SURF_CAUSTIC ramps it (linear) from 0.25 through the ride to full for the climb / launch; the step to 0 at
    # LAUNCH_F + 3 is kept (phase 4c: 1.0 f990-1052)
    gs = s06.p4_caustic_gobo(ctx, None, SURF_CAUSTIC + [(LAUNCH_F + 2, 1.0), (LAUNCH_F + 3, 0.0)],
                             name="LGT_P4b_S9_SurfCaustic", **P4_S9["surf_gobo"])
    lib.set_interp(gs.data, "LINEAR", "energy")
    for fc_ in lib._fcurves(gs.data.animation_data.action):
        for kp_ in fc_.keyframe_points:
            if fc_.data_path == "energy" and kp_.co[0] >= LAUNCH_F + 2 - 1e-3:
                kp_.interpolation = "CONSTANT"
    gs.light_linking.receiver_collection = can_coll
    # round 2 (critic: "no caustic pattern on the set"): the sun's light bounced off the rippling sea plays on the
    # lower ring as a slow amber net. World-space spot low over the sea in front of the ring; the ring is placed
    # by the background module from the f1150 camera (screen (0.73, 0.5), 18 m out, centre z 2.4): same solve here
    if RING_GOBO["energy"] > 0:
        c_r = cam_loc(1150.0); fw_r = (aim_loc(1150.0) - c_r).normalized()
        rt_r = fw_r.cross(Vector((0, 0, 1))).normalized()
        ray_r = fw_r + rt_r * ((0.73 - 0.5) * 2 * tan_h)
        h_r = Vector((ray_r.x, ray_r.y, 0.0)).normalized()
        ctr = Vector((c_r.x + h_r.x * 18.0, c_r.y + h_r.y * 18.0, 2.4))
        g_loc = ctr - h_r * RING_GOBO["back"] + Vector((0, 0, RING_GOBO["z"] - ctr.z))
        g_tgt = ctr - h_r * 0.4 + Vector((0, 0, RING_GOBO["aim_z"] - ctr.z))
        gr = s06.p4_caustic_gobo(ctx, None, [(s, 0.0), (RING_GOBO["on"], 1.0)], name="LGT_P4b_S9_RingCaustic",
                                 loc=(0, 0, 0), tgt=(0, 0, -1), energy=RING_GOBO["energy"], color=RING_GOBO["color"],
                                 cone_deg=RING_GOBO["cone"], scale=RING_GOBO["scale"], lo=RING_GOBO["lo"],
                                 hi=RING_GOBO["hi"], width=0.08, rate=RING_GOBO["rate"], glossy=False,
                                 blend=RING_GOBO["blend"])
        gr.parent = None
        if gr in ctx.lights:
            ctx.lights.remove(gr)
        gr.location = g_loc
        gr.rotation_euler = (g_tgt - g_loc).to_track_quat("-Z", "Y").to_euler()
        print("S9 ring caustic gobo at", tuple(round(v, 2) for v in g_loc), "ring centre", tuple(round(v, 2) for v in ctr))

    # ---------------------------------------------------------- phase 4b: liquid-only studio sources
    # (b) phase 4c (critic: "flat matte orange with a pale rectangular reflection, no can reflection"): the 6 x 1.6 m
    #     glossy-only panel (its hard-edged rectangle mirrored in the settled sea) is replaced by a CURVED, FEATHERED
    #     reflector band low over the horizon (soft_reflector: gradient, no edges; it mirrors as a soft sheen in the
    #     middle distance, broken by the rings) + three small hard strips whose reflections are crisp glints on the
    #     ripple rings around the can (mirror-placed from the settled camera). With the bump down to the geometry
    #     ripples (WAVE_BUMP / MICRO) they stay sharp lines instead of a hazy glitter field.
    fs_ = SETTLE["at"]
    # r2: ramp in only once the camera has settled (at f1110 the half-lit strips were a pale blurred patch, lower left)
    SETTLE_RAMP = ((s, 0.0), (LAND_F - 24, 0.0), (LAND_F + 2, 0.0), (LAND_F + 10, 1.0))
    c_s = cam_loc(fs_); k_s = can_center(fs_)
    fw_s = k_s - c_s; fw_s.z = 0.0; fw_s.normalize()
    sd_s = Vector((fw_s.y, -fw_s.x, 0.0))
    refl, refl_k = soft_reflector("FX_P4c_S9_SoftRefl", (c_s.x, c_s.y, 0.0), math.atan2(fw_s.x, fw_s.y),
                                  SETTLE["refl_r"], math.radians(SETTLE["refl_span"]), math.radians(SETTLE["refl_el"][0]),
                                  math.radians(SETTLE["refl_el"][1]), SETTLE["refl_e"], SETTLE["refl_col"],
                                  peak=SETTLE["refl_peak"])
    refl.light_linking.receiver_collection = liq_coll
    for f_, v_ in SETTLE_RAMP:
        refl_k.default_value = SETTLE["refl_e"] * v_; refl_k.keyframe_insert("default_value", frame=f_)
    rips = []
    for k_, (fo_, so_, g_) in enumerate(SETTLE["strips"]):
        p_ = Vector((k_s.x, k_s.y, 0.0)) + fw_s * fo_ + sd_s * so_
        d_ = (p_ - c_s).normalized()
        loc_ = p_ + Vector((d_.x, d_.y, -d_.z)) * SETTLE["strip_dist"]
        o_, k2_ = soft_strip("FX_P4c_S9_RipStrip%d" % k_, SETTLE["strip_len"], SETTLE["strip_w"], SETTLE["strip_e"] * g_)
        zax_ = (loc_ - p_).normalized()
        xax_ = Vector((0, 0, 1)).cross(zax_).normalized(); yax_ = zax_.cross(xax_)
        M_ = Matrix((xax_, yax_, zax_)).transposed().to_4x4(); M_.translation = loc_
        o_.matrix_world = M_
        for f_, v_ in SETTLE_RAMP:
            k2_.default_value = SETTLE["strip_e"] * g_ * v_; k2_.keyframe_insert("default_value", frame=f_)
        o_.light_linking.receiver_collection = liq_coll
        rips.append(o_)
    # the settled drink: deeper, more absorbing body lit from a shallower light table (short paths stay orange, the
    # submerged can base fades into the drink at the water line; the reflections now read on the darker body)
    va_ = [n for n in juice.node_tree.nodes if n.bl_idname == "ShaderNodeVolumeAbsorption"][0]
    for f_, dens_, col_ in ((LAND_F - 24, ABSORB, WAVE_ABSORB), (LAND_F - 8, SETTLE["absorb"], SETTLE["absorb_col"])):
        va_.inputs["Density"].default_value = dens_; va_.inputs["Density"].keyframe_insert("default_value", frame=f_)
        va_.inputs["Color"].default_value = (*col_, 1); va_.inputs["Color"].keyframe_insert("default_value", frame=f_)
    # the peach rims behind the can drew an even outline round the floating can (sticker cue): faded after landing
    for nm_ in ("LGT_Rim_Orange_L", "LGT_Rim_Orange_R"):
        rl_ = bpy.data.objects.get(nm_)
        if rl_ is None:
            continue
        e0_ = rl_.data.energy
        for f_, v_ in ((LAND_F - 8, 1.0), (LAND_F + 4, SETTLE["rim"])):
            rl_.data.energy = e0_ * v_; rl_.data.keyframe_insert("energy", frame=f_)
        rl_.data.energy = e0_
    # (c) a light table under the drink: the studio trick for a "sea" of drink (a shallow tray over a lit floor).
    #     An emitting plane under the surface (radial falloff, no edges) seen ONLY through the liquid
    #     (transmission rays; no light sampling): the colour comes from the path length through the drink, so the
    #     calm sea glows saturated orange, thin sheets amber, the thick wave body deep orange. Replaces most of
    #     the flat inner-glow emission (the "orange jelly" cue: the same glow everywhere, whatever the depth)
    und = under_glow(P4B["under_c"], P4B["under_z"], P4B["under_r"], P4B["under_e"], P4B["under_col"])
    # phase 4c: the light table rises under the settled drink (shorter path: orange, not red, at the higher absorption)
    # and dims (the body is a deep orange under the reflections instead of a self-lit flat orange)
    ug_mr = [n for n in und.active_material.node_tree.nodes if n.bl_idname == "ShaderNodeMapRange"][0]
    for f_, dz_, e_ in ((LAND_F - 24, 0.0, P4B["under_e"]), (LAND_F - 8, SETTLE["under_dz"], SETTLE["under_e"])):
        und.location.z = dz_; und.keyframe_insert("location", index=2, frame=f_)
        ug_mr.inputs["To Min"].default_value = e_; ug_mr.inputs["To Min"].keyframe_insert("default_value", frame=f_)
    if BACK_GLOW["e"] > 0:
        bg_ = back_glow(BACK_GLOW["c"], BACK_GLOW["size"], BACK_GLOW["e"], BACK_GLOW["col"], core=BACK_GLOW["core"],
                        keys=BACK_GLOW["keys"])
        bgl_ = back_glow(BACK_GLOW_LIP["c"], BACK_GLOW_LIP["size"], BACK_GLOW_LIP["e"], BACK_GLOW_LIP["col"],
                         name="FX_P4c_S9_BackGlowLip", core=BACK_GLOW_LIP["core"], keys=BACK_GLOW_LIP["keys"])
    if P4B["key_glossy"]:
        big[0].visible_glossy = True         # the big key softbox mirrored on the wave face (wet, broken highlight)
