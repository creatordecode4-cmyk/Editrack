"""
sound_design.py  -  sound design, music and voice-over for the NECTARA 30 s ad, built from Mixkit sounds and music.

    python3 scripts/sound_design.py --fetch     download the Mixkit effects and the music track (not kept in git)
    python3 scripts/sound_design.py --voice     (re)generate the voice-over lines into audio/vo/ with Kokoro TTS
    python3 scripts/sound_design.py --mix       build output/nectara_sound_mix.wav + stems + cue sheet + manifest
    python3 scripts/sound_design.py --mux       put the mix on output/nectara_ad_30s.mp4 (video stream is copied)

Every cue time comes from the animation code (frame numbers / 24) and was checked against the rendered picture:
the bee's buzz follows its real flight path, and each of the 55 crown droplets has its own drop sound on its landing frame.
Sounds are kept at (or very near) their natural pitch so they read as the real thing.
Sources are Mixkit sound effects (Mixkit Sound Effects Free License: free for commercial use, no attribution, but the
raw files may not be redistributed on their own - which is why audio/mixkit/*.wav is git-ignored and fetched here).
All processing (trim, pitch, reverse, filter, pan, reverb, limiter) is done in numpy/scipy.
The music is one Mixkit track ("Our Journey", 120 BPM): the ad cuts fall on whole seconds, so every cut lands on a beat.
The voice-over is a female voice from the open Kokoro-82M text-to-speech model (Apache-2.0), run offline; the generated
lines are kept in audio/vo/, the model files (350 MB) are fetched into audio/kokoro/ and not kept in git.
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
    3179: "Water drop splashes in cave", 1879: "Bathroom sink water drip", 2399: "Heavy rain drops",
    1886: "Gel dispenser press squish", 1883: "Soap dispenser press squish", 1310: "Pouring water to mug",
    1180: "Jump into the water", 1321: "Deep water bubbles", 1209: "Underwater white noise",
    1486: "Cinematic tunnel reverb woosh", 1926: "Bee buzz", 329: "Bumblebee short buzz",
    167: "Long sweeping air swoosh", 163: "Slow sweeping swoosh", 3194: "Writing pencil",
    1530: "Paper slide", 2380: "Paper quick movement", 2430: "Dry leaves rustling", 2428: "Dry leaves sound",
    3109: "Relaxing bell chime", 549: "Deep cinematic subtle drum impact", 3148: "Set down jelly jar",
    2934: "Bowl put in table", 385: "Falling into mud surface", 753: "Heavy fall into mud", 1311: "Water splash",
    1198: "Sea water splash", 3141: "Small wood plank pile drop",
}
URL = "https://assets.mixkit.co/active_storage/sfx/{0}/{0}.wav"

# Music: Mixkit Stock Music Free License (online ads, social video, YouTube: yes; TV/radio broadcast, CD/DVD, games: no)
MUSIC_ID, MUSIC_TITLE, MUSIC_ARTIST = 1073, "Our Journey", "Michael Ramir C."
MUSIC_URL = "https://assets.mixkit.co/music/{0}/{0}.mp3".format(MUSIC_ID)
MUSIC_DIR = os.path.join(ROOT, "audio", "mixkit_music")
MUSIC_FILE = os.path.join(MUSIC_DIR, f"{MUSIC_ID}.mp3")


def fetch():
    os.makedirs(SRC, exist_ok=True)
    for i in MIXKIT:
        p = os.path.join(SRC, f"{i}.wav")
        if not (os.path.exists(p) and os.path.getsize(p) > 2000):
            subprocess.run(["curl", "-sS", "-m", "90", "-A", "Mozilla/5.0", "-o", p, URL.format(i)], check=True)
        print("have", i, MIXKIT[i])
    os.makedirs(MUSIC_DIR, exist_ok=True)
    if not (os.path.exists(MUSIC_FILE) and os.path.getsize(MUSIC_FILE) > 100000):
        subprocess.run(["curl", "-sS", "-m", "180", "-A", "Mozilla/5.0", "-o", MUSIC_FILE, MUSIC_URL], check=True)
    print("have music", MUSIC_ID, MUSIC_TITLE)


# --------------------------------------------------------------------------------------- voice-over
VO_DIR = os.path.join(ROOT, "audio", "vo")
KOKORO_DIR = os.path.join(ROOT, "audio", "kokoro")
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
VO_VOICE = dict(voice="af_heart", lang="en-us")
VO_SOURCE = "Kokoro-82M text-to-speech, voice af_heart (female, US English)"
# She only speaks where the picture needs words; the opening drop, the honeycomb and the bee are left to music and sound.
# id, start time (s), line, what is on screen, speaking speed (1.0 = her natural pace), level trim (dB)
VO_LINES = [
    ("01_wait", 3.02, "Wait.", "Drop frozen in mid-air, title 'Wait.'", 0.92, -1.5),
    ("02_rewind", 5.05, "Let's go back... to where it all began.", "The honey runs backwards up into the jar", 0.97, 0.0),
    ("03_flower", 15.20, "It all starts with a single flower.", "Ink daisies turn into real flowers", 1.0, 0.0),
    ("04_taste", 20.50, "Now, taste it.", "Fast-forward; title 'Now taste it.' (20.9 s)", 0.96, 0.5),
    ("05_brand", 23.60, "Nectara. Raw wildflower honey.", "Jar on the stone, label 'Raw Wildflower Honey'", 0.97, 0.0),
    ("06_tagline", 27.45, "Taste the whole journey.", "End card: NECTARA, 'Taste the whole journey.'", 0.92, -0.5),
]


def make_voice():
    """Generate every voice-over line with Kokoro (offline). Needs `pip install kokoro-onnx`."""
    from kokoro_onnx import Kokoro
    os.makedirs(KOKORO_DIR, exist_ok=True); os.makedirs(VO_DIR, exist_ok=True)
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        p = os.path.join(KOKORO_DIR, f)
        if not os.path.exists(p):
            subprocess.run(["curl", "-sSL", "-m", "900", "-o", p, KOKORO_URL + f], check=True)
    k = Kokoro(os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx"), os.path.join(KOKORO_DIR, "voices-v1.0.bin"))
    for f in os.listdir(VO_DIR):
        if f.startswith("vo_") and f.endswith(".wav"): os.remove(os.path.join(VO_DIR, f))
    for vid, t, text, _, speed, _ in VO_LINES:
        ph = k.tokenizer.phonemize(text, VO_VOICE["lang"]).replace("\u0279\u0279", "\u0279")   # "Nectara": one r, not two
        y, sr = k.create(ph, voice=VO_VOICE["voice"], speed=speed, lang=VO_VOICE["lang"], is_phonemes=True)
        sf.write(os.path.join(VO_DIR, f"vo_{vid}.wav"), y, sr, subtype="PCM_16")
        print(f"vo_{vid}.wav  {len(y) / sr:.2f} s  [{ph}]")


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
        self.stems = {k: np.zeros((N, 2)) for k in ("music", "ambience", "foley", "transitions", "hits", "voice")}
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


# Bee flight path read from blend/s4_flower.blend (BEE_Root): frame, screen x (0 left .. 1 right), distance to the
# hero daisy in Blender units. It enters the frame at about frame 411 and touches down at frame 440.
BEE_PATH = [(396, 1.69, 1.90), (400, 1.50, 1.56), (404, 1.30, 1.21), (408, 1.13, 0.94), (412, 0.97, 0.70),
            (416, 0.83, 0.51), (420, 0.73, 0.35), (424, 0.63, 0.20), (428, 0.58, 0.13), (432, 0.52, 0.05),
            (436, 0.50, 0.03), (440, 0.48, 0.0)]

# Every honey droplet of the crown, from the same maths that animates them in s67_jar.py:
# (landing frame, world x, world y (+ = behind the jar), droplet radius). The jar stands at x = 0.72.
DROPLETS = [(574.5, -0.10, 0.25, .018), (574.6, 1.47, 0.86, .018), (574.6, 1.54, -0.47, .010), (575.0, -0.19, 0.14, .013),
            (575.0, 0.26, -1.45, .015), (577.2, -0.06, -0.46, .006), (584.4, -0.21, -0.65, .016), (588.7, 0.24, 1.44, .008),
            (590.0, 1.96, 0.79, .014), (592.3, 1.38, 1.19, .009), (593.5, 0.33, -1.46, .017), (595.1, 0.63, 1.75, .010),
            (595.4, -0.43, 1.02, .008), (596.8, -0.29, -1.02, .018), (597.5, 1.24, 1.10, .016), (598.0, 1.76, 0.42, .014),
            (600.7, -0.65, -1.38, .014), (601.4, 1.93, -1.10, .007), (602.0, -0.63, -1.18, .017), (604.9, 1.32, -1.98, .015),
            (607.5, 2.37, 0.31, .009), (608.2, -1.29, 0.61, .014), (610.1, 1.62, 0.48, .037), (612.3, 0.97, 0.97, .030),
            (613.5, -0.06, -0.55, .039), (616.3, -0.55, 1.16, .007), (617.3, 0.36, -2.01, .016), (617.7, 1.39, 0.81, .012),
            (622.3, 1.97, -0.74, .019), (622.4, 1.82, -1.80, .019), (623.5, 2.00, -0.31, .010), (623.7, 2.62, 1.16, .008),
            (624.9, 2.88, -0.09, .011), (625.7, -0.90, 0.63, .013), (625.7, 0.54, -2.18, .016), (627.9, 1.37, -0.98, .038),
            (628.8, 1.12, -1.02, .008), (628.8, 1.89, -0.02, .025), (629.3, 0.86, -0.99, .024), (630.8, 1.23, 1.51, .019),
            (632.0, -0.24, 2.03, .011), (632.3, 0.96, 1.75, .015), (632.7, -0.68, -0.78, .007), (634.1, -1.09, 1.04, .014),
            (636.2, 1.22, 1.12, .017), (636.2, -0.15, -1.36, .011), (636.3, -1.13, 0.03, .010), (639.5, -0.47, -1.75, .016),
            (639.6, 1.58, -0.54, .026), (640.1, -0.20, 0.92, .026), (640.4, 1.47, 1.88, .009), (641.6, 0.30, 1.16, .030),
            (642.5, -0.72, 1.70, .015), (642.6, 2.62, -1.38, .014), (643.4, 0.54, -1.44, .007)]


def takes(i, times, length, pre=0.008, out=0.03):
    """Cut single events (drips, drops) out of a longer recording, for round-robin use."""
    y = load(i)
    return [fade(sec(y, t - pre, t + length), 0.002, out) for t in times]


def var_rate(y, rate):
    """Resample y with a per-sample playback rate (array)."""
    pos = np.cumsum(rate)
    pos = pos[pos < len(y) - 1]
    idx = np.arange(len(y))
    return np.stack([np.interp(pos, idx, y[:, c]) for c in range(2)], 1)


def bee_buzz(seconds, seed=0):
    """A continuous real buzz: the bumblebee recording looped on its steady part, with the garden bee on top."""
    rng = np.random.default_rng(seed)
    a = sec(load(329), 0.16, 1.02)
    b = norm_rms(sec(load(1926), 1.0, 2.5), 20 * np.log10(np.sqrt((a ** 2).mean())) - 7)
    out = loop_to(a, seconds + 0.3, 0.06)
    out[: len(b)] += fade(b, 0.05, 0.2)[: len(out)]
    t = np.arange(len(out)) / SR                               # slow natural waver of the wing beat
    wav = 1 + 0.08 * np.sin(2 * np.pi * 5.3 * t + rng.uniform(0, 6)) * np.sin(2 * np.pi * 0.9 * t)
    return out * wav[:, None]


def build():
    M = Mix()
    rr = np.random.default_rng(7)
    drips = takes(1879, [1.09, 0.92, 1.46, 1.86, 2.36, 2.71, 3.40, 4.62, 5.17, 6.62, 7.14], 0.24)      # tap drips (into water)
    pats = takes(2399, [0.15, 0.39, 0.62, 0.81, 1.17, 1.42, 1.58, 1.90, 2.38, 2.83, 3.06, 3.49, 3.70, 4.17, 4.99, 5.78], 0.105)  # drops on a hard surface

    # ===== Scene 1 (0-4 s): cream paper, dipper, one slow drop =====================================================
    room = lp(load(3199), 900)
    M.add("ambience", fade(norm_rms(loop_to(room, 3.02), -38), 0.6, 0.05), 0.0,
          "Studio room tone", "Scene 1 - cream paper, dipper", 3199, "start")
    M.add("foley", pan(norm(lp(trim(load(1886), -30), 4500), -27), -0.35), fr(10),
          "Soft wet squish of thick honey", "Bead of honey swells under the dipper", 1886)
    M.add("foley", pan(norm(lp(trim(sec(load(1883), 0.0, 0.42), -30), 3500), -31), -0.35), fr(40),
          "Sticky stretch", "Drop stretches on its thread", 1883)
    M.add("transitions", norm(fade(hp(rev(sec(load(167), 0.2, 0.75)), 300), 0.3, 0.003), -19), fr(72),
          "Air pulled back - time stops, room tone cuts", "Drop freezes above the paper; title 'Wait.'", 167, "end")
    # 3.05 - 3.45 s: held breath (silence valley)

    # ===== Scene 2 (4-9 s): rewind - kept simple and real: room, air, one drip, a thin trickle ========================
    M.add("transitions", norm(fade(hp(rev(sec(load(167), 0.15, 0.65)), 350), 0.2, 0.004), -20), fr(96),
          "Short breath of air into the rewind", "Rewind starts", 167, "end")
    M.add("hits", norm(fade(lp(trim(load(549)), 260, 4)[: int(1.3 * SR)], 0.002, 0.5), -18), fr(96),
          "BOUNDARY HIT 1 - soft low thump", "Drop starts climbing back up (4.0 s)", 549)
    M.add("ambience", fade(norm_rms(loop_to(room, 4.7), -38), 0.3, 0.6), fr(96),
          "Studio room tone returns", "Scene 2 - the drop climbs back, dipper returns to the jar", 3199, "start")
    M.add("foley", pan(norm(fade(rev(lp(trim(sec(load(1883), 0.0, 0.42), -30), 3500)), 0.1, 0.01), -30), -0.35), fr(112),
          "Soft sticky honey sound, backwards", "Drop slides back up its thread", 1883, "end")
    M.add("foley", pan(norm(fade(rev(drips[0]), 0.12, 0.002), -18), -0.3), fr(134),
          "Real drip, played backwards", "Drop rejoins the dipper", 1879, "end")
    move = lp(sec(load(163), 1.2, 2.9), 1800)
    M.add("foley", pan(norm(fade(move, 0.5, 0.7), -27), np.linspace(-0.3, 0.4, len(move))), fr(138),
          "Quiet movement of air", "Dipper travels across to the jar", 163, "start")
    pour = fade(lp(rev(pitch(sec(load(1310), 0.3, 2.6), -3)), 3000)[: int(1.9 * SR)], 0.5, 0.3)        # 6.6 - 8.5 s
    M.add("foley", pan(norm_rms(pour, -38), np.linspace(0.1, 0.4, len(pour))), fr(158),
          "Thin thick-liquid trickle, backwards", "Honey thread runs back into the jar", 1310, "start")
    M.add("transitions", norm(fade(lp(rev(sec(load(163), 0.9, 2.3)), 2500), 0.6, 0.01), -17), fr(216),
          "Air rush building", "Camera pushes through the glass", 163, "end")

    # ===== Scene 3 (9-14 s): into the honey, honeycomb tunnel =======================================================
    M.add("hits", norm(fade(lp(trim(load(549)), 220, 4)[: int(1.6 * SR)], 0.002, 0.7), -16), fr(216),
          "BOUNDARY HIT 2 - sub drop", "Through the glass into the honey (9.0 s)", 549)
    M.add("hits", norm(fade(lp(pitch(trim(load(1180)), -2), 1800), 0.002, 0.4), -16), fr(216) + 0.01,
          "Plunge into liquid, muffled as if heard from inside", "Camera enters the honey", 1180)
    M.add("foley", norm(fade(sec(load(1321), 0, 0.55), 0.002, 0.2), -20), fr(216) + 0.22,
          "Deep bubbles", "Inside the honey", 1321)
    M.add("ambience", norm_rms(fade(lp(sec(load(1209), 0.3, 1.9), 700), 0.25, 0.9), -34), fr(210),
          "Underwater pressure", "Dark amber honey before the tunnel opens", 1209, "start")
    M.add("transitions", norm(fade(sec(load(1486), 0.25, 4.6), 0.45, 1.6), -18), fr(222),
          "Warm reverberant tunnel air", "Honeycomb tunnel opens, fast fly-through", 1486, "start")
    hive = np.zeros((int(4.75 * SR), 2))                    # a hive = many real bees, each slightly different
    for k in range(9):
        b = pitch(bee_buzz(5.4, seed=20 + k), rr.uniform(-2.5, 3.0))
        o = int(rr.uniform(0, 0.4) * SR)
        b = pan(b[o: o + len(hive)], rr.uniform(-0.8, 0.8)) * rr.uniform(0.5, 1.0)
        hive[: len(b)] += b
    hive = gain_curve(norm_rms(lp(verb(hive, 1.0, 0.35, 5)[: len(hive)], 3200), -31), [(0, -14), (1.2, -4), (3.6, 0), (4.25, 0), (4.6, -30)])
    M.add("ambience", fade(hive, 0.3, 0.05), fr(222), "Hive hum: nine layered real bee buzzes, rising", "Tunnel of wax cells", [329, 1926], "start")
    for k, (f, st, p, db) in enumerate([(244, 0, -0.5, -25), (268, 1, 0.45, -27), (296, -1, 0.2, -26)]):
        M.add("foley", pan(norm(verb(pitch(trim(load(3179)), st), 1.1, 0.4, 10 + k), db), p), fr(f),
              "Drip with tunnel echo", "Honey drips hang from the tunnel ceiling", 3179)
    air = hp(load(167), 600)
    M.add("transitions", norm(fade(air[: int(2.6 * SR)], 0.4, 1.2), -15), fr(336) - 0.08,
          "Bright air bloom", "White-out at the tunnel end", 167, "peak")

    # ===== Scene 4 (14-19 s): paper meadow, ink daisies turn real, bee lands =========================================
    birds = hp(sec(load(2472), 48.0, 53.2), 500)
    M.add("ambience", norm(fade(birds, 0.7, 0.06)[: int(5.0 * SR)], -23), fr(336),
          "BOUNDARY HIT 3 - hive cuts to open-air birdsong", "Paper meadow (14.0 s)", 2472, "start")
    M.add("ambience", norm_rms(fade(sec(load(1166), 3.0, 8.0), 0.8, 0.06), -37), fr(336),
          "Light meadow breeze", "Paper meadow", 1166, "start")
    pencil = load(3194)
    paper = [trim(load(1530), -30), trim(load(2380), -30), pitch(trim(load(1530), -30), 1.5)]
    for k, (f0, f1, p) in enumerate([(350, 380, -0.6), (367, 396, -0.1), (386, 424, 0.3)]):
        scr = fade(sec(pencil, 0.05 + 0.55 * k, 0.05 + 0.55 * k + 0.5), 0.01, 0.12)
        M.add("foley", pan(norm(scr, -24), p), fr(f0), f"Pencil on paper {k + 1}", f"Ink daisy {k + 1} starts to wipe into 3D", 3194, "start")
        M.add("foley", pan(norm(fade(paper[k], 0.01, 0.1), -25), p), fr(f0 + 0.5 * (f1 - f0)),
              f"Paper lifting {k + 1}", f"Daisy {k + 1} comes off the page and becomes real", [1530, 2380][k % 2], "peak")
    # the bee: one continuous real buzz whose loudness and left/right position follow its actual flight path
    f_a, f_land = BEE_PATH[0][0], BEE_PATH[-1][0]
    bz = bee_buzz((f_land - f_a) / FPS + 0.2, seed=3)
    tt = f_a + np.arange(len(bz)) / SR * FPS                           # frame number at each sample
    fx = np.interp(tt, [b[0] for b in BEE_PATH], [b[1] for b in BEE_PATH])
    fd = np.interp(tt, [b[0] for b in BEE_PATH], [b[2] for b in BEE_PATH])
    slow = np.clip((tt - 430) / 10.0, 0, 1)                            # wing beat drops a little as it brakes to land
    bz = var_rate(bz, 1.03 - 0.07 * slow)
    n = len(bz)
    vol_db = -22 * np.clip(fd[:n] / 1.9, 0, 1) ** 0.75                 # far = quiet, at the flower = full
    bz = pan(bz * (10 ** (vol_db / 20))[:, None], np.clip((fx[:n] - 0.5) * 1.15, -0.9, 0.9))
    stop = int((f_land - f_a) / FPS * SR)
    bz = fade(bz[:stop], 0.35, 0.07)                                    # wings stop on touch-down
    M.add("foley", bz * (10 ** (-15 / 20) / np.abs(bz).max()), fr(f_a),
          "Bee buzz in real time: gets louder and moves right to centre with the bee, stops as the wings fold",
          "Bee flies in and lands on the daisy (in frame 17.1 s, touch-down 18.33 s)", [329, 1926], "start")
    M.add("foley", pan(norm(fade(sec(load(2430), 0.0, 0.12), 0.002, 0.08), -31), 0.0), fr(440) + 0.01,
          "Tiny rustle on the petals", "Bee lands, wings fold", 2430)

    # ===== Scene 5 (19-22 s): freeze, then fast-forward ==============================================================
    M.add("hits", norm(fade(lp(trim(load(549)), 200, 4)[: int(0.9 * SR)], 0.002, 0.5), -18), fr(456),
          "BOUNDARY HIT 4 - soft thump, birdsong cuts to silence", "Freeze on the flower (19.0 s)", 549)
    # 19.4 - 20.0 s: silence valley
    # fast-forward kept simple and real: only moving air that speeds up, no tape effect
    ff = speed_ramp(sec(load(163), 0.0, 3.4), 0.9, 2.4)
    ff = gain_curve(hp(ff, 250)[: int(1.9 * SR)], [(0, -18), (0.7, -9), (1.8, 0), (1.9, 0)])
    M.add("transitions", fade(norm(ff, -19), 0.08, 0.004), fr(528),
          "Wind rushing past, getting faster, cut dead on the flash", "Fast-forward blur: flower, bee, comb, jar", 163, "end")
    M.add("transitions", norm(fade(hp(rev(sec(load(167), 0.1, 1.5)), 500), 0.9, 0.004), -18), fr(528),
          "Air rush building", "Fast-forward builds; title 'Now taste it.' (20.9 s)", 167, "end")
    bq = pitch(bee_buzz(0.9, seed=5), 5)[: int(0.75 * SR)]
    M.add("foley", pan(norm(fade(bq, 0.12, 0.2), -21), np.linspace(-0.8, 0.8, len(bq))), fr(494),
          "Bee passing at fast-forward speed, left to right", "Bee streaks through the fast-forward", [329, 1926], "start")

    # ===== Scene 6 (22-27 s): jar lands, honey crown, comb + daisies fall =============================================
    M.add("hits", norm(fade(lp(trim(load(549)), 300, 4)[: int(0.5 * SR)], 0.002, 0.3), -17), fr(528),
          "BOUNDARY HIT 5a - flash thump", "Flash cut to the stone slab (22.0 s)", 549)
    M.add("transitions", norm(fade(hp(sec(load(167), 0.75, 2.2), 900), 0.004, 0.9), -23), fr(528),
          "Air release", "Jar drops in from above", 167, "start")
    M.add("ambience", norm_rms(fade(loop_to(room, 7.9), 0.5, 0.5), -38), fr(531),
          "Studio room tone", "Scenes 6-7", 3199, "start")
    I = fr(540)
    M.add("hits", pan(norm(trim(load(3148)), -12), 0.12), I,
          "BOUNDARY HIT 5b - a real glass jar set down hard", "Jar lands on the stone (22.5 s)", 3148)
    M.add("hits", pan(norm(lp(trim(load(2934)), 700), -15.5), 0.12), I,
          "Weight of the landing (heavy bowl on a table, low end only)", "Jar lands", 2934)
    M.add("hits", norm(fade(lp(trim(load(549)), 150, 4)[: int(0.9 * SR)], 0.002, 0.5), -18.5), I,
          "Low thump under the landing", "Jar lands", 549)
    M.add("foley", pan(norm(lp(trim(load(385)), 6000), -16.5), 0.12), I + 0.015,
          "Thick wet splat", "Honey bursts out from under the jar", 385)
    M.add("foley", pan(norm(lp(trim(load(753)), 6000), -17), 0.12), I + 0.03,
          "Second thick splat", "Crown rises", 753)
    M.add("foley", pan(norm(fade(lp(pitch(trim(load(1311)), -3), 5000), 0.004, 0.5), -18), 0.12), I + 0.03,
          "Splash", "Crown rises", 1311)
    tail = lp(pitch(trim(load(1198)), -4), 3500)
    M.add("foley", norm(fade(tail, 0.3, 1.2), -27), I + 0.3,
          "Splash settling", "Crown hangs and settles", 1198, "start")
    # every droplet of the crown gets its own real drop at the frame it lands
    for k, (f, x, y, size) in enumerate(DROPLETS):
        s = np.clip((size - 0.006) / 0.033, 0, 1)
        db = -37 + 15 * s ** 0.7 - (3 if y > 0.9 else 0) - (3 if abs(x - 0.72) > 1.7 else 0)
        d = pitch(pats[(k * 5 + 3) % len(pats)], -3.5 * s + rr.uniform(-0.6, 0.6))
        M.add("foley", pan(norm(lp(d, 5200 - 1500 * s), db), np.clip((x - 0.72) / 2.0, -0.85, 0.85)), fr(f),
              "Honey droplet lands (real drop on a hard surface)", "Crown droplet hits the stone", 2399)
    wood = trim(load(3141))
    for k, (f, st, p, db) in enumerate([(598, -2, -0.55, -20), (612, 0, 0.6, -22), (626, -3, -0.7, -23)]):
        M.add("foley", pan(norm(fade(lp(pitch(wood, st), 3500)[: int(0.3 * SR)], 0.001, 0.15), db), p), fr(f),
              f"Soft knock {k + 1}", f"Honeycomb piece {k + 1} lands on the stone", 3141)
    leaves = [load(2430), load(2428)]
    for k, (f, p, db, a) in enumerate([(596, -0.6, -29, 0.0), (604, -0.2, -30, 0.1), (618, 0.5, -30, 0.05), (634, -0.35, -31, 0.15)]):
        M.add("foley", pan(norm(fade(sec(leaves[k % 2], a, a + 0.15), 0.003, 0.1), db), p), fr(f),
              f"Light petal rustle {k + 1}", f"Daisy head {k + 1} lands", [2430, 2428][k % 2])

    # ===== Scene 7 (27-30 s): end card ================================================================================
    sw = lp(load(163), 3000)
    M.add("transitions", norm(fade(sw[int(0.9 * SR): int(4.6 * SR)], 0.8, 1.6), -21), fr(648),
          "BOUNDARY HIT 6 - warm low air sweep", "Dissolve to the end card (27.0 s)", 163, "peak")
    M.add("hits", pan(norm(verb(trim(load(3109)), 2.0, 0.4, 9), -27), -0.35), fr(657),
          "Very soft chime on the logo, at its natural pitch (a G chord, the key of the music)", "Logo + tagline appear on the left", 3109)
    M.add("foley", pan(norm(verb(drips[10], 0.45, 0.12, 3), -17), 0.45), fr(690),
          "One real drip - the button of the spot", "Last drop lands in the jar (28.75 s)", 1879)
    place_music(M)
    place_voice(M)
    return M


# --------------------------------------------------------------------------------------- music
MUSIC_RMS_DB = -33.0   # level of the full band before the master gain (the voice sits at VO_RMS_DB)
# ad start, ad end, track start (s), fade in (s), ending: "cut" = stop with a short room tail, "join" = hand over on the beat,
# "ring" = let the last chord ring out.   The track is exactly 120 BPM with beats on the half seconds, chords change every second.
MUSIC_EDIT = [
    (0.0, 3.0, 0.0, 0.01, "cut", "Quiet intro of the track; stops dead with the frozen drop", "Drop falls; freeze at 3.0 s"),
    (4.0, 19.0, 6.0, 0.6, "cut", "Intro returns softly; the fuller, louder section comes in at 14.0 s; stops with the freeze at 19.0 s",
     "Rewind, honeycomb, then the meadow opens (14.0 s)"),
    (22.0, 27.0, 136.0, 0.02, "join", "Full section back in on the flash", "Jar lands, honey crown"),
    (27.0, 30.0, 157.0, 0.03, "ring", "Drops to the quiet ending of the track; its last chord lands at 29.0 s and rings out", "End card"),
]


def load_music():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", MUSIC_FILE, "-f", "f64le", "-ac", "2", "-ar", str(SR), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype="<f8").reshape(-1, 2).copy()


def place_music(M):
    from scipy.ndimage import uniform_filter1d
    trk = hp(load_music(), 45)
    bed = np.zeros((N + SR, 2))
    for a, b, ts, fin, ending, what, picture in MUSIC_EDIT:
        seg = trk[int(ts * SR): int((ts + b - a) * SR)].copy()
        if ending == "cut":        # stop just before the next note, leave a short room tail so it does not sound chopped
            seg = fade(seg, fin, 0.07)
            tail = verb(np.concatenate([fade(seg[-int(0.5 * SR):], 0.3, 0.07), np.zeros((int(0.9 * SR), 2))]), 0.9, 1.0, seed=4, tone=3500)
            tail[: int(0.5 * SR)] -= fade(seg[-int(0.5 * SR):], 0.3, 0.07)          # keep only the reverb
            i0 = int(b * SR) - int(0.5 * SR)
            bed[i0: i0 + len(tail)] += 0.22 * tail[: len(bed) - i0]
        elif ending == "join":     # the next piece starts on the same beat: 30 ms equal-power hand-over
            seg = np.concatenate([seg, trk[int((ts + b - a) * SR): int((ts + b - a) * SR) + int(0.03 * SR)]])
            seg = fade(seg, fin, 0.03)
        else:                      # "ring": the track's own ending
            seg = fade(np.concatenate([seg, trk[int((ts + b - a) * SR): int((ts + b - a) * SR) + SR // 2]]), fin, 0.9)
        i0 = int(a * SR)
        n = min(len(seg), len(bed) - i0)
        bed[i0: i0 + n] += seg[:n]
        M.cues.append(dict(t=a, frame=int(round(a * FPS)), stem="music", what="MUSIC: " + what, picture=picture, src=["music"],
                           peak_db=0.0, align="start"))
    bed = bed[:N]
    # the intro and ending are ~8 dB quieter than the full band on the record: lift them half-way so the bed stays present
    e = np.sqrt(uniform_filter1d((bed ** 2).mean(1), int(1.0 * SR)) + 1e-12)
    full = np.sqrt((bed[int(15 * SR): int(19 * SR)] ** 2).mean())
    lift = np.clip(0.55 * 20 * np.log10(full / np.maximum(e, full * 10 ** (-12 / 20))), 0, 6)
    lift = uniform_filter1d(lift, int(0.5 * SR))
    bed *= (10 ** (lift / 20))[:, None]
    bed *= 10 ** (MUSIC_RMS_DB / 20) / np.sqrt((bed[int(15 * SR): int(19 * SR)] ** 2).mean())
    M.stems["music"] += bed
    for c in M.cues:
        if c["stem"] == "music":
            i = int(c["t"] * SR)
            c["peak_db"] = round(20 * math.log10(np.abs(bed[i: i + 3 * SR]).max() + 1e-9), 1)


# --------------------------------------------------------------------------------------- voice-over in the mix
def voice_line(vid, trim_db=0.0):
    """One generated line: 24 kHz mono -> 48 kHz stereo. Kept natural: no levelling, a little warmth, a touch of room."""
    y, sr = sf.read(os.path.join(VO_DIR, f"vo_{vid}.wav"), dtype="float64")
    y = signal.resample_poly(y, SR, sr)
    y = np.stack([y, y], 1)
    y = hp(trim(y, -40, 0.01), 80, 4)
    y = y + 0.26 * lp(y, 220, 1)                                          # about +2 dB of chest warmth
    y = y + 0.30 * hp(y, 5000, 1)                                         # about +2 dB of clarity (the 24 kHz voice is a little dull)
    y = fade(y, 0.004, 0.03)
    return verb(np.concatenate([y, np.zeros((int(0.45 * SR), 2))]), 0.45, 0.06, seed=9, tone=5500) * 10 ** (trim_db / 20), len(y) / SR


VO_RMS_DB = -27.0      # average speech level before the master gain (one gain for all lines: her own dynamics are kept)
DUCK_DB = -7.0         # how far the effects step back while she speaks
DUCK_MORE = {"transitions": -11.0, "music": -8.5}      # whooshes sit in the speech band, so they step back further


def place_voice(M):
    """Put the lines on the 'voice' stem and pull every other stem down a little while she speaks."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    M.vo = []
    takes = [voice_line(l[0]) for l in VO_LINES]
    allv = np.concatenate([y for y, _ in takes])
    act = env(allv, 0.02) > 10 ** (-35 / 20) * np.abs(allv).max()
    g = 10 ** (VO_RMS_DB / 20) / np.sqrt((allv[act] ** 2).mean())
    for (vid, t, text, picture, speed, trim_db), (y, dur) in zip(VO_LINES, takes):
        y = y / np.abs(allv).max()                                        # catch only the loudest 3.5 dB of her peaks, the rest untouched
        y = limiter(y, -3.5)[0] * np.abs(allv).max()
        M.add("voice", y * g * 10 ** (trim_db / 20), t, f"VOICE: \"{text}\"", picture, [], "start")
        M.vo.append(dict(id=vid, start=round(t, 2), end=round(t + dur, 2), text=text))
    v = np.abs(M.stems["voice"]).max(1)
    on = (uniform_filter1d(v, int(0.03 * SR)) > 10 ** (-52 / 20)).astype(float)
    on = maximum_filter1d(on, int(0.36 * SR), origin=0)                  # hold across short pauses
    on = uniform_filter1d(on, int(0.22 * SR))                            # ease down / up
    for k in M.stems:
        if k != "voice":
            M.stems[k] *= (10 ** (DUCK_MORE.get(k, DUCK_DB) * on / 20))[:, None]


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


