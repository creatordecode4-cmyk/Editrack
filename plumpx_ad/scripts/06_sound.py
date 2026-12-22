"""Stage 6: sound. Mixkit sound effects and a Mixkit music bed are timed to the picture, the voice-over
lines are laid over them, and the mix is mastered and muxed into the final MP4.

    python3 scripts/06_sound.py fetch          # download the Mixkit files into audio/mixkit (not in git)
    python3 scripts/06_sound.py build          # stems, two mixes (with and without voice), two MP4s

Times come from the animation: a cue on frame f sits at (f - 1) / 24 seconds. Each sound is trimmed to its
own onset and placed so that its loudest point (or its onset, for a hit) lands on the cue.
"""
import os
import subprocess
import sys

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal
from scipy.ndimage import minimum_filter1d

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MK = os.path.join(ROOT, "audio", "mixkit")
VO = os.path.join(ROOT, "audio", "vo")
OUT = os.path.join(ROOT, "out")
FINAL = os.path.join(ROOT, "final")
SR = 48000
DUR = 36.0
N = int(SR * DUR)
PICTURE = os.path.join(FINAL, "plumpx_serum_ad_1080p.mp4")

# Mixkit sound effects used (id: title on mixkit.co). Listed under the Mixkit Sound Effects Free License.
SFX = {
    1317: "Water bubble", 3000: "Liquid bubble", 2925: "Soap bubble sound", 2922: "Fish jumping in water",
    3179: "Water drop splashes in cave", 142: "Pouring a small drink", 1466: "Elevating swoosh",
    1471: "Cinematic wind swoosh", 1462: "Quick swoosh", 1461: "Short wind swoosh", 168: "Fast air sweep transition",
    1482: "Ending wind swoosh", 1459: "Swirling short swoosh", 1493: "Swirling whoosh", 1125: "Typewriter soft click",
    1127: "Interface click hover", 3169: "Circular object touch", 2582: "Quick switch click", 2936: "Wine glass clink",
    2070: "Light impact on the ground", 3109: "Relaxing bell chime", 870: "Sparkling fairy glow",
}
MUSIC_FROM = 5.0          # the track's own fade-in takes 6 s; start inside it so the film does not open on silence
SFX_GAIN = 4.0            # dB on the whole effects stem (it measured 16.5 LU under the voice; about 12 to 14 reads better)
MUSIC_ID, MUSIC_TITLE = 148, "Forest Mist Whispers, by Alejandro Magaña (A. M.)"    # Mixkit Stock Music Free License

# Voice-over: file, start of speech in the film (s), text, and optionally the part of the file to use (s).
# All lines are sped up by the same small factor so that each one ends inside its own shot. Line 4 is split at
# its own pause so that the splash lands between the two phrases, and the brand name starts just after the chime.
VO_TEMPO = 1.06
VO_LINES = [
    ("line1", 4.40, "Skin loses volume with time."),
    ("line2", 7.05, "PlumpX Serum, with 1.3% hyaluronic acid."),
    ("line3", 11.10, "12% Pro-Xylane, licorice root, and purple rice."),
    ("line4", 16.50, "Instant plump.", (0.0, 1.40)),
    ("line4", 18.15, "24-hour hydration.", (1.45, 9.0)),
    ("line5", 20.05, "It smooths fine lines, and firms skin."),
    ("line6", 23.15, "In our own study: fewer fine lines, and firmer skin, in four weeks."),
    ("line7", 30.30, "BE CLINICAL PlumpX Serum."),
    ("line8", 32.40, "Fragrance-free, paraben-free, dye-free."),
]


def T(frame):
    return (frame - 1) / 24.0


def db(x):
    return 10 ** (x / 20.0)


