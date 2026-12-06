"""Variety manager (creator's rule, v10): one sound may play 2-3 times in a row, then a DIFFERENT sound takes over,
and no sound plays more than 3 times in the whole video.
A "sound" is one recording take (a Mixkit file or one hit inside it, one earshot recording member, one of the
creator's files) or one designed take (earshot model seed, kit6 seed). Pitch-shifted copies do NOT count as new sounds.
Pools are built once per role and cached (sfx/pools_v10.npz); usage is shared between gen10.py (master timeline) and
edit/sfx_v10.py (montage + cut-ins) through sfx/variety_state.json."""
import json, os, re
import numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import butter, sosfilt, resample_poly

SR = 48000
REF = -30.0
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE, STATE = f'{HERE}/pools_v10.npz', f'{HERE}/variety_state.json'
meter = pl.Meter(SR)
BLK = int(0.4 * SR) + 8
MAXD = dict(small=0.35, land=0.55, click=0.25, whoosh=1.2, swish=0.7, glitch=0.5, good=1.3, bad=0.8, swell=2.2, hit=1.6,
            key=0.2, step=0.4, heavy=0.6, paper=0.7, shutter=0.4)

def _mom(y):
    y = np.pad(y, ((0, BLK), (0, 0)))
    best = -99.0
    for a in range(0, len(y) - BLK + 1, int(0.05 * SR)):
        try:
            best = max(best, meter.integrated_loudness(y[a:a + BLK]))
        except Exception:
            pass
    return best
def _env(y, w=0.004):
    k = max(1, int(w * SR)); return np.convolve(np.abs(y.mean(1)), np.ones(k) / k, 'same')
