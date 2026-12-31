// The mannequin: animation blending, steering along a path, planted feet (2-bone IK), look-at.
import * as T from 'three';
const V = () => new T.Vector3(), Q = () => new T.Quaternion(), UP = new T.Vector3(0, 1, 0);
const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
const t1 = V(), t2 = V(), t3 = V(), t4 = V(), q1 = Q(), q2 = Q(), q3 = Q();

export class Human {
  constructor(gltf, mesh) {
    this.root = gltf.scene; this.mesh = mesh; this.meta = gltf.userData.clips || gltf.scene.userData.clips; this.bones = {}; this.root.traverse(o => { if (o.isBone) this.bones[o.name] = o; });
    this.mixer = new T.AnimationMixer(this.root); this.act = {}; for (const c of gltf.animations) { const a = this.mixer.clipAction(c); a.play(); a.setEffectiveWeight(0); a.weight = 0; this.act[c.name] = a; }
    this.w = Object.fromEntries(Object.keys(this.act).map(k => [k, 0])); this.w.idle = 1; this.base = 'idle'; this.x = 0; this.z = 0; this.yaw = 0; this.v = 0; this.yawV = 0; this.path = null; this.pi = 1; this.cruise = 1.02; this.look = null; this.lookYaw = 0; this.lookPitch = 0; this.walked = 0; this.phase = 0;
    this.root.updateMatrixWorld(true); const g = n => this.bones[n].getWorldPosition(V()); this.feet = ['l', 'r'].map(s => ({ s, thigh: this.bones['thigh_' + s], calf: this.bones['calf_' + s], foot: this.bones['foot_' + s], L1: g('thigh_' + s).distanceTo(g('calf_' + s)), L2: g('calf_' + s).distanceTo(g('foot_' + s)), mode: 'free', k: 0, pos: V(), yaw: 0, from: V(), t: 0, slip: 0, out: V() }));
    this.ankleY = g('foot_l').y; this.stats = { slipMax: 0, slipSum: 0, slipT: 0 };
  }
  place(x, z, yaw) { this.x = x; this.z = z; this.yaw = yaw; for (const f of this.feet) f.mode = 'new'; }
  follow(path) { this.path = path; this.pi = 1; }
  get moving() { return !!this.path; }
  steer(dt, blocked) {
    let want = 0, wantYaw = this.goalYaw ?? this.yaw;
    if (this.path) {
      const p = this.path; let rem = 0; const last = p[p.length - 1];
      while (this.pi < p.length - 1 && Math.hypot(p[this.pi].x - this.x, p[this.pi].z - this.z) < .32) this.pi++;
      rem = Math.hypot(p[this.pi].x - this.x, p[this.pi].z - this.z); for (let i = this.pi; i < p.length - 1; i++) rem += Math.hypot(p[i + 1].x - p[i].x, p[i + 1].z - p[i].z);
      const tx = p[this.pi].x - this.x, tz = p[this.pi].z - this.z; wantYaw = rem < .12 ? this.yaw : Math.atan2(tx, tz); const e = Math.abs(wrap(wantYaw - this.yaw));
      want = this.cruise * T.MathUtils.clamp(1.15 - e * 1.1, 0, 1) * Math.min(1, .22 + rem * 1.15); if (this.v < .08 && e > .5) want = 0; if (blocked) want = 0;
      if (rem < .05) { this.path = null; want = 0; this.x = damp(this.x, last.x, 6, dt); this.z = damp(this.z, last.z, 6, dt); }
    }
    this.v += T.MathUtils.clamp(want - this.v, -2.4 * dt, 1.7 * dt); if (this.v < .01 && !want) this.v = 0;
    const e = wrap(wantYaw - this.yaw), max = this.v > .3 ? 2.1 : 1.9, tv = T.MathUtils.clamp(e * 4, -max, max); this.yawV = damp(this.yawV, tv, 10, dt); this.yaw = wrap(this.yaw + this.yawV * dt);
    this.x += Math.sin(this.yaw) * this.v * dt; this.z += Math.cos(this.yaw) * this.v * dt; this.walked += this.v * dt; this.yawErr = Math.abs(e);
  }
  // one simulation step: position only (cheap, may run several times per frame)
  step(dt, blocked) {
    this.steer(dt, blocked); const wk = T.MathUtils.smoothstep(this.v, .05, .5); let sum = 0;
    for (const n in this.w) { const g = n === 'walk' ? wk : n === this.base ? 1 - wk : 0; this.w[n] = damp(this.w[n], g, n === 'walk' ? 9 : 5.5, dt); if (this.w[n] < .002) this.w[n] = 0; sum += this.w[n]; }
    for (const n in this.act) { const a = this.act[n], d = a.getClip().duration; if (n === 'walk') { if (this.v > .02) a.time = (a.time + dt * Math.max(this.v, .35) / this.meta.walk.speed) % d; } else if (this.w[n] > 0 || n === this.base) a.time = (a.time + dt * (this.rate || 1)) % d; else a.time = 0; a.setEffectiveWeight(this.w[n] / sum); }
  }
  // pose for the frame that is drawn
  pose(dt, fast) {
    const r = this.root; r.position.set(this.x, 0, this.z); r.rotation.y = this.yaw; this.mixer.update(0); r.updateMatrixWorld(true); this.gaze(dt); for (const f of this.feet) this.plant(f, dt, fast); r.updateMatrixWorld(true);
  }
  gaze(dt) {
    let y = 0, p = 0; if (this.look) { const h = this.bones.head.getWorldPosition(t1); const dx = this.look.x - h.x, dz = this.look.z - h.z, d = Math.hypot(dx, dz); y = wrap(Math.atan2(dx, dz) - this.yaw); p = Math.atan2(h.y + .08 - this.look.y, d); if (Math.abs(y) > 1.75) { y = 0; p = 0; } y = T.MathUtils.clamp(y, -1.05, 1.05); p = T.MathUtils.clamp(p, -.35, .62); }
    this.lookYaw = damp(this.lookYaw, y, 4, dt); this.lookPitch = damp(this.lookPitch, p, 4, dt); const s = this.look ? 1 : 1;
    for (const [n, k] of [['spine_03', .16], ['neck_01', .34], ['head', .5]]) { const b = this.bones[n]; q1.setFromAxisAngle(UP, this.lookYaw * k * s); t1.set(Math.cos(this.yaw), 0, -Math.sin(this.yaw)); q2.setFromAxisAngle(t1, this.lookPitch * k * s); this.turn(b, q1.multiply(q2)); }
  }
  turn(b, dq) { b.getWorldQuaternion(q3); q3.premultiply(dq); b.parent.getWorldQuaternion(t4q); b.quaternion.copy(t4q.invert().multiply(q3)); b.updateMatrixWorld(true); }
  plant(f, dt, fast) {
    const a = f.foot.getWorldPosition(f.anim || (f.anim = V())), c = this.meta.walk.contact[f.s], tt = this.act.walk.time * 30, walking = this.w.walk > .45, contact = walking ? !!c[Math.round(tt) % c.length] : true, ay = this.yaw;
    if (f.mode === 'new' || (fast && walking)) { f.mode = 'free'; f.k = 0; f.pos.copy(a); f.yaw = ay; f.out.copy(a); if (fast && walking) return; }
    const dist = Math.hypot(a.x - f.pos.x, a.z - f.pos.z), other = this.feet[f.s === 'l' ? 1 : 0];
    if (walking) { if (f.mode === 'step') f.mode = 'free'; if (f.mode === 'free' && contact) { f.mode = 'plant'; f.pos.copy(f.out); f.yaw = f.yawOut ?? ay; } else if (f.mode === 'plant' && (!contact || dist > .22)) f.mode = 'free'; }
    else if (f.mode === 'free') { if (this.v < .25) { f.mode = 'plant'; f.pos.copy(f.out); f.yaw = f.yawOut ?? ay; } }
    else if (f.mode === 'plant' && other.mode !== 'step' && (dist > .075 || Math.abs(wrap(ay - f.yaw)) > .3)) { f.mode = 'step'; f.t = 0; f.from.copy(f.pos); f.fy = f.yaw; }
    let tx, ty = a.y, tz, yaw;
    if (f.mode === 'plant') { f.k = Math.min(1, f.k + dt * 14); tx = f.pos.x; tz = f.pos.z; yaw = f.yaw; f.hold = f.hold || 0; f.rel = { x: tx - a.x, z: tz - a.z, y: wrap(yaw - ay) }; }
    else if (f.mode === 'step') {
      f.t += dt / .34; const u = Math.min(1, f.t), s = u * u * (3 - 2 * u), lead = this.yawV * .12; tx = f.from.x + (a.x - f.from.x) * s; tz = f.from.z + (a.z - f.from.z) * s; yaw = f.fy + wrap(ay + lead - f.fy) * s; ty = a.y + Math.sin(Math.PI * u) * .055; if (u >= 1) { f.mode = 'plant'; f.pos.set(a.x, 0, a.z); f.yaw = ay + lead; }
      f.rel = { x: tx - a.x, z: tz - a.z, y: wrap(yaw - ay) };
    } else { const k = Math.exp(-dt * 11); f.rel = f.rel || { x: 0, z: 0, y: 0 }; f.rel.x *= k; f.rel.z *= k; f.rel.y *= k; tx = a.x + f.rel.x; tz = a.z + f.rel.z; yaw = ay + f.rel.y; }
    this.ik(f, t1.set(tx, Math.max(ty, this.ankleY * .8), tz), wrap(yaw - ay)); f.foot.getWorldPosition(t2);
    if (f.mode === 'plant' && f.was === 'plant' && dt > 0) { const s = Math.hypot(t2.x - f.out.x, t2.z - f.out.z) / dt; this.stats.slipMax = Math.max(this.stats.slipMax, s); this.stats.slipSum += s * dt; this.stats.slipT += dt; }
    f.was = f.mode; f.out.copy(t2); f.yawOut = yaw;
  }
  ik(f, target, dyaw) {
    const H = f.thigh.getWorldPosition(V()), K = f.calf.getWorldPosition(V()), A = f.foot.getWorldPosition(V()), fq = f.foot.getWorldQuaternion(Q()), P = target.clone();
    const d = P.clone().sub(H); let D = d.length(); const mx = (f.L1 + f.L2) * .9985; if (D > mx) { D = mx; d.setLength(D); P.copy(H).add(d); } d.normalize();
    const pole = K.clone().sub(H); pole.addScaledVector(d, -pole.dot(d)); if (pole.lengthSq() < 1e-6) pole.set(Math.sin(this.yaw), 0, Math.cos(this.yaw)).addScaledVector(d, -d.dot(t3.set(Math.sin(this.yaw), 0, Math.cos(this.yaw)))); if (dyaw) { pole.applyAxisAngle(UP, dyaw * .5); pole.addScaledVector(d, -pole.dot(d)); } pole.normalize();
    const c = T.MathUtils.clamp((f.L1 * f.L1 + D * D - f.L2 * f.L2) / (2 * f.L1 * D), -1, 1), s = Math.sqrt(1 - c * c), K2 = H.clone().addScaledVector(d, f.L1 * c).addScaledVector(pole, f.L1 * s);
    this.turn(f.thigh, q2.setFromUnitVectors(K.clone().sub(H).normalize(), K2.clone().sub(H).normalize()).clone()); f.calf.getWorldPosition(K); f.foot.getWorldPosition(A);
    this.turn(f.calf, q2.setFromUnitVectors(A.clone().sub(K).normalize(), P.clone().sub(K).normalize()).clone());
    q1.setFromAxisAngle(UP, dyaw).multiply(fq); f.foot.parent.getWorldQuaternion(q2); f.foot.quaternion.copy(q2.invert().multiply(q1)); f.foot.updateMatrixWorld(true);
  }
}
const t4q = Q();
