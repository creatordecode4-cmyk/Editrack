"""Shot 12 (0:53-0:57) Packshot: locked 85 mm, the approved hero look. (Placeholder until the shot agent replaces it.)"""
import lib

SHOT = dict(id=12)


def build(ctx):
    cam, aim = lib.camera_rig(ctx, lens=50.0, fstop=4.0)
    cam.location = (0.0, -0.55, 0.10)
    aim.location = (0.0, 0.0, 0.067)
