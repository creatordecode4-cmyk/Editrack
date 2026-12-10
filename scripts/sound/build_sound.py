"""Sound design for Motion Series Ep 01.

Voice + Mixkit SFX (real recordings) + a Mixkit lo-fi bed, cue times read from the
Remotion code (word times in src/data/words.json). Writes stems, the master WAV,
cue_sheet.txt and music_map.txt into out/sound/.

  python3 scripts/sound/fetch_assets.py          # downloads the Mixkit files once
  python3 scripts/sound/build_sound.py
"""
import json
import subprocess
from pathlib import Path

import librosa
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "sound" / "assets"
OUT = ROOT / "out" / "sound"
SR = 48000
DUR = 92.2
N = int(DUR * SR)
FPS = 30
F = 1 / FPS

WORDS = json.load(open(ROOT / "src" / "data" / "words.json"))


def W(i: int) -> float:
    return WORDS[max(0, min(len(WORDS) - 1, i))]["start"]


SECTIONS = [25.9, 45.4, 65.6, 81.2]

# ---------------------------------------------------------------- sounds

NAMES = {
    "1492": "Cinematic whoosh fast transition", "1486": "Cinematic tunnel reverb woosh",
    "1490": "Fast whoosh transition", "2638": "Magic transition sweep", "166": "Fast small sweep",
    "175": "Short transition sweep", "168": "Fast air sweep", "1461": "Short wind swoosh",
    "3115": "Fast transitions swoosh", "1465": "Vacuum swoosh", "2364": "Hard pop click",
    "3005": "Explainer light pop", "2356": "Dry pop up", "1124": "Plastic bubble click",
    "2997": "Clear mouse clicks", "2537": "Laptop keyboard typing", "2533": "Single key type",
    "2384": "Paper quick slice", "2369": "Writing scribble", "1120": "Click box check",
    "3083": "Magic sparkle touch", "871": "Fairy magic sparkle", "3060": "Sparkle hybrid transition",
    "772": "Quick zoom impact", "2902": "Movie impact presentation", "2900": "Movie logo intro impact",
    "2182": "Wood hard hit", "2150": "Impact of a blow", "2946": "Virtual quick glitch",
    "1031": "Glitch short", "1530": "Paper slide", "2633": "Sweeping sparkle intro",
    "1143": "Cinematic whoosh deep impact", "788": "Big cinematic impact",
}

_cache: dict = {}


def load(sid: str, start: float = 0.0, dur: float | None = None) -> np.ndarray:
    key = (sid, start, dur)
    if key not in _cache:
        y, _ = librosa.load(ASSETS / "sfx" / f"{sid}.mp3", sr=SR, mono=True)
        y = y[int(start * SR):]
        if dur is not None:
            y = y[: int(dur * SR)]
            fade = min(len(y), int(0.01 * SR))
            y[-fade:] *= np.linspace(1, 0, fade)
        y = y / (np.abs(y).max() + 1e-9)
        _cache[key] = y
    return _cache[key]


def onset(y: np.ndarray) -> int:
    env = np.convolve(np.abs(y), np.ones(48) / 48, mode="same")
    return int(np.argmax(env > env.max() * 0.12))


def peak(y: np.ndarray) -> int:
    env = np.convolve(np.abs(y), np.ones(960) / 960, mode="same")
    return int(np.argmax(env))


# ---------------------------------------------------------------- cues
# (time, sound, gain dB, align, pan -1..1, family, what, pitch semitones, slice start, slice dur)
cues: list[dict] = []


def cue(t, sid, db, align="onset", pan=0.0, fam="ui", what="", pitch=0.0, start=0.0, dur=None):
    cues.append(dict(t=t, sid=sid, db=db, align=align, pan=pan, fam=fam, what=what, pitch=pitch, start=start, dur=dur))


POP = F  # a spring-in element is readable one frame after it starts

# Logo intro
cue(0.25, "2633", -15, "onset", 0, "aesthetic", "logo draws in")
cue(1.6 + POP, "3005", -16, pan=-0.6, what="logo docks top-left")

# 0:02 Animation + Graphic Design = Motion Design
cue(W(0) + POP, "2356", -12, pan=-0.35, what="chip Animation")
cue(W(1) + POP, "1124", -15, what="plus circle")
cue(W(2) + POP, "2356", -12, pan=0.35, what="chip Graphic Design", pitch=1)
cue(W(5) + POP, "3083", -22, fam="aesthetic", what="deadly combination sparkle")
cue(W(7), "3115", -18, "peak", 0, "motion", "chips slide together")
cue(W(8), "1143", -9, "peak", 0, "hit", "Motion Design glass pill + ring")
cue(W(8) + POP, "2364", -13, what="glass pill pops")

