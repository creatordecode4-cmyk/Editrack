"""Encode the post-FX frames with ffmpeg (H.264, CRF 16, yuv420p, 30 fps). The film is silent by request;
--sound muxes the -14 LUFS mix from out/audio/pulse_mix.wav (python3 sound_mixkit.py builds it).
  python3 assemble.py [src=anim] [name=PULSE_animatic] [--review] [--sound] [--scale 1920 1080]
--scale upsizes with Lanczos plus a light unsharp mask (the final is rendered at 1280x720 and finished at 1080p).
"""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]; scale = None
if '--scale' in argv:
    i = argv.index('--scale'); scale = (int(argv[i + 1]), int(argv[i + 2])); del argv[i:i + 3]
args = [a for a in argv if not a.startswith('-')]
src = args[0] if args else 'anim'; name = args[1] if len(args) > 1 else 'PULSE_animatic'
sub = 'review' if '--review' in sys.argv else 'post'
frames = os.path.join(HERE, 'out', src, sub, 'f_%04d.png'); wav = os.path.join(HERE, 'out', 'audio', 'pulse_mix.wav')
out_dir = os.path.join(HERE, 'out', 'gate3' if src == 'anim' else 'final')
sound = '--sound' in sys.argv; os.makedirs(out_dir, exist_ok=True)
out = os.path.join(out_dir, name + ('_review' if sub == 'review' else '') + '.mp4')
cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-framerate', '30', '-i', frames]
if sound and os.path.exists(wav): cmd += ['-i', wav, '-c:a', 'aac', '-b:a', '256k', '-shortest']
if scale: cmd += ['-vf', 'scale=%d:%d:flags=lanczos+accurate_rnd+full_chroma_int,unsharp=5:5:0.45:5:5:0.0' % scale]
cmd += ['-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-r', '30', '-movflags', '+faststart', out]
subprocess.run(cmd, check=True); print('wrote', out)
