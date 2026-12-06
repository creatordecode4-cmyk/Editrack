"""SFX pass v10 (creator's rule): every cue still lands where v9 put it, but the SOUND comes from sfx/variety.py --
one sound plays 2-3 times in a row, then a different one takes over, and no sound plays more than 3 times in the video.
SFX pass v9 ("a sound for every single thing"): v8 with every element the picture shows getting a sound --
weak changes (highlight glows, small text) get soft sounds 4 dB down so they are felt, not heard; the floating keywords
on the face shots get a swipe / pop; every cut to a face shot gets a quiet swish.
SFX pass v8: v7 rebuilt around the creator's own SFX pack (sfx/user/*.wav: app click, button click, bubble pop,
soft pop, pop-up open, camera shutter, water drop, UI notify, sci-fi click, two swooshes, riser), plus lessons from two
sound-design tutorials: silence right before a big hit (hard drop), riser into a new point, peaks on the cut / click /
fastest motion, pan to the element, fewer sounds rather than more. Writes STEMS ONLY on the master timeline
(sfx/v8_stem_*.wav); edit/sfx_v8.py places them on the final timeline and adds the montage / cut-in cues.
SFX pass v7 (variety pass: every scene gets its own sound palette, ~30 whoosh types, least-recently-used
rotation for transitions, chapter hits, success and error sounds; built on v6)
SFX pass v6 for the GTA-6-on-mobile edit (no music) -- hybrid: Mixkit recordings + an own-designed signature kit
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


# ---------------- v7: wider bank ----------------
from earshot import sounds as ES
def E(design, n, dur=None, hp=None, lp=None):
    out = []
    for s in range(1, n + 1):
        y = K.es(design, s, dur)
        if hp: y = K._f(y, 'highpass', hp)
        if lp: y = K._f(y, 'lowpass', lp)
        out.append(lnorm(K._st(K._norm(K._fade(y, 0.0005, 0.02)))))
    return out
def EW(design, n, md):
    out = []
    for s in range(1, n + 1):
        y, m = ES.render(design, seed=s)
        y = np.asarray(y, dtype=np.float64)
        y = y.mean(axis=1) if y.ndim > 1 else y
        if m.get('sr', SR) != SR:
            y = resample_poly(y, SR, m['sr'])
        y = filt(K._st(K._norm(y)), 'highpass', 150)
        out.append(lnorm(around_peak(y, md * 0.5, md * 0.5, md * 0.25, md * 0.3)))
    return out
UD = 'sfx/user'
def uload(n):
    y, sr = sf.read(f'{UD}/{n}.wav', always_2d=True)
    return y[:, :2].astype(np.float64)
def uvar(n, semis=(0.0,), a=None, b=None, fo=0.03, hp=None):
    y = uload(n)
    if a is not None:
        y = cut(y, a, b, 0.001, fo)
    if hp:
        y = filt(y, 'highpass', hp)
    return [lnorm(pitch(y, d)) for d in semis]
SMALL = {
    'recorded pop': B['pop'],
    'glass tap': E('glass/tap', 5, 0.12, hp=400),
    'switch click': E('switch/panel', 3, 0.06) + E('switch/small', 3, 0.05),
    'bubble-wrap pop': E('bubblewrap/pop', 5, 0.07),
    'mouse click': one(1120, 0.0, 0.12) + one(902, 0.0, 0.12) + one(2585, 0.0, 0.07),
    'dry pop-up': B['pop2'] + [lnorm(pitch(y, d)) for y, d in zip(B['pop2'], (2.0, -2.0))],
    'fingertip tap': E('tap/fingertip', 5, 0.08, hp=150),
    'clip snap': E('clip/snap', 4, 0.06),
    'interface tone': one(2573, 0.10, 0.36, 0.08) + slices(1113, tail=0.04, min_db=-10) + one(2568, 0.0, 0.07),
    'your bubble pop': uvar('bubblepop', (-1.5, 0.0, 1.0, 2.0), 0.0, 0.2),
    'your app click': uvar('appclick', (-1.0, 0.0, 0.8)),
    'your soft pop': uvar('softpop', (-1.0, 0.0, 1.5), 0.03, 0.35),
}
LAND = {
    'designed landing': B['my_land'],
    'hard pop': B['land'] + [lnorm(pitch(B['land'][0], d)) for d in (-1.2, 1.2)],
    'wood knock': E('knock/table', 4, 0.2, hp=90),
    'book thump': E('thump/book', 3, 0.25, hp=90),
    'soft thump': E('thump/soft', 5, 0.25, hp=90),
    'paper flick': E('flick/paper', 4, 0.12),
    'appear thump': E('thump/appear', 4, 0.2, hp=90),
    'device click': one(269, 0.155, 0.5, 0.15),
    'wood land': E('land/wood', 4, 0.15, hp=90),
    'door thump': E('thump/door', 2, 0.3, hp=80, lp=1800),
    'your pop-up open': uvar('popupopen', (-1.0, 0.0, 1.0), 0.0, 0.4),
}
B['u_shutter'] = uvar('shutter', (-0.6, 0.0, 0.6), 0.07, 0.34, 0.05)
B['u_drop'] = uvar('waterdrop', (0.0,), 0.0, 0.55, 0.15)
B['u_notify'] = uvar('uipack5', (0.0,), 0.1, 0.62, 0.08)
B['u_scifi'] = uvar('scificlick', (0.0, 1.0), 0.0, 0.6, 0.25)
B['u_btn'] = uvar('btnclick', (-1.0, 0.0, 1.0, 2.0))
for nm, src in (('u_sw015', 'swoosh015'), ('u_dragon', 'swoosh_dragon')):
    B[nm] = [lnorm(pitch(filt(uload(src), 'highpass', 120), d)) for d in (-0.7, 0.0, 0.7)]
_r = uload('riser7')
B['u_riser'] = [lnorm(filt(cut(_r, 0.55, 1.95, 0.4, 0.015), 'highpass', 150))]  # rises for 1.4 s, ends at its loudest
# v8: the creator's own sounds lead (half the palettes); no synth / pitch-ladder pops any more
PALETTES = [('your bubble pop', 'your pop-up open'), ('glass tap', 'wood knock'), ('your soft pop', 'hard pop'),
            ('your app click', 'book thump'), ('recorded pop', 'your pop-up open'), ('switch click', 'soft thump'),
            ('your bubble pop', 'device click'), ('fingertip tap', 'wood land'), ('your soft pop', 'appear thump'),
            ('mouse click', 'paper flick'), ('your app click', 'your pop-up open'), ('clip snap', 'door thump')]
# whooshes: recorded (Mixkit + earshot recording-learned) and designed, grouped by the move they suit
for k, (i, pre, post) in {'longair': (3205, 0.10, 0.34), 'tech': (175, 0.25, 0.3), 'airhit': (1506, 0.4, 0.3), 'windcine': (169, 0.5, 0.55)}.items():
    B['w_' + k] = [lnorm(pitch(filt(around_peak(load(i), pre, post, pre * 0.6, post * 0.6), 'highpass', 150), d)) for d in (-0.5, 0.0, 0.5)]
B['w_paper'] = slices(1101, pre=0.1, tail=0.15, min_db=-14, gap=0.2)
for k, (d, md) in {'airy': ('whoosh/airy', 0.44), 'esweep': ('whoosh/sweep', 0.42), 'cloth': ('whoosh/cloth', 0.39), 'hand': ('swipe/hand', 0.48),
                   'esoft': ('whoosh/soft', 0.38), 'blade': ('whoosh/blade', 0.40), 'stick': ('whoosh/stick', 0.32), 'swish': ('swish/fast', 0.48),
                   'plank': ('whoosh/plank', 0.35)}.items():
    B['w_' + k] = EW(d, 3, md)
for kind, dur in (('low', 0.7), ('flutter', 0.55)):
    B['my_w_' + kind] = [lnorm(K.whoosh(kind, dur, s)) for s in range(4)]
WSET = {'rise': ['u_sw015', 'my_w_rise', 'w_wind', 'w_tech', 'w_blade', 'w_longair', 'w_stick', 'w_swish'],
        'push': ['u_sw015', 'my_w_push', 'w_zoom', 'w_hand', 'w_quick', 'w_cloth', 'w_fast', 'w_paper', 'my_w_flutter'],
        'zoom': ['u_sw015', 'u_dragon', 'my_w_zoom', 'w_cine', 'w_airy', 'my_w_soft', 'w_air', 'w_esweep', 'w_sweep', 'w_plank', 'w_airsweep', 'w_esoft', 'w_airhit', 'my_w_low', 'w_windcine']}
# chapter changes
B['cymbal'] = [lnorm(filt(K._st(K.swell.__globals__['es']('cymbal/reverse', s)), 'highpass', 300)) for s in (1, 2)]
B['knocksub'] = [lnorm(cut(load(2303), 0.0, 1.0, 0.002, 0.3))]
B['bassswitch'] = [lnorm(cut(load(2331), 0.12, 1.0, 0.003, 0.5))]
B['bigimpact'] = [lnorm(filt(around_peak(load(2908), 0.05, 0.9, 0.03, 0.5), 'highpass', 40))]
SWELLS = ['u_riser', 'reverse', 'u_riser', 'cymbal', 'riser', 'my_swell']
HITS = ['my_hit', 'bass', 'knocksub', 'bigimpact', 'bassswitch']
SMALLHITS = ['bass_tight', 'bassswitch', 'my_hit', 'knocksub']
GOODS = [B['u_notify'][0], B['good'][0], B['my_good'][0], one(2863, 0.0, 0.7, 0.3)[0], one(947, 0.0, 0.6, 0.3)[0]]
BADS = [B['bad'][0], B['badtap'][0], one(2848, 0.0, 0.3, 0.1)[0]]
B['glitch'] = B['glitch'] + one(1021, 0.0, 0.5, 0.1) + one(1022, 0.05, 0.45, 0.15)
KEYSETS = [B['key'][:60], B['key'][60:], E('keyboard/mechanical', 6, 0.16) + E('keyboard/laptop', 6, 0.14)]
print('  small families', {k: (len(v) if v else 24) for k, v in SMALL.items()})
print('  whoosh types', sum(len(v) for v in WSET.values()), '| landing families', len(LAND))
USED = {}
def lru(names, tag):
    """the candidate used longest ago (never-used first), so types repeat as rarely as possible"""
    best = min(names, key=lambda n_: USED.get((tag, n_), -1e9))
    USED[(tag, best)] = len(CUES)
    return best

# ---------------- stems + placement ----------------
LV = float(np.median([x for x in (mom(voice[a:a + BLK]) for a in range(0, N - BLK, 2 * SR)) if x > -45]))
print(f'voice typical loudness {LV:.1f} LUFS')
# margin under the voice (dB) per family
M = dict(tap=-15.5, pop=-14, land=-10.5, click=-18, msg=-12.5, check=-15, good=-10, bad=-11, key=-17, glitch=-15,
         whoosh=-14.5, whoosh_big=-12.5, swish=-19, reverse=-13, bass=-8, bass_small=-10, paper=-15, fire=-13, riser=-15)
STEMS = {k: np.zeros((N, 2)) for k in ['whoosh', 'hits', 'ui', 'typing']}
CUES = []
ONE_THING = {S[k]['start'] for k in range(len(S)) if S[k]['type'] == 'Statement' and S[k]['bg'] == 'purple' and 10000 < S[k]['start'] < 10200} | {S[k]['start'] for k in range(len(S)) if S[k]['type'] == 'Statement' and S[k]['start'] == 8141}

def place(stem, y, t_s, align, fam, pan=0.0, name='', off_db=0.0):
    off = onset_of(y) if align == 'attack' else (len(y) if align == 'end' else peak_of(y))
    i0 = int(round(t_s * SR)) - off
    if abs(t_s - 202.8) < 0.12 and stem == 'ui':
        off_db -= 3.0   # sits on a loud voice peak: keep the limiter under 5 dB here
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

# ---------------- v10: every sound through the variety manager ----------------
import variety as VY
VP = VY.load_pools()
PICK = VY.Picker(VP, seed=10, fresh=True)
def role_of(fam, name):
    if 'water drop' in name: return None
    if name.startswith(('key', 'space bar')): return 'key'
    if 'footstep: heavy' in name: return 'heavy'
    if 'footstep' in name: return 'step'
    if 'shutter' in name: return 'shutter'
    return {'glitch': 'glitch', 'good': 'good', 'bad': 'bad', 'click': 'click', 'check': 'click', 'tap': 'small', 'pop': 'small',
            'msg': 'small', 'land': 'land', 'whoosh': 'whoosh', 'whoosh_big': 'whoosh', 'fire': 'whoosh', 'swish': 'swish',
            'reverse': 'swell', 'riser': 'swell', 'paper': 'paper', 'bass': 'hit', 'bass_small': 'hit'}.get(fam)
_place0 = place
def place(stem, y, t_s, align, fam, pan=0.0, name='', off_db=0.0):
    r = role_of(fam, name)
    if r is not None:
        y, sid = PICK.pick(r, 'your' if rng.random() < 0.2 else None)
        ctx = re.search(r'\((.*)\)', name)
        name = f'{r}: {sid}' + (f' ({ctx.group(1)})' if ctx else '')
        if r == 'swell':
            align = 'end'
    _place0(stem, y, t_s, align, fam, pan, name, off_db)
jit = lambda a=0.6: float(rng.uniform(-a, a))


# 1) scene changes: least-recently-used whoosh of the right kind for the move; chapter changes rotate swell + hit
DROPS = []
bg_prev = None
for k, sc in enumerate(S):
    if k == 0:
        continue
    st, prev = sc['start'], S[k - 1]
    big = sc['type'] in ('ChapterTitle', 'Chapters', 'EndCard') or (sc['bg'] is not None and sc['bg'] != bg_prev)
    if sc['bg']:
        bg_prev = sc['bg']
    if sc['type'] == 'Face':   # v9: a quiet swish on the cut to his face
        w = lru(['w_esoft', 'w_cloth', 'w_airy', 'w_hand', 'my_w_soft'], 'faceswish')
        place('whoosh', B[w][k % len(B[w])], fr(st), 'peak', 'swish', 0, f'swish: {w} (cut to face)', -1)
        continue
    enter = sc['enter'] or 'zoom'
    if prev['type'] == 'Face':
        h = lru(SMALLHITS, 'smallhit')
        place('hits', B[h][k % len(B[h])], fr(st + 1), 'attack', 'bass_small', 0, f'hit: {h} (back to graphics)')
        w = lru(WSET['zoom'], 'w')
        place('whoosh', B[w][k % len(B[w])], fr(st + 2), 'peak', 'whoosh', 0, f'whoosh: {w}')
        continue
    if big:
        sw, h = lru(SWELLS, 'swell'), lru(HITS, 'hit')
        y = B[sw][k % len(B[sw])]
        place('whoosh', y, fr(st) - 0.10, 'end' if sw in ('my_swell', 'reverse', 'u_riser') else 'peak', 'reverse', 0, f'swell: {sw} (into chapter, stops 0.1 s early)')
        DROPS.append(fr(st))
        place('hits', B[h][k % len(B[h])], fr(st + 1), 'peak' if h == 'bigimpact' else 'attack', 'bass', 0, f'hit: {h} (chapter)')
        w = lru(['w_deep', 'my_w_low', 'w_windcine'], 'w')
        place('whoosh', B[w][k % len(B[w])], fr(st + 2), 'peak', 'whoosh_big', 0, f'whoosh: {w}', -1.5)
        continue
    w = lru(WSET[enter if enter in WSET else 'zoom'], 'w')
    place('whoosh', B[w][k % len(B[w])], fr(st + 3), 'peak', 'whoosh', 0, f'whoosh: {w} ({enter})', jit())

# 2) element entrances seen in the picture: each scene has its own palette (small sound + landing sound)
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
    if e['pk'] < 5:   # v9: everything the picture shows, down to small highlights
        continue
    if in_typing(f) or near_id(f) or ty == 'Face':
        continue
    if f - last < (10 if ty == 'PhoneLag' else 5):
        continue
    last = f
    kept.append(e)
by = defaultdict(list)
for e in kept:
    by[e['scene']].append(e)
kept = []
for k, L in by.items():
    rate = 0.6 if S[k]['type'] == 'PhoneLag' else 1.4
    cap = max(1, round((S[k]['end'] - S[k]['start']) / FPS * rate))
    kept += sorted(sorted(L, key=lambda e: -e['mass'])[:cap], key=lambda e: e['f'])
kept.sort(key=lambda e: e['f'])
PAL_ORDER = [0, 5, 2, 9, 4, 7, 10, 1, 6, 11, 3, 8]
PAL, j = {}, 0
for k, sc in enumerate(S):
    if sc['type'] != 'Face':
        PAL[k] = (PALETTES[PAL_ORDER[j % 12]], PALETTES[PAL_ORDER[(j + 6) % 12]])   # two palettes per scene, taken in turn
        j += 1
def small(k, i):
    fam = PAL[k][i % 2][0]
    L = SMALL[fam]
    return pitch(L[(i + k) % len(L)], (i % 4) * 0.45), fam
def landing(k, i):
    fam = PAL[k][i % 2][1]
    L = LAND[fam]
    return L[(i + k) % len(L)], fam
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
    soft = -4.0 if (e['pk'] < 8 and e['n'] < 3) else 0.0
    if ty == 'Chat':
        place('ui', pitch(B['msg'][0], 2.0 if e['x'] > 0.5 else 0.0), t, 'attack', 'msg', pan, 'message pop', jit() + soft)
    elif ty == 'PhoneLag':
        place('ui', nxt('glitch'), t, 'attack', 'glitch', pan, 'glitch (lag stutter)', jit() + soft)
    elif ty in ('BugDemo', 'BugSwarm', 'Chaos') and bigel:
        place('ui', nxt('glitch'), t, 'attack', 'glitch', pan, f'glitch ({ty})', jit() + soft)
    elif ty == 'Notebook' and i == 0:
        place('ui', B['page'][0], t, 'attack', 'paper', pan, 'page turn')
    elif ty == 'PhoneHot' and f == strongest[k]:
        place('whoosh', B['fire'][0], t, 'peak', 'fire', pan, 'fire whoosh (phone heats up)')
    elif ty in ('Gallery', 'Hero') and bigel and i % 2 == 0:
        place('ui', nxt('u_shutter'), t, 'attack', 'tap', pan, 'your camera shutter (image appears)', jit() + soft)
    elif ty in ('Prompt', 'Chat') and i == 0:
        place('ui', B['u_scifi'][k % 2], t, 'attack', 'tap', pan, 'your sci-fi click (AI)', jit() - 2)
    elif bigel:
        if e['mass'] > 140 and ty in ('Gallery', 'Hero', 'Compare', 'Devices', 'PhoneReveal'):
            w = lru(['w_wind', 'w_tech', 'w_paper', 'my_w_flutter', 'w_stick'], 'swish')
            place('whoosh', B[w][i % len(B[w])], t, 'peak', 'swish', pan, f'slide-in swish: {w}')
        y, fam = landing(k, i)
        place('ui', y, t, 'attack', 'land', pan, f'landing: {fam}', jit() + soft)
    else:
        y, fam = small(k, i)
        place('ui', y, t, 'attack', 'pop' if 'pop' in fam else 'tap', pan, f'small: {fam}', jit() + soft)

# identity cues from the storyboard code
ng = nb = 0
for c in IDC:
    f, kind, pan, stp, k = c['f'], c['kind'], c.get('pan', 0), c.get('step', 0), c['k']
    t = fr(f)
    if kind == 'success':
        place('ui', GOODS[ng % len(GOODS)], t, 'attack', 'good', pan, f'success #{ng % len(GOODS) + 1}'); ng += 1
    elif kind == 'error':
        place('ui', BADS[nb % len(BADS)], t, 'attack', 'bad', pan, f'error #{nb % len(BADS) + 1}'); nb += 1
    elif kind == 'strike':
        place('whoosh', B['w_wind'][2], fr(f + 4), 'peak', 'swish', pan, 'strike-through swish')
        place('ui', BADS[nb % len(BADS)], fr(f + 6), 'attack', 'bad', pan, f'error #{nb % len(BADS) + 1}'); nb += 1
    elif kind == 'check':
        y = pitch(B['check'][0], stp * 0.4) if k % 2 else pitch(SMALL['your app click'][1], stp * 0.4)
        place('ui', y, t, 'attack', 'check', pan, f'run: {"click-box check" if k % 2 else "your app click"} {stp + 1}')
    elif kind == 'count':
        y = pitch(B['u_btn'][1], stp * 0.25) if k % 2 else pitch(B['click'][stp % 2], stp * 0.3)
        place('ui', y, t, 'attack', 'click', pan, f'run: {"your button click" if k % 2 else "classic click"} (day {stp + 1})', 2)
    elif kind == 'roll':
        y = B['u_btn'][stp % 4] if k % 2 == 0 else pitch(B['click'][2 + stp % 2], min(stp, 12) * 0.35)
        place('ui', y, t, 'attack', 'click', pan, f'run: {"your button click" if k % 2 == 0 else "fine click"} (number roll {stp})', -1)
    elif kind == 'thud':
        h = lru(SMALLHITS, 'smallhit')
        place('hits', B[h][0], t, 'attack', 'bass_small', pan, f'hit: {h} (number lands)')
        y, fam = landing(k, 0)
        place('ui', y, t, 'attack', 'land', pan, f'landing: {fam} (number)')
    elif kind == 'item':
        y, fam = small(k, stp)
        place('ui', y, t, 'attack', 'pop' if 'pop' in fam else 'tap', pan, f'small: {fam} (list item {stp + 1})', 1)
    elif kind == 'item_bad':
        place('ui', pitch(B['pop2'][0], -4), t, 'attack', 'pop', pan, 'warning item (low pop)', 1)
    elif kind == 'morph':
        place('whoosh', B['my_w_rise'][1], fr(f + 17), 'peak', 'swish', pan, 'whoosh: my_w_rise (cube -> curve)', 3)
        y, fam = small(k, 4)
        place('ui', y, fr(f + 30), 'attack', 'pop' if 'pop' in fam else 'tap', pan, f'small: {fam} (curves settle)')

# 3) typing: a different keyboard for each typed run, at most 10 keys a second
for n_, tr in enumerate(TY):
    last = -99
    KS = KEYSETS[n_ % len(KEYSETS)]
    for c, ch in enumerate(tr['text']):
        f = tr['from'] + c * tr['cps'] / 1.6
        if f - last < 3:
            continue
        kk = KS[int(rng.integers(len(KS)))]
        place('typing', pitch(kk, -2.5) if ch == ' ' else kk, fr(f), 'attack', 'key', 0.1, ('space bar' if ch == ' ' else 'key') + f' (keyboard {n_ % len(KEYSETS) + 1})', jit(1.2))
        last = f

# 6) continuous animations, frames from the scene code (sfx/extra_dump.ts -> sfx/extra.json)
X = json.load(open(f'{ROOT}/extra.json'))
def bez(x1, y1, x2, y2):
    ts_ = np.linspace(0, 1, 2001)
    bx = 3 * (1 - ts_) ** 2 * ts_ * x1 + 3 * (1 - ts_) * ts_ ** 2 * x2 + ts_ ** 3
    by = 3 * (1 - ts_) ** 2 * ts_ * y1 + 3 * (1 - ts_) * ts_ ** 2 * y2 + ts_ ** 3
    return lambda x: float(np.interp(x, bx, by))
INOUT = bez(0.65, 0, 0.35, 1)
UBTN = [lnorm(pitch(load_u, d)) for load_u, d in [(uload('btnclick'), d) for d in np.linspace(-3, 5, 17)]]
STEP_W = E('step/wood', 6, 0.25, hp=90)
STEP_H = E('step/concrete', 4, 0.28, hp=60)
lg = X['lag']
prev = 18
for f in range(int(lg['load0']), int(lg['load1']) + 1):   # GAME LOAD 18% -> 97%: a tick every 5 %
    ld = 18 + 79 * INOUT((f - lg['load0']) / (lg['load1'] - lg['load0']))
    if int(ld // 5) > int(prev // 5):
        place('ui', UBTN[min(16, int(ld // 5) - 3)], fr(f), 'attack', 'click', 0.25, f'your button click (game load {int(ld)}%)', -1)
    if prev <= 85.1 < ld:
        place('ui', BADS[1], fr(f + 1), 'attack', 'bad', 0.25, 'error tap (load bar turns red)', -3)
    prev = ld
for j, f in enumerate(range(int(lg['fps0']), int(lg['fps1']), 9)):   # FPS counter falls 60 -> 9: slower, lower ticks
    place('ui', pitch(UBTN[8], -j * 0.5), fr(f), 'attack', 'click', -0.35, 'your button click, falling (FPS drops)', -6)
place('ui', SMALL['interface tone'][0], fr(lg['spin']), 'attack', 'tap', -0.35, 'interface tone (loading spinner)', -2)
bo = X['blockout']
place('whoosh', B['w_paper'][0], fr(bo['line'] + 15), 'peak', 'swish', 0, 'paper swipe (ground line draws)', -1)
for j, (x, w) in enumerate([(150, 250), (420, 170), (640, 300), (1020, 220), (1290, 330), (1660, 190)]):
    place('ui', LAND['wood knock'][j % 4], fr(bo['bAt'] + j * 5 + 9), 'attack', 'land', float(np.clip((x + w / 2 - 960) / 1200, -0.6, 0.6)), f'landing: wood knock (box {j + 1} rises)', -5)
nstep = 0
for j, (x, o) in enumerate([(330, 0.0), (930, 0.35), (1560, 0.6)]):   # three stickmen walking: every footfall
    at = bo['stickAt'] + j * 7
    for f in range(int(at) + 2, bo['end']):
        for off in (0.0, 0.5):
            if int((f - 1) / 34 + o + off) < int(f / 34 + o + off):
                place('ui', STEP_W[nstep % 6], fr(f), 'attack', 'tap', float(np.clip((x - 960) / 1100, -0.6, 0.6)), f'footstep: wood (stickman {j + 1})', -3 if j == 1 else -6)
                nstep += 1
for bg_ in X['bug']:
    if bg_['kind'] == 'lunge':   # the gym-lunge walk: a heavy thud on every lunge
        for n_, f in enumerate(np.arange(bg_['at'] + 20, bg_['end'] - 2, 20)):
            place('ui', STEP_H[n_ % 4], fr(f), 'attack', 'land', 0.2, 'footstep: heavy lunge', -1)
            place('hits', LAND['soft thump'][n_ % 5], fr(f), 'attack', 'land', 0.2, 'soft thump (lunge lands)', -6)
    else:   # broken posture: the stick slides along, shivering
        for f in np.arange(bg_['at'] + 4, bg_['end'] - 10, 22):
            place('ui', pitch(B['paper'][0], float(rng.uniform(-1.5, 1.5))), fr(f), 'attack', 'paper', 0.2, 'paper slide (broken stickman shuffles)', -4)

# 5) face-shot keywords: each phrase wipes in left -> right (swipe), the big accent word gets a pop / thump
for mt in re.finditer(r"\{t: (\d+), text: (['\"])(.*?)\2, kind: '(\w+)'.*?\}", open('src/FaceWords.tsx').read()):
    f, text, kind, accent = int(mt.group(1)), mt.group(3), mt.group(4), 'accent: true' in mt.group(0)
    if kind == 'caps':
        place('ui', LAND['book thump'][f % 3], fr(f + 2), 'attack', 'land', 0.3, f'landing: book thump (face word "{text}")', -2)
    elif accent:
        place('ui', SMALL['your soft pop'][f % 3], fr(f + 2), 'attack', 'pop', 0.3, f'your soft pop (face word "{text}")', -2)
    else:
        place('whoosh', B['w_paper'][f % len(B['w_paper'])], fr(f + 5), 'peak', 'swish', 0.3, f'paper swipe (face words "{text}")', -1)

# 4) "one thing" moments: the creator's water drop, right after the silence
for k, sc in enumerate(S):
    if sc['type'] == 'Statement' and sc['start'] in ONE_THING:
        place('ui', B['u_drop'][0], fr(sc['start'] + 6), 'attack', 'good', 0, 'your water drop ("one thing")', -2)

# ---------------- hard drop + room + stems ----------------
for t_h in DROPS:   # nothing small in the 0.35 s before a chapter hit, so the hit lands on silence
    a_, b_ = int((t_h - 0.35) * SR), int((t_h - 0.03) * SR)
    for k_ in ('ui', 'typing'):
        g_ = np.zeros(b_ - a_); r_ = int(0.02 * SR); g_[:r_] = np.linspace(1, 0, r_)
        STEMS[k_][a_:b_] *= g_[:, None]
wet = np.stack([fftconvolve(STEMS['ui'][:, c], K.ROOM[:, c])[:N] for c in range(2)], axis=1)
STEMS['ui'] += wet * 10 ** (-21 / 20)
for k in STEMS:
    sf.write(f'{ROOT}/v10_stem_{k}.wav', STEMS[k].astype(np.float32), SR, subtype='FLOAT')
CUES.sort()
with open(f'{ROOT}/v10_cues_master.json', 'w') as fh:
    json.dump(CUES, fh)
print(len(CUES), 'cues', f'{len(CUES) / (N / SR):.2f}/s', dict(Counter(c[1] for c in CUES)))
PICK.save(); print('variety:', PICK.report())
fam = Counter(re.sub(r'\s*[\d(#].*', '', c[2]).strip() for c in CUES)
print(len(fam), 'different sound types; most used:', fam.most_common(14))
print('your sounds used:', sum(v for k_, v in fam.items() if 'your' in k_ or k_.startswith(('whoosh: u_', 'swell: u_'))))