# 0:05 Motion / Design order
cue(W(10) + 0.13, "166", -16, "peak", 0, "motion", "cut to order scene")
cue(W(11) + POP, "2364", -13, pan=-0.3, what="tile Motion")
cue(W(12) + POP, "2364", -13, pan=0.3, what="tile Design", pitch=2)
cue(W(16) + 0.25, "168", -17, "peak", 0, "motion", "tiles swap")
cue(W(16) + POP, "2356", -15, pan=-0.35, what="badge 01 first")
cue(W(19) + POP, "2356", -15, pan=0.35, what="badge 02 then", pitch=2)
cue(W(19) + 0.1 + POP, "1124", -16, what="arrow circle")

# 0:08 Search
cue(W(24) + 0.13, "175", -16, "peak", 0, "motion", "cut to search")
cue(W(27) + POP, "2182", -15, what="search window lands")
cue(W(27) + POP, "3005", -17, what="search window pop")
typing_start, typing_end = W(31), W(33) + 0.4
cue(typing_start, "2537", -19, "onset", 0.15, "diegetic", "typing the query", start=1.0, dur=typing_end - typing_start)
cue(typing_end + 0.05, "2533", -14, pan=0.15, fam="diegetic", what="enter")
for k in range(3):
    cue(W(34) + k * 0.14 + POP, "3005", -19, pan=0.1, what=f"result row {k + 1}", pitch=k)
cue(W(40) + 0.05, "2997", -15, pan=-0.1, what="focus Folk result", start=0.0, dur=0.12)
cue(W(43) - 0.6, "1530", -21, "onset", 0, "motion", "list scrolls")
cue(W(43) + 0.05, "2997", -15, pan=-0.1, what="focus second result", start=0.0, dur=0.12, pitch=-1)

# 0:26 section change -> Free
cue(SECTIONS[0] + 0.3, "1492", -11, "peak", 0, "motion", "glass wipe: cinematic whoosh")
cue(SECTIONS[0] + 0.32, "1143", -14, "peak", 0, "hit", "section sub")
cue(W(52) + POP, "1124", -13, pan=-0.4, what="chip Problem")
cue(W(54) - 0.1, "2384", -18, "onset", 0, "motion", "arrow draws")
cue(W(54) + POP, "2356", -13, pan=0.4, what="chip Solution")
cue(W(60) + POP, "2364", -11, what="FREE card pops")
cue(W(61), "788", -10, "peak", 0, "hit", "FREE ring hit")
cue(W(61) + 0.05, "871", -20, "onset", 0, "aesthetic", "FREE sparkles")
cue(W(63) + POP, "2182", -14, pan=0.45, what="Rs 0 badge")

# 0:34 Learner
cue(W(68) + 0.13, "168", -16, "peak", 0, "motion", "cut to learner card", pitch=-2)
cue(W(68) + POP, "2182", -15, what="learner card lands")
for k, i in enumerate([73, 74, 75]):
    cue(W(i) + POP, "1124", -16, pan=-0.2 + 0.2 * k, what=["tag Pro", "tag Experienced", "tag Motion Designer"][k], pitch=k)
for k in range(3):
    cue(W(77) + k * 0.12, "2384", -15, "onset", -0.2 + 0.2 * k, "motion", "strike through tag", pitch=-k)
cue(W(77), "2150", -16, "onset", 0, "hit", "nahi (shake)")

# 0:39 Process nav
cue(W(87) + 0.13, "1461", -17, "peak", 0, "motion", "cut to process")
cue(W(87) + 0.15 + POP, "2182", -15, what="title Nothing invented")
cue(W(93) - 0.15 + POP, "3005", -15, what="nav pill pops")
for k, i in enumerate([93, 95, 97, 101, 114]):
    cue(W(i) + 0.02, "2997", -13, pan=-0.5 + 0.25 * k, what=["nav Research", "nav Tutorials", "nav Notes", "nav Reels", "nav Share"][k], start=0.0, dur=0.12, pitch=k * 0.5)
cue(W(114) + 0.05, "3083", -21, "onset", 0.5, "aesthetic", "share sparkle")

