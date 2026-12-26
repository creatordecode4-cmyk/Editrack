"""Recorded sound effects for the ad, from Mixkit (Mixkit Sound Effects Free License: free in commercial ads; the raw files may not be passed on,
so they are NOT in this repo). Download each one by hand from https://mixkit.co/free-sound-effects/ and save it as <dir>/<id>.wav.
Used by: python 06_sound.py <out_dir> [vo.wav] --mixkit <dir>"""
import os, subprocess
import numpy as np
SR = 48000; T = 40.0; N = int(SR*T); t_ = np.arange(N)/SR
USED = {1238: "Windy humming forest with birds", 1210: "Forest birds ambience", 2433: "Birds chirping in the jungle", 2427: "Breeze through the trees",
        1926: "Bee buzz", 42: "Big bee hard flying sound",
        3000: "Liquid bubble", 1317: "Water bubble", 3179: "Water drop splashes in cave", 2445: "Volcano lava bubble", 3017: "Ocean game movement water air tank bubbles",
        2604: "Deep air woosh", 1469: "Flying fast swoosh", 2630: "Terror sweep of darkness", 2623: "Ghostly whoosh passing", 563: "Drum deep impact", 2605: "Quick air woosh", 2607: "Fast air woosh", 1489: "Air woosh", 1474: "Transition windy swoosh",
        2936: "Wine glass clink", 2836: "Glasses clinking", 1530: "Paper slide", 2380: "Paper quick movement", 2384: "Paper quick slice", 1104: "Page turn single",
        1809: "Spice jar open", 2858: "Gear metallic lock sound", 3148: "Set down jelly jar", 751: "Falling on tree leaves", 2430: "Dry leaves rustling", 2428: "Dry leaves sound"}