def master(M, target_lufs=-16.0, max_limit_db=5.0):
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
    sfx = sum(y for k, y in M.stems.items() if k not in ("voice", "music")) * g
    mus = M.stems["music"] * g
    bed = sfx + mus
    vox = M.stems["voice"] * g
    stats["music_valley_3.2-3.9s_dbfs"] = valley(mus, 3.2, 3.9)
    stats["music_valley_19.4-21.9s_dbfs"] = valley(mus, 19.4, 21.9)
    stats["music_dbfs_by_scene"] = {f"{a}-{b}s": valley(mus, a, b) for a, b in ((0, 3), (4, 9), (9, 14), (14, 19), (22, 27), (27, 30))}
    stats["sfx_valley_3.1-3.45s_dbfs"] = valley(sfx, 3.1, 3.45)
    stats["sfx_valley_19.5-19.95s_dbfs"] = valley(sfx, 19.5, 19.95)
    stats["voice_lines"] = [dict(v, voice_dbfs=valley(vox, v["start"], v["end"]), music_under_dbfs=valley(mus, v["start"], v["end"]),
                                 sfx_under_dbfs=valley(sfx, v["start"], v["end"]),
                                 voice_over_bed_db=round(valley(vox, v["start"], v["end"]) - valley(bed, v["start"], v["end"]), 1))
                            for v in M.vo]
    stats["cues"] = len(M.cues)
    stats["cues_per_second"] = round(len(M.cues) / DUR, 2)
    for k, y in M.stems.items():
        stats[f"stem_{k}_peak_db"] = round(20 * math.log10(np.abs(y * g).max() + 1e-9), 1)
    json.dump(stats, open(os.path.join(OUT, "logs", "sound_stats.json"), "w"), indent=1)
    print(json.dumps(stats, indent=1))

    cues = sorted(M.cues, key=lambda c: c["t"])
    with open(os.path.join(OUT, "sound_cue_sheet_mixed.md"), "w") as f:
        f.write("# NECTARA - sound as mixed (music + sound effects + female voice-over)\n\n")
        f.write("## Voice-over script\n\n| Start (s) | End (s) | Line | On screen |\n|---|---|---|---|\n")
        for v, l in zip(M.vo, VO_LINES):
            f.write(f"| {v['start']:.2f} | {v['end']:.2f} | \"{v['text']}\" | {l[3]} |\n")
        f.write(f"\nVoice: {VO_SOURCE}. She only speaks where the picture needs words. While she speaks the music steps back "
                f"{abs(DUCK_MORE['music']):g} dB, the effects {abs(DUCK_DB):.0f} dB (whooshes {abs(DUCK_MORE['transitions']):.0f} dB).\n\n")
        f.write(f"## Music\n\n\"{MUSIC_TITLE}\" by {MUSIC_ARTIST} (Mixkit #{MUSIC_ID}, measured 120 BPM, key of G). The cuts of the ad are on whole seconds, "
                "so every cut is on a beat.\n\n| Ad time (s) | Track time (s) | What the music does | Picture |\n|---|---|---|---|\n")
        for a, b, ts, fin, ending, what, picture in MUSIC_EDIT:
            f.write(f"| {a:.1f}-{b:.1f} | {ts:.1f}-{ts + b - a:.1f} | {what} | {picture} |\n")
        f.write("\nNo music at 3.0-4.0 s (the word 'Wait.' on silence) and 19.0-22.0 s (freeze and fast-forward).\n\n## Cues\n\n")
        f.write("30.0 s, 24 fps. Times are where the sound's attack (or peak, for swells) sits. All effects are Mixkit sound effects.\n")
        f.write("Boundary hits: 4, 9, 14, 19, 22 (+ jar impact 22.5) and 27 s.\n\n")
        f.write("| Time (s) | Frame | Layer | Sound | Picture | Source | Peak (dBFS, pre-master) |\n|---|---|---|---|---|---|---|\n")
        dr = [c for c in cues if c["what"].startswith("Honey droplet lands")]
        done = False
        for c in cues:
            src = (f"{MUSIC_TITLE} (Mixkit music #{MUSIC_ID})" if c["src"] == ["music"] else
                   "; ".join(f"{MIXKIT[i]} (#{i})" for i in c["src"]) or "Kokoro TTS (af_heart)")
            if c in dr:                      # 55 droplets: one summary row instead of 55
                if not done:
                    f.write(f"| {dr[0]['t']:.2f}-{dr[-1]['t']:.2f} | {dr[0]['frame']}-{dr[-1]['frame']} | foley | {len(dr)} honey droplets, each a real drop "
                            f"on its own landing frame, panned to where it lands, bigger drop = louder and lower | Crown droplets fall back onto the stone | {src} | "
                            f"{min(d['peak_db'] for d in dr)} to {max(d['peak_db'] for d in dr)} |\n")
                    done = True
                continue
            b = "**" if "BOUNDARY" in c["what"] else ""
            f.write(f"| {c['t']:.2f} | {c['frame']} | {c['stem']} | {b}{c['what']}{b} | {c['picture']} | {src} | {c['peak_db']} |\n")
        f.write("\nEffects go silent at 3.05-3.45 s (drop frozen - only the word 'Wait.') and 19.3-20.0 s (freeze on the flower).\n")
        f.write(f"\nMaster: {stats['lufs']} LUFS integrated, true peak {stats['true_peak_db']} dBTP, limiter max {stats['max_limiting_db']} dB at {stats['limiter_hardest_at_s']} s.\n")
    with open(os.path.join(OUT, "sound_sources_mixkit.md"), "w") as f:
        f.write("# Mixkit music and sound effects used in the NECTARA mix\n\n## Music\n\n")
        f.write(f"\"{MUSIC_TITLE}\" by {MUSIC_ARTIST}, Mixkit #{MUSIC_ID}: {MUSIC_URL}\n\n"
                "Licence: Mixkit Stock Music Free License. Allowed: online marketing ads, social media video posts, YouTube videos, podcasts, "
                "educational use, commercial and non-commercial. Not allowed: TV and radio broadcast, CDs and DVDs, video games; remixing it or "
                "putting it in a music-only track; claiming it as your own or registering it with a rights-management (Content ID) service. "
                "The raw file is not in this repository; `--fetch` downloads it.\n\n## Sound effects\n\n")
        f.write("Licence: Mixkit Sound Effects Free License (free for commercial and personal projects, no attribution required; "
                "the raw files may not be redistributed or resold on their own). The raw downloads are therefore not in this repository; "
                "`python3 scripts/sound_design.py --fetch` downloads them again.\n\n| Mixkit # | Title | File | Used for |\n|---|---|---|---|\n")
        used = {}
        for c in cues:
            for i in c["src"]:
                if i == "music": continue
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
    if "--voice" in a: make_voice()
    if "--mix" in a: write_all()
    if "--mux" in a: mux()
