#!/bin/bash
# Phase A: rebuild the scene and render the look-dev stills at full quality.
cd /home/user/Editrack/plumpx_ad || exit 1
S=/home/user/Editrack/plumpx_ad/stills; R=$S/raw; mkdir -p "$R"
python3 scripts/02_scene.py 2>&1 | grep -E "Error|Traceback|SAVED"
r() { python3 scripts/04_render.py still "$@" 2>&1 | grep -E "RENDERED|Error|Traceback|rror"; }
r --cam CAM_Hero --out $R/A1_hero_front.png --res 1920 1080 --samples 128
python3 scripts/05_overlay.py still --in $R/A1_hero_front.png --out $S/A1_hero_front.png
r --cam CAM_Ref --out $R/A0_ref_match.png --res 1080 1920 --samples 128
python3 scripts/05_overlay.py still --in $R/A0_ref_match.png --out $S/A0_ref_match.png
python3 scripts/05_overlay.py compare --render $S/A0_ref_match.png --out $S/A0_side_by_side.jpg
r --cam CAM_Macro --out $R/A2_macro_label.png --res 1920 1080 --samples 128 --show Bottle_Droplets
python3 scripts/05_overlay.py still --in $R/A2_macro_label.png --out $S/A2_macro_label.png
r --cam CAM_End --out $R/A3_end_card.png --res 1920 1080 --samples 128 --hide GelSphere_12 GelSphere_15
python3 scripts/05_overlay.py still --in $R/A3_end_card.png --out $S/A3_end_card.png --overlay endcard
r --cam CAM_Props --out $R/A4_ingredients.png --res 1280 720 --samples 96 --show-col COL_Ingredients
python3 scripts/05_overlay.py still --in $R/A4_ingredients.png --out $S/A4_ingredients.png
echo ALLDONE
