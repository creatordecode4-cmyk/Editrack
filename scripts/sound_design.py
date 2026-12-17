"""
sound_design.py  -  SFX-only sound design for the NECTARA 30 s ad (no music), built from Mixkit sound effects.

    python3 scripts/sound_design.py --fetch     download the Mixkit files into audio/mixkit/ (not kept in git)
    python3 scripts/sound_design.py --mix       build output/nectara_sound_mix.wav + stems + cue sheet + manifest
    python3 scripts/sound_design.py --mux       put the mix on output/nectara_ad_30s.mp4 (video stream is copied)

Every cue time comes from the animation code (frame numbers / 24) and was checked against the rendered picture.
Sources are Mixkit sound effects (Mixkit Sound Effects Free License: free for commercial use, no attribution, but the
raw files may not be redistributed on their own - which is why audio/mixkit/*.wav is git-ignored and fetched here).
All processing (trim, pitch, reverse, filter, pan, reverb, limiter) is done in numpy/scipy.
"""
import os, sys, json, math, subprocess
import numpy as np
import soundfile as sf
from scipy import signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "audio", "mixkit")
OUT = os.path.join(ROOT, "output")
SR, FPS, DUR = 48000, 24, 30.0
N = int(SR * DUR)

# id -> Mixkit title (what each file is)
MIXKIT = {
    3199: "Cinematic room tone loop", 1166: "Meadow wind light", 2472: "Morning birds",
    3179: "Water drop splashes in cave", 1317: "Water bubble", 3000: "Liquid bubble",
    1318: "Water pour light stream", 1310: "Pouring water to mug", 1089: "Slow tape rewind cinematic transition",
    1088: "Tape rewind cinematic transition", 1465: "Vacuum swoosh transition", 2608: "Air zoom vacuum",
    1180: "Jump into the water", 1321: "Deep water bubbles", 1209: "Underwater white noise",
    1486: "Cinematic tunnel reverb woosh", 1926: "Bee buzz", 42: "Big bee hard flying sound",
    2695: "Fly buzz trapped in a window", 167: "Long sweeping air swoosh", 163: "Slow sweeping swoosh",
    2352: "Magic glitter or particles", 3194: "Writing pencil", 3005: "Explainer video pops whoosh light pop",
    3109: "Relaxing bell chime", 790: "Cinematic trailer riser", 549: "Deep cinematic subtle drum impact",
    2182: "Wood hard hit", 753: "Heavy fall into mud", 1311: "Water splash", 1198: "Sea water splash",
    751: "Falling on tree leaves", 3141: "Small wood plank pile drop", 2936: "Wine glass clink",
}
URL = "https://assets.mixkit.co/active_storage/sfx/{0}/{0}.wav"


def fetch():
    os.makedirs(SRC, exist_ok=True)
    for i in MIXKIT:
        p = os.path.join(SRC, f"{i}.wav")
        if not (os.path.exists(p) and os.path.getsize(p) > 2000):
            subprocess.run(["curl", "-sS", "-m", "90", "-A", "Mozilla/5.0", "-o", p, URL.format(i)], check=True)
        print("have", i, MIXKIT[i])


# --------------------------------------------------------------------------------------- DSP helpers
_cache = {}


def load(i):
    """Mixkit file as float stereo at 48 kHz."""
    if i not in _cache:
        y, sr = sf.read(os.path.join(SRC, f"{i}.wav"), always_2d=True, dtype="float64")
        if y.shape[1] == 1:
            y = np.repeat(y, 2, 1)
        if sr != SR:
            g = math.gcd(SR, sr)
            y = signal.resample_poly(y, SR // g, sr // g, axis=0)
        _cache[i] = y[:, :2]
    return _cache[i].copy()


def sec(y, a, b=None):
    return y[int(a * SR): None if b is None else int(b * SR)]


def pitch(y, st):
    """Pitch by resampling (tape style: lower = longer)."""
    r = 2 ** (st / 12.0)
    up, dn = 1000, max(1, int(round(1000 * r)))
    g = math.gcd(up, dn)
    return signal.resample_poly(y, up // g, dn // g, axis=0)


def speed_ramp(y, r0, r1):
    """Play y with a rate gliding from r0 to r1 (tape speeding up)."""
    n_out = int(len(y) / ((r0 + r1) / 2))
    rate = np.linspace(r0, r1, n_out)
    pos = np.cumsum(rate)
    pos = pos[pos < len(y) - 1]
    idx = np.arange(len(y))
    return np.stack([np.interp(pos, idx, y[:, c]) for c in range(2)], 1)


def filt(y, kind, f, order=2):
    sos = signal.butter(order, f, kind, fs=SR, output="sos")
    return signal.sosfiltfilt(sos, y, axis=0)


def lp(y, f, order=2): return filt(y, "lowpass", f, order)
def hp(y, f, order=2): return filt(y, "highpass", f, order)
def rev(y): return y[::-1].copy()


def fade(y, a=0.005, b=0.02):
    y = y.copy()
    na, nb = min(len(y) // 2, int(a * SR)), min(len(y) // 2, int(b * SR))
    if na: y[:na] *= (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, na)))[:, None]
    if nb: y[-nb:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, nb)))[:, None]
    return y


