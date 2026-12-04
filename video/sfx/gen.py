"""SFX pass for the GTA-6-on-mobile edit (no music).
Palette: hard UI pops (real lip pop + tonal body on a pentatonic ladder), key-top ticks for small parts and words,
table-knock card landings, real-recording whooshes rotated by type on every scene change, soft subs on cuts,
mechanical keys for typing, and a low thock under the hero word on the talking-head shots.
Cue times come from the rendered picture (frame-diff onsets, sfx/events.json) and from the storyboard code
(scene starts, typing runs, face keywords)."""
import json, re, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
from earshot import sounds

SR = 48000
FPS = 30
rng = np.random.default_rng(7)
ROOT = 'sfx'
S = json.load(open(f'{ROOT}/scenes.json'))
EV = json.load(open(f'{ROOT}/events.json'))
TY = json.load(open(f'{ROOT}/typing.json'))
voice, vsr = sf.read('public/audio.wav')
assert vsr == SR
N = len(voice)

# ---------------- helpers ----------------
def mono(y):
    y = np.asarray(y, dtype=np.float64)
    return y.mean(axis=1) if y.ndim > 1 else y

def take(design, seed, maxdur=None):
    y, m = sounds.render(design, seed=seed)
    sr = m.get('sr', SR)
    y = mono(y)
    if sr != SR:
        y = resample_poly(y, SR, sr)
    if maxdur:
        n = int(maxdur * SR)
        if len(y) > n:
            y = y[:n].copy()
            f = min(len(y), int(0.03 * SR))
            y[-f:] *= np.linspace(1, 0, f)
    return y / (np.abs(y).max() + 1e-9)

def filt(y, kind, fc, order=4):
    sos = butter(order, fc, btype=kind, fs=SR, output='sos')
    return sosfilt(sos, y)

def pitch(y, semis):
    if abs(semis) < 0.01:
        return y
    r = 2 ** (semis / 12)
    up, down = int(round(1000 / r)), 1000
    return resample_poly(y, up, down)

def peak_at(y):
    e = np.abs(y)
    return int(np.argmax(e))

def attack_at(y):
    e = np.abs(y)
    return int(np.argmax(e > 0.25 * e.max()))

def norm(y):
    return y / (np.abs(y).max() + 1e-9)

# ---------------- sound bank ----------------
print('rendering bank...', flush=True)
BANK = {}
def bank(name, design, n=6, maxdur=None, post=None):
    BANK[name] = []
    for s in range(1, n + 1):
        y = take(design, s, maxdur)
        if post:
            y = norm(post(y))
        BANK[name].append(y)

bank('lip', 'pop/mouth', 6, 0.12)
bank('keytop', 'tick/key', 2)
bank('cursor', 'click/cursor', 1)
bank('trackpad', 'click/trackpad', 2, 0.12)
bank('knock', 'knock/table', 5, 0.25)
bank('thumpsoft', 'thump/soft', 6)
bank('door', 'thump/door', 2)
bank('book', 'thump/book', 1)
bank('mech', 'keyboard/mechanical', 6, 0.16)
bank('laptop', 'keyboard/laptop', 6, 0.14)
bank('space', 'keyboard/space', 2, 0.22)
bank('suck', 'impact/suck', 2, 0.75)
# transition whooshes: each type its own family (real recordings), trimmed and shaped
W_TYPES = {
    'airy': ('whoosh/airy', 0.44, None),
    'sweep': ('whoosh/sweep', 0.42, None),
    'cloth': ('whoosh/cloth', 0.39, None),
    'hand': ('swipe/hand', 0.48, None),
    'soft': ('whoosh/soft', 0.38, None),
    'blade': ('whoosh/blade', 0.40, None),
    'stick': ('whoosh/stick', 0.32, None),
    'swish': ('swish/fast', 0.48, None),
    'plank': ('whoosh/plank', 0.35, None),
}
for k, (d, md, _) in W_TYPES.items():
    bank('w_' + k, d, 3, md, post=lambda y: filt(y, 'highpass', 140, 2))
bank('body', 'pro_whoosh_big/swell', 3, 0.73, post=lambda y: filt(y, 'lowpass', 900, 2))