def fetch():
    os.makedirs(MK, exist_ok=True)
    jobs = [(f"https://assets.mixkit.co/active_storage/sfx/{i}/{i}.wav", os.path.join(MK, f"{i}.wav")) for i in SFX]
    jobs.append((f"https://assets.mixkit.co/music/{MUSIC_ID}/{MUSIC_ID}.mp3", os.path.join(MK, f"music_{MUSIC_ID}.mp3")))
    for url, path in jobs:
        if not (os.path.exists(path) and os.path.getsize(path) > 2000):
            subprocess.run(["curl", "-s", "-m", "120", "-A", "Mozilla/5.0", "-o", path, url], check=True)
        print(os.path.basename(path), os.path.getsize(path))


# ------------------------------------------------------------------ sound helpers
def to_stereo_48k(y, sr):
    if y.ndim == 1:
        y = np.stack([y, y], 1)
    if sr != SR:
        y = signal.resample_poly(y, SR, sr, axis=0)
    return y.astype(np.float64)


_cache = {}


def load(i):
    if i not in _cache:
        y, sr = sf.read(os.path.join(MK, f"{i}.wav"), always_2d=True)
        y = to_stereo_48k(y[:, :2], sr)
        env = np.abs(y).max(1)
        on = np.where(env > env.max() * db(-40))[0]
        a, b = max(0, on[0] - int(0.004 * SR)), min(len(y), on[-1] + int(0.05 * SR))
        _cache[i] = y[a:b]
    return _cache[i].copy()


def pitch(y, semitones):
    if abs(semitones) < 1e-3:
        return y
    n = max(8, int(round(len(y) / 2 ** (semitones / 12.0))))
    return signal.resample(y, n, axis=0)


def filt(y, kind, hz, order=2):
    sos = signal.butter(order, hz, kind, fs=SR, output="sos")
    return signal.sosfilt(sos, y, axis=0)


