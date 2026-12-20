"""QC of a finished delivery MP4: format, loudness, and an every-frame diff sweep.

python3 anim/qc_final.py renders/final/MAC_60s_16x9.mp4 [--cuts 90 210 ...] [--json out.json]

Checks
  format   : codec, size, fps, frame count, duration, pixel format, colour tags, audio rate/channels
  loudness : integrated LUFS, LRA, true peak (ffmpeg ebur128, peak=true); target -14 LUFS (+-1), TP <= -1.5 dBTP
  frames   : EVERY frame is decoded (64x36 luma for the diff, 192x108 for blank detection) and checked for
             near-blank frames (luma stddev < 4), black/white flashes (mean < 8 or > 247),
             sudden jumps inside a shot (frame diff > 6x the local median and > 12/255, not within 1 frame of a cut),
             frozen runs (>= 8 identical frames in a row where the shot moves).
"""
import argparse
import json
import re
import subprocess

import numpy as np

CUTS_60 = [90, 210, 300, 360, 480, 660, 810, 990, 1200, 1410, 1590, 1710,
           811, 839, 867, 895, 924, 980]   # shot 8 = 6 camera set-ups cut on the beat (anim/shots/s08.py)


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-count_frames", "-of", "json",
                        path], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def loudness(path):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-filter_complex",
                          "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    summ = err[err.rindex("Summary:"):]
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+|-inf)", summ).group(1).replace("-inf", "-999"))
    return dict(I=g("I"), LRA=g("LRA"), TP=g("Peak"))


def frames(path, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}:flags=area,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4")
    ap.add_argument("--cuts", type=int, nargs="*", default=None)
    ap.add_argument("--json")
    a = ap.parse_args()
    info = probe(a.mp4)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    au = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    num, den = map(int, v["r_frame_rate"].split("/"))
    fmt = dict(codec=v["codec_name"], profile=v.get("profile"), size=f"{v['width']}x{v['height']}", fps=num / den,
               frames=int(v["nb_read_frames"]), duration=float(info["format"]["duration"]), pix_fmt=v["pix_fmt"],
               color=f"{v.get('color_space')}/{v.get('color_primaries')}/{v.get('color_transfer')}",
               audio=(f"{au['codec_name']} {au['sample_rate']} Hz {au['channels']} ch" if au else None),
               bitrate_kbps=round(int(info["format"]["bit_rate"]) / 1000))
    loud = loudness(a.mp4) if au else None
    small = frames(a.mp4, 64, 36)
    blank_src = frames(a.mp4, 192, 108)
    n = len(small)
    cuts = a.cuts if a.cuts is not None else (CUTS_60 if n == 1800 else [])
    sd = blank_src.reshape(n, -1).std(1)
    mean = blank_src.reshape(n, -1).mean(1)
    diff = np.r_[0, np.abs(np.diff(small, axis=0)).mean((1, 2))]
    near_cut = lambda f: any(abs(f - c) <= 1 for c in cuts)
    jumps = []
    for f in range(1, n):
        lo, hi = max(1, f - 7), min(n, f + 8)
        med = float(np.median(np.r_[diff[lo:f], diff[f + 1:hi]])) if hi - lo > 1 else 0.0
        if diff[f] > 12 and diff[f] > 6 * max(med, 0.5) and not near_cut(f):
            jumps.append(dict(frame=f, diff=round(float(diff[f]), 1), local_median=round(med, 2)))
    frozen, run = [], 0
    for f in range(1, n + 1):
        if f < n and diff[f] < 0.05:
            run += 1
        else:
            if run >= 8:
                frozen.append(dict(start=f - run - 1, end=f - 1, length=run + 1))
            run = 0
    res = dict(file=a.mp4, format=fmt, loudness=loud,
               near_blank=[int(f) for f in np.where(sd < 4)[0]],
               flashes=[int(f) for f in np.where((mean < 8) | (mean > 247))[0]],
               jumps_inside_shots=jumps, frozen_runs=frozen,
               diff_stats=dict(median=round(float(np.median(diff[1:])), 2), p99=round(float(np.percentile(diff[1:], 99)), 2),
                               max=round(float(diff.max()), 1), max_at=int(diff.argmax())),
               luma_sd_min=round(float(sd.min()), 1), luma_sd_min_at=int(sd.argmin()))
    ok = dict(
        loudness=bool(loud and abs(loud["I"] + 14) <= 1.0 and loud["TP"] <= -1.5),
        frames=not res["near_blank"] and not res["flashes"],
        jumps=not jumps)
    res["pass"] = ok
    print(json.dumps(res, indent=1))
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
