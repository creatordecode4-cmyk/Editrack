"""Shared Blender (bpy 5.x) toolkit for the aloe gel cream ad.

Every scene script imports this file. It holds: render setup, palette,
materials (stone with cracks, gel, glass, gold, mirror floor, wet slate,
water, aloe leaf, frost), lights (rim + top spot), the volumetric mist cube,
light-catching particles, the procedural aloe leaf and the jar.

Run a scene:  python3 scripts/scene_01.py --still      (5 test frames)
              python3 scripts/scene_01.py --draft      (first 2 s)
              python3 scripts/scene_01.py --final [--start N --end M]
"""
import math
import os
import random
import sys
import time

import bpy
import bmesh
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FPS = 30
HANDLE = 6  # extra frames before and after each scene, used by the Remotion transitions

# ---------------------------------------------------------------- palette
HEX = {
    "green": "#0B2A1C",   # 60 %  deep green
    "lime": "#B6FF3B",    # 30 %  glowing gel
    "gold": "#D4A24C",    # 10 %  warm gold
    "void": "#050806",    # pure black voids
    "ice": "#BFE9F5",     # scene 5 only, temporary
    # bright look (client reference, Dec 2026): sage tints of the deep green carry the 60 %
    "sage": "#94BA80",
    "sage_light": "#C8E0B4",
    "sage_dark": "#4F7146",
}


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def col(name_or_hex, a=1.0):
    if isinstance(name_or_hex, (tuple, list)):
        c = tuple(name_or_hex)
        return c[:3] + (a,) if len(c) >= 3 else c
    h = HEX.get(name_or_hex, name_or_hex).lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), a)


def mix_col(a, b, t):
    ca, cb = col(a), col(b)
    return tuple(ca[i] * (1 - t) + cb[i] * t for i in range(3)) + (1.0,)


