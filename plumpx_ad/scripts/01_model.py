"""Stage 1: label texture + bottle model (dropper and pump variants).

Run: python3 /home/user/Editrack/plumpx_ad/scripts/01_model.py
Out: tex/label_plumpx.png, blend/01_model.blend
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from common import *  # noqa: F401,F403

BOTTLE_TOP = "dropper"   # "dropper" or "pump": the only word to change

LABEL_PATH = os.path.join(TEX, "label_plumpx.png")


# ================================================================== label
def font(path, size, weight=None):
    f = ImageFont.truetype(path, int(round(size)))
    if weight is not None:
        f.set_variation_by_axes([weight])
    return f


def cap_ratio(path, weight):
    f = font(path, 1000, weight)
    b = f.getbbox("H")
    return (b[3] - b[1]) / 1000.0


def text_width(f, text, tracking):
    return f.getlength(text) + tracking * (len(text) - 1)


def draw_tracked(draw, f, text, cx, baseline, tracking, fill=255):
    """Centre a line on cx with extra letter spacing, keeping the font's kerning."""
    x0 = cx - text_width(f, text, tracking) / 2.0
    for i, ch in enumerate(text):
        x = x0 + f.getlength(text[:i]) + tracking * i
        draw.text((x, baseline), ch, font=f, fill=fill, anchor="ls")


def make_label():
    """4096 px square, white ink (teal chevrons) on transparent.

    Covers LABEL_SPAN_DEG of the bottle, so 1 mm on the bottle = ppm pixels.
    All positions below are real millimetres measured from the reference photo.
    """
    S = LABEL_PX
    ppm = S / LABEL_SIZE_MM
    cx = S / 2.0

    def y_of(z_mm):                       # height above bottle base -> pixel row
        return S - (z_mm - LABEL_Z0) * ppm

    ink = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(ink)

    def line(text, path, weight, cap_mm, z_centre, width_mm=None, tracking_em=0.0):
        size = cap_mm * ppm / cap_ratio(path, weight)
        f = font(path, size, weight)
        tr = tracking_em * size
        if width_mm is not None:           # solve tracking to hit a measured width
            tr = (width_mm * ppm - f.getlength(text)) / max(1, len(text) - 1)
        baseline = y_of(z_centre) + cap_mm * ppm / 2.0
        draw_tracked(d, f, text, cx, baseline, tr)
        return text_width(f, text, tr) / ppm

    w = {}
    w["BE CLINICAL"] = line("BE CLINICAL", F_CORMORANT, 500, 2.75, 49.9, width_mm=29.5)
    w["PlumpX"] = line("PlumpX", F_PLAYFAIR, 600, 4.15, 34.4)
    w["Serum"] = line("Serum", F_PLAYFAIR, 600, 3.10, 29.0)
    w["CORRECTIVE"] = line("CORRECTIVE", F_CORMORANT, 700, 1.62, 24.6, width_mm=16.5)
    for txt, z in (("Plumps, fills fine lines", 21.2),
                   ("and visibly defines facial", 18.6),
                   ("contours", 16.0)):
        w[txt] = line(txt, F_CORMORANT, 500, 1.34, z, tracking_em=0.012)
    w["30 ml/1.05 fl oz"] = line("30 ml/1.05 fl oz", F_SANS, None, 1.45, 11.3, tracking_em=0.01)

    # teal chevrons: thin outlines pointing inward, two nested on each side
    SS = 2
    chev = Image.new("L", (S * SS, S * SS), 0)
    dc = ImageDraw.Draw(chev)
    zc, rise, lw = 33.6, 7.3, 0.30
    for side in (-1, 1):
        for tip, run in ((13.4, 13.0), (20.2, 9.0)):
            k = rise / 13.0                      # same slope for both chevrons
            tipx = cx + side * tip * ppm
            outx = cx + side * (tip + run) * ppm
            dy = k * run * ppm
            pts = [(outx * SS, (y_of(zc) - dy) * SS), (tipx * SS, y_of(zc) * SS),
                   (outx * SS, (y_of(zc) + dy) * SS)]
            dc.line(pts, fill=255, width=int(round(lw * ppm * SS)), joint="curve")
    chev = chev.resize((S, S), Image.LANCZOS)

    # colour layer is flood filled so antialiased edges never pick up black
    teal = tuple(int(TEAL[i:i + 2], 16) for i in (1, 3, 5))
    rgb = Image.new("RGB", (S, S), (255, 255, 255))
    grow = chev.filter(ImageFilter.MaxFilter(9)).point(lambda v: 255 if v > 0 else 0)
    rgb.paste(Image.new("RGB", (S, S), teal), (0, 0), grow)
    alpha = Image.fromarray(np.maximum(np.asarray(ink), np.asarray(chev)))
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    out.save(LABEL_PATH)

    # flat proof on black for spell checking
    proof = Image.new("RGB", (S, S), (12, 12, 13))
    proof.paste(out, (0, 0), out)
    proof.resize((2048, 2048), Image.LANCZOS).save(os.path.join(TEX, "label_proof.png"))
    print("LABEL widths (mm):", {k: round(v, 1) for k, v in w.items()})
    return LABEL_PATH




