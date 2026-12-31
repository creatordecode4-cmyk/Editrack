// Walkable grid + A* + string pulling. Obstacles are the [x0,x1,z0,z1] rectangles exported with the lab.
export class Nav {
  constructor(rects, room, radius = 0.3, cell = 0.1) {
    this.c = cell; this.x0 = room[0]; this.z0 = room[2]; this.w = Math.round((room[1] - room[0]) / cell); this.h = Math.round((room[3] - room[2]) / cell);
    this.solid = new Uint8Array(this.w * this.h); this.rects = rects; this.r = radius;
    for (let j = 0; j < this.h; j++) for (let i = 0; i < this.w; i++) {
      const x = this.x0 + (i + .5) * cell, z = this.z0 + (j + .5) * cell;
      let s = x < room[0] + radius || x > room[1] - radius || z < room[2] + radius || z > room[3] - radius;
      for (const r of rects) { if (s) break; const dx = Math.max(r[0] - x, 0, x - r[1]), dz = Math.max(r[2] - z, 0, z - r[3]); s = dx * dx + dz * dz < radius * radius; }
      this.solid[j * this.w + i] = s ? 1 : 0;
    }
  }
  cell(x, z) { return [Math.floor((x - this.x0) / this.c), Math.floor((z - this.z0) / this.c)]; }
  free(x, z) { const [i, j] = this.cell(x, z); return i >= 0 && j >= 0 && i < this.w && j < this.h && !this.solid[j * this.w + i]; }
  pos(i, j) { return { x: this.x0 + (i + .5) * this.c, z: this.z0 + (j + .5) * this.c }; }
  nearest(x, z) {
    const [ci, cj] = this.cell(x, z);
    for (let r = 0; r < 25; r++) { let best = null, bd = 1e9; for (let j = cj - r; j <= cj + r; j++) for (let i = ci - r; i <= ci + r; i++) { if (i < 0 || j < 0 || i >= this.w || j >= this.h || this.solid[j * this.w + i]) continue; const d = (i - ci) ** 2 + (j - cj) ** 2; if (d < bd) { bd = d; best = [i, j]; } } if (best) return best; }
    return null;
  }
  clear(a, b) { const d = Math.hypot(b.x - a.x, b.z - a.z), n = Math.ceil(d / (this.c * .4)); for (let k = 0; k <= n; k++) { const t = n ? k / n : 0; if (!this.free(a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t)) return false; } return true; }
  path(a, b) {
    const s = this.nearest(a.x, a.z), g = this.nearest(b.x, b.z); if (!s || !g) return null;
    const { w, h, solid } = this, N = w * h, G = new Float32Array(N).fill(1e9), P = new Int32Array(N).fill(-1), done = new Uint8Array(N), S = s[1] * w + s[0], E = g[1] * w + g[0];
    const heap = [], push = (f, n) => { let i = heap.push([f, n]) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
    const pop = () => { const t = heap[0], l = heap.pop(); if (heap.length) { heap[0] = l; let i = 0; for (;;) { let m = i, a = 2 * i + 1; if (a < heap.length && heap[a][0] < heap[m][0]) m = a; if (a + 1 < heap.length && heap[a + 1][0] < heap[m][0]) m = a + 1; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return t; };
    const H = n => Math.hypot(n % w - g[0], (n / w | 0) - g[1]); G[S] = 0; push(H(S), S);
    while (heap.length) {
      const [, n] = pop(); if (done[n]) continue; done[n] = 1; if (n === E) break; const x = n % w, y = n / w | 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { if (!dx && !dy) continue; const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= w || Y >= h) continue; const m = Y * w + X; if (solid[m] || done[m] || (dx && dy && (solid[y * w + X] || solid[Y * w + x]))) continue; const c = G[n] + Math.hypot(dx, dy); if (c < G[m] - 1e-6) { G[m] = c; P[m] = n; push(c + H(m), m); } }
    }
    if (P[E] < 0 && S !== E) return null;
    const pts = []; for (let n = E; n >= 0; n = P[n]) pts.push(this.pos(n % w, n / w | 0)); pts.reverse(); if (this.free(b.x, b.z)) pts.push({ x: b.x, z: b.z });
    const out = [{ x: a.x, z: a.z }]; let i = 0; if (!this.free(a.x, a.z)) out.push(pts[0]);
    while (i < pts.length - 1) { let j = pts.length - 1; while (j > i + 1 && !this.clear(pts[i], pts[j])) j--; out.push(pts[j]); i = j; }
    if (out.length < 2) out.push({ x: b.x, z: b.z }); return out;
  }
  // distance from a point to the nearest furniture edge or wall
  gap(x, z) { const R = this.rects; let m = 9; for (const r of R) m = Math.min(m, Math.hypot(Math.max(r[0] - x, 0, x - r[1]), Math.max(r[2] - z, 0, z - r[3]))); return m; }
  // one smooth curve from where he stands to a machine. It leaves sideways, keeps away from furniture and arrives already facing the machine.
  route(a, b) {
    this.grids = this.grids || [.55, .46, .38, .3].map(r => r === this.r ? this : new Nav(this.rects, [this.x0, this.x0 + this.w * this.c, this.z0, this.z0 + this.h * this.c], r, this.c));
    const F = y => [Math.sin(y), Math.cos(y)], [fx, fz] = F(b.yaw), inn = d => ({ x: b.x - fx * d, z: b.z - fz * d }); let best = null;
    const starts = [null]; if (a.atWork) { const [ux, uz] = F(a.yaw); for (const side of [1, -1]) for (const w of [.5, .35]) starts.push({ x: a.x + uz * side * w - ux * .3, z: a.z - ux * side * w - uz * .3, turn: 1 }); }
    for (const g of this.grids) for (const d of [.8, .6, .45]) for (const s of starts) for (const sig of [.3, .22, .15]) {
      const pre = inn(d), from = s || a, mid = g.path(from, pre); if (!mid) continue; const raw = [{ x: a.x, z: a.z }, ...(s ? [s] : []), ...mid.slice(1, -1), pre, { x: b.x, z: b.z }], c = curve(raw, sig); if (!c) continue;
      const ga = this.gap(a.x, a.z), gb = this.gap(b.x, b.z); let ok = true, tight = 0; for (const p of c) { const e = Math.min(p.s, c.len - p.s), need = e > .75 ? .3 : Math.min(.3, (p.s < c.len / 2 ? ga : gb) - .02 + e * .15), q = this.gap(p.x, p.z); if (q < need) { ok = false; break; } if (e > .75) tight += Math.max(0, .42 - q); } if (!ok) continue;
      let turn = 0, sharp = 0; for (let i = 1; i < c.length; i++) turn += Math.abs(wrap(c[i].yaw - c[i - 1].yaw)); for (const p of c) sharp = Math.max(sharp, p.k); const first = Math.abs(wrap(c.yawAt(.22) - a.yaw)), cost = c.len + turn * .45 + first * .9 + Math.max(0, sharp - 2.2) * .5 + tight * .05; if (!best || cost < best.cost) { c.cost = cost; best = c; }
    }
    return best;
  }
  // a few steps sideways along the same bench or shelf
  short(a, b) { const m = { x: (a.x + b.x) / 2 - Math.sin(b.yaw) * .12, z: (a.z + b.z) / 2 - Math.cos(b.yaw) * .12 }; const c = curve([{ x: a.x, z: a.z }, m, { x: b.x, z: b.z }], .08, .05); if (!c) return null; for (const p of c) if (this.gap(p.x, p.z) < .16) return null; return c; }
}
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
// polyline -> points every 4 cm, rounded with a gaussian of width sig (metres); both ends stay in place
function curve(raw, sig, min = .3) {
  const st = .04, L = [0]; for (let i = 1; i < raw.length; i++) L.push(L[i - 1] + Math.hypot(raw[i].x - raw[i - 1].x, raw[i].z - raw[i - 1].z)); const len = L[L.length - 1]; if (len < min) return null; const n = Math.max(8, Math.round(len / st)), P = [];
  for (let i = 0, j = 0; i <= n; i++) { const d = len * i / n; while (j < L.length - 2 && L[j + 1] < d) j++; const u = L[j + 1] > L[j] ? (d - L[j]) / (L[j + 1] - L[j]) : 0; P.push([raw[j].x + (raw[j + 1].x - raw[j].x) * u, raw[j].z + (raw[j + 1].z - raw[j].z) * u]); }
  const w = Math.ceil(sig * 3 / st), K = Array.from({ length: 2 * w + 1 }, (_, i) => Math.exp(-(((i - w) * st / sig) ** 2) / 2)), sum = K.reduce((a, b) => a + b), get = (i, c) => i < 0 ? 2 * P[0][c] - P[Math.min(n, -i)][c] : i > n ? 2 * P[n][c] - P[Math.max(0, 2 * n - i)][c] : P[i][c];
  const out = P.map((_, i) => { let x = 0, z = 0; for (let k = -w; k <= w; k++) { x += get(i + k, 0) * K[k + w]; z += get(i + k, 1) * K[k + w]; } return { x: x / sum, z: z / sum, s: 0, yaw: 0, k: 0 }; });
  for (let i = 1; i <= n; i++) out[i].s = out[i - 1].s + Math.hypot(out[i].x - out[i - 1].x, out[i].z - out[i - 1].z); for (let i = 0; i <= n; i++) { const a = out[Math.max(0, i - 1)], b = out[Math.min(n, i + 1)]; out[i].yaw = Math.atan2(b.x - a.x, b.z - a.z); }
  for (let i = 1; i < n; i++) out[i].k = Math.abs(wrap(out[i + 1].yaw - out[i - 1].yaw)) / Math.max(out[i + 1].s - out[i - 1].s, 1e-4);
  out.len = out[n].s; const idx = s => { let i = Math.max(0, Math.min(n - 1, Math.floor(s / out.len * n))); while (i > 0 && out[i].s > s) i--; while (i < n - 1 && out[i + 1].s < s) i++; return i; };
  out.at = s => { s = Math.max(0, Math.min(out.len, s)); const i = idx(s), a = out[i], b = out[i + 1], u = (s - a.s) / Math.max(b.s - a.s, 1e-6); return { x: a.x + (b.x - a.x) * u, z: a.z + (b.z - a.z) * u }; };
  out.yawAt = s => { s = Math.max(0, Math.min(out.len, s)); const i = idx(s), a = out[i], b = out[i + 1], u = (s - a.s) / Math.max(b.s - a.s, 1e-6); return a.yaw + wrap(b.yaw - a.yaw) * u; }; out.bend = s => out[idx(Math.min(out.len, s))].k; return out;
}
