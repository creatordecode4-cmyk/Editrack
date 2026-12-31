// A team run: one Claude answer per round holds four separate minds; the characters talk, share machines, wait for each other and work with real objects; the world rules answer.
// The same code plays a saved run without any Claude call.
import * as T from 'three';
import { ITEMS, qtyText, itemOf } from './items.js'; import { Lab, MACHINES, POWERED, JOBS, START, HEAVY, SITE } from './rules.js'; import { CREW, IDS, PIT } from './crew.js'; import { SITES, ROAD, siteOf, infoOf } from './places.js'; import { Actor, traffic, near } from './actor.js';
import { Brain, question, reportQuestion, clean, cleanReport, why } from './brain.js'; import { save } from './store.js';
const PI = Math.PI, FAR = 3.2, WAIT = 260;
// put: where things are set down, load: he stands here to load the furnace, door: things go inside the machine
export const PLACES = {
  hood: { x: 5.90, z: -2.75, yaw: PI / 2, l: [6.22, 1.03, -2.95, .3], r: [6.22, 1.03, -2.55, .3], eye: [[6.45, 1.0, -2.75], [6.5, 1.25, -2.9]], put: { l: [6.26, .885, -3.08], r: [6.26, .885, -2.72] } },
  furnace: { x: 5.60, z: 1.22, yaw: PI / 2, l: [5.90, 1.04, 1.10, -.1], r: [5.91, .97, 1.36, .05], eye: [[6.1, 1.08, 1.25], [6.05, 1.03, .1]], load: { x: 5.52, z: .1, yaw: PI / 2 }, put: { l: [6.0, 1.0, 0], r: [6.0, 1.0, .2] }, door: 1 },
  coater: { x: 3.72, z: 2.92, yaw: 0, l: [3.95, 1.08, 3.22, 0], r: [3.48, 1.17, 3.24, 0], eye: [[3.75, 1.25, 3.46], [3.46, 1.17, 3.43]], put: { l: [3.86, 1.1, 3.4], r: [3.6, 1.1, 3.4] }, door: 1 },
  probe: { x: 2.05, z: .80, yaw: PI, l: [1.85, 1.21, .43, .5], r: [2.25, 1.21, .43, .5], eye: [[2.05, 1.06, .18], [2.80, 1.0, .3]], put: { l: [1.62, .905, .42], r: [2.52, .905, .42] } },
  sem: { x: -1.02, z: .56, yaw: PI, l: [-1.22, 1.01, .20, .15], r: [-.72, 1.03, .22, .3], eye: [[-.83, 1.25, -.24], [-1.5, 1.25, -.24], [-.9, .96, .1]], put: { l: [-1.5, .935, .22], r: [-.5, .935, .2] } },
  scope: { x: -1.55, z: -3.51, yaw: PI, l: [-1.68, 1.05, -3.92, .1], r: [-1.42, 1.05, -3.92, .1], eye: [[-1.55, 1.12, -4.1], [-1.55, 1.3, -4.15]], put: { l: [-1.95, .905, -3.9], r: [-1.12, .905, -3.9] } },
  pc: { x: 2.40, z: -1.04, yaw: 0, l: [2.49, .985, -.68, .1], r: [2.31, .985, -.68, .1], eye: [[2.4, 1.15, -.4], [2.4, .93, -.62]], put: { l: [2.75, .905, -.6], r: [2.02, .905, -.6] } },
  desk: { x: 2.20, z: -3.42, yaw: PI, l: [2.11, .985, -3.8, .1], r: [2.29, .985, -3.8, .1], eye: [[2.25, 1.12, -4.2], [2.2, .93, -3.92]], put: { l: [1.9, .905, -3.85], r: [2.6, .905, -3.85] } },
  board: { x: .55, z: 3.90, yaw: 0, l: null, r: [.40, 1.38, 4.30, -.5], eye: [[.4, 1.5, 4.44], [.9, 1.35, 4.44]], put: { l: [.7, 1, 4.2], r: [.4, 1, 4.2] } }
};
// the same for the mine, in metres of the mine; the whole mine lies MX metres along x in the shared simulation
const MX = SITES.mine.off, STONE = {
  face: { x: 1.5, z: -10.72, yaw: PI, l: [1.31, 1.16, -11.16, .2], r: [1.69, 1.16, -11.16, .2], eye: [[1.5, 1.15, -11.27], [1.3, 1.9, -12.9], [2.1, 1.4, -12.9]] },
  dig: { x: -6.03, z: -1.9, yaw: -PI / 2, l: [-6.41, 1.17, -1.68, .1], r: [-6.41, 1.17, -2.12, .1], eye: [[-6.75, 1.15, -1.9], [-14, 1.6, -7], [-14, 2.4, -5]] },
  crusher: { x: 10.6, z: -3.73, yaw: PI, l: [10.38, 1.17, -4.11, .1], r: [10.82, 1.17, -4.11, .1], eye: [[10.6, 1.15, -4.45], [6.3, 2.6, -6.9], [10.6, 1.5, -7]] },
  washer: { x: 10.4, z: 3.03, yaw: 0, l: [10.62, 1.17, 3.41, .1], r: [10.18, 1.17, 3.41, .1], eye: [[10.4, 1.15, 3.75], [11.5, 1.6, 5.6], [8, 1.5, 5.6]] },
  bench: { x: -.2, z: 7.53, yaw: 0, l: [.02, 1.04, 7.92, .2], r: [-.42, 1.04, 7.92, .2], eye: [[-.35, .98, 8.2], [.15, 1.1, 8.3], [-.8, 1, 8.3]], put: { l: [.05, .915, 8.08], r: [-.12, .915, 8.08] } },
  office: { x: -5.7, z: 7.33, yaw: 0, l: [-5.61, 1.0, 7.86, .1], r: [-5.79, 1.0, 7.86, .1], eye: [[-5.7, 1.1, 8.2], [-5.7, .97, 8.0], [-5.25, .98, 8.1]] },
  barrel: { x: 3.15, z: 2.84, yaw: 0, eye: [[3.15, .9, 3.5]] }
};
for (const k in STONE) { const p = STONE[k], X = a => a && [a[0] + MX, ...a.slice(1)]; PLACES[k] = { in: 'mine', x: p.x + MX, z: p.z, yaw: p.yaw, l: X(p.l), r: X(p.r), eye: p.eye.map(X), put: p.put && { l: X(p.put.l), r: X(p.put.r) } }; }
const TOP = [3.15 + MX, .885, 3.42], door = id => { const s = SITES[id], e = s.exit; return { x: e.x + s.off, z: e.z, yaw: e.yaw }; };
const homeOf = (id, at) => at === 'mine' ? [PIT[id][0] + MX, PIT[id][1], PIT[id][2]] : CREW[id].home;
export const TRIP = 13;   // seconds a journey takes to watch
const TRAY = { x: 3.34, z: -1.04, yaw: 0, slot: i => [3.62 - (i % 4) * .15, .905, -.58] };
const ROUND = ['hood', 'furnace', 'coater', 'probe', 'sem', 'scope', 'pc', 'board'], AT = { hood: 'Fume hood par kaam', furnace: 'Furnace dekh raha hai', coater: 'Coating machine par', probe: 'Transistor test par', sem: 'SEM par', scope: 'Microscope par', pc: 'Design computer par', board: 'Whiteboard par', face: 'Patthar ki jaanch', dig: 'Excavator chala raha hai', crusher: 'Crusher par', washer: 'Dhulai machine par', bench: 'Sample table par', office: 'Office desk par' }, ROUND_MINE = ['face', 'dig', 'crusher', 'washer', 'bench', 'office'];
export class Run {
  constructor(ctx, ui) { this.c = ctx; this.ui = ui; this.on = false; this.ids = IDS; this.team = []; this.a = {}; this.reset(); }
  get rack() { return this.c.rack; } get nav() { return this.c.nav; } get focus() { return this.a[this.follow] || this.team[0]; }
  reset() { this.lock = {}; this.line = {}; this.rackAt = {}; this.wafers = {}; this.loose = []; this.done = {}; this.wantDone = {}; this.speaker = null; this.phase = ''; this.turn = null; this.msg = ''; this.early = []; }
  // make the bodies. After a quality change everyone keeps place, work and what they carry
  people(world, man, low) { for (const id of this.ids) { const a = this.a[id] = this.a[id] || new Actor(id); if (!a.h) a.start = homeOf(id, START[id]); a.floor = infoOf(a.h ? siteOf(a.x) || 'lab' : START[id]).colliders; a.body(world, man, low); } this.team = this.ids.map(i => this.a[i]); world.people = this.team; this.follow = this.follow || this.ids[0]; if (this.on) this.rebuilt(); else this.wander(); }
  crew(ids) { this.ids = ids; }
  // where somebody is: 'lab', 'mine' or null while travelling
  at(a) { return siteOf(a.x); }
  // put a person down somewhere: at the start of a run, or when a journey is broken off
  settle(a, at) { const [x, z, yaw] = homeOf(a.id, at); a.road = null; a.h.path = null; a.h.goalYaw = yaw; a.h.place(x, z, yaw); this.ground(a, at); this.c.moved?.(a); }
  ground(a, at) { a.floor = a.h.rects = infoOf(at).colliders; }
  wander() { this.halt(); this.mineNow = { rock: 180, sand: 120, wash: 70, store: 0, trucks: 0 }; for (const a of this.team) if (!this.at(a)) this.settle(a, a.road?.to || 'lab'); this.team.forEach((a, i) => { a.job = this.round(a, i); }); }
  live(max, seed = (Math.random() * 2 ** 32) >>> 0) { this.begin(); this.brain = new Brain(max); const start = Object.fromEntries(this.ids.map(i => [i, START[i]])); this.lab = new Lab(seed, start); this.rec = { v: 2, start, id: 'r' + Date.now().toString(36), at: Date.now(), max: this.brain.max, seed, team: this.ids.slice(), calls: 0, log: [], end: '', report: null }; this.replaying = false; this.know = Object.fromEntries(this.ids.map(i => [i, { heard: [], saw: [], notes: [] }])); this.start(); }
  replay(rec) { this.begin(); this.lab = new Lab(rec.seed, rec.start); this.rec = rec; this.replaying = true; this.brain = null; this.start(); }
  start() { this.on = true; for (const a of this.team) { const at = this.rec.start?.[a.id] || 'lab'; if (this.at(a) !== at) this.settle(a, at); } this.mineNow = this.rec.start ? this.pit() : null; this.stat = { h: this.lab.s.h, money: this.lab.s.money, power: true }; this.clock = this.stat.h; this.stockNow = { ...this.lab.s.stock }; this.rack.stock(this.stockNow); this.sent = { ...this.stockNow }; this.job = this.play(); this.ui.begin(this); }
  pit() { const m = this.lab.s.mine; return { rock: m.rock[0], sand: m.sand[0], wash: m.wash[0], store: m.store[0], trucks: m.trucks.length }; }
  begin() { this.halt(); this.ended = false; this.c.power(true); }
  halt() { this.brain?.stop(); this.on = false; this.job = null; this.ans = null; this.gen = (this.gen || 0) + 1; for (const a of this.team) { a.job = null; a.clear(); a.h.path = null; a.wantTo = null; a.status = ''; a.stop = null; a.spot = null; a.key = null; } for (const o of this.loose) o.o.removeFromParent(); for (const k in this.wafers) this.wafers[k].o?.removeFromParent(); this.reset(); }
  stop() { if (!this.on) return; if (this.replaying) { this.halt(); this.ui.end(this, 'Replay band kiya'); return; } this.finish('Aapne run roka'); }
  finish(end) { if (this.ended) return; this.ended = true; const live = !this.replaying; if (live) { this.rec.end = end; this.rec.calls = this.brain.used; if (this.rec.log.length) this.persist(); } this.halt(); this.ui.end(this, end); }
  async persist() { const ok = await save(this.rec); this.ui.saved(ok); }
  rebuilt() { this.rack.stock(this.stockNow); const re = q => { const o = this.rack.make(q.id); o.position.copy(q.o.position); o.rotation.copy(q.o.rotation); o.visible = q.o.visible; o.userData.turn = q.o.userData.turn; this.c.scene.add(o); return o; }; for (const q of this.loose) q.o = re(q); for (const k in this.wafers) if (this.wafers[k].o) this.wafers[k].o = re({ id: 'wafer', o: this.wafers[k].o }); for (const a of this.team) for (const s of 'lr') if (a.held[s]) { const w = Object.values(this.wafers).find(w => w.by === a.id), o = a.held[s] === 'wafer' && w ? w.o : re({ id: a.held[s], o: a.obj[s] }); a.obj[s] = o; a.h.hold(s, o); } this.c.power(this.stat.power !== false); }
  // ---- time ----
  tick(dt) { this.secs = (this.secs || 0) + dt;
    this.dt = dt; for (const q of this.loose) if (q.to) q.o.position.lerp(q.to, 1 - Math.exp(-dt * 9)); for (const k in this.wafers) { const w = this.wafers[k]; if (w.to && w.o) w.o.position.lerp(w.to, 1 - Math.exp(-dt * 9)); }
    for (const k in this.lock) { const L = this.lock[k]; if (L.leaving && near(this.a[L.by], k === 'tray' ? TRAY : PLACES[k]) > .85) delete this.lock[k]; }
    const g = this.gen; for (const a of this.team) if (a.job) { const r = a.job.next(); if (g !== this.gen) return; if (r.done) a.job = null; }
    if (this.job) { const r = this.job.next(); if (g === this.gen && r.done) { this.job = null; this.on = false; } } if (this.on) { const c = this.clockTo ?? this.clock; if (c > this.clock) this.clock = Math.min(c, this.clock + dt * Math.max(.35, (c - this.clock) * .6)); }
  }
  *wait(t) { while (t > 0) { t -= this.dt; yield; } }
  say1(a, s) { if (a.status !== s) { a.status = s; this.ui.status(a); } }
  // ---- walking ----
  bodies(a, p) { const L = []; for (const b of this.team) { if (b === a) continue; const d = near(a, b); if (b.h.path && !b.wait && a.wait !== b) continue; const r = Math.min(.7, d - .04, p ? near(b, p) - .04 : 9); if (r > .2) L.push({ x: b.x, z: b.z, r }); } const v = this.c.visitor?.(); if (v) { const r = Math.min(.6, near(a, v) - .05, near(v, p) - .04); if (r > .2) L.push({ x: v.x, z: v.z, r }); } return L; }
  *route(a, p) { while (this.planning && this.planning !== a) yield; this.planning = a; const it = this.legs(a, p, this.bodies(a, p)), g = this.gen; try { for (;;) { while (performance.now() > this.c.until()) { yield; if (g !== this.gen) return null; } const r = it.next(); if (r.done) return r.value; } } finally { it.return(); this.planning = null; } }
  // an open standing place can be reached from any side: arrive the way the path comes, then turn
  *legs(a, p, B) { const A = { x: a.x, z: a.z, yaw: a.h.yaw, atWork: true }; if (!p.any) return yield* this.nav.plan(A, p, B); const w = this.nav.path(A, p), n = w && w.length, y0 = n > 1 ? Math.atan2(p.x - w[n - 2].x, p.z - w[n - 2].z) : Math.atan2(p.x - a.x, p.z - a.z); for (const t of [0, .5, -.5, 1, -1, 1.6, -1.6, 2.4, -2.4, PI]) { const r = yield* this.nav.plan(A, { x: p.x, z: p.z, yaw: y0 + t }, B); if (r) return r; } return null; }
  // two who block each other: both replanning in step would last for ever, so from the second time one steps aside and gives the other time to go
  *go(a, p) {
    let bad = 0, still = 0; a.wantTo = p;
    for (;;) {
      const h = a.h, d = near(a, p);
      if (!h.path) {
        if (d < .03) { h.goalYaw = p.yaw; if (h.v < .02 && h.yawErr < .06 && Math.abs(h.yawV) < .12) return; }
        else {
          const sq = this.team.find(b => b !== a && near(b, p) < .5); if (sq) { this.nudge(sq); still += this.dt; if (still < 25) { yield; continue; } }   // somebody stands there: ask the idle one to step aside, wait for the busy one
          const r = d < .32 ? null : yield* this.route(a, p); if (r) { a.h.follow(r); a.stuck = 0; } else { const q = d < .8 && this.nav.short({ x: h.x, z: h.z, yaw: h.yaw }, p); if (q) h.follow(q); else { bad++; for (const b of this.team) if (b !== a && near(a, b) < 1.6) this.nudge(b); yield* this.wait(.5); if (bad > 6) { const r2 = this.nav.route({ x: a.x, z: a.z, yaw: a.h.yaw, atWork: true }, p, []); if (r2) a.h.follow(r2); else if (p.any) return; else if (bad > 12 && !this.team.some(b => b !== a && near(b, p) < .6)) { a.h.place(p.x, p.z, p.yaw); this.jumps = (this.jumps || 0) + 1; } } } }
        }
      } else if (a.stuck > .8 && h.v < .02) { const b = a.wait; h.path = null; a.stuck = 0; if (b?.h) { this.nudge(b); const J = a.jam, n = J && J.b === b && this.secs - J.t < 5 ? J.n + 1 : 1, low = this.team.indexOf(a) > this.team.indexOf(b); a.jam = { b, n, t: this.secs }; if (low ? b.wait === a || n > 1 : n > 5) { const s = this.spot(b, { min: .9, max: 2, from: a, not: a }), r = s && (yield* this.route(a, s)); if (r) { a.h.follow(r); while (a.h.path && a.stuck < 1.2) yield; a.h.path = null; } yield* this.wait(n > 1 ? .5 + n % 4 * .5 : 0); a.jam.t = this.secs; } } yield* this.wait(.2); }
      yield;
    }
  }
  nudge(b) { if (b.id && !b.job && !b.h.path && b.h.v < .01) { const s = this.spot(b, { min: .9, max: 2.6, not: b }); if (s) b.job = this.aside(b, s); } }
  *aside(b, s) { yield* this.go(b, s); }
  // a free place to stand: not in front of a machine or the rack, not next to somebody
  spot(c, { min = .9, max = 2.4, from = null, not = null, face = c, gap = .85 } = {}) {
    let best = null; const lab = c.x < 150, keep = [...Object.values(PLACES), door('mine'), TRAY, PLACES.furnace.load, { x: -3.62, z: 1.7 }, { x: -3.62, z: 2.5 }, { x: -3.62, z: 3.3 }];
    for (let r = min; r <= max; r += .25) for (let i = 0; i < 20; i++) { const t = i / 20 * 2 * PI, x = c.x + Math.sin(t) * r, z = c.z + Math.cos(t) * r; if (lab && x < -4.1 || !this.nav.open(x, z)) continue; const p = { x, z }; if (this.nav.gap(x, z) < .4 || keep.some(k => near(k, p) < .72)) continue; let bad = false, push = 0; for (const b of this.team) if (b !== not) { const d = Math.min(near(b, p), b.wantTo ? near(b.wantTo, p) : 9); if (d < gap) bad = true; push += Math.max(0, 1.3 - d); } if (bad) continue; const cost = r * .6 + (from ? near(from, p) * .5 : 0) + push * .8; if (!best || cost < best.cost) best = { x, z, yaw: Math.atan2(face.x - x, face.z - z), any: true, cost }; }
    return best;
  }
  // ---- sharing machines: one user, the others queue at a distance ----
  *claim(a, key, near1, label) {
    const f = () => this.lock[key] && this.lock[key].by !== a.id, L = this.line[key] = this.line[key] || []; let t = 0, told = false; if (!f() && !(L.length && L[0] !== a)) { this.lock[key] = { by: a.id }; return true; } L.push(a);
    try { while (f() || L[0] !== a) { if (!told) { told = true; this.say1(a, `Intezaar: ${label} busy hai`); this.waits = (this.waits || 0) + 1; } if (near1 && near(a, near1) > 2.9 || near(a, near1 || a) < 1.05) { const s = this.spot(near1, { min: 1.3, max: 2.4, from: a, not: a }); if (s) yield* this.go(a, s); } if ((t += this.dt) > WAIT) return false; yield; } this.lock[key] = { by: a.id }; return true; } finally { L.splice(L.indexOf(a), 1); }
  }
  free(key) { const L = this.lock[key]; if (L) L.leaving = true; } unlock(key) { delete this.lock[key]; }
  // ---- hands ----
  *pick(a, id, s, from) {
    const side = s === 'l' ? 1 : -1, p = from ? from.o.position : this.rack.pos[id], y = p.y + .064, h = a.h; let t;
    if (from) { const F = [Math.sin(h.yaw), Math.cos(h.yaw)], R = [-F[1], F[0]]; t = [p.x - F[0] * .1 - R[0] * side * .04, y, p.z - F[1] * .1 - R[1] * side * .04, .05]; } else t = [p.x + .1, y, p.z + side * .04, 0];
    a.look([p.x, p.y + .05, p.z]); h.grabAt(s, t); yield* this.wait(1.15); let o; if (from) { o = from.o; o.visible = true; from.to = null; this.loose = this.loose.filter(q => q !== from); } else { o = this.rack.make(id); o.position.set(p.x, p.y, p.z); if (id === 'wafer') o.userData.turn = PI / 2; this.c.scene.add(o); this.stockNow[id]--; this.rack.stock(this.stockNow); } a.held[s] = id; a.obj[s] = o; a.h.hold(s, o); a.h.grabAt(s, null); yield* this.wait(.7); a.look(null);
  }
  *put(a, s, q, hide, w) { const o = a.obj[s], id = a.held[s], h = a.h, side = s === 'l' ? 1 : -1, F = [Math.sin(h.yaw), Math.cos(h.yaw)], R = [-F[1], F[0]]; a.look([q[0], q[1] + .05, q[2]]); h.grabAt(s, [q[0] - F[0] * .1 - R[0] * side * .04, q[1] + .068, q[2] - F[1] * .1 - R[1] * side * .04, .05]); yield* this.wait(1.1); a.h.hold(s, null); const o2 = a.obj[s]; a.obj[s] = null; a.held[s] = null; const e = w || { id }; e.o = o2; e.to = new T.Vector3(...q); if (hide) o2.visible = false; if (!w) this.loose.push(e); yield* this.wait(.35); a.h.grabAt(s, null); return e; }
  *toTray(a) { const k = Object.keys(this.wafers).find(k => this.wafers[k].by === a.id); if (!k) return; const w = this.wafers[k]; this.say1(a, `${k} tray par rakh raha hai`); if (!(yield* this.claim(a, 'tray', TRAY, 'Wafer tray'))) return; yield* this.go(a, TRAY); const n = +k.slice(1) - 1, old = this.wafers['W' + (n - 3)]; if (old?.o && !old.by && old.slot === n % 4) old.o.visible = false; w.slot = n % 4; yield* this.put(a, 'l', TRAY.slot(n), false, w); w.by = null; this.unlock(k); this.free('tray'); }
  // ---- one job. r is the record a replay reads back ----
  *act(a, r, last) {
    const ui = this.ui, L = this.lab, x = r.x, live = !this.replaying, me = a.id, turn = this.turn, J = JOBS[x.do]; let w = null;
    if (x.after && x.after !== me && this.a[x.after] && !this.done[x.after] && (J || !live)) {   // hand over: wait until a teammate is through
      yield* this.toTray(a); let k = x.after, loop = false; for (let i = 0; i < 4 && k; i++) { if (k === me) loop = true; k = this.wantDone[k]; } if (!loop) { this.wantDone[me] = x.after; this.say1(a, `${CREW[x.after].name} ke kaam ka intezaar`); let t = 0; while (!this.done[x.after] && (t += this.dt) < WAIT) yield; this.wantDone[me] = null; if (live) L.cur[me] = Math.max(L.cur[me], L.cur[x.after] || 0); }
    }
    if (x.do === 'help' || x.do === 'watch' || x.do === 'wait') return yield* this.beside(a, r);
    const paper = ['order', 'repair', 'design', 'check'].includes(x.do), fresh = x.use.some(u => u.id === 'wafer');
    if (live) {
      if (J?.wafer && !fresh) { const coming = () => this.team.some(b => b !== a && !this.done[b.id] && this.wantDone[b.id] !== me && turn.steps[b.id]?.some(s => s.ok == null && !s.refused && s.x.use.some(u => u.id === 'wafer') && JOBS[s.x.do]?.wafer)); w = this.pickWafer(x, me); let t = 0; while (!w && coming() && (t += this.dt) < WAIT) { this.say1(a, 'Naye wafer ka intezaar'); yield; w = this.pickWafer(x, me); } }
      L.fit(me, x); const no = L.refuse(me, x, w); r.what = J ? L.label(x, w) : x.do || 'kuch nahi'; if (no) { r.refused = true; r.ok = false; r.text = no; L.cur[me] += .3; }
    }
    const card = ui.step(a, r); if (r.refused) { this.say1(a, 'Kaam ruk gaya'); yield* this.wait(1.4); if (live) this.close(a, r, card); else yield* this.close2(a, r, card); return false; }
    if (live) { if (!paper) for (const u of x.use) L.take(u.id, u.qty); if (fresh) { w = L.newWafer(); r.what = L.label(x, w); } r.w = w; r.at = x.at; } else w = r.w;
    if (x.do === 'travel') return yield* this.travel(a, r, card); if (this.heldWafer(a) && this.heldWafer(a) !== w) yield* this.toTray(a);
    if (w && !this.lock[w] && fresh) this.lock[w] = { by: me }; else if (w && !(yield* this.claim(a, w, TRAY, w))) return this.late(a, r, card, w);
    const P = PLACES[x.at], mats = paper ? [] : x.use.filter(u => u.id !== 'wafer'), placed = []; let todo = mats.map(u => ({ ...u })); if (w && this.heldWafer(a) !== w) todo.push({ id: 'wafer', qty: 1, w }); if (fresh) todo.reverse(); let got = false; if (x.do === 'grade') yield* this.scoop(a, card);
    do {   // two hands, so a third thing means a second trip
      while (todo.length) {
        const u = todo[0], s = u.w ? 'l' : !a.held.r ? 'r' : !a.held.l && !(todo.some(q => q.w)) ? 'l' : null; if (!s || (u.w && a.held.l)) break; todo.shift(); const n = `${ITEMS[u.id].n}${u.w ? ' ' + u.w : ''}, ${qtyText(u.id, u.qty)}`;
        if (u.w && !fresh && this.wafers[u.w]?.o) { ui.row(a, card, 'Tray se le raha hai', u.w); this.say1(a, `Tray se ${u.w} le raha hai`); if (!(yield* this.claim(a, 'tray', TRAY, 'Wafer tray'))) return this.late(a, r, card, w); yield* this.go(a, TRAY); const W = this.wafers[u.w]; yield* this.pick(a, 'wafer', 'l', W); W.by = me; this.free('tray'); }
        else { ui.row(a, card, 'Rack se le raha hai', n, ITEMS[u.id].st); this.say1(a, `Rack se: ${ITEMS[u.id].n}`); const S = this.rack.stand(u.id, s === 'l' ? 1 : -1); yield* this.rackTurn(a, S); yield* this.go(a, S); yield* this.pick(a, u.id, s); for (let i = 1; i < u.qty; i++) this.stockNow[u.id]--; this.rack.stock(this.stockNow); if (u.w) this.wafers[u.w] = { id: 'wafer', o: a.obj.l, by: me }; ui.row(a, card, 'Uthaya', n, ITEMS[u.id].st); this.leftRack = a; delete this.rackAt[me]; }
      }
      const has = ['r', 'l'].filter(s => a.held[s]); if (!got) { if (!live) yield* this.turnOf(r); if (!(yield* this.claim(a, x.at, P, MACHINES[x.at]))) return this.late(a, r, card, w); got = true; if (live) r.q = ++turn.q; else this.q = Math.max(this.q, r.q || 0); }
      ui.row(a, card, 'Le ja raha hai', `${has.length ? has.map(s => itemOf(a.held[s]).n).join(' + ') + ' → ' : ''}${MACHINES[x.at]}`); this.say1(a, `${MACHINES[x.at]} ki taraf`);
      yield* this.go(a, P.load && has.length ? P.load : P); for (const s of has) { const isW = a.held[s] === 'wafer'; const e = yield* this.put(a, s, P.put[s], P.door, isW ? this.wafers[w] : null); if (!isW) placed.push(e); }
    } while (todo.length);
    if (P.load) yield* this.go(a, P); a.h.hands = P; a.key = x.at; a.stop = null; let i = 0, eye = 0; const H = live ? L.hours(x) : r.h, secs = 9 + Math.min(6, H / 6); if (mats.length || x.do === 'test' || x.do === 'inspect') ui.row(a, card, 'Saath mein istemal', [...mats.map(u => ITEMS[u.id].n), w].filter(Boolean).join(' + ')); ui.row(a, card, 'Kar raha hai', `${r.what}, lagbhag ${ui.dur(H)}`); this.say1(a, `${MACHINES[x.at]}: ${J.t}`);
    if (live && !L.s.power && POWERED.includes(x.at)) a.stop = 'Bijli nahi hai, kaam shuru nahi hua'; for (let t = 0; t < secs && !a.stop; t += this.dt) { if ((eye -= this.dt) <= 0) { a.look(P.eye[i++ % P.eye.length]); eye = 2.8; } yield; }
    a.h.hands = null; a.look(null); if (live) { const helper = this.team.some(b => b.helping === me && near(b, a) < 2.2), o = L.run(me, x, w, { helper, stop: a.stop, sample: x.do === 'grade' ? a.sand : null }); Object.assign(r, { ok: o.ok, text: o.text, h: o.h, cost: o.cost, chance: o.chance, roll: o.roll }); if (helper) r.helped = this.team.filter(b => b.helping === me).map(b => b.id); this.clockTo = Math.max(this.clockTo || 0, L.s.h + Math.max(...Object.values(L.cur))); this.close(a, r, card); } else yield* this.close2(a, r, card);
    a.key = null; a.stop = null; yield* this.wait(1); for (const q of placed) { q.o.removeFromParent(); this.loose = this.loose.filter(k => k !== q); }
    if (w) { const W = this.wafers[w]; if (P.load) yield* this.go(a, P.load); yield* this.pick(a, 'wafer', 'l', W); W.by = me; } this.free(x.at); return r.ok;
  }
  // a handful of sand from the barrel, carried to the table
  *scoop(a, card) { this.ui.row(a, card, 'Barrel se le raha hai', 'Ret ka sample', 'pur'); this.say1(a, 'Ret ka sample le raha hai'); if (!(yield* this.claim(a, 'barrel', PLACES.barrel, 'Sample barrel'))) return; yield* this.go(a, PLACES.barrel); const o = this.rack.make('sample'); o.position.set(...TOP); this.c.scene.add(o); if (!this.replaying) a.sand = this.lab.sample(); yield* this.pick(a, 'sample', 'r', { id: 'sample', o }); this.free('barrel'); }
  // to another place: walk to the gate, some time on the road where nobody can be seen, walk in at the other end
  *travel(a, r, card) {
    const live = !this.replaying, L = this.lab, x = r.x, from = this.at(a), ui = this.ui; if (live) r.at = null; yield* this.toTray(a); ui.row(a, card, 'Ja raha hai', `${SITE[from]} → ${SITE[x.to]}`); this.say1(a, 'Safar ke liye nikal raha hai'); yield* this.go(a, { ...door(from), any: true }); if (!live) yield* this.turnOf(r);
    a.h.path = null; a.road = { from, to: x.to, k: 0 }; a.h.place(ROAD - 10 * this.team.indexOf(a), 0, 0); a.wantTo = null; this.c.moved?.(a); this.say1(a, `Raste mein: ${SITES[from].name} → ${SITES[x.to].name}`); ui.row(a, card, 'Raste mein', `lagbhag ${ui.dur(live ? L.hours(x) : r.h)}`); for (let t = 0; t < TRIP; t += this.dt) { a.road.k = Math.min(1, t / TRIP); yield; }
    const d = door(x.to); let q = this.spot({ x: d.x, z: d.z }, { min: 0, max: 2.4, not: a }) || d; const g = this.nav.near(d.x, d.z); if (!this.team.some(b => b !== a && near(b, d) < .7)) q = g || d; a.h.place(q.x, q.z, d.yaw + PI); a.h.goalYaw = d.yaw + PI; a.road = null; this.ground(a, x.to); this.c.moved?.(a);
    if (live) { const o = L.run(a.id, x, null, {}); Object.assign(r, { ok: o.ok, text: o.text, h: o.h, cost: o.cost }); this.clockTo = Math.max(this.clockTo || 0, L.s.h + Math.max(...Object.values(L.cur))); this.close(a, r, card); } else yield* this.close2(a, r, card);
    const [hx, hz] = homeOf(a.id, x.to), s = this.spot({ x: hx, z: hz }, { min: 0, max: 2.4, not: a }); this.say1(a, `${SITES[x.to].name} mein aa gaya`); if (s) yield* this.go(a, s); return r.ok;
  }
  late(a, r, card, w) { if (w && this.wafers[w]?.by !== a.id && this.lock[w]?.by === a.id) this.unlock(w); delete this.rackAt[a.id]; for (const s of 'lr') if (a.held[s] && a.held[s] !== 'wafer') a.drop(s); if (this.lock[r.x.at]?.by === a.id) this.free(r.x.at); r.ok = false; r.text = r.text || 'Bahut der intezaar kiya, jagah khaali nahi hui'; if (!this.replaying) this.close(a, r, card); return false; }
  heldWafer(a) { return Object.keys(this.wafers).find(k => this.wafers[k].by === a.id); }
  pickWafer(x, me) { const s = this.lab.s.w; if (x.wafer) return s[x.wafer] ? x.wafer : null; const mine = this.heldWafer(this.a[me]); if (mine) return mine; const k = Object.keys(s); return k.reverse().find(i => !this.lock[i]) || k[0] || null; }
  *rackTurn(a, S) { let t = 0, told = 0; const busy = () => Object.entries(this.rackAt).some(([k, z]) => k !== a.id && Math.abs(z - S.z) < .9); while (busy() && (t += this.dt) < 90) { if (!told) { told = 1; this.waits = (this.waits || 0) + 1; this.say1(a, 'Rack par jagah ka intezaar'); if (near(a, S) < 1.6) { const s = this.spot({ x: -2.4, z: S.z }, { min: .3, max: 2, from: a, not: a }); if (s) yield* this.go(a, s); } } yield; } this.rackAt[a.id] = S.z; }
  // a replay keeps the order in which machines were taken
  *turnOf(r) { let t = 0; const before = () => Object.values(this.turn.steps).flat().some(s => s.q && s.q < (r.q || 0) && s.q > this.q); while (r.q && before() && (t += this.dt) < WAIT) yield; }
  // help, watch and rest
  *beside(a, r) {
    const x = r.x, live = !this.replaying, L = this.lab, b = this.a[x.who]; if (live) { const no = L.refuse(a.id, x); r.what = L.label(x); if (no) { r.refused = true; r.ok = false; r.text = no; } } const card = this.ui.step(a, r); yield* this.toTray(a);
    if (!r.refused && x.do !== 'wait') { a.helping = x.do === 'help' ? b.id : null; let t = 0, seen = false; const busy = () => !this.done[b.id] && !(b.helping === a.id) && this.wantDone[b.id] !== a.id; while (busy() && (t += this.dt) < WAIT) { const P = b.key && PLACES[b.key]; if (P && near(a, b) > 1.7) { const s = this.spot(b, { min: .85, max: 1.6, from: a, not: a, gap: .8 }); if (s) { this.say1(a, `${b.c.name} ke paas ja raha hai`); yield* this.go(a, s); } else yield; } else { if (P) { seen = true; a.look([b.x, 1.2, b.z]); this.say1(a, `${b.c.name} ${x.do === 'help' ? 'ka saath de raha hai' : 'ka kaam dekh raha hai'}`); } else this.say1(a, `${b.c.name} ka intezaar`); yield; } } a.look(null); a.helping = null; if (live) { r.ok = seen; r.text = seen ? `${b.c.name} ke saath raha` : `${b.c.name} ke paas saath dene layak kaam nahi tha`; L.cur[a.id] = Math.max(L.cur[a.id], L.cur[b.id] || 0); } }
    else if (!r.refused) { this.say1(a, 'Aaj intezaar'); yield* this.wait(3); if (live) { r.ok = true; r.text = x.days > 1 ? `${x.days} din rukne ko taiyar` : 'Aaj ruk gaya'; } } if (live) this.close(a, r, card, true); else yield* this.close2(a, r, card); return r.ok;
  }
  // ---- the result of a job: who saw it, what changed ----
  close(a, r, card, quiet) { const t = this.turn, seen = quiet ? [a.id] : this.team.filter(b => b === a || b.helping === a.id || near(a, b) < FAR).map(b => b.id); r.seen = seen; r.n = ++t.n; r.after = this.snap(); const res = `${CREW[a.id].name}: ${r.what} -> ${r.refused ? 'NOT POSSIBLE' : r.ok ? 'OK' : 'FAILED'}: ${r.text}`; for (const i of seen) this.saw(i, (i === a.id ? 'I did it. ' : 'I saw it. ') + res); this.apply(r); this.ui.result(a, card, r); this.persist(); }
  *close2(a, r, card) { let k = 0; while (r.n && this.turn.n < r.n - 1 && (k += this.dt) < 90) yield; this.turn.n = Math.max(this.turn.n, r.n || 0); this.apply(r); this.ui.result(a, card, r); }
  snap() { const s = this.lab.s, d = {}; for (const k in s.stock) if (s.stock[k] !== this.sent[k]) d[k] = this.sent[k] = s.stock[k]; return { h: Math.round((s.h + Math.max(...Object.values(this.lab.cur))) * 10) / 10, money: s.money, stock: d, ...(this.rec.start ? { m: this.pit() } : {}), ...(s.power ? {} : { power: false }) }; }
  apply(r) { const f = r.after; if (!f) return; this.stat = { h: Math.max(f.h, this.stat.h), money: f.money, power: f.power !== false }; if (f.m) this.mineNow = { ...f.m }; if (r.x?.do === 'send' && r.ok) this.c.lorry?.(); if (f.h > (this.clockTo || 0)) this.clockTo = f.h; if (this.replaying) { for (const k in f.stock) this.truth[k] = f.stock[k]; } this.c.power(this.stat.power); this.ui.stat(this); }
  saw(id, t) { const k = this.know?.[id]; if (k) k.saw.push(`Day ${this.lab.day}: ${t}`); }
  // ---- events and the viewer's message ----
  event(kind) {
    if (!this.on || this.replaying) return null; const L = this.lab, busy = this.team.filter(a => a.key && ['hood', 'furnace', 'coater', 'probe', 'sem', 'scope', ...HEAVY].includes(a.key)), hit = kind === 'break' && busy.length ? busy[Math.floor(Math.random() * busy.length)] : null, e = L.event(kind, hit?.key); if (!e) return null; const who = e.know === 'all' ? this.ids.slice() : e.know === 'lab' ? this.team.filter(a => this.at(a) === 'lab').map(a => a.id) : e.know === 'near' ? this.team.filter(a => a.key === e.machine || near(a, PLACES[e.machine]) < FAR).map(a => a.id) : e.know.filter(i => this.ids.includes(i));
    if (!who.length && e.know !== 'near') who.push(this.ids[0]); const E = { kind: e.kind, text: e.text, machine: e.machine, know: who, n: this.turn && this.turn === this.rec.log.at(-1) ? this.turn.n : 0, after: this.snap() }; if (this.turn && this.phase !== 'think') (this.turn.ev = this.turn.ev || []).push(E); else this.early.push(E); this.happen(E); for (const i of who) this.saw(i, e.text); this.persist(); return E;
  }
  happen(E) { E.shown = this.gen; if (E.kind === 'power') { for (const a of this.team) if (POWERED.includes(a.key)) a.stop = 'Bijli chali gayi, kaam adhoora raha'; } if (E.kind === 'break') for (const a of this.team) if (a.key === E.machine) a.stop = `${MACHINES[E.machine]} beech mein kharab ho gayi`; if (E.after) this.apply(E); this.ui.event(this, E); }
  message(t) { if (!this.on || this.replaying) return false; this.msg = String(t).replace(/\s+/g, ' ').trim().slice(0, 200); return !!this.msg; }
  // ---- talk ----
  *talk(turn) {
    const live = !this.replaying; for (const l of turn.talk) {
      const a = this.a[l.who], b = this.a[l.to]; if (!a) continue; const here = c => this.at(c) === this.at(a), far = b ? !here(b) : this.team.some(c => !here(c)); if (b && here(b) && near(a, b) > 1.9) { const s = this.spot(b, { min: 1, max: 1.7, from: a, not: a, gap: .8 }); if (s) { this.say1(a, `${b.c.name} se baat karne ja raha hai`); yield* this.go(a, s); } }
      for (const c of this.team) if (c !== a && here(c) && (!b || c === b)) c.look([a.x, 1.62, a.z]); a.look(b && here(b) ? [b.x, 1.62, b.z] : null); if (!a.h.path) a.h.goalYaw = b && here(b) ? Math.atan2(b.x - a.x, b.z - a.z) : a.h.goalYaw ?? a.h.yaw; if (b && here(b) && !b.h.path) b.h.goalYaw = Math.atan2(a.x - b.x, a.z - b.z); a.h.base = 'talk'; for (const c of this.team) if (c !== a) c.h.base = !b || c === b ? 'listen' : 'idle';
      if (live) { l.heard = b ? this.team.filter(c => c !== a && (c === b || near(a, c) < 2)).map(c => c.id) : this.ids.filter(i => i !== a.id); for (const i of l.heard) this.know[i].heard.push(`Day ${this.lab.day}: ${a.c.name} said${l.to === 'all' ? ' to everybody' : l.to === i ? ' to me' : ` to ${CREW[l.to]?.name} (I overheard)`}: "${l.text}"`); this.know[a.id].heard.push(`Day ${this.lab.day}: I said to ${l.to === 'all' ? 'everybody' : CREW[l.to]?.name}: "${l.text}"`); }
      this.speaker = a; this.say1(a, b ? `${b.c.name} se ${far ? 'phone par ' : ''}baat` : far ? 'Team call par' : 'Team se baat'); this.ui.speak(a, l, turn); yield* this.wait(1.5 + l.text.length * .05); this.ui.hush(a); a.h.base = 'idle'; yield* this.wait(.35);
    } this.speaker = null; for (const a of this.team) { a.look(null); a.h.base = 'idle'; }
  }
  *work(a, steps) {
    const live = !this.replaying; let go = true; if (steps.length > 1 && live) { const [p, q] = steps, me = this.team.indexOf(a), busy = this.lock[p.x.at] && this.lock[p.x.at].by !== a.id || this.team.some((b, i) => i < me && this.turn.steps[b.id]?.[0]?.x.at === p.x.at && JOBS[this.turn.steps[b.id][0].x.do]?.at); if (busy && JOBS[p.x.do]?.at && !p.x.after && JOBS[q.x.do]?.at && !JOBS[q.x.do].wafer && !JOBS[p.x.do]?.wafer && q.x.at !== p.x.at && !this.lock[q.x.at] && !q.x.after) steps.reverse(); }   // first machine is busy and the second job does not depend on it: do that one first
    for (const r of steps) { if (!go) { if (live) { r.skipped = true; r.ok = false; r.what = this.lab.label(r.x); r.text = 'Pehla kaam nahi hua, isliye chhoda'; r.n = ++this.turn.n; this.saw(a.id, `I skipped: ${r.what}`); } else if (r.n) this.turn.n = Math.max(this.turn.n, r.n); this.ui.result(a, this.ui.step(a, r), r); continue; } if (!live && r.ok == null && !r.refused) continue; go = yield* this.act(a, r); }
    yield* this.toTray(a); if (Object.values(PLACES).some(p => near(p, a) < .8) || near(a, TRAY) < .8 || a.x < -3.2 || near(a, door('mine')) < 1.2) { const at = this.at(a), H = homeOf(a.id, at), home = { x: H[0], z: H[1] }, s = this.spot(home, { min: 0, max: at === 'mine' ? 2.4 : 1.6, from: a, not: a, face: at === 'mine' ? { x: MX - 1.5, z: 0 } : { x: .5, z: .8 } }); this.say1(a, 'Kaam ke baad jagah khaali kar raha hai'); if (s) { this.done[a.id] = true; yield* this.go(a, s); } } this.done[a.id] = true; this.say1(a, steps.length ? 'Aaj ka kaam poora' : 'Aaj koi kaam nahi');
  }
  *ask(prompt, fix, part) {   // null when Claude gave nothing usable; the viewer decides whether to spend another call
    for (;;) {
      this.ans = { state: 'wait' }; const a = this.ans, g = this.gen, b = this.brain; b.ask(prompt, part).then(v => { if (g === this.gen) { a.v = fix(v); a.state = a.v ? 'ok' : 'bad'; } }, e => { if (g === this.gen) { a.state = 'err'; a.e = e; } }); this.rec.calls = b.used; this.ui.stat(this);
      while (a.state === 'wait') yield; this.rec.calls = b.used; this.ui.stat(this); if (a.state === 'ok') return a.v; if (a.e) console.warn('claude', a.e.code, a.e.message || '');
      if (a.e?.code === 'not_here' || a.e?.code === 'not_granted' || a.e?.code === 'sampling_disabled' || b.left < 1) return null; this.again = null; this.ui.hold(this, a.state === 'bad' || a.e?.code === 'invalid_json' ? 'Claude ka jawab adhoora tha.' : why(a.e)); while (this.again === null) yield; if (!this.again) return null;
    }
  }
  *play() {
    const ui = this.ui, rec = this.rec, live = !this.replaying; let end = ''; this.truth = { ...this.stockNow }; this.q = 0; if (live) yield* this.wait(.4); const all = f => { for (const a of this.team) f(a); };
    for (let n = 0; ; n++) {
      let t; this.phase = 'think'; if (live) {
        if (this.lab.over) { end = this.lab.over; break; } if (this.brain.left <= 1) { end = 'Claude calls ki limit poori'; break; } ui.think(this, this.brain.used + 1); all(a => this.say1(a, 'Soch raha hai…')); const msg = this.msg; this.msg = ''; if (msg) { ui.said(this, msg); }
        const d = yield* this.ask(question(this.lab, this.ids, this.know, rec.log, this.brain.used + 1, rec.max, msg), v => clean(v, this.ids), s => ui.partial(this, s)); if (!d) { ui.unthink(this); end = this.ans?.e ? why(this.ans.e) : 'Claude se jawab nahi mila'; this.noReport = true; break; }
        if (msg) for (const i of this.ids) this.know[i].heard.push(`Day ${this.lab.day}: the visitor watching the experiment told the team: "${msg}"`);
        t = { call: this.brain.used, day: this.lab.day, goal: d.goal, ...(msg ? { msg } : {}), soch: d.soch, talk: d.talk, plan: d.plan, steps: Object.fromEntries(this.ids.map(i => [i, d.steps[i].map(s => ({ x: Lab.tidy(s) }))])), n: 0, q: 0 }; if (this.early.length) { t.ev = this.early.map(e => ({ ...e, n: 0 })); this.early = []; } rec.log.push(t); for (const i of this.ids) if (d.plan[i].yaad) this.know[i].notes.push(d.plan[i].yaad); this.turn = t; this.persist();
      } else { const src = rec.log[n]; if (!src) { end = rec.end || 'Run khatam'; break; } t = this.turn = { ...src, n: 0, src }; this.q = 0; for (const s of Object.values(src.steps).flat()) delete s.shown; ui.think(this, t.call); all(a => this.say1(a, 'Soch raha hai…')); if (t.msg) ui.said(this, t.msg); yield* this.wait(1.4); }
      ui.thought(this, t); this.done = {}; this.wantDone = {}; yield* this.wait(.8); this.phase = 'talk'; yield* this.talk(t); if (!this.ids.some(i => t.steps[i]?.length)) { if (live || n === rec.log.length - 1) { end = 'Team ne khud run khatam kiya'; if (live) break; } }
      this.phase = 'work'; for (const a of this.team) { a.wantTo = null; a.job = this.work(a, t.steps[a.id] || []); }
      const evs = live ? [] : (t.ev || []).slice(); while (this.team.some(a => a.job) || evs.length) { while (evs.length && (t.n >= evs[0].n || !this.team.some(a => a.job))) this.happen(evs.shift()); yield; if (evs.length && !this.team.some(a => a.job) && t.n < evs[0].n) t.n = evs[0].n; }
      // night: the calendar moves on, deliveries come, power may return
      if (live) { const W = Object.values(t.steps).flat(), rest = this.ids.every(i => t.steps[i].length && t.steps[i].every(s => s.x.do === 'wait' && !s.refused)), skip = rest ? Math.max(...W.map(s => s.x.days)) : 1; const news = this.lab.endDay(skip); t.night = news.map(e => ({ text: e.text, know: (e.know === 'all' ? this.ids : e.know.filter(i => this.ids.includes(i))) })); this.clockTo = null; t.after = this.snap(); t.after.h = this.lab.s.h; for (const e of t.night) for (const i of e.know) this.saw(i, e.text); if (this.replaying) return; }
      this.stat.h = 0; this.clockTo = null; this.apply(t); this.clock = t.after?.h ?? this.clock; this.clockTo = null; if (live) this.stockNow = { ...this.lab.s.stock }; else this.stockNow = { ...this.truth }; this.rack.stock(this.stockNow); for (const e of t.night || []) ui.event(this, { kind: 'night', ...e }); ui.later(); if (live) this.persist(); yield* this.wait(live ? .3 : 1.2);
    }
    if (live && !this.noReport && this.brain.left > 0 && rec.log.length) { ui.think(this, this.brain.used + 1, 'Report ban rahi hai'); rec.end = end; const d = yield* this.ask(reportQuestion(this.lab, this.ids, rec, end), v => cleanReport(v, this.ids), () => { }); ui.unthink(this); if (d) rec.report = d; }
    this.noReport = false; this.finish(end);
  }
  // without a run: everybody does a plain round of the machines. No AI there
  *round(a, i) {
    yield* this.wait(.6 + i * 1.7); let last = null; for (;;) { const mine = this.at(a) === 'mine', k = (mine ? ROUND_MINE : ROUND).filter(k => k !== last && !this.lock[k] && !(this.line[k]?.length)), key = i === 0 && !last && !mine ? 'hood' : k[Math.floor(Math.random() * k.length)]; last = key; this.lock[key] = { by: a.id }; this.say1(a, `${MACHINES[key]} ki taraf`); yield* this.go(a, PLACES[key]); a.h.hands = PLACES[key]; this.say1(a, AT[key]); let e = 0, j = 0; for (let t = 9 + Math.random() * 9; t > 0; t -= this.dt) { if ((e -= this.dt) <= 0) { const E = PLACES[key].eye; a.look(E[j++ % E.length]); e = 2.8 + Math.random() * 2; } yield; } a.h.hands = null; a.look(null); yield* this.wait(.75); this.free(key); }
  }
}
// a Step 2 run (one character) shown with the team engine
export function upgrade(r) { if (r.v === 2) return r; const one = { lead: [] }; return { v: 2, old: true, id: r.id, at: r.at, max: r.max, seed: r.seed, team: ['lead'], calls: r.calls, end: r.end, report: r.report && { ...r.report, disagree: [] }, log: r.log.map(t => ({ call: t.call, day: 0, goal: '', soch: { lead: t.d.soch }, talk: [], plan: { lead: { agla: t.d.agla, kyun: t.d.kyun, yaad: t.d.yaad } }, steps: { ...one, lead: t.steps.map((s, i) => ({ ...s, q: i + 1, n: i + 1, w: JOBS[s.x.do]?.wafer ? 'W1' : null })) }, after: t.steps.at(-1)?.after })) }; }
