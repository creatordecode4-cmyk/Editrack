// The storage rack: 30 labelled samples, plus the same samples as things he can hold. Built at run time so the baked lab files stay untouched.
import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { SHELVES, ITEMS, STATUS, EXTRA } from './items.js';
const BACK = -4.45, FRONT = -4.03, Z0 = 1.24, Z1 = 3.5, YS = [1.70, 1.42, 1.14, .86], IX = -4.13;
export const RACK_BOX = [BACK - .02, FRONT + .01, Z0 - .04, Z1 + .04];
const col = new T.Color(), rnd = s => { let a = s; return () => (a = (a * 16807) % 2147483647) / 2147483647; };
function paint(g, c, k = 1) { g = g.index ? g.toNonIndexed() : g; g.deleteAttribute('uv'); col.set(c).multiplyScalar(k); const n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) { a[i * 3] = col.r; a[i * 3 + 1] = col.g; a[i * 3 + 2] = col.b; } g.setAttribute('color', new T.BufferAttribute(a, 3)); return g; }
const box = (x0, x1, y0, y1, z0, z1, c, k) => paint(new T.BoxGeometry(x1 - x0, y1 - y0, z1 - z0).translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), c, k), cyl = (r0, r1, h, y, c, n = 14, k = 1) => paint(new T.CylinderGeometry(r0, r1, h, n).translate(0, y + h / 2, 0), c, k);
// one container, standing on y = 0, about 7 cm wide so a hand fits around it
export function itemGeo(it) {
  const s = [], sc = STATUS[it.st][1], R = .034, r = rnd(it.id.split('').reduce((a, c) => a * 31 + c.charCodeAt(0) & 0xffffff, 7) + 1); let shell = null;
  if (it.kind === 'metal' || it.kind === 'ore') {
    for (let i = 0; i < 11; i++) { const a = r() * 6.28, d = i < 7 ? .019 : .008, y = .016 + Math.floor(i / 4) * .024 + r() * .006, q = .011 + r() * .006, g = it.kind === 'metal' ? new T.CylinderGeometry(q * .8, q * .8, .02, 8) : new T.IcosahedronGeometry(q, 0); s.push(paint(g.rotateX(r() * 3).rotateZ(r() * 3).translate(Math.cos(a) * d, y, Math.sin(a) * d), it.col, .82 + r() * .36)); }
    s.push(cyl(R, R, .006, 0, '#3a4246'), cyl(R + .002, R + .002, .02, .108, sc), cyl(R - .003, R - .003, .004, .128, '#23292c')); shell = paint(new T.CylinderGeometry(R, R, .104, 18, 1, true).translate(0, .056, 0), '#dfeeee');
  } else if (it.kind === 'bottle') s.push(cyl(R, R, .092, 0, '#eceae4', 18), cyl(R + .0006, R + .0006, .044, .022, it.col, 18), cyl(.016, R, .016, .092, '#eceae4', 18), cyl(.017, .017, .024, .108, sc, 14));
  else if (it.kind === 'gas') s.push(cyl(R - .002, R - .002, .112, 0, it.col, 18), cyl(.012, R - .002, .02, .112, it.col, 18), cyl(.008, .008, .016, .132, '#b99a55', 10), cyl(.017, .017, .009, .146, sc, 12), cyl(R - .001, R - .001, .02, .05, '#f1f1ec', 18));
  else s.push(box(-.022, .022, 0, .135, -.058, .058, '#2b3338'), box(-.024, .024, .125, .15, -.06, .06, sc), paint(new T.CylinderGeometry(.05, .05, .004, 28).rotateZ(Math.PI / 2).translate(.0235, .064, 0), '#7f8fc4'), paint(new T.CylinderGeometry(.036, .036, .005, 28).rotateZ(Math.PI / 2).translate(.0237, .064, 0), '#8f79b8'));
  const solid = mergeGeometries(s); solid.computeVertexNormals(); return { solid, shell };
}
function labels() {   // one picture with 30 shelf labels and the header
  const W = 400, H = 112, c = document.createElement('canvas'); c.width = W * 5; c.height = H * 6 + 150; const g = c.getContext('2d'), all = SHELVES.flat(); g.textBaseline = 'middle';
  const fit = (s, z, w, b) => { do g.font = `${b} ${z}px system-ui,"Noto Sans",sans-serif`; while (g.measureText(s).width > w && --z > 16); };
  all.forEach((it, i) => { const x = i % 5 * W, y = (i / 5 | 0) * H, [t, k] = STATUS[it.st]; g.fillStyle = '#f7f7f3'; g.fillRect(x, y, W, H); g.fillStyle = k; g.fillRect(x, y + 60, W, H - 60); g.fillStyle = '#14191b'; fit(it.n, 46, W - 24, 700); g.fillText(it.n, x + 12, y + 31); g.fillStyle = '#fff'; const s = it.st === 'pur' ? 'Chip ke liye shuddh nahi' : t; fit(s, 34, W - 24, 700); g.fillText(s, x + 12, y + 87); });
  const y = H * 6; g.fillStyle = '#17323d'; g.fillRect(0, y, W * 5, 150); g.fillStyle = '#fff'; g.font = '700 74px system-ui,"Noto Sans",sans-serif'; g.fillText('Minerals aur chemicals', 40, y + 77); const L = [['in', 'India'], ['imp', 'Import'], ['pur', 'Shuddh nahi'], ['unk', 'Check nahi']]; let x = 960; g.font = '600 46px system-ui,"Noto Sans",sans-serif'; for (const [k, t] of L) { g.fillStyle = STATUS[k][1]; g.fillRect(x, y + 50, 50, 50); g.fillStyle = '#fff'; g.fillText(t, x + 64, y + 77); x += 100 + g.measureText(t).width; }
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return { t, W: c.width, H: c.height, cw: W, ch: H };
}
export class Rack {
  // bare: the lab is not on screen, so only the places on the shelves and the things in people's hands are needed
  constructor(world, low, bare) {
    this.w = world; this.pos = {}; this.geo = {}; for (const k in EXTRA) this.geo[k] = itemGeo(EXTRA[k]); this.cube = { value: Array.from({ length: 6 }, () => new T.Vector3()) }; this.mHeld = world.patch(new T.MeshStandardMaterial({ vertexColors: true, roughness: .42 }), 'probe'); this.mShell = world.patch(new T.MeshStandardMaterial({ vertexColors: true, roughness: .08, transparent: true, opacity: .25, depthWrite: false }), 'probe'); for (const m of [this.mHeld, this.mShell]) m.userData.cube = this.cube;
    if (bare) { this.bare = true; this.range = {}; SHELVES.forEach((row, j) => row.forEach((it, i) => { const w = (Z1 - Z0 - .06) / row.length; this.pos[it.id] = { x: IX, y: YS[j], z: Z1 - .03 - (i + .5) * w }; this.geo[it.id] = itemGeo(it); })); this.light(); return; }
    const S = [], C1 = '#e4e6e2', C2 = '#454c50', solid = [], shell = []; this.range = {};
    S.push(box(BACK, FRONT, .08, .8, Z0, Z1, C1, .9), box(BACK, FRONT - .03, 0, .08, Z0 + .01, Z1 - .01, '#24292c'), box(BACK, BACK + .012, .84, 2.0, Z0, Z1, '#cfd4d3', .8)); for (let i = 0; i < 4; i++) { const w = (Z1 - Z0) / 4, z = Z0 + i * w; S.push(box(FRONT, FRONT + .012, .1, .78, z + .006, z + w - .006, '#f1f2ee'), box(FRONT + .012, FRONT + .034, .5, .66, z + (i % 2 ? .05 : w - .064), z + (i % 2 ? .064 : w - .05), C2)); }
    for (const z of [Z0, Z1 - .025]) S.push(box(BACK, BACK + .03, .8, 2.02, z, z + .025, C2), box(FRONT - .03, FRONT, .8, 2.02, z, z + .025, C2)); for (const y of YS) S.push(box(BACK, FRONT, y - .02, y, Z0, Z1, '#d9dcd8'), box(FRONT, FRONT + .004, y - .024, y + .002, Z0, Z1, C2)); S.push(box(BACK, FRONT, 1.985, 2.0, Z0, Z1, C2));
    const frame = mergeGeometries(S); frame.computeVertexNormals(); const L = labels(), P = [], N = [], U = [], quad = (x, y0, y1, zl, zr, u0, v0, u1, v1) => { const v = [[y0, zl, u0, v1], [y0, zr, u1, v1], [y1, zr, u1, v0], [y0, zl, u0, v1], [y1, zr, u1, v0], [y1, zl, u0, v0]]; for (const [y, z, u, w] of v) { P.push(x, y, z); N.push(1, 0, 0); U.push(u / L.W, 1 - w / L.H); } };
    let k = 0, at = 0, as = 0; SHELVES.forEach((row, j) => row.forEach((it, i) => {
      const w = (Z1 - Z0 - .06) / row.length, z = Z1 - .03 - (i + .5) * w, y = YS[j], u = k % 5 * L.cw, v = (k / 5 | 0) * L.ch; k++; this.pos[it.id] = { x: IX, y, z }; const lw = Math.min(w - .012, .28), lh = lw * L.ch / L.cw; quad(FRONT + .007, y - .026 - lh + .03, y + .004, z + lw / 2, z - lw / 2, u, v, u + L.cw, v + L.ch);
      const g = this.geo[it.id] = itemGeo(it), R = this.range[it.id] = [];
      for (const [n, dx] of low ? [[1, 0]] : [[1, 0], [2, -.15]]) { const a = g.solid.clone().translate(IX + dx, y, z), c = a.attributes.position.count; solid.push(a); const r = { n, a: at, c }; at += c; if (g.shell) { const b = g.shell.clone().translate(IX + dx, y, z), d = b.attributes.position.count; shell.push(b); r.sa = as; r.sc = d; as += d; } R.push(r); }
    })); quad(FRONT + .002, 2.0, 2.0 + 2.2 * 150 / L.W, Z1 - .02, Z0 + .04, 0, L.ch * 6, L.W, L.H);
    const M = o => { const m = world.patch(new T.MeshStandardMaterial(o), 'probe'); m.userData.cube = this.cube; return m; }, mesh = (g, m, cast) => { const o = new T.Mesh(g, m); o.castShadow = !!cast; o.receiveShadow = true; o.matrixAutoUpdate = false; this.group.add(o); return o; }; this.group = new T.Group(); world.scene.add(this.group);
    this.frame = mesh(frame, M({ vertexColors: true, roughness: .55 }), 1); world.solidMeshes.push(this.frame); this.solid = mesh(mergeGeometries(solid), M({ vertexColors: true, roughness: .42 }), 0); this.shell = mesh(mergeGeometries(shell), this.glass = M({ vertexColors: true, roughness: .08, transparent: true, opacity: .22, depthWrite: false }), 0); this.shell.renderOrder = 4;
    const lg = new T.BufferGeometry(); lg.setAttribute('position', new T.Float32BufferAttribute(P, 3)); lg.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); lg.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); mesh(lg, M({ map: L.t, roughness: .6 }), 0);
    this.keep = { a: this.solid.geometry.attributes.position.array.slice(), b: this.shell.geometry.attributes.position.array.slice() };
    this.light();
  }
  light() { if (this.bare) this.w.probeAt(this.w.off, 6.2, this.cube.value); else this.w.probeAt(-3.8, 2.3, this.cube.value); }
  stock(s) { if (this.bare) return; const A = this.solid.geometry.attributes.position, B = this.shell.geometry.attributes.position; for (const id in this.range) for (const r of this.range[id]) { const on = (s[id] || 0) >= r.n; if (r.on === on) continue; r.on = on; const put = (at, src, i, n) => { if (on) at.array.set(src.subarray(i * 3, (i + n) * 3), i * 3); else at.array.fill(0, i * 3, (i + n) * 3); at.needsUpdate = true; }; put(A, this.keep.a, r.a, r.c); if (r.sc) put(B, this.keep.b, r.sa, r.sc); } }
  // where he stands and where the wrist goes for one sample. side: +1 left hand, -1 right hand
  stand(id, side) { const p = this.pos[id]; return { x: FRONT + .4, z: T.MathUtils.clamp(p.z + (side < 0 ? .17 : -.17), Z0 + .1, 3.44), yaw: -Math.PI / 2 }; }
  make(id) { const g = this.geo[id], o = new T.Group(), a = new T.Mesh(g.solid, this.mHeld); a.castShadow = true; o.add(a); if (g.shell) { const b = new T.Mesh(g.shell, this.mShell); b.renderOrder = 4; o.add(b); } o.userData.id = id; return o; }
  tap(ray) { if (this.bare) return null; let best = null, bd = 6; const v = new T.Vector3(); for (const id in this.pos) { const p = this.pos[id]; v.set(p.x, p.y + .045, p.z); const d = ray.distanceToPoint(v); if (d < .1 && v.distanceTo(ray.origin) < bd + d * 20) { const s = v.distanceTo(ray.origin) + d * 20; if (!best || s < best.s) best = { id, s }; } } return best && best.s < 9 && ray.direction.x < .2 ? best.id : null; }
}
