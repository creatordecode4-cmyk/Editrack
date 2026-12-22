"""Finishing: frames -> 1920x1080 masters.

  output/misfits_grape_ad_clean_no_text.mp4   picture only
  output/misfits_grape_ad_1080p.mp4           picture + text overlay (silent master)
  output/ad_with_sfx.mp4                      master + effects track (if output/sfx.wav exists)
  output/stills/final_contact_sheet.jpg       one frame per second of the master
  output/stills/shotN_hero.png                one frame per shot, taken from the master

Frames rendered at 1920x1080 are used as they are (a light sharpen only); smaller frames (see
render_config.json) are upscaled here with lanczos. A small finishing grade is applied to both.
Fine film grain and the 12-frame fade to black are added here, after the text, so the type sits in the picture.

Usage: python3 scripts/assemble.py [--src render/final_1080] [--crf 18] [--grain 3] [--grade ...] [--allow-missing]
"""
import os, sys, json, glob, argparse, subprocess, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
FPS, TOTAL = 24, 912
SHOTS = {1: (1, 72), 2: (73, 168), 3: (169, 264), 4: (265, 384), 5: (385, 528), 6: (529, 648), 7: (649, 744), 8: (745, 912)}
HERO = {1: 34, 2: 120, 3: 240, 4: 285, 5: 450, 6: 600, 7: 700, 8: 860}

ap = argparse.ArgumentParser()
ap.add_argument('--crf', type=int, default=18); ap.add_argument('--grain', type=int, default=3); ap.add_argument('--allow-missing', action='store_true')
ap.add_argument('--src', default=P('render', 'final')); ap.add_argument('--tag', default='')
ap.add_argument('--grade', default='eq=contrast=1.06:saturation=1.18', help="finishing grade (ffmpeg filter), '' for none")
a = ap.parse_args()
a.src = os.path.abspath(a.src)   # the sequence is built from symlinks, so the source must be absolute


def run(cmd):
    print(' '.join(cmd[:6]), '...', flush=True)
    subprocess.run(cmd, check=True)


# 1. one continuous numbered sequence -------------------------------------------------
seq = P('render', 'seq'); shutil.rmtree(seq, ignore_errors=True); os.makedirs(seq)
missing, last = [], None
for s, (f0, f1) in SHOTS.items():
    for f in range(f0, f1 + 1):
        src = os.path.join(a.src, 'shot%d' % s, 'f%04d.png' % f)
        if not os.path.exists(src):
            missing.append(f); src = last
        if src:
            os.symlink(src, os.path.join(seq, 'p%04d.png' % f)); last = src
if missing and not a.allow_missing:
    raise SystemExit('%d frames missing (first %s). Render them or pass --allow-missing.' % (len(missing), missing[:8]))
ov = P('render', 'overlay')
if len(glob.glob(os.path.join(ov, 'o*.png'))) != TOTAL:
    run([sys.executable, P('scripts', 'overlay_text.py')])

os.makedirs(P('output', 'stills'), exist_ok=True)
from PIL import Image
native = Image.open(os.path.join(seq, 'p0001.png')).size == (1920, 1080)
# frames rendered at 1920x1080 are used as they are (a light sharpen only); smaller frames are upscaled first
up = 'unsharp=5:5:0.30:5:5:0.0' if native else 'scale=1920:1080:flags=lanczos,unsharp=5:5:0.45:5:5:0.0'
if a.grade:
    up += ',' + a.grade
print('source frames: %s' % ('native 1920x1080' if native else 'upscaled to 1920x1080'))
fin = 'noise=alls=%d:allf=t,fade=t=out:s=%d:n=12,format=yuv420p' % (a.grain, TOTAL - 12)
# phone-safe H.264: High profile, level 4.1 (4 reference frames), bitrate peaks capped; plays on hardware decoders
enc = ['-c:v', 'libx264', '-preset', 'slow', '-crf', str(a.crf), '-profile:v', 'high', '-level:v', '4.1', '-refs', '4',
       '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', '-r', str(FPS),
       '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', '-an']
clean = P('output', 'misfits_grape_ad_clean_no_text%s.mp4' % a.tag)
master = P('output', 'misfits_grape_ad_1080p%s.mp4' % a.tag)
inp = ['-framerate', str(FPS), '-start_number', '1', '-i', os.path.join(seq, 'p%04d.png')]
# 2. clean master ----------------------------------------------------------------------
run(['ffmpeg', '-y', '-loglevel', 'error'] + inp + ['-vf', up + ',' + fin] + enc + [clean])
# 3. text master -------------------------------------------------------------------------
run(['ffmpeg', '-y', '-loglevel', 'error'] + inp +
    ['-framerate', str(FPS), '-start_number', '1', '-i', os.path.join(ov, 'o%04d.png'),
     '-filter_complex', '[0:v]%s[bg];[bg][1:v]overlay=0:0:format=auto[t];[t]%s[v]' % (up, fin), '-map', '[v]'] + enc + [master])
# 4. effects version ---------------------------------------------------------------------
if os.path.exists(P('output', 'sfx.wav')):
    run(['ffmpeg', '-y', '-loglevel', 'error', '-i', master, '-i', P('output', 'sfx.wav'), '-c:v', 'copy', '-c:a', 'aac',
         '-b:a', '192k', '-shortest', '-movflags', '+faststart', P('output', 'ad_with_sfx%s.mp4' % a.tag)])
# 5. verify + stills ---------------------------------------------------------------------
for f in (clean, master):
    pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_entries',
                         'stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_read_frames:format=duration',
                         '-of', 'json', f], capture_output=True, text=True)
    j = json.loads(pr.stdout); st = j['streams'][0]
    ok = (st['width'], st['height'], st['r_frame_rate'], int(st['nb_read_frames'])) == (1920, 1080, '24/1', TOTAL) \
        and abs(float(j['format']['duration']) - 38.0) < 0.01
    print('%s: %sx%s %s %s %s frames %.3fs  %s' % (os.path.basename(f), st['width'], st['height'], st['codec_name'],
          st['pix_fmt'], st['nb_read_frames'], float(j['format']['duration']), 'OK' if ok else 'CHECK FAILED'))
run(['ffmpeg', '-y', '-loglevel', 'error', '-i', master, '-vf',
     "select='not(mod(n\\,24))',scale=480:270,tile=8x5:padding=4:color=black", '-frames:v', '1', '-q:v', '3',
     P('output', 'stills', 'final_contact_sheet%s.jpg' % a.tag)])
for s, f in HERO.items():
    run(['ffmpeg', '-y', '-loglevel', 'error', '-i', master, '-vf', "select='eq(n\\,%d)'" % (f - 1), '-frames:v', '1',
         P('output', 'stills', 'shot%d_hero%s.png' % (s, a.tag))])
if missing:
    print('WARNING: %d frames were missing and filled by holding the previous frame' % len(missing))
