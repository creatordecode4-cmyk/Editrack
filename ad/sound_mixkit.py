"""Sound design for PULSE built from Mixkit sound effects (Mixkit Sound Effects Free License).
  python3 sound_mixkit.py  ->  ad/out/audio/pulse_mix.wav (48 kHz stereo, -14 LUFS)
                               ad/out/gate3/CREDITS_sound.md + cue_sheet.txt

Palette: the UI / motion-graphics family (interface tones, clicks, pops, short air sweeps, zoom sounds) over a quiet
bed, with the heartbeat kept soft underneath as the film's own pulse. One sound per event, a different sweep on each
camera kick, a pop when the camera lands.
The raw files are downloaded into ad/cache/mixkit/ (git-ignored: the licence does not allow redistributing an item
on its own or with source files, so only the finished mix inside the video is shipped).
Every cue is placed from animate.py: heartbeats follow BEATS, clicks follow the button and trigger presses, each
sweep is lined up so that its loudest point lands on the fastest frame of its camera move.
"""
import os, sys, math, subprocess, json, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import animate as an

SR = 48000; N = int(SR * an.NF / an.FPS)
CACHE = os.path.join(HERE, 'cache', 'mixkit'); os.makedirs(CACHE, exist_ok=True)
URL = 'https://assets.mixkit.co/active_storage/sfx/%d/%d.wav'
TITLES = {490: 'Human single heart beat', 498: 'Deep heartbeat impact', 2299: 'Short bass hit', 1177: 'Deep cinematic wind hum',
          2574: 'Software interface start', 2576: 'Software interface remove', 2578: 'Opening software interface', 2867: 'Confirmation tone',
          951: 'Positive notification', 1109: 'Select click', 2568: 'Cool interface click tone', 3124: 'Modern technology select',
          1120: 'Modern click box check', 2580: 'Light button', 3005: 'Explainer video pops whoosh light pop', 2356: 'Dry pop up notification alert',
          2357: 'Bubble pop up alert notification', 2364: 'Hard pop click', 3115: 'Fast transitions swoosh', 175: 'Short transition sweep',
          168: 'Fast air sweep transition', 174: 'Fast sweep transition', 164: 'Fast sweeping transition', 166: 'Fast small sweep transition',
          1490: 'Fast whoosh transition', 3114: 'Fast sci fi transition sweep', 1465: 'Vacuum swoosh transition', 1469: 'Flying fast swoosh',
          3120: 'Technology transition slide', 2635: 'Futuristic cinematic sweep', 2622: 'In and out zoom sound', 2626: 'Futuristic zoom move',
          2619: 'UI zoom out'}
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


HITS = {1109, 2568, 3124, 1120, 2580, 3005, 2356, 2357, 2364, 2299}      # clicks, pops, thuds: the short transients
SUS = np.zeros((N + 12 * SR, 2)); HIT = np.zeros((N + 12 * SR, 2)); LOG = []   # two buses: sustained sounds and transients
SUS_GAIN = float(os.environ.get('PULSE_SUS', '1.0'))                  # balance of the sustained bus against the transients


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
    M = HIT if i in HITS else SUS; n = min(len(x), len(M) - s); M[s:s + n] += x[:n] * g
    USED.setdefault(i, []).append(what or 'f%d' % frame); LOG.append((frame, i, what))


# ---- bed: a quiet low hum for glue, swelling a little with the story (the UI sounds ride well above it)
bed = load(1177)[5 * SR:5 * SR + N].copy(); bed /= np.abs(bed).max()
t = np.arange(N) / SR
swell = np.interp(t, [0, 3, 8, 10, 15, 17, 21, 24, 26, 28.2, 29.6, 30], [0.0, 0.45, 0.8, 0.55, 0.7, 0.85, 1.0, 1.1, 0.85, 0.7, 0.15, 0.0])
SUS[:N] += bed * swell[:, None] * 0.17; USED[1177] = ['quiet bed under the whole film']

