"""MAC Energy 60 s - audio v2, built only from Mixkit assets (no VO, per client).

python3 anim/audio/fetch_mixkit.py      # once: downloads the Mixkit files listed in mixkit_manifest.json
python3 anim/audio/make_mixkit_audio.py # -> anim/audio/mac_audio_v2.wav (48 kHz 24-bit, 60.000 s) + cue_sheet_v2.txt

Music: Mixkit "Karma" (Michael Ramir C.), 128.00 BPM measured. Its drop downbeat (15.088 s in the file) is
placed on the ad's drop frame f361 (12.033 s), so the 128 BPM grid of the picture and the track are the same.
Edit: A = intro + drop (ad 0-40.158 s, intro low-passed until the riser), B = track breakdown bars 36-43
(ad 40.158-55.158 s), C = last bar + final hit (ad 55.158-60 s, final hit on the end card at 57.033 s).
Every SFX is a Mixkit file, placed so its measured peak (or onset) lands on the picture frame.
Master: integrated -14.0 LUFS (+-0.1), true peak <= -1.5 dBTP, measured with ffmpeg ebur128 (peak=true).
"""
import os
import re
import subprocess
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MK = os.path.join(HERE, "mixkit")
OUT_WAV = os.path.join(HERE, "mac_audio_v2.wav")
OUT_CUE = os.path.join(HERE, "cue_sheet_v2.txt")
SR = 48000
N = 60 * SR
FPS = 30
BEAT = 60 / 128
T_DROP = 361 / FPS                      # 12.0333 s, beat 0 of the grid
TARGET_LUFS = -14.0
TP_TARGET = -1.5                        # dBTP, measured must be <= this
TRACK_DROP = 15.088                     # drop downbeat inside the Mixkit file (measured)


def ns(t):
    return int(round(t * SR))


def dbg(db):
    return 10 ** (db / 20)


def bt(k):
    return T_DROP + k * BEAT


