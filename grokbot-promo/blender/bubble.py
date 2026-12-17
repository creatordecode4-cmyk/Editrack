"""D1 glowing chat bubble (S2, S11) and D2 shard burst (S2->S3).

python3 blender/bubble.py --asset bubble --still 0
python3 blender/bubble.py --asset bubble --anim        # 48-frame seamless loop
python3 blender/bubble.py --asset shards --still 20
python3 blender/bubble.py --asset shards --anim        # 48 frames
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(__file__))
from common import (PUBLIC_3D, arg, area_light, assign, camera, mat, render_frames, reset,
                    setup_cycles, smooth_by_angle, world, write_json)

LOOP = 48


def outline(w=2.4, h=1.55, r=0.62, seg=14):
    """Rounded-rect speech bubble outline with a tail at the bottom-left (counter-clockwise)."""
    pts = []
    hw, hh = w / 2, h / 2
    corners = [(hw - r, -hh + r, -90), (hw - r, hh - r, 0), (-hw + r, hh - r, 90), (-hw + r, -hh + r, 180)]
    for cx, cy, a0 in corners:
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    # bottom edge runs from the last corner (bottom-left) back to the first: insert the tail there
    # rounded tail tip (arc traversed CCW, 135 -> 315 deg) so the bevel cannot spike
    cx, cy, rt = -hw + 0.48, -hh - 0.3, 0.1
    tail = [(-hw + r - 0.02, -hh)]
    for i in range(9):
        a = math.radians(135 + 180 * i / 8)
        tail.append((cx + rt * math.cos(a), cy + rt * math.sin(a)))
    tail.append((-hw + r + 0.5, -hh))
    return pts + tail


def make_curve_obj(name, pts, extrude, bevel, z=0.0):
    """Extrude the 2D outline into a solid (bmesh) and round its rim with a clamped Bevel
    modifier. Unlike a beveled curve, this cannot spike at the tail junctions."""
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    depth = 2 * (extrude + bevel)
    back = [bm.verts.new((x, y, -depth / 2)) for x, y in pts]
    front = [bm.verts.new((x, y, depth / 2)) for x, y in pts]
    n = len(pts)
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((back[i], back[j], front[j], front[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bv = ob.modifiers.new('Bevel', 'BEVEL')
    bv.width = bevel
    bv.segments = 8
    bv.limit_method = 'ANGLE'
    bv.angle_limit = math.radians(60)
    bv.use_clamp_overlap = True
    bv.harden_normals = False
    smooth_by_angle(ob, 50)
    ob.location.z = z
    return ob


def build_bubble():
    """Glass shell + inner accent core + three white typing dots. Returns the parent empty."""
    glass = mat('Glass', color=(0.92, 0.95, 1.0), rough=0.08, transmission=1.0, ior=1.45, coat=1.0)
    core = mat('Core', color=(0.02, 0.02, 0.02), rough=0.5, emission=(1, 1, 1), em_strength=6.0, accent=True)
    inner = mat('InnerWhite', color=(0.02, 0.02, 0.02), rough=0.5, emission=(0.85, 0.9, 1.0), em_strength=0.6)
    dotm = mat('Dots', color=(1, 1, 1), rough=0.3, emission=(1, 1, 1), em_strength=4.0)

    root = bpy.data.objects.new('Bubble', None)
    bpy.context.scene.collection.objects.link(root)

    shell = make_curve_obj('Shell', outline(), extrude=0.22, bevel=0.2)
    assign(shell, glass)
    shell.parent = root

    # inner glowing core: same outline, smaller and flatter, sits inside the glass
    pts = [(x * 0.82, y * 0.78) for x, y in outline()]
    c = make_curve_obj('Core', pts, extrude=0.05, bevel=0.05)
    assign(c, core)
    c.parent = root
    c2 = make_curve_obj('CoreSoft', [(x * 0.9, y * 0.88) for x, y in outline()], extrude=0.02, bevel=0.02, z=-0.18)
    assign(c2, inner)
    c2.parent = root

    for i, x in enumerate((-0.42, 0.0, 0.42)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=(x, 0.05, 0.44), segments=32, ring_count=16)
        d = bpy.context.object
        d.scale.z = 0.55
        bpy.ops.object.shade_smooth()
        assign(d, dotm)
        d.parent = root
    return root, glass


def lights():
    # soft key (top-left front), strip highlight (thin, top), strong accent rim (behind right)
    area_light('Key', (-3.2, -3.0, 4.2), (0, 0, 0), 4.0, 900)
    look = bpy.data.objects['Key']
    from common import look_at
    look_at(look, (0, 0, 0))
    strip = area_light('Strip', (0.4, -1.2, 3.6), (0, 0, 0), 5.0, 600, size_y=0.18)
    look_at(strip, (0, 0, 0))
    rim = area_light('Rim', (3.0, 3.2, 1.4), (0, 0, 0), 3.0, 1600, accent=True)
    look_at(rim, (0, 0, 0))
    rim2 = area_light('RimL', (-3.4, 2.6, -0.6), (0, 0, 0), 2.5, 700, accent=True)
    look_at(rim2, (0, 0, 0))


def anim_bubble(root):
    """Seamless 48-frame loop: gentle sway on Z and X (sin, full period = LOOP)."""
    for f in range(LOOP + 1):
        t = f / LOOP * 2 * math.pi
        root.rotation_euler = (math.radians(90 + 6 * math.sin(t + 1.1)), math.radians(4 * math.sin(t)),
                               math.radians(14 * math.sin(t)))
        root.location.z = 0.04 * math.sin(t * 2) * 0  # keep centred; bob is done in code
        root.keyframe_insert('rotation_euler', frame=f)


def setup_bubble():
    reset()
    setup_cycles(1024, 1024, samples=24, transparent=True)
    world((0.012, 0.013, 0.018), 1.0)
    root, _ = build_bubble()
    lights()
    anim_bubble(root)
    # camera looks along +Y at the bubble (bubble stands up: rotated 90 deg on X)
    ortho = 3.6
    camera((0, -10, 0), (0, 0, 0), ortho_scale=ortho)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, LOOP - 1
    # bubble outline width incl. bevel = 2.4 + 2*0.2 = 2.8 units
    return {'loopFrames': LOOP, 'size': 1024, 'orthoScale': ortho, 'bubbleWidthFrac': 2.8 / ortho,
            'bubbleCenterFrac': [0.5, 0.5]}


# ---------------- D2 shards -----------------
# Card targets in the 1920x1080 frame (must match theme.ts S3 card layout)
FRAME_W_UNITS = 8.4          # ortho scale of the shard camera (frame width in world units)
PX = FRAME_W_UNITS / 1920.0
CARD_W, CARD_H = 420, 280
TARGETS = [(-480, 250), (480, 250), (-480, -250), (480, -250)]   # px from centre (y up)
EXTRA = [(-120, 470, 0.45), (260, -470, 0.4), (820, 60, 0.35), (-860, -40, 0.38)]  # small fliers


def rounded_card(name, w, h, d=0.05, r=0.12):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.object
    ob.name = name
    ob.scale = (w, h, d)
    bpy.ops.object.transform_apply(scale=True)
    bev = ob.modifiers.new('Bevel', 'BEVEL')
    bev.width = min(r, w / 2.2, h / 2.2)
    bev.segments = 6
    bev.limit_method = 'ANGLE'
    smooth_by_angle(ob, 40)
    return ob


def ease_out(u):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


def setup_shards():
    reset()
    setup_cycles(960, 540, samples=16, transparent=True)
    world((0.012, 0.013, 0.018), 1.0)
    root, glass = build_bubble()
    lights()
    root.rotation_euler = (math.radians(90 + 6 * math.sin(1.1)), 0, 0)  # = bubble loop frame 0
    camera((0, -10, 0), (0, 0, 0), ortho_scale=FRAME_W_UNITS)

    cardm = mat('CardGlass', color=(0.92, 0.95, 1.0), rough=0.18, transmission=1.0, ior=1.45, coat=1.0)

    # bubble: visible frames 0-4, hidden from 5 (the flash itself is done in code with the light leak)
    for f, v in ((0, 1), (4, 1), (5, 0)):
        root.scale = (v or 0.001,) * 3
        root.keyframe_insert('scale', frame=f)
    shards = []
    specs = [(tx, ty, 1.0) for tx, ty in TARGETS] + EXTRA
    for i, (tx, ty, sc) in enumerate(specs):
        w, h = CARD_W * PX * sc, CARD_H * PX * sc
        ob = rounded_card(f'Shard{i}', w, h)
        assign(ob, cardm)
        # start packed inside the bubble silhouette
        sx = (i % 4 - 1.5) * 0.42
        sy = (0.25 if i < 4 else -0.25) + (i // 4) * 0.1
        start = (sx, 0.0, sy)
        end = (tx * PX, 0.0, ty * PX)
        spin = [(-1) ** i * 70, (-1) ** (i + 1) * 45, (-1) ** i * 30]
        for f in range(0, 48):
            u = ease_out((f - 4) / 40.0)
            vis = 0.001 if f < 4 else 1.0
            k = 0.22 + 0.78 * ease_out((f - 4) / 14.0)
            ob.scale = (vis * k,) * 3
            ob.location = tuple(a + (b - a) * u for a, b in zip(start, end))
            ob.location.y = -1.5 * math.sin(math.pi * u)   # arc toward the camera
            r = 1 - u
            ob.rotation_euler = (math.radians(90 + spin[0] * r), math.radians(spin[1] * r), math.radians(spin[2] * r))
            ob.keyframe_insert('location', frame=f)
            ob.keyframe_insert('rotation_euler', frame=f)
            ob.keyframe_insert('scale', frame=f)
        shards.append(ob)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, 47
    return {'frames': 48, 'width': 960, 'height': 540, 'frameWidthUnits': FRAME_W_UNITS,
            'bubbleWidthPx1080': 2.8 / FRAME_W_UNITS * 1920, 'cardTargetsPx': TARGETS,
            'cardSizePx': [CARD_W, CARD_H], 'bubbleHiddenFrom': 5}


if __name__ == '__main__':
    asset = arg('asset', 'bubble')
    meta = setup_bubble() if asset == 'bubble' else setup_shards()
    out = os.path.join(PUBLIC_3D, asset)
    write_json(os.path.join(out, 'meta.json'), meta)
    still = arg('still')
    if still is not None and still is not True:
        render_frames(os.path.join(out, 'still'), [int(still)])
    else:
        n = meta.get('loopFrames', meta.get('frames'))
        render_frames(out, range(n))
