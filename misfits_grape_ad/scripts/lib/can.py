"""Hero asset: 250 ml slim can (53 x 134 mm), three ring sections, lid, tab, condensation."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector
from .common import *

# real dimensions in metres ---------------------------------------------------
R_BODY, H_CAN = 0.0265, 0.134
R_NECK = 0.0249
Z_NECK0, Z_NECK1 = 0.1215, 0.1300
Z_LAB0, Z_LAB1 = 0.0040, 0.1302          # printed area (v = 0..1)
Z_CUT1, Z_CUT2 = 0.047, 0.090            # ring-spin cuts
WALL = 0.0004
Z_PANEL = 0.1299
SEGS = 128

# look parameters, tuned by eye against assets/can_reference.png ---------------
LOOK = dict(label_gain=1.12, label_sat=1.22, metal_lo=0.10, metal_hi=0.55, rough=0.36,
            coat=0.8, coat_rough=0.09, bump=0.035)


def label_uv(phi, r, z):
    return (phi / (2 * math.pi) + 0.5, (z - Z_LAB0) / (Z_LAB1 - Z_LAB0))


def _mat_by_z(faces):
    for f in faces:
        z = sum(v.co.z for v in f.verts) / len(f.verts)
        f.material_index = 0 if Z_LAB0 <= z <= Z_LAB1 else 1


def _body_pts(z0, z1, step=0.006):
    n = max(1, int(round((z1 - z0) / step)))
    return [(R_BODY, z0 + (z1 - z0) * i / n) for i in range(n + 1)]


def _neck_pts(n=10):
    pts = []
    for i in range(1, n + 1):
        t = i / n
        pts.append((R_BODY + (R_NECK - R_BODY) * smooth(t), Z_NECK0 + (Z_NECK1 - Z_NECK0) * t))
    return pts


def _inner(bm, z0, z1, cap0=True, cap1=True, extra=None):
    """thin aluminium inner wall + the cut caps (only seen while the rings are apart)"""
    ri = R_BODY - WALL
    lathe_strip(bm, [(ri, z0), (ri, z1)] + (extra or []), SEGS, mat=1, flip=True)
    if cap0:
        lathe_strip(bm, [(ri, z0), (R_BODY, z0)], SEGS, mat=1, flip=True)
    if cap1:
        lathe_strip(bm, [(R_BODY, z1), (ri, z1)], SEGS, mat=1, flip=True)


def build_sections(c):
    tl_name = 'tag'
    objs = {}
    # bottom ------------------------------------------------------------------
    bm = bmesh.new()
    dome = [(0, 0.0092), (0.006, 0.0088), (0.012, 0.0071), (0.017, 0.0043), (0.0200, 0.0017),
            (0.0214, 0.0004), (0.0225, 0.0), (0.0236, 0.0005)]
    f = lathe_strip(bm, dome, SEGS, uvf=label_uv, mat=1, flip=False)
    cham = [(0.0236, 0.0005), (0.0250, 0.0022), (0.0260, 0.0042), (0.0264, 0.0058), (R_BODY, 0.0072)]
    f = lathe_strip(bm, cham + _body_pts(0.0072, Z_CUT1)[1:], SEGS, uvf=label_uv, tag=1)
    _mat_by_z(f)
    _inner(bm, 0.0095, Z_CUT1, cap0=False)
    # inner floor so the open ring is not see-through
    lathe_strip(bm, [(0, 0.0095), (R_BODY - WALL, 0.0095)], SEGS, mat=1, flip=False)
    objs['bot'] = bm
    # middle ------------------------------------------------------------------
    bm = bmesh.new()
    lathe_strip(bm, _body_pts(Z_CUT1, Z_CUT2), SEGS, uvf=label_uv, tag=1)
    _inner(bm, Z_CUT1, Z_CUT2)
    objs['mid'] = bm
    # top ---------------------------------------------------------------------
    bm = bmesh.new()
    f = lathe_strip(bm, _body_pts(Z_CUT2, Z_NECK0) + _neck_pts(), SEGS, uvf=label_uv, tag=1)
    seam = [(R_NECK, Z_NECK1), (0.02535, 0.13045), (0.0258, 0.1311), (0.0259, 0.1320), (0.0259, 0.1330)]
    seam += arc_pts((0.0253, 0.1330), 0.0006, 0, 90, 5)[1:] + arc_pts((0.0253, 0.1330), 0.0006, 90, 170, 4)[1:]
    f2 = lathe_strip(bm, seam, SEGS, uvf=label_uv, mat=1)
    _inner(bm, Z_CUT2, Z_NECK0, cap1=False, extra=[(r - WALL, z) for r, z in _neck_pts()[:-1]])
    objs['top'] = bm
    out = {}
    for k, bm in objs.items():
        bm.normal_update()
        o = obj_from_bm('CAN_ring_' + k, bm, c)
        out[k] = o
    return out


def build_lid(c):
    bm = bmesh.new()
    def uvf(phi, r, z):
        a = phi - math.pi / 2
        return (0.5 + r * math.cos(a) / 0.05, 0.5 + r * math.sin(a) / 0.05)
    pts = [(0.02472, 0.13352), (0.0244, 0.1328), (0.0236, 0.1302), (0.0232, 0.1288)]
    pts += arc_pts((0.0224, 0.1288), 0.0008, 0, -180, 8)[1:]
    pts += [(0.0212, 0.1295), (0.0206, 0.12985), (0.0198, Z_PANEL)]
    pts += [(r, Z_PANEL) for r in (0.016, 0.012, 0.008, 0.004, 0.0)]
    lathe_strip(bm, pts, SEGS, uvf=uvf, flip=True)
    bm.normal_update()
    return obj_from_bm('CAN_lid', bm, c)


def _superellipse(n, a, b, e, cy=0.0, taper=0.0):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        ct, st = math.cos(t), math.sin(t)
        x = a * math.copysign(abs(ct) ** (2 / e), ct)
        y = b * math.copysign(abs(st) ** (2 / e), st)
        x *= 1 - taper * smooth((-y / b + 1) / 2)          # narrower toward -y
        pts.append((x, y + cy))
    return pts


def build_tab(c):
    n = 72
    outer = _superellipse(n, 0.0064, 0.0108, 3.4, cy=0.0030, taper=0.28)
    inner = _superellipse(n, 0.0037, 0.0040, 2.6, cy=0.0078)
    bm = bmesh.new()
    vo = [bm.verts.new((x, y, 0)) for x, y in outer]
    vi = [bm.verts.new((x, y, 0)) for x, y in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vo[i], vo[j], vi[j], vi[i]))
    bm.normal_update()
    o = obj_from_bm('CAN_tab', bm, c)
    add_mod(o, 'SOLIDIFY', thickness=0.00055, offset=0)
    add_mod(o, 'BEVEL', width=0.00014, segments=3, limit_method='ANGLE')
    # rivet
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.0023)
    for v in bm.verts:
        v.co.z *= 0.42
    riv = obj_from_bm('CAN_rivet', bm, c)
    return o, riv


MOUTH_C = (0.0, -0.0122)


def mouth_outline(n=64, grow=0.0):
    return [(x, y) for x, y in _superellipse(n, 0.0070 + grow, 0.0058 + grow, 2.5, cy=MOUTH_C[1], taper=-0.22)]


def build_mouth(c):
    pts = mouth_outline(64)
    hinge_y = max(p[1] for p in pts)
    bm = bmesh.new()
    vs = [bm.verts.new((x, y - hinge_y, 0)) for x, y in pts]
    bm.faces.new(vs)
    o = obj_from_bm('CAN_mouth', bm, c, smooth=False)
    o.location = (0, hinge_y, Z_PANEL + 0.00006)
    return o


def make_lid_bump():
    """height map for the lid: score line of the mouth, panel beads, tab seat."""
    from PIL import Image, ImageDraw, ImageFilter
    S = 1024
    path = P('work', 'lid_bump.png')
    im = Image.new('L', (S, S), 128)
    d = ImageDraw.Draw(im)
    m2p = lambda x, y: (S * (0.5 + x / 0.05), S * (0.5 - y / 0.05))
    # raised panel bead ring
    for rr, val, w in ((0.0182, 150, 10), (0.0152, 118, 5)):
        p0 = m2p(-rr, rr); p1 = m2p(rr, -rr)
        d.ellipse([p0[0], p0[1], p1[0], p1[1]], outline=val, width=w)
    # mouth: slightly raised panel with a scored (cut) outline
    d.polygon([m2p(x, y) for x, y in mouth_outline(96, 0.0008)], fill=138)
    d.line([m2p(x, y) for x, y in mouth_outline(96)] + [m2p(*mouth_outline(96)[0])], fill=70, width=4)
    # small text-like embossed marks opposite the mouth (not readable copy)
    for k in range(-3, 4):
        x = 0.0025 * k
        d.line([m2p(x - 0.0007, 0.0150 - abs(k) * 0.0004), m2p(x + 0.0007, 0.0150 - abs(k) * 0.0004)], fill=142, width=5)
    im = im.filter(ImageFilter.GaussianBlur(2.2))
    im.save(path)
    return path


# ------------------------------------------------------------------- materials
def mat_label(label_path):
    m, n, l, b, out = new_mat('MAT_CanLabel')
    tc = N(n, 'ShaderNodeTexCoord', (-1100, 0))
    img = N(n, 'ShaderNodeTexImage', (-900, 100))
    img.image = bpy.data.images.load(label_path, check_existing=True)
    img.extension = 'EXTEND'; img.interpolation = 'Cubic'
    l.new(tc.outputs['UV'], img.inputs['Vector'])
    hs = N(n, 'ShaderNodeHueSaturation', (-600, 100)); hs.name = 'LabelGrade'
    hs.inputs['Saturation'].default_value = LOOK['label_sat']; hs.inputs['Value'].default_value = LOOK['label_gain']
    l.new(img.outputs['Color'], hs.inputs['Color'])
    l.new(hs.outputs['Color'], b.inputs['Base Color'])
    sep = N(n, 'ShaderNodeSeparateColor', (-600, -150)); sep.mode = 'HSV'
    l.new(img.outputs['Color'], sep.inputs[0])
    mr = N(n, 'ShaderNodeMapRange', (-380, -150)); mr.name = 'MetalMap'
    mr.inputs['From Min'].default_value = 0.15; mr.inputs['From Max'].default_value = 0.60
    mr.inputs['To Min'].default_value = LOOK['metal_lo']; mr.inputs['To Max'].default_value = LOOK['metal_hi']
    l.new(sep.outputs[1], mr.inputs['Value']); l.new(mr.outputs[0], b.inputs['Metallic'])
    # micro surface: faint orange-peel so highlights are not perfectly clean
    nz = N(n, 'ShaderNodeTexNoise', (-900, -450)); sset(nz, Scale=700.0, Detail=3.0, Roughness=0.6)
    l.new(tc.outputs['Object'], nz.inputs['Vector'])
    nz2 = N(n, 'ShaderNodeTexNoise', (-900, -700)); sset(nz2, Scale=40.0, Detail=2.0)
    l.new(tc.outputs['Object'], nz2.inputs['Vector'])
    ro = math_node(n, l, 'MULTIPLY_ADD', nz2.outputs[0], 0.10, LOOK['rough'] - 0.05)
    l.new(ro, b.inputs['Roughness'])
    bp = N(n, 'ShaderNodeBump', (-380, -450)); sset(bp, Strength=LOOK['bump'], Distance=0.0001)
    l.new(nz.outputs[0], bp.inputs['Height'])
    l.new(bp.outputs[0], b.inputs['Normal']); l.new(bp.outputs[0], b.inputs['Coat Normal'])
    sset(b, Coat_Weight=LOOK['coat'], Coat_Roughness=LOOK['coat_rough'], Coat_IOR=1.5)
    return m


def mat_alu(name='MAT_Alu', rough=0.27, aniso=0.0, radial=False, bump_img=None):
    m, n, l, b, out = new_mat(name)
    sset(b, Base_Color=(0.80, 0.81, 0.84, 1), Metallic=1.0, Roughness=rough)
    tc = N(n, 'ShaderNodeTexCoord', (-900, 0))
    nz = N(n, 'ShaderNodeTexNoise', (-700, -200)); sset(nz, Scale=60.0, Detail=4.0)
    l.new(tc.outputs['Object'], nz.inputs['Vector'])
    l.new(math_node(n, l, 'MULTIPLY_ADD', nz.outputs[0], 0.14, rough - 0.07), b.inputs['Roughness'])
    if aniso:
        sset(b, Anisotropic=aniso)
        if radial:
            tg = N(n, 'ShaderNodeTangent', (-300, -400)); tg.direction_type = 'RADIAL'; tg.axis = 'Z'
            l.new(tg.outputs[0], b.inputs['Tangent'])
    if bump_img:
        img = N(n, 'ShaderNodeTexImage', (-700, -500))
        img.image = bpy.data.images.load(bump_img, check_existing=True)
        img.image.colorspace_settings.name = 'Non-Color'
        l.new(tc.outputs['UV'], img.inputs['Vector'])
        bp = N(n, 'ShaderNodeBump', (-300, -600)); sset(bp, Strength=0.9, Distance=0.00035)
        l.new(img.outputs['Color'], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    return m


def mat_water(name='MAT_Water'):
    """Clear water. Shadow rays pass through so beads do not print black dots (caustics are off)."""
    m, n, l, b, out = new_mat(name)
    sset(b, Base_Color=(1, 1, 1, 1), Roughness=0.0, IOR=1.33, Transmission_Weight=1.0)
    tr = N(n, 'ShaderNodeBsdfTransparent', (0, -300))
    lp = N(n, 'ShaderNodeLightPath', (-200, 300))
    mx = N(n, 'ShaderNodeMixShader', (200, 0))
    l.new(math_node(n, l, 'MULTIPLY', lp.outputs['Is Shadow Ray'], 0.72), mx.inputs[0]); l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs['Surface'])
    return m


def mat_mouth():
    m, n, l, b, out = new_mat('MAT_MouthLiquid')
    sset(b, Base_Color=(0.012, 0.003, 0.03, 1), Roughness=0.06, Metallic=0.0)
    return m


# ------------------------------------------------------------------- condensation
def gn_condensation(water):
    g, gi, go = gn_group('GN_Condensation')
    gn_input(g, 'Beads', 'NodeSocketFloat', 1.0)
    gn_input(g, 'Mist', 'NodeSocketFloat', 1.0)
    gn_input(g, 'Seed', 'NodeSocketInt', 0)
    gn_input(g, 'Bead Scale', 'NodeSocketFloat', 1.0)
    n, l = g.nodes, g.links
    sel = N(n, 'GeometryNodeInputNamedAttribute', (-700, 300)); sel.data_type = 'BOOLEAN'
    sel.inputs['Name'].default_value = 'tag'
    pos = N(n, 'GeometryNodeInputPosition', (-900, -300))
    sepz = N(n, 'ShaderNodeSeparateXYZ', (-700, -300)); l.new(pos.outputs[0], sepz.inputs[0])
    # clustered beads, denser low on the can
    nz = N(n, 'ShaderNodeTexNoise', (-700, -100)); sset(nz, Scale=38.0, Detail=2.0)
    l.new(pos.outputs[0], nz.inputs['Vector'])
    clus = N(n, 'ShaderNodeMapRange', (-500, -100))
    clus.inputs['From Min'].default_value = 0.36; clus.inputs['From Max'].default_value = 0.60
    clus.inputs['To Min'].default_value = 0.22; clus.inputs['To Max'].default_value = 1.0
    l.new(nz.outputs[0], clus.inputs['Value'])
    zf = N(n, 'ShaderNodeMapRange', (-500, -300))
    zf.inputs['From Min'].default_value = 0.0; zf.inputs['From Max'].default_value = 0.13
    zf.inputs['To Min'].default_value = 1.0; zf.inputs['To Max'].default_value = 0.45
    l.new(sepz.outputs['Z'], zf.inputs['Value'])
    d1 = math_node(n, l, 'MULTIPLY', clus.outputs[0], zf.outputs[0])
    d1 = math_node(n, l, 'MULTIPLY', d1, gi.outputs['Beads'])

    def scatter(dmin, dmax, dens, seed_add, rmin, rmax, power, prim, zs, zoff, y=0):
        dp = N(n, 'GeometryNodeDistributePointsOnFaces', (-200, y)); dp.distribute_method = 'POISSON'
        dp.inputs['Distance Min'].default_value = dmin; dp.inputs['Density Max'].default_value = dmax
        l.new(gi.outputs['Geometry'], dp.inputs['Mesh']); l.new(sel.outputs[0], dp.inputs['Selection'])
        l.new(dens, dp.inputs['Density Factor'])
        l.new(math_node(n, l, 'ADD', gi.outputs['Seed'], seed_add), dp.inputs['Seed'])
        rv = N(n, 'FunctionNodeRandomValue', (-200, y - 250)); rv.data_type = 'FLOAT'
        l.new(math_node(n, l, 'ADD', gi.outputs['Seed'], seed_add + 5), rv.inputs['Seed'])
        pw = math_node(n, l, 'POWER', rv.outputs[0], power)
        rad = math_node(n, l, 'MULTIPLY_ADD', pw, rmax - rmin, rmin)
        rad = math_node(n, l, 'MULTIPLY', rad, gi.outputs['Bead Scale'])
        tf = N(n, 'GeometryNodeTransform', (0, y - 450))
        tf.inputs['Translation'].default_value = (0, 0, zoff); tf.inputs['Scale'].default_value = (1, 1, zs)
        l.new(prim.outputs[0], tf.inputs['Geometry'])
        sm = N(n, 'GeometryNodeSetShadeSmooth', (150, y - 450)); l.new(tf.outputs[0], sm.inputs[0])
        ip = N(n, 'GeometryNodeInstanceOnPoints', (300, y))
        l.new(dp.outputs['Points'], ip.inputs['Points']); l.new(sm.outputs[0], ip.inputs['Instance'])
        l.new(dp.outputs['Rotation'], ip.inputs['Rotation']); l.new(rad, ip.inputs['Scale'])
        return ip

    uv = N(n, 'GeometryNodeMeshUVSphere', (-200, -800)); sset(uv, Segments=24, Rings=12, Radius=1.0)
    # large beads (2.4 - 4 mm), medium beads (1 - 2.2 mm), then fine mist (0.2 - 0.5 mm)
    big = scatter(0.0046, 30000.0, d1, 1, 0.0012, 0.0020, 1.3, uv, 0.74, -0.30, y=600)
    d1b = math_node(n, l, 'MULTIPLY_ADD', d1, 0.75, 0.12)
    d1b = math_node(n, l, 'MULTIPLY', d1b, gi.outputs['Beads'])
    beads = scatter(0.0019, 260000.0, d1b, 21, 0.00045, 0.0011, 1.6, uv, 0.78, -0.30, y=200)
    ico = N(n, 'GeometryNodeMeshIcoSphere', (-200, -1500)); sset(ico, Radius=1.0, Subdivisions=2)
    nz2 = N(n, 'ShaderNodeTexNoise', (-700, -700)); sset(nz2, Scale=90.0, Detail=1.0)
    l.new(pos.outputs[0], nz2.inputs['Vector'])
    d2 = math_node(n, l, 'MULTIPLY_ADD', nz2.outputs[0], 0.9, 0.2)
    d2 = math_node(n, l, 'MULTIPLY', d2, gi.outputs['Mist'])
    mist = scatter(0.00042, 1.7e6, d2, 11, 0.00008, 0.00024, 1.8, ico, 0.70, -0.25, y=-900)
    jn = N(n, 'GeometryNodeJoinGeometry', (500, -200))
    l.new(big.outputs[0], jn.inputs[0]); l.new(beads.outputs[0], jn.inputs[0]); l.new(mist.outputs[0], jn.inputs[0])
    sm = N(n, 'GeometryNodeSetMaterial', (650, -200)); sm.inputs['Material'].default_value = water
    l.new(jn.outputs[0], sm.inputs['Geometry'])
    j2 = N(n, 'GeometryNodeJoinGeometry', (780, 0))
    l.new(gi.outputs['Geometry'], j2.inputs[0]); l.new(sm.outputs[0], j2.inputs[0])
    l.new(j2.outputs[0], go.inputs[0])
    return g


def build_drips(parent, c, water, seed=4):
    """Macro detail: a few drip streaks and one drop that runs down (animated by the shot).
    Positions are (angle in degrees from the can front, z top, length)."""
    rnd = random.Random(seed)
    streaks = []
    specs = [(-16, 0.108, 0.030), (9, 0.097, 0.022), (24, 0.118, 0.034), (-31, 0.090, 0.026)]
    for k, (ang, ztop, ln) in enumerate(specs):
        bm = bmesh.new()
        nseg = 40; nring = 8
        rows = []
        for i in range(nseg + 1):
            t = i / nseg
            a = math.radians(ang) + 0.004 / R_BODY * math.sin(t * 6 + k) * t      # slight meander
            w = 0.00045 + 0.00035 * (0.5 + 0.5 * math.sin(t * 17 + k * 2)) + 0.0005 * smooth((t - 0.86) / 0.14)
            hgt = w * 0.55
            z = ztop - ln * t
            row = []
            for j in range(nring):
                u = j / (nring - 1) * math.pi
                da = (math.cos(u) * w) / R_BODY
                rr = R_BODY + math.sin(u) * hgt * (0.15 + 0.85 * math.sin(math.pi * min(1, t * 6))) - 0.00002
                aa = a + da - math.pi / 2
                row.append(bm.verts.new((rr * math.cos(aa), rr * math.sin(aa), z)))
            rows.append(row)
        for i in range(nseg):
            for j in range(nring - 1):
                bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
        bm.normal_update()
        o = obj_from_bm('CAN_drip_%d' % k, bm, c, parent=parent)
        o.data.materials.append(water)
        streaks.append(o)
    # running drop: unit bead, origin on the can axis; animate location.z / rotation.z
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x * 0.0017, y * 0.0011 - R_BODY + 0.0002, z * 0.0026 * (1.25 if z > 0 else 0.85)))
    drop = obj_from_bm('CAN_rundrop', bm, c, parent=parent)
    drop.data.materials.append(water)
    return streaks, drop


# ------------------------------------------------------------------- assemble
def build_can(label_path=None, with_condensation=True):
    c = coll('COL_Can')
    label_path = label_path or P('work', 'label.png')
    if not os.path.exists(label_path):            # fresh checkout: use the committed copy of the generated label
        label_path = P('assets', 'label_from_crop_4k.png')
    root = empty('CAN_root', c=c)                       # base centre on the ground
    pivot = empty('CAN_pivot', (0, 0, H_CAN / 2), root, c)      # tilt about the can centre
    geo = empty('CAN_geo', (0, 0, -H_CAN / 2), pivot, c)
    m_label = mat_label(label_path)
    m_alu = mat_alu('MAT_Alu')
    m_lid = mat_alu('MAT_AluLid', rough=0.30, aniso=0.65, radial=True, bump_img=make_lid_bump())
    m_tab = mat_alu('MAT_AluTab', rough=0.22)
    water = mat_water()
    secs = build_sections(c)
    rings = {}
    gcond = gn_condensation(water) if with_condensation else None
    for i, (k, o) in enumerate(secs.items()):
        e = empty('CAN_e_' + k, parent=geo, c=c)
        o.parent = e
        o.data.materials.append(m_label); o.data.materials.append(m_alu)
        if gcond:
            md = o.modifiers.new('Condensation', 'NODES'); md.node_group = gcond
            gn_set(md, 'Seed', 3 + i * 17)
        rings[k] = e
    lid = build_lid(c); lid.parent = rings['top']; lid.data.materials.append(m_lid)
    tab, rivet = build_tab(c)
    tab_pivot = empty('CAN_tab_pivot', (0, 0, Z_PANEL + 0.0009), rings['top'], c)
    tab.parent = tab_pivot; tab.data.materials.append(m_tab)
    tab.rotation_euler = (math.radians(-2.0), 0, 0)
    rivet.parent = rings['top']; rivet.location = (0, 0, Z_PANEL + 0.0003); rivet.data.materials.append(m_tab)
    mouth = build_mouth(c); mouth.parent = rings['top']; mouth.data.materials.append(mat_mouth())
    mouth.scale = (1, 0.0, 1); hide(mouth, True)
    return dict(root=root, pivot=pivot, geo=geo, rings=rings, meshes=secs, lid=lid, tab=tab,
                tab_pivot=tab_pivot, rivet=rivet, mouth=mouth, water=water, m_label=m_label, coll=c)


def set_condensation(can, beads=1.0, mist=1.0, bead_scale=1.0):
    for o in can['meshes'].values():
        md = o.modifiers.get('Condensation')
        if md:
            gn_set(md, 'Beads', beads); gn_set(md, 'Mist', mist); gn_set(md, 'Bead Scale', bead_scale)
