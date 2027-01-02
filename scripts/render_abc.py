"""Render output frames 0-374 (parts A, B, C) -> renders/abc_v2/####.png. Skips finished frames, so run it again to resume. A frame only gets its name once it is complete.
Usage: render_abc.py [WORKERS=4] [FRAMES like 225:375 or 300]"""
import os, sys, shutil, subprocess
D = "renders/abc_v2/"
def work(todo):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cv2; cv2.setNumThreads(1); A = C = None
    for n in todo:
        p = f"{D}{n:04d}.png"
        if os.path.exists(p): continue
        if n < 120:
            if A is None: import comp_part_a as A
            im = A.frame(n)
        elif n < 225: shutil.copyfile(f"renders/{'wake' if n < 185 else 'table'}/{n-120:04d}.png", p + ".part"); os.replace(p + ".part", p); continue        # approved phone shot; 120-184 with even motion (smooth_wake.py)
        else:
            if C is None: import comp_part_c as C
            im = C.frame(n)
        ok, b = cv2.imencode(".png", im); assert ok; open(p + ".part", "wb").write(b.tobytes()); os.replace(p + ".part", p)
if __name__ == "__main__":
    os.makedirs(D, exist_ok=True)
    if sys.argv[1:2] == ["--worker"]: work(list(map(int, sys.argv[2].split(",")))); sys.exit()
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 4; want = [j for a in (sys.argv[2:] or ["0:375"]) for j in (range(*map(int, a.split(":"))) if ":" in a else [int(a)])]; todo = [n for n in want if not os.path.exists(f"{D}{n:04d}.png")]; print("to render:", len(todo), flush=True)
    ps = [subprocess.Popen([sys.executable, __file__, "--worker", ",".join(map(str, todo[i::nw]))]) for i in range(nw) if todo[i::nw]]; bad = [p.wait() for p in ps]; miss = [n for n in want if not os.path.exists(f"{D}{n:04d}.png")]; print("missing:", miss); sys.exit(bool(miss or any(bad)))
