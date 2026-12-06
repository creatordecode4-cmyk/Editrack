"""Music v10: a cue for every scene group, chosen by what is said and shown there (33 cues, 32 different Mixkit tracks;
only the hook's trailer theme comes back, at the end card, from a later part of the track).
  python3 edit/music_v10.py KEY.mp4 MIX.mp4 STEM.wav OUT.mp4
KEY: the programme (his voice, creators, cut-in sounds) -- the music ducks under it, NOT under the sound effects.
MIX: the video whose audio the music is added to (the SFX version). Writes the music stem (already ducked, in time
with the video) and OUT = MIX + music, mastered with a true-peak limiter.
Tracks: Mixkit stock music (free licence, mixkit.co), kept out of git in sfx/mixkit_music/<id>.mp3."""
import subprocess, sys
import numpy as np, pyloudnorm as pl
from scipy.signal import resample_poly
from scipy.ndimage import minimum_filter1d

SR = 48000
key_v, mix_v, stem_out, out = sys.argv[1:5]

# (start s, Mixkit id, mood / why, how it starts: 'x' crossfade, 'cut' hard cut on the frame, offset into the track s)
CUES = [
    (0.00, 706, 'hook + "everyone is saying it" montage: trailer hype', 'x', 0),
    (14.10, 464, '"after 13 years... only PS5? and PC?": curious sci-fi', 'x', 0),
    (26.70, 82, '"and people with a mobile...?" + GTA 6 mod APK clip: chiptune, gamer joke', 'cut', 0),
    (35.20, 69, '"who will make a game for them? Play Store, earn money": idea building', 'x', 0),
    (50.40, 32, 'DECISION "I will make a game like GTA 6", on my phone: driving ambition', 'cut', 0),
    (63.20, 595, '"some think I\'m crazy", 13 years to build: quirky, self-aware', 'x', 0),
    (74.50, 587, 'honest: won\'t match it; the real goal; threw the negativity out: hopeful', 'x', 0),
    (91.00, 724, 'zero idea how; "what\'s the harm in trying", even if my phone blows up: brave tension', 'x', 0),
    (103.00, 124, '"learn the full process... let\'s start": energy', 'x', 0),
    (111.70, 2, 'understood nothing, no structure, felt like exams: comic chaos', 'cut', 0),
    (125.60, 763, 'build the structure first, 1-2 hours: focused lo-fi', 'x', 0),
    (137.50, 766, 'the 5-step plan, tell me in the comments: lo-fi tech', 'x', 0),
    (166.10, 1168, 'step 1, the story with Claude: chill electronica', 'x', 0),
    (176.60, 677, '"little time, someone else would make it": race, drums', 'cut', 0),
    (184.50, 132, 'whole story by Claude, problems fixed, step 1 complete: smooth', 'x', 0),
    (204.50, 175, 'CHAPTER characters: prompts, Gemini: airy chillout', 'cut', 0),
    (217.80, 6, '"the first result was so bad", tried again: funny', 'x', 0),
    (232.20, 729, 'more detail = better, good results, cars and everything: playful pop', 'x', 0),
    (249.60, 140, '"why clay?", Claude + Blender, I noticed one thing: cyber mystery', 'x', 0),
    (261.90, 187, 'clay -> proper 3D, the quality, models by Claude, step 2 done: uplifting', 'x', 0),
    (289.40, 720, 'CHAPTER animate; "I did one thing"; the repo, Ponytail, GitHub: tech bass', 'cut', 0),
    (330.40, 102, 'go to your other chat, chapter-wise prompts: corporate groove', 'x', 0),
    (347.50, 22, 'result not good... "completely terrible": sad piano', 'x', 0),
    (359.80, 127, '"then I noticed one thing", puppet version first: mysterious', 'cut', 0),
    (370.50, 506, 'stickmen and boxes, the puppet game: little bells, playful', 'x', 0),
    (391.80, 1167, 'why chapter-wise, 3-4 days, step 3 complete: steady', 'x', 0),
    (424.10, 614, '"I was going mad", bugs everywhere, I wanted curves: heavy, dramatic', 'x', 0),
    (442.50, 609, 'quality in small things, research-fix-new mistake, again and again: looping suspense', 'x', 0),
    (471.90, 72, 'CHAPTER bug fixing, pen + notebook, the worst day, top 3 bugs: suspense groove', 'cut', 0),
    (504.60, 9, 'bug demos: gym-lunge walking, terrible posture: comedy', 'x', 0),
    (536.30, 122, 'problems kept coming, too heavy for mobile, lag: slow rain tension', 'x', 0),
    (559.30, 545, 'could not record it, Claude recorded the game: tender', 'x', 0),
    (572.00, 598, '"but I tried", 7-8 days: we will get it', 'cut', 0),
    (581.80, 764, 'what should I clone next, more AI trends: lo-fi, light', 'x', 0),
    (594.10, 726, 'BONUS POINT security & privacy, good for both sides: uplifting bass', 'x', 0),
    (611.30, 597, 'a hacker will try again and again, hacked easily: vertigo tension', 'x', 0),
    (633.60, 682, 'game not hacked, you stay safe: relief', 'x', 0),
    (642.10, 31, '"I won\'t give up", one more game, not GTA 6: dreaming big', 'x', 0),
    (657.00, 706, 'end card "the game I made, like GTA 6", subscribe: trailer theme returns', 'cut', 60),
]
SILENT = [(641 / 30, 801 / 30)]                     # PC cut-in: the sad trombone + crickets play alone
VALLEYS = [295.0, 359.8, 572.0]                    # music stops 0.6 s before these lines ("I did one thing", "Then I noticed one thing", "But I tried")
BED, DUCK_DB = -22.0, 9.0
XF_IN, XF_OUT, CUT_OUT = 1.0, 1.4, 0.25
meter = pl.Meter(SR)

