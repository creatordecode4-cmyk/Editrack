"""Fine hair strands over the scanned hair mesh (Geometry Nodes, works in Eevee and Cycles).
Roots = hair vertices (stable under the rig, no popping), 3 strands each, combed away from the crown
along the surface, coloured from the hair texture, tips flutter with the shared wind curve.
Call build(body, rig) AFTER the armature/displace modifiers, so the strands ride the deformed, swaying hair.
"""
import bpy, math
from mathutils import Vector


def _sock(socks, name, typ=None):
    for s in socks:
        if s.name == name and (typ is None or s.type == typ) and s.enabled:
            return s
    for s in socks:
        if s.name == name and (typ is None or s.type == typ):
            return s
    raise KeyError(name)


def strand_material(base_img):
    m = bpy.data.materials.get('MAT_HairStrand') or bpy.data.materials.new('MAT_HairStrand')
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); P = N('ShaderNodeBsdfPrincipled'); L(P.outputs[0], out.inputs['Surface'])
    at = N('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'hairUV'
    tx = N('ShaderNodeTexImage'); tx.image = base_img; tx.interpolation = 'Linear'
    L(at.outputs['Vector'], tx.inputs['Vector'])
    gm = N('ShaderNodeGamma'); gm.inputs['Gamma'].default_value = 0.86; L(tx.outputs['Color'], gm.inputs['Color'])
    hi = N('ShaderNodeAttribute'); hi.attribute_type = 'GEOMETRY'; hi.attribute_name = 'tfac'   # 0 root .. 1 tip
    root = N('ShaderNodeMapRange'); L(hi.outputs['Fac'], root.inputs['Value'])
    root.inputs['From Max'].default_value = 0.35; root.inputs['To Min'].default_value = 0.55; root.inputs['To Max'].default_value = 1.08
    mul = N('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    L(gm.outputs[0], mul.inputs[6]); cc = N('ShaderNodeCombineColor')
    for i in range(3): L(root.outputs['Result'], cc.inputs[i])
    L(cc.outputs[0], mul.inputs[7]); L(mul.outputs[2], P.inputs['Base Color'])
    P.inputs['Roughness'].default_value = 0.42; P.inputs['Specular IOR Level'].default_value = 0.45
    P.inputs['Sheen Weight'].default_value = 0.0
    return m


def build(body, rig, H=1.778, per_root=2):
    # crown empty riding the head bone (strands comb away from it)
    crown = bpy.data.objects.get('HAIR_Crown') or bpy.data.objects.new('HAIR_Crown', None)
    if crown.name not in body.users_collection[0].objects: body.users_collection[0].objects.link(crown)
    crown.empty_display_size = 0.02
    crown_rest = Vector((0.0, -0.004 * H, 0.985 * H))            # top of the head, model rest space (faces -Y)
    crown.parent = rig; crown.parent_type = 'BONE'; crown.parent_bone = 'head'
    hb = rig.data.bones['head']
    # parent-bone space: origin at the bone TAIL, axes = bone matrix
    crown.matrix_parent_inverse.identity()
    crown.location = hb.matrix_local.inverted() @ crown_rest - Vector((0, hb.length, 0))

    ng = bpy.data.node_groups.new('GN_HairStrands', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes.new; L = ng.links.new
    gi, go = N('NodeGroupInput'), N('NodeGroupOutput')

    def vmath(op, a, b=None, scale=None):
        n = N('ShaderNodeVectorMath'); n.operation = op
        for i, v in ((0, a), (1, b)):
            if v is None: continue
            if isinstance(v, (tuple, Vector)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        if scale is not None:
            if isinstance(scale, (int, float)): n.inputs[3].default_value = scale
            else: L(scale, n.inputs[3])
        return n.outputs[1] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else n.outputs[0]

    def fmath(op, a, b=None, c=None, clamp=False):
        n = N('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in ((0, a), (1, b), (2, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]

    def rand(lo, hi, seed):
        n = N('FunctionNodeRandomValue'); n.data_type = 'FLOAT'
        _sock(n.inputs, 'Min', 'VALUE').default_value = lo; _sock(n.inputs, 'Max', 'VALUE').default_value = hi
        _sock(n.inputs, 'Seed', 'INT').default_value = seed
        return _sock(n.outputs, 'Value', 'VALUE')

    def named(name, typ):
        n = N('GeometryNodeInputNamedAttribute'); n.data_type = typ; n.inputs['Name'].default_value = name
        return n.outputs['Attribute']

    def store(geo, name, typ, val, domain='POINT'):
        n = N('GeometryNodeStoreNamedAttribute'); n.data_type = typ; n.domain = domain
        L(geo, n.inputs['Geometry']); n.inputs['Name'].default_value = name
        L(val, _sock(n.inputs, 'Value')); return n.outputs['Geometry']

    # 1) roots: hair vertices, with root normal + UV stored
    g = store(gi.outputs[0], 'rootN', 'FLOAT_VECTOR', N('GeometryNodeInputNormal').outputs[0])
    g = store(g, 'hairUV', 'FLOAT_VECTOR', named('UVMap', 'FLOAT_VECTOR'))
    m2p = N('GeometryNodeMeshToPoints'); m2p.mode = 'VERTICES'; L(g, m2p.inputs['Mesh'])
    sel = fmath('GREATER_THAN', named('MASK_Hair', 'FLOAT'), 0.3); L(sel, m2p.inputs['Selection'])
    dup = N('GeometryNodeDuplicateElements'); dup.domain = 'POINT'; L(m2p.outputs[0], dup.inputs['Geometry'])
    dup.inputs['Amount'].default_value = per_root - 1
    jn = N('GeometryNodeJoinGeometry'); L(m2p.outputs[0], jn.inputs[0]); L(dup.outputs['Geometry'], jn.inputs[0])
    pts = jn.outputs[0]
    # small root jitter on the surface so the 3 strands per vertex fan out
    nrm = named('rootN', 'FLOAT_VECTOR')
    jit = N('FunctionNodeRandomValue'); jit.data_type = 'FLOAT_VECTOR'
    _sock(jit.inputs, 'Min', 'VECTOR').default_value = (-0.004, -0.004, -0.004); _sock(jit.inputs, 'Max', 'VECTOR').default_value = (0.004, 0.004, 0.004)
    _sock(jit.inputs, 'Seed', 'INT').default_value = 3
    jv = _sock(jit.outputs, 'Value', 'VECTOR')
    jt = vmath('SUBTRACT', jv, vmath('SCALE', nrm, None, vmath('DOT_PRODUCT', jv, nrm)))
    sp = N('GeometryNodeSetPosition'); L(pts, sp.inputs['Geometry']); L(jt, sp.inputs['Offset']); pts = sp.outputs[0]

    # 2) comb direction: away from the crown, tangent to the surface, a little gravity, random fan
    ci = N('GeometryNodeObjectInfo'); ci.transform_space = 'RELATIVE'; ci.inputs['Object'].default_value = crown
    pos = N('GeometryNodeInputPosition').outputs[0]
    d = vmath('SUBTRACT', pos, ci.outputs['Location'])
    d = vmath('ADD', vmath('NORMALIZE', d), (0, 0, -0.45))                 # gravity: hair falls
    t = vmath('SUBTRACT', d, vmath('SCALE', nrm, None, vmath('DOT_PRODUCT', d, nrm)))
    t = vmath('NORMALIZE', t)
    rot = N('ShaderNodeVectorRotate'); rot.rotation_type = 'AXIS_ANGLE'
    L(t, rot.inputs['Vector']); L(nrm, rot.inputs['Axis']); L(rand(-0.5, 0.5, 11), rot.inputs['Angle'])
    t = rot.outputs[0]
    pts = store(pts, 'lift', 'FLOAT', rand(-0.0022, 0.0020, 21))
    pts = store(pts, 'seedw', 'FLOAT', rand(0.0, 100.0, 31))
    al = N('FunctionNodeAlignRotationToVector'); al.axis = 'Z'; L(t, al.inputs['Vector'])

    # 3) strand = straight line along +Z, scaled to its length, instanced on the roots
    ln = N('GeometryNodeCurvePrimitiveLine'); ln.inputs['End'].default_value = (0, 0, 1)
    rs = N('GeometryNodeResampleCurve'); L(ln.outputs[0], rs.inputs['Curve'])
    _sock(rs.inputs, 'Count').default_value = 5
    iop = N('GeometryNodeInstanceOnPoints'); L(pts, iop.inputs['Points']); L(rs.outputs[0], iop.inputs['Instance'])
    L(al.outputs[0], iop.inputs['Rotation'])
    slen = rand(0.014, 0.034, 41); sc = N('ShaderNodeCombineXYZ')
    for i in range(3): L(slen, sc.inputs[i])
    L(sc.outputs[0], iop.inputs['Scale'])
    real = N('GeometryNodeRealizeInstances'); L(iop.outputs[0], real.inputs[0])
    cur = real.outputs[0]

    # 4) shape + wind on the strand points
    f = N('GeometryNodeSplineParameter').outputs['Factor']
    f2 = fmath('MULTIPLY', f, f)
    rn = named('rootN', 'FLOAT_VECTOR')
    lift = fmath('MULTIPLY_ADD', named('lift', 'FLOAT'), f2, 0.0006)          # sit 1 mm off the shell, tips lift or tuck
    off = vmath('SCALE', rn, None, lift)
    st = N('GeometryNodeInputSceneTime'); secs = st.outputs['Seconds']
    w1 = fmath('SINE', fmath('MULTIPLY', secs, 2 * math.pi / 4.3))
    w2 = fmath('SINE', fmath('ADD', fmath('MULTIPLY', secs, 2 * math.pi / 1.9), 1.3))
    wind = fmath('ADD', fmath('MULTIPLY_ADD', w1, 0.35, 0.45), fmath('MULTIPLY', w2, 0.2), clamp=True)
    nz = N('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 9.0
    nz.inputs['Detail'].default_value = 1.0
    L(vmath('ADD', pos, (0, 0, 0)), nz.inputs['Vector'])
    L(fmath('ADD', fmath('MULTIPLY', secs, 1.6), named('seedw', 'FLOAT')), nz.inputs['W'])
    flut = vmath('SUBTRACT', nz.outputs['Color'], (0.5, 0.5, 0.5))
    f15 = fmath('POWER', f, 1.5)
    amp = fmath('MULTIPLY', f15, fmath('MULTIPLY_ADD', wind, 0.007, 0.002))
    off = vmath('ADD', off, vmath('SCALE', flut, None, amp))
    push = fmath('MULTIPLY', f15, fmath('MULTIPLY', wind, 0.005))           # gust pushes tips into the room (local -X)
    off = vmath('ADD', off, vmath('SCALE', (-1.0, 0.0, 0.25), None, push))
    sp2 = N('GeometryNodeSetPosition'); L(cur, sp2.inputs['Geometry']); L(off, sp2.inputs['Offset'])
    rad = N('GeometryNodeSetCurveRadius'); L(sp2.outputs[0], rad.inputs['Curve'])
    L(fmath('MULTIPLY', fmath('MULTIPLY_ADD', f, -0.65, 1.0), 0.00023), rad.inputs['Radius'])
    # this headless build does not render curve hair, so strands become thin 3-sided tubes (render everywhere)
    cg = store(rad.outputs[0], 'tfac', 'FLOAT', N('GeometryNodeSplineParameter').outputs['Factor'])
    prof = N('GeometryNodeCurvePrimitiveCircle'); prof.mode = 'RADIUS'; prof.inputs['Resolution'].default_value = 3
    prof.inputs['Radius'].default_value = 1.0
    c2m = N('GeometryNodeCurveToMesh'); L(cg, c2m.inputs['Curve']); L(prof.outputs[0], c2m.inputs['Profile Curve'])
    L(named('radius', 'FLOAT'), c2m.inputs['Scale'])
    ss = N('GeometryNodeSetShadeSmooth'); L(c2m.outputs[0], ss.inputs[0])
    base_img = bpy.data.images.get('boy_basecolor_clean') or [i for i in bpy.data.images if 'basecolor' in i.name][0]
    sm = N('GeometryNodeSetMaterial'); L(ss.outputs[0], sm.inputs['Geometry'])
    sm.inputs['Material'].default_value = strand_material(base_img)
    out = N('GeometryNodeJoinGeometry'); L(gi.outputs[0], out.inputs[0]); L(sm.outputs[0], out.inputs[0])
    L(out.outputs[0], go.inputs[0])
    md = body.modifiers.new('HairStrands', 'NODES'); md.node_group = ng
    if 'MAT_HairStrand' not in [m.name for m in body.data.materials if m]:
        body.data.materials.append(bpy.data.materials['MAT_HairStrand'])
    return md