def _fade(y, fi=0.001, fo=0.03):
    y = y.copy(); a, b = min(int(fi * SR), len(y) // 4), min(int(fo * SR), len(y) // 2)
    if a: y[:a] *= np.linspace(0, 1, a)[:, None]
    if b: y[-b:] *= np.linspace(1, 0, b)[:, None] ** 2
    return y
def _st(y):
    y = np.asarray(y, np.float64)
    if y.ndim == 1: y = np.stack([y, y], 1)
    return y[:, :2]
def _hp(y, fc):
    return sosfilt(butter(2, fc, btype='highpass', fs=SR, output='sos'), y, axis=0)
def _prep(y, role):
    """trim to the role's length around the sound, normalise; swells end on their loudest point"""
    y = _st(y)
    e = _env(y, 0.01)
    if e.max() <= 0:
        return None
    on = int(np.argmax(e > e.max() * 0.05))
    if role == 'swell':
        pk = int(np.argmax(e))
        y = _fade(y[max(0, pk - int(MAXD['swell'] * SR)): pk + int(0.015 * SR)], 0.3, 0.012)
    else:
        y = _fade(y[max(0, on - int(0.004 * SR)): on + int(MAXD[role] * SR)], 0.001, min(0.05, MAXD[role] / 4))
    if role in ('whoosh', 'swish', 'swell', 'paper'):
        y = _hp(y, 120)
    m = _mom(y)
    if m < -70:
        return None
    return y * 10 ** ((REF - m) / 20)

def _file(path):
    y, sr = sf.read(path, always_2d=True)
    y = _st(y)
    if sr != SR:
        y = resample_poly(y, 160, 147, axis=0) if sr == 44100 else resample_poly(y, SR, sr, axis=0)
    return y
def _hits(y, thr_db=-20, gap=0.08, maxn=12):
    """separate hits inside one recording = separate takes"""
    e = _env(y); idx = np.flatnonzero(e > e.max() * 10 ** (thr_db / 20))
    if not len(idx): return []
    out, a, p = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - p > gap * SR: out.append((a, p)); a = i
        p = i
    out.append((a, p))
    segs = []
    for j, (a, b) in enumerate(out[:maxn]):
        nxt = out[j + 1][0] if j + 1 < len(out) else len(y)
        segs.append(y[max(0, a - 200): min(nxt - 100, b + int(0.12 * SR))])
    return segs

# ---------------- sources per role ----------------
U = f'{HERE}/user'
MK = f'{HERE}/mixkit'
USER = {'small': ['bubblepop', 'softpop', 'appclick'], 'click': ['btnclick'], 'land': ['popupopen'], 'shutter': ['shutter'],
        'good': ['uipack5', 'scificlick'], 'whoosh': ['swoosh015', 'swoosh_dragon'], 'swell': ['riser7']}
MIX = {'small': [2359, 2925, 2364, 2997, 1113, 2568, 2585, 1120, 902], 'land': [3005, 269, 2580], 'click': [1119, 2573],
       'whoosh': [168, 166, 3115, 2632, 3114, 1467, 174, 1469, 1491, 3205, 175, 1506, 169], 'swish': [1101],
       'glitch': [1044, 1021, 1022], 'good': [2356, 2863, 947], 'bad': [2857, 2858, 2848], 'swell': [2902, 1492],
       'hit': [948, 2112, 2303, 2331, 2908], 'key': [1387, 2532], 'paper': [1104, 2379], 'heavy': []}
TONAL = re.compile(r'^(mallet|note|logo|pro_logo_sting|logo_sting|pad)/|ping|tap/tone|celesta|glock|marimba')
ES_CATS = {'small': 'ui_pop pro_pop pro_pop_in pop tap pro_tap click pro_click hover_tick pro_hover_tick tick toggle switch menu glass drip coin bubblewrap clip flick key',
           'land': 'land thump knock hit kick book', 'click': 'tick pro_click click toggle',
           'whoosh': 'whoosh whoosh_big pro_whoosh_big pass', 'swish': 'swish swipe whoosh_fast',
           'glitch': 'glitch pro_glitch', 'good': 'notify success shine', 'bad': 'error fail buzz denied',
           'swell': 'riser pro_riser reverse_swell rise', 'hit': 'impact pro_impact boom cut_hit sub_drop pro_sub_drop',
           'key': 'typing_key pro_typing_key keyboard type', 'step': 'step', 'heavy': 'thump step', 'paper': 'paper flick',
           'shutter': 'shutter'}
STEP_OK = {'step': ('step/wood', 'step/floorboard', 'step/tile', 'step/stone', 'step/heels', 'step/concrete'),
           'heavy': ('step/concrete', 'step/metal', 'thump/')}

def build():
    from earshot import sounds as ES
    pools = {r: [] for r in ES_CATS}
    seen = set()
    def add(role, sid, y):
        if sid in seen and role not in ('small', 'click', 'land', 'heavy', 'step'):
            return
        y = _prep(y, role)
        if y is not None:
            pools[role].append((sid, y)); seen.add(sid)
    for role, names in USER.items():
        for n in names:
            add(role, f'your {n}', _file(f'{U}/{n}.wav'))
    for role, ids in MIX.items():
        for i in ids:
            p = f'{MK}/{i}.wav'
            if not os.path.exists(p): continue
            y = _file(p)
            if role in ('small', 'click', 'key', 'glitch', 'land', 'paper'):
                for j, seg in enumerate(_hits(y, maxn=60 if role == 'key' else 8)):
                    add(role, f'mixkit {i}#{j + 1}', seg)
            else:
                add(role, f'mixkit {i}', y)
    for d in ES.ids():
        cat = d.split('/')[0]
        if TONAL.search(d):
            continue
        for role, cs in ES_CATS.items():
            if cat not in cs.split():
                continue
            if role in STEP_OK and not d.startswith(STEP_OK[role]):
                continue
            if role not in STEP_OK and cat == 'step':
                continue
            members = set()
            for seed in range(1, 7):
                try:
                    y, m = ES.render(d, seed=seed)
                except Exception:
                    break
                y = np.asarray(y, np.float64)
                if m.get('sr', SR) != SR:
                    y = resample_poly(y, SR, m['sr'], axis=0)
                mem = m.get('member')
                mem = f"rec {mem['n']}/{mem['of']}" if isinstance(mem, dict) else mem
                key = mem or f'seed{seed}'
                if mem and key in members:
                    continue          # same recording again: not a new sound
                members.add(key)
                add(role, f'{d} [{key}]', y)
                if not mem and seed >= 3:
                    break             # designed (model) sounds: 3 takes are enough
    # designed (self-made) whooshes / impacts / swells
    import sys; sys.path.insert(0, HERE)
    import kit6 as K
    for kind, dur in (('zoom', 0.62), ('rise', 0.56), ('push', 0.66), ('soft', 0.5), ('low', 0.7), ('flutter', 0.55)):
        for s in range(3):
            add('whoosh' if kind in ('zoom', 'low', 'rise') else 'swish', f'my whoosh {kind} #{s + 1}', K.whoosh(kind, dur, s))
    for s in range(3):
        add('hit', f'my impact #{s + 1}', K.impact(s)); add('swell', f'my swell #{s + 1}', K.swell(1.0, s))
    flat = {f'{r}|{sid}': y.astype(np.float32) for r, L in pools.items() for sid, y in L}
    np.savez(CACHE, **flat)
    return pools

def load_pools():
    if not os.path.exists(CACHE):
        return build()
    z = np.load(CACHE)
    pools = {}
    for k in z.files:
        r, sid = k.split('|', 1)
        pools.setdefault(r, []).append((sid, z[k].astype(np.float64)))
    return pools

class Picker:
    """2-3 in a row, then switch; each sound at most `cap` times overall (shared through STATE)."""
    def __init__(self, pools, seed=10, fresh=False, cap=3):
        self.P, self.cap = pools, cap
        self.rng = np.random.default_rng(seed)
        st = {} if fresh or not os.path.exists(STATE) else json.load(open(STATE))
        self.uses = st.get('uses', {})
        self.cur, self.run, self.target = {}, {}, {}
        self.over = 0
    def pick(self, role, prefer=None):
        L = self.P[role]
        c = self.cur.get(role)
        if c is not None and self.run[role] < self.target[role] and self.uses.get(c, 0) < self.cap:
            sid = c
        else:
            prev_design = c.split(' [')[0].split('#')[0] if c else None
            cand = [s for s, _ in L if self.uses.get(s, 0) == 0 and s.split(' [')[0].split('#')[0] != prev_design]
            if prefer:
                pc = [s for s in cand if prefer in s]
                cand = pc or cand
            if not cand:
                cand = [s for s, _ in L if self.uses.get(s, 0) < self.cap and s != c]
            if not cand:
                cand = [min(L, key=lambda x: self.uses.get(x[0], 0))[0]]; self.over += 1
            sid = cand[0] if prefer and prefer in cand[0] else cand[int(self.rng.integers(len(cand)))]
            self.cur[role], self.run[role] = sid, 0
            self.target[role] = int(self.rng.integers(2, 4))   # 2 or 3 in a row
        self.run[role] += 1
        self.uses[sid] = self.uses.get(sid, 0) + 1
        return dict(L)[sid], sid
    def save(self):
        json.dump({'uses': self.uses}, open(STATE, 'w'))
    def report(self):
        u = np.array(list(self.uses.values()))
        return f'{len(u)} different sounds used, most uses of one sound: {u.max()}, overflow picks: {self.over}'

if __name__ == '__main__':
    P = build()
    for r, L in P.items():
        print(f'{r:8s} {len(L):4d} sounds   e.g. {[s for s, _ in L[:4]]}')
