"""Render the sneaker. Usage: render_shoe.py BLEND OUTDIR SAMPLES SCALE THREADS VIEW... ; views: side front back top sole q (three-quarter, 1080x1920) parts (layers apart); or a close-up view,x0,y0,x1,y1"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); import bpy, shoe_bl as B; from mathutils import Vector
blend, out, spp, k, thr = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]); views = sys.argv[6:]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); sc = bpy.context.scene; B.cycles(sc, spp, threads=thr); sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 4; os.makedirs(out, exist_ok=True); C = B.sheet_cams()
C["q"] = B.cam("CAM_q", (-690, -980, 430), (150, 0, 62), lens=100, res=(1080, 1920), roll=(0, 0, 1)); C["parts"] = B.cam("CAM_parts", (-560, -900, 330), (150, 0, 95), lens=72, res=(1080, 1920), roll=(0, 0, 1))
B.world(.44)
B.area("LGT_Top", (120, -60, 900), (150, 0, 60), (900, 700), 4.3); B.area("LGT_Key", (-420, -820, 430), (130, 0, 70), (520, 520), 3.4); B.area("LGT_Rim", (520, 600, 420), (150, 0, 70), (300, 500), 2.0)
def floor(on):
    o = bpy.data.objects.get("FLOOR")
    if on and not o: bpy.ops.mesh.primitive_plane_add(size=6, location=(.15, 0, -.0002)); o = bpy.context.object; o.name = "FLOOR"; o.is_shadow_catcher = True
    if o: o.hide_render = not on
for v in views:
    fl = v in ("side", "front", "back", "q"); floor(fl); f = bpy.data.objects.get("FLOOR"); sc.render.film_transparent = True
    if f: f.hide_render = True
    if v == "sole": B.area("LGT_Sole", (-420, -620, -260), (150, 0, 0), (260, 260), 6); B.area("LGT_Sole2", (600, 500, -600), (150, 0, 0), (400, 400), 2)
    if v == "parts":
        for p, z in dict(laces=124, tongue=84, upper=42, insole=2, midsole=-44, strip=-71, outsole=-98).items(): bpy.data.objects["PART_" + p].location.z = z*B.U
    if "," in v:                                                            # close-up: view,x0,y0,x1,y1 (fractions, from the top left)
        n, *b = v.split(","); b = [float(x) for x in b]; sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = b[0], b[2], 1 - b[3], 1 - b[1]; B.shot(sc, C[n], f"{os.path.abspath(out)}/z_{n}_{views.index(v)}.png", k); continue
    B.shot(sc, C[v], f"{os.path.abspath(out)}/{v}.png", k)
    if fl:                                                                  # the shadow alone; the shoe is a hole that still casts it
        f.hide_render = False; S_ = [o for o in bpy.data.collections["SHOE"].all_objects if o.type == "MESH"]
        for o in S_: o.is_holdout = True
        B.shot(sc, C[v], f"{os.path.abspath(out)}/{v}_shadow.png", k)
        for o in S_: o.is_holdout = False
