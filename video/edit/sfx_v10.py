"""SFX v10 (every sound from sfx/variety.py: 2-3 in a row, then a different one; max 3 uses each; master stems from sfx/gen10.py) on the final timeline (creator montage + PC / mobile cut-ins), no music.
  python3 edit/sfx_v8.py PROGRAMME.mp4 OUT.mp4 PACK_DIR
1. Takes the master-timeline stems from sfx/gen8.py (sfx/v8_stem_*.wav) and moves every piece to where that master frame
   sits in the final video (the same frame map the splice scripts use).
2. Adds the cues for the parts that only exist in the final video, timed from the animation code
   (src/Intro.tsx, src/Inserts.tsx): card fly-ins, chips, landings, search-bar keys, the download chip and its % roll.
3. Mixes with PROGRAMME's own audio (his voice, the creators, the cut-in sounds), masters to about -14 LUFS with a
   true-peak limiter, and writes the video, the stems and a cue sheet."""
import json, os, re, subprocess, sys
import numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import resample_poly, butter, sosfilt
from scipy.ndimage import minimum_filter1d

sys.path.insert(0, 'sfx')
import kit6 as K

SR, FPS = 48000, 30
prog_path, out_path, pack = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(pack, exist_ok=True)
meter = pl.Meter(SR)
rng = np.random.default_rng(8)

# ---------------- frame map: (final start, master start, length); master frames 36, 255, 348 are replaced ----------------
SEGS = [(0, 0, 36), (423, 37, 218), (801, 256, 92), (1057, 349, 19267 - 349)]
MONT, PC, MOB = (36, 387), (641, 160), (893, 164)
TOTAL = 19975
NF = int(round(TOTAL / FPS * SR))

def m2f(t):
    """master seconds -> final seconds (None inside a replaced frame)"""
    fm = t * FPS
    for f0, m0, n in SEGS:
        if m0 <= fm < m0 + n:
            return (fm - m0 + f0) / FPS
    return None

# ---------------- 1) master stems -> final timeline ----------------
STEMS = {}
for k in ('whoosh', 'hits', 'ui', 'typing'):
    y, sr = sf.read(f'sfx/v10_stem_{k}.wav', always_2d=True)
    out = np.zeros((NF, 2))
    for f0, m0, n in SEGS:
        a, b = int(round(m0 / FPS * SR)), int(round((m0 + n) / FPS * SR))
        seg = y[a:b].copy()
        r = int(0.004 * SR)  # tiny fades so nothing clicks at a splice
        seg[:r] *= np.linspace(0, 1, r)[:, None]
        seg[-r:] *= np.linspace(1, 0, r)[:, None]
        o = int(round(f0 / FPS * SR))
        out[o:o + len(seg)] += seg[: NF - o]
    STEMS[k] = out
STEMS['cutins'] = np.zeros((NF, 2))
master_cues = json.load(open('sfx/v10_cues_master.json'))
CUES = []
for t, stem, name, gdb, pan in master_cues:
    tf = m2f(t)
    if tf is not None:
        CUES.append((tf, stem, name, gdb, pan))

# ---------------- 2) sounds for the montage and the cut-ins ----------------
BLK = int(0.4 * SR) + 8
REF, LV = -30.0, -16.2   # same reference and voice level as gen8 (voice typical loudness, measured there)
M = dict(tap=-15.5, pop=-14, land=-10.5, click=-18, key=-17, whoosh=-14.5, swish=-19)

def mom(y):
    y = np.pad(y, ((0, BLK), (0, 0)))
    best = -99.0
    for a in range(0, len(y) - BLK + 1, int(0.05 * SR)):
        try:
            best = max(best, meter.integrated_loudness(y[a:a + BLK]))
        except Exception:
            pass
    return best
lnorm = lambda y: y * 10 ** ((REF - mom(y)) / 20)
def filt(y, kind, fc):
    return sosfilt(butter(2, fc, btype=kind, fs=SR, output='sos'), y, axis=0)
def pitch(y, s):
    return y if abs(s) < 0.02 else resample_poly(y, int(round(1000 / 2 ** (s / 12))), 1000, axis=0)
def fades(y, fi=0.001, fo=0.03):
    y = y.copy(); a, b = int(fi * SR), int(fo * SR)
    if a: y[:a] *= np.linspace(0, 1, a)[:, None]
    if b: y[-b:] *= np.linspace(1, 0, b)[:, None] ** 2
    return y
def U(n, a=None, b=None, fo=0.03):
    y, _ = sf.read(f'sfx/user/{n}.wav', always_2d=True)
    y = y[:, :2].astype(np.float64)
    if a is not None:
        y = fades(y[int(a * SR): int(b * SR)], 0.001, fo)
    return y
