"""Cut each creator's "GTA 6" line out of the 16:9 source clips (public/intro/*_src.mp4, trimmed by vidIQ from YouTube)
and write the montage clip list. Word times come from vidIQ's word-level transcript of each source clip.
   python3 edit/intro_clips.py"""
import json, subprocess
FPS = 30
# name, file stem, start, end (seconds in the source clip), what is said, [crop w:h:x:y on the 1920x1080 source, frame shown in the grid]
LINES = [
    ('MrBeast',       'mrbeast', 5.10, 6.82, 'in GTA 6.'),
    ('Techno Gamerz', 'techno',  4.74, 6.50, 'aap sabhi ka GTA 6'),
    ('CarryMinati',   'carry',   3.12, 5.16, 'the gameplay of GTA 6.'),
    ('IShowSpeed',    'speed',   1.32, 3.12, 'watch GTA 6!', '864:486:0:594'),  # his facecam, bottom left of the stream
    ('Mythpat',       'mythpat', 2.40, 4.66, 'GTA 6 ka trailer aa chuka hai', None, 20),  # he turns the phone to camera at the end
    ('penguinz0',     'penguin', 0.04, 1.26, 'GTA 6.'),
]
TARGET = -15.0  # LUFS for each line, same level as his voice (the splice adds a limiter)

def lufs(path):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'loudnorm=print_format=summary', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float([l for l in out.splitlines() if 'Input Integrated' in l][0].split()[2])

clips = []
for name, stem, s, e, said, *opt in LINES:
    crop, tile = (opt + [None, None])[:2]
    out = f'public/intro/{stem}.mp4'
    vf = (f'crop={crop},' if crop else '') + 'fps=30,scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1,format=yuv420p'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{s:.3f}', '-i', f'public/intro/{stem}_src.mp4', '-t', f'{e - s:.3f}', '-vf', vf,
                    '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-ac', '2', out], check=True)
    gain = round(10 ** ((TARGET - lufs(out)) / 20), 3)
    dur = int(round((e - s) * FPS))
    clips.append({'file': f'{stem}.mp4', 'name': name, 'from': 0, 'dur': dur, 'gain': gain, 'said': said, **({'tile': tile} if tile is not None else {})})
    print(f'{name:14s} {e - s:4.2f}s {dur} frames gain {gain}')
json.dump({'note': 'Creator clips for the GTA 6 montage (files in public/intro/, git-ignored). from/dur in frames at 30 fps; gain brings each line to about -17 LUFS. Built by edit/intro_clips.py.', 'clips': clips},
          open('src/data/intro.json', 'w'), ensure_ascii=False, indent=1)