def env(y, win=0.01):
    m = np.abs(y).max(1)
    w = max(1, int(win * SR))
    return np.sqrt(np.convolve(m ** 2, np.ones(w) / w, "same"))


def onset(y, rel_db=-22):
    """Sample index where the sound really starts (first time the envelope passes peak + rel_db)."""
    e = env(y, 0.003)
    return int(np.argmax(e > e.max() * 10 ** (rel_db / 20)))


def peak_i(y):
    return int(np.argmax(env(y, 0.03)))


def trim(y, rel_db=-45, pre=0.004):
    e = env(y, 0.005)
    on = np.where(e > e.max() * 10 ** (rel_db / 20))[0]
    return y[max(0, on[0] - int(pre * SR)): on[-1] + 1]


def norm(y, db):
    return y * (10 ** (db / 20) / (np.abs(y).max() + 1e-12))


def norm_rms(y, db):
    return y * (10 ** (db / 20) / (np.sqrt((y ** 2).mean()) + 1e-12))


def pan(y, p):
    """Pan by turning the far side down (p -1 left .. +1 right); p may be an array for a moving source."""
    p = np.clip(np.asarray(p, dtype=float), -1, 1) * np.ones(len(y))
    m = y.mean(1)
    L = m * np.where(p > 0, (1 - p) ** 0.8, 1.0)
    R = m * np.where(p < 0, (1 + p) ** 0.8, 1.0)
    return np.stack([L, R], 1)


def verb(y, t60=0.9, wet=0.25, seed=1, tone=5000):
    """Small room / chamber: decaying filtered noise as the impulse response."""
    rng = np.random.default_rng(seed)
    n = int(t60 * SR)
    ir = rng.standard_normal((n, 2)) * np.exp(-6.9 * np.arange(n) / n)[:, None]
    ir[: int(0.012 * SR)] *= 0.2
    ir = lp(ir, tone)
    ir /= np.sqrt((ir ** 2).sum(0)).max()
    tail = np.stack([signal.fftconvolve(y[:, c], ir[:, c]) for c in range(2)], 1)
    out = np.zeros_like(tail)
    out[: len(y)] = y
    return out + wet * tail


def loop_to(y, seconds, xf=0.25):
    """Loop a bed to the needed length with crossfades."""
    need, x = int(seconds * SR), int(xf * SR)
    out = y.copy()
    while len(out) < need:
        a, b = out[-x:], y[:x]
        k = np.linspace(0, 1, x)[:, None]
        out = np.concatenate([out[:-x], a * np.cos(k * np.pi / 2) + b * np.sin(k * np.pi / 2), y[x:]])
    return out[:need]


def gain_curve(y, pts):
    """Volume automation: pts = [(seconds, dB), ...] relative to the clip start."""
    t = np.arange(len(y)) / SR
    g = np.interp(t, [p[0] for p in pts], [p[1] for p in pts])
    return y * (10 ** (g / 20))[:, None]


def fr(frame): return frame / FPS


