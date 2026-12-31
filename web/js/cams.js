// follow / cinematic / free cameras, touch + mouse + keys
import * as T from 'three';
const V = (x, y, z) => new T.Vector3(x, y, z), C = T.MathUtils.clamp;
const SPOTS = [[-4.2, 1.75, 2.9], [5.8, 2.3, 2.6], [-4.1, 2.35, -3.1], [.4, 1.25, 2.9], [5.4, 1.5, -1.2], [-1.2, 2.5, -2.9], [2.9, 1.15, 1.9], [-3.6, 1.05, 1.1], [4.4, 2.2, -3.2], [.2, .75, -2.4], [-6.5, 2.2, .6]];
export class Cams {
  constructor(cam, dom, calm) { this.c = cam; this.mode = 'follow'; this.yaw = .7; this.pitch = .16; this.dist = 2.9; this.fy = 0; this.fp = 0; this.fpos = V(-3.6, 1.7, 3); this.pos = V(-3, 1.8, 3); this.aim = V(0, 1, 0); this.ray = new T.Raycaster(); this.P = new Map(); this.keys = {}; this.calm = calm; this.shotT = 0; this.fresh = true; this.drag = 0; this.stick = { x: 0, y: 0 }; this.wv = V(0, 0, 0); this.lift = 0; this.input(dom); }
  set(m) { this.drop?.(); this.stick.x = this.stick.y = 0; this.wv.set(0, 0, 0); if (m === 'walk') { const d = this.c.getWorldDirection(V(0, 0, 0)); this.fy = Math.atan2(-d.x, -d.z); this.fp = C(Math.asin(C(d.y, -1, 1)), -.5, .4); this.fpos.copy(this.c.position); this.seat = true; } if (m === 'free') { this.fpos.copy(this.c.position); const d = this.c.getWorldDirection(V(0, 0, 0)); this.fy = Math.atan2(-d.x, -d.z); this.fp = Math.asin(C(d.y, -1, 1)); } this.mode = m; this.fresh = m === 'cinematic'; this.shotT = 0; }
  input(d) {
    const pts = this.P; let pd = 0, mx = 0, my = 0;
    const ref = () => { const a = [...pts.values()]; if (a.length > 1) { pd = Math.hypot(a[0].x - a[1].x, a[0].y - a[1].y); mx = (a[0].x + a[1].x) / 2; my = (a[0].y + a[1].y) / 2; } };
    d.addEventListener('pointerdown', e => { if (e.isPrimary) pts.clear(); this.tapAt = pts.size ? null : { x: e.clientX, y: e.clientY, t: performance.now() }; try { d.setPointerCapture(e.pointerId); } catch { } pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); ref(); });
    const up = e => { if (e.type === 'pointerup' && this.tapAt && Math.hypot(e.clientX - this.tapAt.x, e.clientY - this.tapAt.y) < 9 && performance.now() - this.tapAt.t < 450) this.onTap?.(e.clientX, e.clientY); this.tapAt = null; pts.delete(e.pointerId); ref(); }; d.addEventListener('pointerup', up); d.addEventListener('pointercancel', up); d.addEventListener('lostpointercapture', up); const drop = () => { pts.clear(); this.keys = {}; }; addEventListener('blur', drop); document.addEventListener('visibilitychange', drop); this.drop = drop;   // a lost finger or key must never keep turning the camera
    d.addEventListener('pointermove', e => {
      const p = pts.get(e.pointerId); if (!p) return; if (e.pointerType === 'mouse' && !e.buttons) return up(e); const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY; const k = 2.6 / Math.min(innerWidth, innerHeight);
      if (pts.size === 1) { this.drag = 1.2; if (this.mode === 'free') { this.fy += dx * k; this.fp = C(this.fp + dy * k, -1.4, 1.4); } else if (this.mode === 'walk') { this.fy -= dx * k; this.fp = C(this.fp - dy * k, -1.2, 1.2); } else { this.yaw -= dx * k; this.pitch = C(this.pitch + dy * k, -.12, 1.1); } }
      else { const a = [...pts.values()], q = Math.hypot(a[0].x - a[1].x, a[0].y - a[1].y), nx = (a[0].x + a[1].x) / 2, ny = (a[0].y + a[1].y) / 2; this.zoom((q - pd) * .012, -(nx - mx) * .008, (ny - my) * .008); pd = q; mx = nx; my = ny; }
    });
    d.addEventListener('wheel', e => { e.preventDefault(); this.zoom(-e.deltaY * .0022, 0, 0); }, { passive: false }); addEventListener('keydown', e => { if (e.target.closest?.('input,button,dialog,[role=dialog]') && e.key !== 'Escape') return; this.keys[e.key.toLowerCase()] = 1; }); addEventListener('keyup', e => { this.keys[e.key.toLowerCase()] = 0; });
  }
  zoom(f, r, u) { if (this.mode === 'walk') return; if (this.mode === 'free') this.fly(f, r, u); else this.dist = C(this.dist * (1 - f * .35), 1.3, 6); }
  fly(f, r, u) { const p = this.fpos, s = Math.sin(this.fy), c = Math.cos(this.fy), h = Math.cos(this.fp); p.x += -s * h * f + c * r; p.z += -c * h * f - s * r; p.y += Math.sin(this.fp) * f + u; p.x = C(p.x, -6.8, 6.8); p.y = C(p.y, .15, 2.95); p.z = C(p.z, -4.3, 4.3); }
  // first-person walking: a 26 cm wide body that slides along furniture and walls and never passes through
  walk(dt, h, rects, shut) {
    const p = this.fpos, R = .26, k = this.keys; if (this.seat) { this.seat = false; p.x = C(p.x, -6.6, 6.6); p.z = C(p.z, -4.1, 4.1); const f = this.free ? this.free(p.x, p.z) : p; p.x = f.x; p.z = f.z; }
    let x = this.stick.x + (k.d || k.arrowright || 0) - (k.a || k.arrowleft || 0), y = this.stick.y + (k.w || k.arrowup || 0) - (k.s || k.arrowdown || 0); const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } const s = Math.sin(this.fy), c = Math.cos(this.fy), q = 1 - Math.exp(-dt * 9); this.wv.x += ((-s * y + c * x) * 1.55 - this.wv.x) * q; this.wv.z += ((-c * y - s * x) * 1.55 - this.wv.z) * q;
    const all = shut ? [...rects, [-4.66, -4.54, -.74, .74]] : rects, n = Math.max(1, Math.ceil(Math.hypot(this.wv.x, this.wv.z) * dt / .08)); for (let i = 0; i < n; i++) { p.x += this.wv.x * dt / n; p.z += this.wv.z * dt / n; for (let t = 0; t < 3; t++) { const hx = p.x - h.x, hz = p.z - h.z, hd = Math.hypot(hx, hz); if (hd < .52 && hd > 1e-4) { p.x += hx / hd * (.52 - hd); p.z += hz / hd * (.52 - hd); } for (const r of all) { const nx = C(p.x, r[0], r[1]), nz = C(p.z, r[2], r[3]), dx = p.x - nx, dz = p.z - nz, d = Math.hypot(dx, dz); if (d >= R) continue; if (d > 1e-5) { p.x = nx + dx / d * R; p.z = nz + dz / d * R; } else { const a = [p.x - r[0], r[1] - p.x, p.z - r[2], r[3] - p.z], m = a.indexOf(Math.min(...a)); if (m === 0) p.x = r[0] - R; else if (m === 1) p.x = r[1] + R; else if (m === 2) p.z = r[2] - R; else p.z = r[3] + R; } } p.x = C(p.x, -7 + R, 7 - R); p.z = C(p.z, -4.5 + R, 4.5 - R); } }
    p.y += (1.6 - p.y) * (1 - Math.exp(-dt * 7)); this.c.position.copy(p); this.c.rotation.set(this.fp, this.fy, 0, 'YXZ'); this.pos.copy(p);
  }
  hit(from, to, solids) { const d = to.clone().sub(from), l = d.length(); this.ray.set(from, d.normalize()); this.ray.far = l; const h = this.ray.intersectObjects(solids, false)[0]; return h ? h.distance : null; }
  update(dt, h, solids, spd, rects, shut) {
    const c = this.c, head = V(h.x, 1.32, h.z), tall = innerHeight > innerWidth; const fov = tall ? 58 : 44; if (c.fov !== fov) { c.fov = fov; c.updateProjectionMatrix(); } this.drag = Math.max(0, this.drag - dt);
    if (this.mode === 'walk') return this.walk(dt, h, rects, shut); if (this.mode === 'free') { const k = this.keys, v = dt * 2; this.fly(((k.w || k.arrowup || 0) - (k.s || k.arrowdown || 0)) * v, ((k.d || k.arrowright || 0) - (k.a || k.arrowleft || 0)) * v, ((k.e || 0) - (k.q || 0)) * v); c.position.copy(this.fpos); c.rotation.set(this.fp, this.fy, 0, 'YXZ'); this.pos.copy(c.position); return; }
    if (this.mode === 'follow') {
      if (!this.drag && !this.P.size && h.v > .3) { const want = h.yaw + Math.PI + .5, e = Math.atan2(Math.sin(want - this.yaw), Math.cos(want - this.yaw)); this.yaw += e * (1 - Math.exp(-dt * .7)); }
      const dir = V(Math.sin(this.yaw) * Math.cos(this.pitch), Math.sin(this.pitch), Math.cos(this.yaw) * Math.cos(this.pitch)), at = V(h.x, tall ? .86 - this.lift * .2 : 1.05, h.z); let D = this.dist * (tall ? 1.24 + this.lift * .5 : 1);
      const lim = (p, d, a, b) => d > 0 ? (b - p) / d : d < 0 ? (a - p) / d : 99; D = Math.min(D, lim(at.x, dir.x, -6.8, 6.8), lim(at.z, dir.z, -4.3, 4.3), lim(at.y, dir.y, .2, 2.95)); if (++this.tick & 1 || !this.occ) this.occ = this.hit(head, at.clone().addScaledVector(dir, D), solids) || 99; D = Math.max(.75, Math.min(D, this.occ - .18));
      this.sd = this.sd ? this.sd + (D - this.sd) * (1 - Math.exp(-dt * (D < this.sd ? 14 : 3))) : D; const p = at.clone().addScaledVector(dir, this.sd), k = 1 - Math.exp(-dt * 9 * Math.max(1, spd * .5)); if (this.fresh2 !== 'follow') { this.pos.copy(p); this.aim.copy(at); } this.pos.lerp(p, k); this.aim.lerp(at, k); this.fresh2 = 'follow';
    } else {
      this.fresh2 = 'cine'; this.shotT -= dt; const bad = this.spot && !this.fresh && this.shotT < 6 && (this.tick = (this.tick || 0) + 1) % 20 === 0 && (this.hit(head, this.pos, solids) !== null || this.pos.distanceTo(head) < (tall ? 1.9 : 1.4) || this.pos.distanceTo(head) > 7.5);
      if (this.shotT <= 0 || bad || this.fresh) {
        const s = SPOTS.map((a, i) => { const p = V(...a), d = p.distanceTo(head), f = Math.cos(Math.atan2(p.x - h.x, p.z - h.z) - h.yaw); return { i, p, w: -Math.abs(d - (tall ? 4 : 3.2)) + f * .7 + (this.last === i ? -9 : 0) + Math.random() * 1.1 - (d < 2 ? 6 : 0) }; }).sort((a, b) => b.w - a.w); const ok = s.find(q => this.hit(head, q.p, solids) === null) || s[0]; this.last = ok.i; this.spot = ok.p; this.pos.copy(ok.p); this.aim.set(h.x, 1.12, h.z); this.shotT = 7 + Math.random() * 4; this.fresh = false; const a = Math.random() * 6.28; this.drift = V(Math.cos(a), .15, Math.sin(a)).multiplyScalar(this.calm ? 0 : .07);
      }
      this.pos.addScaledVector(this.drift, dt); this.pos.x = C(this.pos.x, -6.8, 6.8); this.pos.z = C(this.pos.z, -4.3, 4.3); this.aim.lerp(V(h.x, tall ? .9 - this.lift * .2 : 1.05, h.z), 1 - Math.exp(-dt * 2.6 * Math.max(1, spd * .6)));
    }
    c.position.copy(this.pos); c.lookAt(this.aim);
  }
}
