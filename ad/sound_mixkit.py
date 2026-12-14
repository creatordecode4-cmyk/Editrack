"""Sound design for PULSE built from Mixkit sound effects (Mixkit Sound Effects Free License).
  python3 sound_mixkit.py  ->  ad/out/audio/pulse_mix.wav (48 kHz stereo, -14 LUFS)  +  ad/out/gate3/CREDITS_sound.md

The raw files are downloaded into ad/cache/mixkit/ (git-ignored: the licence does not allow redistributing an item
on its own or with source files, so only the finished mix inside the video is shipped).
Every sound is placed from animate.py: the heartbeat follows BEATS (the list that drives pulse(frame)), thuds follow
the trigger presses, each whoosh is lined up so that its loudest point lands on the fastest frame of its camera move.
"""
import os, sys, math, subprocess, json, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import animate as an, vfx

SR = 48000; N = int(SR * an.NF / an.FPS)
CACHE = os.path.join(HERE, 'cache', 'mixkit'); os.makedirs(CACHE, exist_ok=True)
URL = 'https://assets.mixkit.co/active_storage/sfx/%d/%d.wav'
TITLES = {490: 'Human single heart beat', 498: 'Deep heartbeat impact', 781: 'Cinematic impact waves', 2299: 'Short bass hit',
          1124: 'Plastic bubble click', 1117: 'Classic click', 167: 'Long sweeping air swoosh', 3115: 'Fast transitions swoosh',
          790: 'Cinematic trailer riser', 2589: 'Shot light energy flowing', 2669: 'Short sci-fi swell', 1493: 'Swirling whoosh',
          1492: 'Cinematic whoosh fast transition', 1486: 'Cinematic tunnel reverb woosh', 1468: 'Cinematic transition wind swoosh',
          1471: 'Cinematic wind swoosh', 2599: 'Heavy electric shockwave impact', 2600: 'Electricity static power up',
          3108: 'Crystal chime', 1177: 'Deep cinematic wind hum'}
_C = {}; USED = {}


def load(i):
    """stereo float array at 48 kHz; downloads the WAV on first use."""
    if i in _C: return _C[i]
    fn = os.path.join(CACHE, '%d.wav' % i)
    if not os.path.exists(fn) or os.path.getsize(fn) < 1000:
        subprocess.run(['curl', '-sS', '-m', '90', '-o', fn, URL % (i, i)], check=True)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', fn, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    _C[i] = x; return x


MIX = np.zeros((N + 12 * SR, 2)); LOG = []


def place(i, frame, gain=1.0, pan=0.0, sync='peak', t0=0.0, t1=None, fin=0.01, fout=0.15, what=''):
    """put sound i so that its sync point lands on `frame`. sync: 'peak' (loudest sample), 'onset' (first sample
    over 10 % of the peak) or seconds into the file. t0/t1 trim the file (seconds), fin/fout are fades."""
    x = load(i); a = int(t0 * SR); b = len(x) if t1 is None else min(len(x), int(t1 * SR)); x = x[a:b].copy()
    env = np.abs(x).max(1)
    if sync == 'peak': sp = int(np.argmax(env))
    elif sync == 'onset': sp = int(np.argmax(env > 0.1 * env.max()))
    else: sp = int((float(sync) - t0) * SR)
    x /= max(env.max(), 1e-9)                                         # every file to the same peak, then gain decides
    n = len(x); k = int(fin * SR); x[:k] *= np.linspace(0, 1, k)[:, None]; k = int(fout * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]
    g = np.array([math.sqrt(1 - pan), math.sqrt(1 + pan)]) * gain
    s = int(frame / an.FPS * SR) - sp
    if s < 0: x = x[-s:]; s = 0
    n = min(len(x), len(MIX) - s); MIX[s:s + n] += x[:n] * g
    USED.setdefault(i, []).append(what or 'f%d' % frame); LOG.append((frame, i, what))


# ---- bed: one long low wind hum under everything, swelling with the story
bed = load(1177)[5 * SR:5 * SR + N].copy(); bed /= np.abs(bed).max()
t = np.arange(N) / SR
swell = np.interp(t, [0, 3, 8, 10, 15, 17, 21, 24, 26, 29.2, 30], [0.0, 0.45, 0.8, 0.55, 0.7, 0.85, 1.0, 1.15, 0.85, 0.5, 0.0])
MIX[:N] += bed * swell[:, None] * 0.21; USED[1177] = ['bed under the whole film']

# ---- heartbeat on every beat of the master pulse (the same list that drives the picture)
for b in an.BEATS:
    place(490, b, 0.40 * an.BEAT_AMP.get(b, 1.0) ** 0.5, sync='peak', what='heartbeat on every pulse')
for b, g in ((240, 0.6), (480, 0.65), (630, 0.6)):
    place(498, b, g, what='deep heartbeat on the big beats (colour wave, red set, console)')

