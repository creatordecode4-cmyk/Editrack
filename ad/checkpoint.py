"""Safety copy of rendered final frames (the PNG sequence is too big for git; the container is not permanent).
  python3 checkpoint.py LAYER A B   ->  out/final/checkpoints/LAYER_AAAA_BBBB.mp4   (H.264, CRF 12, frames A..B-1)
Restore:  ffmpeg -i LAYER_AAAA_BBBB.mp4 -start_number A out/final_frames/LAYER/f_%04d.png
"""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
layer, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
src = os.path.join(HERE, 'out', 'final_frames', layer)
miss = [f for f in range(a, b) if not os.path.exists(os.path.join(src, 'f_%04d.png' % f))]
if miss: sys.exit('missing frames: %s' % miss[:10])
out = os.path.join(HERE, 'out', 'final', 'checkpoints'); os.makedirs(out, exist_ok=True)
dst = os.path.join(out, '%s_%04d_%04d.mp4' % (layer, a, b))
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-framerate', '30', '-start_number', str(a), '-i', os.path.join(src, 'f_%04d.png'),
                '-frames:v', str(b - a), '-c:v', 'libx264', '-crf', '12', '-preset', 'medium', '-pix_fmt', 'yuv420p', dst], check=True)
print('wrote', dst, '%.1f MB' % (os.path.getsize(dst) / 1e6))
