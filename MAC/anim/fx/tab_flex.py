"""Flexing ring-pull for shot 3 (phase 3, fix item 13): the tab BENDS like 0.3 mm aluminium sheet.

The base tab (lib._tab_geometry, shot-1 fix) is a curve object that the old shot levered rigidly about its
origin, rivet island included. A real stay-on tab is riveted down through its island (inside the U-shaped
hinge lance); lifting the finger end bends the sheet across the web where the island joins the body, the
nose presses the score until it ruptures (the pop), and the stiffened arms flex under that load.

make_flex_tab(ctx) converts CAN_Tab + its rolled curl (CAN_Tab_Hem) into one mesh in tab space, adds interior
vertices to the long fill triangles of the flat caps (so the sheet can bend smoothly), hides the curve
originals (CAN_Tab keeps its object/transform for anything that reads it) and drives a Geometry Nodes
deformation with three keyable angles:
  A   body angle about the hinge line (tab-local y = HINGE_Y): the island stays riveted, the body hinges.
      The bend is spread over the web (y 2.6 -> 3.2 mm) and creased at the U-slot ends, like a real hinge.
  Bf  finger-arm bow (extra angle growing toward the finger end): the arm curls up under load, then whips
      / rings elastically when the score lets go.
  Bn  nose lag: the nose is held by the score while the finger rises (nose arm bent back), released at the pop.
The material is a copy of lib's anodised tab metal reading REST coordinates (no texture swimming on the
bent sheet) and a per-point rotated brushing tangent.
"""
import math

import bpy

HINGE_Y = 0.0023          # tab-local y of the hinge line (where the island's web meets the body)
RIVET_C = (0.0, 0.001)    # rivet / island centre (lib._tab_geometry)


