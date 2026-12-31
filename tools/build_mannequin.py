"""Character = the CC0 "Mannequin" from Mesh2Motion with its own CC0 animations, painted part by part like the user's reference picture.
usage: python build_mannequin.py <src> <out.glb>   (src/man/model.glb and src/anim/*.glb are meshopt-decompressed copies, see decompress_clips.mjs)"""
import sys, os, json, struct, io
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as Rt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb import G
SRC, OUT = sys.argv[1], sys.argv[2]
CLIPS = {'idle': 'idle-subtle', 'idle2': 'idle-a', 'listen': 'idle-listening', 'walk': 'walk-relaxed', 'carry': 'walk-carry', 'talk': 'idle-talking', 'operate': 'interact', 'turnL': 'turn-left-90', 'turnR': 'turn-right-90', 'pickup': 'pick-up'}
COL = dict(head=(112, 176, 160), ear=(124, 108, 176), neck=(178, 126, 122), chest=(116, 98, 170), belly=(178, 122, 176), pelvis=(112, 178, 134), shoulder=(166, 158, 116), upperarm=(170, 118, 172), joint=(124, 108, 176), forearm=(104, 140, 188), hand=(156, 188, 134), thigh=(166, 158, 116), calf=(104, 176, 182), foot=(186, 142, 134))
g = G(SRC + '/man/model.glb'); j = g.j; ND = j['nodes']; pr = j['meshes'][0]['primitives'][0]; at = lambda k: g.acc(pr['attributes'][k])
P, N, U, J, W = at('POSITION').astype(float), at('NORMAL').astype(float), at('TEXCOORD_0'), at('JOINTS_0').astype(int), at('WEIGHTS_0').astype(float); I = g.acc(pr['indices']).reshape(-1, 3).astype(int)
jn = [ND[i]['name'] for i in j['skins'][0]['joints']]; par = {ND[c]['name']: n['name'] for n in ND for c in n.get('children', [])}
FW = np.zeros((len(P), len(jn))); np.add.at(FW, (np.arange(len(P))[:, None], J), W); FW /= FW.sum(1, keepdims=True); jx = {n: i for i, n in enumerate(jn)}
def fk(nodes, tr={}, ro={}, K=1):
    nm = {n['name']: n for n in nodes}; R, X = {}, {}
    def go(n):
        if n in R: return
        q = ro.get(n, np.tile(nm[n].get('rotation', [0, 0, 0, 1]), (K, 1))); t = tr.get(n, np.tile(np.array(nm[n].get('translation', [0, 0, 0]), float), (K, 1))); p = par.get(n)
        if p is None or p not in nm: R[n], X[n] = Rt.from_quat(q), t
        else: go(p); R[n] = R[p] * Rt.from_quat(q); X[n] = X[p] + R[p].apply(t)
    for n in nm: go(n)
    return R, X
R0, X0 = fk(ND); R0 = {k: v[0] for k, v in R0.items()}; X0 = {k: v[0] for k, v in X0.items()}
# ---------- which part is each triangle?  the model's own texture marks the joint rings; they cut the body into plates
im = np.asarray(Image.open(io.BytesIO(g.img(0))).convert('RGB')).astype(int); uc = U[I].mean(1); px = im[(uc[:, 1] % 1 * im.shape[0]).astype(int).clip(0, im.shape[0] - 1), (uc[:, 0] % 1 * im.shape[1]).astype(int).clip(0, im.shape[1] - 1)]; ring = px[:, 2] > px[:, 0]
_, iv = np.unique(P.round(5), axis=0, return_inverse=True); iv = iv.ravel(); r = np.arange(len(I)); ed = {}
def f(x):
    while r[x] != x: r[x] = r[r[x]]; x = r[x]
    return x
for t, q in enumerate(iv[I]):
    for k in range(3):
        e = tuple(sorted((q[k], q[(k + 1) % 3])))
        if e in ed and ring[ed[e]] == ring[t]: r[f(t)] = f(ed[e])
        ed.setdefault(e, t)