# ---------------------------------------------------------------- easing
def smoother(u):
    u = max(0.0, min(1.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def ease_io(u):
    u = max(0.0, min(1.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * u)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- CLI / scene
class Job:
    """Parses the command line and holds the frame range of one scene."""

    def __init__(self, scene_no, seconds):
        self.no = scene_no
        self.frames = int(round(seconds * FPS)) + 2 * HANDLE
        argv = sys.argv[1:]
        self.mode = "still"
        for m in ("--still", "--draft", "--final"):
            if m in argv:
                self.mode = m[2:]
        self.start = int(argv[argv.index("--start") + 1]) if "--start" in argv else 1
        self.end = int(argv[argv.index("--end") + 1]) if "--end" in argv else self.frames
        self.pct = int(argv[argv.index("--pct") + 1]) if "--pct" in argv else 50
        self.samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else None

    def t(self, f):
        """0..1 progress through the scene body (handles excluded, clamped)."""
        return max(0.0, min(1.0, (f - 1 - HANDLE) / (self.frames - 1 - 2 * HANDLE)))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def setup_render(sc, job, samples=None, transparent=False):
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    s = job.samples or samples or {"still": 48, "draft": 32, "final": 64}[job.mode]
    cy.samples = s
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.03
    cy.use_denoising = True
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    cy.max_bounces = 8
    cy.diffuse_bounces = 3
    cy.glossy_bounces = 4
    cy.transmission_bounces = 8
    cy.volume_bounces = 0
    cy.transparent_max_bounces = 8
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 0.6
    cy.sample_clamp_indirect = 6.0
    cy.volume_step_rate = 2.0
    cy.volume_max_steps = 256
    sc.render.resolution_x = 1920  # 16:9 landscape (client change: was 9:16)
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = job.pct
    sc.render.fps = FPS
    sc.render.film_transparent = transparent
    sc.render.use_motion_blur = job.mode == "final"
    sc.render.motion_blur_shutter = 0.5
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.frame_start = 1
    sc.frame_end = job.frames
    vs = sc.view_settings
    vs.view_transform = "AgX"
    for look in ("AgX - Punchy", "Punchy", "AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            vs.look = look
            break
        except TypeError:
            continue
    vs.exposure = 0.0
    sc.render.threads_mode = "AUTO"


def world(sc, color="void", strength=1.0):
    w = bpy.data.worlds.new("World")
    sc.world = w
    nt = w.node_tree
    bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.get("World Output") or nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs["Color"].default_value = col(color) if isinstance(color, str) else color
    bg.inputs["Strength"].default_value = strength
    return bg


def render(sc, job):
    out_dir = os.path.join(ROOT, "renders", f"scene{job.no:02d}")
    if job.mode == "still":
        out_dir = os.path.join(ROOT, "renders", "stills")
        n = job.frames
        frames = [1 + HANDLE + round(i * (n - 1 - 2 * HANDLE) / 4) for i in range(5)]
    elif job.mode == "draft":
        out_dir = os.path.join(ROOT, "renders", f"scene{job.no:02d}_draft")
        frames = list(range(1 + HANDLE, min(job.frames, 1 + HANDLE + 2 * FPS) + 1))
    else:
        frames = list(range(job.start, job.end + 1))
    os.makedirs(out_dir, exist_ok=True)
    for f in frames:
        name = (f"scene{job.no:02d}_f{f:04d}.png" if job.mode == "still" else f"{f:04d}.png")
        path = os.path.join(out_dir, name)
        if job.mode != "still" and os.path.exists(path):
            continue  # resume support after a container restart
        sc.frame_set(f)
        sc.render.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[scene{job.no:02d}] frame {f} -> {path} in {time.time() - t0:.1f}s", flush=True)


# ---------------------------------------------------------------- keyframes
def key_each(target, path, fn, f0, f1, index=-1, step=1):
    """Insert a key on every `step` frames: value = fn(frame)."""
    for f in list(range(f0, f1 + 1, step)) + [f1]:
        v = fn(f)
        if index >= 0:
            getattr(target, path)[index] = v
        else:
            setattr(target, path, v)
        target.keyframe_insert(path, index=index, frame=f)


def key_socket(sock, fn, f0, f1, step=2):
    for f in list(range(f0, f1 + 1, step)) + [f1]:
        sock.default_value = fn(f)
        sock.keyframe_insert("default_value", frame=f)


# ---------------------------------------------------------------- node helpers
def new_mat(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out


def principled(nt, **kw):
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    names = {
        "base": "Base Color", "rough": "Roughness", "metal": "Metallic", "ior": "IOR",
        "trans": "Transmission Weight", "sss": "Subsurface Weight", "sss_radius": "Subsurface Radius",
        "sss_scale": "Subsurface Scale", "emit": "Emission Color", "emit_str": "Emission Strength",
        "coat": "Coat Weight", "coat_rough": "Coat Roughness", "spec": "Specular IOR Level",
        "alpha": "Alpha", "sheen": "Sheen Weight",
    }
    for k, v in kw.items():
        p.inputs[names[k]].default_value = v
    return p


def node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        if k.startswith("_"):
            setattr(n, k[1:], v)
        else:
            n.inputs[k].default_value = v
    return n


def link(nt, a, b):
    nt.links.new(a, b)


def ramp(nt, stops, interp="LINEAR"):
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.interpolation = interp
    els = r.color_ramp.elements
    while len(els) > len(stops):
        els.remove(els[-1])
    while len(els) < len(stops):
        els.new(0.5)
    for e, (pos, c) in zip(els, stops):
        e.position = pos
        e.color = c if len(c) == 4 else (c[0], c[1], c[2], 1.0)
    return r


# ---------------------------------------------------------------- materials
def _stone_proc(crack_scale=3.2, crack_width=0.018):
    """Matte black stone with fine, broken cracks that leak light from deep inside.

    handles: 'crack_str' (emission strength), 'heal' (Mapping scale of the gold->green radial
    mask: 1000 = all gold, smaller = green radius ~0.8/scale metres around 'heal_loc').
    """
    m, nt, out = new_mat("StoneProc")
    tc = node(nt, "ShaderNodeTexCoord")
    warp = node(nt, "ShaderNodeTexNoise", Scale=2.5, Detail=2.0)
    link(nt, tc.outputs["Object"], warp.inputs["Vector"])
    mixv = node(nt, "ShaderNodeMix", _data_type="VECTOR", Factor=0.22)
    link(nt, tc.outputs["Object"], mixv.inputs[4])
    link(nt, warp.outputs["Color"], mixv.inputs[5])
    jit = node(nt, "ShaderNodeTexNoise", Scale=40.0, Detail=0.0)
    link(nt, tc.outputs["Object"], jit.inputs["Vector"])
    mixv2 = node(nt, "ShaderNodeMix", _data_type="VECTOR", Factor=0.012)
    link(nt, mixv.outputs[1], mixv2.inputs[4])
    link(nt, jit.outputs["Color"], mixv2.inputs[5])
    vor = node(nt, "ShaderNodeTexVoronoi", _feature="DISTANCE_TO_EDGE", Scale=crack_scale)
    link(nt, mixv2.outputs[1], vor.inputs["Vector"])
    vor2 = node(nt, "ShaderNodeTexVoronoi", _feature="DISTANCE_TO_EDGE", Scale=crack_scale * 2.7)
    link(nt, mixv2.outputs[1], vor2.inputs["Vector"])
    # only some cell edges are cracked: break the network with low-frequency noise
    brk = node(nt, "ShaderNodeTexNoise", Scale=1.6, Detail=1.0)
    link(nt, tc.outputs["Object"], brk.inputs["Vector"])
    keep = node(nt, "ShaderNodeMapRange", **{"From Min": 0.47, "From Max": 0.56})
    link(nt, brk.outputs["Fac"], keep.inputs["Value"])
    brk2 = node(nt, "ShaderNodeTexNoise", Scale=4.0, Detail=1.0)
    link(nt, tc.outputs["Object"], brk2.inputs["Vector"])
    keep2 = node(nt, "ShaderNodeMapRange", **{"From Min": 0.55, "From Max": 0.62, "To Min": 0.0, "To Max": 0.6})
    link(nt, brk2.outputs["Fac"], keep2.inputs["Value"])

    def band(src, w, kmask):
        g = node(nt, "ShaderNodeMapRange", **{"From Min": 0.0, "From Max": w, "To Min": 1.0, "To Max": 0.0})
        link(nt, src, g.inputs["Value"])
        mm = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
        link(nt, g.outputs[0], mm.inputs[0])
        link(nt, kmask, mm.inputs[1])
        return mm.outputs[0]

    def mx(a, b):
        n = node(nt, "ShaderNodeMath", _operation="MAXIMUM")
        link(nt, a, n.inputs[0])
        link(nt, b, n.inputs[1])
        return n.outputs[0]

    groove = mx(band(vor.outputs["Distance"], crack_width, keep.outputs[0]),
                band(vor2.outputs["Distance"], crack_width * 0.5, keep2.outputs[0]))
    core = mx(band(vor.outputs["Distance"], crack_width * 0.3, keep.outputs[0]),
              band(vor2.outputs["Distance"], crack_width * 0.15, keep2.outputs[0]))
    grain = node(nt, "ShaderNodeTexNoise", Scale=38.0, Detail=4.0, Roughness=0.7)
    link(nt, tc.outputs["Object"], grain.inputs["Vector"])
    big = node(nt, "ShaderNodeTexNoise", Scale=3.0, Detail=3.0)
    link(nt, tc.outputs["Object"], big.inputs["Vector"])
    body = ramp(nt, [(0.2, col("#030403")), (0.55, col("#090D0A")), (0.92, mix_col("#1C241E", "green", 0.3))])
    bsum = node(nt, "ShaderNodeMix", _data_type="FLOAT", Factor=0.5)
    link(nt, grain.outputs["Fac"], bsum.inputs[2])
    link(nt, big.outputs["Fac"], bsum.inputs[3])
    link(nt, bsum.outputs[0], body.inputs[0])
    darken = node(nt, "ShaderNodeMix", _data_type="RGBA", B=(0, 0, 0, 1))
    link(nt, groove, darken.inputs["Factor"])
    link(nt, body.outputs[0], darken.inputs["A"])
    rough = node(nt, "ShaderNodeMapRange", **{"From Min": 0.35, "From Max": 0.65, "To Min": 0.32, "To Max": 0.85})
    link(nt, big.outputs["Fac"], rough.inputs["Value"])
    bsdf = principled(nt, spec=0.3)
    link(nt, darken.outputs[2], bsdf.inputs["Base Color"])
    link(nt, rough.outputs[0], bsdf.inputs["Roughness"])
    hsum = node(nt, "ShaderNodeMath", _operation="MULTIPLY_ADD")
    link(nt, grain.outputs["Fac"], hsum.inputs[0])
    hsum.inputs[1].default_value = 0.22
    link(nt, groove, hsum.inputs[2])
    hs = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    hs.inputs[1].default_value = 0.9
    link(nt, hsum.outputs[0], hs.inputs[0])
    fl = node(nt, "ShaderNodeTexNoise", Scale=9.0, Detail=0.0)
    link(nt, tc.outputs["Object"], fl.inputs["Vector"])
    flr = node(nt, "ShaderNodeMapRange", **{"From Min": 0.3, "From Max": 0.7, "To Min": 0.25, "To Max": 1.0})
    link(nt, fl.outputs["Fac"], flr.inputs["Value"])
    e1 = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    link(nt, core, e1.inputs[0])
    link(nt, flr.outputs[0], e1.inputs[1])
    edge_noise = node(nt, "ShaderNodeTexNoise", Scale=5.0, Detail=1.0)
    link(nt, tc.outputs["Object"], edge_noise.inputs["Vector"])
    return m, nt, out, {"albedo": darken.outputs[2], "rough": rough.outputs[0], "height": hs.outputs[0],
                        "core": e1.outputs[0], "edge": edge_noise.outputs["Fac"]}


STONE_SIZE = 4.0
HERO_CRACK = (0.0, 0.94)  # strongest crack junction of the baked map (object coords), found by analysing the core map


def bake_stone(res=8192, crack_scale=2.6, crack_width=0.006):
    """Bake the procedural stone once to image maps (cached in renders/cache)."""
    cache = os.path.join(ROOT, "renders", "cache")
    os.makedirs(cache, exist_ok=True)
    tag = f"stone_v3_{res}_{crack_scale}_{crack_width}"
    paths = {k: os.path.join(cache, f"{tag}_{k}." + ("exr" if k == "height" else "png"))
             for k in ("albedo", "rough", "height", "core", "edge")}
    if all(os.path.exists(p) for p in paths.values()):
        return paths
    sc = bpy.context.scene
    eng = sc.render.engine
    sc.render.engine = "CYCLES"
    ob = add_plane("StoneBake", STONE_SIZE, cuts=1)
    m, nt, out, ch = _stone_proc(crack_scale, crack_width)
    assign(ob, m)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    em = nt.nodes.new("ShaderNodeEmission")
    link(nt, em.outputs[0], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    nt.nodes.active = tex
    old = sc.cycles.samples
    sc.cycles.samples = 1
    for k, sock in ch.items():
        img = bpy.data.images.new(f"bake_{k}", res, res, alpha=False, float_buffer=(k == "height"))
        img.colorspace_settings.name = "sRGB" if k == "albedo" else "Non-Color"
        tex.image = img
        link(nt, sock, em.inputs["Color"])
        t0 = time.time()
        bpy.ops.object.bake(type="EMIT", margin=4)
        img.filepath_raw = paths[k]
        img.file_format = "OPEN_EXR" if k == "height" else "PNG"
        img.save()
        print(f"baked {k} in {time.time() - t0:.1f}s", flush=True)
    sc.cycles.samples = old
    bpy.data.objects.remove(ob)
    sc.render.engine = eng
    return paths


def _crack_halo(core_path, res=2048, radius=2.5):
    """Blurred, normalised copy of the crack core map (cached next to it)."""
    out = core_path.replace("_core.png", f"_halo{res}.png")
    if not os.path.exists(out):
        from PIL import Image, ImageFilter
        import numpy as np
        im = Image.open(core_path).convert("L").resize((res, res), Image.BOX)
        a = np.asarray(im.filter(ImageFilter.GaussianBlur(radius))).astype("float32")
        a = np.clip(a / max(1.0, np.percentile(a, 99.7)), 0, 1) ** 0.8
        Image.fromarray((a * 255).astype("uint8")).save(out)
    return out


def mat_stone(crack_scale=2.6, crack_width=0.006, res=8192, bright=False):
    """Matte black stone with fine, broken cracks leaking light (baked maps + live colour).

    handles: 'crack_str' (emission strength), 'heal' (Mapping scale of the gold->green radial
    mask: 1000 = all gold, smaller = green radius ~0.8/scale metres around 'heal_loc').
    Use on a plane of size STONE_SIZE made with add_plane (it has UVs).
    """
    paths = bake_stone(res, crack_scale, crack_width)
    m, nt, out = new_mat("Stone")
    tc = node(nt, "ShaderNodeTexCoord")
    imgs = {}
    for k, p in paths.items():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(p, check_existing=True)
        t.image.colorspace_settings.name = "sRGB" if k == "albedo" else "Non-Color"
        t.interpolation = "Cubic" if k == "height" else "Linear"
        link(nt, tc.outputs["UV"], t.inputs["Vector"])
        imgs[k] = t
    bsdf = principled(nt, spec=0.3)
    if bright:
        # bright look: same pattern, remapped to pale sage stone with dark dry grooves
        bw = node(nt, "ShaderNodeRGBToBW")
        link(nt, imgs["albedo"].outputs["Color"], bw.inputs[0])
        nrm = node(nt, "ShaderNodeMapRange", **{"From Min": 0.0004, "From Max": 0.0055})
        link(nt, bw.outputs[0], nrm.inputs["Value"])
        rb = ramp(nt, [(0.0, col("#141A12")), (0.18, col("#3E4E39")), (0.55, col("#7E9472")),
                       (1.0, col("#A4B794"))])
        link(nt, nrm.outputs[0], rb.inputs[0])
        # weathered dark band along every crack, from a blurred copy of the crack core
        ht = nt.nodes.new("ShaderNodeTexImage")
        ht.image = bpy.data.images.load(_crack_halo(paths["core"]), check_existing=True)
        ht.image.colorspace_settings.name = "Non-Color"
        link(nt, tc.outputs["UV"], ht.inputs["Vector"])
        halo = ht.outputs["Color"]
        dark = node(nt, "ShaderNodeMapRange", **{"From Min": 0.0, "From Max": 0.35, "To Min": 1.0, "To Max": 0.18})
        link(nt, halo, dark.inputs["Value"])
        mulc = node(nt, "ShaderNodeMix", _data_type="RGBA", _blend_type="MULTIPLY", Factor=1.0)
        link(nt, rb.outputs[0], mulc.inputs[6])
        link(nt, dark.outputs[0], mulc.inputs[7])
        link(nt, mulc.outputs[2], bsdf.inputs["Base Color"])
    else:
        link(nt, imgs["albedo"].outputs["Color"], bsdf.inputs["Base Color"])
    link(nt, imgs["rough"].outputs["Color"], bsdf.inputs["Roughness"])
    neg = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    neg.inputs[1].default_value = -1.0
    link(nt, imgs["height"].outputs["Color"], neg.inputs[0])
    bump = node(nt, "ShaderNodeBump", Strength=0.7, Distance=0.006)
    link(nt, neg.outputs[0], bump.inputs["Height"])
    link(nt, bump.outputs[0], bsdf.inputs["Normal"])
    # crack light colour: gold, turning green inside the growing radial mask
    grad_map = node(nt, "ShaderNodeMapping", Scale=(1000.0, 1000.0, 1000.0))
    hc = node(nt, "ShaderNodeVectorMath", _operation="SUBTRACT")
    link(nt, tc.outputs["Object"], hc.inputs[0])
    link(nt, hc.outputs[0], grad_map.inputs["Vector"])
    grad = node(nt, "ShaderNodeTexGradient", _gradient_type="SPHERICAL")
    link(nt, grad_map.outputs[0], grad.inputs["Vector"])
    en = node(nt, "ShaderNodeMath", _operation="MULTIPLY_ADD")
    link(nt, imgs["edge"].outputs["Color"], en.inputs[0])
    en.inputs[1].default_value = 0.3
    en.inputs[2].default_value = -0.15
    gsum = node(nt, "ShaderNodeMath", _operation="ADD")
    link(nt, grad.outputs["Fac"], gsum.inputs[0])
    link(nt, en.outputs[0], gsum.inputs[1])
    heal = node(nt, "ShaderNodeMapRange", **{"From Min": 0.05, "From Max": 0.25})
    link(nt, gsum.outputs[0], heal.inputs["Value"])
    ccol = node(nt, "ShaderNodeMix", _data_type="RGBA", A=col("gold"), B=col("lime"))
    link(nt, heal.outputs[0], ccol.inputs["Factor"])
    estr = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    estr.inputs[1].default_value = 3.0
    if bright:
        # soft light bleeding out of the crack, so the cracks read at phone size
        hsum = node(nt, "ShaderNodeMath", _operation="MULTIPLY_ADD")
        link(nt, halo, hsum.inputs[0])
        hsum.inputs[1].default_value = 0.05
        link(nt, imgs["core"].outputs["Color"], hsum.inputs[2])
        link(nt, hsum.outputs[0], estr.inputs[0])
    else:
        link(nt, imgs["core"].outputs["Color"], estr.inputs[0])
    link(nt, ccol.outputs[2], bsdf.inputs["Emission Color"])
    link(nt, estr.outputs[0], bsdf.inputs["Emission Strength"])
    link(nt, bsdf.outputs[0], out.inputs["Surface"])
    return m, {"crack_str": estr.inputs[1], "heal": grad_map.inputs["Scale"], "heal_center": hc.inputs[1]}


def mat_gel(emit=1.5, name="Gel", vol_density=18.0, vol_glow=9.0):
    """Clear lime gel: glassy surface + tinted volume that glows from inside.

    'emit' is the animated strength (0.5 -> 3). It drives the volume emission, so thick gel
    glows more than thin gel (the 'glow from within' look), plus a faint surface core glow.
    """
    m, nt, out = new_mat(name)
    p = principled(nt, base=mix_col("#FFFFFF", "lime", 0.35), rough=0.025, ior=1.36, trans=1.0,
                   emit=col("lime"), emit_str=0.0, coat=0.0)
    lw = node(nt, "ShaderNodeLayerWeight", Blend=0.35)
    inv = node(nt, "ShaderNodeMapRange", **{"From Min": 0.0, "From Max": 1.0, "To Min": 0.06, "To Max": 0.0})
    link(nt, lw.outputs["Facing"], inv.inputs["Value"])
    mul = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    mul.inputs[1].default_value = emit
    link(nt, inv.outputs[0], mul.inputs[0])
    link(nt, mul.outputs[0], p.inputs["Emission Strength"])
    link(nt, p.outputs[0], out.inputs["Surface"])
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = col("lime")
    vol.inputs["Density"].default_value = 0.0
    vol.inputs["Absorption Color"].default_value = mix_col("lime", "green", 0.2)
    vol.inputs["Emission Color"].default_value = col("lime")
    ab = nt.nodes.new("ShaderNodeVolumeAbsorption")
    ab.inputs["Color"].default_value = mix_col("lime", "green", 0.25)
    ab.inputs["Density"].default_value = vol_density
    ve = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    ve.inputs[1].default_value = vol_glow
    val = node(nt, "ShaderNodeValue")
    val.outputs[0].default_value = emit
    link(nt, val.outputs[0], ve.inputs[0])
    link(nt, ve.outputs[0], vol.inputs["Emission Strength"])
    addv = nt.nodes.new("ShaderNodeAddShader")
    link(nt, ab.outputs[0], addv.inputs[0])
    link(nt, vol.outputs[0], addv.inputs[1])
    link(nt, addv.outputs[0], out.inputs["Volume"])
    # one animated value drives both glows
    link(nt, val.outputs[0], mul.inputs[1])
    return m, {"emit": val.outputs[0]}


def mat_gel_bead(emit=0.5, name="GelBead"):
    """Small blob of lime gel: soft-glossy, partly see-through, lit from inside.
    A full-transmission sphere against a bright backdrop renders as a white ring, so this one is
    mostly subsurface + a little transmission, with a facing-weighted inner glow ('emit' handle)."""
    m, nt, out = new_mat(name)
    p = principled(nt, base=mix_col("lime", "green", 0.12), rough=0.06, ior=1.36, trans=0.35, sss=0.8,
                   sss_radius=(0.6, 1.0, 0.2), sss_scale=0.01, coat=1.0, coat_rough=0.02, emit=col("lime"),
                   spec=0.6)
    lw = node(nt, "ShaderNodeLayerWeight", Blend=0.5)
    fac = node(nt, "ShaderNodeMapRange", **{"From Min": 0.0, "From Max": 1.0, "To Min": 0.9, "To Max": 0.05})
    link(nt, lw.outputs["Facing"], fac.inputs["Value"])
    val = node(nt, "ShaderNodeValue")
    val.outputs[0].default_value = emit
    mul = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    link(nt, fac.outputs[0], mul.inputs[0])
    link(nt, val.outputs[0], mul.inputs[1])
    link(nt, mul.outputs[0], p.inputs["Emission Strength"])
    link(nt, p.outputs[0], out.inputs["Surface"])
    return m, {"emit": val.outputs[0]}


def mat_glass(name="Glass", tint=0.06):
    m, nt, out = new_mat(name)
    p = principled(nt, base=mix_col("#FFFFFF", "lime", tint), rough=0.015, ior=1.5, trans=1.0)
    link(nt, p.outputs[0], out.inputs["Surface"])
    return m, {"bsdf": p}


def mat_gold(name="Gold", emboss=True):
    m, nt, out = new_mat(name)
    p = principled(nt, base=col("gold"), metal=1.0, rough=0.22)
    tc = node(nt, "ShaderNodeTexCoord")
    scratch = node(nt, "ShaderNodeTexNoise", Scale=180.0, Detail=2.0)
    link(nt, tc.outputs["Object"], scratch.inputs["Vector"])
    rr = node(nt, "ShaderNodeMapRange", **{"To Min": 0.12, "To Max": 0.2})
    link(nt, scratch.outputs["Fac"], rr.inputs["Value"])
    link(nt, rr.outputs[0], p.inputs["Roughness"])
    if emboss:
        # concentric embossed rings + leaf ring on the lid top (object space, lid centred at origin)
        wave = node(nt, "ShaderNodeTexWave", _wave_type="RINGS", Scale=9.0, Distortion=0.0, Detail=0.0)
        link(nt, tc.outputs["Object"], wave.inputs["Vector"])
        sharp = node(nt, "ShaderNodeMapRange", **{"From Min": 0.75, "From Max": 0.95})
        link(nt, wave.outputs["Fac"], sharp.inputs["Value"])
        geo = node(nt, "ShaderNodeNewGeometry")
        sepn = node(nt, "ShaderNodeSeparateXYZ")
        link(nt, geo.outputs["Normal"], sepn.inputs[0])
        top = node(nt, "ShaderNodeMapRange", **{"From Min": 0.85, "From Max": 0.95})
        link(nt, sepn.outputs["Z"], top.inputs["Value"])
        msk = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
        link(nt, sharp.outputs[0], msk.inputs[0])
        link(nt, top.outputs[0], msk.inputs[1])
        bump = node(nt, "ShaderNodeBump", Strength=0.35, Distance=0.02)
        link(nt, msk.outputs[0], bump.inputs["Height"])
        link(nt, bump.outputs[0], p.inputs["Normal"])
    link(nt, p.outputs[0], out.inputs["Surface"])
    return m


def mat_mirror_floor(name="MirrorFloor", rough=0.05):
    m, nt, out = new_mat(name)
    p = principled(nt, base=col("void"), rough=rough, spec=0.9, coat=1.0, coat_rough=0.02)
    link(nt, p.outputs[0], out.inputs["Surface"])
    return m


def mat_slate(name="WetSlate"):
    m, nt, out = new_mat(name)
    tc = node(nt, "ShaderNodeTexCoord")
    n1 = node(nt, "ShaderNodeTexNoise", Scale=4.0, Detail=12.0, Roughness=0.65)
    link(nt, tc.outputs["Object"], n1.inputs["Vector"])
    strata = node(nt, "ShaderNodeTexWave", _wave_type="BANDS", Scale=3.0, Distortion=9.0, Detail=6.0)
    link(nt, tc.outputs["Object"], strata.inputs["Vector"])
    mixf = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    link(nt, n1.outputs["Fac"], mixf.inputs[0])
    link(nt, strata.outputs["Fac"], mixf.inputs[1])
    body = ramp(nt, [(0.1, col("#020302")), (0.5, mix_col("void", "green", 0.45))])
    link(nt, mixf.outputs[0], body.inputs[0])
    rr = node(nt, "ShaderNodeMapRange", **{"To Min": 0.08, "To Max": 0.35})
    link(nt, n1.outputs["Fac"], rr.inputs["Value"])
    p = principled(nt, spec=0.6)
    link(nt, body.outputs[0], p.inputs["Base Color"])
    link(nt, rr.outputs[0], p.inputs["Roughness"])
    bump = node(nt, "ShaderNodeBump", Strength=0.4, Distance=0.05)
    link(nt, mixf.outputs[0], bump.inputs["Height"])
    link(nt, bump.outputs[0], p.inputs["Normal"])
    link(nt, p.outputs[0], out.inputs["Surface"])
    return m


def mat_water(name="WaterLayer", centre=(0, 0)):
    """Thin water film with concentric ripples; returns the phase socket to animate."""
    m, nt, out = new_mat(name)
    p = principled(nt, base=(1, 1, 1, 1), rough=0.01, ior=1.33, trans=1.0)
    tc = node(nt, "ShaderNodeTexCoord")
    mp = node(nt, "ShaderNodeMapping", Location=(-centre[0], -centre[1], 0))
    link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    wave = node(nt, "ShaderNodeTexWave", _wave_type="RINGS", Scale=2.2, Distortion=0.6, Detail=1.0)
    link(nt, mp.outputs[0], wave.inputs["Vector"])
    # fade ripples with distance
    grad = node(nt, "ShaderNodeTexGradient", _gradient_type="SPHERICAL")
    mp2 = node(nt, "ShaderNodeMapping", Scale=(0.28, 0.28, 0.28))
    link(nt, mp.outputs[0], mp2.inputs["Vector"])
    link(nt, mp2.outputs[0], grad.inputs["Vector"])
    fade = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    link(nt, wave.outputs["Fac"], fade.inputs[0])
    link(nt, grad.outputs["Fac"], fade.inputs[1])
    bump = node(nt, "ShaderNodeBump", Strength=0.22, Distance=0.02)
    link(nt, fade.outputs[0], bump.inputs["Height"])
    link(nt, bump.outputs[0], p.inputs["Normal"])
    link(nt, p.outputs[0], out.inputs["Surface"])
    return m, {"phase": wave.inputs["Phase Offset"]}


def mat_leaf(name="AloeLeaf", glow=0.6, frost=False):
    """Waxy aloe skin with pale speckles and an inner lime glow (animated 'glow')."""
    m, nt, out = new_mat(name)
    tc = node(nt, "ShaderNodeTexCoord")
    # pale aloe speckles, stretched along the leaf (leaf length is local Y)
    mp = node(nt, "ShaderNodeMapping", Scale=(1.0, 0.35, 1.0))
    link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    vor = node(nt, "ShaderNodeTexVoronoi", Scale=26.0, Randomness=1.0)
    link(nt, mp.outputs[0], vor.inputs["Vector"])
    spots = node(nt, "ShaderNodeMapRange", **{"From Min": 0.12, "From Max": 0.05})
    link(nt, vor.outputs["Distance"], spots.inputs["Value"])
    n = node(nt, "ShaderNodeTexNoise", Scale=5.0, Detail=6.0)
    link(nt, tc.outputs["Object"], n.inputs["Vector"])
    skin = ramp(nt, [(0.3, mix_col("green", "#000000", 0.35)), (0.7, mix_col("green", "lime", 0.12))])
    link(nt, n.outputs["Fac"], skin.inputs[0])
    spotcol = node(nt, "ShaderNodeMix", _data_type="RGBA", B=mix_col("green", "#C8D8B0", 0.35))
    link(nt, spots.outputs[0], spotcol.inputs["Factor"])
    link(nt, skin.outputs[0], spotcol.inputs["A"])
    base = spotcol.outputs[2]
    p = principled(nt, rough=0.34, sss=0.3, sss_radius=(0.12, 0.5, 0.06), sss_scale=0.02, coat=0.5,
                   coat_rough=0.12, emit=col("lime"))
    link(nt, base, p.inputs["Base Color"])
    # inner glow: strong where the leaf is thick and faces the camera
    lw = node(nt, "ShaderNodeLayerWeight", Blend=0.45)
    inv = node(nt, "ShaderNodeMapRange", **{"From Min": 0.0, "From Max": 1.0, "To Min": 1.0, "To Max": 0.0})
    link(nt, lw.outputs["Facing"], inv.inputs["Value"])
    pw = node(nt, "ShaderNodeMath", _operation="POWER")
    pw.inputs[1].default_value = 2.2
    link(nt, inv.outputs[0], pw.inputs[0])
    pws = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    pws.inputs[1].default_value = 0.12  # animated 'glow' (0.5 -> 3) scaled into a believable inner glow
    link(nt, pw.outputs[0], pws.inputs[0])
    gl = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    gl.inputs[1].default_value = glow
    link(nt, pws.outputs[0], gl.inputs[0])
    link(nt, gl.outputs[0], p.inputs["Emission Strength"])
    bump = node(nt, "ShaderNodeBump", Strength=0.12, Distance=0.01)
    link(nt, n.outputs["Fac"], bump.inputs["Height"])
    shader_out = p.outputs[0]
    handles = {"glow": gl.inputs[1]}
    if frost:
        fn = node(nt, "ShaderNodeTexNoise", Scale=60.0, Detail=12.0, Roughness=0.8)
        link(nt, tc.outputs["Object"], fn.inputs["Vector"])
        cov = node(nt, "ShaderNodeMath", _operation="SUBTRACT")
        link(nt, fn.outputs["Fac"], cov.inputs[0])
        cov.inputs[1].default_value = 1.0  # animated: 1.0 = no frost, 0.3 = heavy frost
        fmask = node(nt, "ShaderNodeMapRange", **{"From Min": 0.0, "From Max": 0.12})
        link(nt, cov.outputs[0], fmask.inputs["Value"])
        fp = principled(nt, base=col("ice"), rough=0.55, sss=0.3, sss_radius=(0.5, 0.7, 1.0), sss_scale=0.02,
                        emit=col("ice"), emit_str=0.05)
        fb = node(nt, "ShaderNodeBump", Strength=0.6, Distance=0.004)
        link(nt, fn.outputs["Fac"], fb.inputs["Height"])
        link(nt, fb.outputs[0], fp.inputs["Normal"])
        mix = nt.nodes.new("ShaderNodeMixShader")
        link(nt, fmask.outputs[0], mix.inputs[0])
        link(nt, p.outputs[0], mix.inputs[1])
        link(nt, fp.outputs[0], mix.inputs[2])
        shader_out = mix.outputs[0]
        handles["frost"] = cov.inputs[1]
    link(nt, bump.outputs[0], p.inputs["Normal"])
    link(nt, shader_out, out.inputs["Surface"])
    return m, handles


def mat_emit(name, color, strength):
    m, nt, out = new_mat(name)
    e = node(nt, "ShaderNodeEmission", Color=col(color) if isinstance(color, str) else color, Strength=strength)
    link(nt, e.outputs[0], out.inputs["Surface"])
    return m, {"color": e.inputs["Color"], "strength": e.inputs["Strength"]}


def mat_soft_disc(name, color, strength):
    """Emissive disc with a soft radial falloff (the 'moon' and studio glows)."""
    m, nt, out = new_mat(name)
    tc = node(nt, "ShaderNodeTexCoord")
    grad = node(nt, "ShaderNodeTexGradient", _gradient_type="SPHERICAL")
    link(nt, tc.outputs["Object"], grad.inputs["Vector"])
    r = ramp(nt, [(0.0, (0, 0, 0, 1)), (0.4, (1, 1, 1, 1)), (1.0, (1, 1, 1, 1))])
    link(nt, grad.outputs["Fac"], r.inputs[0])
    e = node(nt, "ShaderNodeEmission", Color=col(color), Strength=strength)
    mul = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    mul.inputs[1].default_value = strength
    link(nt, r.outputs[0], mul.inputs[0])
    link(nt, mul.outputs[0], e.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    link(nt, r.outputs[0], mix.inputs[0])
    link(nt, tr.outputs[0], mix.inputs[1])
    link(nt, e.outputs[0], mix.inputs[2])
    link(nt, mix.outputs[0], out.inputs["Surface"])
    return m, {"color": e.inputs["Color"], "strength": mul.inputs[1]}


def mat_particle(name, color, emit=0.4):
    m, nt, out = new_mat(name)
    p = principled(nt, base=col(color), rough=0.05, trans=0.9, ior=1.33, emit=col(color), emit_str=emit)
    link(nt, p.outputs[0], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------- objects
def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def add_plane(name, size, loc=(0, 0, 0), cuts=0):
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_grid(bm, x_segments=max(1, cuts), y_segments=max(1, cuts), size=size / 2, calc_uvs=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    return ob


def add_cube(name, size, loc=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.scale = size if isinstance(size, (tuple, list)) else (size, size, size)
    return ob


def add_uv_sphere(name, r, loc=(0, 0, 0), seg=32, rings=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    smooth(ob)
    return ob


def add_disc(name, r, loc=(0, 0, 0), rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def subsurf(obj, levels=2):
    m = obj.modifiers.new("Subsurf", "SUBSURF")
    m.levels = levels
    m.render_levels = levels
    return m


def lathe(name, profile, segments=96):
    """Revolve a list of (radius, z) points around Z into a closed-ish surface."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        ring = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((a[i], a[j], b[j], b[i]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    smooth(ob)
    return ob


def aloe_leaf(name, length=1.0, width=0.16, thick=0.07, bend=0.18, teeth=22, tooth=0.012, seed=1,
              cut=0.0):
    """Procedural aloe vera leaf along +Y with a concave top, a keel and serrated edges.

    cut > 0 trims the tip and leaves a flat cut face (shows the gel inside).
    """
    rnd = random.Random(seed)
    nu, nv = 90, 28
    t_end = 1.0 - cut
    bm = bmesh.new()
    rings = []
    for i in range(nu + 1):
        t = t_end * i / nu
        w = width * (1 - t ** 1.7) ** 0.9 * (0.75 + 0.25 * math.sin(math.pi * min(1, t * 2.2 + 0.2)))
        h = thick * (1 - t ** 1.3) ** 0.8
        y = t * length
        zc = bend * (t ** 2) * length
        ring = []
        for j in range(nv):
            a = 2 * math.pi * j / nv
            ca, sa = math.cos(a), math.sin(a)
            x = w * ca
            edge = abs(ca) ** 6
            ph = (t * teeth) % 1.0
            tt = max(0.0, 1.0 - ph * 3.0) * tooth * (1 - t) * edge
            x += math.copysign(tt, ca)
            if sa >= 0:  # top: slightly concave channel
                z = h * 0.45 * sa - h * 0.25 * (1 - abs(ca)) ** 2
            else:  # bottom: rounded keel
                z = h * sa * (1.0 - 0.25 * edge)
            ring.append(bm.verts.new((x, y, z + zc)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for j in range(nv):
            k = (j + 1) % nv
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bm.faces.new(list(reversed(rings[0])))
    if cut > 0:
        bm.faces.new(rings[-1])
    else:
        tip = bm.verts.new((0, length, bend * length + 0.002))
        for j in range(nv):
            k = (j + 1) % nv
            bm.faces.new((rings[-1][j], rings[-1][k], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    smooth(ob)
    subsurf(ob, 1)
    return ob


def jar(name="Jar", r=0.42, h=0.46, lid_h=0.16, mats=None):
    """Thick glass jar, gel fill with a soft swirl top, gold lid. Base at z=0."""
    glass = lathe(name + "_glass", [
        (0.0, 0.0), (r * 0.82, 0.0), (r * 0.97, 0.015), (r, 0.06), (r, h - 0.04), (r * 0.97, h - 0.01),
        (r * 0.9, h), (r * 0.9, h + 0.03),
        (r * 0.84, h + 0.03), (r * 0.84, h - 0.02), (r * 0.9, h - 0.06), (r * 0.9, 0.08), (r * 0.8, 0.06),
        (0.0, 0.06)])
    gel = lathe(name + "_gel", [
        (0.0, 0.065), (r * 0.79, 0.065), (r * 0.885, 0.09), (r * 0.885, h - 0.1), (r * 0.8, h - 0.06),
        (r * 0.5, h - 0.045), (r * 0.25, h - 0.025), (r * 0.06, h - 0.0), (0.0, h + 0.01)])
    lid = lathe(name + "_lid", [
        (r * 0.86, h + 0.005), (r * 1.02, h + 0.005), (r * 1.04, h + 0.02), (r * 1.04, h + lid_h - 0.025),
        (r * 1.01, h + lid_h), (r * 0.6, h + lid_h + 0.004), (0.0, h + lid_h + 0.006)])
    for o in (glass, gel, lid):
        subsurf(o, 1)
    if mats:
        assign(glass, mats["glass"])
        assign(gel, mats["gel"])
        assign(lid, mats["gold"])
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    for o in (glass, gel, lid):
        o.parent = root
    return root, {"glass": glass, "gel": gel, "lid": lid}


# ---------------------------------------------------------------- atmosphere / light
def mist_cube(size, loc=(0, 0, 0), density=0.03, color="#9FB8A8", aniso=0.55, job=None, drift=(0.0015, 0.0008, 0.0004),
              floor_bias=None):
    """One volumetric mist cube: Principled Volume, noise breakup drifting slowly.

    floor_bias = (z0, z1): density fades from full at z0 to zero at z1 (ground mist).
    """
    ob = add_cube("Mist", (size[0] / 2, size[1] / 2, size[2] / 2), loc)
    m, nt, out = new_mat("MistVol")
    tc = node(nt, "ShaderNodeTexCoord")
    mp = node(nt, "ShaderNodeMapping")
    link(nt, tc.outputs["Generated"], mp.inputs["Vector"])
    nz = node(nt, "ShaderNodeTexNoise", Scale=2.2, Detail=3.0, Roughness=0.55)
    link(nt, mp.outputs[0], nz.inputs["Vector"])
    shape = node(nt, "ShaderNodeMapRange", **{"From Min": 0.35, "From Max": 0.75, "To Min": 0.25, "To Max": 1.0})
    link(nt, nz.outputs["Fac"], shape.inputs["Value"])
    dens = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    dens.inputs[1].default_value = density
    link(nt, shape.outputs[0], dens.inputs[0])
    dens_out = dens.outputs[0]
    if floor_bias:
        sep = node(nt, "ShaderNodeSeparateXYZ")
        link(nt, tc.outputs["Object"], sep.inputs[0])
        # object coords of a cube scaled by size/2 range -1..1; map world z through object z
        zr = node(nt, "ShaderNodeMapRange", **{"From Min": floor_bias[0], "From Max": floor_bias[1],
                                                 "To Min": 1.0, "To Max": 0.0})
        link(nt, sep.outputs["Z"], zr.inputs["Value"])
        mul2 = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
        link(nt, dens.outputs[0], mul2.inputs[0])
        link(nt, zr.outputs[0], mul2.inputs[1])
        dens_out = mul2.outputs[0]
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = col(color)
    vol.inputs["Anisotropy"].default_value = aniso
    link(nt, dens_out, vol.inputs["Density"])
    link(nt, vol.outputs[0], out.inputs["Volume"])
    assign(ob, m)
    ob.visible_shadow = False
    if job:
        loc_sock = mp.inputs["Location"]
        for f in (1, job.frames):
            loc_sock.default_value = (drift[0] * f, drift[1] * f, drift[2] * f)
            loc_sock.keyframe_insert("default_value", frame=f)
    return ob, {"density": dens.inputs[1]}


def area_light(name, loc, target, size=1.0, size_y=None, energy=200, color="#FFFFFF", shape="RECTANGLE"):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.shape = shape
    ld.size = size
    ld.size_y = size_y or size
    ld.color = col(color)[:3]
    ob = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


def spot_light(name, loc, target, energy=800, angle=35, blend=0.6, color="#FFF6E8", radius=0.15):
    ld = bpy.data.lights.new(name, "SPOT")
    ld.energy = energy
    ld.spot_size = math.radians(angle)
    ld.spot_blend = blend
    ld.color = col(color)[:3]
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


def rim_and_top(subject=(0, 0, 0), rim_energy=350, top_energy=600, rim_color=None, top=True,
                rim_loc=None, top_loc=None):
    """The shared rig: strong green-tinted rim area light behind + one top spotlight."""
    s = Vector(subject)
    rim = area_light("Rim", rim_loc or (s + Vector((0.2, 3.0, 1.2))), s, size=1.6, size_y=2.4,
                     energy=rim_energy, color=rim_color or mix_col("#FFFFFF", "lime", 0.35))
    sp = None
    if top:
        sp = spot_light("TopSpot", top_loc or (s + Vector((0.0, -0.4, 4.0))), s, energy=top_energy)
    return rim, sp


def hide_light(ob, camera=True, glossy=True):
    """Keep a light's effect but hide its shape from the camera and/or from reflections."""
    ob.visible_camera = not camera
    ob.visible_glossy = not glossy
    return ob


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def particles(name, count, box_min, box_max, radius=0.004, mat=None, seed=7, job=None, drift=(0, 0, 0.0004),
              sway=0.0):
    """Tiny light-catching droplets/specks: one instanced sphere on N random verts.

    drift is metres per frame for the whole cloud; sway adds a slow sideways sine.
    """
    rnd = random.Random(seed)
    me = bpy.data.meshes.new(name + "_pts")
    pts = []
    for _ in range(count):
        pts.append(tuple(rnd.uniform(box_min[i], box_max[i]) for i in range(3)))
    me.from_pydata(pts, [], [])
    holder = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(holder)
    holder.instance_type = "VERTS"
    holder.show_instancer_for_render = False
    drop = add_uv_sphere(name + "_drop", radius, seg=10, rings=6)
    drop.parent = holder
    if mat:
        assign(drop, mat)
    if job:
        key_each(holder, "location", lambda f: drift[0] * f + sway * math.sin(f / 40.0), 1, job.frames, index=0, step=3)
        key_each(holder, "location", lambda f: drift[1] * f, 1, job.frames, index=1, step=3)
        key_each(holder, "location", lambda f: drift[2] * f + sway * 0.5 * math.cos(f / 53.0), 1, job.frames, index=2,
                 step=3)
    return holder


def camera(name="Cam", loc=(0, -3, 1), target=(0, 0, 0), lens=60, fstop=2.8, focus=None, shift=(0.0, 0.0)):
    """shift_x = -0.167 puts the tracked subject on the right third line, +0.167 on the left third."""
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_fit = "HORIZONTAL"
    cd.sensor_width = 36.0  # full-frame 36 mm on the long (horizontal) side
    cd.shift_x, cd.shift_y = shift
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cd.dof.aperture_blades = 7
    cd.clip_start = 0.01
    ob = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    if focus is not None:
        if isinstance(focus, bpy.types.Object):
            cd.dof.focus_object = focus
        else:
            cd.dof.focus_distance = focus
    bpy.context.scene.camera = ob
    return ob


def target_empty(name, loc):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    return e


def track_to(ob, target_obj):
    c = ob.constraints.new("TRACK_TO")
    c.target = target_obj
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return c


def animate_camera(cam, job, path_fn, step=1):
    """path_fn(u) -> (x, y, z), u = smoothed 0..1 over the scene incl. handles (slow, steady)."""
    n = job.frames
    for f in list(range(1, n + 1, step)) + [n]:
        u = (f - 1) / (n - 1)
        cam.location = path_fn(u)
        cam.keyframe_insert("location", frame=f)


def fg_leaf(cam_loc, target, side=1, dist=0.35, seed=11, scale=0.6, glow=0.15):
    """Blurred foreground aloe leaf at the edge of frame, between camera and subject."""
    leaf = aloe_leaf("FgLeaf", length=1.0, width=0.17, thick=0.07, bend=0.15, seed=seed)
    m, _ = mat_leaf("FgLeafMat", glow=glow)
    assign(leaf, m)
    c, t = Vector(cam_loc), Vector(target)
    d = (t - c).normalized()
    right = d.cross(Vector((0, 0, 1))).normalized()
    leaf.location = c + d * dist + right * side * 0.12 * (dist / 0.35) + Vector((0, 0, -0.22 * dist / 0.35))
    leaf.rotation_euler = (math.radians(-60), math.radians(side * 25), math.radians(side * 70))
    leaf.scale = (scale, scale, scale)
    return leaf


# ---------------------------------------------------------------- extra helpers
def dissolve(mat, height=0.64, edge=0.035, edge_strength=12.0):
    """Make a material 'form' from bottom to top through noise, with a glowing lime edge.

    Returns the threshold socket: 0 = invisible, 1.05 = fully formed.
    """
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    src = out.inputs["Surface"].links[0].from_socket
    tc = node(nt, "ShaderNodeTexCoord")
    sep = node(nt, "ShaderNodeSeparateXYZ")
    link(nt, tc.outputs["Object"], sep.inputs[0])
    nz = node(nt, "ShaderNodeTexNoise", Scale=9.0, Detail=3.0)
    link(nt, tc.outputs["Object"], nz.inputs["Vector"])
    zn = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    zn.inputs[1].default_value = 0.7 / height
    link(nt, sep.outputs["Z"], zn.inputs[0])
    v = node(nt, "ShaderNodeMath", _operation="MULTIPLY_ADD")
    link(nt, nz.outputs["Fac"], v.inputs[0])
    v.inputs[1].default_value = 0.3
    link(nt, zn.outputs[0], v.inputs[2])
    thr = node(nt, "ShaderNodeValue")
    thr.outputs[0].default_value = 0.0
    d = node(nt, "ShaderNodeMath", _operation="SUBTRACT")
    link(nt, thr.outputs[0], d.inputs[0])
    link(nt, v.outputs[0], d.inputs[1])
    vis = node(nt, "ShaderNodeMath", _operation="GREATER_THAN")
    vis.inputs[1].default_value = 0.0
    link(nt, d.outputs[0], vis.inputs[0])
    band = node(nt, "ShaderNodeMapRange", **{"From Min": 0.0, "From Max": edge, "To Min": 1.0, "To Max": 0.0})
    link(nt, d.outputs[0], band.inputs["Value"])
    bandv = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    link(nt, band.outputs[0], bandv.inputs[0])
    link(nt, vis.outputs[0], bandv.inputs[1])
    em = node(nt, "ShaderNodeEmission", Color=col("lime"))
    es = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
    es.inputs[1].default_value = edge_strength
    link(nt, bandv.outputs[0], es.inputs[0])
    link(nt, es.outputs[0], em.inputs["Strength"])
    add = nt.nodes.new("ShaderNodeAddShader")
    link(nt, src, add.inputs[0])
    link(nt, em.outputs[0], add.inputs[1])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    link(nt, vis.outputs[0], mix.inputs[0])
    link(nt, tr.outputs[0], mix.inputs[1])
    link(nt, add.outputs[0], mix.inputs[2])
    link(nt, mix.outputs[0], out.inputs["Surface"])
    return thr.outputs[0]


def rosette(name, n=3, length=0.45, mat=None, seed=3, spread=22, cut_first=0.0):
    """A small aloe rosette: n leaves rising from one point, fanning out. Root at origin, up = +Z."""
    rnd = random.Random(seed)
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    leaves = []
    for i in range(n):
        L = length * rnd.uniform(0.75, 1.0) if i else length
        lf = aloe_leaf(f"{name}_leaf{i}", length=L, width=L * 0.17, thick=L * 0.075, bend=0.12 + 0.1 * i,
                       teeth=20, tooth=L * 0.012, seed=seed + i, cut=cut_first if i == 0 else 0.0)
        if mat:
            assign(lf, mat)
        ang = (i - (n - 1) / 2) * spread + rnd.uniform(-6, 6)
        # stand the leaf up (+Y -> +Z), turn it around Z, tilt it outward
        # stand up (X), fan out sideways (Y), small turn so each leaf catches light differently (Z)
        lf.rotation_euler = (math.radians(90 + rnd.uniform(-8, 4)), math.radians(ang), math.radians(rnd.uniform(-15, 15)))
        lf.parent = root
        leaves.append(lf)
    return root, leaves


def soft_backdrop(name, loc, size, color, strength, rot=(math.radians(90), 0, 0)):
    """Large emissive disc with a soft falloff, used as a defocused light circle or tinted background."""
    d = add_disc(name, 1.0, loc=loc, rot=rot)
    d.scale = (size, size, size)
    m, h = mat_soft_disc(name + "Mat", color, strength)
    assign(d, m)
    d.visible_shadow = False
    d.visible_diffuse = False
    d.visible_glossy = False
    return d, h


# =============================================================== BRIGHT LOOK
# Client reference (Dec 2026): bright, airy sage-green studio; product on a podium with a crown
# water splash, flying leaves/droplets, wet glossy floor with reflection, blurred foreground leaf.
# Same story arc. Palette: sage tints of the deep green (60), lime gel (30), gold (10).

def mat_water_drop(name="Water"):
    m, nt, out = new_mat(name)
    p = principled(nt, base=(1, 1, 1, 1), rough=0.0, ior=1.33, trans=1.0)
    link(nt, p.outputs[0], out.inputs["Surface"])
    return m


def mat_matte(name, color, rough=0.45, coat=0.0):
    m, nt, out = new_mat(name)
    p = principled(nt, base=col(color), rough=rough, coat=coat, coat_rough=0.05)
    link(nt, p.outputs[0], out.inputs["Surface"])
    return m


def mat_wet_floor(name="WetFloor", color="sage", ripple_centre=(0, 0)):
    """Glossy sage floor under a thin water film: mirror-like reflection + soft ripples."""
    m, nt, out = new_mat(name)
    p = principled(nt, base=col(color), rough=0.05, coat=1.0, coat_rough=0.0, spec=0.7)
    tc = node(nt, "ShaderNodeTexCoord")
    mp = node(nt, "ShaderNodeMapping", Location=(-ripple_centre[0], -ripple_centre[1], 0))
    link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    wave = node(nt, "ShaderNodeTexWave", _wave_type="RINGS", Scale=6.0, Distortion=0.8, Detail=1.0)
    link(nt, mp.outputs[0], wave.inputs["Vector"])
    nz = node(nt, "ShaderNodeTexNoise", Scale=3.0, Detail=2.0)
    link(nt, tc.outputs["Object"], nz.inputs["Vector"])
    h = node(nt, "ShaderNodeMath", _operation="MULTIPLY_ADD")
    link(nt, wave.outputs["Fac"], h.inputs[0])
    h.inputs[1].default_value = 0.6
    link(nt, nz.outputs["Fac"], h.inputs[2])
    bump = node(nt, "ShaderNodeBump", Strength=0.08, Distance=0.01)
    link(nt, h.outputs[0], bump.inputs["Height"])
    link(nt, bump.outputs[0], p.inputs["Coat Normal"])
    link(nt, p.outputs[0], out.inputs["Surface"])
    return m, {"phase": wave.inputs["Phase Offset"]}


def bright_world(sc, strength=0.9):
    return world(sc, mix_col("sage", "sage_light", 0.4), strength)


def sage_backdrop(loc=(0, 1.2, 0.2), size=1.6, centre="sage_light", edge="sage", strength=1.0,
                  rot=(math.radians(90), 0, 0), moon=None):
    """Emissive studio backdrop: soft radial gradient light sage centre -> sage edge.
    Visible to camera and reflections, does not light the scene (lights do)."""
    d = add_plane("Backdrop", 2.0, loc=loc)
    d.rotation_euler = rot
    d.scale = (size * 1.8, size, 1)
    m, nt, out = new_mat("BackdropMat")
    tc = node(nt, "ShaderNodeTexCoord")
    mp = node(nt, "ShaderNodeMapping", Scale=(0.55, 1.0, 1.0))
    link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    g = node(nt, "ShaderNodeTexGradient", _gradient_type="SPHERICAL")
    link(nt, mp.outputs[0], g.inputs["Vector"])
    r = ramp(nt, [(0.0, col(edge)), (0.75, col(centre))])
    link(nt, g.outputs["Fac"], r.inputs[0])
    e = node(nt, "ShaderNodeEmission", Strength=strength)
    link(nt, r.outputs[0], e.inputs["Color"])
    handles = {}
    if moon:  # (x, y, radius, colour, strength) in backdrop object coords: a soft light circle
        mx_, my_, mr, mc, ms = moon
        mm = node(nt, "ShaderNodeMapping", Location=(-mx_ / mr, -my_ / mr, 0), Scale=(1 / mr, 1 / mr, 1))
        sxy = node(nt, "ShaderNodeVectorMath", _operation="MULTIPLY", **{})
        sxy.inputs[1].default_value = (d.scale[0] / d.scale[1], 1.0, 1.0)
        link(nt, tc.outputs["Object"], sxy.inputs[0])
        link(nt, sxy.outputs[0], mm.inputs["Vector"])
        mg = node(nt, "ShaderNodeTexGradient", _gradient_type="SPHERICAL")
        link(nt, mm.outputs[0], mg.inputs["Vector"])
        mrmp = ramp(nt, [(0.0, (0, 0, 0, 1)), (0.35, (1, 1, 1, 1))])
        link(nt, mg.outputs["Fac"], mrmp.inputs[0])
        me_ = node(nt, "ShaderNodeEmission", Color=col(mc) if isinstance(mc, str) else mc, Strength=ms)
        mstr = node(nt, "ShaderNodeMath", _operation="MULTIPLY")
        mstr.inputs[1].default_value = ms
        link(nt, mrmp.outputs[0], mstr.inputs[0])
        link(nt, mstr.outputs[0], me_.inputs["Strength"])
        add = nt.nodes.new("ShaderNodeAddShader")
        link(nt, e.outputs[0], add.inputs[0])
        link(nt, me_.outputs[0], add.inputs[1])
        link(nt, add.outputs[0], out.inputs["Surface"])
        handles["moon"] = mstr.inputs[1]
    else:
        link(nt, e.outputs[0], out.inputs["Surface"])
    assign(d, m)
    d.visible_diffuse = False
    d.visible_shadow = False
    handles.update({"strength": e.inputs["Strength"], "centre": r.color_ramp.elements[1], "edge": r.color_ramp.elements[0]})
    return d, handles


def softbox_rig(subject=(0, 0, 0), scale=1.0, key=1.0, rim=1.0, tint_rim="sage_light"):
    """Bright studio: big soft key above-front, two rims behind, low fill. All hidden from camera."""
    s = Vector(subject)
    k = hide_light(area_light("Key", s + Vector((-0.4, -0.6, 1.0)) * scale, s, size=0.9 * scale, size_y=0.6 * scale,
                              energy=60 * key * scale ** 2, color="#FFFDF6"))
    # rims stay visible in reflections: they draw the vertical highlight strips on glass and water
    r1 = hide_light(area_light("RimL", s + Vector((-0.6, 0.7, 0.4)) * scale, s, size=0.15 * scale, size_y=0.8 * scale,
                               energy=25 * rim * scale ** 2, color=tint_rim), glossy=False)
    r2 = hide_light(area_light("RimR", s + Vector((0.6, 0.7, 0.4)) * scale, s, size=0.15 * scale, size_y=0.8 * scale,
                               energy=25 * rim * scale ** 2, color=tint_rim), glossy=False)
    f = hide_light(area_light("Fill", s + Vector((0.7, -0.6, 0.2)) * scale, s, size=0.6 * scale,
                              energy=10 * key * scale ** 2, color="#F4FAEE"))
    return k, r1, r2, f


def podium(r=0.075, h=0.025, color="sage", name="Podium"):
    ob = lathe(name, [(0.0, 0.0), (r, 0.0), (r, h - 0.003), (r - 0.002, h - 0.0005), (r - 0.004, h), (0.0, h)])
    subsurf(ob, 1)
    assign(ob, mat_matte(name + "Mat", mix_col(color, "sage_dark", 0.45), rough=0.3, coat=0.5))
    return ob


def splash_crown(name="Splash", radius=0.06, height=0.08, spikes=15, seed=3, mat=None):
    """Procedural crown splash: a thin, gently flaring water wall whose rim rises into rounded
    fingers (smooth lobes, no V-notches), with droplets pinching off the finger tips.
    Base at z=0. Animate obj.scale.z to grow it."""
    rnd = random.Random(seed)
    nt_, nz_ = 320, 36
    peaks = [(2 * math.pi * (k + rnd.uniform(-0.3, 0.3)) / spikes, rnd.uniform(0.2, 0.55),
              rnd.uniform(0.09, 0.15)) for k in range(spikes)]

    def rim(th):
        h = 0.5 + 0.06 * math.sin(3 * th + seed) + 0.04 * math.sin(7 * th + 1.3)
        for (p, a, w) in peaks:
            d = math.atan2(math.sin(th - p), math.cos(th - p))
            h += a * math.exp(-(d / w) ** 2)
        return h

    def flare(v, th):
        return 1 + 0.35 * v ** 2 + 0.35 * v ** 6 + 0.03 * math.sin(5 * th + 2 * v)

    bm = bmesh.new()
    rows = []
    for j in range(nz_ + 1):
        v = j / nz_
        row = []
        for i in range(nt_):
            th = 2 * math.pi * i / nt_
            hh = rim(th) * height
            z = v * hh
            r = radius * flare(v, th)
            row.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        rows.append(row)
    for a, b in zip(rows[:-1], rows[1:]):
        for i in range(nt_):
            k = (i + 1) % nt_
            bm.faces.new((a[i], a[k], b[k], b[i]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    smooth(ob)
    so = ob.modifiers.new("Thick", "SOLIDIFY")
    so.thickness = 0.0012
    so.offset = 0.0
    subsurf(ob, 2)
    if mat:
        assign(ob, mat)
    # droplets pinching off the tips + a ring of beads along the rim
    drops = []
    for (p, a, w) in peaks:
        for k in range(rnd.randint(1, 4)):
            hp = rim(p)
            rr = radius * flare(1.0, p) * (1 + 0.05 * k)
            z = hp * height * (1.04 + 0.12 * k) + rnd.uniform(0, 0.004)
            d = add_uv_sphere(f"{name}_tip", rnd.uniform(0.0016, 0.0035) * (1 - 0.2 * k), seg=16, rings=10,
                              loc=(rr * math.cos(p), rr * math.sin(p), z))
            d.scale = (1, 1, rnd.uniform(1.0, 1.6))
            if mat:
                assign(d, mat)
            d.parent = ob
            drops.append(d)
    return ob, drops


def burst_droplets(name, count, centre, spread, mat, job, f0, f1, seed=5, speed=0.6, size=(0.0008, 0.0035),
                   gravity=-0.35, slowmo=0.25):
    """Droplets flung outward from `centre` between frames f0..f1 (slow-motion ballistic arcs)."""
    rnd = random.Random(seed)
    base = add_uv_sphere(name + "_mesh", 1.0, seg=14, rings=8)
    me = base.data
    bpy.data.objects.remove(base)
    objs = []
    for i in range(count):
        o = bpy.data.objects.new(f"{name}{i}", me)
        bpy.context.collection.objects.link(o)
        rad = rnd.uniform(*size)
        o.scale = (rad, rad, rad * rnd.uniform(1.0, 1.4))
        th = rnd.uniform(0, 2 * math.pi)
        el = rnd.uniform(0.25, 1.2)
        v = Vector((math.cos(th) * math.cos(el), math.sin(th) * math.cos(el), math.sin(el))) * speed * rnd.uniform(0.4, 1.0)
        p0 = Vector(centre) + Vector((math.cos(th), math.sin(th), 0)) * spread * rnd.uniform(0.6, 1.0)
        objs.append(o)
        for f in list(range(1, job.frames + 1, 2)) + [job.frames]:
            t = max(0.0, (f - f0) / FPS) * slowmo
            p = p0 + v * t + Vector((0, 0, 0.5 * gravity * t * t))
            o.location = p
            o.keyframe_insert("location", frame=f)
            vis = f >= f0
            o.hide_render = not vis
            o.keyframe_insert("hide_render", frame=f)
    if mat:
        me.materials.append(mat)
    return objs


def gel_cube(name, size, mat):
    ob = add_cube(name, size / 2)
    bv = ob.modifiers.new("Bevel", "BEVEL")
    bv.width = size * 0.26
    bv.segments = 4
    subsurf(ob, 1)
    smooth(ob)
    assign(ob, mat)
    return ob


def mat_aloe_flesh(name="AloeFlesh"):
    """The clear, slightly milky gel inside a cut aloe leaf (seen on the cut faces of a chunk)."""
    m, nt, out = new_mat(name)
    p = principled(nt, base=col("#E4F3C4"), rough=0.08, ior=1.36, trans=0.55, sss=0.6,
                   sss_radius=(0.5, 0.8, 0.3), sss_scale=0.006, coat=1.0, coat_rough=0.03,
                   emit=col("lime"), emit_str=0.12)
    n = node(nt, "ShaderNodeTexNoise", Scale=180.0, Detail=4.0)
    bump = node(nt, "ShaderNodeBump", Strength=0.08, Distance=0.002)
    link(nt, n.outputs["Fac"], bump.inputs["Height"])
    link(nt, bump.outputs[0], p.inputs["Normal"])
    link(nt, p.outputs[0], out.inputs["Surface"])
    return m


def aloe_chunk(name, length=0.03, width=0.018, thick=0.012, seed=1, skin=None, flesh=None):
    """A short piece cut from a thick aloe leaf: green skin around the sides, both ends cut flat
    showing a thin skin rim and the translucent gel inside. Rounded edges, so it never reads flat."""
    rnd = random.Random(seed)
    nv, nu = 32, 6
    bm = bmesh.new()
    rings = []
    tilt = (rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25))  # slightly angled cuts
    for i in range(nu + 1):
        t = i / nu
        y = (t - 0.5) * length
        sc = 1.0 - 0.08 * t  # the leaf tapers a little along the piece
        ring = []
        for j in range(nv):
            a = 2 * math.pi * j / nv
            ca, sa = math.cos(a), math.sin(a)
            x = width * sc * ca
            edge = abs(ca) ** 6
            if sa >= 0:
                z = thick * sc * (0.45 * sa - 0.25 * (1 - abs(ca)) ** 2)
            else:
                z = thick * sc * sa * (1.0 - 0.25 * edge)
            yy = y + (t - 0.5) * 2 * (tilt[0] * x + tilt[1] * z) if i in (0, nu) else y
            ring.append(bm.verts.new((x, yy, z)))
        rings.append(ring)
    for a, b in zip(rings[:-1], rings[1:]):
        for j in range(nv):
            k = (j + 1) % nv
            bm.faces.new((a[j], a[k], b[k], b[j]))
    caps = [bm.faces.new(list(reversed(rings[0]))), bm.faces.new(rings[-1])]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # skin rim on the cut faces, then the gel inside (material slot 1), slightly sunken
    res = bmesh.ops.inset_individual(bm, faces=caps, thickness=thick * 0.14, depth=-thick * 0.04)
    for f in caps:
        f.material_index = 1
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    if skin:
        ob.data.materials.append(skin)
    if flesh:
        ob.data.materials.append(flesh)
    bv = ob.modifiers.new("Bevel", "BEVEL")
    bv.width = thick * 0.08
    bv.segments = 2
    bv.limit_method = "ANGLE"
    bv.harden_normals = False
    subsurf(ob, 2)
    smooth(ob)
    return ob


def flyers(name, n, box_min, box_max, job, seed=9, leaf_mat=None, gel_mat=None, drift=0.00025, spin=0.6,
           chunks=False):
    """Aloe leaf pieces and gel cubes floating through frame in slow motion, slowly spinning."""
    rnd = random.Random(seed)
    objs = []
    for i in range(n):
        if gel_mat is not None and (leaf_mat is None or i % 3 == 2):
            o = gel_cube(f"{name}Cube{i}", rnd.uniform(0.008, 0.014), gel_mat)
        elif chunks:
            if i == 0 or not hasattr(flyers, "_flesh"):
                flyers._flesh = mat_aloe_flesh()
            o = aloe_chunk(f"{name}Chunk{i}", length=rnd.uniform(0.022, 0.036), width=rnd.uniform(0.016, 0.021),
                           thick=rnd.uniform(0.011, 0.014), seed=seed + i, skin=leaf_mat, flesh=flyers._flesh)
        else:
            o = aloe_leaf(f"{name}Leaf{i}", length=rnd.uniform(0.05, 0.08), width=0.018, thick=0.008, bend=0.1,
                          teeth=6, tooth=0.002, seed=seed + i, cut=rnd.uniform(0.35, 0.6))
            if leaf_mat:
                assign(o, leaf_mat)
        p0 = Vector(tuple(rnd.uniform(box_min[k], box_max[k]) for k in range(3)))
        vel = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.3), rnd.uniform(-0.6, 0.8))) * drift
        r0 = Vector(tuple(rnd.uniform(0, 6.28) for _ in range(3)))
        w = Vector(tuple(rnd.uniform(-1, 1) * spin * 0.02 for _ in range(3)))
        if chunks and "Chunk" in o.name:
            # keep a cut face turned toward the camera (which looks along +Y): seen side-on a
            # chunk is just a green rectangle. Free roll around its length, gentle tumble otherwise.
            r0 = Vector((rnd.uniform(-0.6, 0.6), rnd.uniform(0, 6.28), rnd.uniform(-0.7, 0.7)))
            w = Vector((w.x * 0.15, w.y, w.z * 0.15))
        for f in list(range(1, job.frames + 1, 3)) + [job.frames]:
            o.location = p0 + vel * f
            o.rotation_euler = tuple(r0[k] + w[k] * f for k in range(3))
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
        objs.append(o)
    return objs


def mat_water_sheet(name="WaterSheet"):
    """Thin water film (splash sheets): Fresnel mix of see-through and a sharp gloss, no refraction,
    so a curved thin sheet never traps light into black patches."""
    m, nt, out = new_mat(name)
    fr = node(nt, "ShaderNodeFresnel", IOR=1.33)
    boost = node(nt, "ShaderNodeMapRange", **{"From Min": 0.0, "From Max": 0.6, "To Min": 0.08, "To Max": 1.0})
    link(nt, fr.outputs[0], boost.inputs["Value"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = mix_col("#FFFFFF", "sage_light", 0.15)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.035
    mix = nt.nodes.new("ShaderNodeMixShader")
    link(nt, boost.outputs[0], mix.inputs[0])
    link(nt, tr.outputs[0], mix.inputs[1])
    link(nt, gl.outputs[0], mix.inputs[2])
    link(nt, mix.outputs[0], out.inputs["Surface"])
    return m