def env(y, w=0.01):
    k = int(w * SR); return np.convolve(np.abs(y.mean(1)), np.ones(k) / k, 'same')
onset = lambda y: int(np.argmax(np.abs(y).max(1) > 0.25 * np.abs(y).max()))
peak = lambda y: int(np.argmax(env(y)))

import variety as VY
PICK = VY.Picker(VY.load_pools(), seed=11)   # continues the usage counts of gen10.py
ROLE = dict(tap='small', pop='small', land='land', click='click', key='key', whoosh='whoosh', swish='swish')
def place(y, t, align, fam, pan, name, off_db=0.0, stem='cutins'):
    r = 'shutter' if 'shutter' in name else ROLE.get(fam)
    if r:
        y, sid = PICK.pick(r, 'your' if rng.random() < 0.25 else None)
        ctx = re.search(r'\((.*)\)', name)
        name = f'{r}: {sid}' + (f' ({ctx.group(1)})' if ctx else '')
    off = onset(y) if align == 'attack' else (len(y) if align == 'end' else peak(y))
    i0 = int(round(t * SR)) - off
    g = 10 ** ((LV + M[fam] + off_db - REF) / 20)
    gl, gr = g * (1 - max(0.0, pan) * 0.6), g * (1 - max(0.0, -pan) * 0.6)   # pan by turning the far side down
    s0, s1 = max(0, i0), min(NF, i0 + len(y))
    seg = y[s0 - i0: s1 - i0]
    STEMS[stem][s0:s1, 0] += seg[:, 0] * gl
    STEMS[stem][s0:s1, 1] += seg[:, 1] * gr
    CUES.append((t, stem, name, M[fam] + off_db, pan))

sw015 = [lnorm(pitch(filt(U('swoosh015'), 'highpass', 120), d)) for d in (-1.2, 0.0, 1.0)]
dragon = [lnorm(pitch(filt(U('swoosh_dragon'), 'highpass', 120), d)) for d in (-0.6, 0.6)]
flutter = [lnorm(K.whoosh('flutter', 0.5, s)) for s in range(4)]          # self-made: card flutter
push = [lnorm(K.whoosh('push', 0.45, s)) for s in range(2)]               # self-made: short push for the punch-in
shutter = [lnorm(pitch(U('shutter', 0.07, 0.34, 0.05), d)) for d in (-0.8, -0.3, 0.2, 0.6, -0.5, 0.4)]
appclick = [lnorm(pitch(U('appclick'), d)) for d in (0.0, 0.8)]
softpop = [lnorm(pitch(U('softpop', 0.03, 0.35), d)) for d in (0.0, -1.5, 1.5)]
popup = [lnorm(pitch(U('popupopen', 0.0, 0.4), d)) for d in (0.0, -1.0, 1.0)]
bubble = lnorm(U('bubblepop', 0.0, 0.2))
btn = [lnorm(pitch(U('btnclick'), d)) for d in np.linspace(-2, 4, 10)]
# real keyboard takes (Mixkit 1387 keyboard typing), one per separate hit
kb, _ = sf.read('sfx/mixkit/1387.wav', always_2d=True)
kb = kb[:, :2] if kb.shape[1] > 1 else np.repeat(kb, 2, 1)
if _ != SR:
    kb = resample_poly(kb, SR, _, axis=0)
e = env(kb, 0.004); thr = e.max() * 10 ** (-14 / 20)
hits = np.flatnonzero((e[1:] > thr) & (e[:-1] <= thr))
keys = [lnorm(fades(kb[max(0, h - 200): h + int(0.07 * SR)], 0.001, 0.02)) for h in hits[:40]]

# cubic bezier easing (src/theme.ts) so the % roll ticks land where the number changes
def bez(x1, y1, x2, y2):
    ts = np.linspace(0, 1, 2001)
    bx = 3 * (1 - ts) ** 2 * ts * x1 + 3 * (1 - ts) * ts ** 2 * x2 + ts ** 3
    by = 3 * (1 - ts) ** 2 * ts * y1 + 3 * (1 - ts) * ts ** 2 * y2 + ts ** 3
    return lambda x: float(np.interp(x, bx, by))
E_OUT = bez(0.16, 1, 0.3, 1)

F = lambda base, f: (base + f) / FPS

# ---- montage: "EVERYONE IS SAYING IT" (src/Intro.tsx) ----
m0 = MONT[0]
clips = json.load(open('src/data/intro.json'))['clips']
IN, GAP, LAND, HOLD, OUT = 12, 2, 9, 14, 22
starts = []
for i, c in enumerate(clips):
    starts.append(IN + 4 if i == 0 else starts[-1] + clips[i - 1]['dur'] + GAP)
