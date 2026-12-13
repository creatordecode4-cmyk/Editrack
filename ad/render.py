"""Render a layer as a resumable PNG sequence (CPU friendly: frames that already exist are skipped).

  python3 render.py black            # frames of the layer, 640x360 / 24 spp (animatic)
  python3 render.py red 480 900 --res 1920 1080 --spp 96 --out final
  python3 render.py white --frames 260,330,395   # just these frames (tests)
Output: ad/out/<out>/<layer>/f_0000.png + f_0000.json (pulse, projected light-bar position for the star matte).
"""
import bpy, os, sys, json, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import animate as an


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('layer'); ap.add_argument('a', nargs='?', type=int); ap.add_argument('b', nargs='?', type=int)
    ap.add_argument('--res', nargs=2, type=int, default=[640, 360]); ap.add_argument('--spp', type=int, default=24)
    ap.add_argument('--out', default='anim'); ap.add_argument('--frames', default=''); ap.add_argument('--noblur', action='store_true')
    ap.add_argument('--step', type=int, default=1)
    A = ap.parse_args()
    la, lb = an.LAYERS[A.layer]
    a = la if A.a is None else A.a; b = lb if A.b is None else A.b
    frames = [int(x) for x in A.frames.split(',')] if A.frames else list(range(a, b, A.step))
    out = os.path.join(HERE, 'out', A.out, A.layer); os.makedirs(out, exist_ok=True)
    todo = [f for f in frames if not os.path.exists(os.path.join(out, 'f_%04d.png' % f))]
    if not todo:
        print('nothing to do'); return
    t0 = time.time()
    S = an.build(A.layer, tuple(A.res), A.spp)
    if A.noblur: S['scene'].render.use_motion_blur = False
    an.bake(S, min(todo), max(todo)); an.linearise()
    print('built + baked in %.1fs, %d frames to render' % (time.time() - t0, len(todo)), flush=True)
    sc = S['scene']; times = []
    for f in todo:
        t = time.time()
        meta = an.apply(S, f)
        sc.render.filepath = os.path.join(out, 'f_%04d.png' % f)
        bpy.ops.render.render(write_still=True)
        with open(os.path.join(out, 'f_%04d.json' % f), 'w') as fh: json.dump(meta, fh)
        times.append(time.time() - t)
        print('frame %d  %.1fs  (avg %.1fs, left %.0f min)' % (f, times[-1], sum(times) / len(times), (len(todo) - len(times)) * sum(times) / len(times) / 60), flush=True)


if __name__ == '__main__':
    main()
