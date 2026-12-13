"""Assemble the console from ad/cache/console_parts.npz (headless bpy).
build_console(name) -> dict of objects: root, panelR, panelL, core, ventsR/L, ledR/L, stand, ports.
Frame (metres): x width, y depth (front = -y), z up, origin at the centre of the footprint.
"""
import bpy, os, math, numpy as np
from mathutils import Vector
import build_controller as bc

HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, 'cache'); MM = 0.001
_C = None


def build_console(name='PS', collection=None):
    global _C
    if _C is None:
        _C = dict(np.load(os.path.join(CACHE, 'console_parts.npz')))
    P = _C
    col = collection or bpy.context.scene.collection
    root = bpy.data.objects.new(name, None); col.objects.link(root); root.empty_display_size = 0.05
    O = {'root': root}

    def add(key, me, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        ob = bc.new_obj(f'{name}_{key}', me, root, loc, rot, col); ob.scale = scale; ob['part'] = key; O[key] = ob; return ob

    for k in ('panel', 'vents', 'led'):
        me = bc.np_mesh('PSM_' + k, P[k + '_v'], P[k + '_f'], P[k + '_n'])
        add(k + 'R', me); add(k + 'L', me, scale=(-1, 1, 1))
    add('core', bc.np_mesh('PSM_core', P['core_v'], P['core_f'], P['core_n']))
    # stand: low gloss-black disc
    prof = [(0.0, 0.0), (76.0, 0.0)] + bc.arc((76.0, -3.0), 3.0, 90, 0, 8) + bc.arc((76.0, -9.0), 3.0, 0, -90, 8) + [(0.0, -12.0)]
    add('stand', bc.lathe('PSM_stand', prof, seg=128), (0, 6, 12.0))
    # front I/O on the flat front of the core (dark insets) -- positions approximate
    fy = float(P['core_front_y']) - 0.06
    def slot(w, h, r=None, n=10):
        r = r or min(w, h) / 2
        pts = []
        for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
            pts += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cz + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
        return pts
    polys = []
    for (w, h, z, r) in ((5.4, 12.6, 96.0, 0.9), (3.2, 8.6, 120.0, 1.6), (2.6, 11.0, 44.0, 1.3), (2.6, 7.0, 62.0, 1.3)):
        polys.append([(x, z + zz) for x, zz in slot(w, h, r)])
    me = bpy.data.meshes.new('PSM_ports')
    vs, fs = [], []
    for poly in polys:
        o = len(vs); vs += [(x * MM, fy * MM, z * MM) for x, z in poly]; fs.append(list(range(o, o + len(poly)))[::-1])
    me.from_pydata(vs, [], fs); me.update()
    add('ports', me)
    return O


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    O = build_console('PS'); print(list(O))
