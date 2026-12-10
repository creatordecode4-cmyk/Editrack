"""Find frames where headless Chrome returned a tiled (repeated) image.

Chrome sometimes composites a liquid-glass frame as a grid of tiny copies of
itself. Such a frame looks almost identical to itself shifted by one tile.

Usage: python3 scripts/find_tiled_frames.py out/seq   -> prints bad frame numbers
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def tiled(path: Path) -> bool:
    f = np.asarray(Image.open(path).convert("L").resize((96, 54)), dtype=float)
    bx = min(np.abs(f[:, :-dx] - f[:, dx:]).mean() for dx in range(20, 60))
    by = min(np.abs(f[:-dy] - f[dy:]).mean() for dy in range(10, 34))
    return bx < 3 and by < 3


def main() -> None:
    folder = Path(sys.argv[1])
    bad = []
    for p in sorted(folder.glob("*.jpeg")) + sorted(folder.glob("*.jpg")):
        if tiled(p):
            bad.append(int("".join(c for c in p.stem if c.isdigit())))
    print(" ".join(map(str, bad)))


if __name__ == "__main__":
    main()
