"""renders Poly Haven trees and bushes to one picture with transparency: cheap plants for the far edge.  usage: python mine_cards.py <folder with ph/>"""
import sys, json, math, bpy, numpy as np
from mathutils import Vector
from PIL import Image
SRC = sys.argv[1] + '/'; L = [('island_tree_02', None, 4.6), ('tree_small_02', None, 5.0), ('searsia_lucida', '_b_', 1.5), ('searsia_lucida', '_e_', 1.3)]; A = Image.new('RGBA', (1024, 1024)); out = []
for i, (n, only, h) in enumerate(L):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=f'{SRC}ph/{n}/{n}.gltf'); O = [o for o in sc.objects if o.type == 'MESH']
    for o in list(O):
        if only and only not in o.name: bpy.data.objects.remove(o); O.remove(o)
    P = np.array([o.matrix_world @ Vector(c) for o in O for c in o.bound_box]); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; w = max(hi[0] - lo[0], .1); H = hi[2] - lo[2]
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = max(w, H) * 1.02; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); co.location = (c[0], lo[1] - 20, c[2]); co.rotation_euler = (math.pi / 2, 0, 0); sc.camera = co; sc.render.resolution_x = sc.render.resolution_y = 512; sc.render.film_transparent = True
    W = bpy.data.worlds.new('w'); sc.world = W; W.use_nodes = True; bg = next(q for q in W.node_tree.nodes if q.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1.25; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'; sc.view_settings.view_transform = 'Standard'; sc.render.filepath = SRC + f'card{i}.png'; bpy.ops.render.render(write_still=True)
    im = Image.open(SRC + f'card{i}.png').convert('RGBA'); a = np.asarray(im).copy(); m = a[..., 3] > 90; ys, xs = np.where(m); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    from scipy import ndimage
    q = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True); a[..., :3] = a[q[0], q[1], :3]; im = Image.fromarray(a); X, Y = i % 2 * 512, i // 2 * 512; A.paste(im, (X, Y)); out.append({'uv': [(X + x0) / 1024, 1 - (Y + y1) / 1024, (X + x1) / 1024, 1 - (Y + y0) / 1024], 'asp': (x1 - x0) / (y1 - y0), 'h': h}); print(n, w, H, flush=True)
A.save(SRC + 'cards.png'); json.dump(out, open(SRC + 'cards.json', 'w'))