def fades(y, fin=0.003, fout=0.03):
    a, b = min(len(y) // 2, int(fin * SR)), min(len(y) // 2, int(fout * SR))
    if a:
        y[:a] *= np.linspace(0, 1, a)[:, None]
    if b:
        y[-b:] *= np.linspace(1, 0, b)[:, None]
    return y


class Bus:
    def __init__(self, name):
        self.name, self.y, self.cues = name, np.zeros((N + SR * 4, 2)), []

    def add(self, sid, t, peak_db, what, *, st=0.0, pan=0.0, align="peak", lp=None, hp=None, cut=None, fout=0.03):
        """Place sound `sid` so that its peak (or onset) is at t seconds. peak_db: its peak level in dBFS.
        pan: -1 left .. +1 right (the far side is turned down, never the near side up)."""
        y = pitch(load(sid), st)
        if cut:
            y = y[: int(cut * SR)]
        if lp:
            y = filt(y, "lowpass", lp)
        if hp:
            y = filt(y, "highpass", hp)
        y = fades(y, fout=fout)
        y *= db(peak_db) / (np.abs(y).max() + 1e-9)
        if pan > 0:
            y[:, 0] *= 1 - 0.6 * pan
        elif pan < 0:
            y[:, 1] *= 1 + 0.6 * pan
        k = int(np.abs(y).max(1).argmax()) if align == "peak" else int(0.004 * SR)
        start = int(round(t * SR)) - k
        if start < 0:
            y, start = y[-start:], 0
        self.y[start:start + len(y)] += y
        self.cues.append((t, sid, peak_db, what))


def reverb(y, seconds=0.7, wet_db=-17.0, seed=7):
    """A small, soft room so that dry library sounds sit in the same space."""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    ir = rng.standard_normal((n, 2)) * np.exp(-np.linspace(0, 6.9, n))[:, None]
    ir = filt(filt(ir, "lowpass", 5200), "highpass", 250)
    ir[: int(0.012 * SR)] = 0                                  # pre-delay
    ir /= np.sqrt((ir ** 2).sum(0)).max()
    wet = np.stack([signal.fftconvolve(y[:, c], ir[:, c])[: len(y)] for c in (0, 1)], 1)
    return y + wet * db(wet_db)


def lufs(y):
    return pyln.Meter(SR).integrated_loudness(y[:N])


def limiter(y, ceil_db=-2.0, look=0.004, release=0.12):
    """Look-ahead peak limiter on a 4x oversampled peak estimate. Returns audio and the gain reduction in dB."""
    up = signal.resample_poly(y, 4, 1, axis=0)
    pk = np.abs(up).max(1).reshape(-1, 4).max(1)
    need = np.minimum(1.0, db(ceil_db) / np.maximum(pk, 1e-9))
    w = int(look * SR)
    g = minimum_filter1d(need, size=2 * w + 1)                 # running minimum over +-look, then a smooth release
    a = np.exp(-1.0 / (release * SR))
    out = np.empty_like(g)
    cur = 1.0
    for i in range(len(g)):
        cur = g[i] if g[i] < cur else a * cur + (1 - a) * g[i]
        out[i] = cur
    out = minimum_filter1d(out, size=w + 1)
    return y * out[:, None], 20 * np.log10(out)


# ------------------------------------------------------------------ the three stems
def sfx_bus():
    b = Bus("sfx")
    A = b.add
    # shot 1: bubbles drift, nothing else
    A(1317, 1.55, -24, "bubble drifting past", st=-2, pan=-0.5)
    A(1317, 2.95, -26, "bubble drifting past", st=3, pan=0.5)
    # shot 2: bottle leaves the podium, ring ripple, rise
    A(3000, T(101), -23, "ripple as the bottle leaves the podium", st=-3)
    A(3179, T(102), -25, "ripple drops")
    A(1466, T(126), -19, "bottle rises (peak mid-move)", lp=6000)
    # shot 3: cut to the macro, then the typewriter
    A(1471, T(169) + 0.03, -18, "cut to macro: air swoosh")
    typed = [194 + 3 * i for i in range(4)] + [208 + 2 * i for i, ch in enumerate("Hyaluronic Acid") if ch != " "]
    for n, f in enumerate(typed):
        A(1125, T(f) + 0.04, -27 + (n % 3) * 0.7, "typed character", st=(-1, 0.6, -0.3, 1.1)[n % 4], pan=0.5)
    # shot 4: cut to the floor, spheres land on the wet floor
    A(1462, T(265) + 0.03, -19, "cut to the floor: quick swoosh")
    bounces = [(280, -0.5, -21, 3000, -1), (281, 0.1, -19, 2925, 0), (283, -0.2, -23, 1317, 2), (293, -0.5, -22, 2922, 2),
               (297, 0.3, -21, 3000, 2), (299, -0.2, -22, 2925, -2), (310, -0.3, -20, 2922, 0), (310.6, 0.4, -22, 1317, -3),
               (320, -0.3, -26, 3000, 4)]
    for f, pan, lv, sid, st in bounces:
        A(sid, T(f) + 0.02, lv, "sphere lands on the wet floor", st=st, pan=pan, align="onset" if sid == 2922 else "peak")
    # shot 5: dropper unscrews and lifts, the drop, the crown splash
    A(3169, T(362), -25, "dropper unscrews (first turn)", pan=0.3)
    A(3169, T(371), -26, "dropper unscrews (second turn)", st=2, pan=0.3)
    A(2936, T(379), -27, "pipette clears the glass neck", st=5, pan=0.3, cut=0.25)
    A(1461, T(390), -25, "dropper swings out", pan=-0.2)
    A(1317, T(410), -24, "drop lets go of the pipette", st=5, pan=-0.2)
    A(3179, T(428) + 0.01, -9, "DROP HITS: crown splash (main layer)", align="onset")
    A(2922, T(428) + 0.01, -15, "crown splash (body)", st=3, align="onset", cut=0.9)
    A(3000, T(428) + 0.02, -19, "crown splash (weight)", st=-6)
    A(3000, T(455), -23, "rebound jet pinches off", st=4, pan=-0.2)
    A(1317, T(474), -27, "jet drop falls back", st=-1, pan=-0.2)
    # shot 6: serum ribbon winds up, dropper screws back, ribbon lets go into the white flash
    A(142, T(466), -27, "serum starts to pour around the bottle", lp=5000)
    A(1459, T(484), -18, "ribbon winds up (peak mid-move)")
    A(2582, T(522), -25, "dropper seats with a click", lp=4500)
    A(1493, T(549), -20, "ribbon lets go: rise into the flash")
    A(168, T(546), -20, "white flash: air sweep on the bloom")
    A(870, T(548), -31, "white flash: fine sparkle", cut=1.6, fout=0.6)
    # shot 7: the numbers count up and land
    for t0, st in ((566, 0), (604, 2)):
        for n in range(11):
            A(1127, T(t0 + 2 * n) + 0.03, -30 + n * 0.25, "count-up tick", st=st + n * 0.35, pan=-0.5)
        A(2936, T(t0 + 24), -21, "number lands: glass ting", st=st, pan=-0.5, cut=0.6, fout=0.2)
    A(1317, T(643) + 0.03, -27, "in 4 weeks*: soft drop", st=-4, pan=-0.4)
    # shot 8: bottle comes down, lands, ripple; end-card chime
    A(1482, T(690), -21, "bottle floats down (peak mid-move)")
    A(2070, T(716), -19, "bottle lands on the podium", lp=1800, align="onset")
    A(3000, T(716) + 0.04, -24, "ripple at the landing", st=-5)
    A(3179, T(718), -26, "ripple drops")
    A(3109, T(722) + 0.03, -13, "END CARD: chime on the wordmark", fout=0.5)
    A(870, T(724), -33, "end card: fine sparkle", cut=1.8, fout=0.8)
    b.y = reverb(b.y) * db(SFX_GAIN)
    return b


def vo_bus():
    y = np.zeros((N + SR * 4, 2))
    placed = []
    for name, start, text, *crop in VO_LINES:
        src = os.path.join(VO, name + ".wav")
        tmp = os.path.join(OUT, f"_{name}_tempo.wav")
        cut = ["-ss", str(crop[0][0]), "-to", str(crop[0][1])] if crop else []
        subprocess.run(["ffmpeg", "-v", "error", "-y", *cut, "-i", src, "-af", f"atempo={VO_TEMPO}", "-ar", str(SR), "-ac", "1", tmp], check=True)
        m, _ = sf.read(tmp)
        env = np.abs(m)
        on = np.where(env > env.max() * db(-35))[0]
        m = m[max(0, on[0] - int(0.01 * SR)): on[-1] + int(0.12 * SR)]
        m = filt(m[:, None], "highpass", 80)[:, 0]
        m = fades(m[:, None].copy(), fin=0.012, fout=0.08)[:, 0]
        a = int(start * SR)
        y[a:a + len(m)] += m[:, None]
        placed.append((start, start + len(m) / SR - 0.12, text))
        os.remove(tmp)
    return y, placed


def music_bus(vo, with_vo):
    src = os.path.join(MK, f"music_{MUSIC_ID}.mp3")
    tmp = os.path.join(OUT, "_music.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(MUSIC_FROM), "-i", src, "-t", "40", "-ar", str(SR), "-ac", "2", tmp], check=True)
    m, _ = sf.read(tmp, always_2d=True)
    os.remove(tmp)
    m = np.vstack([m, np.zeros((max(0, N + SR * 4 - len(m)), 2))])[: N + SR * 4]
    m = filt(m, "highpass", 65)                                   # the track is sub-heavy; leave the low end to the hits
    sos = signal.butter(1, [350, 2800], "bandstop", fs=SR, output="sos")
    m = 0.55 * m + 0.45 * signal.sosfilt(sos, m, axis=0)          # a gentle dip where the voice sits
    m *= db(-24.0 - lufs(m[int(6 * SR):]))                        # bed level before ducking (measured after its fade-in)
    t = np.arange(len(m)) / SR
    g = np.clip(t / 1.2, 0, 1) * np.clip((35.7 - t) / 1.9, 0, 1) ** 1.5      # fade in from black, ring out under the wordmark
    if with_vo:                                                   # duck under the voice
        e = np.sqrt(signal.fftconvolve(vo.mean(1) ** 2, np.ones(int(0.05 * SR)) / (0.05 * SR), mode="same").clip(0))
        act = (e > db(-45)).astype(float)
        act = signal.fftconvolve(act, np.ones(int(0.45 * SR)) / (0.45 * SR), mode="same").clip(0, 1)
        act = np.maximum(act, np.roll(act, -int(0.12 * SR)))      # start ducking just before the words
        g = g * db(-8.0 * act)
    return m * g[:, None]


def master(mix, target, name):
    mix = mix[:N].copy()
    mix *= db(target - lufs(mix))
    out, gr = limiter(mix, ceil_db=-2.0)
    out *= db(target - lufs(out))
    out, gr2 = limiter(out, ceil_db=-2.0)
    k = int(np.argmin(gr))
    path = os.path.join(OUT, name + ".wav")
    sf.write(path, out, SR, subtype="PCM_24")
    print(f"{name}: {lufs(out):.1f} LUFS, sample peak {20 * np.log10(np.abs(out).max()):.1f} dBFS, "
          f"limiter at most {-gr.min():.1f} dB (at {k / SR:.2f} s)")
    return path


def mux(wav, mp4):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", PICTURE, "-i", wav, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", mp4], check=True)
    print("MUXED", mp4)