# ---- Mixkit (free licence, mixkit.co) takes, kept out of git; trimmed around their onset / peak ----
MK = 'sfx/mixkit'
def mk(i, mode='onset', pre=0.005, post=0.25):
    y, sr = sf.read(f'{MK}/{i}.wav')
    y = mono(y)
    if sr != SR:
        y = resample_poly(y, SR // 300, sr // 300) if sr % 300 == 0 else resample_poly(y, 160, 147)
    e = np.abs(y)
    ref = int(np.argmax(e > 0.1 * e.max())) if mode == 'onset' else int(np.argmax(e))
    a = max(0, ref - int(pre * SR))
    y = y[a: ref + int(post * SR)].copy()
    fi = min(int(0.002 * SR), len(y) // 4)
    y[:fi] *= np.linspace(0, 1, fi)
    fo = min(int(0.04 * SR), len(y) // 3)
    y[-fo:] *= np.linspace(1, 0, fo)
    return norm(y)
BANK['mk_pop'] = [mk(3005, post=0.08), mk(2925, post=0.06), mk(2364, post=0.07)]
BANK['mk_tick'] = [mk(2585, post=0.04), mk(2568, post=0.05), mk(1119, post=0.05)]
BANK['mk_dev'] = [mk(269, post=0.12)]
BANK['mk_key'] = [mk(3124, post=0.06)]
for name, i, pre, post in [('mk_quick', 168, 0.18, 0.2), ('mk_wind', 3115, 0.06, 0.25), ('mk_sweep', 1467, 0.08, 0.28),
                           ('mk_air', 174, 0.2, 0.15), ('mk_cine', 1491, 0.09, 0.18)]:
    base = filt(mk(i, 'peak', pre, post), 'highpass', 140, 2)
    BANK['w_' + name] = [norm(pitch(base, d)) for d in (-0.6, 0.0, 0.6)]
BANK['mk_big'] = [norm(filt(mk(2908, 'peak', 0.45, 0.45), 'highpass', 90, 2))]

def hard_pop(freq, seed):
    """3 ms click + tonal body that drops into pitch + real lip pop, lightly saturated."""
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    click = filt(r.standard_normal(int(0.004 * SR)), 'highpass', 2500, 2) * np.linspace(1, 0, int(0.004 * SR)) ** 2
    f = freq * (1 + 0.6 * np.exp(-t / 0.006))
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = (np.sin(ph) + 0.25 * np.sin(2 * ph)) * np.exp(-t / 0.0075)
    body[: int(0.0015 * SR)] *= np.linspace(0, 1, int(0.0015 * SR))
    y = 0.55 * body
    y[: len(click)] += 0.7 * click
    semis = float(np.clip(12 * np.log2(freq / 523.25), -5, 10)) * 0.5
    mp = pitch(BANK['mk_pop'][seed % 3], semis)
    mp = mp[attack_at(mp):].copy()
    tt = np.arange(len(mp)) / SR
    mp *= np.where(tt < 0.008, 1.0, np.exp(-(tt - 0.008) / 0.009))  # keep the pop's snap, cut its ring: hard UI
    out = np.zeros(max(n, len(mp)))
    out[:n] += 0.6 * y
    out[: len(mp)] += 0.8 * mp
    out = np.tanh(2.0 * out) / np.tanh(2.0)
    return norm(out)

def card_land(seed):
    """card / panel landing: table knock + soft thump + a low pop."""
    k = BANK['knock'][seed % 5]
    k = k[attack_at(k):]
    th = BANK['thumpsoft'][seed % 6]
    th = th[attack_at(th):]
    p = hard_pop(392.0 * 2 ** (rng.uniform(-0.3, 0.3) / 12), seed + 50)
    n = max(len(k), len(th), len(p))
    y = np.zeros(n)
    y[: len(k)] += 0.8 * k
    y[: len(th)] += 0.6 * th
    y[: len(p)] += 0.5 * p
    d = BANK['mk_dev'][0]
    d = d[attack_at(d):]
    y2 = np.zeros(max(len(y), len(d)))
    y2[: len(y)] += y
    y2[: len(d)] += 0.45 * d
    return norm(np.tanh(1.5 * y2))

def tick(seed):
    pool = BANK['keytop'] + BANK['mk_tick']
    k = pool[seed % len(pool)]
    k = k[attack_at(k):]
    n = int(0.03 * SR)
    t = np.arange(n) / SR
    ping = np.sin(2 * np.pi * 2400 * t) * np.exp(-t / 0.0045)
    y = np.zeros(max(n, len(k)))
    y[: len(k)] += k
    y[:n] += 0.35 * ping
    return norm(y)

def sub_hit(seed, heavy=False):
    n = int((0.42 if heavy else 0.3) * SR)
    t = np.arange(n) / SR
    f = 48 + 52 * np.exp(-t / 0.05)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t / (0.16 if heavy else 0.11))
    s[: int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
    s = np.tanh(1.8 * s)
    d = BANK['door'][seed % 2]
    d = d[attack_at(d):]
    y = np.zeros(max(n, len(d)))
    y[:n] += s
    y[: len(d)] += (0.55 if heavy else 0.4) * filt(d, 'lowpass', 600, 2)
    return norm(y)

# ---- Apple-style UI kit (v3): clean, short, tonal; no distortion, almost no noise ----
def _tone(n, parts):
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f0, amp, tau, blip in parts:
        f = f0 * (1 - blip * np.exp(-t / 0.004))      # small upward pitch blip = the "pop"
        y += amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / tau)
    a = int(0.0008 * SR)
    y[:a] *= np.linspace(0, 1, a)
    return y

def apple_pop(freq, seed):
    """round tonal bubble pop (macOS 'Pop'-like) + a glass partial + a 1 ms tick; a touch of a real pop for texture"""
    n = int(0.11 * SR)
    y = _tone(n, [(freq, 1.0, 0.014, 0.28), (freq * 2, 0.22, 0.007, 0.28), (freq * 2.76, 0.12, 0.004, 0.0)])
    r = np.random.default_rng(seed)
    k = int(0.0012 * SR)
    y[:k] += 0.22 * filt(r.standard_normal(k), 'highpass', 6000, 2) * np.linspace(1, 0, k)
    mp = BANK['mk_pop'][1][attack_at(BANK['mk_pop'][1]):].copy()     # Mixkit dry pop, tightened
    tt = np.arange(len(mp)) / SR
    mp *= np.where(tt < 0.005, 1.0, np.exp(-(tt - 0.005) / 0.006))
    mp = filt(pitch(mp, 12 * np.log2(freq / 880) * 0.5), 'highpass', 400, 2)
    m = min(n, len(mp))
    y[:m] += 0.18 * mp[:m]
    return norm(y)

def apple_tick(seed):
    """iOS-keyboard-like tick: 4.2 kHz blip + tiny click"""
    n = int(0.03 * SR)
    y = _tone(n, [(4200 * 2 ** (((seed % 5) - 2) * 0.03), 1.0, 0.0028, 0.0), (2100, 0.35, 0.004, 0.0)])
    r = np.random.default_rng(seed)
    k = int(0.001 * SR)
    y[:k] += 0.3 * filt(r.standard_normal(k), 'highpass', 5000, 2)
    return norm(y)

def apple_tock(seed):
    """card / panel landing: soft wooden tock (marimba-like) with a gentle low thump under it"""
    n = int(0.16 * SR)
    f0 = 330 * 2 ** (rng.uniform(-0.3, 0.3) / 12)
    y = _tone(n, [(f0, 1.0, 0.045, 0.12), (f0 * 4.0, 0.25, 0.012, 0.0), (f0 * 9.2, 0.08, 0.004, 0.0)])
    th = BANK['thumpsoft'][seed % 6]
    th = filt(th[attack_at(th):], 'lowpass', 500, 2)
    m = min(n, len(th))
    y[:m] += 0.3 * th[:m]
    return norm(y)

def thock(seed):
    """low door-knock under a hero word (talking-head shots)"""
    k = BANK['knock'][seed % 5]
    k = pitch(k[attack_at(k):], -5)
    b = BANK['book'][0]
    b = b[attack_at(b):]
    y = np.zeros(max(len(k), len(b)))
    y[: len(k)] += k
    y[: len(b)] += 0.5 * b
    return norm(filt(y, 'lowpass', 2600, 2))

# ---------------- stems + placement ----------------
STEMS = {k: np.zeros((N, 2)) for k in ['whoosh', 'hits', 'ui', 'typing', 'face']}
CUES = []

def place(stem, y, t_attack_s, align, gain_db, pan=0.0, name=''):
    """align='attack' puts the sound's attack on t; align='peak' puts its loudest point on t."""
    off = attack_at(y) if align == 'attack' else peak_at(y)
    i0 = int(round(t_attack_s * SR)) - off
    g = 10 ** (gain_db / 20)
    gl = g * (1 - max(0.0, pan) * 0.7)
    gr = g * (1 - max(0.0, -pan) * 0.7)
    s0 = max(0, i0)
    s1 = min(N, i0 + len(y))
    if s1 <= s0:
        return
    seg = y[s0 - i0: s1 - i0]
    STEMS[stem][s0:s1, 0] += seg * gl
    STEMS[stem][s0:s1, 1] += seg * gr
    CUES.append((t_attack_s, stem, name, gain_db, pan))

fr = lambda f: f / FPS
PENTA = [0, 2, 4, 7, 9]  # major pentatonic steps
def ladder(idx, base=880.0):
    o, d = divmod(idx, 5)
    return base * 2 ** ((12 * o + PENTA[d]) / 12)

# 1) scene changes
bg_prev = None
w_order = ['mk_quick', 'airy', 'mk_wind', 'cloth', 'mk_sweep', 'soft', 'mk_cine', 'sweep']  # airy, smooth ones only (Apple-ad feel)
wi = 0
last_w = None
for k, sc in enumerate(S):
    if k == 0:
        continue
    st = sc['start']
    prev = S[k - 1]
    big = sc['type'] in ('ChapterTitle', 'Steps', 'Chapters', 'EndCard') or (sc['bg'] is not None and sc['bg'] != bg_prev)
    if sc['bg']:
        bg_prev = sc['bg']
    if sc['type'] == 'Face':
        # cut back to the talking head: only a quiet air swish that ends on the cut
        place('whoosh', BANK['w_soft'][k % 3], fr(st), 'peak', -27, 0, 'to-face swish')
        continue
    if prev['type'] == 'Face':
        # talking head -> full-screen graphic: thump + whoosh
        place('hits', sub_hit(k, heavy=True), fr(st + 1), 'attack', -16, 0, 'from-face sub')
        w = 'airy' if last_w != 'airy' else 'sweep'
        place('whoosh', BANK['w_' + w][k % 3], fr(st + 2), 'peak', -17, 0, f'whoosh {w}')
        last_w = w
        continue
    # regular zoom / rise / push transition: whoosh type rotates so neighbours never repeat
    enter = sc['enter'] or 'zoom'
    if enter == 'push':
        w = 'hand' if last_w != 'hand' else 'airy'
    elif enter == 'rise':
        w = 'mk_quick' if last_w != 'mk_quick' else 'mk_wind'
    else:
        w = w_order[wi % len(w_order)]
        wi += 1
        if w == last_w:
            w = w_order[wi % len(w_order)]
            wi += 1
    last_w = w
    pan = {'push': -0.25, 'rise': 0.0}.get(enter, 0.0)
    place('whoosh', BANK['w_' + w][k % 3], fr(st + 4), 'peak', -22, pan, f'whoosh {w} ({enter})')
    if big:
        place('hits', BANK['suck'][k % 2], fr(st), 'peak', -24, 0, 'suck-in')
        place('whoosh', BANK['mk_big'][0], fr(st + 3), 'peak', -24, 0, 'big transition whoosh')
        place('hits', sub_hit(k, heavy=True), fr(st + 2), 'attack', -17, 0, 'big sub')
    else:
        pass  # regular cuts: the whoosh alone, no sub

# 2) UI element onsets from the picture
TYPING_SPANS = []
for t in TY:
    n = len(t['text'])
    TYPING_SPANS.append((t['from'], t['from'] + n * t['cps'] / 1.6 + 2))
def in_typing(f):
    return any(a - 2 <= f <= b + 2 for a, b in TYPING_SPANS)

ev = sorted(EV, key=lambda e: e['f'])
merged = []
for e in ev:
    if merged and e['f'] - merged[-1]['f'] <= 3 and e['scene'] == merged[-1]['scene']:
        m = merged[-1]
        if e['mass'] > m['mass']:
            e2 = dict(e); e2['f'] = m['f']; e2['n'] = max(e['n'], m['n']); merged[-1] = e2
        continue
    merged.append(e)
# v4 curation: only real element entrances get a sound (cards, chips, highlight boxes, icons);
# word fades, glint sweeps and dims stay silent. Meaningful moments get their own identity sound.
IDC = [c for c in json.load(open(f'{ROOT}/identity.json')) if S[c['k']]['start'] - 2 <= c['f'] <= S[c['k']]['end']]
def near_identity(f):
    return any(abs(f - c['f']) <= 8 for c in IDC)
scene_idx = {}
last_ui = -99
kept = []
for e in merged:
    f = e['f']
    if not ((e['n'] >= 3 and e['pk'] >= 8) or e['pk'] >= 12):
        continue
    if in_typing(f) or near_identity(f):
        continue
    if S[e['scene']]['type'] == 'PhoneLag':
        continue  # the stutter is the picture lagging, not UI: only its chips get sounds (identity cues)
    if f - last_ui < 8:
        continue  # one sound per gesture: no machine-gun pops
    last_ui = f
    kept.append(e)
# per-scene cap: about one UI sound every two seconds, the strongest entrances win
from collections import defaultdict
by = defaultdict(list)
for e in kept:
    by[e['scene']].append(e)
kept = []
for k, L in by.items():
    cap = max(1, round((S[k]['end'] - S[k]['start']) / FPS * 0.5))
    kept += sorted(sorted(L, key=lambda e: -e['mass'])[:cap], key=lambda e: e['f'])
kept.sort(key=lambda e: e['f'])
for e in kept:
    f = e['f']
    k = e['scene']
    i = scene_idx.get(k, 0)
    scene_idx[k] = i + 1
    pan = float(np.clip((e['x'] - 0.5) * 1.1, -0.55, 0.55))
    jit = rng.uniform(-0.5, 0.5)
    if e['n'] >= 8 or e['mass'] > 60:
        place('ui', apple_tock(int(f)), fr(f + 1), 'attack', -11 + jit, pan, 'tock (card land)')
    else:
        fq = ladder(i % 7) * 2 ** (rng.uniform(-0.2, 0.2) / 12)
        place('ui', apple_pop(fq, int(f)), fr(f + 1), 'attack', -15.5 + jit, pan, f'pop {fq:.0f}Hz')

def chime(notes, gap=0.07, tau=0.12):
    n = int((gap * (len(notes) - 1) + 0.45) * SR)
    y = np.zeros(n)
    for j, fq in enumerate(notes):
        t0 = int(j * gap * SR)
        y[t0:] += _tone(n - t0, [(fq, 1.0, tau, 0.05), (fq * 2, 0.18, tau * 0.4, 0.0), (fq * 3.0, 0.06, tau * 0.2, 0.0)])
    return norm(y)
def soft_error():
    y = chime([440.0, 349.2], gap=0.09, tau=0.07)
    return norm(filt(y, 'lowpass', 2500, 2))
for c in IDC:
    f, kind, pan = c['f'], c['kind'], c.get('pan', 0)
    if kind == 'success':
        place('ui', chime([1318.5, 1760.0]), fr(f), 'attack', -16, pan, 'success chime')
    elif kind == 'error':
        place('ui', soft_error(), fr(f), 'attack', -15, pan, 'soft error')
    elif kind == 'strike':
        place('ui', BANK['w_mk_quick'][2][:int(0.25 * SR)], fr(f + 4), 'peak', -22, pan, 'strike line swish')
        place('ui', soft_error(), fr(f + 6), 'attack', -16, pan, 'soft error')
    elif kind == 'check':
        place('ui', apple_pop(ladder(c['step'] % 10), int(f)), fr(f), 'attack', -19, pan, f'chapter check {c["step"] + 1}')
    elif kind == 'roll':
        place('ui', pitch(apple_tick(int(f)), min(c['step'], 12) * 0.5), fr(f), 'attack', -22, pan, f'number roll {c["step"]}')
    elif kind == 'thud':
        place('ui', apple_tock(int(f)), fr(f), 'attack', -10, pan, 'big number lands')
        place('hits', sub_hit(int(f)), fr(f), 'attack', -20, pan, 'big number sub')
    elif kind == 'item':
        place('ui', apple_pop(ladder(c['step'] + 1), int(f)), fr(f), 'attack', -15.5, pan, f'list item {c["step"] + 1}')
    elif kind == 'item_bad':
        place('ui', apple_pop(440.0, int(f)), fr(f), 'attack', -15, pan, 'warning item (low pop)')
    elif kind == 'morph':
        place('ui', BANK['w_mk_sweep'][1], fr(f + 17), 'peak', -22, pan, 'cube -> curve morph swoosh')
        place('ui', apple_pop(ladder(4), int(f)), fr(f + 30), 'attack', -15, pan, 'curves settle')
    elif kind == 'count':
        place('ui', apple_tick(int(f)) if c['step'] % 2 else apple_pop(ladder(c['step']), int(f)), fr(f), 'attack', -19, pan, f'day {c["step"] + 1}')

# 3) typing runs (at most 10 keys a second; space bar has its own sound)
for t in TY:
    text = t['text']
    last = -99
    kk = 0
    for c, ch in enumerate(text):
        f = t['from'] + c * t['cps'] / 1.6
        if ch == ' ':
            place('typing', BANK['space'][kk % 2], fr(f), 'attack', -22, 0.1, 'space')
            last = f
            continue
        if f - last < 3:
            continue
        d = BANK['mech'][kk % 6] if kk % 3 == 1 else (BANK['laptop'][kk % 6] if kk % 3 == 2 else pitch(BANK['mk_key'][0], rng.uniform(-1, 1)))
        place('typing', d, fr(f), 'attack', -23 + rng.uniform(-1, 1), 0.1, 'key')
        last = f
        kk += 1

# 4) talking-head keywords: a low thock under the hero word, a tiny tick for the small line
src = open('src/FaceWords.tsx').read()
for m in re.finditer(r"\{t: (\d+), text: [\"'](.+?)[\"'], kind: '(\w+)'", src):
    f, text, kind = int(m.group(1)), m.group(2), m.group(3)
    if kind == 'sans':
        pass  # the small line stays silent; only the hero word gets a sound
    else:
        place('face', thock(f), fr(f + 2), 'attack', -14, 0.35, f'face thock "{text}"')

# ---------------- mix + master ----------------
GAIN = {'whoosh': 0.0, 'hits': 0.0, 'ui': 0.0, 'typing': 0.0, 'face': 0.0}
sfx = sum(STEMS[k] * 10 ** (GAIN[k] / 20) for k in STEMS)
import pyloudnorm as pl
meter = pl.Meter(SR)
lv = meter.integrated_loudness(voice)
ls = meter.integrated_loudness(sfx)
trim = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0  # fixed: family levels above are set by measured margin over the voice
sfx *= 10 ** (trim / 20)
print(f'voice {lv:.1f} LUFS, sfx stem {ls:.1f} -> {ls + trim:.1f} LUFS (trim {trim:+.1f} dB)')
mix = voice + sfx

def limiter(x, ceil_db=-3.0, look=0.003, rel=0.08):
    """4x-oversampled peak detection, look-ahead gain computer, smooth release."""
    ceil = 10 ** (ceil_db / 20)
    up = resample_poly(np.abs(x).max(axis=1), 4, 1)
    pk = up.reshape(-1, 4).max(axis=1)[: len(x)]
    if len(pk) < len(x):
        pk = np.pad(pk, (0, len(x) - len(pk)))
    need = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
    L = int(look * SR)
    from scipy.ndimage import minimum_filter1d
    g = minimum_filter1d(need, size=2 * L + 1)
    a = np.exp(-1 / (rel * SR))
    out = np.empty_like(g)
    cur = 1.0
    for i in range(len(g)):  # release smoothing (attack is instant thanks to the look-ahead window)
        cur = g[i] if g[i] < cur else a * cur + (1 - a) * g[i]
        out[i] = cur
    return x * out[:, None], out

lufs = meter.integrated_loudness(mix)
mix *= 10 ** ((-14.0 - lufs) / 20)
mix, g = limiter(mix)
gr = -20 * np.log10(g.min())
worst = np.argsort(g)[:1][0] / SR
print(f'limiter max {gr:.2f} dB at {worst:.2f}s; final {meter.integrated_loudness(mix):.2f} LUFS')
sf.write(f'{ROOT}/mix.wav', mix.astype(np.float32), SR, subtype='FLOAT')
for k in STEMS:
    sf.write(f'{ROOT}/stem_{k}.wav', (STEMS[k] * 10 ** (trim / 20) * 10 ** ((-14.0 - lufs) / 20)).astype(np.float32), SR, subtype='FLOAT')
CUES.sort()
with open(f'{ROOT}/cue_sheet.txt', 'w') as fh:
    fh.write('time      stem    level  pan   sound\n')
    for t, stem, name, gdb, pan in CUES:
        fh.write(f'{int(t // 60)}:{t % 60:06.3f}  {stem:7s} {gdb:+5.1f}  {pan:+.2f}  {name}\n')
from collections import Counter
print(len(CUES), 'cues', f'{len(CUES) / (N / SR):.2f}/s', Counter(c[1] for c in CUES))
