"""Tool check only: renders a throwaway cube with Cycles CPU + denoise. Usage: check_blender.py OUT.png"""
import sys, time, bpy
bpy.ops.wm.read_factory_settings(use_empty=False)  # default cube, light, camera
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.device = "CPU"
s.cycles.samples = 16
s.cycles.use_denoising = True
s.cycles.denoiser = "OPENIMAGEDENOISE"
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 540, 960, 100
s.render.image_settings.file_format = "PNG"
s.render.filepath = sys.argv[1]
t = time.time()
bpy.ops.render.render(write_still=True)
print(f"BLENDER {bpy.app.version_string} cycles+OIDN ok, {time.time()-t:.1f}s at 540x960, 16 samples")
