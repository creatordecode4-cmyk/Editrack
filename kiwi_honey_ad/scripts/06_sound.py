"""Soundtrack: original synthesised music, plus effects that are either synthesised (default) or recorded ones from Mixkit. 48 kHz stereo WAV stems + mix.
usage: python 06_sound.py <out_dir> [vo.wav] [--mixkit <folder of <id>.wav>]   (see mixkit_sfx.py for the list; vo.wav: optional 40 s voice track; music and ambience duck under it)
Without a voice file the bed still dips where the lines are planned, so the timing can be judged."""
import sys, os, wave
import numpy as np
MK = None
if "--mixkit" in sys.argv: _i = sys.argv.index("--mixkit"); MK = sys.argv[_i+1]; del sys.argv[_i:_i+2]
SR = 48000; T = 40.0; N = int(SR*T); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(11)
t_ = np.arange(N)/SR
VO = [(.9, 3.3), (4.9, 7.2), (9.5, 13.4), (14.8, 17.2), (19.8, 24.0), (25.5, 28.0), (29.8, 33.2), (35.8, 39.0)]      # planned line windows, seconds


def filt(x, lo=None, hi=None, order=2):
    """Zero-phase band filter in the frequency domain."""
    n = len(x); F = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(n, 1/SR); g = np.ones_like(f)
    if lo: g *= 1/np.sqrt(1+(lo/np.maximum(f, 1e-3))**(2*order))
    if hi: g *= 1/np.sqrt(1+(f/hi)**(2*order))
    return np.fft.irfft(F*(g[:, None] if x.ndim == 2 else g), n, axis=0)


def pan(x, p): a = (p+1)*np.pi/4; return np.stack([x*np.cos(a), x*np.sin(a)], 1) if np.isscalar(p) else np.stack([x*np.cos(a), x*np.sin(a)], 1)
def add(bus, x, at, g=1.0):
    i = int(at*SR); j = 0
    if i < 0: j = -i; i = 0
    m = min(len(x)-j, len(bus)-i)
    if m > 0: bus[i:i+m] += x[j:j+m]*g
def env(n, a, r): e = np.ones(n); A, R = min(n, int(a*SR)), min(n, int(r*SR)); e[:A] = np.linspace(0, 1, A)**1.5; e[-R:] *= np.linspace(1, 0, R)**1.5; return e
def smooth(x, ms): k = max(1, int(ms*SR/1000)); c = np.cumsum(np.r_[np.zeros(k), x]); return (c[k:]-c[:-k])/k


_ir = None
def reverb(x, wet=.25, sec=2.2):
    global _ir
    n = int(sec*SR); r = np.random.default_rng(5); ir = r.normal(0, 1, (n, 2))*np.exp(-np.arange(n)/SR*6.9/sec)[:, None]; ir = filt(ir, 180, 5200, 1); ir /= np.sqrt((ir**2).sum(0))
    m = len(x)+n; Y = np.fft.irfft(np.fft.rfft(x, m, axis=0)*np.fft.rfft(ir, m, axis=0), m, axis=0)[:len(x)]; return x+wet*Y


# ---------------------------------------------------------------- ambience: air, leaves, insects, a few birds
def ambience():
    b = np.zeros((N, 2))
    for c in range(2):
        b[:, c] += filt(rng.normal(0, 1, N), 90, 900, 1)*.030*(1+.4*np.sin(2*np.pi*.07*t_+c)); b[:, c] += filt(rng.normal(0, 1, N), 2500, 7000, 1)*.010*(1+.7*np.sin(2*np.pi*.11*t_+1+c*.8))
    cr = np.sin(2*np.pi*4650*t_)*(np.clip(np.sin(2*np.pi*21*t_), 0, 1)**3)*np.clip(np.sin(2*np.pi*.55*t_), 0, 1)**.5; b += pan(cr*.0045, .5)
    for at, p, f0, k in ((1.6, -.7, 2600, 3), (6.3, .6, 3100, 4), (10.2, -.4, 2300, 2), (17.6, .8, 2900, 3), (23.1, -.8, 2500, 4), (29.4, .5, 3000, 5), (32.2, -.6, 2400, 3), (36.6, .7, 2700, 3)):
        for i in range(k):
            n = int(.13*SR); q = np.arange(n)/SR; f = f0*(1+.16*np.sin(np.pi*q/.13+i))*(1+.05*i); add(b, pan(np.sin(2*np.pi*np.cumsum(f)/SR)*env(n, .02, .07)*.020, p), at+i*.19)
    return reverb(b, .35, 2.6)