def load(path, ss=0.0):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)

key, mixin = load(key_v), load(mix_v)
N = min(len(key), len(mixin))
key, mixin = key[:N], mixin[:N]
total = N / SR
music = np.zeros((N, 2))
for k, (s, mid, why, how, off) in enumerate(CUES):
    e = CUES[k + 1][0] if k + 1 < len(CUES) else total
    nxt_cut = k + 1 < len(CUES) and CUES[k + 1][3] == 'cut'
    trk = load(f'sfx/mixkit_music/{mid}.mp3', off)
    env = np.sqrt(np.convolve((trk ** 2).mean(1), np.ones(SR // 10) / (SR // 10), 'same'))
    on = int(np.argmax(env > np.median(env) * 0.5))      # skip a quiet intro
    trk = trk[on:]
    lead = 0.0 if (k == 0 or how == 'cut') else XF_IN
    tail = CUT_OUT if nxt_cut else XF_OUT
    if k + 1 == len(CUES):
        tail = 0.0
    need = int((e - s + lead + tail) * SR)
    while len(trk) < need:
        x = int(0.5 * SR); r = np.linspace(0, 1, x)[:, None]
        trk = np.concatenate([trk[:-x], trk[-x:] * (1 - r) + trk[:x] * r, trk[x:]])
    seg = trk[:need].copy()
    seg *= 10 ** ((BED - meter.integrated_loudness(seg)) / 20)
    n_in = int(lead * SR) if lead else int(0.03 * SR)
    seg[:n_in] *= (np.sin(np.linspace(0, np.pi / 2, n_in)) ** 2)[:, None]
    if k + 1 == len(CUES):   # the ending rings out: last 2.5 s fade
        n_o = int(2.5 * SR); seg[-n_o:] *= np.linspace(1, 0, n_o)[:, None] ** 1.5
    else:
        n_o = int(tail * SR); seg[-n_o:] *= (np.cos(np.linspace(0, np.pi / 2, n_o)) ** 2)[:, None]
    a = int((s - lead) * SR); b = min(N, a + len(seg))
    music[a:b] += seg[: b - a]
    print(f'{int(s // 60)}:{s % 60:05.2f}-{int(e // 60)}:{e % 60:05.2f}  #{mid:<5} {how:3s}  {why}')

g = np.ones(N)
for s, e in SILENT:
    a, b = int(s * SR), int(e * SR)
    g[a:b] = 0
    g[a - int(0.25 * SR):a] = np.minimum(g[a - int(0.25 * SR):a], np.linspace(1, 0, int(0.25 * SR)))
    g[b:b + int(0.8 * SR)] = np.minimum(g[b:b + int(0.8 * SR)], np.linspace(0, 1, int(0.8 * SR)))
for t in VALLEYS:   # silence valley: out over 0.12 s, silent for 0.6 s, the new cue starts on the line
    a, b = int((t - 0.72) * SR), int((t - 0.6) * SR)
    g[a:b] = np.minimum(g[a:b], np.linspace(1, 0, b - a))
    g[b:int(t * SR)] = 0

H = SR // 1000
lvl = np.sqrt(np.convolve((key ** 2).mean(1), np.ones(int(0.05 * SR)) / int(0.05 * SR), 'same')[::H])
talk = (20 * np.log10(lvl + 1e-9) > -38).astype(float)
d = np.empty(len(talk)); v = 0.0
att, rel = 1 - np.exp(-1 / 30), 1 - np.exp(-1 / 450)
for i, t in enumerate(talk):
    v += (t - v) * (att if t > v else rel); d[i] = v
duck = np.interp(np.arange(N), np.arange(len(d)) * H, d)
music *= (g * 10 ** (-DUCK_DB * duck / 20))[:, None]

def limiter(x, ceil_db=-2.0, look=0.003, rel=0.08):
    ceil = 10 ** (ceil_db / 20)
    up = resample_poly(np.abs(x).max(axis=1), 4, 1)
    pk = up.reshape(-1, 4).max(axis=1)[: len(x)]
    need = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    gg = minimum_filter1d(need, size=2 * int(look * SR) + 1)
    a = np.exp(-1 / (rel * SR)); o = np.empty_like(gg); cur = 1.0
    for i in range(len(gg)):
        cur = gg[i] if gg[i] < cur else a * cur + (1 - a) * gg[i]; o[i] = cur
    return x * o[:, None], o

mix = mixin + music
lm = meter.integrated_loudness(mix)
G = 10 ** ((-14.5 - lm) / 20)
mix, gl = limiter(mix * G)
red = -20 * np.log10(gl)
print(f'music bed {meter.integrated_loudness(music):.1f} LUFS, programme+sfx {meter.integrated_loudness(mixin):.1f}, mix {lm:.1f} -> {meter.integrated_loudness(mix):.1f} LUFS; '
      f'limiter max {red.max():.2f} dB at {np.argmax(red) / SR:.1f}s, >0.5 dB {np.mean(red > 0.5) * 100:.3f}% of the time')
for t in VALLEYS:
    w = mix[int((t - 0.55) * SR):int((t - 0.05) * SR)]
    print(f'valley before {t}s: music {20 * np.log10(np.sqrt((music[int((t - 0.55) * SR):int((t - 0.05) * SR)] ** 2).mean()) + 1e-12):.0f} dBFS')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', stem_out],
               input=(music * G).astype(np.float32).tobytes(), check=True)
tmp = out + '.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', tmp], input=mix.astype(np.float32).tobytes(), check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mix_v, '-i', tmp, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', out], check=True)
subprocess.run(['rm', '-f', tmp])
with open(stem_out.rsplit('.', 1)[0] + '_map.txt', 'w') as fh:
    fh.write('Music map v10 (final timeline). x = crossfade, cut = starts hard on the frame. Silence valleys: 0:21.37-0:26.70 (PC cut-in), and 0.6 s before 4:55.0, 5:59.8, 9:32.0\n')
    for k, (s, mid, why, how, off) in enumerate(CUES):
        e = CUES[k + 1][0] if k + 1 < len(CUES) else total
        fh.write(f'{int(s // 60)}:{s % 60:05.2f}-{int(e // 60)}:{e % 60:05.2f}  Mixkit #{mid:<5} {how:3s}  {why}\n')
print('done', out)