# ---- the film's own pulse: a soft heartbeat on every beat of the master pulse, a deeper one on the big beats
for b in an.BEATS:
    place(490, b, 0.27 * min(an.BEAT_AMP.get(b, 1.0), 1.5) ** 0.5, sync='peak', what='soft heartbeat on every pulse')
for b, g in ((240, 0.28), (480, 0.38), (630, 0.34), (720, 0.36)):
    place(498, b, g, what='deep beat on the big moments (colour wave, red set, console, shockwave)')

# ---- opening: the light bars switch on, the camera pulls back
place(2574, 2, 0.38, sync='onset', fout=0.5, what='light bars switch on')
place(164, 42, 0.30, -0.1, fout=0.8, what='/cam-pullback-open')

# ---- pulse-kicks: a different short sweep on each swing (loudest on the beat), a pop when the camera lands
for c, sweep, sg, pop, pf, pan in ((90, 3115, 0.40, 3005, 99, -0.3), (135, 175, 0.34, 2356, 144, 0.3), (180, 168, 0.40, None, 0, -0.3), (390, 174, 0.32, 2357, 402, 0.3)):
    place(sweep, c + 1, sg, pan, what='pulse-kick sweeps (one type per camera swing)')
    if pop: place(pop, pf, 0.36, -pan * 0.6, sync='onset', what='pop as the camera lands on the new angle')
place(3120, 102, 0.13, 0.0, sync='onset', fout=0.6, what='light sweep across the touchpad (macro shot)')

# ---- buttons and triggers (the frames of animate.parts): UI clicks, a soft low thud for the haptics
for f, pan, g in ((184, 0.3, 1.0), (540, 0.0, 1.0), (720, 0.0, 1.0)):
    place(2580, f + 1, 0.40 * g, pan, sync='onset', what='trigger press')
    place(2299, f + 2, 0.30 * g, pan, what='haptic thud under each trigger press')
place(2568, 189, 0.24, -0.3, sync='onset', what='second trigger (L2)')
for f, i, g in ((330, 1109, 0.40), (360, 3124, 0.36), (390, 2568, 0.30), (420, 1120, 0.42)):
    place(i, f + 1, g, 0.3, sync='onset', what='face-button clicks')

# ---- colour wave black -> white
place(1465, 240, 0.25, fout=0.25, what='vacuum pull-in before the colour wave; before the fly-through')
place(2364, 241, 0.40, sync='onset', what='pop as the colour wave starts; as the red controller lands')
place(2635, an.WAVE[0] + 20, 0.36, 0.1, fout=0.7, what='colour wave sweeps over the controller')
place(2622, an.WAVE[0] + 6, 0.14, -0.2, fout=0.5, what='colour wave shimmer; shockwave air')
place(2867, an.WAVE[1] - 2, 0.26, sync='onset', fout=0.5, what='confirmation tone: the controller is white')

# ---- whip-spin white -> red: two sweeps over a low body, then a pop and a tone as the red controller lands
place(1490, 468, 0.46, -0.25, what='/cam-whip-spin (out)')
place(166, 480, 0.34, 0.0, what='/cam-whip-spin seam (low body)')
place(3114, 488, 0.26, 0.25, what='/cam-whip-spin (in)')
place(2364, 503, 0.38, sync='onset', what='pop as the colour wave starts; as the red controller lands')
place(2578, 504, 0.22, sync='onset', fout=0.4, what='tone: cosmic red')

# ---- fly-through, console, line-up
place(1465, 607, 0.38, fout=0.25, what='vacuum pull-in before the colour wave; before the fly-through')
place(1469, 620, 0.46, 0.1, fout=0.7, what='/cam-fly-through')
place(951, 631, 0.24, sync='onset', fout=1.0, what='tone: the console appears')
place(3115, 678, 0.16, -0.5, what='controllers fly in (air)')
for f, i, pan in ((688, 3005, -0.45), (700, 2356, 0.45), (706, 2357, 0.0)):
    place(i, f, 0.36, pan, sync='onset', what='a pop as each controller lands (left, right, centre)')

