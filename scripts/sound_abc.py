"""Sound for output frames 0-374 -> renders/abc.wav (44.1 kHz stereo). Original sound of the ad under part B, everything else is synthesised here.
Levels leave room for a female voice: nothing continuous in part C except quiet room tone, long sounds are dipped at 1-4 kHz."""
import subprocess, os, sys, numpy as np; sys.path.insert(0, os.path.dirname(__file__))
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.io import wavfile
import notify as cd
SR = 44100; T = lambda f: int(round(f/30*SR)); END = 375; N = T(END); rng = np.random.default_rng(3); mix = np.zeros((N, 2)); db = lambda v: 10**(v/20); L = lambda l: T(225 + l)     # L: local frame of part C
src = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", "assets/ad.mp4", "-t", "3.9", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float)
def band(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x, axis=0)
def add(x, t, lv, pan=0., room=0.):
    """x scaled so that its peak sits at lv dBFS"""
    if x.ndim == 1: p = np.broadcast_to(pan, x.shape); x = np.c_[x*np.sqrt(1 - p), x*np.sqrt(1 + p)]
    x = x/np.abs(x).max()*db(lv)
    if room: k = int(.22*SR); ir = rng.standard_normal((k, 2))*np.exp(-np.arange(k)/SR/.05)[:, None]; ir /= np.sqrt((ir**2).sum(0)); n = len(x) + k; w = np.fft.irfft(np.fft.rfft(x, n, axis=0)*np.fft.rfft(ir, n, axis=0), n, axis=0); x = np.r_[x, np.zeros((k, 2))] + room*w
    e = min(N, t + len(x)); mix[t:e] += x[:e-t]
