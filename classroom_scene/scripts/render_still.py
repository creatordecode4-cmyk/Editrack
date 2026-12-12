import bpy, sys, time
a = sys.argv[sys.argv.index('--')+1:]
blend, engine, frame, pct, out = a[0], a[1], int(a[2]), int(a[3]), a[4]
samples = int(a[5]) if len(a) > 5 else 64
bpy.ops.wm.open_mainfile(filepath=blend)
s = bpy.context.scene
s.render.engine = engine
s.render.resolution_percentage = pct
if engine == 'CYCLES':
    s.cycles.device = 'CPU'; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'; s.render.threads_mode = 'AUTO'
else:
    s.eevee.taa_render_samples = samples
s.frame_set(frame)
s.render.filepath = out
t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER_TIME', engine, frame, round(time.time()-t, 1))