cc = np.array([f(x) for x in range(len(I))]); C = P[I].mean(1); part = np.empty(len(I), object)
def label(c, rg, w, sz):
    x, y, z = c; x = abs(x)
    n = jn[w.argmax()].rsplit('_', 1)[0] if jn[w.argmax()][-2:] in ('_l', '_r') else jn[w.argmax()]
    if x > .20 and y > 1.3: return ('hand' if x > .72 else 'joint' if x < .62 else 'hand') if rg else 'upperarm' if x < .46 else 'forearm' if x < .72 else 'hand'
    if rg: return 'neck' if y > 1.45 else 'belly' if y > 1.05 else 'pelvis' if y > .75 else 'joint' if y > .3 else 'foot'
    return 'head' if y > 1.58 else 'chest' if y > 1.28 else 'belly' if y > 1.05 else 'pelvis' if y > .88 and x < .05 else 'thigh' if y > .6 else 'calf' if y > .15 else 'foot'
for c in np.unique(cc):
    m = cc == c; A = np.linalg.norm(np.cross(P[I[m, 1]] - P[I[m, 0]], P[I[m, 2]] - P[I[m, 0]]), axis=1); ce = (C[m] * A[:, None]).sum(0) / A.sum(); part[m] = label(ce, ring[m][0], FW[I[m]].sum((0, 1)), m.sum())
    if '-v' in sys.argv: print(part[m][0], ring[m][0], m.sum(), ce.round(2), P[I[m]].reshape(-1, 3).min(0).round(2), P[I[m]].reshape(-1, 3).max(0).round(2))
# ---------- unshare vertices between parts, then cut the shoulder cap off the upper arm
key = {}; V = [[], [], []]; F = []; FP = []
def vid(p, n, w, pt): V[0].append(p); V[1].append(n); V[2].append(w); return len(V[0]) - 1
# slanted cuts: deltoid / upper arm, and head / neck / chest (one connected plate at the nape in the source model)
PL = {'upperarm': [(lambda p: np.abs(p[:, 0]) - (.335 + .35 * (p[:, 1] - 1.45)), 'upperarm', 'shoulder')], 'chest': [(lambda p: p[:, 1] - (1.640 - .52 * p[:, 2]), 'head', 'lower'), (lambda p: p[:, 1] - (1.525 - .75 * p[:, 2]) - .6 * np.maximum(np.abs(p[:, 0]) - .055, 0), 'neck', 'chest')]}
def cut(tri, fn, hi, lo):
    d = fn(np.array([a[0] for a in tri])); s = d > 0
    if s.all() or not s.any(): return [(tri, hi if s.all() else lo)]
    out = []
    for side, z in ((True, hi), (False, lo)):
        poly = []
        for k in range(3):
            a, b = tri[k], tri[(k + 1) % 3]
            if s[k] == side: poly.append(a)
            if s[k] != s[(k + 1) % 3]: u = d[k] / (d[k] - d[(k + 1) % 3]); poly.append([a[i] * (1 - u) + b[i] * u for i in range(3)])
        out += [([poly[0], poly[k], poly[k + 1]], z) for k in range(1, len(poly) - 1)]
    return out
def store(a, z):
    k = (*a[0].round(6), *a[1].round(2), z)
    if k not in key: key[k] = vid(a[0], a[1] / np.linalg.norm(a[1]), a[2], z)
    return key[k]
for t, q in enumerate(I):
    todo = [([[P[v], N[v], FW[v]] for v in q], part[t])]
    for fn, hi, lo in PL.get(part[t], []):
        nx = []
        for tr, z in todo: nx += [(tr, z)] if z == 'head' else cut(tr, fn, hi, lo)
        todo = nx
    for tr, z in todo:
        i = [store(a, z) for a in tr]
        if len(set(i)) == 3: F.append(i); FP.append(z)
