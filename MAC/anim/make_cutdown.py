"""15 s cutdown from the finished 60 s master (shots 1, 3, 5, 6, 12).

python3 anim/make_cutdown.py [--src renders/final/MAC_60s_16x9_master.mp4] [--out renders/final/MAC_15s_cutdown.mp4]

Every cut sits on the 128 BPM beat grid of the music (beat 0 = drop, f361), so the music keeps its pulse across
the jumps. The video is cut on whole frames; each audio edge gets a 6 ms fade (no clicks); the last 0.4 s fades out.
The picture is taken from the graded 60 s master unchanged (same MG copy, grade and lens finish).
Loudness is matched to -14 LUFS, true peak <= -1.5 dBTP (two-pass loudnorm, linear mode).
"""
import argparse
import json
import os
import subprocess
import sys

FPS = 30
BEAT_F = 30 * 60 / 128


def beat(k):
    return int(round(361 + k * BEAT_F))


# (shot, first beat, last beat): in = beat(first), out = beat(last) (exclusive)
SEGMENTS = [
    (1, -24, -20),    # droplet falls and TINKs on the lid (f60)
    (3, -10, -5),     # tab cracks open + PSSHT (f234)
    (5, 0, 8),        # SONIC BOOM on the drop (f361), can launches
    (6, 9, 16),       # spiral + orange helix wraps the can
    (12, 88, 96),     # packshot + tagline (ends on the last frame of shot 12)
]
VENC = ["-c:v", "libx264", "-preset", "medium", "-profile:v", "high", "-crf", "17", "-maxrate", "10M",
        "-bufsize", "20M", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
        "-color_trc", "bt709"]
SHOT_RANGE = {1: (0, 90), 3: (210, 300), 5: (360, 480), 6: (480, 660), 12: (1590, 1710)}


def segments():
    out = []
    for sid, b0, b1 in SEGMENTS:
        lo, hi = SHOT_RANGE[sid]
        f0, f1 = max(beat(b0), lo), min(beat(b1), hi)
        out.append((sid, f0, f1))
    return out


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.path.join(root, "renders", "final", "MAC_60s_16x9_master.mp4"))
    ap.add_argument("--out", default=os.path.join(root, "renders", "final", "MAC_15s_cutdown.mp4"))
    ap.add_argument("--vo", action="store_true", help="add the female VO (lines in anim/audio/mix_vo_cutdown.py); --src = the no-VO master")
    a = ap.parse_args()
    segs = segments()
    n = sum(f1 - f0 for _, f0, f1 in segs)
    parts, labels = [], []
    for i, (sid, f0, f1) in enumerate(segs):
        t0, t1 = f0 / FPS, f1 / FPS
        d = t1 - t0
        parts.append(f"[0:v]trim=start_frame={f0}:end_frame={f1},setpts=PTS-STARTPTS[v{i}]")
        parts.append(f"[0:a]atrim=start={t0:.6f}:end={t1:.6f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d=0.006,afade=t=out:st={d - 0.006:.6f}:d=0.006[a{i}]")
        labels.append(f"[v{i}][a{i}]")
        print(f"  shot {sid:2d}: f{f0}-f{f1 - 1} ({f1 - f0} frames)")
    total = n / FPS
    graph = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(segs)}:v=1:a=1[v][ac];" \
        f"[ac]afade=t=out:st={total - 0.4:.6f}:d=0.4[af]"
    if a.vo:                    # numpy VO mix (anim/audio/mix_vo_cutdown.py) on the cut no-VO bed
        tmp = os.path.join(os.path.dirname(a.out), "_cut_bed.wav")
        vo_wav = os.path.join(os.path.dirname(a.out), "_cut_vo.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.src, "-filter_complex", graph + ";[v]nullsink",
                        "-map", "[af]", "-c:a", "pcm_f32le", "-ar", "48000", tmp], check=True)
        subprocess.run([sys.executable, os.path.join(root, "anim", "audio", "mix_vo_cutdown.py"), tmp, vo_wav],
                       check=True)
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.src, "-i", vo_wav, "-filter_complex",
               graph + ";[af]anullsink", "-map", "[v]", "-map", "1:a", *VENC,
               "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-r", str(FPS), "-movflags", "+faststart", a.out]
        subprocess.run(cmd, check=True)
        os.remove(tmp)
        os.remove(vo_wav)
        print(f"WROTE {a.out}  {n} frames = {total:.2f} s  (with VO)")
        return
    # pass 1: measure loudness of the cut audio
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", a.src, "-filter_complex",
                           graph + ";[v]nullsink;[af]loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json[ln]",
                           "-map", "[ln]", "-f", "null", "-"], capture_output=True, text=True).stderr
    if "}" not in meas:
        raise SystemExit("loudness pass failed:\n" + meas[-2000:])
    js = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.src, "-filter_complex",
           graph + f";[af]{ln},aresample=48000[ao]", "-map", "[v]", "-map", "[ao]",
           *VENC, "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-r", str(FPS), "-movflags", "+faststart", a.out]
    subprocess.run(cmd, check=True)
    print(f"WROTE {a.out}  {n} frames = {total:.2f} s  (input loudness {js['input_i']} LUFS)")


if __name__ == "__main__":
    main()
