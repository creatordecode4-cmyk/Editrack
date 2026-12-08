"""Per-shot premium background sets (fix-prompt Phase 2, light look).

Each design lives in its own module anim/backgrounds/<name>.py with
    SHOTS = [shot ids it dresses]
    def apply(ctx, shot): ...   # called by run_shot.py AFTER the shot's build(ctx); adds set geometry,
                                # materials, practical lights and (if needed) re-tunes the world for that shot.
Modules are discovered automatically from their SHOTS list (no central edits, so designs can be built in
parallel). A shot with no module keeps the default taupe world.
Disable all sets with MAC_BG=off (for old-vs-new comparisons).
"""
import importlib
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def registry():
    reg = {}
    for fn in sorted(os.listdir(HERE)):
        if fn.endswith(".py") and not fn.startswith("_"):
            name = fn[:-3]
            mod = importlib.import_module(f"backgrounds.{name}")
            for s in getattr(mod, "SHOTS", []):
                reg[s] = name
    return reg


def apply(ctx, shot):
    if os.environ.get("MAC_BG", "on") == "off":
        return None
    name = registry().get(shot)
    if not name:
        return None
    mod = importlib.import_module(f"backgrounds.{name}")
    mod.apply(ctx, shot)
    return name