# --------------------------------------------------------------------------------------- the mix
class Mix:
    def __init__(self):
        self.stems = {k: np.zeros((N, 2)) for k in ("ambience", "foley", "transitions", "hits")}
        self.cues = []

    def add(self, stem, y, t, what, picture, src, align="onset", level=None):
        """Place y so that its onset / peak / start / end sits at time t (seconds)."""
        off = {"onset": onset(y), "peak": peak_i(y), "start": 0, "end": len(y)}[align]
        i0 = int(round(t * SR)) - off
        a, b = max(0, i0), min(N, i0 + len(y))
        if b > a:
            self.stems[stem][a:b] += y[a - i0: b - i0]
        pk = 20 * np.log10(np.abs(y).max() + 1e-12)
        self.cues.append(dict(t=t, frame=int(round(t * FPS)), stem=stem, what=what, picture=picture,
                              src=src if isinstance(src, (list, tuple)) else [src], peak_db=round(pk, 1), align=align))


def build():
    M = Mix()

    # ===== Scene 1 (0-4 s): cream paper, dipper, one slow drop =====================================================
    room = lp(load(3199), 900)
    M.add("ambience", fade(norm_rms(loop_to(room, 3.02), -38), 0.6, 0.05), 0.0,
          "Studio room tone", "Scene 1 - cream paper, dipper", 3199, "start")
    M.add("foley", pan(norm(lp(pitch(trim(load(3000)), -9), 2200), -22), -0.35), fr(10),
          "Thick honey 'gloop' as the bead swells", "Bead of honey forms under the dipper", 3000)
    M.add("foley", pan(norm(lp(pitch(trim(load(1317)), -12), 1800), -25), -0.35), fr(38),
          "Sticky stretch", "Drop stretches on its thread", 1317)
    M.add("transitions", norm(fade(sec(load(2608), 0, 0.55), 0.01, 0.01), -15), fr(72),
          "Air sucked out - time stops", "Drop freezes above the paper; title 'Wait.'", 2608, "end")
    # 3.05 - 3.45 s: held breath (silence valley)

    # ===== Scene 2 (4-9 s): rewind ===================================================================================
    M.add("transitions", norm(fade(hp(rev(sec(load(167), 0.15, 0.65)), 350), 0.2, 0.004), -18), fr(96),
          "Reverse air swish into the rewind", "Rewind starts", 167, "end")
    M.add("hits", norm(fade(lp(trim(load(549)), 260, 4)[: int(1.3 * SR)], 0.002, 0.5), -15), fr(96),
          "BOUNDARY HIT 1 - soft low thump", "Drop starts climbing back up (4.0 s)", 549)
    tape = gain_curve(hp(sec(load(1089), 0.9, 5.3), 300), [(0, -6), (0.5, 0), (3.0, -2), (4.4, -14)])
    M.add("transitions", fade(norm(tape, -21), 0.03, 0.5), fr(96) + 0.02,
          "Tape-rewind texture under the whole rewind", "Drop climbs the thread, dipper travels back to the jar", 1089, "start")
    M.add("foley", pan(norm(fade(rev(trim(load(3179))[: int(0.5 * SR)]), 0.2, 0.003), -18), -0.3), fr(134),
          "Reversed 'plip'", "Drop rejoins the dipper", 3179, "end")
    pour = fade(lp(rev(pitch(sec(load(1310), 0.3, 3.3), -7)), 2500)[: int(1.9 * SR)], 0.5, 0.3)   # 6.6 - 8.5 s
    M.add("foley", pan(norm_rms(pour, -39), np.linspace(0.1, 0.4, len(pour))), fr(158),
          "Thick pour, reversed", "Honey thread runs back into the jar", 1310, "start")
    M.add("transitions", norm(fade(load(1465), 0.2, 0.01)[: int(1.75 * SR)], -15), fr(216),
          "Vacuum swell", "Camera pushes through the glass", 1465, "end")

    # ===== Scene 3 (9-14 s): into the honey, honeycomb tunnel =======================================================
    M.add("hits", norm(fade(lp(trim(load(549)), 220, 4)[: int(1.6 * SR)], 0.002, 0.7), -13), fr(216),
          "BOUNDARY HIT 2 - sub drop", "Through the glass into the honey (9.0 s)", 549)
    M.add("hits", norm(fade(lp(pitch(trim(load(1180)), -5), 1400), 0.002, 0.4), -15), fr(216) + 0.01,
          "Muffled plunge", "Camera enters the honey", 1180)
    M.add("foley", norm(fade(pitch(sec(load(1321), 0, 0.7), -5), 0.002, 0.2), -19), fr(216) + 0.22,
          "Deep bubbles", "Inside the honey", 1321)
    M.add("ambience", norm_rms(fade(lp(sec(load(1209), 0.3, 1.9), 700), 0.25, 0.9), -34), fr(210),
          "Underwater pressure", "Dark amber honey before the tunnel opens", 1209, "start")
    M.add("transitions", norm(fade(sec(load(1486), 0.25, 4.6), 0.45, 1.6), -17), fr(222),
          "Warm reverberant tunnel air", "Honeycomb tunnel opens, fast fly-through", 1486, "start")
    hive = lp(pitch(sec(load(2695), 0.3, 4.2), -12), 1700) * 1.0
    hive = hive[: int(4.75 * SR)]
    hive2 = lp(pitch(loop_to(sec(load(1926), 0.6, 2.9), 3.6, 0.3), -7), 2600)
    hive = hive + 0.6 * norm_rms(np.pad(hive2, ((0, max(0, len(hive) - len(hive2))), (0, 0)))[: len(hive)], 20 * np.log10(np.sqrt((hive ** 2).mean())))
    hive = gain_curve(norm_rms(hive, -32), [(0, -14), (1.2, -4), (3.6, 0), (4.25, 0), (4.6, -30)])
    M.add("ambience", fade(hive, 0.3, 0.05), fr(222), "Hive hum, rising", "Tunnel of wax cells", [2695, 1926], "start")
    for k, (f, st, p, db) in enumerate([(244, -3, -0.5, -25), (268, 2, 0.45, -27), (296, -6, 0.2, -26)]):
        M.add("foley", pan(norm(verb(pitch(trim(load(3179)), st), 1.1, 0.5, 10 + k), db), p), fr(f),
              "Honey drip, with tunnel echo", "Drips hang from the tunnel ceiling", 3179)
    M.add("foley", norm(lp(pitch(trim(load(3000)), -12), 900), -21), fr(249),
          "Low soft 'bloom' under the title", "Title 'Raw. Unfiltered.' (10.4 s)", 3000)
    air = hp(load(167), 600)
    M.add("transitions", norm(fade(air[: int(2.6 * SR)], 0.4, 1.2), -15), fr(336) - 0.08,
          "Bright air bloom", "White-out at the tunnel end", 167, "peak")
    M.add("transitions", norm(fade(sec(load(2352), 0.9, 3.4), 0.3, 1.2), -27), fr(322),
          "Fine sparkle dust in the white", "White-out", 2352, "start")

    # ===== Scene 4 (14-19 s): paper meadow, ink daisies turn real, bee lands =========================================
    birds = hp(sec(load(2472), 48.0, 53.2), 500)
    M.add("ambience", norm(fade(birds, 0.7, 0.06)[: int(5.0 * SR)], -23), fr(336),
          "BOUNDARY HIT 3 - hive cuts to open-air birdsong", "Paper meadow (14.0 s)", 2472, "start")
    M.add("ambience", norm_rms(fade(sec(load(1166), 3.0, 8.0), 0.8, 0.06), -37), fr(336),
          "Light meadow breeze", "Paper meadow", 1166, "start")
    pencil = load(3194)
    for k, (f0, f1, p, st) in enumerate([(350, 380, -0.6, 0), (367, 396, -0.1, 2), (386, 424, 0.3, 4)]):
        scr = fade(sec(pencil, 0.05 + 0.55 * k, 0.05 + 0.55 * k + 0.5), 0.01, 0.12)
        M.add("foley", pan(norm(scr, -23), p), fr(f0), f"Pencil scratch {k + 1}", f"Ink daisy {k + 1} starts to wipe into 3D", 3194, "start")
        M.add("foley", pan(norm(pitch(trim(load(3005)), st - 2), -20), p), fr(f0 + 0.55 * (f1 - f0)) + 0.04,
              f"Soft petal 'pop' {k + 1} (pitch steps up)", f"Daisy {k + 1} becomes real", 3005)
    bee = rev(load(42))                                   # the bee flies backwards, so the buzz is reversed too
    bee = bee[int(0.50 * SR): int(1.72 * SR)]
    bee = fade(pan(norm(bee, -13), np.linspace(0.75, 0.25, len(bee))), 0.25, 0.012)
    M.add("foley", bee, fr(440), "Reversed wing buzz, right to centre, stops dead", "Bee flies in backwards and lands (18.33 s)", 42, "end")
    M.add("foley", pan(norm(fade(sec(load(751), 0, 0.14), 0.001, 0.08), -27), 0.25), fr(440) + 0.01,
          "Tiny touch-down on the petals", "Bee lands, wings fold", 751)

    # ===== Scene 5 (19-22 s): freeze, then fast-forward ==============================================================
    M.add("hits", norm(verb(trim(load(3109)), 1.6, 0.35, 4), -15), fr(456),
          "BOUNDARY HIT 4 - single soft chime, ambience drops out", "Freeze on the flower (19.0 s)", 3109)
    # 19.3 - 20.0 s: near silence (chime tail only)
    ff = speed_ramp(sec(load(1088), 0.45, 4.3), 1.0, 2.6)
    ff = gain_curve(hp(ff, 400)[: int(2.0 * SR)], [(0, -16), (0.6, -8), (1.9, 0), (2.0, 0)])
    M.add("transitions", fade(norm(ff, -17), 0.05, 0.004), fr(528),
          "Tape fast-forward, accelerating, cut dead on the flash", "Fast-forward blur: flower, bee, comb, jar", 1088, "end")
    M.add("transitions", norm(fade(load(790), 0.3, 0.004), -16), fr(528),
          "Riser", "Fast-forward builds; title 'Now taste it.' (20.9 s)", 790, "end")
    bz = pitch(sec(load(42), 0.3, 1.6), 6)
    M.add("foley", pan(norm(fade(bz, 0.05, 0.1), -20), np.linspace(-0.8, 0.8, len(bz))), fr(494),
          "Bee Doppler pass, left to right", "Bee streaks through the fast-forward", 42, "start")

    # ===== Scene 6 (22-27 s): jar lands, honey crown, comb + daisies fall =============================================
    M.add("hits", norm(fade(lp(trim(load(549)), 300, 4)[: int(0.5 * SR)], 0.002, 0.3), -15), fr(528),
          "BOUNDARY HIT 5a - flash thump", "Flash cut to the stone slab (22.0 s)", 549)
    M.add("transitions", norm(fade(hp(sec(load(167), 0.75, 2.2), 900), 0.004, 0.9), -22), fr(528),
          "Air release after the riser", "Jar drops in from above", 167, "start")
    M.add("ambience", norm_rms(fade(loop_to(room, 7.9), 0.5, 0.5), -38), fr(531),
          "Studio room tone", "Scenes 6-7", 3199, "start")
    I = fr(540)
    M.add("hits", pan(norm(lp(pitch(trim(load(2182)), -7), 2400), -7), 0.12), I,
          "BOUNDARY HIT 5b - heavy glass-on-stone thud", "Jar lands on the stone (22.5 s)", 2182)
    M.add("hits", norm(fade(lp(trim(load(549)), 170, 4)[: int(1.1 * SR)], 0.002, 0.6), -9), I,
          "Sub under the landing", "Jar lands", 549)
    M.add("hits", pan(norm(verb(pitch(trim(load(2936)), -8), 0.7, 0.2, 7), -19), 0.12), I + 0.012,
          "Glass body ring", "Jar lands", 2936)
    M.add("foley", pan(norm(lp(pitch(trim(load(753)), -5), 5000), -13), 0.12), I + 0.015,
          "Thick wet slap", "Honey bursts out from under the jar", 753)
    M.add("foley", pan(norm(fade(lp(pitch(trim(load(1311)), -8), 4200), 0.004, 0.5), -14), 0.12), I + 0.03,
          "Honey splash (pitched down = thicker)", "Crown rises", 1311)
    tail = lp(pitch(trim(load(1198)), -12), 3000)
    M.add("foley", norm(fade(tail, 0.3, 1.5), -24), I + 0.35,
          "Slow-motion splash tail", "Crown hangs and settles", 1198, "start")
    for k, (f, st, p, db) in enumerate([(556, 3, -0.5, -27), (566, -2, 0.6, -28), (577, 5, 0.3, -28), (590, 0, -0.3, -29)]):
        M.add("foley", pan(norm(pitch(trim(load(3179)), st), db), p), fr(f),
              "Honey droplet lands", "Droplets from the crown fall back", 3179)
    wood = trim(load(3141))
    for k, (f, st, p, db) in enumerate([(598, -4, -0.55, -19), (612, -1, 0.6, -21), (626, -6, -0.7, -22)]):
        M.add("foley", pan(norm(fade(lp(pitch(wood, st), 3200)[: int(0.3 * SR)], 0.001, 0.15), db), p), fr(f),
              f"Soft waxy knock {k + 1}", f"Honeycomb piece {k + 1} lands on the stone", 3141)
    leaf = load(751)
    for k, (f, p, db, a) in enumerate([(596, -0.6, -27, 0.0), (604, -0.2, -28, 0.3), (618, 0.5, -28, 0.45), (634, -0.35, -29, 0.6)]):
        M.add("foley", pan(norm(fade(lp(sec(leaf, a, a + 0.16), 6000), 0.002, 0.1), db), p), fr(f),
              f"Petal patter {k + 1}", f"Daisy head {k + 1} lands", 751)

    # ===== Scene 7 (27-30 s): end card ================================================================================
    sw = lp(load(163), 3000)
    M.add("transitions", norm(fade(sw[int(0.9 * SR): int(4.6 * SR)], 0.8, 1.6), -19), fr(648),
          "BOUNDARY HIT 6 - warm low sweep", "Dissolve to the end card (27.0 s)", 163, "peak")
    M.add("hits", pan(norm(verb(pitch(trim(load(3109)), -5), 2.0, 0.4, 9), -20), -0.35), fr(657),
          "Soft warm chime on the logo (room left for music / voice-over)", "Logo + tagline appear on the left", 3109)
    M.add("foley", pan(norm(verb(trim(load(3179)), 0.8, 0.25, 3), -14), 0.45), fr(690),
          "Single clean 'plip' - the button of the spot", "Last drop lands in the jar (28.75 s)", 3179)
    M.add("foley", pan(norm(lp(pitch(trim(load(3000)), -4), 1600), -20), 0.45), fr(690) + 0.01,
          "Thick body under the plip", "Last drop lands in the jar", 3000)
    return M