# 0:45 section change -> Puzzle
cue(SECTIONS[1] + 0.3, "1486", -12, "peak", 0, "motion", "glass wipe: deep tunnel woosh")
cue(W(117) + POP, "2356", -15, what="chip Puzzle game")
for k in range(6):
    cue(W(117) + k * 0.13 + 0.25, "1124", -17, pan=[-0.25, 0, 0.25][k % 3], what=f"puzzle piece {k + 1} snaps", pitch=(k % 3) - 1)
cue(W(129) + POP, "1120", -14, what="chip All pieces")
cue(W(134), "1530", -16, "onset", 0, "motion", "piece slides out")
cue(W(135) + POP, "1124", -15, what="chip 1 piece missing", pitch=-2)
cue(W(139) + POP, "2150", -12, "onset", 0, "hit", "Dimaag kharab chip + shake")
cue(W(140), "2946", -17, "peak", 0, "aesthetic", "brain glitch")
cue(W(145) + POP, "2356", -15, what="chip Flip the whole box")
cue(W(150) - 0.25, "1465", -13, "peak", 0, "motion", "box flips: vacuum swoosh")
cue(W(150) + 0.03, "772", -12, "peak", 0, "hit", "pieces explode, ring")

# 0:56 Series
for k in range(6):
    cue(W(154) + k * 0.11 + POP, "1124", -17, pan=-0.5 + 0.2 * k, what=f"EP tile {k + 1}", pitch=k)
cue(W(155) + POP, "2182", -12, what="big 6")
cue(W(155) + 0.02, "1143", -15, "peak", 0, "hit", "chhe ring sub")
cue(W(163) - 0.15 + POP, "1120", -15, what="chip No more than 6")

# 1:00 Pipeline (workflow run)
cue(W(164) + 0.13, "3115", -16, "peak", 0, "motion", "cut to pipeline", pitch=-2)
cue(W(164) + 0.05 + POP, "2182", -15, what="run panel lands")
for k, i in enumerate([166, 170, 172, 174, 177]):
    cue(W(i) + 0.02, "2533", -14, pan=-0.3 + 0.15 * k, what=f"step {k + 1} starts", pitch=k * 0.7)
cue(W(182), "1120", -11, what="status Completed")
cue(W(182) + POP, "2356", -15, what="chip Everything covered")
cue(W(182) + 0.05, "3083", -20, "onset", 0, "aesthetic", "cover sparkle")

# 1:06 section change -> Frame truth
cue(SECTIONS[2] + 0.3, "1490", -12, "peak", 0, "motion", "glass wipe: fast whoosh")
cue(SECTIONS[2] + 0.32, "1143", -15, "peak", 0, "hit", "section sub")
cue(W(184) + 0.1 + POP, "2182", -15, what="player card lands")
cue(W(196) + POP, "2356", -15, pan=0.45, what="chip Good animation?")
cue(W(200) + POP, "2182", -13, what="The truth")
cue(W(206), "2369", -19, "onset", 0, "diegetic", "grid lines draw")
cue(W(208) + POP, "1120", -14, what="chip frame already good")
cue(W(214) + POP, "2356", -15, what="chip bringing it alive")
cue(W(214) + 0.05, "3083", -20, "onset", 0, "aesthetic", "zinda sparkle")

# 1:12 Weak
cue(W(217) + 0.13, "166", -16, "peak", 0, "motion", "cut to weak frame", pitch=-3)
cue(W(217) + 0.1 + POP, "2182", -15, what="weak player card")
cue(W(220) + POP, "2150", -13, "onset", 0, "hit", "Weak frame chip + shake")
cue(W(220) + 0.06, "1031", -24, "onset", 0, "aesthetic", "weak glitch")
cue(W(223) + POP, "2356", -15, what="chip + smooth animation")
cue(W(237), "2182", -9, "onset", 0, "hit", "Smoothly weak stamp")
cue(W(237) + 0.01, "1143", -14, "peak", 0, "hit", "stamp sub + ring")