def bee():
    """Buzz follows the bee: in from the right at 4.7 s, hovers, lands at 6.7 s and folds her wings, starts up again at 8.1 s and shoots past the lens at 9.0 s."""
    k = np.interp(t_, [4.45, 4.9, 5.3, 6.0, 6.65, 6.95, 7.35, 8.02, 8.2, 8.45, 8.85, 9.02, 9.35], [0, .75, .9, .62, .60, .30, 0, 0, .45, .7, 1.45, 1.2, 0])
    f = 221+9*np.sin(2*np.pi*3.1*t_)+np.interp(t_, [4.45, 5.0, 5.5, 6.7, 7.3, 8.0, 8.3, 8.8, 9.0, 9.3], [40, 24, 6, -4, -70, -60, 22, 46, 10, -46])+smooth(rng.normal(0, 60, N), 30)      # doppler on the pass
    ph = 2*np.pi*np.cumsum(f)/SR; x = sum(np.sin(ph*h)/h**.9*(1 if h % 2 else .7) for h in range(1, 14)); x = filt(x*(1+.25*np.sin(ph*.5)), 160, 3800, 1)
    return pan(x*k*.045, np.interp(t_, [4.45, 5.3, 5.7, 6.7, 8.4, 8.8, 9.2], [.95, -.25, -.15, .25, .2, -.3, -.95]))


# ---------------------------------------------------------------- spot effects
def whoosh(dur, up=.6, lo=250, hi=3200, g=1.0):
    n = int(dur*SR); x = rng.normal(0, 1, n); q = np.linspace(0, 1, n); e = np.where(q < up, (q/up)**2.2, ((1-q)/(1-up))**1.6); a = filt(x, lo, hi*.45, 1); b = filt(x, lo*2.5, hi, 1); y = a*(1-e)+b*e; return y/np.abs(y).max()*e*g


def clink(g=1.0, f0=2350, dec=1.1):
    n = int(1.6*SR); q = np.arange(n)/SR; x = sum(a*np.sin(2*np.pi*f0*r*q+i)*np.exp(-q*d/dec*3.2) for i, (r, a, d) in enumerate(((1, 1, 1), (1.83, .55, 1.5), (2.71, .40, 2.2), (3.94, .22, 3.4), (5.2, .12, 5))))
    x += filt(rng.normal(0, 1, n), 3000)*np.exp(-q*420)*.5; return x*np.minimum(1, q*2500)*g*.4


def click(g=1.0):
    n = int(.35*SR); q = np.arange(n)/SR; y = np.zeros(n)
    for at, a in ((0, .55), (.045, 1)):
        i = int(at*SR); p = q[:n-i]; y[i:] += a*(np.sin(2*np.pi*410*p)*np.exp(-p*55)+.7*np.sin(2*np.pi*905*p)*np.exp(-p*85)+.35*np.sin(2*np.pi*1720*p)*np.exp(-p*150)+.5*filt(rng.normal(0, 1, n-i), 900, 6000)*np.exp(-p*260))
    return y*g*.5


def hit(g=1.0):
    n = int(3.2*SR); q = np.arange(n)/SR; f = 38+52*np.exp(-q*11); x = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-q*1.7); x += .45*np.sin(2*np.pi*76*q)*np.exp(-q*2.6)+.35*filt(rng.normal(0, 1, n), 40, 420)*np.exp(-q*7); return np.tanh(x*1.4)*np.minimum(1, q*900)*g*.8


def drip(g=1.0, f0=620):
    n = int(.30*SR); q = np.arange(n)/SR; f = f0*(1+1.3*np.minimum(1, q/.07)**2); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-q*22)*np.minimum(1, q*700)*g*.5


def screw(dur=1.0, g=1.0):
    n = int(dur*SR); q = np.arange(n)/SR; x = filt(rng.normal(0, 1, n), 1400, 5200, 1); return x*(.35+.65*np.clip(np.sin(2*np.pi*13*q), 0, 1)**4)*env(n, .1, .12)*g*.12


