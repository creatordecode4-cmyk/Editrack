"""Gate 2 look-dev stills: python3 lookdev.py black|white|red|console|lineup [samples]"""
import bpy, sys, os, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build_scene as bs, build_console as bk, materials as mt
OUT = os.path.join(HERE, 'out', 'gate2'); os.makedirs(OUT, exist_ok=True)


def still(name, samples=64, res=(960, 540)):
    sc = bs.new_scene(res, samples)
    bs.build_floor(); bs.build_fog()
    if name in ('black', 'white', 'red'):
        O = bs.place_controller(name, loc=(0, 0, 0.088), tilt=64, yaw=-16, roll=4)
        bs.build_lights(name, (0, 0, 0.088))
        bs.set_ring(0, 0.55, 1.0); bs.set_ring(1, 1.25, 0.55)
        cam = bs.camera('CAM', (0.13, -0.58, 0.175), (0.0, 0.0, 0.04), 50, 5.6, focus=(0.0, -0.03, 0.09))
    elif name == 'macro':
        O = bs.place_controller('black', loc=(0, 0, 0.088), tilt=64, yaw=-16, roll=4)
        bs.build_lights('black', (0, 0, 0.088))
        bs.set_ring(0, 0.55, 1.0)
        bpy.context.view_layer.update()
        from mathutils import Vector
        p = O['stickL'].matrix_world.translation.copy()
        tgt = p + Vector((0.012, 0.0, 0.012))
        cam = bs.camera('CAM', tgt + Vector((-0.115, -0.235, 0.105)), tgt, 100, 11.0, focus=p + Vector((0, -0.006, 0.004)))
    elif name == 'console':
        O = bk.build_console('PS'); mt.apply_console(O)
        O['root'].rotation_euler = (0, 0, math.radians(-28))
        bs.build_lights('console', (0, 0, 0.22), scale=1.9)
        bs.set_ring(0, 0.9, 1.0); bs.set_ring(1, 1.8, 0.5)
        cam = bs.camera('CAM', (0.22, -1.25, 0.30), (0.0, 0.0, 0.205), 50, 5.6)
    sc.camera = cam
    sc.render.filepath = os.path.join(OUT, f'lookdev_{name}.png')
    t = time.time(); bpy.ops.render.render(write_still=True)
    print('WROTE %s  %.1fs' % (sc.render.filepath, time.time() - t))


if __name__ == '__main__':
    q = len(sys.argv) > 3
    still(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 64, (480, 270) if q else (960, 540))