last_end = starts[-1] + clips[-1]['dur']
place(sw015[0], F(m0, 6), 'peak', 'whoosh', 0, 'your swoosh 015, low (picture sinks back)', -2)
place(appclick[0], F(m0, 11), 'attack', 'pop', 0, 'your app click (chip: EVERYONE IS SAYING IT)', 1)
for i, s in enumerate(starts):
    pan = 0.0
    place(flutter[i % 4], F(m0, s - 6), 'peak', 'swish', pan, 'my card flutter (card flies in)', 2)
    place(shutter[i], F(m0, s + 1), 'attack', 'tap', pan, f'your camera shutter (card {i + 1}: {clips[i]["name"]})', -1)
for i, s in enumerate(starts[:-1]):   # each card shrinks into its tile after its line
    pan = float(np.clip(((i % 3) - 1) * 0.35, -0.5, 0.5))
    place(pitch(bubble, (i % 3) * 0.7), F(m0, s + clips[i]['dur'] + 8), 'attack', 'pop', pan, f'your bubble pop (card {i + 1} settles into its tile)', -4)
place(softpop[0], F(m0, last_end + 8), 'attack', 'pop', 0, 'your soft pop (collage complete)', -2)
place(dragon[0], F(m0, last_end + HOLD + 9), 'peak', 'whoosh', 0, 'your dragon swoosh (cards lift away)', -1)

# ---- PC cut-in (src/Inserts.tsx PcSad): trombone, crickets and snore are already in the programme ----
p0 = PC[0]
place(sw015[2], F(p0, 5), 'peak', 'whoosh', 0, 'your swoosh 015, high (picture sinks back)', -2)
place(appclick[1], F(p0, 7), 'attack', 'pop', 0, 'your app click (chip: PC PLAYERS RIGHT NOW)', 1)
for j, (at, x) in enumerate(((8, 590), (15, 1330), (22, 960))):
    pan = float(np.clip((x - 960) / 960, -0.5, 0.5))
    if j < 2:
        place(popup[j], F(p0, at + 4), 'attack', 'land', pan, f'your pop-up open (PC card {j + 1})', -3)
    else:
        place(softpop[1], F(p0, at + 4), 'attack', 'land', pan, 'your soft pop, low (front PC card lands)', -2)
place(bubble, F(p0, 45), 'attack', 'pop', -0.3, 'your bubble pop ("Still waiting... 13 years")', -2)
for zf in range(46, 140):   # every "z" that floats up from the sleeping guy (3 z's, each on a 54-frame loop)
    for kz in range(3):
        if zf - 46 - kz * 9 >= 0 and (zf - 46 - kz * 9) % 54 == 0:
            place(pitch(bubble, 3 + kz * 2), F(p0, zf + 1), 'attack', 'pop', -0.35, f'your bubble pop, high (z {kz + 1})', -7)
place(sw015[1], F(p0, 146), 'peak', 'whoosh', 0, 'your swoosh 015 (cards lift away)', -3)

# ---- mobile cut-in (src/Inserts.tsx MobileClip) ----
q0, MIN = MOB[0], 10
place(dragon[1], F(q0, 4), 'peak', 'whoosh', 0, 'your dragon swoosh, high (phone clip flies in)', -2)
place(softpop[2], F(q0, 12), 'attack', 'land', 0, 'your soft pop (clip lands)', -4)
kn = 0
for w, at in zip('GTA 6 mod APK download'.split(), (0.25, 0.7, 1.2, 1.7, 2.2)):
    fw = MIN + at * 30
    n = min(len(w), 3)
    for c in range(n):   # a short burst of keys that ends on the frame the word appears (~11 keys a second)
        place(keys[kn % len(keys)], F(q0, fw - (n - 1 - c) * 2.7), 'attack', 'key', 0.1, f'key (search bar: "{w}")', float(rng.uniform(-1, 1)))
        kn += 1