V = [np.array(x) for x in V]; F = np.array(F); FP = np.array(FP); vp = np.empty(len(V[0]), object)
for q, z in zip(F, FP): vp[q] = z
# ears : the small discs in the picture
hc = V[0][vp == 'head']; ey = X0['head'][1] + .085; band = hc[np.abs(hc[:, 1] - ey) < .012]; ex = np.abs(band[:, 0]).max(); ez = float(band[np.abs(band[:, 0]) > ex * .97][:, 2].mean()) - .006; print('ear at', ex, ey, ez, 'head', hc.min(0), hc.max(0))
for s in (1, -1):
    o = len(V[0]); a, b = np.meshgrid(np.linspace(0, np.pi, 11), np.linspace(0, 2 * np.pi, 19)); u = np.stack([np.cos(a), np.sin(a) * np.cos(b), np.sin(a) * np.sin(b)], -1).reshape(-1, 3); rad = np.array([.016, .034, .023]); w = np.zeros((len(u), len(jn))); w[:, jx['head']] = 1
    p = u * rad + [s * (ex + .001), ey, ez]; n = u / rad; n /= np.linalg.norm(n, axis=1, keepdims=True); V = [np.r_[V[0], p], np.r_[V[1], n], np.r_[V[2], w]]; vp = np.r_[vp, np.array(['ear'] * len(p), object)]
    q = [[o + y * 11 + x, o + y * 11 + x + 1, o + (y + 1) * 11 + x + 1, o + (y + 1) * 11 + x] for y in range(18) for x in range(10)]; tr = np.array([[a_, b_, c_] for a_, b_, c_, d_ in q] + [[a_, c_, d_] for a_, b_, c_, d_ in q])
    pc = p[tr - o]; ar = np.cross(pc[:, 1] - pc[:, 0], pc[:, 2] - pc[:, 0]); tr = tr[np.linalg.norm(ar, axis=1) > 1e-9]; pc = p[tr - o]; fl = (np.cross(pc[:, 1] - pc[:, 0], pc[:, 2] - pc[:, 0]) * n[tr[:, 0] - o]).sum(1) < 0; tr[fl] = tr[fl][:, ::-1]; F = np.r_[F, tr]
Vp, Vn, Vw = V
# egg-shaped skull like the picture (the source head is a little boxy)
hm = vp == 'head'; lo, hi = Vp[hm].min(0), Vp[hm].max(0); hcn = (lo + hi) / 2 + [0, .012, 0]; q = Vp[hm] - hcn; rad = np.array([.079, (hi[1] - lo[1]) / 2 + .002, (hi[2] - lo[2]) / 2 - .002]); e = q / rad; e[:, 0] *= 1 + .28 * np.clip(-e[:, 1], 0, 1) ** 2; k = 1 / np.maximum(np.linalg.norm(e, axis=1), .2)
low_ = np.clip((Vp[hm][:, 1] - (1.640 - .52 * Vp[hm][:, 2])) / .05, 0, 1); Vp[hm] = Vp[hm] + q * (k - 1)[:, None] * (.72 * low_)[:, None]
# ---------- the picture's build is a little more muscular: thicken limbs around their bones
def fat(names, kids, prof):
    for n, c in zip(names, kids):
        a, b = X0[n], X0[c]; d = b - a; L = np.linalg.norm(d); d = d / L; t = (Vp - a) @ d / L; q = a + np.outer((Vp - a) @ d, d); k = np.interp(t, *prof); w = Vw[:, jx[n]]; Vp[:] = Vp + (Vp - q) * ((k - 1) * w)[:, None]
S = lambda s: [s + '_l', s + '_r']
fat(S('upperarm'), S('lowerarm'), ([0, .4, .8, 1], [1.10, 1.24, 1.16, 1.10])); fat(S('lowerarm'), S('hand'), ([0, .3, .8, 1], [1.12, 1.26, 1.10, 1.05])); fat(S('thigh'), S('calf'), ([0, .35, .9, 1], [1.02, 1.08, 1.06, 1.05])); fat(S('calf'), S('foot'), ([0, .3, .8, 1], [1.06, 1.14, 1.10, 1.05]))
ch = Vw[:, [jx['spine_03'], jx['clavicle_l'], jx['clavicle_r']]].sum(1); Vp[:, 0] *= 1 + .05 * ch
def renormal():
    _, w = np.unique(np.c_[Vp.round(5), (vp == 'ear')[:, None]], axis=0, return_inverse=True); w = w.ravel(); fn = np.cross(Vp[F[:, 1]] - Vp[F[:, 0]], Vp[F[:, 2]] - Vp[F[:, 0]]); m = np.zeros((w.max() + 1, 3)); np.add.at(m, w[F].ravel(), np.repeat(fn, 3, 0)); return m[w] / np.maximum(np.linalg.norm(m[w], axis=1, keepdims=True), 1e-12)