# ---- haptics and buttons (the frames of animate.parts)
for f, pan in ((184, 0.3), (540, 0.0), (720, 0.0)):
    place(2299, f + 2, 0.46, pan, what='haptic thud on each trigger press')
for k, f in enumerate((330, 360, 390, 420)):
    place(1124 if k % 2 == 0 else 1117, f + 1, 0.22, 0.35, what='face-button clicks')

# ---- camera moves: the loudest point of each whoosh sits on the fastest frame of the move
place(167, 40, 0.34, -0.1, fout=1.2, what='/cam-pullback-open')
for c in an.KICKS:                                                   # the swing is fastest one frame after the beat
    place(3115, c + 1, 0.40, 0.35 if c % 2 else -0.35, what='pulse-kicks (the beat swings the camera to the next angle)')
place(790, 240, 0.62, what='riser into the colour wave')
place(2589, an.WAVE[0] + 2, 0.52, sync='onset', t0=0.9, t1=4.4, fout=1.4, what='colour wave black -> white')
place(2669, an.WAVE[0] + 10, 0.20, 0.2, fout=0.8, what='colour wave shimmer')
place(1471, 330, 0.14, -0.3, what='/cam-arc-dolly')
place(1493, 480, 1.0, what='/cam-whip-spin')
place(1492, 480, 0.52, 0.2, what='/cam-whip-spin seam')
place(1471, 540, 0.12, 0.3, what='/cam-arc-dolly (red)')
place(2669, vfx.RIBBON[1]['a'] + 4, 0.16, -0.2, fout=0.8, what='energy ribbons (red controller, console)')
place(2600, 541, 0.15, 0.1, t1=1.2, fout=0.5, what='sparks on the red trigger press')
place(2669, vfx.RIBBON[2]['a'] + 4, 0.16, 0.2, fout=0.8, what='energy ribbons (red controller, console)')
place(790, 610, 0.55, what='riser into the fly-through')
place(1486, 612, 0.66, fout=2.0, t1=5.0, what='/cam-fly-through')
place(1468, 668, 0.30, -0.5, what='controllers fly in')
place(1471, 680, 0.28, 0.5, what='controllers fly in')
place(2599, 720, 0.62, fout=1.5, what='build-up and shockwave at 0:24')
place(781, 720, 0.95, fout=2.5, t1=6.5, what='big shockwave at 0:24')
place(2600, 792, 0.22, fout=0.8, what='/cam-glow-morph')
place(3108, 848, 0.36, what='end card')

# ---- master: gentle limiter, fades, -14 LUFS
mix = MIX[:N]
mix = np.tanh(mix * 1.15) / 1.15
fade = np.ones(N); k = int(0.9 * SR); fade[-k:] = np.linspace(1, 0, k) ** 1.5; fade[:480] = np.linspace(0, 1, 480)
mix *= fade[:, None]
out = os.path.join(HERE, 'out', 'audio'); os.makedirs(out, exist_ok=True)
raw = os.path.join(out, 'pulse_mix_raw.wav'); dst = os.path.join(out, 'pulse_mix.wav')
with wave.open(raw, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767 * 0.9).astype('<i2').tobytes())
# two-pass loudnorm (linear), true peak -1.5 dBTP
p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', raw, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                   capture_output=True, text=True).stderr
m = json.loads(p[p.rindex('{'):p.rindex('}') + 1])
af = 'loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true' % (
    m['input_i'], m['input_tp'], m['input_lra'], m['input_thresh'], m['target_offset'])
subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', raw, '-af', af, '-ar', str(SR), '-t', '%.3f' % (an.NF / an.FPS), dst], check=True)
print('wrote', dst, '(raw mix was %s LUFS)' % m['input_i'])

# ---- credits
g3 = os.path.join(HERE, 'out', 'gate3'); os.makedirs(g3, exist_ok=True)
C = ['# PULSE: sound credits', '',
     'All sounds are from Mixkit (mixkit.co), used under the Mixkit Sound Effects Free License: free for commercial and',
     'non-commercial projects, no attribution required. The licence does not allow redistributing an item on its own or with',
     'source files, so the raw files are not in this repository; `sound_mixkit.py` downloads them into `ad/cache/mixkit/`.', '',
     '| Mixkit id | Title | Used for |', '|---|---|---|']
for i in sorted(USED):
    C.append('| %d | %s | %s |' % (i, TITLES.get(i, '?'), '; '.join(sorted(set(USED[i])))))
C += ['', 'File address pattern: `https://assets.mixkit.co/active_storage/sfx/<id>/<id>.wav`', '']
open(os.path.join(g3, 'CREDITS_sound.md'), 'w').write('\n'.join(C))
print('wrote', os.path.join(g3, 'CREDITS_sound.md'))
