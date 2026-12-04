"""SFX pass v6 for the GTA-6-on-mobile edit (no music) -- hybrid: Mixkit recordings + an own-designed signature kit
(sfx/kit6.py: pops on a pentatonic ladder, card landings, ticks, glass success, motion-matched whooshes, chapter
swell + impact, all layered from takes of recorded things and tuned by measurement against the recordings).
Modelled on the creator's reference video: airy whoosh on every scene change, reverse swell -> bass hit on chapter
changes, dry pops / clicks on the exact frame an element appears, message pops in chat scenes, key presses while text
types, tick runs on step / chapter / day sequences, glitches only where the picture shows a bug or lag, and silence
on the talking-head shots.
Every sound is a Mixkit recording (free licence, mixkit.co; files stay out of git). Samples are loudness-matched and
placed at a fixed margin under the voice, so each family sits evenly.
Cue times come from the rendered picture (frame-diff onsets, sfx/events.json) and from the storyboard code."""
import json, re
from collections import defaultdict, Counter
import numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import butter, sosfilt, resample_poly
from scipy.ndimage import minimum_filter1d
from scipy.signal import fftconvolve
import kit6 as K

SR, FPS = 48000, 30
rng = np.random.default_rng(11)
ROOT, MK = 'sfx', 'sfx/mixkit'
S = json.load(open(f'{ROOT}/scenes.json'))
EV = json.load(open(f'{ROOT}/events.json'))
TY = json.load(open(f'{ROOT}/typing.json'))
voice, vsr = sf.read('public/audio.wav', always_2d=True)
assert vsr == SR
if voice.shape[1] == 1:
    voice = np.repeat(voice, 2, axis=1)
N = len(voice)
meter = pl.Meter(SR)
BLK = int(0.4 * SR) + 8
REF = -30.0

# ---------------- helpers ----------------
def mom(y):
    """loudest 400 ms (K-weighted) of a stereo clip, in LUFS"""
    y = np.pad(y, ((0, BLK), (0, 0)))   # so the last window reaches the very end (rising swells peak there)
    best = -99.0
    for a in range(0, len(y) - BLK + 1, int(0.05 * SR)):
        try:
            best = max(best, meter.integrated_loudness(y[a:a + BLK]))
        except Exception:
            pass
    return best

def lnorm(y):
    return y * 10 ** ((REF - mom(y)) / 20)

def load(i):
    y, sr = sf.read(f'{MK}/{i}.wav', always_2d=True)
    if y.shape[1] == 1:
        y = np.repeat(y, 2, axis=1)
    if sr != SR:
        y = resample_poly(y, 160, 147, axis=0) if sr == 44100 else resample_poly(y, SR, sr, axis=0)
    return y[:, :2].astype(np.float64)

def env(y, w=0.004):
    k = max(1, int(w * SR))
    return np.convolve(np.abs(y.mean(axis=1)), np.ones(k) / k, 'same')

