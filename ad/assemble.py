"""Encode the post-FX frames with ffmpeg (H.264, CRF 16, yuv420p, 30 fps). The film is silent by request;
--sound muxes the -14 LUFS mix from out/audio/pulse_mix.wav (python3 sound_mixkit.py builds it).
  python3 assemble.py [src=anim] [name=PULSE_animatic] [--review] [--sound]
"""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith('-')]
src = args[0] if args else 'anim'; name = args[1] if len(args) > 1 else 'PULSE_animatic'
sub = 'review' if '--review' in sys.argv else 'post'
frames = os.path.join(HERE, 'out', src, sub, 'f_%04d.png'); wav = os.path.join(HERE, 'out', 'audio', 'pulse_mix.wav')
out_dir = os.path.join(HERE, 'out', 'gate3' if src == 'anim' else 'final')
sound = '--sound' in sys.argv; os.makedirs(out_dir, exist_ok=True)
out = os.path.join(out_dir, name + ('_review' if sub == 'review' else '') + '.mp4')
cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-framerate', '30', '-i', frames]
if sound and os.path.exists(wav): cmd += ['-i', wav, '-c:a', 'aac', '-b:a', '256k', '-shortest']
cmd += ['-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-r', '30', '-movflags', '+faststart', out]
subprocess.run(cmd, check=True); print('wrote', out)