# ============================================================== materials
def mat_bottle(label_path):
    m, nt, b, out = new_mat("MAT_BottleBlack")
    N, L = nt.nodes, nt.links
    setp(b, Base_Color=hex_rgba(BLACK), Roughness=0.55, Coat_Weight=0.1, Coat_Roughness=0.25,
         Specular_IOR_Level=0.12, IOR=1.5)
    b.inputs["Specular Tint"].default_value = (0.78, 0.93, 1.0, 1)      # cancels the pink room in the sheen

    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    # theta = atan2(x, -y): 0 at the front (-Y), growing to the viewer's right
    negy = N.new("ShaderNodeMath"); negy.operation = "MULTIPLY"; negy.inputs[1].default_value = -1
    L.new(sep.outputs["Y"], negy.inputs[0])
    at = N.new("ShaderNodeMath"); at.operation = "ARCTAN2"
    L.new(sep.outputs["X"], at.inputs[0]); L.new(negy.outputs[0], at.inputs[1])
    u = N.new("ShaderNodeMath"); u.operation = "MULTIPLY_ADD"
    u.inputs[1].default_value = 1.0 / math.radians(LABEL_SPAN_DEG); u.inputs[2].default_value = 0.5
    L.new(at.outputs[0], u.inputs[0])
    v = N.new("ShaderNodeMath"); v.operation = "MULTIPLY_ADD"
    v.inputs[1].default_value = 1.0 / (LABEL_SIZE_MM * MM)
    v.inputs[2].default_value = -LABEL_Z0 / LABEL_SIZE_MM
    L.new(sep.outputs["Z"], v.inputs[0])
    uv = N.new("ShaderNodeCombineXYZ")
    L.new(u.outputs[0], uv.inputs["X"]); L.new(v.outputs[0], uv.inputs["Y"])

    img = bpy.data.images.load(label_path, check_existing=True)
    img.alpha_mode = "STRAIGHT"
    tex = N.new("ShaderNodeTexImage"); tex.image = img
    tex.extension = "CLIP"; tex.interpolation = "Cubic"
    L.new(uv.outputs[0], tex.inputs["Vector"])

    # soft-touch surface: very fine bump plus a slow roughness drift
    fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 520
    fine.inputs["Detail"].default_value = 3
    slow = N.new("ShaderNodeTexNoise"); slow.inputs["Scale"].default_value = 9
    slow.inputs["Detail"].default_value = 4
    L.new(tc.outputs["Object"], fine.inputs["Vector"]); L.new(tc.outputs["Object"], slow.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.002
    L.new(fine.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    rr = N.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = 0.50; rr.inputs["To Max"].default_value = 0.60
    L.new(slow.outputs["Fac"], rr.inputs["Value"])

    # ink sits on the paint: lighter, a touch glossier
    ink = N.new("ShaderNodeMix"); ink.data_type = "RGBA"
    ink.inputs["A"].default_value = hex_rgba(BLACK)
    L.new(tex.outputs["Alpha"], ink.inputs["Factor"]); L.new(tex.outputs["Color"], ink.inputs["B"])
    dim = N.new("ShaderNodeMix"); dim.data_type = "RGBA"; dim.blend_type = "MULTIPLY"
    dim.inputs["Factor"].default_value = 1.0
    dim.inputs["B"].default_value = (0.86, 0.86, 0.86, 1)      # printed white is never pure white
    L.new(ink.outputs["Result"], dim.inputs["A"])
    keep = N.new("ShaderNodeMix"); keep.data_type = "RGBA"
    keep.inputs["A"].default_value = hex_rgba(BLACK)
    L.new(tex.outputs["Alpha"], keep.inputs["Factor"]); L.new(dim.outputs["Result"], keep.inputs["B"])
    L.new(keep.outputs["Result"], b.inputs["Base Color"])
    rmix = N.new("ShaderNodeMix"); rmix.data_type = "FLOAT"
    rmix.inputs["B"].default_value = 0.5
    L.new(tex.outputs["Alpha"], rmix.inputs["Factor"]); L.new(rr.outputs["Result"], rmix.inputs["A"])
    L.new(rmix.outputs["Result"], b.inputs["Roughness"])
    return m


def mat_plain(name, colour, rough, coat=0.0, bump_scale=None, bump_strength=0.05, spec=0.5):
    m, nt, b, out = new_mat(name)
    setp(b, Base_Color=hex_rgba(colour), Roughness=rough, Coat_Weight=coat, Specular_IOR_Level=spec)
    b.inputs["Specular Tint"].default_value = (0.78, 0.93, 1.0, 1)
    if bump_scale:
        N, L = nt.nodes, nt.links
        tc = N.new("ShaderNodeTexCoord")
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = bump_scale
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump_strength
        bp.inputs["Distance"].default_value = 0.002
        L.new(tc.outputs["Object"], nz.inputs["Vector"]); L.new(nz.outputs["Fac"], bp.inputs["Height"])
        L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


# ================================================================== model
def build_bottle(label_path):
    scene = bpy.context.scene
    col = get_collection("COL_Bottle")
    col_drop = get_collection("COL_Top_dropper", col)
    col_pump = get_collection("COL_Top_pump", col)

    m_body = mat_bottle(label_path)
    m_collar = mat_plain("MAT_CollarBlack", "#0B0B0C", 0.34, coat=0.0, bump_scale=700, bump_strength=0.03, spec=0.22)
    m_rubber = mat_plain("MAT_BulbRubber", "#0D0D0E", 0.65, bump_scale=900, bump_strength=0.08, spec=0.16)
    m_glass = mat_glass("MAT_PipetteGlass", 1.50)
    m_serum = mat_glass("MAT_Serum", 1.36, rough=0.0, tint=(1.0, 0.985, 0.975, 1))
    m_pump = mat_plain("MAT_PumpBlack", "#0B0B0C", 0.35, bump_scale=700, bump_strength=0.03)

    root = bpy.data.objects.new("BOTTLE", None)
    root.empty_display_size = 0.2
    col.objects.link(root)

    # ---- body: base punt, wall, round shoulder, neck, thread finish, bore
    prof = rounded([(0, 0.9), (11.5, 0.9, 2.0), (13.0, 0.0, 0.6), (16.5, 0.0, 2.6), (16.5, 53.0)], n=10)
    prof += arc(9.2, 53.0, 7.3, 12.4, 0, 80, n=28)[1:]
    prof += rounded([prof[-1], (8.7, 66.5, 1.1), (8.7, 70.8, 0.35), (7.7, 71.1, 0.3),
                     (7.7, 80.2, 0.7), (5.4, 80.2, 0.6), (5.4, 60.0), (0, 60.0)], n=8)[1:]
    body = lathe("Bottle_Body", densify(prof, 1.2), seg=192, collection=col)
    body.data.materials.append(m_body)
    set_parent(body, root)

    # ---- neck thread: 1.5 turns
    pts = []
    for k in range(121):
        t = k / 120
        a = t * 3 * math.pi
        pts.append((7.75 * math.cos(a) * MM, 7.75 * math.sin(a) * MM, (73.2 + 5.0 * t) * MM))
    rad = [0.55 * MM * min(1.0, 8 * min(t, 1 - t) + 0.05) for t in [k / 120 for k in range(121)]]
    thread = tube_along("Bottle_Thread", pts, rad, seg=10, collection=col)
    thread.data.materials.append(m_body)
    set_parent(thread, root)

    # ---- screw top group: this empty unscrews and lifts
    top = bpy.data.objects.new("TOP", None)
    top.empty_display_size = 0.15
    col.objects.link(top)
    set_parent(top, root)

    def ribs(th, z, r):
        if r < 10.3 or z < 71.8 or z > 83.1:
            return 0.0
        fade = min(1.0, (z - 71.8) / 0.45, (83.1 - z) / 0.45)
        fade = fade * fade * (3 - 2 * fade)
        return -0.34 * (1.0 - abs(math.sin(30 * th)) ** 0.55) * fade

    collar_prof = rounded([(9.0, 70.0), (10.9, 70.0, 0.3), (10.9, 71.4, 0.25), (10.5, 71.7, 0.12),
                           (10.5, 83.15, 0.2), (9.95, 83.4, 0.12), (9.95, 84.8, 0.75),
                           (5.25, 84.8, 0.2), (5.25, 83.5, 0.1), (9.0, 83.5, 0.3), (9.0, 70.0)], n=6)[:-1]
    for cname, ccol in (("Collar", col_drop), ("Pump_Collar", col_pump)):
        collar = lathe(cname, densify(collar_prof, 0.45), seg=480, mod=ribs, closed_loop=True, collection=ccol)
        collar.data.materials.append(m_collar)
        set_parent(collar, top)

    # ---- dropper: rubber bulb, glass pipette, serum
    bulb_prof = rounded([(0, 83.6), (5.2, 83.6), (5.2, 85.6, 0.7), (6.1, 90.2, 3.2), (5.8, 98.4)], n=10)
    bulb_prof += arc(0, 98.4, 5.8, 6.3, 0, 90, n=20)[1:]
    bulb_prof[-1] = (0.0, bulb_prof[-1][1])
    bulb = lathe("Bulb", densify(bulb_prof, 0.8), seg=96, collection=col_drop)
    bulb.data.materials.append(m_rubber)
    set_parent(bulb, top)

    pip_prof = rounded([(3.4, 83.5), (3.4, 30.0, 4.0), (1.5, 21.0, 1.5), (1.5, 19.6, 0.35),
                        (0.72, 19.6, 0.2), (0.72, 21.3, 1.0), (2.5, 30.0, 3.0), (2.5, 83.5)], n=8)
    pip = lathe("Pipette_Glass", densify(pip_prof, 2.0), seg=64, closed_loop=True, collection=col_drop)
    pip.data.materials.append(m_glass)
    set_parent(pip, top)

    ser_prof = rounded([(0, 20.6), (0.77, 20.6, 0.2), (0.77, 21.3, 1.0), (2.55, 30.0, 3.0),
                        (2.55, 74.0, 0.5), (0, 73.4)], n=8)
    ser = lathe("Pipette_Serum", densify(ser_prof, 2.0), seg=64, collection=col_drop)
    ser.data.materials.append(m_serum)
    set_parent(ser, top)

    # ---- pump variant: stem, actuator head with nozzle, dip tube
    head_prof = rounded([(0, 84.0), (3.3, 84.0), (3.3, 90.0, 0.3), (8.6, 90.0, 0.5), (8.6, 99.2, 1.6),
                         (0, 99.8)], n=8)
    head = lathe("Pump_Head", densify(head_prof, 0.8), seg=96, collection=col_pump)
    head.data.materials.append(m_pump)
    set_parent(head, top)
    nozzle = tube_along("Pump_Nozzle", [(0, -7.5 * MM, 95.6 * MM), (0, -13.6 * MM, 95.6 * MM)],
                        1.7 * MM, seg=24, collection=col_pump)
    nozzle.data.materials.append(m_pump)
    set_parent(nozzle, top)
    dip = tube_along("Pump_DipTube", [(0, 0, 83.5 * MM), (0, 0, 9.0 * MM)], 1.3 * MM, seg=20, collection=col_pump)
    dip.data.materials.append(m_glass)
    set_parent(dip, top)

    scene["BOTTLE_TOP"] = BOTTLE_TOP
    for c, on in ((col_drop, BOTTLE_TOP == "dropper"), (col_pump, BOTTLE_TOP == "pump")):
        c.hide_render = not on
        c.hide_viewport = not on
    return root


def main():
    assert BOTTLE_TOP in ("dropper", "pump")
    reset_scene()
    label = make_label()
    build_bottle(label)
    save_blend("01_model.blend")


if __name__ == "__main__":
    main()