def fades(y, fi=0.002, fo=0.03):
    y = y.copy()
    a = min(int(fi * SR), len(y) // 4)
    b = min(int(fo * SR), len(y) // 2)
    if a:
        y[:a] *= np.linspace(0, 1, a)[:, None]
    if b:
        y[-b:] *= np.linspace(1, 0, b)[:, None] ** 2
    return y

def cut(y, a_s, b_s, fi=0.002, fo=0.03):
    return fades(y[max(0, int(a_s * SR)): int(b_s * SR)], fi, fo)

def around_peak(y, pre, post, fi=0.02, fo=0.08):
    p = int(np.argmax(env(y, 0.01))) / SR
    return cut(y, p - pre, p + post, fi, fo)

def events_in(y, thr_db=-22, gap=0.06):
    e = env(y)
    idx = np.flatnonzero(e > e.max() * 10 ** (thr_db / 20))
    out, a, p = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - p > gap * SR:
            out.append((a, p)); a = i
        p = i
    out.append((a, p))
    return out

def slices(i, pre=0.004, tail=0.09, min_db=-8, thr_db=-22, gap=0.06, maxn=None):
    """one clip per separate hit inside a multi-hit recording (natural round-robin takes)"""
    y = load(i)
    pk = np.abs(y).max()
    out = []
    ev_ = events_in(y, thr_db, gap)
    for j, (a, b) in enumerate(ev_):
        nxt = ev_[j + 1][0] if j + 1 < len(ev_) else len(y)
        end = min(b + int(tail * SR), nxt - int(0.004 * SR))
        seg = y[max(0, a - int(pre * SR)): end]
        if len(seg) < int(0.008 * SR) or np.abs(seg).max() < pk * 10 ** (min_db / 20):
            continue
        out.append(lnorm(fades(seg, 0.001, min(0.03, len(seg) / SR / 3))))
        if maxn and len(out) >= maxn:
            break
    return out

def filt(y, kind, fc, order=2):
    return sosfilt(butter(order, fc, btype=kind, fs=SR, output='sos'), y, axis=0)

def pitch(y, semis):
    if abs(semis) < 0.02:
        return y
    r = 2 ** (semis / 12)
    return resample_poly(y, int(round(1000 / r)), 1000, axis=0)

def onset_of(y):
    e = np.abs(y).max(axis=1)
    return int(np.argmax(e > 0.25 * e.max()))

def peak_of(y):
    return int(np.argmax(env(y, 0.01)))

# ---------------- bank (recordings only) ----------------
print('loading bank...', flush=True)
B = {}
one = lambda i, a, b, fo=0.03: [lnorm(cut(load(i), a, b, 0.001, fo))]
B['pop'] = slices(2359, tail=0.07)                       # six real pops: three bright, three round
B['pop2'] = slices(2925, tail=0.05)                      # dry pop-up: low, high
B['msg'] = one(2364, 0.035, 0.16)                        # message pop
B['land'] = one(3005, 0.02, 0.18)                        # hard pop click: bigger elements landing
B['click'] = one(2585, 0.0, 0.07) + one(2568, 0.0, 0.07) + slices(2997, tail=0.04) + slices(1113, tail=0.04, min_db=-10)
B['check'] = one(1119, 0.135, 0.27)                      # click box check
B['select'] = one(2568, 0.0, 0.07)
B['dbl'] = one(2580, 0.0, 0.2)
B['good'] = one(2356, 0.03, 0.30, 0.05)                  # positive notification
B['bad'] = one(2857, 0.03, 0.24, 0.05)                   # click error
B['badtap'] = one(2858, 0.0, 0.40, 0.05)                 # negative tone tap
b948 = load(948)
B['bass'] = [lnorm(filt(cut(b948, 0.01, 1.0, 0.002, 0.6), 'lowpass', 5000))]      # short bass hit
B['bass_tight'] = [lnorm(around_peak(load(2112), 0.03, 0.30, 0.004, 0.12))]        # tight bass hit
rv = load(2902)
p = peak_of(rv) / SR
B['reverse'] = [lnorm(filt(cut(rv, p - 1.05, p + 0.012, 0.35, 0.012), 'highpass', 70))]  # swell that ends on the cut
WH = {'quick': (168, 0.30, 0.34), 'cine': (166, 0.30, 0.30), 'wind': (3115, 0.11, 0.24), 'zoom': (2632, 0.40, 0.42),
      'air': (3114, 0.34, 0.36), 'sweep': (1467, 0.26, 0.42), 'airsweep': (174, 0.36, 0.34), 'fast': (1469, 0.40, 0.50),
      'deep': (1491, 0.24, 0.20)}
for k, (i, pre, post) in WH.items():
    base = filt(around_peak(load(i), pre, post, min(0.12, pre * 0.6), post * 0.6), 'highpass', 150)
    B['w_' + k] = [lnorm(pitch(base, d)) for d in (-0.5, 0.0, 0.5)]
ar = load(1492)
p = peak_of(ar) / SR
B['riser'] = [lnorm(filt(cut(ar, p - 0.8, p + 0.12, 0.3, 0.1), 'highpass', 200))]   # air rising into a moment
B['glitch'] = slices(1044, tail=0.02, gap=0.05)
B['paper'] = [lnorm(around_peak(load(1104), 0.12, 0.2, 0.02, 0.1))]
B['page'] = [lnorm(cut(load(2379), 0.93, 1.25, 0.01, 0.1))]
B['fire'] = [lnorm(filt(around_peak(load(1328), 0.55, 0.9, 0.3, 0.7), 'highpass', 90))]
B['key'] = slices(1387, tail=0.07, gap=0.05, min_db=-14, maxn=60) + slices(2532, tail=0.06, gap=0.045, min_db=-14, maxn=40)
B['key'] = [k for k in B['key'] if 0.02 < len(k) / SR < 0.2]
# ---- own-designed kit (kit6.py) ----
B['my_land'] = [lnorm(K.land(s)) for s in range(4)]
B['my_good'] = [lnorm(K.sparkle(0))]
B['my_hit'] = [lnorm(K.impact(s)) for s in range(2)]
B['my_swell'] = [lnorm(K.swell(1.0, s)) for s in range(2)]
for kind, dur in (('zoom', 0.62), ('rise', 0.56), ('push', 0.66), ('soft', 0.5)):
    B['my_w_' + kind] = [lnorm(K.whoosh(kind, dur, s)) for s in range(4)]
_pc, _tc = {}, {}
def my_pop(idx, seed):
    key = (idx % 8, seed % 4)
    if key not in _pc:
        _pc[key] = lnorm(K.pop(K.ladder(key[0], 880.0), key[1]))
    return _pc[key]
def my_tick(step, seed=0):
    key = (min(step, 14), seed % 5)
    if key not in _tc:
        _tc[key] = lnorm(K.tick(*key))
    return _tc[key]
for k, v in B.items():
    print(f'  {k:11s} {len(v):3d} takes, {np.mean([len(x) for x in v]) / SR * 1000:5.0f} ms')
RR = defaultdict(int)
def nxt(name):
    """next take, never the same one twice in a row"""
    L = B[name]
    RR[name] += 1
    return L[(RR[name] * 5 + RR[name] // len(L)) % len(L)] if len(L) > 1 else L[0]

# ---------------- stems + placement ----------------
LV = float(np.median([x for x in (mom(voice[a:a + BLK]) for a in range(0, N - BLK, 2 * SR)) if x > -45]))
print(f'voice typical loudness {LV:.1f} LUFS')
# margin under the voice (dB) per family
M = dict(pop=-14, land=-10.5, click=-18, msg=-12.5, check=-15, good=-10, bad=-11, key=-17, glitch=-15,
         whoosh=-14.5, whoosh_big=-12.5, swish=-19, reverse=-13, bass=-8, bass_small=-10, paper=-15, fire=-13, riser=-15)
STEMS = {k: np.zeros((N, 2)) for k in ['whoosh', 'hits', 'ui', 'typing']}
CUES = []

def place(stem, y, t_s, align, fam, pan=0.0, name='', off_db=0.0):
    off = onset_of(y) if align == 'attack' else (len(y) if align == 'end' else peak_of(y))
    i0 = int(round(t_s * SR)) - off
    gdb = LV + M[fam] + off_db - REF
    g = 10 ** (gdb / 20)
    gl = g * (1 - max(0.0, pan) * 0.6)
    gr = g * (1 - max(0.0, -pan) * 0.6)
    s0, s1 = max(0, i0), min(N, i0 + len(y))
    if s1 <= s0:
        return
    seg = y[s0 - i0: s1 - i0]
    STEMS[stem][s0:s1, 0] += seg[:, 0] * gl
    STEMS[stem][s0:s1, 1] += seg[:, 1] * gr
    CUES.append((t_s, stem, name, M[fam] + off_db, pan))

fr = lambda f: f / FPS
jit = lambda a=0.6: float(rng.uniform(-a, a))

# 1) scene changes: one airy whoosh per cut; chapter / background changes get swell -> bass hit; face shots stay silent
order = ['quick', 'wind', 'air', 'cine', 'sweep', 'zoom', 'airsweep', 'fast']
wi, last_w, bg_prev = 0, None, None
for k, sc in enumerate(S):
    if k == 0:
        continue
    st, prev = sc['start'], S[k - 1]
    big = sc['type'] in ('ChapterTitle', 'Chapters', 'EndCard') or (sc['bg'] is not None and sc['bg'] != bg_prev)
    if sc['bg']:
        bg_prev = sc['bg']
    if sc['type'] == 'Face':
        continue
    if prev['type'] == 'Face':
        place('hits', B['bass_tight'][0], fr(st + 1), 'attack', 'bass_small', 0, 'bass hit (back to graphics)')
        place('whoosh', B['my_w_zoom'][k % 4], fr(st + 2), 'peak', 'whoosh', 0, 'designed whoosh zoom')
        last_w = 'my_zoom'
        continue
    if big:
        place('whoosh', B['my_swell'][k % 2], fr(st), 'end', 'reverse', 0, 'designed swell into chapter')
        place('hits', B['my_hit'][k % 2], fr(st + 1), 'attack', 'bass', 0, 'designed impact (chapter)')
        place('whoosh', B['w_deep'][k % 3], fr(st + 2), 'peak', 'whoosh_big', 0, 'whoosh deep')
        last_w = 'deep'
        continue
    enter = sc['enter'] or 'zoom'
    w = order[wi % len(order)]
    wi += 1
    if w == last_w:
        w = order[wi % len(order)]
        wi += 1
    mine = {'rise': 'rise', 'push': 'push'}.get(enter, 'zoom' if k % 4 else 'soft')
    if (k % 2 == 0 or enter in ('rise', 'push')) and last_w != 'my_' + mine:
        # designed whoosh shaped for this move: rise climbs, push travels across the screen, zoom opens and closes
        last_w = 'my_' + mine
        place('whoosh', B['my_w_' + mine][k % 4], fr(st + 3), 'peak', 'whoosh', 0, f'designed whoosh {mine} ({enter})', jit())
        continue
    last_w = w
    place('whoosh', B['w_' + w][k % 3], fr(st + 3), 'peak', 'whoosh', 0, f'whoosh {w} ({enter})', jit())

# 2) element entrances seen in the picture
SPANS = [(t['from'], t['from'] + len(t['text']) * t['cps'] / 1.6 + 2) for t in TY]
in_typing = lambda f: any(a - 2 <= f <= b + 2 for a, b in SPANS)
merged = []
for e in sorted(EV, key=lambda e: e['f']):
    if merged and e['f'] - merged[-1]['f'] <= 3 and e['scene'] == merged[-1]['scene']:
        m = merged[-1]
        if e['mass'] > m['mass']:
            e2 = dict(e); e2['f'] = m['f']; e2['n'] = max(e['n'], m['n']); merged[-1] = e2
        continue
    merged.append(e)
IDC = [c for c in json.load(open(f'{ROOT}/identity.json')) if S[c['k']]['start'] - 2 <= c['f'] <= S[c['k']]['end']]
near_id = lambda f: any(abs(f - c['f']) <= 8 for c in IDC)
kept, last = [], -99
for e in merged:
    f, ty = e['f'], S[e['scene']]['type']
    if not ((e['n'] >= 3 and e['pk'] >= 8) or e['pk'] >= 12):
        continue
    if in_typing(f) or near_id(f) or ty == 'Face':
        continue
    if f - last < (14 if ty == 'PhoneLag' else 8):
        continue
    last = f
    kept.append(e)
by = defaultdict(list)
for e in kept:
    by[e['scene']].append(e)
kept = []
for k, L in by.items():
    rate = 0.3 if S[k]['type'] == 'PhoneLag' else 0.5
    cap = max(1, round((S[k]['end'] - S[k]['start']) / FPS * rate))
    kept += sorted(sorted(L, key=lambda e: -e['mass'])[:cap], key=lambda e: e['f'])
kept.sort(key=lambda e: e['f'])
seen = defaultdict(int)
strongest = {k: max(L, key=lambda e: e['mass'])['f'] for k, L in by.items()}
for e in kept:
    f, k = e['f'], e['scene']
    ty = S[k]['type']
    i = seen[k]
    seen[k] += 1
    pan = float(np.clip((e['x'] - 0.5) * 1.0, -0.5, 0.5))
    t = fr(f + 1)
    bigel = e['n'] >= 8 or e['mass'] > 60
    if ty == 'Chat':
        place('ui', pitch(B['msg'][0], 2.0 if e['x'] > 0.5 else 0.0), t, 'attack', 'msg', pan, 'message pop', jit())
    elif ty == 'PhoneLag':
        place('ui', nxt('glitch'), t, 'attack', 'glitch', pan, 'glitch (lag stutter)', jit())
    elif ty in ('BugDemo', 'BugSwarm', 'Chaos') and bigel:
        place('ui', nxt('glitch'), t, 'attack', 'glitch', pan, f'glitch ({ty})', jit())
    elif ty == 'Notebook' and i == 0:
        place('ui', B['page'][0], t, 'attack', 'paper', pan, 'page turn')
    elif ty == 'Notebook':
        place('ui', nxt('click'), t, 'attack', 'click', pan, 'pen tick', jit())
    elif ty == 'PhoneHot' and f == strongest[k]:
        place('whoosh', B['fire'][0], t, 'peak', 'fire', pan, 'fire whoosh (phone heats up)')
    elif ty == 'Flow' and not bigel:
        place('ui', my_tick(i % 6, i), t, 'attack', 'click', pan, f'designed tick (node {i + 1})', 3 + jit())
    elif bigel:
        if e['mass'] > 140 and ty in ('Gallery', 'Hero', 'Compare', 'Devices', 'PhoneReveal'):
            place('whoosh', B['w_wind'][i % 3], t, 'peak', 'swish', pan, 'slide-in swish')
        place('ui', B['my_land'][i % 4], t, 'attack', 'land', pan, 'designed landing (card / panel)', jit())
    else:
        place('ui', my_pop(i % 6, i), t, 'attack', 'pop', pan, f'designed pop (note {i % 6 + 1})', jit())

# identity cues from the storyboard code
for c in IDC:
    f, kind, pan, stp = c['f'], c['kind'], c.get('pan', 0), c.get('step', 0)
    t = fr(f)
    if kind == 'success':
        place('ui', B['my_good'][0], t, 'attack', 'good', pan, 'designed success (glass + warm tone)')
    elif kind == 'error':
        place('ui', B['bad'][0], t, 'attack', 'bad', pan, 'click error')
    elif kind == 'strike':
        place('whoosh', B['w_wind'][2], fr(f + 4), 'peak', 'swish', pan, 'strike-through swish')
        place('ui', B['bad'][0], fr(f + 6), 'attack', 'bad', pan, 'click error')
    elif kind == 'check':
        place('ui', pitch(B['check'][0], stp * 0.4), t, 'attack', 'check', pan, f'check {stp + 1}')
    elif kind == 'count':
        place('ui', my_tick(stp, stp), t, 'attack', 'click', pan, f'designed tick (day {stp + 1})', 2)
    elif kind == 'roll':
        place('ui', my_tick(stp, stp), t, 'attack', 'click', pan, f'designed tick (number roll {stp})', -3)
    elif kind == 'thud':
        place('hits', B['bass_tight'][0], t, 'attack', 'bass_small', pan, 'bass hit (number lands)')
        place('ui', B['my_land'][0], t, 'attack', 'land', pan, 'designed landing (number)')
    elif kind == 'item':
        place('ui', my_pop(stp, stp), t, 'attack', 'pop', pan, f'designed pop (list item {stp + 1})', 1)
    elif kind == 'item_bad':
        place('ui', pitch(B['pop2'][0], -4), t, 'attack', 'pop', pan, 'warning item (low pop)', 1)
    elif kind == 'morph':
        place('whoosh', B['my_w_rise'][1], fr(f + 17), 'peak', 'swish', pan, 'designed whoosh (cube -> curve)', 3)
        place('ui', my_pop(4, 1), fr(f + 30), 'attack', 'pop', pan, 'designed pop (curves settle)')

# 3) typing: real laptop key presses, at most 10 a second
for tr in TY:
    last = -99
    for c, ch in enumerate(tr['text']):
        f = tr['from'] + c * tr['cps'] / 1.6
        if f - last < 3:
            continue
        kk = B['key'][int(rng.integers(len(B['key'])))]
        place('typing', pitch(kk, -2.5) if ch == ' ' else kk, fr(f), 'attack', 'key', 0.1, 'space bar' if ch == ' ' else 'key', jit(1.2))
        last = f

# ---------------- mix + master ----------------
wet = np.stack([fftconvolve(STEMS['ui'][:, c], K.ROOM[:, c])[:N] for c in range(2)], axis=1)
STEMS['ui'] += wet * 10 ** (-21 / 20)   # one small room for every UI sound, recorded or designed
sfx = sum(STEMS.values())
mix = voice + sfx

def limiter(x, ceil_db=-3.0, look=0.003, rel=0.08):
    ceil = 10 ** (ceil_db / 20)
    up = resample_poly(np.abs(x).max(axis=1), 4, 1)
    pk = up.reshape(-1, 4).max(axis=1)[: len(x)]
    need = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    g = minimum_filter1d(need, size=2 * int(look * SR) + 1)
    a = np.exp(-1 / (rel * SR))
    out = np.empty_like(g)
    cur = 1.0
    for i in range(len(g)):
        cur = g[i] if g[i] < cur else a * cur + (1 - a) * g[i]
        out[i] = cur
    return x * out[:, None], out

lv, ls = meter.integrated_loudness(voice), meter.integrated_loudness(sfx)
lufs = meter.integrated_loudness(mix)
G = 10 ** ((-14.0 - lufs) / 20)
mix, g = limiter(mix * G)
print(f'voice {lv:.1f} LUFS, sfx bus {ls:.1f} LUFS, mix {lufs:.1f}; limiter max {-20 * np.log10(g.min()):.2f} dB at {np.argmin(g) / SR:.2f}s; final {meter.integrated_loudness(mix):.2f} LUFS')
sf.write(f'{ROOT}/mix.wav', mix.astype(np.float32), SR, subtype='FLOAT')
for k in STEMS:
    sf.write(f'{ROOT}/stem_{k}.wav', (STEMS[k] * G).astype(np.float32), SR, subtype='FLOAT')
CUES.sort()
with open(f'{ROOT}/cue_sheet.txt', 'w') as fh:
    fh.write('time      stem    dB under voice  pan   sound\n')
    for t, stem, name, gdb, pan in CUES:
        fh.write(f'{int(t // 60)}:{t % 60:06.3f}  {stem:7s} {gdb:+6.1f}  {pan:+.2f}  {name}\n')
print(len(CUES), 'cues', f'{len(CUES) / (N / SR):.2f}/s', dict(Counter(c[1] for c in CUES)))
print(Counter(re.sub(r'[\d(].*', '', c[2]).strip() for c in CUES).most_common())
