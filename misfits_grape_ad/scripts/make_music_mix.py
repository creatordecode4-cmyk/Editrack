"""Lay the Mixkit music track under the effects track and mux it with the master.

Needs work/mixkit_music/492.mp3 (scripts/fetch_mixkit.py) and output/sfx.wav (scripts/make_sfx_mixkit.py).
The track ("Sense", 120.00 BPM) is not time-stretched or re-pitched. Every shot cut in the film is on a whole
second, so with the track's beat grid lined up every cut lands on a beat:
  film 0.0 - 3.0 s    quiet intro under the hook
  film 3.0 s          the beat enters on the cut to the grape rain
  film 19.0 - 23.0 s  the track's own breakdown; its pick-up carries the can crack (22.79 s), beat back on the crown
  film 27.0 - 31.0 s  low-passed while the picture is inside the liquid
  film 31.0 - 36.0 s  the track's real last bar and ring-out, so the music ends instead of fading
Output: output/music_sfx.wav and output/ad_with_music.mp4.   Usage: python3 scripts/make_music_mix.py
With --vo the voice-over (output/vo.wav) goes on top, the music and effects dip 6 dB while she speaks, and the
outputs are output/vo_music_sfx.wav and output/ad_with_vo.mp4.
"""
import os, json, wave, subprocess, argparse
import numpy as np

_ap = argparse.ArgumentParser()
_ap.add_argument('--vo', action='store_true', help='also add output/vo.wav (scripts/make_vo.py) and duck the bed under it')
ARGS = _ap.parse_args()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
SR, FPS, TOTAL = 48000, 24, 912
N = int(SR * TOTAL / FPS)
BEAT0, BEAT = 0.46, 0.5            # first beat of the track and beat length (120.00 BPM), measured
OFFSET = 16.46 - 3.0               # track time = film time + OFFSET: the drop (16.46 s) sits on the shot 2 cut
END_BAR = 92.46                    # start of the track's final 8 beats (followed by its ring-out)
SPLICE = 31.0                      # film time of the jump to the final bar (cut to shot 8, same place in the loop)
MUSIC_RMS_DB = -22.0               # level of the full-beat sections before mastering
TARGET_LUFS = -16.0


def decode(path):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)


def lowpass(x, hi, slope=0.3):
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (f / hi) ** (2 / slope))[:, None], n=len(x), axis=0)


def xfade_gain(t0, t1, ramp):
    """1 inside [t0, t1] (film seconds), 0 outside, with linear ramps."""
    t = np.arange(N) / SR
    return np.clip((t - t0) / ramp + 0.5, 0, 1) * np.clip((t1 - t) / ramp + 0.5, 0, 1)


mp = P('work', 'mixkit_music', '492.mp3')
if not os.path.exists(mp):
    raise SystemExit('missing %s - run: python3 scripts/fetch_mixkit.py' % mp)
trk = decode(mp)
with wave.open(P('output', 'sfx.wav')) as w:
    sfx = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2) / 32768.0
sfx = sfx[:N]

# ---- edit: straight run up to the splice, then the track's own ending
music = np.zeros((N, 2))
a = int(OFFSET * SR); ns = int(SPLICE * SR)
music[:ns] = trk[a:a + ns]
tail = trk[int(END_BAR * SR):]
k = int(0.012 * SR)                                              # 12 ms crossfade on the bar line
head = trk[a + ns - k:a + ns + 0]                                # what the first run would have played into the join
pre = trk[int(END_BAR * SR) - k:int(END_BAR * SR)]
music[ns - k:ns] = head * np.linspace(1, 0, k)[:, None] + pre * np.linspace(0, 1, k)[:, None]
n2 = min(len(tail), N - ns); music[ns:ns + n2] = tail[:n2]
_e = np.abs(music).max(1); end_t = (np.nonzero(_e > 0.02 * _e.max())[0][-1] + 1) / SR   # where the ring-out is gone

