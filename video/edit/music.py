"""Music design: a scene-aware Mixkit score under the edit, ducked under every voice.
  python3 edit/music.py VIDEO STEM.wav OUT.mp4
VIDEO is the finished edit (its audio = the programme: his voice, the creators, the cut-in sounds). Writes the music on
its own (STEM.wav, already ducked and in time with the video) and OUT.mp4 = VIDEO with programme + music.
Tracks are Mixkit stock music (free licence, mixkit.co), kept out of git in sfx/mixkit_music/<id>.mp3."""
import subprocess, sys
import numpy as np
import pyloudnorm as pyln

SR = 48000
video, stem_out, out = sys.argv[1], sys.argv[2], sys.argv[3]

# (start s, end s, Mixkit id, why) on the final timeline (creator montage + PC/mobile cut-ins included)
CUES = [
    (0.00, 16.67, 706, 'hook + "everyone says GTA 6": trailer hype'),
    (16.67, 50.40, 464, 'PS5 / PC / mobile, "who will make a game for them?": curiosity'),
    (50.40, 111.73, 32, '"I will make a game like GTA 6": determined, driving'),
    (111.73, 166.10, 595, 'no structure, where do I start: quirky curiosity'),
    (166.10, 289.37, 766, 'steps 1-2, story + characters: lo-fi tech'),
    (289.37, 359.77, 132, 'step 3, animate: chill electronic'),
    (359.77, 424.10, 140, '"then I noticed one thing": mysterious'),
    (424.10, 466.87, 22, 'the pain, "I was going mad": sad piano'),
    (466.87, 541.43, 6, 'step 4, the bug demos: funny'),
    (541.43, 581.80, 543, 'could not record it, "but I tried", 7-8 days: hopeful'),
    (581.80, 611.27, 764, 'outro, what next + bonus point: chill'),
    (611.27, 639.40, 597, 'a hacker will try again and again: tension'),
    (639.40, None, 31, '"one more game", end card: uplifting'),
]
SILENT = [(641 / 30, 801 / 30)]  # PC cut-in: the sad trombone + crickets play alone
BED = -22.0  # LUFS of each track before ducking (his voice sits at -15)
DUCK_DB = 9.0  # extra cut while anyone speaks
XF_IN, XF_OUT = 1.0, 1.4  # crossfade: next cue fades in over 1 s ending at its cut, the old one fades out over 1.4 s

def load(path, ss=0.0, dur=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', path] + (['-t', str(dur)] if dur else []) + ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)

prog = load(video)
N = len(prog)
total = N / SR
meter = pyln.Meter(SR)
music = np.zeros_like(prog)
print(f'programme {total:.2f}s')

for k, (s, e, mid, why) in enumerate(CUES):
    e = total if e is None else e
    trk = load(f'sfx/mixkit_music/{mid}.mp3')
    # skip a quiet intro: start where the track is already playing
    env = np.sqrt(np.convolve((trk ** 2).mean(1), np.ones(SR // 10) / (SR // 10), 'same'))
    on = int(np.argmax(env > np.median(env) * 0.5))
    trk = trk[on:]
    lead = 0.0 if k == 0 else XF_IN
    need = int((e - s + lead + XF_OUT) * SR)
    while len(trk) < need:  # loop with a short crossfade if the scene outlasts the track
        x = int(0.5 * SR); r = np.linspace(0, 1, x)[:, None]
        trk = np.concatenate([trk[:-x], trk[-x:] * (1 - r) + trk[:x] * r, trk[x:]])
    seg = trk[:need].copy()
    seg *= 10 ** ((BED - meter.integrated_loudness(seg)) / 20)
    n_in, n_out = int(lead * SR), int(XF_OUT * SR)
    if n_in: seg[:n_in] *= np.sin(np.linspace(0, np.pi / 2, n_in))[:, None] ** 2
    seg[-n_out:] *= np.cos(np.linspace(0, np.pi / 2, n_out))[:, None] ** 2
    a = int((s - lead) * SR)
    b = min(N, a + len(seg))
    music[a:b] += seg[: b - a]
    print(f'{s:7.2f}-{e:7.2f}s  #{mid:<4} from {on / SR:4.1f}s  {why}')

# silence under the PC cut-in (fast out, slower back in)
g = np.ones(N)
for s, e in SILENT:
    a, b = int(s * SR), int(e * SR)
    g[a:b] = 0
    g[a - int(0.25 * SR):a] = np.linspace(1, 0, int(0.25 * SR))
    g[b:b + int(0.8 * SR)] = np.linspace(0, 1, int(0.8 * SR))

# ducking: follow the programme (any voice or cut-in sound), fast attack, slow release (computed at 1 kHz)
H = SR // 1000
p2 = (prog ** 2).mean(1)
lvl = np.sqrt(np.convolve(p2, np.ones(int(0.05 * SR)) / int(0.05 * SR), 'same')[::H])
talk = (20 * np.log10(lvl + 1e-9) > -38).astype(float)
d = np.empty(len(talk)); v = 0.0
att, rel = 1 - np.exp(-1 / 30), 1 - np.exp(-1 / 450)
for i, t in enumerate(talk):
    v += (t - v) * (att if t > v else rel)
    d[i] = v
duck = np.interp(np.arange(N), np.arange(len(d)) * H, d)
gain = g * 10 ** (-DUCK_DB * duck / 20)
music *= gain[:, None]

stem = music.astype(np.float32)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', stem_out], input=stem.tobytes(), check=True)
mix = prog + music
peak = np.abs(mix).max()
print(f'music bed {meter.integrated_loudness(music):.1f} LUFS, mix {meter.integrated_loudness(mix):.1f} LUFS, peak {20 * np.log10(peak):.1f} dBFS')
mixf = 'mix_tmp.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', mixf], input=mix.astype(np.float32).tobytes(), check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', mixf, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                '-af', 'alimiter=limit=0.89:attack=3:release=80:level=disabled', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', out], check=True)
subprocess.run(['rm', '-f', mixf])
print('done', stem_out, out)
