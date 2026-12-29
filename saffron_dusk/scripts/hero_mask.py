"""Exact anti-aliased bottle mask for the locked end pose (frame 656)."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,film
F=film.Film(); F.pose(656); w=F.sc
for o in w.collection.all_objects:
    if o.type=='MESH' and not (o.name[:4] in('BTL_','LBL_','CAP_')): o.hide_render=True
w.render.film_transparent=True; w.render.image_settings.color_mode='RGBA'; w.cycles.samples=16; w.cycles.use_denoising=False; w.render.threads_mode='FIXED'; w.render.threads=1
w.render.resolution_x,w.render.resolution_y=1920,1080; w.render.filepath=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/tex/hero_mask.png'; bpy.ops.render.render(write_still=True)