# ---- level: full-beat reference section = film 3.0 - 19.0 s
ref = music[int(3.0 * SR):int(19.0 * SR)]
music *= 10 ** (MUSIC_RMS_DB / 20) / np.sqrt((ref ** 2).mean())
# inside the liquid (shot 7) the music is heard through it
uw = xfade_gain(27.0, 31.0, 0.08)[:, None]
music = music * (1 - uw) + lowpass(music, 420.0) * 0.9 * uw
# duck a little under the three hero hits so they read
ev = json.load(open(P('sound_events.json')))['events']
duck = np.ones(N)
for d in ev:
    if d['cue'] in ('snap_hit', 'tab_crack', 'landing_thud'):
        t0 = (d['frame'] - 1) / FPS; t = np.arange(N) / SR - t0
        g = np.where(t < -0.03, 0.0, np.where(t < 0, (t + 0.03) / 0.03, np.exp(-np.maximum(t, 0) / 0.35)))
        duck = np.minimum(duck, 1 - 0.36 * g)                    # about -3.9 dB at the hit, back in ~0.7 s
music *= duck[:, None]
music[:int(0.05 * SR)] *= np.linspace(0, 1, int(0.05 * SR))[:, None]

mix = sfx + music
if ARGS.vo:
    with wave.open(P('output', 'vo.wav')) as w:
        vo = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2)[:N] / 32768.0
    def smooth(x, k):                                             # moving average, same result as a box convolution
        c = np.cumsum(np.concatenate([np.zeros(k // 2 + 1), x, np.zeros(k)]))
        return (c[k:k + len(x)] - c[:len(x)]) / k
    e = np.abs(vo).max(1); k = int(0.12 * SR)
    e = smooth((e > 0.02 * e.max()).astype(float), k)             # 1 while she speaks
    k2 = int(0.25 * SR); e = smooth(np.clip(e * 3, 0, 1), k2)     # slow, click-free ramps
    bed_gain = 1 - 0.5 * np.clip(e, 0, 1)                                           # -6 dB under the voice
    vo_gain = 10 ** (-15.5 / 20) / np.sqrt((vo[np.abs(vo).max(1) > 0.02] ** 2).mean())
    sp = np.abs(vo).max(1) > 0.02 * np.abs(vo).max()
    db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12)
    print('while she speaks: voice %.1f dB, ducked music+effects %.1f dB (voice %.1f dB above the bed)' %
          (db(vo[sp] * vo_gain), db((mix * bed_gain[:, None])[sp]), db(vo[sp] * vo_gain) - db((mix * bed_gain[:, None])[sp])))
    mix = mix * bed_gain[:, None] + vo * vo_gain
fo = int(12 / FPS * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]


def write(x, path):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def lufs(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)
    txt = r.stderr[r.stderr.rfind('Summary:'):]
    I = float(txt.split('I:')[1].split('LUFS')[0]); pk = float(txt.split('Peak:')[1].split('dBFS')[0])
    return I, pk


out = P('output', 'vo_music_sfx.wav' if ARGS.vo else 'music_sfx.wav')
write(mix * 0.5, out)                                            # headroom for the measurement pass
I, pk = lufs(out)
gain = 10 ** ((TARGET_LUFS - I) / 20) * 0.5
m = mix * gain
lim = 10 ** (-2.0 / 20)                                          # soft limiter: unity gain when quiet, ceiling -2 dBFS
m = lim * np.tanh(m / lim)
write(m, out)
I, pk = lufs(out)
print('wrote %s  %.3f s, %.1f LUFS, true peak %.1f dBFS, music ends at %.2f s' % (os.path.relpath(out, ROOT), N / SR, I, pk, end_t))
master = P('output', 'misfits_grape_ad_1080p.mp4')
if os.path.exists(master):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', master, '-i', out, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k',
                    '-shortest', '-movflags', '+faststart', P('output', 'ad_with_vo.mp4' if ARGS.vo else 'ad_with_music.mp4')], check=True)
    print('wrote output/%s' % ('ad_with_vo.mp4' if ARGS.vo else 'ad_with_music.mp4'))