noise = lambda d, c=1: rng.standard_normal((int(d*SR), c)).squeeze(); tt = lambda d: np.arange(int(d*SR))/SR
def grit(n, rate, sharp=3.): g = sosfiltfilt(butter(2, rate, fs=SR, output="sos"), rng.standard_normal(n)); return np.abs(g/g.std())**sharp                                          # uneven strength, like fibres giving way
def voice(x, cut=.55): return x - cut*sosfiltfilt(butter(1, [1000, 4000], "band", fs=SR, output="sos"), x, axis=0)
# ---- room tone: noise with the spectrum of the quietest moments of the ad
n = 4096; w = np.hanning(n); P = np.array([np.abs(np.fft.rfft(src[i:i+n].mean(1)*w)) for i in range(0, T(105) - n, n//2)]); sp = np.percentile(P, 15, 0); sp = np.convolve(np.pad(sp, 8, "edge"), np.ones(17)/17, "valid"); M = N + 2*n; room = np.zeros((M, 2))
for c in (0, 1):
    for i in range(0, M - n, n//2): room[i:i+n, c] += np.fft.irfft(sp*np.exp(2j*np.pi*rng.random(len(sp))), n)*np.sqrt(w)*.8
room = room[n:n+N]; g = np.ones(N); a, b = T(120), T(225); f1 = int(.12*SR); g[a:a+f1] = np.linspace(1, 0, f1); g[a+f1:b] = 0; g[b:b+f1] = np.linspace(0, 1, f1); g[:int(.1*SR)] *= np.linspace(0, 1, int(.1*SR)); g[-int(.03*SR):] *= np.linspace(1, 0, int(.03*SR)); mix += room*g[:, None]
# ---- part B: untouched original sound; at the freeze it dies away in 0.35 s
B = src[:b-a+int(.35*SR)].copy(); k = len(B) - (b-a); B[-k:] *= np.cos(np.linspace(0, np.pi, k))[:, None]*.5 + .5; mix[a:a+len(B)] += B
k = int(.8*SR); mix[a-k:a] += src[:k][::-1]*(np.linspace(0, 1, k)**2.2)[:, None]                          # its room sound swells in under the last message, so the cut has no step
# ---- part A: the phone buzzes on the wood, with a quiet soft note as the glass appears (no pop, no spring)
def buzz(d, f0):
    t = tt(d); x = sum(np.sin(2*np.pi*f0*h*t + h)*v for h, v in ((1, 1), (2, .55), (3, .42), (4, .2), (6, .12))); r = band(noise(d), 500, 2600); r = r/r.std()*(.5 + .5*np.sign(np.sin(np.pi*f0*t)))*.28; return (x*.5 + r)*np.minimum(1, np.minimum(t/.012, (d - t)/.04))*(.8 + .2*np.sin(2*np.pi*23*t))
def note(f0): t = tt(.5); return (np.sin(2*np.pi*f0*t) + .35*np.sin(2*np.pi*2.01*f0*t)*np.exp(-t/.05))*np.minimum(1, t/.018)*np.exp(-t/.11)
for k, m in enumerate(cd.MSG):
    big = k == 3; d = .36 if big else .24; add(buzz(d, 146 if big else 160), T(m["f"]), -13 if big else -17, -.15); add(note(392 if big else 587), T(m["f"] + 1), -20 if big else -24, .1, .25)
    if big: add(buzz(.2, 146), T(m["f"] + 13), -16, -.15)
# ---- part C
def whoosh(d, lo, hi, peak=.6, rise=1.6):
    """paper moving through air: noise whose colour climbs, with rustle on top"""
    u = np.linspace(0, 1, int(d*SR)); y = np.zeros(len(u)); nz = noise(d)
    for j, c in enumerate(np.linspace(.15, .9, 5)): f = lo*(hi/lo)**(j/4); y += band(nz, f*.6, f*1.6)*np.exp(-((u - c)/.25)**2)
    e = np.where(u < peak, (u/peak)**rise, ((1 - u)/(1 - peak))**1.4); rs = band(noise(d), 1500, 7000)*np.minimum(grit(len(u), 45, 2.), 6); return voice(y/np.abs(y).max() + .30*rs/np.abs(rs).max())*e
def slap(d=.16): t = tt(d); return band(noise(d), 250, 5000)*np.exp(-t/.018) + .5*band(noise(d), 120, 700)*np.exp(-t/.045)
def hit(f0, big=False):
    t = tt(.7 if big else .45); f = f0*(1 + 1.7*np.exp(-t/.022)); y = np.tanh(1.7*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/(.17 if big else .10))); c = band(rng.standard_normal(len(t)), 200, 2600)*np.exp(-t/.016); return (y + .45*c/np.abs(c).max())*np.minimum(1, t/.0015)
def rip(d):
    """tape pulled off the roll: fast crackle that gets higher, ends with a snap"""
    n = int(d*SR); u = np.linspace(0, 1, n); c = np.zeros(n); i = 0.
    while i < n: c[int(i)] = rng.uniform(.4, 1)*rng.choice([-1, 1]); i += SR/(260 + 520*u[int(i)])*rng.uniform(.6, 1.4)
    y = band(c, 700, 6500, 1); z = band(noise(d), 1800, 8000); y = np.tanh(1.1*y/y.std()); return (y + .25*z/z.std()*.4)*np.minimum(1, u/.06)*(.55 + .45*u)*np.minimum(1, (1 - u)/.03)
def pop(f0): t = tt(.14); f = f0*(1 + .9*(1 - np.exp(-t/.012))); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.026)*np.minimum(1, t/.003)
d = 9/30; add(whoosh(.36, 220, 3800, .7), L(1), -14, np.linspace(-.3, .3, int(.36*SR)), .2); add(slap(), L(8), -16, 0, .3)                                # the print spreads, the torn paper lands
for l, f0, lv, pan in ((12, 92, -10.5, -.4), (18, 82, -10.5, -.05), (24, 66, -8.5, .3)): add(hit(f0, l == 24), L(l), lv, pan, .25)                       # S, A, M touch down two frames after they appear
for l, p0, p1 in ((29, .6, -.5), (35, .6, .5), (41, .6, -.5)): add(whoosh(.24, 400, 4200, .45, 1.2), L(l), -22, np.linspace(p0, p1, int(.24*SR)))        # panels slide past
add(rip(.24), L(50), -15, np.linspace(-.7, .7, int(.24*SR)), .12); add(slap(.1), L(56) + int(.01*SR), -18, .4, .2)                                    # tape
for l, f0, pan in ((70, 360, -.4), (88, 400, .4), (106, 440, -.45)): add(pop(f0), L(l), -17, pan, .2)                                                     # caption boxes
add(whoosh(.36, 260, 4000, .5), L(139), -14.5, np.linspace(.5, -.4, int(.36*SR)), 0)                                                                    # everything peels away
fo = int(.02*SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
pk = np.abs(mix).max(); assert pk < .7, pk; wavfile.write("renders/abc.wav", SR, np.int16(mix*32767)); print("length s %.3f, peak %.1f dBFS at frame %.1f" % (N/SR, 20*np.log10(pk), np.abs(mix).max(1).argmax()/SR*30))
