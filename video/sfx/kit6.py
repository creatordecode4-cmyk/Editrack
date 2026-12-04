"""Own-designed signature kit (v6). Nothing here is a bare oscillator: every sound is layered from takes of recorded
things (bubble wrap, fingertip, glass, wood, door thump, paper, air, reverse cymbal -- earshot's recording-learned
designs -- and Mixkit pops), then shaped: re-pitched to a pentatonic ladder, saturated, given a moving filter or a
small room. Import KIT builders from gen6.py; run this file alone to print each sound next to its recorded reference."""
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, resample_poly, fftconvolve, stft, istft
from earshot import sounds

SR = 48000
MK = 'sfx/mixkit'

def _f(y, kind, fc, order=2):
    return sosfilt(butter(order, fc, btype=kind, fs=SR, output='sos'), y, axis=0)
def _pitch(y, semis):
    if abs(semis) < 0.02:
        return y
    r = 2 ** (semis / 12)
    return resample_poly(y, int(round(1000 / r)), 1000, axis=0)
def _norm(y):
    return y / (np.abs(y).max() + 1e-12)
def _sat(y, drive):
    return np.tanh(drive * y) / np.tanh(drive)
def _st(y):
    return y if y.ndim == 2 else np.stack([y, y], axis=1)
def _onset(y, thr=0.2):
    e = np.abs(y if y.ndim == 1 else y.mean(axis=1))
    return int(np.argmax(e > thr * e.max()))
