"""Sound for output frames 0-332 -> renders/part1.wav (44.1 kHz stereo). Original sound under part B, everything else is synthesised here."""
import subprocess, numpy as np, sys, os; sys.path.insert(0, os.path.dirname(__file__))
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.io import wavfile
import cards as cd
SR = 44100; T = lambda f: int(round(f/30*SR)); N = T(333); rng = np.random.default_rng(3); mix = np.zeros((N, 2))
src = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", "assets/ad.mp4", "-t", "3.9", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float)
def add(x, t, g=1., pan=0.):
    x = np.atleast_2d(x.T).T; x = x if x.shape[1] == 2 else np.c_[x*np.sqrt((1-pan)/2), x*np.sqrt((1+pan)/2)]*np.sqrt(2)/1.; e = min(N, t + len(x)); mix[t:e] += g*x[:e-t]
def band(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x, axis=0)
def db(v): return 10**(v/20)
# room tone: noise with the spectrum of the quietest moments of the ad
n = 4096; w = np.hanning(n); P = np.array([np.abs(np.fft.rfft(src[i:i+n].mean(1)*w)) for i in range(0, T(105) - n, n//2)]); sp = np.percentile(P, 15, 0); sp = np.convolve(np.pad(sp, 8, "edge"), np.ones(17)/17, "valid"); L = N + 2*n; room = np.zeros((L, 2))
for c in (0, 1):
    for i in range(0, L - n, n//2): room[i:i+n, c] += np.fft.irfft(sp*np.exp(2j*np.pi*rng.random(len(sp))), n)*np.sqrt(w)*.8
room = room[n:n+N]; print("room tone dB", round(20*np.log10(room.std()), 1), "source dB", round(20*np.log10(src[:T(105)].std()), 1))
g = np.ones(N); a, b = T(120), T(225); f1 = int(.12*SR); g[a-f1:a] = np.linspace(1, 0, f1); g[a:b] = 0; g[b:b+f1] = np.linspace(0, 1, f1); g[:int(.1*SR)] *= np.linspace(0, 1, int(.1*SR)); mix += room*g[:, None]
# part B: untouched original sound; at the freeze it dies away in 0.35 s
B = src[:b-a+int(.35*SR)].copy(); k = len(B) - (b-a); B[-k:] *= (np.cos(np.linspace(0, np.pi, k))[:, None]*.5 + .5); B[:88] *= np.linspace(0, 1, 88)[:, None]; add(B, a)
def buzz(d, f0=158):
    t = np.arange(int(d*SR))/SR; x = sum(np.sin(2*np.pi*f0*h*t + h)*v for h, v in ((1, 1), (2, .55), (3, .42), (4, .2), (6, .12))); r = band(rng.standard_normal(len(t)), 500, 2600)*(.5 + .5*np.sign(np.sin(2*np.pi*f0/2*t)))*.8
    e = np.minimum(1, np.minimum(t/.012, (d - t)/.03)); return (x*.5 + r*.35)*e*(.8 + .2*np.sin(2*np.pi*23*t))
def pop(f0=420, f1=980, d=.11): t = np.arange(int(d*SR))/SR; f = f0 + (f1 - f0)*(1 - np.exp(-t/.018)); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.022)*np.minimum(1, t/.002)
for k, m in enumerate(cd.MSG):
    big = k == 3; add(buzz(.34 if big else .24, 148 if big else 160), T(m["f"]), db(-17 if big else -20), -.1); add(pop(300 if big else 420 + 30*k, 760 if big else 980 + 40*k, .16 if big else .11), T(m["f"] + 2), db(-12 if big else -15.5), .2)
    wl = int(.3*SR); tt = np.linspace(0, 1, wl); add(band(rng.standard_normal(wl), 700, 4200)*np.sin(np.pi*tt)**2*tt, T(m["f"] + 1), db(-27 if not big else -23), .3)
add(band(rng.standard_normal(int(.35*SR)), 500, 3500)*np.sin(np.pi*np.linspace(0, 1, int(.35*SR)))**2, T(106), db(-28))   # cards leave
# part C: pencil while the outline draws, whoosh with the letters, low hit when they stop
pl = T(14); p = band(rng.standard_normal(pl), 1800, 6500)*np.abs(sosfiltfilt(butter(2, 14, fs=SR, output="sos"), rng.standard_normal(pl)))*6; add(p*np.sin(np.pi*np.linspace(0, 1, pl))**.6, T(228), db(-27), -.2)
t0, t1 = T(231), T(248); wl = t1 - t0 + int(.12*SR); u = np.linspace(0, 1, wl); nz = rng.standard_normal(wl); y = np.zeros(wl)
for lo, hi, c in ((180, 500, .35), (400, 1100, .6), (900, 2600, .72), (2000, 6500, .82)): y += band(nz, lo, hi)*np.exp(-((u - c)/.22)**2)
e = np.clip(u/.80, 0, 1)**1.5*np.clip((1 - u)/.20, 0, 1); pn = np.linspace(-.75, .25, wl); y *= e; y /= np.abs(y).max(); add(np.c_[y*np.sqrt(1 - pn), y*np.sqrt(1 + pn)], t0, db(-11))
d = 1.1; t = np.arange(int(d*SR))/SR; f = 44 + 70*np.exp(-t/.045); h = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.28)*np.minimum(1, t/.002); h = np.tanh(1.8*h); ck = band(rng.standard_normal(len(t)), 90, 900)*np.exp(-t/.035)
tail = band(rng.standard_normal((len(t), 2)), 70, 420)*np.exp(-t/.33)[:, None]; add(h, T(248), db(-11)); add(ck/np.abs(ck).max(), T(248), db(-15)); add(tail/np.abs(tail).max(), T(248), db(-21))
j = int(.35*SR); add(band(rng.standard_normal(j), 400, 3000)*np.sin(np.pi*np.linspace(0, 1, j))**2, T(323), db(-27))       # back to the scene
pk = np.abs(mix).max(); print("peak dBFS", round(20*np.log10(pk), 2)); print('peak at frame', round(np.abs(mix).max(1).argmax()/SR*30, 1)); print('peak per second', [round(20*np.log10(np.abs(mix[i:i+SR]).max()+1e-9), 1) for i in range(0, N, SR)]); assert np.abs(mix).max() < .85; wavfile.write("renders/part1.wav", SR, np.int16(np.clip(mix, -.97, .97)*32767)); print("length s", N/SR)