def paper(dur=.7, g=1.0):
    n = int(dur*SR); x = filt(rng.normal(0, 1, n), 1800, 9000, 1)*np.clip(smooth(rng.normal(0, 1, n), 9)*9, 0, 1.5); return x*env(n, .08, .3)*g*.35


def slosh(dur, g=1.0):
    """Thick liquid running past: low rumble with slow gulps and a few bubbles."""
    n = int(dur*SR); q = np.arange(n)/SR; x = filt(rng.normal(0, 1, n), 90, 700, 1)*(.6+.4*np.clip(smooth(rng.normal(0, 1, n), 40)*18, -1, 1)); x /= np.abs(x).max(); r = np.random.default_rng(3)
    for _ in range(11):
        at, f0 = r.uniform(.12, dur-.2), r.uniform(170, 520); i = int(at*SR); p = q[:min(n-i, int(.14*SR))]; x[i:i+len(p)] += .30*np.sin(2*np.pi*np.cumsum(f0*(1+1.1*p/.14))/SR)*np.exp(-p*26)*np.minimum(1, p*500)
    return x*np.sin(np.pi*np.minimum(1, q/dur))**1.3*g*.8


def effects():
    b = np.zeros((N, 2)); A = lambda x, at, p=0, g=1: add(b, pan(x, p), at, g)
    A(drip(.45, 520), .35); A(whoosh(1.1, .78, 200, 2600), 3.10, 0, .46); A(drip(.30, 380), 3.95)            # through the drop
    A(whoosh(.62, .52, 350, 4200), 8.68, np.linspace(.5, -.8, int(.62*SR)), .50)                # whip after the bee
    A(whoosh(1.1, .5, 120, 900), 9.3, -.6, .20); A(whoosh(1.2, .5, 120, 900), 10.7, .5, .18)               # the shadow walks
    A(whoosh(.75, .9, 90, 700), 13.35, np.linspace(-.6, .6, int(.75*SR)), .30); A(hit(.95), 14.0); A(whoosh(3.2, .75, 300, 3000), 14.0, .3, .20); A(clink(.50), 17.05, .15)             # ribbon turns, jar complete
    for i, at in enumerate((14.9, 15.7, 16.4, 17.4)): A(drip(.22, 560+70*i), at, (-1)**i*.5)
    A(whoosh(.9, .5), 18.60, -.3, .34); A(paper(.8, .7), 20.0); A(clink(.18, 2900, .5), 20.65, -.1)
    for i in range(8): A(paper(.26, .30), 20.95+i*.10, (i-4)/6)                                             # layers pop
    for i in range(6): A(paper(.22, .22), 23.75+i*.07, (3-i)/6)
    A(whoosh(.62, .48, 350, 4200), 24.72, .1, .48); A(screw(1.0, .9), 25.95, .15); A(click(.95), 27.0, .1); A(clink(.22, 3100, .5), 27.03, .1); A(whoosh(1.9, .5, 500, 5000), 27.0, -.2, .07)
    A(slosh(1.25), 28.45, np.linspace(.8, -.8, int(1.25*SR)), .62); A(whoosh(1.0, .5, 120, 1500), 28.5, 0, .26); A(drip(.30, 480), 31.05, .4); A(drip(.18, 540), 32.5, .4); A(drip(.16, 510), 33.9, .4)
    A(whoosh(.95, .5, 250, 2600), 34.52, np.linspace(.7, -.7, int(.95*SR)), .32); A(paper(.8, .55), 34.60, .1); A(whoosh(2.4, .5, 110, 800), 35.3, np.linspace(-.8, .8, int(2.4*SR)), .24)
    A(hit(.35), 37.3); A(drip(.62, 500), 39.72)
    return reverb(b, .22, 1.8)


# ---------------------------------------------------------------- music: tanpura drone, bansuri-like flute, tabla. Key D, 72 bpm
SA = 146.832; BPM = 72.0; BT = 60/BPM
deg = lambda s: SA*2**(s/12)


