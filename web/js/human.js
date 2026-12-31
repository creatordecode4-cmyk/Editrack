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
    const rest = this.bones.head.getWorldQuaternion(Q()).invert(); this.headFwd = new T.Vector3(0, 0, 1).applyQuaternion(rest); this.arms = ['l', 'r'].map(s => ({ s, side: s === 'l' ? 1 : -1, up: this.bones['upperarm_' + s], low: this.bones['lowerarm_' + s], hand: this.bones['hand_' + s], mid: this.bones['middle_01_' + s], idx: this.bones['index_01_' + s], pin: this.bones['pinky_01_' + s], fingers: Object.values(this.bones).filter(b => /^(index|middle|ring|pinky)_0[123]_/.test(b.name) && b.name.endsWith('_' + s)).map(b => ({ b, q: b.quaternion.clone() })), L1: g('upperarm_' + s).distanceTo(g('lowerarm_' + s)), L2: g('lowerarm_' + s).distanceTo(g('hand_' + s)) }));
    this.rects = []; const fa = g('foot_l'), fb = g('ball_leaf_l'); this.toe = Math.hypot(fb.x - fa.x, fb.z - fa.z); this.ankleY = fa.y; this.stats = { slipMax: 0, slipSum: 0, slipT: 0 }; this.hands = null; this.held = { l: null, r: null }; this.grab = { l: null, r: null }; this.reach = 0; this.lean = 0; this.tapT = 0;
    // the standing clips turn hips and shoulders about 20 degrees away from the root: measure it and turn the root back, so that yaw is where the chest points
    this.off = {}; for (const n in this.act) { if (n.startsWith('turn')) { this.off[n] = 0; continue; } const d = this.act[n].getClip().duration; let sum = 0; for (let i = 0; i < 8; i++) { for (const k in this.act) this.act[k].setEffectiveWeight(k === n ? 1 : 0); this.act[n].time = d * i / 8; this.mixer.update(0); this.root.updateMatrixWorld(true); const l = g('upperarm_l'), r = g('upperarm_r'), a = g('thigh_l'), b = g('thigh_r'); sum += Math.atan2(r.z - l.z, l.x - r.x) * .6 + Math.atan2(b.z - a.z, a.x - b.x) * .4; } this.off[n] = Math.abs(sum / 8) < .06 ? 0 : -sum / 8; }
    this.saved = Object.values(this.bones).map(b => ({ b, q: b.quaternion.clone() }));
  }
  // things in the hands. grab: a wrist target in the room while he picks up or puts down
  hold(s, obj) { this.held[s] = obj; if (obj) obj.userData.fresh = true; } grabAt(s, t) { this.grab[s] = t; }
  place(x, z, yaw) { this.x = x; this.z = z; this.yaw = yaw; for (const f of this.feet) f.mode = 'new'; }
  follow(path) { this.path = path; this.pi = 0; this.s = 0; this.going = false; this.goalYaw = null; }
  get moving() { return !!this.path; }
  // body rides exactly on the smooth curve; heading follows the curve with limited turning speed and acceleration
  steer(dt, blocked) {
    let want = 0, wantYaw = this.goalYaw ?? this.yaw;
    if (this.path) {
      const p = this.path, rem = p.len - this.s; wantYaw = p.yawAt(this.s + (this.going ? .16 : .22)); const e = Math.abs(wrap(wantYaw - this.yaw)); if (e < 1.1) this.going = true;
      if (this.going && !blocked) { want = Math.min(this.cruise, Math.sqrt(2 * .75 * Math.max(rem, 0)) + .03); for (let d = 0; d < .6; d += .12) want = Math.min(want, 1.25 / Math.max(p.bend(this.s + d), .01) + d * .5); want *= T.MathUtils.clamp(1.25 - e, .12, 1); }
      if (rem < .006) { this.path = null; want = this.v = 0; this.x = p[p.length - 1].x; this.z = p[p.length - 1].z; }
    }
    this.v += T.MathUtils.clamp(want - this.v, -1.6 * dt, .95 * dt); if (this.v < .01 && !want) this.v = 0;
    const e = wrap(wantYaw - this.yaw), A = 4.2, max = 1.55, tv = Math.sign(e) * Math.min(max, Math.sqrt(2 * A * .55 * Math.abs(e)), Math.abs(e) * 5); this.yawV += T.MathUtils.clamp(tv - this.yawV, -A * dt, A * dt); this.yaw = wrap(this.yaw + this.yawV * dt); this.yawErr = Math.abs(e);
    if (this.path) { const p = this.path; this.s = Math.min(p.len, this.s + this.v * dt); const q = p.at(this.s); this.x = q.x; this.z = q.z; while (this.pi < p.length - 1 && p[this.pi].s < this.s) this.pi++; this.walked += this.v * dt; }
  }
  // one simulation step: position only (cheap, may run several times per frame)
  step(dt, blocked) {
    this.steer(dt, blocked); const wk = T.MathUtils.smoothstep(this.v, .05, .5); let sum = 0;
    for (const n in this.w) { const g = n === 'walk' ? wk : n === this.base ? 1 - wk : 0; this.w[n] = damp(this.w[n], g, n === 'walk' ? 9 : 5.5, dt); if (this.w[n] < .002) this.w[n] = 0; sum += this.w[n]; }
    for (const n in this.act) { const a = this.act[n], d = a.getClip().duration; if (n === 'walk') { if (this.v > .02) a.time = (a.time + dt * Math.max(this.v, .35) / this.meta.walk.speed) % d; } else if (this.w[n] > 0 || n === this.base) a.time = (a.time + dt * (this.rate || 1)) % d; else a.time = 0; a.setEffectiveWeight(this.w[n] / sum); }
    this.reach = T.MathUtils.clamp(this.reach + (this.hands || this.grab.l || this.grab.r ? dt / .95 : -dt / .7), 0, 1); for (const a of this.arms) a.k = T.MathUtils.clamp((a.k || 0) + (this.grab[a.s] || this.held[a.s] || (this.hands && this.hands[a.s]) ? dt / .95 : -dt / .7), 0, 1); this.tapT += dt; this.turnOff = 0; for (const n in this.w) this.turnOff += this.w[n] / sum * (this.off[n] || 0);
  }
  // pose for the frame that is drawn
  pose(dt, fast) {
    // three.js only rewrites a bone when its clip value changes, so undo last frame's corrections first. Without this they add up every frame and the spine slowly twists.
    for (const o of this.saved) o.b.quaternion.copy(o.q);
    const r = this.root; r.position.set(this.x, 0, this.z); r.rotation.y = this.yaw + this.turnOff; this.mixer.update(0); for (const o of this.saved) o.q.copy(o.b.quaternion); r.updateMatrixWorld(true);
    this.rise(dt); this.gaze(dt); for (const f of this.feet) this.plant(f, dt, fast); r.updateMatrixWorld(true); for (const a of this.arms) this.arm(a, dt); r.updateMatrixWorld(true);
  }
  // the clips stand with soft knees: lift the hips until the straighter leg is nearly extended (feet stay on the floor through the leg IK)
  rise(dt) {
    let up = .075; for (const f of this.feet) { const h = f.thigh.getWorldPosition(t1), a = f.foot.getWorldPosition(t2), p = f.mode === 'plant' ? f.pos : a, L = (f.L1 + f.L2) * .992, d = Math.hypot(h.x - p.x, h.z - p.z); up = Math.min(up, Math.sqrt(Math.max(L * L - d * d, 0)) + a.y - h.y); }
    this.lift = damp(this.lift || 0, T.MathUtils.clamp(up, 0, .075) * (1 - .6 * this.w.walk), 7, dt); this.root.position.y = this.lift; this.root.updateMatrixWorld(true);
  }
  get ease() { const k = this.reach; return k * k * k * (k * (k * 6 - 15) + 10); }
  // small lean from the lower spine while the hands work, then turn only neck and head to the target
  gaze(dt) {
    const right = V().set(-Math.cos(this.yaw), 0, Math.sin(this.yaw)), L = this.ease * .07; for (const n of ['spine_01', 'spine_02']) this.turn(this.bones[n], q2.setFromAxisAngle(right, -L * .5));
    const hq = this.bones.head.getWorldQuaternion(Q()), f = t2.copy(this.headFwd).applyQuaternion(hq), hy = Math.atan2(f.x, f.z), hp = Math.asin(T.MathUtils.clamp(-f.y, -1, 1)); let y = this.yaw + this.yawV * .22, p = .07;
    if (this.look) { const h = this.bones.head.getWorldPosition(t1), dx = this.look.x - h.x, dz = this.look.z - h.z; y = this.yaw + T.MathUtils.clamp(wrap(Math.atan2(dx, dz) - this.yaw), -.6, .6); p = T.MathUtils.clamp(Math.atan2(h.y + .09 - this.look.y, Math.hypot(dx, dz)), -.2, .36); }
    this.lookYaw = damp(this.lookYaw, T.MathUtils.clamp(wrap(y - this.yaw), -.6, .6), 3.2, dt); this.lookPitch = damp(this.lookPitch, p, 3.2, dt); const dy = T.MathUtils.clamp(wrap(this.yaw + this.lookYaw - hy), -.8, .8), dp = T.MathUtils.clamp(this.lookPitch - hp, -.5, .5);
    for (const [n, k] of [['neck_01', .4], ['head', .6]]) { q1.setFromAxisAngle(UP, dy * k); q2.setFromAxisAngle(right, -dp * k); this.turn(this.bones[n], q1.multiply(q2)); }
  }
  // hands to the controls: 2-bone IK, elbow low, palm down, small working movement
  arm(a, dt) {
    const e = a.k || 0, k = e * e * e * (e * (e * 6 - 15) + 10), F = V().set(Math.sin(this.yaw), 0, Math.cos(this.yaw)), R = V().set(-F.z, 0, F.x), G = this.grab[a.s], H = this.held[a.s], M0 = !G && !H && this.hands && this.hands[a.s];
    // target in body space [right, up, forward, tilt, grip]; it glides from one job to the next. Carrying: forearm forward at waist height.
    let g = null; if (G || M0) { const h = G || M0, dx = h[0] - this.x, dz = h[2] - this.z; g = [dx * R.x + dz * R.z, h[1], dx * F.x + dz * F.z, h[3], G ? 1 : 0]; } else if (H) g = [-a.side * .2, 1.03, .3, -.05, 1];
    if (k <= 0) { a.cur = g && g.slice(); return; } if (g) { a.cur = a.cur || g.slice(); const q = e < .3 ? 1 : 1 - Math.exp(-dt * 6.5); for (let i = 0; i < 5; i++) a.cur[i] += (g[i] - a.cur[i]) * q; } const h = a.cur; if (!h) return;
    const W = a.hand.getWorldPosition(V()), t = this.tapT + (a.side > 0 ? 0 : 1.7), wk = M0 ? k : 0, busy = T.MathUtils.smoothstep(Math.sin(t * .9), -.2, .5) * wk, grip = h[4];
    const P = V().set(this.x, h[1] + Math.max(0, Math.sin(t * 5.2)) * .012 * busy, this.z).addScaledVector(R, h[0] + Math.sin(t * .8) * .012 * wk).addScaledVector(F, h[2] + Math.sin(t * 1.3) * .008 * wk), tilt = h[3];
    P.lerpVectors(W, P, k); P.y += Math.sin(Math.PI * k) * .09; const S = a.up.getWorldPosition(V()), d = P.clone().sub(S), D = Math.min(d.length(), (a.L1 + a.L2) * .985); d.normalize(); P.copy(S).addScaledVector(d, D);
    const E = a.low.getWorldPosition(V()), pole = E.clone().sub(S).normalize().multiplyScalar(1 - k).add(V().set(0, -.86, 0).addScaledVector(R, -a.side * .42).addScaledVector(F, -.28).multiplyScalar(k)); pole.addScaledVector(d, -pole.dot(d)).normalize();
    const c = T.MathUtils.clamp((a.L1 * a.L1 + D * D - a.L2 * a.L2) / (2 * a.L1 * D), -1, 1), E2 = S.clone().addScaledVector(d, a.L1 * c).addScaledVector(pole, a.L1 * Math.sqrt(1 - c * c));
    for (const f of a.fingers) f.b.quaternion.slerp(f.q, .5 * k * (1 - grip * .55)); a.hand.updateMatrixWorld(true);   // open the curled idle hand
    this.turn(a.up, q2.setFromUnitVectors(E.clone().sub(S).normalize(), E2.clone().sub(S).normalize()).clone()); a.low.getWorldPosition(E); a.hand.getWorldPosition(W); this.turn(a.low, q2.setFromUnitVectors(W.clone().sub(E).normalize(), P.clone().sub(E).normalize()).clone());
    // wanted hand frame: fingers forward and a little down, thumb side inward
    const fd = F.clone().multiplyScalar(Math.cos(tilt)).addScaledVector(UP, -Math.sin(tilt)).addScaledVector(R, a.side * .16 * (1 - grip)).normalize(), sd = R.clone().multiplyScalar(a.side * (1 - grip)).addScaledVector(UP, grip * 1.001).normalize(); const M = (x, y) => { const X = x.clone().normalize(), Y = y.clone().addScaledVector(X, -y.dot(X)).normalize(); return Q().setFromRotationMatrix(new T.Matrix4().makeBasis(X, Y, V().crossVectors(X, Y))); };
    const cur = () => { const w = a.hand.getWorldPosition(V()); return M(a.mid.getWorldPosition(V()).sub(w), a.idx.getWorldPosition(V()).sub(a.pin.getWorldPosition(V()))); }, goal = M(fd, sd);
    const axis = P.clone().sub(a.low.getWorldPosition(E)).normalize(), dq = goal.clone().multiply(cur().invert()); let tw = 2 * Math.atan2(dq.x * axis.x + dq.y * axis.y + dq.z * axis.z, dq.w); tw = wrap(tw); this.turn(a.low, q2.setFromAxisAngle(axis, tw * .6 * k).clone());
    const full = goal.multiply(cur().invert()); this.turn(a.hand, Q().slerp(full, k));
    if (H) { a.hand.getWorldPosition(W); const m = a.mid.getWorldPosition(V()).sub(W).normalize(); const O = H.userData, at = V().copy(W).addScaledVector(m, .098).addScaledVector(R, a.side * .042), ry = this.yaw - Math.PI / 2 + (O.turn || 0); at.y -= .062; if (O.fresh) { O.fresh = false; O.dp = H.position.clone().sub(at); O.dr = wrap(H.rotation.y - ry); } const q = Math.exp(-dt * 7); O.dp.multiplyScalar(q); O.dr *= q; H.position.copy(at).add(O.dp); H.rotation.y = ry + O.dr; }   // the thing sits in the palm, upright
  }
  turn(b, dq) { b.getWorldQuaternion(q3); q3.premultiply(dq); b.parent.getWorldQuaternion(t4q); b.quaternion.copy(t4q.invert().multiply(q3)); b.updateMatrixWorld(true); }
  heading(f) { const a = f.foot.getWorldPosition(t1), b = this.bones['ball_' + f.s].getWorldPosition(t2); return Math.atan2(b.x - a.x, b.z - a.z); }
  plant(f, dt, fast) {
    const a = f.foot.getWorldPosition(f.anim || (f.anim = V())), c = this.meta.walk.contact[f.s], tt = this.act.walk.time * 30, walking = this.w.walk > .45, contact = walking ? !!c[Math.round(tt) % c.length] : true, ay = this.heading(f);
    if (f.mode === 'new' || (fast && walking)) { f.mode = 'free'; f.k = 0; f.pos.copy(a); f.yaw = ay; f.out.copy(a); if (fast && walking) return; }
    const dist = Math.hypot(a.x - f.pos.x, a.z - f.pos.z), other = this.feet[f.s === 'l' ? 1 : 0];
    if (walking) { if (f.mode === 'step') f.mode = 'free'; if (f.mode === 'free' && contact) { f.mode = 'plant'; f.pos.copy(f.out); f.yaw = f.yawOut ?? ay; } else if (f.mode === 'plant' && (!contact || dist > .22)) f.mode = 'free'; }
    else if (f.mode === 'free') { if (this.v < .25) { f.mode = 'plant'; f.pos.copy(f.out); f.yaw = f.yawOut ?? ay; } }
    else if (f.mode === 'plant' && other.mode !== 'step' && (dist > .07 || Math.abs(wrap(ay - f.yaw)) > .28)) { f.mode = 'step'; f.t = 0; f.from.copy(f.pos); f.fy = f.yaw; }
    let tx, ty = a.y - (this.lift || 0), tz, yaw;
    if (f.mode === 'plant') { f.k = Math.min(1, f.k + dt * 14); tx = f.pos.x; tz = f.pos.z; yaw = f.yaw; f.hold = f.hold || 0; f.rel = { x: tx - a.x, z: tz - a.z, y: wrap(yaw - ay) }; }
    else if (f.mode === 'step') {
      f.t += dt / .34; const u = Math.min(1, f.t), s = u * u * (3 - 2 * u), lead = this.yawV * .12; tx = f.from.x + (a.x - f.from.x) * s; tz = f.from.z + (a.z - f.from.z) * s; yaw = f.fy + wrap(ay + lead - f.fy) * s; ty += Math.sin(Math.PI * u) * .055; if (u >= 1) { f.mode = 'plant'; f.pos.set(a.x, 0, a.z); f.yaw = ay + lead; }
      f.rel = { x: tx - a.x, z: tz - a.z, y: wrap(yaw - ay) };
    } else { const k = Math.exp(-dt * 11); f.rel = f.rel || { x: 0, z: 0, y: 0 }; f.rel.x *= k; f.rel.z *= k; f.rel.y *= k; tx = a.x + f.rel.x; tz = a.z + f.rel.z; yaw = ay + f.rel.y; }
    // toes stop at the foot of the furniture: shorten the step instead of stepping into a cabinet
    for (const part of [1, .5]) { const px = tx + Math.sin(yaw) * this.toe * part, pz = tz + Math.cos(yaw) * this.toe * part; for (const c of this.rects) { const l = px - c[0], r = c[1] - px, u = pz - c[2], d = c[3] - pz, m = Math.min(l, r, u, d); if (m <= 0) continue; if (m === l) tx -= m; else if (m === r) tx += m; else if (m === u) tz -= m; else tz += m; break; } }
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