def _tab_mesh(ctx, max_edge=0.0004):
    import bmesh
    tab = bpy.data.objects["CAN_Tab"]
    hem = bpy.data.objects.get("CAN_Tab_Hem")
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    inv = tab.matrix_world.inverted()
    for o in [tab] + ([hem] if hem else []):
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(inv @ o.matrix_world)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    # flat caps come out of the curve fill as long slivers spanning the whole tab: give them interior
    # vertices (<= max_edge) so the hinge / arm bends follow the sheet instead of cutting chords through it
    for _ in range(12):
        bm.normal_update()
        cap = {f for f in bm.faces if abs(f.normal.z) > 0.7}
        long_e = [e for e in bm.edges if e.calc_length() > max_edge and any(f in cap for f in e.link_faces)]
        if not long_e:
            break
        bmesh.ops.subdivide_edges(bm, edges=long_e, cuts=1, use_grid_fill=False)
        ng = [f for f in bm.faces if len(f.verts) > 4 or (len(f.verts) == 4 and abs(f.normal.z) > 0.7)]
        if ng:
            bmesh.ops.triangulate(bm, faces=ng)
    bm.normal_update()
    cap = [f for f in bm.faces if abs(f.normal.z) > 0.7]
    inner = [e for e in bm.edges if all(f in set(cap) for f in e.link_faces) and len(e.link_faces) == 2]
    try:
        bmesh.ops.beautify_fill(bm, faces=cap, edges=inner)
    except Exception:
        pass
    me = bpy.data.meshes.new("FX_S3_TabFlex")
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def _flex_nodes(name):
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    io = ng.interface
    io.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for s in ("A", "Bf", "Bn"):
        io.new_socket(s, in_out="INPUT", socket_type="NodeSocketFloat")
    io.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links.new
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")

    def M(op, a=None, b=None, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def ss(v, lo, hi):
        mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value = lo; mr.inputs["From Max"].default_value = hi
        L(v, mr.inputs["Value"]); return mr.outputs["Result"]

    pos = N.new("GeometryNodeInputPosition")
    sp = N.new("ShaderNodeSeparateXYZ"); L(pos.outputs[0], sp.inputs[0])
    x, y, z = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    r = M("SQRT", M("ADD", M("MULTIPLY", x, x), M("POWER", M("SUBTRACT", y, RIVET_C[1]), 2.0)))
    # body weight: 1 outside the U lance (the 0.22 mm slot r 2.19-2.41 mm separates island and body), and
    # across the web beyond the slot ends it ramps 0 -> 1 over 1 mm (the hinge bend)
    w = M("MAXIMUM", ss(r, 0.00220, 0.00240), ss(y, 0.0026, 0.0032))   # short web: a visible kink
    sf = ss(y, 0.0045, 0.0158)                       # finger arm: bow grows toward the finger end
    sn = M("SUBTRACT", 1.0, ss(y, -0.0044, 0.0005))  # nose arm: lag grows toward the nose tip
    th = M("MULTIPLY", w, M("SUBTRACT", M("ADD", gi.outputs["A"], M("MULTIPLY", gi.outputs["Bf"], sf)),
                            M("MULTIPLY", gi.outputs["Bn"], sn)))
    c = M("COSINE", th); s = M("SINE", th)
    yr = M("SUBTRACT", y, HINGE_Y)
    y2 = M("ADD", HINGE_Y, M("SUBTRACT", M("MULTIPLY", yr, c), M("MULTIPLY", z, s)))
    z2 = M("ADD", M("MULTIPLY", yr, s), M("MULTIPLY", z, c))
    cmb = N.new("ShaderNodeCombineXYZ"); L(x, cmb.inputs[0]); L(y2, cmb.inputs[1]); L(z2, cmb.inputs[2])
    tan = N.new("ShaderNodeCombineXYZ"); tan.inputs[0].default_value = 0.0; L(c, tan.inputs[1]); L(s, tan.inputs[2])
    st1 = N.new("GeometryNodeStoreNamedAttribute"); st1.data_type = "FLOAT_VECTOR"; st1.domain = "POINT"
    st1.inputs["Name"].default_value = "rest_co"
    L(gi.outputs["Geometry"], st1.inputs["Geometry"]); L(pos.outputs[0], st1.inputs["Value"])
    st2 = N.new("GeometryNodeStoreNamedAttribute"); st2.data_type = "FLOAT_VECTOR"; st2.domain = "POINT"
    st2.inputs["Name"].default_value = "flex_tan"
    L(st1.outputs[0], st2.inputs["Geometry"]); L(tan.outputs[0], st2.inputs["Value"])
    setp = N.new("GeometryNodeSetPosition")
    L(st2.outputs[0], setp.inputs["Geometry"]); L(cmb.outputs[0], setp.inputs["Position"])
    L(setp.outputs[0], go.inputs[0])
    return ng


def _flex_material(src):
    m = src.copy(); m.name = "MAT_S3_TabFlex"
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    rest = N.new("ShaderNodeAttribute"); rest.attribute_name = "rest_co"; rest.attribute_type = "GEOMETRY"
    for n in [n for n in N if n.bl_idname == "ShaderNodeTexCoord"]:
        for lk in list(n.outputs["Object"].links):
            L(rest.outputs["Vector"], lk.to_socket)
    tan = N.new("ShaderNodeAttribute"); tan.attribute_name = "flex_tan"; tan.attribute_type = "GEOMETRY"
    for vt in [n for n in N if n.bl_idname == "ShaderNodeVectorTransform"]:
        L(tan.outputs["Vector"], vt.inputs["Vector"])
    return m


def make_flex_tab(ctx):
    """Returns (flex object, modifier). Key the modifier inputs with key_flex()."""
    tab = bpy.data.objects["CAN_Tab"]
    hem = bpy.data.objects.get("CAN_Tab_Hem")
    me = _tab_mesh(ctx)
    o = bpy.data.objects.new("FX_S3_TabFlex", me); ctx.sc.collection.objects.link(o)
    o.parent = tab.parent; o.matrix_parent_inverse = tab.matrix_parent_inverse.copy()
    o.location = tab.location.copy(); o.rotation_euler = tab.rotation_euler.copy(); o.scale = tab.scale.copy()
    src = tab.active_material or tab.data.materials[0]
    me.materials.append(_flex_material(src))
    md = o.modifiers.new("Flex", "NODES"); md.node_group = _flex_nodes("GN_S3_TabFlex")
    for ob in [tab] + ([hem] if hem else []):
        ob.hide_render = True; ob.hide_viewport = True
    return o, md


def socket_id(md, name):
    for it in md.node_group.interface.items_tree:
        if getattr(it, "in_out", None) == "INPUT" and it.name == name:
            return it.identifier
    raise KeyError(name)


def key_flex(o, md, name, keys):
    sock = getattr(md.properties.inputs, socket_id(md, name))      # Blender 5.x modifier input struct
    path = sock.path_from_id("value")
    for f, v in keys:
        sock.value = float(v)
        o.keyframe_insert(path, frame=f)