n2 = renormal(); hs = (vp == 'head'); Vn[hs] = n2[hs]
# ---------- clips : resample 30 fps, take the travel out, ground the feet, measure stride speed + contacts
meta, anims = {}, {}
for cn, fn in CLIPS.items():
    a = G(f'{SRC}/anim/{fn}.glb'); an = a.j['animations'][0]; T = max(a.j['accessors'][s['input']]['max'][0] for s in an['samplers']); K = int(round(T * 30)) + 1; ts = np.linspace(0, T, K); tr, ro = {}, {}
    for c in an['channels']:
        s = an['samplers'][c['sampler']]; ti = a.acc(s['input'])[:, 0]; v = a.acc(s['output']).astype(float); n = a.j['nodes'][c['target']['node']]['name']
        if s.get('interpolation') == 'CUBICSPLINE': v = v.reshape(len(ti), 3, -1)[:, 1]
        k0 = np.clip(np.searchsorted(ti, ts, 'right') - 1, 0, len(ti) - 1); k1 = np.minimum(k0 + 1, len(ti) - 1); u = np.where(ti[k1] > ti[k0], (ts - ti[k0]) / np.maximum(ti[k1] - ti[k0], 1e-9), 0).clip(0, 1)[:, None]; x, y = v[k0], v[k1]
        if c['target']['path'] == 'rotation': y = np.where((x * y).sum(1, keepdims=True) < 0, -y, y); q = x * (1 - u) + y * u; ro[n] = q / np.linalg.norm(q, axis=1, keepdims=True)
        elif c['target']['path'] == 'translation': tr[n] = x * (1 - u) + y * u
    tr = {n: v for n, v in tr.items() if n in ('root', 'pelvis')}
    if not cn.startswith('turn') and cn != 'pickup':   # looping clip exported without its closing frame -> add it
        dl = lambda q, a, b: np.degrees((Rt.from_quat(q[a]).inv() * Rt.from_quat(q[b])).magnitude()); gap = max(dl(q, -1, 0) for q in ro.values()); step = max(dl(q, k, k + 1) for q in ro.values() for k in range(K - 1)); print(cn, 'loop gap', gap.round(1), 'max step', step.round(1))
        if gap > 2: ro = {n: np.r_[q, q[:1]] for n, q in ro.items()}; tr = {n: np.r_[q, q[:1]] for n, q in tr.items()}; K += 1; T += 1 / 30; ts = np.linspace(0, T, K)
    R, X = fk(ND, tr, ro, K); drift = X['pelvis'][-1] - X['pelvis'][0]
    if not cn.startswith('turn'):
        dr = np.linspace(0, 1, K)[:, None] * drift * [1, 0, 1]; rp = R[par['pelvis']]; tr['pelvis'] = tr.get('pelvis', np.tile(ND[[n['name'] for n in ND].index('pelvis')]['translation'], (K, 1))) - rp.inv().apply(dr); R, X = fk(ND, tr, ro, K)
    pts = {s: [X[b] + (R[b] * R0[b].inv()).apply(np.tile([0, -X0[b][1], dz], (K, 1))) for b, dz in ((f'foot_{s}', -.05), (f'ball_{s}', 0), (f'ball_{s}', .06))] for s in 'lr'}
    low = np.minimum.reduce([z[:, 1] for s in 'lr' for z in pts[s]]); off = np.percentile(low, 20); tr['pelvis'] = tr.get('pelvis', np.tile(ND[[n['name'] for n in ND].index('pelvis')]['translation'], (K, 1))) - R[par['pelvis']].inv().apply(np.tile([0, off, 0], (K, 1)))
    m = {'dur': round(float(T), 4)}
    if cn in ('walk', 'carry'):
        sp, con = [], {}
        for s in 'lr': hy, by = pts[s][0][:, 1] - off, pts[s][1][:, 1] - off; con[s] = [int(b) for b in np.minimum(hy, by) < .02]; vb = -np.gradient(pts[s][1][:, 2], ts); sp += list(vb[(hy < .022) & (by < .022)])
        m.update(speed=round(float(np.median(sp)), 4), contact=con); print(cn, 'speed', m['speed'], np.percentile(sp, [10, 90]).round(2), con['l'], con['r'])
    print(cn, round(T, 2), 'off', off.round(3), 'min foot', (low - off).min().round(3), 'drift', drift.round(2), 'loop gap deg', round(max(np.degrees((Rt.from_quat(q[0]).inv() * Rt.from_quat(q[-1])).magnitude()) for q in ro.values()), 1)); meta[cn] = m; anims[cn] = (ts, ro, tr)
# ---------- write
buf = bytearray(); bv = []; ac = []
def view(b):
    while len(buf) % 4: buf.append(0)
    bv.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(b)}); buf.extend(b); return len(bv) - 1
