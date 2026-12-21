"""Render settings, restrained compositor, resumable frame loop."""
import bpy, os, time, json
from .common import *


def setup_render(scene, res=(1280, 720), samples=32, noise=0.04, motion_blur=True, bounces=12, fast=False, threads=0, shutter=0.5):
    r = scene.render
    r.engine = 'CYCLES'
    cy = scene.cycles
    cy.device = 'CPU'
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = noise
    cy.adaptive_min_samples = max(4, samples // 3)
    cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'
    cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    cy.denoising_prefilter = 'FAST' if fast else 'ACCURATE'
    cy.max_bounces = bounces
    cy.diffuse_bounces = 2 if fast else 3
    cy.glossy_bounces = min(bounces, 6)
    cy.transmission_bounces = bounces
    cy.volume_bounces = 1
    cy.transparent_max_bounces = 16
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 0.6
    cy.sample_clamp_indirect = 4.0
    cy.sample_clamp_direct = 0.0
    r.use_persistent_data = True
    r.use_motion_blur = motion_blur
    r.motion_blur_shutter = shutter
    r.motion_blur_position = 'START'
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    r.fps = FPS
    r.film_transparent = False
    r.threads_mode = 'FIXED' if threads else 'AUTO'
    if threads:
        r.threads = threads
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.compression = 20
    vs = scene.view_settings
    try:
        vs.view_transform = 'AgX'
        vs.look = 'AgX - Medium High Contrast'
    except Exception as e:
        print('[render] view transform fallback:', e)
    vs.exposure = 0.0
    scene.frame_start, scene.frame_end = 1, TOTAL


def setup_clay(scene, res=(480, 270)):
    """grey-material animatic: one override material, few samples"""
    setup_render(scene, res, samples=6, noise=0.2, motion_blur=False, bounces=3, fast=True)
    m = bpy.data.materials.get('MAT_Clay')
    if m is None:
        m, n, l, b, out = new_mat('MAT_Clay')
        sset(b, Base_Color=(0.45, 0.45, 0.47, 1), Roughness=0.6)
    scene.view_layers[0].material_override = m
    scene.cycles.use_denoising = True
    scene.cycles.denoising_prefilter = 'FAST'


def setup_compositor(scene, glare=0.35, distortion=0.012, dispersion=0.012, vignette=0.38):
    """Soft bloom on highlights, very light barrel distortion + chromatic aberration, vignette.
    Fine grain is added after the upscale, at encode time (see assemble.py)."""
    try:
        if V >= (5, 0, 0):
            g = bpy.data.node_groups.new('COMP_Finish', 'CompositorNodeTree')
            scene.compositing_node_group = g
            g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
            out = g.nodes.new('NodeGroupOutput')
        else:
            scene.use_nodes = True
            g = scene.node_tree; g.nodes.clear()
            out = g.nodes.new('CompositorNodeComposite')
        n, l = g.nodes, g.links
        rl = n.new('CompositorNodeRLayers')
        cur = rl.outputs['Image']
        if glare > 0:
            gl = n.new('CompositorNodeGlare')
            if 'Type' in gl.inputs:
                gl.inputs['Type'].default_value = 'Bloom'
                gl.inputs['Threshold'].default_value = 1.6
                gl.inputs['Smoothness'].default_value = 0.6
                gl.inputs['Strength'].default_value = glare
                gl.inputs['Size'].default_value = 0.45
                gl.inputs['Saturation'].default_value = 0.9
            else:
                gl.glare_type = 'BLOOM'; gl.threshold = 1.6; gl.size = 6; gl.mix = glare - 1
            l.new(cur, gl.inputs['Image']); cur = gl.outputs['Image']
        if distortion or dispersion:
            ld = n.new('CompositorNodeLensdist')
            ld.inputs['Distortion'].default_value = distortion
            ld.inputs['Dispersion'].default_value = dispersion
            if 'Fit' in ld.inputs:
                ld.inputs['Fit'].default_value = True
            else:
                ld.use_fit = True
            l.new(cur, ld.inputs['Image']); cur = ld.outputs['Image']
        if vignette > 0 and V >= (5, 0, 0):
            ic = n.new('CompositorNodeImageCoordinates'); l.new(cur, ic.inputs['Image'])
            d = n.new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'
            l.new(ic.outputs['Normalized'], d.inputs[0]); d.inputs[1].default_value = (0.5, 0.5, 0)
            mr = n.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
            mr.inputs['From Min'].default_value = 0.30; mr.inputs['From Max'].default_value = 0.78
            mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 1.0 - vignette
            l.new(d.outputs['Value'], mr.inputs['Value'])
            mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs[0].default_value = 1.0
            l.new(cur, mx.inputs[6]); l.new(mr.outputs[0], mx.inputs[7])
            cur = mx.outputs[2]
        l.new(cur, out.inputs[0])
        scene.render.use_compositing = True
        try:
            scene.render.compositor_device = 'CPU'      # headless: no GPU context
        except Exception:
            pass
        return True
    except Exception as e:
        import traceback; traceback.print_exc()
        print('[comp] compositor setup failed, rendering without it:', e)
        scene.render.use_compositing = False
        return False


def render_frames(scene, frames, outdir, prefix='f', log=None, on_frame=None):
    """Resumable: frames that already exist on disk are skipped."""
    os.makedirs(outdir, exist_ok=True)
    times = []
    for f in frames:
        path = os.path.join(outdir, '%s%04d.png' % (prefix, f))
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            continue
        scene.frame_set(f)
        if on_frame:
            on_frame(f)
        scene.render.filepath = path + '.tmp.png'
        t = time.time()
        bpy.ops.render.render(write_still=True)
        os.replace(path + '.tmp.png', path)
        dt = time.time() - t
        times.append(dt)
        msg = '[render] frame %d  %.1fs  (avg %.1fs)' % (f, dt, sum(times) / len(times))
        print(msg, flush=True)
        if log:
            with open(log, 'a') as fh:
                fh.write('%d %.2f\n' % (f, dt))
    return times