def drone():
    x = np.zeros((N, 2))
    for i, at in enumerate(np.arange(0, T, BT*1.0)):
        f = (deg(7)/2, SA, SA, SA/2)[i % 4]; n = int(4.2*SR); q = np.arange(n)/SR; y = np.zeros(n)
        for h in range(1, 18): y += np.sin(2*np.pi*f*h*q*(1+.00006*h*h)+h)*np.exp(-q*(.55+.09*h))*(1/h**.75)*(1+.6*np.sin(2*np.pi*(.7+.13*h)*q+h))
        add(x, pan(y*np.minimum(1, q*160), (-.35, .2, -.1, .3)[i % 4])*.016, at)
    pad = sum(np.sin(2*np.pi*f*t_+p)*(1+.3*np.sin(2*np.pi*.09*t_+p)) for f, p in ((SA/2, 0), (SA, 1), (deg(7), 2), (deg(12), 3), (deg(4), 4))); return x+pan(filt(pad, 70, 900, 1)*.0075, 0)


def flute():
    """Breathy bansuri-like tone with meend (glides) and late vibrato. Bhupali-style scale: Sa Re Ga Pa Dha."""
    S_, R_, G, P, D_ = 12, 14, 16, 19, 21; pk, dd = 7, 9
    notes = [(1.0, 1.3, P-0), (2.3, 1.5, G), (4.2, .9, G), (5.1, .8, P), (5.9, 2.3, D_), (9.6, 1.1, D_), (10.7, .8, P), (11.5, .28, G),
             (14.5, .8, S_), (15.3, .8, R_), (16.1, .8, G), (16.9, 1.7, P), (19.3, .8, D_), (20.1, .8, P), (20.9, .8, G), (21.7, 1.5, P), (23.3, 1.3, G), (25.2, .8, R_), (26.0, .9, G), (27.2, 1.5, S_),
             (29.2, .8, G), (30.0, .8, P), (30.8, 1.7, D_), (32.5, .8, 24), (33.3, 1.5, D_), (35.2, .8, P), (36.0, .8, G), (36.8, .8, R_), (37.6, 2.0, S_)]
    f = np.zeros(N); a = np.zeros(N); vib = np.zeros(N); last = None
    for at, d, s in notes:
        i, j = int(at*SR), min(N, int((at+d)*SR)); q = np.arange(j-i)/SR; tgt = deg(s); f[i:j] = tgt if last is None else tgt+(last-tgt)*np.exp(-q/.035); a[i:j] = np.minimum(1, q/.09)*np.minimum(1, (d-q)/.10)*(.82+.18*np.sin(np.pi*np.minimum(1, q/d))); vib[i:j] = np.clip((q-.35)/.5, 0, 1); last = tgt
    i0 = np.flatnonzero(f); f = np.interp(np.arange(N), i0, f[i0]); a = smooth(np.clip(a, 0, None), 18); f = f*(1+.007*vib*np.sin(2*np.pi*5.1*t_)); ph = 2*np.pi*np.cumsum(f)/SR
    x = np.sin(ph)+.34*np.sin(2*ph+.4)+.13*np.sin(3*ph+1)+.05*np.sin(4*ph); br = filt(rng.normal(0, 1, N), 900, 5200, 1)*.10; y = (x*(1+.10*smooth(rng.normal(0, 1, N), 6)*8)+br*2)*a
    return reverb(pan(y*.052, -.12), .55, 2.8)


def tabla():
    b = np.zeros((N, 2))
    def dayan(kind):
        n = int(.7*SR); q = np.arange(n)/SR; f = deg(12); h = ((1, 1, 6), (2.0, .55, 8), (3.01, .35, 11), (4.0, .16, 16)) if kind == "na" else ((1, 1, 26), (2.4, .5, 40), (3.6, .4, 60)); return sum(a*np.sin(2*np.pi*f*r*q)*np.exp(-q*d) for r, a, d in h)+filt(rng.normal(0, 1, n), 1500)*np.exp(-q*330)*.5
    def bayan(bend=1):
        n = int(.9*SR); q = np.arange(n)/SR; f = 74+bend*24*(1-np.exp(-q*9))+28*np.exp(-q*50); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-q*4.6)*1.5+filt(rng.normal(0, 1, n), 60, 700)*np.exp(-q*70)*.5
    pat = "D-n-D-t-t-n-D-n-"                                      # soft keherva-like cycle, eighth notes
    for i, at in enumerate(np.arange(14.0, 38.6, BT/2)):
        c = pat[i*2 % 16]; g = (.85+.15*rng.random())*(1.0 if i % 8 == 0 else .72)*np.interp(at, [14, 16, 19, 25, 29, 35, 38.6], [.6, .8, .75, .7, 1, .8, .3]); j = rng.normal(0, .004)
        if c == "D": add(b, pan(bayan(i % 16 < 8), -.25), at+j, .070*g); add(b, pan(dayan("na"), .3), at+j, .040*g)
        elif c == "n": add(b, pan(dayan("na"), .3), at+j, .036*g)
        else: add(b, pan(dayan("te"), .25), at+j, .034*g)
    return reverb(b, .16, 1.2)