place(push[0], F(q0, MIN + 66 + 3), 'peak', 'swish', 0, 'my push whoosh (camera punches in on "download")', 1)
place(popup[2], F(q0, 81), 'attack', 'land', 0, 'your pop-up open (download chip: GTA6_mod.apk)', -2)
prev = 0
for f in range(84, 105):
    pct = round(E_OUT((f - 84) / 20) * 99)
    if pct // 10 > prev // 10 or (pct == 99 and prev < 99):
        place(btn[min(9, pct // 10)], F(q0, f), 'attack', 'click', 0, f'your button click (download {pct}%)', -1)
    prev = pct
place(softpop[1], F(q0, 115), 'attack', 'pop', 0, 'your soft pop ("stuck at 99%... forever")', -3)
for fb in (113, 122, 131, 140, 149, 158):   # the stuck 99% blinks
    place(btn[9 if (fb - 104) // 9 % 2 == 0 else 6], F(q0, fb), 'attack', 'click', 0, 'your button click (99% blinks)', -4)
place(sw015[0], F(q0, 156), 'peak', 'whoosh', 0, 'your swoosh 015, low (clip lifts away)', -3)

# ---------------- 3) mix + master ----------------
room = np.stack([np.convolve(STEMS['cutins'][:, c], K.ROOM[:, c])[:NF] for c in range(2)], axis=1)
STEMS['cutins'] += room * 10 ** (-21 / 20)
prog = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', prog_path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                                    capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)
NP = len(prog)
for k in STEMS:
    STEMS[k] = np.pad(STEMS[k], ((0, max(0, NP - NF)), (0, 0)))[:NP]
# SFX levels were set against public/audio.wav; follow the programme's voice level (measured on the long voice-only part)
voice, _ = sf.read('public/audio.wav', always_2d=True)
a_m, a_f = int(349 / FPS * SR), int(1057 / FPS * SR)
L = min(len(voice) - a_m, NP - a_f)
vv = voice[a_m:a_m + L]; vv = np.repeat(vv, 2, 1) if vv.shape[1] == 1 else vv
g_prog = meter.integrated_loudness(prog[a_f:a_f + L]) - meter.integrated_loudness(vv)
print(f'programme voice vs audio.wav: {g_prog:+.2f} dB')
for k in STEMS:
    STEMS[k] *= 10 ** (g_prog / 20)
sfx = sum(STEMS.values())
mix = prog + sfx

def limiter(x, ceil_db=-2.5, look=0.003, rel=0.08):
    ceil = 10 ** (ceil_db / 20)
    up = resample_poly(np.abs(x).max(axis=1), 4, 1)
    pk = up.reshape(-1, 4).max(axis=1)[: len(x)]
    need = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    g = minimum_filter1d(need, size=2 * int(look * SR) + 1)
    a = np.exp(-1 / (rel * SR))
    out = np.empty_like(g); cur = 1.0
    for i in range(len(g)):
        cur = g[i] if g[i] < cur else a * cur + (1 - a) * g[i]
        out[i] = cur
    return x * out[:, None], out

lp, ls, lm = meter.integrated_loudness(prog), meter.integrated_loudness(sfx), meter.integrated_loudness(mix)
# keep the programme's level (his voice is already mastered); the limiter only catches SFX peaks over the voice
G = 10 ** ((float(os.environ['TARGET']) - lm) / 20) if os.environ.get('TARGET') else 1.0
mix, g = limiter(mix * G, -2.0)
red = -20 * np.log10(g)
print('limiter reduction: >0.5 dB {:.3f}% of the time, >2 dB {:.4f}%'.format(np.mean(red > 0.5) * 100, np.mean(red > 2) * 100))
worst = np.argsort(g)[:1]
print(f'programme {lp:.1f} LUFS, sfx bus {ls:.1f} LUFS ({ls - lp:+.1f} vs programme), mix {lm:.1f} -> gain {20 * np.log10(G):+.1f} dB; '
      f'limiter max {-20 * np.log10(g.min()):.2f} dB at {np.argmin(g) / SR:.2f}s, active {np.mean(g < 0.999) * 100:.2f}% of the time; '
      f'final {meter.integrated_loudness(mix):.2f} LUFS')
tmp = os.path.join(pack, '_mix.wav')
sf.write(tmp, mix.astype(np.float32), SR, subtype='FLOAT')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', prog_path, '-i', tmp, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k',
                '-movflags', '+faststart', out_path], check=True)
os.remove(tmp)
sfx_all = np.zeros_like(prog)
for k in STEMS:
    y = STEMS[k] * G
    sfx_all += y
    sf.write(os.path.join(pack, f'stem_{k}.wav'), y.astype(np.float32), SR, subtype='FLOAT')
sf.write(os.path.join(pack, 'SFX_only_all.wav'), sfx_all.astype(np.float32), SR, subtype='FLOAT')
CUES.sort()
with open(os.path.join(pack, 'cue_sheet_v10.txt'), 'w') as fh:
    fh.write('SFX v10 cue sheet, final timeline (GTA6_Video_v5 = montage + PC + mobile cut-ins). No music.\n')
    fh.write('time       stem     dB under voice  pan    sound\n')
    for t, stem, name, gdb, pan in CUES:
        fh.write(f'{int(t // 60)}:{t % 60:06.3f}  {stem:8s} {gdb:+6.1f}        {pan:+.2f}  {name}\n')
yours = sum(1 for c in CUES if 'your' in c[2] or ': u_' in c[2])
PICK.save(); print('variety:', PICK.report())
print(len(CUES), 'cues', f'{len(CUES) / (NP / SR):.2f}/s; your own sounds in {yours} cues')
