// A run: Claude decides, the character does it with real objects, the world rules answer. The same code plays a saved run without any Claude call.
import * as T from 'three';
import { ITEMS, STATUS, qtyText } from './items.js'; import { Lab, MACHINES, JOBS, LIMIT } from './rules.js';
import { Brain, question, reportQuestion, clean, cleanReport, why } from './brain.js'; import { save } from './store.js';
const PI = Math.PI;
// put: where things are set down, load: he stands here to load the furnace, door: things go inside the machine
export const PLACES = {
  hood: { x: 5.90, z: -2.75, yaw: PI / 2, l: [6.22, 1.03, -2.95, .3], r: [6.22, 1.03, -2.55, .3], eye: [[6.45, 1.0, -2.75], [6.5, 1.25, -2.9]], put: { l: [6.26, .885, -3.08], r: [6.26, .885, -2.72] } },
  furnace: { x: 5.60, z: 1.22, yaw: PI / 2, l: [5.90, 1.04, 1.10, -.1], r: [5.91, .97, 1.36, .05], eye: [[6.1, 1.08, 1.25], [6.05, 1.03, .1]], load: { x: 5.52, z: .1, yaw: PI / 2 }, put: { l: [6.0, 1.0, 0], r: [6.0, 1.0, .2] }, door: 1 },
  coater: { x: 3.72, z: 2.92, yaw: 0, l: [3.95, 1.08, 3.22, 0], r: [3.48, 1.17, 3.24, 0], eye: [[3.75, 1.25, 3.46], [3.46, 1.17, 3.43]], put: { l: [3.86, 1.1, 3.4], r: [3.6, 1.1, 3.4] }, door: 1 },
  probe: { x: 2.05, z: .80, yaw: PI, l: [1.85, 1.21, .43, .5], r: [2.25, 1.21, .43, .5], eye: [[2.05, 1.06, .18], [2.80, 1.0, .3]], put: { l: [1.62, .905, .42], r: [2.52, .905, .42] } },
  sem: { x: -1.02, z: .56, yaw: PI, l: [-1.22, 1.01, .20, .15], r: [-.72, 1.03, .22, .3], eye: [[-.83, 1.25, -.24], [-1.5, 1.25, -.24], [-.9, .96, .1]], put: { l: [-1.5, .935, .22], r: [-.5, .935, .2] } },
  scope: { x: -1.55, z: -3.51, yaw: PI, l: [-1.68, 1.05, -3.92, .1], r: [-1.42, 1.05, -3.92, .1], eye: [[-1.55, 1.12, -4.1], [-1.55, 1.3, -4.15]], put: { l: [-1.95, .905, -3.9], r: [-1.12, .905, -3.9] } }
};
// left of him when he faces the machine: hood and furnace face +x (left = -z), coater faces +z (left = +x), the others face -z (left = -x)
export class Run {
  constructor(ctx, ui) { this.c = ctx; this.ui = ui; this.on = false; this.held = { l: null, r: null }; this.obj = { l: null, r: null }; this.wafer = null; this.show = {}; this.loose = []; }
  get h() { return this.c.human; } get rack() { return this.c.rack; }
  live(max, seed = (Math.random() * 2 ** 32) >>> 0) { this.begin(); this.brain = new Brain(max); this.lab = new Lab(seed); this.rec = { v: 1, id: 'r' + Date.now().toString(36), at: Date.now(), max: this.brain.max, seed, calls: 0, log: [], end: '', report: null }; this.replaying = false; this.job = this.play(); this.on = true; this.sync(this.lab.s); this.ui.begin(this); }
  replay(rec) { this.begin(); this.lab = new Lab(rec.seed); this.rec = rec; this.replaying = true; this.brain = null; this.job = this.play(); this.on = true; this.sync(this.lab.s); this.ui.begin(this); }
  begin() { this.halt(); this.h.hands = null; this.h.look = null; this.h.path = null; this.ended = false; }
  // stop everything now, keep what was saved
  halt() { this.brain?.stop(); this.on = false; this.job = null; this.ans = null; this.gen = (this.gen || 0) + 1; for (const s of 'lr') this.drop(s); for (const o of this.loose) o.o.removeFromParent(); this.loose = []; this.wafer = null; this.h?.grabAt('l', null); this.h?.grabAt('r', null); if (this.h) { this.h.hands = null; this.h.look = null; } }
  stop() { if (!this.on) return; if (this.replaying) { this.halt(); this.ui.end(this, 'Replay band kiya'); return; } this.finish('Aapne run roka'); }
  finish(end) { if (this.ended) return; this.ended = true; this.rec.end = this.replaying ? this.rec.end : end; if (!this.replaying) { this.rec.calls = this.brain.used; if (this.rec.log.length) this.persist(); } this.halt(); this.ui.end(this, end); }
  async persist() { const ok = await save(this.rec); this.ui.saved(ok); }
  sync(s) { this.stat = { h: s.h, money: s.money }; this.stockNow = { ...s.stock }; this.rack.stock(s.stock); this.clock = s.h; }
  drop(s) { if (this.obj[s]) { this.obj[s].removeFromParent(); this.obj[s] = null; } this.held[s] = null; this.h?.hold(s, null); }
  // after a quality change the 3D world is new: make the held things again
  rebuilt() { if (!this.on) return; this.rack.stock(this.stockNow); for (const s of 'lr') if (this.held[s]) { const o = this.obj[s] = this.rack.make(this.held[s]); o.position.set(this.h.x, 1, this.h.z); this.c.scene.add(o); this.h.hold(s, o); } this.loose = this.loose.map(q => { const o = this.rack.make(q.id); o.position.copy(q.o.position); o.rotation.copy(q.o.rotation); o.visible = q.o.visible; o.userData.turn = q.o.userData.turn; this.c.scene.add(o); return { ...q, o }; }); }
  tick(dt) { for (const q of this.loose) if (q.to) { const k = 1 - Math.exp(-dt * 9); q.o.position.lerp(q.to, k); } if (!this.job) return; this.dt = dt; const g = this.gen; const r = this.job.next(); if (r.done && g === this.gen) { this.job = null; this.on = false; } }
  *wait(t) { while (t > 0) { t -= this.dt; yield; } }
  *go(p) { let still = 0; for (;;) { const h = this.h, d = Math.hypot(h.x - p.x, h.z - p.z); if (!h.path) { if (d < .03) { h.goalYaw = p.yaw; if (h.v < .02 && h.yawErr < .06 && Math.abs(h.yawV) < .12) return; } else { const r = d < .32 ? null : this.c.nav.route({ x: h.x, z: h.z, yaw: h.yaw, atWork: true }, p); if (r) h.follow(r); else { const q = this.c.nav.short({ x: h.x, z: h.z, yaw: h.yaw }, p); if (q) h.follow(q); else if ((still += this.dt) > 2) { h.place(p.x, p.z, p.yaw); return; } } } } yield; } }
  look(p) { this.h.look = p && new T.Vector3(...p); }
  *pick(id, s, from) {   // from the rack, or something he set down before
    const side = s === 'l' ? 1 : -1, p = from ? from.o.position : this.rack.pos[id], y = p.y + .064; let t;
    if (from) { const h = this.h, F = [Math.sin(h.yaw), Math.cos(h.yaw)], R = [-F[1], F[0]]; t = [p.x - F[0] * .1 - R[0] * side * .04, y, p.z - F[1] * .1 - R[1] * side * .04, .05]; } else t = [p.x + .1, y, p.z + side * .04, 0];   // facing -x: his right is -z
    this.look([p.x, p.y + .05, p.z]); this.h.grabAt(s, t); yield* this.wait(1.15); let o; if (from) { o = from.o; o.visible = true; this.loose = this.loose.filter(q => q !== from); } else { o = this.rack.make(id); o.position.set(p.x, p.y, p.z); if (id === 'wafer') o.userData.turn = PI / 2; this.c.scene.add(o); this.stockNow[id]--; this.rack.stock(this.stockNow); } this.held[s] = id; this.obj[s] = o; this.h.hold(s, o); this.h.grabAt(s, null); yield* this.wait(.7); this.look(null);
  }
  *put(s, P) { const o = this.obj[s], id = this.held[s], q = P.put[s], h = this.h, side = s === 'l' ? 1 : -1, F = [Math.sin(h.yaw), Math.cos(h.yaw)], R = [-F[1], F[0]]; this.look([q[0], q[1] + .05, q[2]]); h.grabAt(s, [q[0] - F[0] * .1 - R[0] * side * .04, q[1] + .068, q[2] - F[1] * .1 - R[1] * side * .04, .05]); yield* this.wait(1.1); h.hold(s, null); this.obj[s] = null; this.held[s] = null; const e = { o, id, s, to: new T.Vector3(...q) }; if (P.door) o.visible = false; this.loose.push(e); yield* this.wait(.35); h.grabAt(s, null); return e; }
  // one job in the lab. r is the record that a replay reads back
  *act(x, r) {
    const ui = this.ui, L = this.lab, P = PLACES[x.at], live = !this.replaying; if (live) { const no = L.refuse(x); r.what = JOBS[x.do] ? L.label(x) : x.do || 'kuch nahi'; if (no) { r.refused = true; r.text = no; r.ok = false; L.s.h += .5; r.after = this.after(); } }
    const card = ui.step(r, x); if (r.refused) { yield* this.wait(1.6); ui.result(card, r); this.applyAfter(r); yield* this.wait(1.4); return false; }
    const paper = x.do === 'order' || x.do === 'wait' || x.do === 'repair', mats = paper ? [] : x.use.filter(u => u.id !== 'wafer'), fresh = !paper && x.use.some(u => u.id === 'wafer'), placed = []; let todo = [];
    if (live && !paper) for (const u of x.use) L.take(u.id, u.qty);
    if (fresh) { if (this.held.l === 'wafer') this.drop('l'); const old = this.loose.find(q => q.id === 'wafer'); if (old) { old.o.removeFromParent(); this.loose = this.loose.filter(q => q !== old); } todo.push({ id: 'wafer', qty: 1 }); } todo.push(...mats);
    do {   // two hands, so a third thing means a second trip
      while (todo.length) { const u = todo[0], s = u.id === 'wafer' ? 'l' : !this.held.r ? 'r' : !this.held.l ? 'l' : null; if (!s) break; todo.shift(); ui.row(card, 'Rack se le raha hai', `${ITEMS[u.id].n}, ${qtyText(u.id, u.qty)}`, ITEMS[u.id].st); yield* this.go(this.rack.stand(u.id, s === 'l' ? 1 : -1)); yield* this.pick(u.id, s); for (let i = 1; i < u.qty; i++) this.stockNow[u.id]--; this.rack.stock(this.stockNow); ui.row(card, 'Uthaya', `${ITEMS[u.id].n}, ${qtyText(u.id, u.qty)}`, ITEMS[u.id].st); }
      const has = ['r', 'l'].filter(s => this.held[s]); ui.row(card, 'Le ja raha hai', `${has.length ? has.map(s => ITEMS[this.held[s]].n).join(' + ') + ' → ' : ''}${MACHINES[x.at]}`);
      yield* this.go(P.load && has.length ? P.load : P); for (const s of has) placed.push(yield* this.put(s, P));
    } while (todo.length);
    if (P.load) yield* this.go(P); const h = this.h; h.hands = P; let i = 0, eye = 0; const H = live ? L.hours(x) : r.h, secs = 10 + Math.min(6, H / 6), from = this.stat.h; if (mats.length || x.do === 'test' || x.do === 'inspect') ui.row(card, x.do === 'test' || x.do === 'inspect' ? 'Machine mein lagaya' : 'Saath mein istemal', [...mats.map(u => ITEMS[u.id].n), JOBS[x.do].wafer && 'Silicon wafer'].filter(Boolean).join(' + ')); ui.row(card, 'Kar raha hai', `${r.what}, lagbhag ${ui.dur(H)}`); ui.doing(`${MACHINES[x.at]}: ${r.what}`);
    for (let t = 0; t < secs; t += this.dt) { if ((eye -= this.dt) <= 0) { this.look(P.eye[i++ % P.eye.length]); eye = 2.8; } this.clock = from + H * Math.min(1, t / secs); yield; }
    if (live) { const o = L.run(x); Object.assign(r, { ok: o.ok, text: o.text, h: o.h, cost: o.cost, chance: o.chance, roll: o.roll }); r.after = this.after(); } h.hands = null; this.look(null); ui.result(card, r); this.applyAfter(r); if (live) this.persist(); yield* this.wait(1);
    for (const q of placed.filter(q => q.id !== 'wafer')) { q.o.removeFromParent(); this.loose = this.loose.filter(k => k !== q); } const w = placed.find(q => q.id === 'wafer'); if (w) { if (P.load) yield* this.go(P.load); w.to = null; yield* this.pick('wafer', 'l', w); } return r.ok;
  }
  after() { const s = this.lab.s; return { h: s.h, money: s.money, stock: { ...s.stock } }; }
  applyAfter(r) { if (r.after) this.sync(r.after); this.ui.stat(this); }
  *ask(prompt, fix, part) {   // null when Claude gave nothing usable; the viewer decides whether to spend another call
    for (;;) {
      this.ans = { state: 'wait' }; const a = this.ans, g = this.gen, b = this.brain; b.ask(prompt, part).then(v => { if (g === this.gen) { a.v = fix(v); a.state = a.v ? 'ok' : 'bad'; } }, e => { if (g === this.gen) { a.state = 'err'; a.e = e; } }); this.rec.calls = b.used; this.ui.stat(this);
      while (a.state === 'wait') yield; this.rec.calls = b.used; this.ui.stat(this); if (a.state === 'ok') return a.v; if (a.e) console.warn('claude', a.e.code, a.e.message || '');
      if (a.e?.code === 'not_here' || a.e?.code === 'not_granted' || a.e?.code === 'sampling_disabled' || b.left < 1) return null; this.again = null; this.ui.hold(this, a.state === 'bad' || a.e?.code === 'invalid_json' ? 'Claude ka jawab adhoora tha.' : why(a.e)); while (this.again === null) yield; if (!this.again) return null;
    }
  }
  *play() {
    const ui = this.ui, rec = this.rec, live = !this.replaying, notes = []; let end = ''; if (live) yield* this.wait(.4);
    for (let n = 0; ; n++) {
      let t; if (live) {
        if (this.lab.over) { end = this.lab.over; break; } if (this.brain.left <= 1) { end = 'Claude calls ki limit poori'; break; }
        const c = ui.think(this.brain.used + 1, rec.max); const d = yield* this.ask(question(this.lab, rec.log, this.brain.used + 1, rec.max, notes), clean, s => ui.partial(c, s)); if (!d) { ui.unthink(c); end = this.ans?.e ? why(this.ans.e) : 'Claude se jawab nahi mila'; this.noReport = true; break; }
        t = { call: this.brain.used, d: { soch: d.soch, agla: d.agla, kyun: d.kyun, yaad: d.yaad }, steps: d.steps.map(s => ({ x: Lab.tidy(s) })) }; rec.log.push(t); if (d.yaad) notes.push(d.yaad); ui.thought(c, t, rec); this.persist();
      } else { t = rec.log[n]; if (!t) { end = rec.end || 'Run khatam'; break; } const c = ui.think(t.call, rec.max); yield* this.wait(1.4); ui.thought(c, t, rec); }
      yield* this.wait(live ? 1.5 : 3); if (!t.steps.length) { end = 'Claude ne khud run khatam kiya'; break; }
      let go = true; for (const r of t.steps) { if (!live && !r.what) continue; if (!go) { if (live) { r.skipped = true; r.ok = false; r.what = JOBS[r.x.do] ? this.lab.label(r.x) : r.x.do; r.text = 'Pehla kaam nahi hua, isliye chhoda'; } ui.result(ui.step(r, r.x), r); continue; } go = yield* this.act(r.x, r); }
    }
    if (live && !this.noReport && this.brain.left > 0 && rec.log.length) { const c = ui.think(this.brain.used + 1, rec.max, 'Report likh raha hai'); rec.end = end; const d = yield* this.ask(reportQuestion(this.lab, rec.log, end), cleanReport, s => ui.partial(c, s)); ui.unthink(c); if (d) rec.report = d; }
    this.noReport = false; this.finish(end);
  }
}