def load(name, af=None):
    """Decode a Mixkit file to float32 stereo 48 kHz, optional ffmpeg filter chain."""
    path = os.path.join(MK, name)
    if not os.path.exists(path):
        alt = path.rsplit(".", 1)[0] + (".mp3" if path.endswith(".wav") else ".wav")
        path = alt
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if af:
        cmd += ["-af", af]
    cmd += ["-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).T.copy()


def env_of(x):
    m = np.abs(x).max(axis=0)
    return np.sqrt(np.convolve(m ** 2, np.ones(480) / 480, "same"))


# ------------------------------------------------------------------ music edit
print("music ...", flush=True)
trk = load("music_1183.mp3")
trk_lp = load("music_1183.mp3", af="lowpass=f=420:p=2,lowpass=f=420:p=2")
music = np.zeros((2, N))


def put_track(src, ad0, ad1, tr0, fade=0.012):
    """Copy track [tr0, tr0+(ad1-ad0)) to ad [ad0, ad1) with short equal-power edge fades."""
    a, b = ns(ad0), ns(ad1)
    s = ns(tr0)
    seg = src[:, s:s + (b - a)].copy()
    n = seg.shape[1]
    f = ns(fade)
    w = np.ones(n)
    w[:f] = np.sin(np.linspace(0, np.pi / 2, f)) ** 2
    w[-f:] = np.cos(np.linspace(0, np.pi / 2, f)) ** 2
    music[:, a:a + n] += seg * w


OFF_A = TRACK_DROP - T_DROP                     # ad t -> track t + OFF_A
A_END = bt(60)                                  # 40.158 s, bar boundary
B_END = bt(92)                                  # 55.158 s
# A: intro low-passed (muffled, "inside the cold"), opening up with the riser 9.4 -> 12.0 s
lp_mix = np.interp(np.arange(N) / SR, [0, 9.4, 11.9, 12.0], [1.0, 1.0, 0.0, 0.0])
a0, a1 = 0, ns(A_END)
full = trk[:, ns(OFF_A):ns(OFF_A) + a1]
muff = trk_lp[:, ns(OFF_A):ns(OFF_A) + a1] * dbg(+3.0)
music[:, :a1] = full * (1 - lp_mix[:a1]) + muff * lp_mix[:a1]
music[:, :a1] *= np.interp(np.arange(a1) / SR, [0, 2.0, 9.4, 12.0], [dbg(-14), dbg(-9), dbg(-7), 1.0])
xf = ns(0.012)
music[:, a1 - xf:a1] *= np.cos(np.linspace(0, np.pi / 2, xf)) ** 2
# B: breakdown (track bars 36-43) under landing + turntable
put_track(trk, A_END, B_END, 67.588)
music[:, ns(A_END):ns(B_END)] *= np.interp(np.arange(ns(A_END), ns(B_END)) / SR,
                                           [A_END, 47.0, 53.0, B_END], [dbg(-3), dbg(-4.5), dbg(-2), 1.0])
# C: last bar + final hit on the end card (track bar 64 downbeat 120.088 s -> ad 57.033 s)
T_END_HIT = bt(96)
put_track(trk, B_END, 60.0, 120.088 - (T_END_HIT - B_END))
# fade out + digital silence at the very end
t_all = np.arange(N) / SR
music *= np.interp(t_all, [0, 0.03, 59.0, 59.95, 60], [0, 1, 1, 0, 0])

# ------------------------------------------------------------------ SFX
sfx = np.zeros((2, N))
CUES = []
_cache = {}


def place(name, t, gain_db, align="peak", pan=0.0, af=None, cue="", trim=None, fade_out=None):
    """Place a Mixkit SFX so its measured peak (or onset) lands on time t (s)."""
    key = (name, af)
    if key not in _cache:
        _cache[key] = load(name, af)
    x = _cache[key]
    if trim:
        x = x[:, ns(trim[0]):ns(trim[1])].copy()
        f = min(ns(0.05), x.shape[1] // 4)
        x[:, :f] *= np.linspace(0, 1, f)
    x = x / (np.abs(x).max() + 1e-9)
    e = env_of(x)
    ip = int(np.argmax(e))
    io = int(np.argmax(e > 0.1 * e[ip]))
    ref = ip if align == "peak" else io
    if fade_out:
        n = x.shape[1]
        x = x * np.interp(np.arange(n) / SR, [0, max(0.0, n / SR - fade_out), n / SR], [1, 1, 0])
    a = ns(t) - ref
    g = dbg(gain_db)
    lg, rg = np.cos((pan + 1) * np.pi / 4) * np.sqrt(2), np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
    s0, s1 = max(0, a), min(N, a + x.shape[1])
    if s1 <= s0:
        return
    seg = x[:, s0 - a:s1 - a]
    sfx[0, s0:s1] += seg[0] * g * min(1.0, lg)
    sfx[1, s0:s1] += seg[1] * g * min(1.0, rg)
    CUES.append((t, gain_db, name, cue or name))


print("sfx ...", flush=True)
# SHOT 1 droplet tink (f60 = 2.000 s)
place("sfx_2605.wav", 1.93, -32, af="highpass=f=900", cue="droplet falls (air)")
place("sfx_3179.wav", 2.000, -9, cue="TINK: droplet hits the lid (water drop)")
place("sfx_2183.wav", 2.000, -15, pan=0.1, cue="TINK: metal ring of the lid (glass on metal)")
# SHOT 2 cold macro glide + mist (3-7 s)
place("sfx_1172.wav", 4.9, -23, af="lowpass=f=3500", trim=(3.0, 9.5), fade_out=1.6, cue="cold wind bed")
place("sfx_2834.wav", 3.6, -27, pan=-0.4, af="highpass=f=1800", cue="ice crackle 1 (ice into glass, HPF)")
place("sfx_2834.wav", 5.6, -25, pan=0.4, af="highpass=f=1800,asetrate=52800,aresample=48000", cue="ice crackle 2 (pitched up)")
# SHOT 3 tab opens (crack f234 = 7.80 s)
place("sfx_116.wav", 7.800, -8, cue="CAN OPENS: tab crack + PSSHT (food can quick opening)")
place("sfx_3181.wav", 8.05, -17, af="highpass=f=2500", trim=(0.2, 3.4), fade_out=1.4, cue="fizz / CO2 sparkle (foamy soda)")
# SHOT 4 charge (10-12 s)
place("sfx_2600.wav", 10.75, -17, pan=-0.3, cue="can charges up (electric static power up)")
place("sfx_2593.wav", 11.15, -18, pan=0.3, cue="can vibration buzz")
place("sfx_2596.wav", 11.55, -15, pan=0.5, cue="light-streak charge (electric whoosh)")
place("sfx_790.wav", 11.99, -11, cue="RISER into the drop (cinematic trailer riser)")
for k, g in [(-4, -14), (-3, -13), (-2, -12), (-1.5, -11.5), (-1, -11), (-0.75, -10.5), (-0.5, -10)]:
    place("sfx_490.wav", bt(k), g, align="onset", cue=f"heartbeat (beat {k})")
# SHOT 5 SONIC BOOM on the drop (f361)
place("sfx_788.mp3", T_DROP, -9, align="onset", cue="SONIC BOOM body + sub (big cinematic impact)")
place("sfx_2599.wav", T_DROP, -12, align="onset", cue="SONIC BOOM crack (electric shockwave impact)")
place("sfx_2782.wav", T_DROP, -11, align="onset", cue="SONIC BOOM blast (epic impact afar)")
place("sfx_1311.wav", 12.25, -15, pan=0.3, cue="droplets explode outward (water splash)")
place("sfx_1714.wav", 12.75, -11, cue="can launches upward (fast rocket whoosh)")
# SHOT 6 spiral + liquid helix + ice/citrus (16-22 s)
place("sfx_1489.wav", 16.45, -10, pan=-0.6, cue="whoosh 1 (air woosh)")
place("sfx_1492.wav", 17.60, -8, pan=0.6, cue="whoosh 2 (fast transition)")
place("sfx_1198.wav", 18.25, -7, cue="orange liquid helix wraps the can (sea water splash)")
place("sfx_1493.wav", 18.95, -7, pan=-0.3, cue="whoosh 3 (swirling)")
place("sfx_2836.wav", 19.30, -12, pan=0.5, cue="ice clink (glasses clinking)")
place("sfx_2604.wav", 20.10, -10, pan=0.4, cue="whoosh 4 (deep air woosh)")
place("sfx_2936.wav", 20.55, -14, pan=-0.5, cue="ice clink (wine glass)")
place("sfx_1481.wav", 21.05, -11, pan=-0.4, cue="whoosh 5 (cinematic swoosh)")
# SHOT 7 ice shatter (f700 = 23.333 s)
place("sfx_2604.wav", 23.31, -9, af="areverse", cue="reverse suck-in before the shatter (reversed deep woosh)")
place("sfx_759.wav", 23.333, -11, align="onset", cue="ICE SHATTER (glass break + thud)")
place("sfx_1693.wav", 23.333, -14, align="onset", pan=0.2, cue="ICE SHATTER layer (shatter shot)")
place("sfx_781.wav", 23.333, -14, align="onset", cue="shatter low body (cinematic impact waves)")
place("sfx_3108.wav", 24.45, -21, pan=-0.5, cue="drifting shard tinkle (crystal chime)")
place("sfx_866.wav", 25.30, -23, pan=0.5, cue="drifting shard tinkle (sparkle)")
# SHOT 8 beat cuts: one hit per cut on the grid, every 2 beats from beat 32
hits = [("sfx_2766.wav", -7, 0.0, None, "logo macro: metallic shing"),
        ("sfx_2544.wav", -5, 0.3, None, "rim / lid macro: ting"),
        ("sfx_3155.wav", -8, -0.3, None, "liquid wave: splashy hit"),
        ("sfx_772.wav", -9, 0.0, None, "shockwave ring: whump"),
        ("sfx_1317.wav", -8, 0.2, None, "drip: plip"),
        ("sfx_2609.wav", -10, -0.2, None, "logo macro: resonating metal hit"),
        ("sfx_2544.wav", -6, 0.3, "asetrate=57600,aresample=48000", "rim / lid: ting (higher)")]
for i, (nm, g, pn, af, what) in enumerate(hits):
    place(nm, bt(32 + 2 * i), g, pan=pn, af=af, cue=f"beat cut {i + 1}/7 (grid beat {32 + 2 * i}): {what}")
# SHOT 9 liquid wave surf (f1000 = 33.333 s)
place("sfx_2806.wav", 33.40, -7, cue="BIG SPLASH: giant orange wave (cold water explosion)")
place("sfx_1306.wav", 33.333, -9, align="onset", pan=-0.2, cue="splash metal hit layer")
place("sfx_1180.wav", 33.42, -11, pan=0.2, cue="splash body (jump into water)")
place("sfx_2399.wav", 34.8, -25, trim=(4.0, 7.5), fade_out=1.2, cue="droplet rain from the splash")
place("sfx_1486.wav", 34.65, -10, cue="camera fly-through (tunnel reverb woosh)")
place("sfx_1484.wav", 35.85, -10, pan=0.5, cue="can surfs out (speeding swoosh)")
place("sfx_1311.wav", 36.45, -13, pan=-0.4, cue="crest spray (water splash)")
place("sfx_1482.wav", 39.95, -12, cue="downlifter into the breakdown (ending wind swoosh)")
# SHOT 10 landing on the podium (f1250 = 41.667 s)
place("sfx_3057.wav", 41.667, -9, align="onset", cue="HEAVY THUD: can lands (stomp impact)")
place("sfx_498.wav", 41.667, -10, align="onset", cue="landing sub (deep heartbeat impact)")
place("sfx_3158.wav", 41.69, -15, pan=0.15, cue="metallic clank of the can base (thin metal plate)")
place("sfx_3179.wav", 41.75, -16, pan=-0.2, cue="ripple on the wet podium (water drop)")
place("sfx_3083.wav", 42.55, -22, pan=0.4, cue="light sweep shimmer (magic sparkle)")
# SHOT 11 turntable (47-53 s)
place("sfx_1167.wav", 48.0, -27, af="lowpass=f=4000", cue="turntable air (wind passing, very low)")
place("sfx_866.wav", 48.5, -24, pan=-0.4, cue="highlight glint")
place("sfx_3108.wav", 50.2, -24, pan=0.4, cue="highlight glint (crystal chime)")
place("sfx_866.wav", 51.6, -24, pan=0.2, cue="highlight glint")
place("sfx_790.wav", 52.98, -12, cue="swell into the packshot (trailer riser)")
# SHOT 12 packshot (f1590 = 53.0 s)
place("sfx_788.mp3", 53.0, -9, align="onset", af="lowpass=f=900", cue="SOFT FINAL BOOM (big impact, low-passed)")
place("sfx_3108.wav", 53.4, -26, cue="cone glow tone (crystal chime, faint)")
# SHOT 13 end card (logo sting on the track's final hit, beat 96 = 57.033 s)
place("sfx_2900.wav", T_END_HIT, -9, cue="LOGO STING (movie logo intro impact, peak on the final hit)")
place("sfx_3108.wav", T_END_HIT + 0.02, -17, pan=0.2, cue="logo sting shimmer (crystal chime)")

# ------------------------------------------------------------------ mix: duck music under the big hits
duck = np.ones(N)
for t0, depth, hold in [(T_DROP, -5, 1.2), (23.333, -4, 0.8), (33.333, -4, 1.0), (41.667, -4, 0.7),
                        (T_END_HIT, -3, 0.8)]:
    d = dbg(depth)
    duck = np.minimum(duck, np.interp(t_all, [t0 - 0.01, t0, t0 + hold, t0 + hold + 0.8], [1, d, d, 1],
                                      left=1, right=1))
# vacuum: one beat-fraction of near-silence right before the boom (music + sfx tails)
vac = np.interp(t_all, [T_DROP - 0.06, T_DROP - 0.045, T_DROP - 0.004, T_DROP], [1, 0.05, 0.05, 1])
MUSIC_DB = -5.0


def follower(x, att=0.004, rel=0.22, hop=48):
    """Peak envelope (dB) with fast attack / slow release, computed on 1 ms hops."""
    m = np.abs(x).max(axis=0)
    n = len(m) // hop
    pk = m[:n * hop].reshape(n, hop).max(axis=1)
    a, r = np.exp(-1 / (att * SR / hop)), np.exp(-1 / (rel * SR / hop))
    out = np.empty(n)
    v = 0.0
    for i, p in enumerate(pk):
        v = a * v + (1 - a) * p if p > v else r * v + (1 - r) * p
        out[i] = v
    return np.repeat(20 * np.log10(out + 1e-9), hop)[:x.shape[1]].tolist() + [-180.0] * (x.shape[1] - n * hop)


# sidechain: every SFX pushes the music down (up to 6 dB) so hits sit on top of a dense track
sc_db = np.array(follower(sfx))
sc_red = -np.clip((sc_db - (-26.0)) * 0.45, 0.0, 6.0)
sidechain = dbg(sc_red)
from dsp import fftconv_same, limiter, measure, true_peak_env  # noqa: E402,F401


# ------------------------------------------------------------------ optional voice-over (MAC_VO=1)
# Female VO (ElevenLabs "Lily", via vidIQ), one file per line in anim/audio/vo_lily/vo_NN.mp3.
# Each line's measured speech onset lands on its time; nothing is spoken over the boom (12-16 s), the shatter,
# the landing thud or the logo sting. Music ducks up to 7 dB and the SFX bus 3 dB under the voice.
VO = os.environ.get("MAC_VO") == "1"
VO_DIR = os.path.join(HERE, "vo_lily")
VO_LINES = [  # (speech onset s, file, text, tempo)
    (3.50, "vo_00", "Some moments wait.", 1.0),
    (8.60, "vo_01", "This one doesn't.", 1.0),          # after the PSSHT (7.8 s)
    (10.50, "vo_02", "Ready?", 1.0),                     # charge, before the riser
    (17.00, "vo_03", "Every drop, on purpose.", 1.0),    # helix
    (24.60, "vo_04", "Cold that cuts through.", 1.0),    # after the shatter (23.3 s)
    (bt(34) - 0.03, "vo_05", "Ice-cold citrus.", 1.0),   # with on-screen claim 1 (f839)
    (bt(40) - 0.03, "vo_06", "Electric orange finish.", 1.0),  # with claim 2 (f924)
    (bt(48) - 0.02, "vo_07", "Break through.", 1.0),     # BREAK on beat 48 (f1036)
    (42.30, "vo_08", "Made for the ones who move first.", 1.0),  # after the landing thud (41.67 s)
    (47.50, "vo_09", "Pearl outside. Citrus inside.", 1.0),      # turntable
    (bt(88) + 0.06, "vo_10", "Break the barrier.", 1.0),  # with the tagline (f1598)
    (T_END_HIT + 0.12, "vo_11", "MAC Energy.", 1.08),     # just after the logo sting hit
    (58.75, "vo_12", "Coming soon.", 1.08),
]
VO_DB = float(os.environ.get("MAC_VO_DB", "0"))
vo = np.zeros((2, N))
VO_SPANS = []
if VO:
    print("voice-over ...", flush=True)
    for t, fn, text, tempo in VO_LINES:
        af = ("highpass=f=90,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=4200:t=q:w=1.2:g=2,"
              "acompressor=threshold=0.08:ratio=3:attack=4:release=90:makeup=1.5")
        if tempo != 1.0:
            af = f"atempo={tempo}," + af
        cmd = ["ffmpeg", "-v", "error", "-i", os.path.join(VO_DIR, fn + ".mp3"), "-af", af,
               "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
        x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()
        e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, "same"))
        on = np.where(e > e.max() * dbg(-35))[0]
        i0, i1 = int(on[0]), int(on[-1])
        rms = np.sqrt(np.mean(x[i0:i1] ** 2))
        x = x * (dbg(-20.0) / rms)                       # every line at the same speech RMS (-20 dBFS)
        f = ns(0.004)
        x[:f] *= np.linspace(0, 1, f)
        x[-ns(0.03):] *= np.linspace(1, 0, ns(0.03))
        a = ns(t) - i0
        b = min(N, a + len(x))
        VO_SPANS.append([t, t + (i1 - i0) / SR, text, a, x[:b - a], 0.0])
        vo[:, a:b] += x[:b - a]
    vo_env = np.array(follower(vo, att=0.03, rel=0.35))
    vo_env = np.r_[vo_env[ns(0.08):], np.full(ns(0.08), -180.0)]    # duck starts 80 ms before the word
    amt = np.clip((vo_env + 46.0) / 14.0, 0.0, 1.0)
    vo_mus, vo_sfx = dbg(-7.0 * amt), dbg(-3.0 * amt)
else:
    vo_mus = vo_sfx = np.ones(N)

bed = music * dbg(MUSIC_DB) * duck * vac * sidechain * vo_mus + sfx * vac * vo_sfx
VO_OVER = float(os.environ.get("MAC_VO_OVER", "9"))   # target: speech this many dB over the (ducked) bed
if VO:
    # ride each line to the target over the bed it sits on (within -8 / +6 dB of the common level)
    vo = np.zeros((2, N))
    bed_dip = np.zeros(N)
    for sp in VO_SPANS:
        t0, t1, text, a, x, _ = sp
        r = (10 * np.log10(np.mean(x[:ns(t1 - t0)] ** 2) + 1e-12)
             - 10 * np.log10(np.mean(bed[:, ns(t0):ns(t1)] ** 2) + 1e-12))
        need = VO_OVER - r
        g = float(np.clip(need, -8.0, 2.0)) + VO_DB       # raise the voice at most 2 dB ...
        extra = float(np.clip(need - 2.0, 0.0, 6.0))      # ... and duck the bed for the rest
        if extra > 0:
            bed_dip[ns(t0 - 0.08):ns(t1 + 0.12)] = np.minimum(bed_dip[ns(t0 - 0.08):ns(t1 + 0.12)], -extra)
        xl, _ = limiter(x[None, :] * dbg(g), -20.0 + g + VO_DB + 10.0)   # speech crest <= 10 dB over its RMS
        sp[5] = r + g - VO_DB + extra
        vo[:, a:a + len(x)] += xl[0]
        print(f"  VO {t0:6.2f}-{t1:5.2f} s  voice {g:+5.1f} dB, bed {-extra:+5.1f} dB -> {sp[5]:+5.1f} dB over bed  {text}")
    VO_SPANS = [(a, b, tx) for a, b, tx, *_ in VO_SPANS]
    k = np.hanning(ns(0.16))
    bed = bed * dbg(fftconv_same(bed_dip, k / k.sum()))   # smooth 80 ms ramps in and out
master = bed + vo
mus_bus = music * dbg(MUSIC_DB) * duck * vac * sidechain
if VO:
    OUT_WAV = os.path.join(HERE, "mac_audio_v3_vo.wav")
    OUT_CUE = os.path.join(HERE, "cue_sheet_v3_vo.txt")


def _rms_db(x, a, b):
    return 10 * np.log10(np.mean(x[:, ns(a):ns(b)] ** 2) + 1e-12)


RATIO = {t: _rms_db(sfx, t - 0.01, t + 0.15) - _rms_db(mus_bus, t - 0.01, t + 0.15) for t, *_ in CUES}
master[:, ns(59.95):] = 0.0


# ------------------------------------------------------------------ limiter + loudness loop
print("loudness / limiter ...", flush=True)
I0, _, _ = measure(master)
gain_db = TARGET_LUFS - I0
ceil = TP_TARGET - 0.4
for it in range(8):
    y, gr = limiter(master * dbg(gain_db), ceil)
    I, LRA, TP = measure(y)
    print(f"  pass {it}: gain {gain_db:+.2f} dB ceil {ceil:.2f} max GR {gr:.2f} dB -> I {I:.2f} LUFS, TP {TP:.2f} dBTP")
    ok_i, ok_tp = abs(I - TARGET_LUFS) <= 0.1, TP <= TP_TARGET
    if ok_i and ok_tp:
        break
    if not ok_tp:
        ceil -= (TP - TP_TARGET) + 0.1
    if not ok_i:
        gain_db += TARGET_LUFS - I
y[:, ns(59.95):] = 0.0
gdb = 20 * np.log10(limiter.last_gain + 1e-12)
hot = [f"{s}s {gdb[ns(s):ns(s + 1)].min():.1f} dB" for s in range(60) if gdb[ns(s):ns(s + 1)].min() < -1.0]
print("  limiter GR > 1 dB:", ", ".join(hot) or "none")


def write_wav24(path, x):
    x = np.clip(x, -1.0, 1.0 - 1.0 / 8388608)
    i = np.ascontiguousarray(np.round(x.T * 8388607).astype("<i4"))
    b = i.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(b)


write_wav24(OUT_WAV, y)
I, LRA, TP = measure(y)

L = [f"MAC Energy 60 s - AUDIO {'v3 cue sheet (Mixkit + female VO, Lily)' if VO else 'v2 cue sheet (Mixkit assets only, no VO)'}",
     f"File: {os.path.basename(OUT_WAV)} | 48 kHz stereo 24-bit | {N} samples = {N / SR:.3f} s | 30 fps (1800 frames)",
     "Music: Mixkit 'Karma' by Michael Ramir C. (128.00 BPM). Drop downbeat on f361 (12.033 s).",
     f"  A ad 0.000-{A_END:.3f} s = track {OFF_A:.3f}-{OFF_A + A_END:.3f} s (intro low-passed until the riser)",
     f"  B ad {A_END:.3f}-{B_END:.3f} s = track 67.588-{67.588 + B_END - A_END:.3f} s (breakdown bars 36-43)",
     f"  C ad {B_END:.3f}-60.000 s = track {120.088 - (T_END_HIT - B_END):.3f}- s (last bar, final hit at {T_END_HIT:.3f} s)",
     f"Measured (ffmpeg ebur128 peak=true): Integrated {I:.1f} LUFS | LRA {LRA:.1f} LU | True peak {TP:.1f} dBTP",
     f"Limiter: {('max GR > 1 dB at ' + ', '.join(hot)) if hot else 'max GR under 1 dB everywhere'}",
     "Gain = level of the peak-normalised Mixkit file in the SFX bus (dB), before the master gain.",
     "S/M = SFX bus RMS over the (ducked) music RMS in the first 150 ms of the cue, dB (how far the sound rides over the music).", "",
     f"{'time':>9}  {'frame':>7}  {'gain':>5}  {'S/M':>5}  sound (Mixkit file)", "-" * 100]
for t, g, nm, c in sorted(CUES):
    L.append(f"{int(t // 60)}:{t % 60:06.3f}  f{t * FPS:6.1f}  {g:5.0f}  {RATIO[t]:+5.1f}  {c}  [{nm}]")
if VO:
    L += ["", "Voice-over (ElevenLabs 'Lily', British female, via vidIQ; speech onset -> end)"]
    L += [f"{int(a // 60)}:{a % 60:06.3f}  f{a * FPS:6.1f}  -> {b:6.2f} s  \"{tx}\"" for a, b, tx in VO_SPANS]
L += ["", "Notes",
      ("- VO: music ducks up to 7 dB and the SFX bus up to 3 dB under the voice (80 ms pre-roll, 350 ms release)."
       if VO else "- No voice-over and no VO text (client decision). No ducking slots."),
      "- Beat cuts (shot 8) on grid beats 32-44: frames " + ", ".join(f"{bt(32 + 2 * i) * FPS:.1f}" for i in range(7)),
      "- Sidechain: the music dips up to 6 dB under every SFX (threshold -26 dBFS, ratio 0.45 dB/dB).",
      "- Music ducks 3-5 dB under the boom, shatter, splash, landing and logo sting.",
      "- Mixkit Free License: free for commercial video use, no attribution; raw files are not redistributed (not in git)."]
open(OUT_CUE, "w").write("\n".join(L) + "\n")
print(f"WROTE {OUT_WAV}\n  I {I:.2f} LUFS  LRA {LRA:.1f}  TP {TP:.2f} dBTP")