# --------------------------------------------------------------------------------------- master
def true_peak(y):
    return float(np.abs(signal.resample_poly(y, 4, 1, axis=0)).max())


def limiter(y, ceil_db=-3.0):
    """Offline look-ahead limiter with 4x oversampled detection; returns (audio, gain-reduction dB curve)."""
    c = 10 ** (ceil_db / 20)
    up = np.abs(signal.resample_poly(y, 4, 1, axis=0)).max(1)
    pk = up[: len(y) * 4].reshape(len(y), 4).max(1)
    g = np.minimum(1.0, c / np.maximum(pk, 1e-9))
    w = int(0.004 * SR)
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w)          # hold, then smooth (attack ~4 ms)
    rel = np.copy(g)                                                  # slow release
    a = math.exp(-1 / (0.08 * SR))
    for i in range(1, len(rel)):
        rel[i] = min(g[i], a * rel[i - 1] + (1 - a) * 1.0) if g[i] < 1 or rel[i - 1] < 1 else 1.0
    return y * rel[:, None], 20 * np.log10(rel)


def master(M, target_lufs=-17.0, max_limit_db=4.5):
    import pyloudnorm as pyln
    mix = sum(M.stems.values())
    mix = hp(mix, 28)
    f_out = int(0.5 * SR)
    mix[-f_out:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, f_out)))[:, None]      # ring out under the last frames
    meter = pyln.Meter(SR)
    g = 10 ** ((target_lufs - meter.integrated_loudness(mix)) / 20)
    g = min(g, 10 ** (max_limit_db / 20) * 10 ** (-3.0 / 20) / true_peak(mix))      # never ask the limiter for more than max_limit_db
    out, gr = limiter(mix * g, -3.0)
    stats = dict(pre_gain_db=round(20 * math.log10(g), 2), lufs=round(meter.integrated_loudness(out), 2),
                 true_peak_db=round(20 * math.log10(true_peak(out)), 2), max_limiting_db=round(float(-gr.min()), 2),
                 limiter_hardest_at_s=round(float(gr.argmin() / SR), 2))
    return out, g, stats