# 1:21 section change -> Frame first + title
cue(SECTIONS[3] + 0.3, "2638", -13, "peak", 0, "motion", "glass wipe: magic sweep")
cue(W(243) + POP, "2364", -14, pan=0.3, what="tile Animation")
cue(W(251) - 0.05, "168", -18, "peak", -0.3, "motion", "Frame tile slides in", pitch=2)
cue(W(251) + 0.1, "2364", -13, pan=-0.3, what="tile Frame lands", pitch=2)
cue(W(252) + POP, "1124", -16, pan=-0.3, what="chip 01 first")
cue(W(253) + POP, "1124", -16, pan=0.3, what="chip 02 then", pitch=2)
cue(W(258) + POP, "2364", -12, what="EP 01 tile")
cue(W(260), "2902", -10, "peak", 0, "hit", "pehla episode ring")
cue(W(260) + 0.05, "871", -19, "onset", 0, "aesthetic", "episode sparkles")
cue(W(262) - 0.1 + POP, "2356", -14, what="chip Episode 01")
cue(W(262) + 0.1, "2900", -11, "peak", 0, "hit", "title card: logo impact, rings out")
t0, t1 = W(267), W(272) + 0.3
cue(t0, "2537", -20, "onset", 0, "diegetic", "typing design principles rules", start=4.0, dur=t1 - t0)


# ---------------------------------------------------------------- render cues