def build():
    os.makedirs(OUT, exist_ok=True)
    sfx = sfx_bus()
    vo, placed = vo_bus()
    vo *= db(-16.0 - lufs(vo[int(4 * SR):]))
    stems = os.path.join(OUT, "stems")
    os.makedirs(stems, exist_ok=True)
    for with_vo, target, name in ((True, -14.0, "plumpx_mix_voice"), (False, -18.0, "plumpx_mix_no_voice")):
        mus = music_bus(vo, with_vo)
        mix = sfx.y + mus + (vo if with_vo else 0)
        if with_vo:
            for nm, st in (("sfx", sfx.y), ("music", mus), ("voice", vo)):
                sf.write(os.path.join(stems, f"stem_{nm}.wav"), st[:N], SR, subtype="PCM_24")
                print(f"stem {nm}: {lufs(st):.1f} LUFS, peak {20 * np.log10(np.abs(st[:N]).max() + 1e-9):.1f} dBFS")
        wav = master(mix, target, name)
        mux(wav, os.path.join(FINAL, "plumpx_serum_ad_1080p_sound.mp4" if with_vo else "plumpx_serum_ad_1080p_sfx_music.mp4"))
    # the sound cue sheet as built
    with open(os.path.join(ROOT, "SFX_cue_sheet_built.md"), "w") as f:
        f.write("# PlumpX Serum ad: sound as built\n\n" "Times are seconds from the start (frame f is at (f - 1) / 24 s). "
                f"Levels are each sound's peak before the stem gain (+{SFX_GAIN:.0f} dB) and the master. All effects are from mixkit.co.\n\n"
                "## Voice-over (voice \"Lily\", vidIQ; every line sped up by 6%)\n\n| Start | End | Line |\n|---|---|---|\n")
        for a, b, text in placed:
            f.write(f"| {a:.2f} | {b:.2f} | {text} |\n")
        f.write(f"\n## Music\n\n| Start | End | Track |\n|---|---|---|\n| 0.00 | 36.00 | Mixkit music {MUSIC_ID}: {MUSIC_TITLE}. "
                "Fades in from black, ducks 8 dB under the voice, rings out under the last wordmark. |\n")
        f.write("\n## Sound effects\n\n| Time | Peak (dBFS) | Mixkit id | Mixkit title | Used for |\n|---|---|---|---|---|\n")
        for t, sid, lv, what in sorted(sfx.cues):
            f.write(f"| {t:.2f} | {lv:.0f} | {sid} | {SFX[sid]} | {what} |\n")
    print("cues:", len(sfx.cues))


if __name__ == "__main__":
    {"fetch": fetch, "build": build}[sys.argv[1]]()
