"""Finish the 3 native 4:5 hero stills with the film's own grade and lens pass (no MG text, no logo overlay).
Grain is 0.6 % instead of the film's 2 %: moving grain disappears in motion, on a still it reads as noise.

python3 anim/finish_stills.py   (reads renders/final/stills_4x5_raw/sNN_fFFFF.png -> renders/final/stills_4x5/)
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import assemble_final as af  # noqa: E402

STILLS = [(5, 376, "MAC_hero_1_vapour_cone_4x5"), (6, 560, "MAC_hero_2_citrus_helix_4x5"),
          (12, 1680, "MAC_hero_3_packshot_4x5")]


def main():
    src = os.path.join(ROOT, "renders", "final", "stills_4x5_raw")
    dst = os.path.join(ROOT, "renders", "final", "stills_4x5")
    os.makedirs(dst, exist_ok=True)
    for sid, f, name in STILLS:
        im = Image.open(os.path.join(src, f"s{sid:02d}_f{f:04d}.png")).convert("RGB")
        assert im.size == (1080, 1350), im.size
        im = af.lens_image(af.grade_image(im), f, dict(af.LENS, grain_std=0.006))
        im.save(os.path.join(dst, name + ".png"), optimize=True)
        im.save(os.path.join(dst, name + ".jpg"), quality=95, subsampling=0)
        print("WROTE", name, im.size)


if __name__ == "__main__":
    main()