def place(bus: np.ndarray, c: dict, rng) -> None:
    y = load(c["sid"], c["start"], c["dur"])
    p = c["pitch"] + rng.uniform(-0.3, 0.3)  # round robin
    if abs(p) > 0.05:
        y = librosa.resample(y, orig_sr=SR, target_sr=int(SR * 2 ** (-p / 12)))
    g = 10 ** ((c["db"] + rng.uniform(-0.5, 0.5)) / 20)
    anchor = onset(y) if c["align"] == "onset" else peak(y)
    i0 = int(round(c["t"] * SR)) - anchor
    a = max(0, -i0)
    seg = y[a:] * g
    i0 = max(0, i0)
    seg = seg[: max(0, N - i0)]
    pan = c["pan"]
    left = 1.0 if pan <= 0 else 1 - 0.6 * pan  # pan by turning the far side down
    right = 1.0 if pan >= 0 else 1 + 0.6 * pan
    bus[0, i0 : i0 + len(seg)] += seg * left
    bus[1, i0 : i0 + len(seg)] += seg * right


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(3)
    meter = pyln.Meter(SR)

    # gentle voice chain: high-pass 70 Hz, 3:1 compressor with a slow attack (keeps the consonants)
    vc = OUT / "voice_comp.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ROOT / "public" / "audio" / "voice.mp3"), "-af",
                    "highpass=f=70,acompressor=threshold=0.03:ratio=3:attack=12:release=150:makeup=2,aresample=48000",
                    "-ac", "1", str(vc)], check=True)
    voice, _ = librosa.load(vc, sr=SR, mono=True)
    voice = np.pad(voice, (0, max(0, N - len(voice))))[:N]

    stems = {k: np.zeros((2, N)) for k in ["hits", "motion", "ui", "aesthetic", "diegetic"]}
    famstem = {"hit": "hits", "motion": "motion", "ui": "ui", "aesthetic": "aesthetic", "diegetic": "diegetic"}
    cues.sort(key=lambda c: c["t"])
    for c in cues:
        place(stems[famstem[c["fam"]]], c, rng)
    sfx = sum(stems.values())

    # ---- music: Mixkit "Just Chill" (96 BPM), arranged to the story
    m, _ = librosa.load(ASSETS / "music" / "16.mp3", sr=SR, mono=False)
    m = m if m.ndim == 2 else np.stack([m, m])
    offset = W(0) - 0.952  # first downbeat of the track lands on the first spoken word
    music = np.zeros((2, N))
    i0 = int(offset * SR)
    seg = m[:, : N - i0]
    music[:, i0 : i0 + seg.shape[1]] = seg
    # voice pocket: dip 300-3000 Hz by about 5 dB, keep the low end below 80 Hz for the hits
    mid = sosfilt(butter(2, [300, 3000], btype="band", fs=SR, output="sos"), music)
    music = music - 0.44 * mid
    music = sosfilt(butter(2, 80, btype="high", fs=SR, output="sos"), music)
    # muffled (negative) section: 'frame kamzor' to the end of the weak scene
    lp = sosfilt(butter(4, 650, btype="low", fs=SR, output="sos"), music)
    t = np.arange(N) / SR

    def ramp(a, b, c, d):  # 0 -> 1 over a..b, 1 -> 0 over c..d
        return np.clip((t - a) / (b - a), 0, 1) * np.clip((d - t) / (d - c), 0, 1)

    wet = ramp(W(217) - 0.3, W(218), SECTIONS[3] - 0.4, SECTIONS[3])
    music = music * (1 - wet) + lp * wet * 1.6
    # gain map: fade in, silence valleys before the big lines, ring-out
    gain = np.clip(t / 1.2, 0, 1)
    valleys = [
        (W(60) - 0.45, W(61) + 0.05, "silence before FREE"),
        (W(139) - 0.05, W(145) - 0.1, "dimaag kharab: music drops out"),
        (W(237) - 0.5, W(237) + 0.1, "beat stops before Smoothly weak"),
        (W(262) - 0.55, W(262) + 0.2, "valley before the title"),
    ]
    for a, b, _ in valleys:
        gain *= 1 - ramp(a, a + 0.12, b - 0.25, b)
    gain *= np.clip((DUR - t) / 2.2, 0, 1)  # ring-out
    music *= gain

    # ---- levels by loudness: voice is king
    v_l = meter.integrated_loudness(voice)
    sfx_mono = sfx.mean(0)
    s_l = meter.integrated_loudness(sfx_mono)
    m_l = meter.integrated_loudness(music.mean(0))
    sfx *= 10 ** ((v_l - 11 - s_l) / 20)  # SFX bus about 11 LU under the voice (moments, not a carpet)
    for k in stems:
        stems[k] *= 10 ** ((v_l - 11 - s_l) / 20)
    music *= 10 ** ((v_l - 16 - m_l) / 20)  # bed about 16 LU under the voice before ducking

    # duck the music a further 4 dB while the voice talks
    env = np.convolve(np.abs(voice), np.ones(int(0.08 * SR)) / int(0.08 * SR), mode="same")
    talk = np.clip((20 * np.log10(env + 1e-6) + 45) / 10, 0, 1)
    talk = np.convolve(talk, np.ones(int(0.25 * SR)) / int(0.25 * SR), mode="same")
    music *= 10 ** (-4 * talk / 20)

    mix = np.stack([voice, voice]) + sfx + music
    gain_db = -13.4 - meter.integrated_loudness(mix.T)
    mix *= 10 ** (gain_db / 20)
    voice_st = np.stack([voice, voice]) * 10 ** (gain_db / 20)
    for k in stems:
        stems[k] *= 10 ** (gain_db / 20)
    music *= 10 ** (gain_db / 20)

    sf.write(OUT / "mix_prelimit.wav", mix.T, SR, subtype="FLOAT")
    sf.write(OUT / "stem_voice.wav", voice_st.T, SR, subtype="PCM_24")
    sf.write(OUT / "stem_music.wav", music.T, SR, subtype="PCM_24")
    for k, v in stems.items():
        sf.write(OUT / f"stem_sfx_{k}.wav", v.T, SR, subtype="PCM_24")

    with open(OUT / "cue_sheet.txt", "w") as fh:
        fh.write("time_s  family     level_dB  pan    sound (Mixkit id)                      what\n")
        for c in cues:
            fh.write(f"{c['t']:6.2f}  {c['fam']:<9}  {c['db']:6.1f}  {c['pan']:+.2f}  {NAMES.get(c['sid'], c['sid']) + ' (' + c['sid'] + ')':<38} {c['what']}\n")
    with open(OUT / "music_map.txt", "w") as fh:
        fh.write("Track: Mixkit 'Just Chill' (id 16), 96 BPM, lo-fi groove, about 20 LU under the voice after ducking 4 dB on speech\n")
        fh.write(f"0.00-{DUR:.2f}  one theme across the film; first downbeat on the first word ({W(0):.2f}s)\n")
        fh.write("Mid dip 300-3000 Hz about -5 dB (voice pocket), high-pass 80 Hz (hits own the sub)\n")
        fh.write(f"{W(217):.2f}-{SECTIONS[3]:.2f}  muffled low-pass 650 Hz: the 'weak frame' section (negative moment)\n")
        for a, b, what in valleys:
            fh.write(f"{a:.2f}-{b:.2f}  valley: {what}\n")
        fh.write(f"{DUR - 2.2:.2f}-{DUR:.2f}  ring-out fade under the title impact\n")
    dens = len(cues) / DUR
    print(f"voice {v_l:.1f} LUFS, cues {len(cues)} ({dens:.2f}/s), master gain {gain_db:+.1f} dB")


if __name__ == "__main__":
    main()