# ---- shockwave at 0:24, then the set powers down
place(2626, 724, 0.26, fout=0.8, what='low whoom under the shockwave')
place(2622, 724, 0.14, 0.0, fout=0.5, what='colour wave shimmer; shockwave air')
place(2619, 740, 0.10, 0.0, sync='onset', fout=0.4, what='air settling after the shockwave')
place(2576, an.END_DIM[0] + 2, 0.30, sync='onset', fout=0.8, what='the set powers down')

# ---- master: bus balance, fades, a soft clipper on the click tips (4x oversampled, so no peaks hide between samples),
#      -14 LUFS, true peak under -1.5 dBTP
from scipy.signal import resample_poly
mix = SUS[:N] * SUS_GAIN + HIT[:N]
fade = np.ones(N); k = int(0.9 * SR); fade[-k:] = np.linspace(1, 0, k) ** 1.5; fade[:480] = np.linspace(0, 1, 480)
mix *= fade[:, None]
out = os.path.join(HERE, 'out', 'audio'); os.makedirs(out, exist_ok=True)
raw = os.path.join(out, 'pulse_mix_raw.wav'); dst = os.path.join(out, 'pulse_mix.wav')
KNEE, CEIL = 0.50, 0.72
up = resample_poly(mix, 4, 1, axis=0)


def clip(v):
    a = np.abs(v); over = a > KNEE; y = v.copy()
    y[over] = np.sign(v[over]) * (KNEE + (CEIL - KNEE) * np.tanh((a[over] - KNEE) / (CEIL - KNEE)))
    return y


def measure(fn):
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', fn, '-af', 'loudnorm=I=-14:TP=-2:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    return json.loads(p[p.rindex('{'):p.rindex('}') + 1])


G = 2.0
for _ in range(6):                                                    # find the gain into the clipper that lands on -14 LUFS
    y = np.clip(resample_poly(clip(up * G), 1, 4, axis=0)[:N], -0.89, 0.89)
    with wave.open(dst, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
    m = measure(dst); err = -14.0 - float(m['input_i'])
    if abs(err) < 0.05: break
    G *= 10 ** (err / 20.0)
pk = np.abs(mix * G).max(1); blk = pk[:len(pk) // 480 * 480].reshape(-1, 480).max(1)
red = 20 * np.log10(np.maximum(blk, 1e-9) / np.minimum(np.maximum(blk, 1e-9), CEIL)); worst = int(red.argmax())
print('wrote %s: %s LUFS, true peak %s dBTP, gain %.1f dB, the clipper takes at most %.1f dB (at %.2f s), over 3 dB in %d of %d blocks of 10 ms' % (
    dst, m['input_i'], m['input_tp'], 20 * math.log10(G), red.max(), worst / 100.0, int((red > 3).sum()), len(red)))
bedr = np.sqrt((SUS[:N] ** 2).mean()) * SUS_GAIN; print('frames where the clipper takes more than 4.5 dB:', sorted(set(int(i / 100.0 * an.FPS) for i in np.where(red > 4.5)[0])))
print('sustained bus RMS %.1f dBFS, hit bus peak %.1f dBFS (before the master gain)' % (
    20 * math.log10(bedr), 20 * math.log10(np.abs(HIT[:N]).max())))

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
with open(os.path.join(g3, 'cue_sheet.txt'), 'w') as fh:
    fh.write('PULSE cue sheet (frame, time, Mixkit id, title, used for)\n')
    for f, i, what in sorted(LOG):
        fh.write('f%03d  %5.2fs  %5d  %-40s %s\n' % (f, f / an.FPS, i, TITLES.get(i, '?'), what))
print('cues:', len(LOG), ' (%.1f per second)' % (len(LOG) / (an.NF / an.FPS)))
