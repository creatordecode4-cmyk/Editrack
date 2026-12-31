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
}