# ---------------------------------------------------------------- mix
def lufs(x):
    """ITU-R BS.1770 integrated loudness (K-weighting by its published biquads, applied in the frequency domain)."""
    f = np.fft.rfftfreq(len(x), 1/SR); z = np.exp(-2j*np.pi*f/SR); H = lambda b, a: (b[0]+b[1]*z+b[2]*z*z)/(1+a[0]*z+a[1]*z*z)
    k = H((1.53512485958697, -2.69169618940638, 1.19839281085285), (-1.69065929318241, .73248077421585))*H((1, -2, 1), (-1.99004745483398, .99007225036621))
    y = np.fft.irfft(np.fft.rfft(x, axis=0)*k[:, None], len(x), axis=0); n, h = int(.4*SR), int(.1*SR); p = np.array([(y[i:i+n]**2).mean(0).sum() for i in range(0, len(y)-n, h)])+1e-12
    L = -.691+10*np.log10(p); g = p[L > -70]; r = -.691+10*np.log10(g.mean())-10; return -.691+10*np.log10(p[(L > -70) & (L > r)].mean())


def limit(x, ceil=.78):
    pk = np.abs(x).max(1); w = int(.004*SR); m = pk.copy()
    for s in (1, 2, 4, 8, 16, 32, 64, 128): m = np.maximum(m, np.roll(m, s)); m = np.maximum(m, np.roll(m, -s))
    g = np.minimum(1, ceil/np.maximum(m, 1e-9)); return x*smooth(np.r_[g, np.ones(0)], 3)[:, None]


def save(name, x):
    d = (np.clip(x, -1, 1)*32767).astype("<i2")
    with wave.open(os.path.join(OUT, name), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())


if __name__ == "__main__":
    mu = drone()*1.0+flute()+tabla()
    if MK: import mixkit_sfx; amb, bz, fx = mixkit_sfx.build(MK, filt, pan, add, reverb)
    else: amb, bz, fx = ambience(), bee(), effects()
    vo = np.zeros((N, 2)); duck = np.zeros(N)
    if len(sys.argv) > 2:
        with wave.open(sys.argv[2]) as w: a = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).astype(float)/32768; assert w.getframerate() == SR; vo[:min(N, len(a))] = a[:N, [0, -1]]
        duck = np.clip(smooth(np.abs(vo).max(1), 250)*14, 0, 1)
    else:
        for a, b in VO: duck[int(a*SR):int(b*SR)] = 1
        duck = smooth(duck, 350)
    # S3 freeze: frames 84-96 of the shot = 11.8 s to 12.2 s, everything drops to silence, then returns
    hush = np.interp(t_, [0, 11.70, 11.80, 12.20, 12.45, T], [1, 1, 0, 0, 1, 1]); ends = np.interp(t_, [0, 1.2, 39.5, 40], [0, 1, 1, .0]); hushfx = np.where(t_ > 39.0, 1, ends)
    stems = {"ambience": amb*(hush*ends*(1-.25*duck))[:, None]*1.5, "bee": bz, "effects": fx*(hush*hushfx)[:, None], "music": 1.5*mu*(hush*ends*(1-.42*duck)*np.interp(t_, [0, 4, 14, 14.01, 40], [.55, .8, .8, 1, 1]))[:, None]}
    for k, v in stems.items(): save(k+".wav", v)
    mix = sum(stems.values())+vo*1.1
    for _ in range(4): mix = limit(mix*10**((-14-lufs(mix))/20))
    save("mix.wav", mix); print("LUFS", round(lufs(mix), 2), "peak", round(float(np.abs(mix).max()), 3), "freeze rms", float(np.sqrt((mix[int(11.85*SR):int(12.15*SR)]**2).mean())))