def _fade(y, fi=0.001, fo=0.02):
    y = y.copy()
    a, b = min(int(fi * SR), len(y) // 4), min(int(fo * SR), len(y) // 2)
    w1, w2 = np.linspace(0, 1, a), np.linspace(1, 0, b) ** 2
    if y.ndim == 2:
        w1, w2 = w1[:, None], w2[:, None]
    if a: y[:a] *= w1
    if b: y[-b:] *= w2
    return y

def es(design, seed, dur=None, pre=0.002):
    """a take of a recorded thing from earshot, mono, starting just before its attack"""
    y, m = sounds.render(design, seed=seed)
    y = np.asarray(y, dtype=np.float64)
    if y.ndim > 1:
        y = y.mean(axis=1)
    sr = m.get('sr', SR)
    if sr != SR:
        y = resample_poly(y, SR, sr)
    a = max(0, _onset(y) - int(pre * SR))
    y = y[a:]
    if dur:
        y = y[: int(dur * SR)]
    return _norm(_fade(y, 0.0005, min(0.03, len(y) / SR / 3)))

def mk_slices(i, tail=0.07):
    y, sr = sf.read(f'{MK}/{i}.wav', always_2d=True)
    y = resample_poly(y.mean(axis=1), 160, 147) if sr == 44100 else y.mean(axis=1)
    k = int(0.004 * SR)
    e = np.convolve(np.abs(y), np.ones(k) / k, 'same')
    idx = np.flatnonzero(e > e.max() * 10 ** (-22 / 20))
    out, a, p = [], idx[0], idx[0]
    segs = []
    for j in idx[1:]:
        if j - p > 0.06 * SR:
            segs.append((a, p)); a = j
        p = j
    segs.append((a, p))
    for a, b in segs:
        seg = y[max(0, a - 96): b + int(tail * SR)]
        if np.abs(seg).max() > 0.4 * np.abs(y).max() and len(seg) > 400:
            out.append(_norm(_fade(seg, 0.0005, 0.02)))
    return out

def dom_freq(y, lo=300, hi=6000):
    S = np.abs(np.fft.rfft(y * np.hanning(len(y)), 1 << 15))
    f = np.fft.rfftfreq(1 << 15, 1 / SR)
    m = (f > lo) & (f < hi)
    return float(f[m][np.argmax(S[m])])

def _mixin(base, layer, gain, at=0):
    n = max(len(base), at + len(layer))
    out = np.zeros(n)
    out[: len(base)] += base
    out[at: at + len(layer)] += gain * layer
    return out

# small bright room, used as a light send so the kit sits in one space
_r = np.random.default_rng(3)
def _room(rt=0.28, pre=0.006):
    n = int((rt * 1.6) * SR)
    t = np.arange(n) / SR
    ir = _r.standard_normal((n, 2)) * np.exp(-6.9 * t / rt)[:, None]
    ir = _f(_f(ir, 'highpass', 450), 'lowpass', 6500)
    ir = np.concatenate([np.zeros((int(pre * SR), 2)), ir])
    return ir / np.sqrt((ir ** 2).sum(axis=0)).mean()
ROOM = _room()
HALL = _room(0.9, 0.012)
def verb(y, wet_db, ir=None):
    ir = ROOM if ir is None else ir
    y = _st(y)
    w = np.stack([fftconvolve(y[:, c], ir[:, c]) for c in range(2)], axis=1) * 10 ** (wet_db / 20)
    out = np.zeros_like(w)
    out[: len(y)] += y
    return _fade(out + w, 0, 0.05)

WEIGHT = 0.16
CYM = 0.2
HIT_MIX = (0.32, 0.7, 0.9, 0.4)
GLASS = 0.5
LAND_MIX = (0.5, 1.0, 0.9)
PENTA = [0, 2, 4, 7, 9]
def ladder(i, base=880.0):
    o, d = divmod(i, 5)
    return base * 2 ** ((12 * o + PENTA[d]) / 12)

_POPS = None
def _pops():
    global _POPS
    if _POPS is None:
        L = mk_slices(2359)
        _POPS = sorted([(dom_freq(p[: int(0.03 * SR)]), p) for p in L if _onset(p, 0.5) < 0.008 * SR], key=lambda x: x[0])
        _POPS = [x for x in _POPS if x[0] < 2500]
    return _POPS

def pop(note_hz, seed=0):
    """signature pop: recorded pop re-pitched to a ladder note + bubble-wrap crack on top + fingertip weight under it"""
    P = _pops()
    f0, src = P[seed % len(P)]
    semis = 12 * np.log2(note_hz / f0)
    while semis > 6: semis -= 12
    while semis < -6: semis += 12
    body = _pitch(src, semis)
    crack = _f(es('bubblewrap/pop', 1 + seed % 5, 0.012), 'highpass', 2200)
    weight = _f(_f(es('tap/fingertip', 1 + seed % 5, 0.04), 'highpass', 180, 4), 'lowpass', 700)
    y = _mixin(body, crack, 0.30)
    y = _mixin(y, _norm(weight), WEIGHT)
    return _st(_norm(_fade(_sat(_norm(y), 1.4), 0.0003, 0.02)))

def land(seed=0):
    """card / panel landing: knuckle-on-wood body, soft low thump, paper flick on top, a 50 ms air puff leading in"""
    r = np.random.default_rng(100 + seed)
    body = es('land/wood', 1 + seed % 4, 0.12)
    body = _norm(_f(body, 'highpass', 220))
    thump = _norm(_f(_f(es('thump/appear', 1 + seed % 4, 0.16), 'highpass', 110, 4), 'lowpass', 500))
    flick = _norm(_f(es('flick/paper', 1 + seed % 4, 0.05), 'highpass', 1800))
    hit = _mixin(_mixin(LAND_MIX[0] * thump, body, LAND_MIX[1]), flick, LAND_MIX[2])
    n = int(0.055 * SR)
    puff = _f(_f(r.standard_normal(n), 'highpass', 900), 'lowpass', 5000) * np.linspace(0, 1, n) ** 2.5
    y = np.concatenate([0.10 * _norm(puff), _sat(_norm(hit), 1.3)])
    return _st(_norm(_fade(y, 0.002, 0.03)))

def tick(step=0, seed=0):
    """tick for runs (days, number rolls, nodes): a small switch, a few cents higher each step"""
    y = _f(_f(es('switch/small', 1 + seed % 5, 0.03), 'highpass', 700), 'lowpass', 9000)
    y *= np.exp(-np.arange(len(y)) / (0.007 * SR))
    return _st(_norm(_pitch(y, min(step, 14) * 0.35)))

def sparkle(seed=0):
    """success: two glasses touched, the second a third higher, in a small hall"""
    a = _pitch(_f(es('glass/cheers', 1 + seed % 3, 0.5), 'highpass', 300), -7)
    b = _pitch(_f(es('bottle/clink', 1 + seed % 3, 0.5), 'highpass', 300), -3)
    g = _f(_norm(_mixin(a, b, 0.8, int(0.085 * SR))), 'lowpass', 7000)
    w, sr = sf.read(f'{MK}/2356.wav', always_2d=True)
    w = resample_poly(w.mean(axis=1), 160, 147)[int(0.03 * SR): int(0.3 * SR)]
    y = _mixin(_norm(_fade(w, 0.001, 0.05)), g, GLASS)
    return _norm(verb(_norm(y), -14, HALL))

def _pink(n, r):
    X = np.fft.rfft(r.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    X /= np.sqrt(np.maximum(f, 20))
    return _norm(np.fft.irfft(X, n))

def whoosh(kind='zoom', dur=0.6, seed=0):
    """air whoosh built for the move it sits under: zoom = opens up and closes, rise = climbs and thins out,
    push = travels across the screen (pan follows it). Noise through a moving band + a recorded air swell for texture."""
    r = np.random.default_rng(200 + seed)
    n = int(dur * SR)
    apex = {'zoom': 0.52, 'rise': 0.62, 'push': 0.5, 'soft': 0.5, 'low': 0.5, 'flutter': 0.45}[kind]
    t = np.arange(n) / n
    env = np.where(t < apex, np.sin(0.5 * np.pi * np.clip(t / apex, 0, 1)) ** 2.2, np.clip(np.cos(0.5 * np.pi * np.clip((t - apex) / (1 - apex), 0, 1)), 0, 1) ** 2.6)
    path = {'zoom': (420, 2700, 800), 'rise': (500, 3200, 5200), 'push': (600, 2000, 650), 'soft': (300, 1300, 500), 'low': (170, 750, 260), 'flutter': (700, 2600, 1300)}[kind]
    out = []
    for c in range(2):
        x = _pink(n + 2048, r)
        f, tt, Z = stft(x, SR, nperseg=1024, noverlap=768)
        u = np.clip(tt * SR / n, 0, 1)
        fc = np.where(u < apex, path[0] * (path[1] / path[0]) ** (u / apex), path[1] * (path[2] / path[1]) ** ((u - apex) / (1 - apex)))
        width = 0.75 + 0.5 * np.interp(u, [0, apex, 1], [0, 1, 0.3])   # octaves; the band opens at the apex
        G = np.exp(-0.5 * (np.log2(np.maximum(f[:, None], 20) / fc[None, :]) / width[None, :]) ** 2)
        _, y = istft(Z * G, SR, nperseg=1024, noverlap=768)
        out.append(y[:n] * env)
    L, R = out
    mid = 0.5 * (L + R)
    y = np.stack([0.35 * mid + 0.85 * L, 0.35 * mid + 0.85 * R], axis=1)
    air = es('swell/air', 1 + seed % 3)
    air = _f(air, 'highpass', 500)
    pa = int(np.argmax(np.convolve(np.abs(air), np.ones(480) / 480, 'same')))
    at = int(apex * n) - pa
    a0 = max(0, -at)
    seg = air[a0: a0 + n - max(0, at)]
    y[max(0, at): max(0, at) + len(seg)] += 0.35 * _norm(seg)[:, None] * env[max(0, at): max(0, at) + len(seg), None]
    if kind == 'push':
        p = np.linspace(-0.6, 0.6, n) * (1 if seed % 2 == 0 else -1)
        y[:, 0] *= 1 - np.maximum(0, p) * 0.75
        y[:, 1] *= 1 - np.maximum(0, -p) * 0.75
    if kind == 'flutter':   # cards / pages: the air beats like something flapping
        y *= (0.55 + 0.45 * np.sin(2 * np.pi * 24 * np.arange(n) / SR + 1.0))[:, None]
    return _norm(_fade(_f(y, 'highpass', 110 if kind == 'low' else 160), 0.01, 0.06))

def impact(seed=0):
    """chapter hit: door thump + slam recorded layers over a saturated falling sub, never a bare sine"""
    n = int(0.8 * SR)
    t = np.arange(n) / SR
    f = 52 + 58 * np.exp(-t / 0.05)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.2)
    sub = _sat(sub, 2.2)
    door = _f(es('thump/door', 1 + seed % 2, 0.45), 'lowpass', 450)
    slam = _f(_f(es('impact/slam', 1 + seed % 3, 0.25), 'highpass', 140), 'lowpass', 2600)
    knock = es('land/wood', 2, 0.03)
    door = _norm(_f(door, 'highpass', 70))
    y = _mixin(_mixin(_mixin(HIT_MIX[0] * sub, door, HIT_MIX[1]), _norm(slam), HIT_MIX[2]), knock, HIT_MIX[3])
    return _norm(verb(_fade(_norm(y), 0.0005, 0.25), -17))

def swell(dur=1.0, seed=0):
    """reverse cymbal + air rising into a chapter change; ends on the cut"""
    c = es('cymbal/reverse', 1 + seed % 3)
    e = np.convolve(np.abs(c), np.ones(960) / 960, 'same')
    p = int(np.argmax(e))
    seg = c[max(0, p - int(dur * SR)): p + int(0.01 * SR)]
    seg = _norm(_f(_f(seg, 'highpass', 350), 'lowpass', 9000))
    tail = verb(_f(impact(seed), 'highpass', 90), 2, HALL)
    tail = tail[int(0.03 * SR): int(0.03 * SR) + int(dur * SR)][::-1]
    tail = _norm(tail)
    n = len(tail)
    y = tail.copy()
    k = min(n, len(seg))
    y[n - k:] += CYM * seg[-k:, None]
    r = np.linspace(0, 1, n) ** 1.6
    return _norm(_fade(y * r[:, None], 0.05, 0.008))

if __name__ == '__main__':
    import pyloudnorm as pl
    def stats(y):
        m = y.mean(axis=1) if y.ndim == 2 else y
        S = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
        f = np.fft.rfftfreq(len(m), 1 / SR)
        cent = (S * f).sum() / S.sum()
        flat = np.exp(np.mean(np.log(S[(f > 100) & (f < 12000)] + 1e-20))) / np.mean(S[(f > 100) & (f < 12000)])
        k = int(0.003 * SR)
        e = np.convolve(np.abs(m), np.ones(k) / k, 'same')
        p = int(np.argmax(e))
        below = np.flatnonzero(e[p:] < e[p] * 0.1)
        dec = (below[0] if len(below) else len(e) - p) / SR * 1000
        att = (p - _onset(m, 0.1)) / SR * 1000
        band = lambda a, b: 100 * S[(f >= a) & (f < b)].sum() / S.sum()
        wid = 0 if y.ndim == 1 else np.sqrt(((y[:, 0] - y[:, 1]) ** 2).mean()) / (np.sqrt(((y[:, 0] + y[:, 1]) ** 2).mean()) + 1e-12)
        return f'len {len(m) / SR * 1000:5.0f} ms  attack {att:5.1f}  decay-20dB {dec:5.0f} ms  centroid {cent:5.0f} Hz  flat {flat:.3f}  sub/low/mid/high {band(0, 120):3.0f}/{band(120, 600):3.0f}/{band(600, 4000):3.0f}/{band(4000, 24000):3.0f}%  width {wid:.2f}'
    def ref(i, a=None, b=None):
        y, sr = sf.read(f'{MK}/{i}.wav', always_2d=True)
        y = resample_poly(y, 160, 147, axis=0) if sr == 44100 else y
        return y[int((a or 0) * SR): int(b * SR) if b else None]
    print('POP   mine  A5 ', stats(pop(880, 0)))
    print('POP   mine  E6 ', stats(pop(ladder(3), 3)))
    for j, (f0, p) in enumerate(_pops()[::2]):
        print(f'POP   rec {f0:5.0f} ', stats(p))
    print('LAND  mine     ', stats(land(0)))
    print('LAND  rec 3005 ', stats(ref(3005, 0.02, 0.18)))
    print('TICK  mine     ', stats(tick(0, 0)))
    print('TICK  rec 2585 ', stats(ref(2585, 0, 0.07)))
    print('GOOD  mine     ', stats(sparkle(0)))
    print('GOOD  rec 2356 ', stats(ref(2356, 0.03, 0.3)))
    for k in ('zoom', 'rise', 'push', 'soft'):
        print(f'WHSH  mine {k:5s}', stats(whoosh(k, 0.62, 1)))
    for i in (168, 3115, 2632, 3114):
        print(f'WHSH  rec {i:5d}', stats(ref(i)))
    print('HIT   mine     ', stats(impact(0)))
    print('HIT   rec 948  ', stats(ref(948, 0.01, 1.0)))
    print('HIT   rec 2112 ', stats(ref(2112, 0.2, 0.6)))
    print('SWELL mine     ', stats(swell(1.0, 0)))
    print('SWELL rec 2902 ', stats(ref(2902, 0.26, 1.32)))