def build(folder, filt, pan, add, reverb):
    """Returns ambience, bee and effects buses (N x 2)."""
    cache = {}

    def load(i, start=0, dur=None):
        k = (i, start, dur)
        if k not in cache:
            c = ["ffmpeg", "-v", "error", "-ss", str(start)]+(["-t", str(dur)] if dur else [])+["-i", os.path.join(folder, f"{i}.wav"), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
            cache[k] = np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, "<f4").reshape(-1, 2).astype(float)
        return cache[k]

    def clip(i, a=0, b=None, rate=1.0, lo=45, hi=None, fade=.02):
        """Part a-b of a sound in mono, re-pitched, cleaned, levelled so its loudest 20 ms has RMS 1. Returns samples and the time of that peak."""
        x = load(i).mean(1)[int(a*SR):int(b*SR) if b else None]
        if rate != 1: x = np.interp(np.arange(0, len(x)-1, rate), np.arange(len(x)), x)
        x = filt(x, lo, hi); n = min(len(x)//2, int(fade*SR)); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
        w = int(.02*SR); e = np.sqrt(np.maximum(0, np.convolve(x*x, np.ones(w)/w, "same"))); return x/e.max(), e.argmax()/SR

    fx = np.zeros((N, 2)); bz = np.zeros((N, 2))

    def A(i, at, g, p=0, bus=None, **k):
        """Put the sound's loudest moment at film time `at`. p: pan, or (from, to) for a moving sound."""
        x, pk = clip(i, **k); add(fx if bus is None else bus, pan(x, np.linspace(*p, len(x)) if isinstance(p, tuple) else p), at-pk, g)

    # ---- ambience: one real forest bed, closer birds, a breeze when we come out into the clearing
    bed = load(1238, 12, 40.5)[:N]; amb = filt(bed/np.sqrt((bed**2).mean()), 110, 9000)*.013
    b2 = load(1210, 30, 40.5)[:N]; amb += filt(b2/np.sqrt((b2**2).mean()), 500)*.0050
    br, _ = clip(2427, 2, 13.5, lo=150, hi=8000, fade=1.8); add(amb, pan(br, np.linspace(-.5, .5, len(br))), 28.8, .020)
    bd, _ = clip(2433, .1, 6.2, fade=.3); add(amb, pan(bd, .5), 14.6, .016); add(amb, pan(bd, -.5), 35.4, .014)

    w = int(.25*SR); e = np.sqrt(np.convolve((amb**2).mean(1), np.ones(w)/w, "same"))+1e-6; amb *= np.minimum(1, (.016/e)**.75)[:, None]      # no single bird jumps out of the bed
    # ---- bee (4.5-9.3 s): real buzz, looped with cross-fades; level, pitch and side follow her flight; big fly-bys on entry and exit
    src = filt(load(1926).mean(1)[int(.75*SR):int(2.45*SR)], 110, 9000); w = int(.25*SR); f = np.sqrt(np.linspace(0, 1, w)); loop = src[w:].copy(); loop[-w:] = loop[-w:]*f[::-1]+src[:w]*f; loop /= np.sqrt((loop**2).mean())
    rate = np.interp(t_, [4.45, 5.0, 5.5, 6.7, 7.3, 8.0, 8.3, 8.8, 9.0, 9.3], [1.16, 1.10, 1.03, .98, .72, .75, 1.08, 1.20, 1.04, .82])
    buzz = np.interp(np.cumsum(rate) % len(loop), np.arange(len(loop)), loop)
    k = np.interp(t_, [4.45, 4.9, 5.3, 6.0, 6.65, 6.95, 7.35, 8.02, 8.2, 8.45, 8.85, 9.02, 9.35], [0, .75, .9, .62, .60, .30, 0, 0, .45, .7, 1.3, 1.0, 0])
    bz += pan(buzz*k*.046, np.interp(t_, [4.45, 5.3, 5.7, 6.7, 8.4, 8.8, 9.2], [.95, -.25, -.15, .25, .2, -.3, -.95]))
    A(42, 5.0, .050, (.95, -.3), bz, lo=100, rate=1.45); A(42, 8.93, .10, (.4, -1), bz, lo=100, rate=1.55)

    # ---- shot 1 and into the drop (cut at 4 s)
    A(3000, .42, .080, rate=1.1); A(2604, 3.88, .15, lo=70); A(1317, 3.96, .085, rate=.62); A(3000, 4.03, .075, rate=.7)
    # ---- whip after the bee (9 s), shadow walking past, silence at 11.8 s is cut in 06_sound.py
    A(1469, 9.0, .17, (.7, -.8)); A(2630, 10.7, .050, (-.5, .5), hi=1500, rate=1.25); A(2430, 9.95, .018, -.5); A(2428, 11.1, .020, .4)
    # ---- stripes close and open (14 s), honey ribbon turns, jar complete
    A(2623, 13.88, .11, (-.6, .4), rate=1.35); A(563, 14.02, .62, lo=32)
    A(2445, 15.3, .042, .15, rate=.8, hi=1800, fade=.2)
    for i, at in enumerate((14.9, 15.7, 16.4, 17.4)): A(3000 if i % 2 else 1317, at, .034, (-1)**i*.5, rate=.85+.1*i)
    A(2936, 17.05, .15, .15)
    # ---- push to the labelled jar (19 s), label wraps on, artwork layers pop out and back
    A(2605, 18.97, .14, (-.4, .3), lo=80); A(1530, 19.30, .035, (-.6, .1), lo=200); A(2380, 19.93, .055, 0, lo=200); A(2836, 20.45, .022, -.1)
    for i in range(8): A((2384, 1104, 2380)[i % 3], 21.05+i*.10, .024+.012*(i % 2), (i-4)/6, rate=.92+.05*i, lo=250)
    for i in range(6): A((1104, 2384)[i % 2], 23.80+i*.07, .024, (3-i)/6, rate=1.15-.05*i, lo=250)
    # ---- tilt up the jar (25 s), lid turns on and locks at 27.0 s
    A(2607, 24.98, .14, (.2, -.2)); A(1809, 26.15, .070, .15, a=.10, b=.60, rate=.9); A(1809, 26.60, .080, .15, a=.10, b=.60, rate=1.0)
    A(2858, 27.0, .17, .1); A(3148, 27.01, .15, .1, lo=80); A(2836, 27.05, .018, .1)
    # ---- honey wave (29 s), three drips from the dipper
    A(1489, 28.95, .13, (.7, -.7), lo=55); A(3017, 29.0, .13, (.8, -.8), a=.25, b=2.1, rate=.95, lo=60, hi=2200, fade=.45); A(2445, 28.95, .085, (.6, -.6), rate=.72, hi=2500, fade=.2)
    for at, r in ((31.05, .85), (32.5, 1.0), (33.9, .92)): A(3000, at, .034, .4, rate=r)
    # ---- leaves brush past the lens (35 s), last stripe shadow, end card, last drop
    A(1474, 34.98, .095, (.7, -.7), lo=90); A(751, 34.72, .042, .4, lo=250); A(2430, 34.92, .060, 0, rate=.85); A(2428, 35.18, .045, -.4, rate=.8)
    A(2630, 36.4, .035, (-.7, .7), hi=1200, rate=1.2); A(563, 37.3, .24, lo=32); A(3000, 39.72, .115, rate=.9); A(3179, 39.74, .022)
    return amb, bz, reverb(fx, .14, 1.6)