def valley(y, a, b):
    s = y[int(a * SR): int(b * SR)]
    return round(20 * math.log10(np.sqrt((s ** 2).mean()) + 1e-9), 1)


def write_all():
    M = build()
    out, g, stats = master(M)
    os.makedirs(OUT, exist_ok=True)
    sf.write(os.path.join(OUT, "nectara_sound_mix.wav"), out, SR, subtype="PCM_24")
    sd = os.path.join(OUT, "sound_stems")
    os.makedirs(sd, exist_ok=True)
    for k, y in M.stems.items():
        sf.write(os.path.join(sd, f"stem_{k}.wav"), np.clip(y * g, -1, 1), SR, subtype="PCM_16")
    stats["valley_freeze_3.1-3.45s_dbfs"] = valley(out, 3.1, 3.45)
    stats["valley_freeze_19.5-19.95s_dbfs"] = valley(out, 19.5, 19.95)
    stats["cues"] = len(M.cues)
    stats["cues_per_second"] = round(len(M.cues) / DUR, 2)
    for k, y in M.stems.items():
        stats[f"stem_{k}_peak_db"] = round(20 * math.log10(np.abs(y * g).max() + 1e-9), 1)
    json.dump(stats, open(os.path.join(OUT, "logs", "sound_stats.json"), "w"), indent=1)
    print(json.dumps(stats, indent=1))

    cues = sorted(M.cues, key=lambda c: c["t"])
    with open(os.path.join(OUT, "sound_cue_sheet_mixed.md"), "w") as f:
        f.write("# NECTARA - sound design as mixed (SFX only, no music)\n\n")
        f.write("30.0 s, 24 fps. Times are where the sound's attack (or peak, for swells) sits. All sources are Mixkit sound effects.\n")
        f.write("Boundary hits: 4, 9, 14, 19, 22 (+ jar impact 22.5) and 27 s.\n\n")
        f.write("| Time (s) | Frame | Layer | Sound | Picture | Mixkit source | Peak (dBFS, pre-master) |\n|---|---|---|---|---|---|---|\n")
        for c in cues:
            src = "; ".join(f"{MIXKIT[i]} (#{i})" for i in c["src"])
            b = "**" if "BOUNDARY" in c["what"] else ""
            f.write(f"| {c['t']:.2f} | {c['frame']} | {c['stem']} | {b}{c['what']}{b} | {c['picture']} | {src} | {c['peak_db']} |\n")
        f.write("\nSilence valleys: 3.05-3.45 s (drop frozen, 'Wait.') and 19.3-20.0 s (freeze on the flower, chime tail only).\n")
        f.write(f"\nMaster: {stats['lufs']} LUFS integrated, true peak {stats['true_peak_db']} dBTP, limiter max {stats['max_limiting_db']} dB at {stats['limiter_hardest_at_s']} s.\n")
    with open(os.path.join(OUT, "sound_sources_mixkit.md"), "w") as f:
        f.write("# Mixkit sound effects used in the NECTARA mix\n\n")
        f.write("Licence: Mixkit Sound Effects Free License (free for commercial and personal projects, no attribution required; "
                "the raw files may not be redistributed or resold on their own). The raw downloads are therefore not in this repository; "
                "`python3 scripts/sound_design.py --fetch` downloads them again.\n\n| Mixkit # | Title | File | Used for |\n|---|---|---|---|\n")
        used = {}
        for c in cues:
            for i in c["src"]:
                used.setdefault(i, []).append(c["what"].replace("**", ""))
        for i in sorted(used):
            f.write(f"| {i} | {MIXKIT[i]} | {URL.format(i)} | {'; '.join(dict.fromkeys(used[i]))} |\n")
    return stats


def mux():
    wav = os.path.join(OUT, "nectara_sound_mix.wav")
    for src, dst in (("nectara_ad_30s.mp4", "nectara_ad_30s_sound.mp4"), ("nectara_ad_30s_web.mp4", "nectara_ad_30s_sound_web.mp4")):
        s = os.path.join(OUT, src)
        if not os.path.exists(s):
            print("missing", s); continue
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", s, "-i", wav, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", "30", "-movflags", "+faststart",
                        os.path.join(OUT, dst)], check=True)
        print("WROTE", dst)


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--fetch" in a: fetch()
    if "--mix" in a: write_all()
    if "--mux" in a: mux()
