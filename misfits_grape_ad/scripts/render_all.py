"""Render the whole film as resumable PNG sequences, several single-thread workers side by side.

On a CPU-only box most of the per-frame cost outside sampling (scene sync, BVH, denoise, compositor) is
single-threaded, so N one-thread workers beat one N-thread render by about 10 %.
Frames that already exist are skipped, so this can be stopped and re-run at any time.

  python3 scripts/render_all.py                      # all shots, 4 workers
  python3 scripts/render_all.py --shots 5,6          # only some shots
  python3 scripts/render_all.py --budget-min 90      # stop launching new chunks after 90 minutes
"""
import os, sys, time, argparse, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
SHOTS = {1: (1, 72), 2: (73, 168), 3: (169, 264), 4: (265, 384), 5: (385, 528), 6: (529, 648), 7: (649, 744), 8: (745, 912)}

ap = argparse.ArgumentParser()
ap.add_argument('--shots', default='1,2,3,4,5,6,7,8'); ap.add_argument('--workers', type=int, default=4)
ap.add_argument('--chunk', type=int, default=8); ap.add_argument('--budget-min', type=float, default=1e9)
ap.add_argument('--out', default=P('render', 'final'))
a = ap.parse_args()


def todo(s, f0, f1):
    return [f for f in range(f0, f1 + 1) if not os.path.exists(os.path.join(a.out, 'shot%d' % s, 'f%04d.png' % f))]


chunks = []
for s in (int(v) for v in a.shots.split(',')):
    f0, f1 = SHOTS[s]
    for c0 in range(f0, f1 + 1, a.chunk):
        c1 = min(f1, c0 + a.chunk - 1)
        if todo(s, c0, c1):
            chunks.append((s, c0, c1))
total = sum(len(todo(*c)) for c in chunks)
print('%d frames to render in %d chunks, %d workers' % (total, len(chunks), a.workers), flush=True)
t0 = time.time(); running = []; done_frames = 0
os.makedirs(P('work', 'logs'), exist_ok=True)
while chunks or running:
    for p, c, n in running[:]:
        if p.poll() is not None:
            running.remove((p, c, n))
            left = len(todo(*c)); done_frames += n - left
            el = time.time() - t0
            print('[%5.1f min] shot %d frames %d-%d %s  | %d/%d frames, %.1f s/frame wall' % (
                el / 60, c[0], c[1], c[2], 'ok' if left == 0 else 'INCOMPLETE (%d left, exit %s)' % (left, p.returncode),
                done_frames, total, el / max(1, done_frames)), flush=True)
    while chunks and len(running) < a.workers and (time.time() - t0) / 60 < a.budget_min:
        c = chunks.pop(0)
        log = open(P('work', 'logs', 'shot%d_%04d.log' % (c[0], c[1])), 'w')
        p = subprocess.Popen([sys.executable, '-W', 'ignore', P('scripts', 'render_shot.py'), '--shot', str(c[0]), '--mode', 'final',
                              '--frames', '%d-%d' % (c[1], c[2]), '--threads', '1', '--out', os.path.join(a.out, 'shot%d' % c[0])],
                             stdout=log, stderr=subprocess.STDOUT)
        running.append((p, c, len(todo(*c))))
    if chunks and not running:
        print('time budget reached, %d chunks left - run again to continue' % len(chunks), flush=True); break
    time.sleep(2)
print('finished this run: %d frames in %.1f min' % (done_frames, (time.time() - t0) / 60), flush=True)