def acc(a, ty, mm=False, norm=False):
    a = np.ascontiguousarray(a); x = {'bufferView': view(a.tobytes()), 'componentType': {'float32': 5126, 'uint16': 5123, 'uint8': 5121}[a.dtype.name], 'count': len(a), 'type': ty}
    if mm: q = a.reshape(len(a), -1); x['min'], x['max'] = q.min(0).tolist(), q.max(0).tolist()
    if norm: x['normalized'] = True
    ac.append(x); return len(ac) - 1
f32 = lambda a: np.asarray(a, np.float32); o4 = np.argsort(-Vw, 1)[:, :4]; w4 = np.take_along_axis(Vw, o4, 1); w4 /= w4.sum(1, keepdims=True); o4[w4 == 0] = 0
lin = lambda c: np.where((c := np.array(c) / 255.) <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
col = np.concatenate([np.array([lin(COL[z]) for z in vp]), np.ones((len(vp), 1))], 1)
bones = [n for n in ND if 'mesh' not in n and n['name'] in jn]; nn = [n['name'] for n in bones]; nodes = [{'name': n['name'], 'translation': n.get('translation', [0, 0, 0]), 'rotation': n.get('rotation', [0, 0, 0, 1])} for n in bones]
for n in nn:
    if par.get(n) in nn: nodes[nn.index(par[n])].setdefault('children', []).append(nn.index(n))
roots = [i for i, n in enumerate(nn) if par.get(n) not in nn]; print('roots', [nn[i] for i in roots], 'parent of root', par.get(nn[roots[0]]))
ibm = np.stack([np.linalg.inv(np.r_[np.c_[R0[n].as_matrix(), X0[n]], [[0, 0, 0, 1]]]).T for n in jn])
js = {'asset': {'version': '2.0', 'generator': 'editrack build_mannequin'}, 'scene': 0, 'nodes': nodes + [{'name': 'mannequin', 'mesh': 0, 'skin': 0}], 'skins': [{'joints': [nn.index(n) for n in jn], 'inverseBindMatrices': acc(f32(ibm.reshape(-1, 16)), 'MAT4'), 'skeleton': roots[0]}],
      'materials': [{'name': 'mannequin', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': .42}}],
      'meshes': [{'name': 'mannequin', 'primitives': [{'attributes': {'POSITION': acc(f32(Vp), 'VEC3', True), 'NORMAL': acc(f32(Vn), 'VEC3'), 'COLOR_0': acc(f32(col), 'VEC4'), 'JOINTS_0': acc(o4.astype(np.uint8), 'VEC4'), 'WEIGHTS_0': acc(f32(w4), 'VEC4')}, 'indices': acc(F.astype(np.uint16).ravel(), 'SCALAR'), 'material': 0}]}], 'animations': []}
js['scenes'] = [{'nodes': roots + [len(nodes)], 'extras': {'clips': meta, 'height': float(Vp[:, 1].max())}}]
for cn, (ts, ro, tr) in anims.items():
    A = {'name': cn, 'channels': [], 'samplers': []}; ta = acc(f32(ts), 'SCALAR', True)
    for path, d in (('rotation', ro), ('translation', tr)):
        for n, q in d.items():
            if n not in nn: continue
            if path == 'rotation':
                for k in range(1, len(q)):
                    if q[k] @ q[k - 1] < 0: q[k] = -q[k]
            if np.abs(q - q[0]).max() < 1e-4: q, t_ = q[:1], acc(f32([0]), 'SCALAR', True)
            else: t_ = ta
            A['channels'].append({'sampler': len(A['samplers']), 'target': {'node': nn.index(n), 'path': path}}); A['samplers'].append({'input': t_, 'output': acc(f32(q), 'VEC4' if path == 'rotation' else 'VEC3')})
    js['animations'].append(A)
while len(buf) % 4: buf.append(0)
js.update(bufferViews=bv, accessors=ac, buffers=[{'byteLength': len(buf)}]); jb = json.dumps(js).encode(); jb += b' ' * (-len(jb) % 4)
open(OUT, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(jb) + len(buf)) + struct.pack('<II', len(jb), 0x4E4F534A) + jb + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)); print('wrote', os.path.getsize(OUT), 'verts', len(Vp), 'tris', len(F))
