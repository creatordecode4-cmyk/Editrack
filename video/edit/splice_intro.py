"""Cut the "everyone says GTA 6" montage (out/intro_montage.mp4) into the master right after
his own "GTA 6." line: master frames [0, AT) + montage + master frames [AT+1, end).
The montage starts and ends on a still of master frame AT, so that frame is replaced, not repeated.
Audio: master audio split at AT/30 s (the replaced frame's audio dropped too), with the creators' lines (each at its own start and gain) in between.
usage: python3 edit/splice_intro.py MASTER OUT"""
import json, subprocess, sys

FPS, AT = 30, 36
IN, GAP = 12, 2  # keep in sync with src/Intro.tsx
master, out = sys.argv[1], sys.argv[2]
clips = json.load(open('src/data/intro.json'))['clips']
starts = []
for i, c in enumerate(clips):
    starts.append(IN + 4 if i == 0 else starts[-1] + clips[i - 1]['dur'] + GAP)
n_intro = int(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v', '-show_entries',
                              'stream=nb_read_frames', '-of', 'csv=p=0', 'out/intro_montage.mp4'], capture_output=True, text=True).stdout)
cut, dur_i = AT / FPS, n_intro / FPS

inputs = ['-i', master, '-i', 'out/intro_montage.mp4'] + sum([['-i', f"public/intro/{c['file']}"] for c in clips], [])
norm = 'fps=30,format=yuv420p,setsar=1,setpts=PTS-STARTPTS'
fc = [f'[0:v]split[va][vb]', f'[va]trim=end_frame={AT},{norm}[v0]', f'[1:v]{norm}[v1]', f'[vb]trim=start_frame={AT + 1},{norm}[v2]',
      '[v0][v1][v2]concat=n=3:v=1:a=0[v]']
A = 'aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo'
fc += ['[0:a]asplit[aa][ab]', f'[aa]atrim=end={cut},{A},asetpts=PTS-STARTPTS,afade=t=out:st={cut - 0.01}:d=0.01[a0]',
       f'[ab]atrim=start={cut + 1 / FPS},{A},asetpts=PTS-STARTPTS,afade=t=in:d=0.01[a2]']
mix = []
for k, (c, s) in enumerate(zip(clips, starts)):
    d = c['dur'] / FPS
    fc.append(f"[{k + 2}:a]atrim=start={c['from'] / FPS}:duration={d},{A},asetpts=PTS-STARTPTS,volume={c.get('gain', 1)},"
              f"afade=t=in:d={2 / FPS},afade=t=out:st={d - 3 / FPS}:d={3 / FPS},adelay={round(s / FPS * 1000)}:all=1[c{k}]")
    mix.append(f'[c{k}]')
fc.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={dur_i}[sil]")
fc.append(f"[sil]{''.join(mix)}amix=inputs={len(mix) + 1}:normalize=0:duration=first,alimiter=limit=0.8:attack=2:release=60:level=disabled,{A}[a1]")
fc.append('[a0][a1][a2]concat=n=3:v=0:a=1[a]')
import os
reuse = os.environ.get('REUSE_VIDEO')  # audio-only redo: copy the video stream of an earlier splice
if reuse:
    inputs += ['-i', reuse]
    fc = [x for x in fc if not x.startswith(('[0:v]', '[va]', '[1:v]', '[vb]', '[v0]'))]
vmap = [f'{len(clips) + 2}:v', '-c:v', 'copy'] if reuse else ['[v]', '-c:v', 'libx264', '-crf', '21', '-preset', 'medium', '-pix_fmt', 'yuv420p',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(fc), '-map', vmap[0], '-map', '[a]', *vmap[1:], '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', out], check=True)
print('intro frames', n_intro, 'starts', starts)
