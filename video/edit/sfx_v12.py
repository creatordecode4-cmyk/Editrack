"""v12 (reference-style cartoon set; was v11): lay the animation inserts over the v10 picture and give them their own SFX.
Old v10 SFX are muted under each insert (the picture they belonged to is covered); voice and music are untouched.
Sounds come from the creator's own pack (video/sfx/user/*.wav). Run from the repo root."""
import subprocess, numpy as np, soundfile as sf
SR = 48000
U = 'video/sfx/user/'
OFF = 665.8333 - 642.24  # intro length: caption time -> final timeline
A, V, R7 = 'Animation_Clips_v6_2D_moving/', 'Animation_Clips_v1/', 'Animation_Clips_v7_reference_style/'

def smp(name, peak_db):
    x, sr = sf.read(U + name + '.wav', always_2d=True)
    if x.shape[1] == 1: x = np.repeat(x, 2, axis=1)
    return x / np.abs(x).max() * 10 ** (peak_db / 20)

S = {'click1': smp('btnclick', -13), 'click2': smp('appclick', -15), 'click3': smp('scificlick', -13), 'key': smp('btnclick', -22),
     'pop': smp('softpop', -15), 'bubble': smp('bubblepop', -15), 'open': smp('popupopen', -14), 'shutter': smp('shutter', -16),
     'swoosh': smp('swoosh015', -15), 'drop': smp('waterdrop', -15), 'riser': smp('riser7', -17), 'done': smp('uipack5', -13)}

# cue lists in clip frames (30 fps, 1x speed)
GH = [(0, 'swoosh'), (16, 'click1'), (52, 'pop'), (64, 'click2'), (76, 'swoosh'), (160, 'click3'), (194, 'swoosh'), (224, 'click1'),
      (270, 'bubble'), (302, 'click2'), (348, 'drop'), (430, 'click3'), (468, 'swoosh'), (490, 'pop'), (506, 'open'), (592, 'done')]
GH += [(20 + 3 * k, 'key') for k in range(10)] + [(232 + 3 * k, 'key') for k in range(11)]
RISER = (432, 38)  # start frame, length in frames (fits the progress bar)
TOON = {'Claude': [18, 58, 90], 'Gemini': [18, 52, 86], 'Blender': [18, 50, 96], 'GitHub': [18, 54, 92], 'Notebook': [20, 44, 68, 100]}

def put(buf, t, x, pan=0.0):
    i = int(round(t * SR))
    if i >= len(buf) or i < 0: return
    x = x[: len(buf) - i]
    buf[i:i + len(x)] += x

def track(cues, dur, speed=1.0, riser=None):
    buf = np.zeros((int(dur * SR) + SR, 2))
    for fr, name in cues:
        put(buf, fr / 30 / speed, S[name])
    if riser:
        n = int(riser[1] / 30 / speed * SR)
        r = S['riser'][-n:].copy()
        r[: min(2400, n)] *= np.linspace(0, 1, min(2400, n))[:, None]
        put(buf, riser[0] / 30 / speed, r)
    return buf

def toon_cues(key):
    names = ['pop', 'bubble', 'open', 'pop']
    return [(0, 'swoosh')] + [(fr, names[k]) for k, fr in enumerate(TOON[key])]

# file, caption-time start, speed, shown seconds, cues
ITEMS = [
    (R7 + '01_RefClaude.mp4', 142.6, 1.25, 4.0, toon_cues('Claude'), None),
    (R7 + '02_RefGemini.mp4', 188.9, 1, 5.0, toon_cues('Gemini'), None),
    (V + 'BadResults.mp4', 197.0, 1, 4.0, [(0, 'shutter'), (60, 'shutter')], None),
    (V + 'GoodResults.mp4', 213.2, 2, 5.25, [(45 * k, 'shutter') for k in range(7)], None),
    (R7 + '03_RefBlender.mp4', 230.0, 1, 5.0, toon_cues('Blender'), None),
    (R7 + '04_RefGitHub.mp4', 276.4, 1, 5.0, toon_cues('GitHub'), None),
    (A + '08_GitHub_SaaS_Light.mp4', 295.2, 2, 11.5, GH, RISER),
    (R7 + '05_RefBugs.mp4', 469.0, 1, 5.0, toon_cues('Notebook'), None),
]

def dec(f):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-ar', str(SR), '-ac', '2', '/tmp/_v11.wav'], check=True)
    return sf.read('/tmp/_v11.wav', always_2d=True)[0]

def main():
    voice, music, sfx = dec('GTA6_My_Voice_Audio_v10.wav'), dec('GTA6_Music_Only_v10.mp3'), dec('GTA6_SFX_Only_v10.mp3')
    n = min(len(voice), len(music), len(sfx))
    voice, music, sfx = voice[:n], music[:n], sfx[:n]
    gate = np.ones(n)
    new = np.zeros((n, 2))
    fc, last, cmd = [], '0:v', ['ffmpeg', '-v', 'error', '-y', '-i', 'GTA6_Video_v10_SFX_Music.mp4']
    for k, (f, st, sp, d, cues, riser) in enumerate(ITEMS, 1):
        t = st + OFF
        a, b = int(t * SR), int((t + d) * SR)
        gate[a:b] = 0
        tr = track([c for c in cues if c[0] / 30 / sp < d - 0.05], d, sp, riser)
        put(new, t, tr[: int((d + 0.6) * SR)])
        cmd += ['-i', f]
        fc.append(f"[{k}:v]setpts=PTS/{sp},fps=30,trim=0:{d},format=yuva420p,fade=in:st=0:d=0.2:alpha=1,fade=out:st={d - 0.2}:d=0.2:alpha=1,setpts=PTS+{t:.3f}/TB[c{k}]")
        fc.append(f"[{last}][c{k}]overlay=enable='between(t,{t:.3f},{t + d:.3f})':eof_action=pass[v{k}]")
        last = f'v{k}'
    w = int(0.08 * SR)
    gate = np.convolve(gate, np.ones(w) / w, mode='same')
    mix = voice + music + sfx * gate[:, None] + new
    print('peak dBFS', round(20 * np.log10(np.abs(mix).max()), 2))
    mix = np.clip(mix, -0.98, 0.98)
    sf.write('/tmp/_v11_mix.wav', mix, SR, subtype='PCM_24')
    cmd += ['-i', '/tmp/_v11_mix.wav', '-filter_complex', ';'.join(fc), '-map', f'[{last}]', '-map', f'{len(ITEMS) + 1}:a', '-c:a', 'aac', '-b:a', '256k',
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', 'GTA6_Video_v12_reference_style.mp4']
    subprocess.run(cmd, check=True)
    # standalone GitHub clip with its SFX at normal speed
    sf.write('/tmp/_gh.wav', np.clip(track(GH, 23.0, 1.0, RISER)[: 23 * SR], -0.98, 0.98), SR)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', A + '08_GitHub_SaaS_Light.mp4', '-i', '/tmp/_gh.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest',
                    A + '09_GitHub_SaaS_Light_with_SFX.mp4'], check=True)

main()
