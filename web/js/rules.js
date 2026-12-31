// World rules. Claude proposes, this file decides. No AI here and no fixed ending: a seeded dice, material purity, machine health, skill, money and time.
// All chances, prices and hours are assumptions made for the simulation. Chemistry stays high level: sealed packs, no recipes.
import { ITEMS, qtyText } from './items.js';
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), r1 = v => Math.round(v * 10) / 10;
export const MACHINES = { hood: 'Fume hood', furnace: 'Furnace', coater: 'Metal coating machine', probe: 'Probe station', sem: 'SEM', scope: 'Optical microscope' };
const RAW = ['quartz', 'metsi', 'copper', 'aluminium', 'titanium', 'silver', 'gold', 'tin', 'rare', 'fluorspar', 'phosphate', 'borax', 'hafnium', 'gallium'], METALS = ['copper', 'aluminium', 'titanium', 'tungsten', 'cobalt', 'tantalum', 'hafnium', 'gold', 'silver', 'tin', 'indium'], DOPE = ['dopant', 'phosphate', 'borax', 'antimony'];
// what each job needs. any = one of these items. wafer = needs a wafer in hand (or a new one from the rack)
export const JOBS = {
  clean: { at: 'hood', t: 'Wafer ki safai', any: ['cleankit'], wafer: 1, h: 1.5, p: .95, en: 'clean the wafer. use cleankit' },
  etch: { at: 'hood', t: 'Oxide mein khidki kholna (etching)', any: ['hf'], wafer: 1, h: 2, p: .85, en: 'etch the oxide through the pattern. use hf' },
  purify: { at: 'hood', t: 'Material ko shuddh karna', any: RAW, plus: ['cleankit'], h: 20, p: .6, en: 'raise the purity of one raw material at lab scale. use that material + cleankit' },
  oxidise: { at: 'furnace', t: 'Oxide ki parat ugana', any: ['gas'], wafer: 1, h: 4, p: .9, en: 'grow an oxide layer. use gas' },
  dope: { at: 'furnace', t: 'Doping', any: DOPE, wafer: 1, h: 5, p: .8, en: 'dope the silicon. use dopant (or a raw source)' },
  anneal: { at: 'furnace', t: 'Annealing (garmi se sudhaar)', any: ['gas'], wafer: 1, h: 2.5, p: .92, en: 'heat treatment that repairs damage and improves contacts. use gas' },
  melt: { at: 'furnace', t: 'Pighlakar silicon ya crystal banana', any: ['quartz', 'metsi', 'polysi'], h: 6, p: .5, en: 'try to make silicon or a crystal from raw material' },
  deposit: { at: 'coater', t: 'Metal ki parat chadhana', any: METALS, wafer: 1, h: 3, p: .86, en: 'coat metal contacts. use one or two metals (first = lower layer)' },
  pattern: { at: 'sem', t: 'Electron beam se pattern likhna', any: ['resist'], wafer: 1, h: 3, p: .9, en: 'write a pattern with the electron beam. use resist, set feature_nm 5-5000. Tiny test area only' },
  inspect: { at: ['sem', 'scope'], t: 'Jaanch', wafer: 1, h: 1, p: .97, en: 'look for dirt and defects. sem sees fine lines, scope only above about 500 nm' },
  test: { at: 'probe', t: 'Transistor test', wafer: 1, h: 1.5, p: .97, en: 'electrical test of 100 test devices' },
  repair: { at: Object.keys(MACHINES), t: 'Machine ki marammat', h: 8, p: .85, en: 'service or repair a machine. costs 2.5 lakh' },
  order: { at: 'sem', t: 'Order dena', h: .5, p: 1, en: 'order packs at the desk. use = items and qty. arrives after days, can be refused' },
  wait: { at: 'sem', t: 'Intezaar', h: 24, p: 1, en: 'wait. set days 1-15 (for orders)' }
};
export const LIMIT = { money: 40, days: 45 };
export class Lab {
  constructor(seed) { this.s = { seed: seed >>> 0, r: seed >>> 0, h: 8.4, money: LIMIT.money, stock: Object.fromEntries(Object.values(ITEMS).map(i => [i.id, i.stock])), grade: Object.fromEntries(Object.values(ITEMS).map(i => [i.id, i.grade])), mach: Object.fromEntries(Object.keys(MACHINES).map(k => [k, { hp: k === 'furnace' ? .86 : .94, down: false }])), skill: {}, w: null, n: 0, orders: [], best: null, ok: 0, bad: 0 }; }
  rnd() { let a = this.s.r = (this.s.r + 0x6D2B79F5) >>> 0; a = Math.imul(a ^ a >>> 15, a | 1); a ^= a + Math.imul(a ^ a >>> 7, a | 61); return ((a ^ a >>> 14) >>> 0) / 4294967296; }
  get day() { return Math.floor(this.s.h / 24) + 1; }
  get over() { return this.s.money <= 0 ? 'Paisa khatam' : this.day > LIMIT.days ? 'Samay khatam' : null; }
  // tidy one step coming from Claude: only known jobs, machines, items and sane numbers survive
  static tidy(x) {
    x = x && typeof x === 'object' ? x : {}; const job = String(x.do || ''), J = JOBS[job]; let at = String(x.at || ''); if (J) { const a = [].concat(J.at); if (!a.includes(at)) at = a[0]; }
    const use = (Array.isArray(x.use) ? x.use : []).slice(0, 2).map(u => ({ id: String(u?.id ?? u), qty: clamp(Math.round(+u?.qty || 1), 1, 3) })).filter((u, i, a) => a.findIndex(q => q.id === u.id) === i);
    return { do: job, at, use, care: ['fast', 'normal', 'careful'].includes(x.care) ? x.care : 'normal', nm: clamp(Math.round(+x.feature_nm || 1000), 5, 5000), days: clamp(Math.round(+x.days || 1), 1, 15) };
  }
  // reasons the world refuses before anything is touched
  refuse(x) {
    const s = this.s, J = JOBS[x.do]; if (!J) return `"${x.do.slice(0, 24)}" naam ka kaam is lab mein nahi hota`; const bad = x.use.find(u => !ITEMS[u.id]); if (bad) return `"${bad.id.slice(0, 24)}" rack par nahi hai`; if (x.do === 'wait') return null; if (x.do === 'order') return x.use.length ? null : 'Order mein koi cheez nahi likhi'; if (x.do === 'repair') return null;
    if (s.mach[x.at].down) return `${MACHINES[x.at]} kharab hai, pehle marammat`; const fresh = x.use.some(u => u.id === 'wafer'); if (J.wafer && !s.w && !fresh) return 'Haath mein koi wafer nahi: pehle rack se wafer lena hoga';
    const main = x.use.filter(u => u.id !== 'wafer'); if (J.any && !main.some(u => J.any.includes(u.id))) return `Is kaam ke liye sahi material nahi liya (chahiye: ${J.any.slice(0, 3).map(i => ITEMS[i].n).join(' / ')})`; if (J.plus && !J.plus.every(i => main.some(u => u.id === i))) return `Saath mein ${J.plus.map(i => ITEMS[i].n).join(', ')} chahiye`;
    const low = x.use.find(u => s.stock[u.id] < u.qty); if (low) return s.stock[low.id] ? `${ITEMS[low.id].n} sirf ${s.stock[low.id]} bacha hai` : `${ITEMS[low.id].n} khatam hai: order karna padega`; return null;
  }
  take(id, q) { this.s.stock[id] -= q; }
  label(x) { const J = JOBS[x.do]; if (x.do === 'wait') return `${x.days} din intezaar`; if (x.do === 'pattern') return `${J.t}, ${x.nm} nm`; if (x.do === 'order') return `Order: ${x.use.map(u => `${ITEMS[u.id].n} (${qtyText(u.id, u.qty)})`).join(', ')}`; if (x.do === 'repair') return `${MACHINES[x.at]} ki marammat`; return J.t; }
  hours(x) { const J = JOBS[x.do]; if (x.do === 'wait') return x.days * 24; let h = J.h; if (x.do === 'pattern') h += Math.min(30, 900 / x.nm); return r1(h * (x.do === 'order' ? 1 : { fast: .6, normal: 1, careful: 1.5 }[x.care])); }
  // the work is done: roll the dice and change the world. Items were already taken from the rack.
  run(x) {
    const s = this.s, J = JOBS[x.do], h = this.hours(x), ids = x.use.map(u => u.id), main = ids.filter(i => i !== 'wafer'), out = { ok: true, h, cost: 0, chance: null, roll: null, text: '' }; let cost = h * .035, contam = 0;
    const done = (ok, text) => { out.ok = ok; out.text = text; }; s.h += h;
    if (x.do === 'wait') { cost = x.days * .12; const got = this.arrive(); done(true, got.length ? 'Aa gaya: ' + got.join(', ') : 'Kuch naya nahi aaya'); return this.close(out, cost); }
    if (x.do === 'order') {
      const yes = [], no = []; for (const u of x.use) { const I = ITEMS[u.id]; if (this.rnd() < I.risk) { no.push(I.n); continue; } const d = Math.max(1, Math.round(I.days * (.8 + this.rnd() * .7))); s.orders.push({ id: u.id, qty: u.qty, at: s.h + d * 24 }); cost += I.cost * u.qty; yes.push(`${I.n} ${d} din mein`); }
      done(yes.length > 0, [yes.length && 'Order laga: ' + yes.join(', '), no.length && 'Supplier ne mana kiya: ' + no.join(', ')].filter(Boolean).join('. ')); return this.close(out, cost);
    }
    const M = s.mach[x.at], sk = s.skill[x.do] ?? .5; if (ids.includes('wafer')) { s.n++; s.w = { no: s.n, clean: false, dirt: .35, oxide: false, pat: null, open: false, doped: null, metal: [], anneal: false, seen: false }; }
    const W = s.w, g = i => s.grade[i]; for (const i of main) if (J.any?.includes(i)) contam += clamp((6 - g(i)) * .11, 0, .5);
    let p = J.p * (.72 + .28 * sk) * (.55 + .45 * M.hp) * { fast: .86, normal: 1, careful: 1.09 }[x.care];
    if (x.do === 'pattern') p *= x.nm >= 1000 ? 1 : x.nm >= 180 ? .9 : x.nm >= 65 ? .72 : x.nm >= 20 ? .48 : .26;
    if (x.do === 'deposit' && main.some(i => ['tungsten', 'tantalum', 'cobalt', 'hafnium'].includes(i))) p *= .68; if (x.do === 'purify') p *= main.some(i => ['quartz', 'metsi', 'phosphate', 'fluorspar'].includes(i)) ? .8 : 1; p = clamp(p, .02, .98);
    const fault = this.rnd() < (1 - M.hp) * .3 + .015 && x.do !== 'repair', cut = !fault && x.at === 'furnace' && this.rnd() < .05, roll = this.rnd(); M.hp = clamp(M.hp - (.03 + this.rnd() * .05), .15, 1); out.chance = Math.round(p * 100); out.roll = Math.round(roll * 100); const ok = roll < p; s.skill[x.do] = clamp(sk + (ok ? .09 : .13), 0, 1);
    if (x.do === 'repair') { cost += 2.5; if (ok) { M.hp = .95; M.down = false; } done(ok, ok ? `${MACHINES[x.at]} phir se theek` : 'Marammat poori nahi hui'); return this.close(out, cost); }
    if (fault) { M.down = true; if (W && J.wafer) W.dirt += .15; out.chance = null; done(false, `${MACHINES[x.at]} beech mein kharab ho gayi. Marammat chahiye`); return this.close(out, cost); }
    if (cut) { if (W && J.wafer) W.dirt += .25; out.chance = null; done(false, 'Bijli chali gayi, kaam beech mein ruk gaya'); return this.close(out, cost); }
    const lose = t => { if (W) W.dirt += .12; done(false, t); };
    switch (x.do) {
      case 'clean': if (ok) { W.dirt *= .3; W.clean = true; done(true, 'Wafer saaf dikh raha hai'); } else lose('Safai theek nahi hui, daag dikh rahe hain'); break;
      case 'oxidise': if (ok) { if (!W.clean) W.dirt += .25; W.dirt += contam * .4; W.oxide = true; W.open = false; done(true, 'Oxide ki parat ug gayi'); } else lose('Parat barabar nahi aayi'); break;
      case 'pattern': if (ok) { W.pat = { nm: x.nm, q: clamp(.55 + this.rnd() * .45, 0, 1) }; done(true, `Pattern likha gaya, target ${x.nm} nm`); } else lose(`${x.nm} nm ki line toot gayi, resist bekaar`); break;
      case 'etch': if (!W.oxide) done(false, 'Wafer par oxide hai hi nahi, etch karne ko kuch nahi tha'); else if (!W.pat) { W.oxide = false; done(false, 'Pattern nahi tha, isliye poori oxide hat gayi'); } else if (ok) { W.open = true; done(true, 'Pattern ke andar khidkiyan khul gayi'); } else { W.pat.q *= .6; lose('Etching zyada ho gayi, kinare kharab'); } break;
      case 'dope': if (ok) { W.dirt += contam * 1.6; W.doped = W.open ? 'khidki' : 'poora'; done(true, W.open ? 'Doping khidkiyon ke andar gayi' : W.oxide ? 'Oxide ne doping rok di, silicon tak kam pahunchi' : 'Poore wafer par ek jaisi doping hui, alag hisse nahi bane'); if (!W.open) out.ok = false; } else lose('Doping barabar nahi hui'); break;
      case 'deposit': if (ok) { W.metal = main.filter(i => METALS.includes(i)); W.dirt += contam * .5; const cu = W.metal.includes('copper') && !['titanium', 'tantalum', 'cobalt'].includes(W.metal[0]); if (cu) W.cu = true; W.anneal = false; done(true, `${W.metal.map(i => ITEMS[i].n).join(' + ')} chadh gaya`); } else lose('Metal ukhad raha hai, chipka nahi'); break;
      case 'anneal': if (ok) { W.anneal = true; W.dirt *= .85; if (W.cu) W.dirt += .8; done(true, 'Garmi ka kaam poora, bahar se theek dikhta hai'); } else lose('Tapmaan sthir nahi raha'); break;
      case 'melt': done(false, 'Silicon lagbhag 1,414 °C par pighalta hai. Yeh furnace 1,100 °C tak hi jaati hai, kuch nahi pighla'); break;
      case 'purify': { const i = main.find(k => RAW.includes(k)), was = g(i); if (ok) { s.grade[i] = Math.min(5, r1(was + .6 + this.rnd() * 1.1)); s.stock[i] += 1; done(true, `${ITEMS[i].n}: shuddhata ${was}N se ${s.grade[i]}N. Chip ka silicon 9N se 11N hota hai`); } else done(false, `${ITEMS[i].n} shuddh nahi hua, thoda maal barbaad`); break; }
      case 'inspect': { const fine = W.pat && (x.at === 'sem' || W.pat.nm >= 500), d = W.dirt; W.seen = true; if (!ok) { done(false, 'Tasveer dhundhli aayi'); break; } done(true, [`Gandagi ${d < .15 ? 'bahut kam' : d < .4 ? 'thodi' : d < .8 ? 'zyada' : 'bahut zyada'}`, W.pat && (fine ? `line lagbhag ${Math.round(W.pat.nm * (1 + (1 - W.pat.q) * .5))} nm, kinare ${W.pat.q > .8 ? 'saaf' : W.pat.q > .55 ? 'thode tedhe' : 'kharab'}` : 'line itni patli ki yeh microscope dekh nahi paata'), W.cu && W.anneal && 'tamba silicon mein ghus gaya hai'].filter(Boolean).join(', ')); break; }
      case 'test': {
        const miss = [!W.oxide && 'oxide', !W.open && 'khuli khidki (pattern + etch)', W.doped !== 'khidki' && 'sahi doping', !W.metal.length && 'metal contact'].filter(Boolean); if (!ok) { done(false, 'Needle ka contact theek nahi baitha, reading nahi mili'); break; } if (miss.length) { done(false, `100 mein se 0 transistor chale. Kami: ${miss.join(', ')}`); W.res = { n: 0 }; break; }
        const D = W.dirt * 2 + (1 - W.pat.q) * 1.2 + (W.anneal ? 0 : .55) + Math.max(0, Math.log2(1000 / W.pat.nm)) * .11, y = Math.exp(-D); let n = 0; for (let i = 0; i < 100; i++) if (this.rnd() < y) n++; W.res = { n, nm: W.pat.nm }; if (n && (!s.best || n / W.pat.nm > s.best.n / s.best.nm)) s.best = { n, nm: W.pat.nm, wafer: W.no, day: this.day };
        done(n > 0, `100 mein se ${n} transistor chale, line ${W.pat.nm} nm${W.anneal ? '' : ', contact kamzor'}`); break;
      }
    }
    return this.close(out, cost);
  }
  arrive() { const s = this.s, got = []; s.orders = s.orders.filter(o => { if (o.at > s.h) return true; s.stock[o.id] += o.qty; got.push(`${ITEMS[o.id].n} (${qtyText(o.id, o.qty)})`); return false; }); return got; }
  close(out, cost) { const s = this.s; out.cost = Math.round(cost * 100) / 100; s.money = Math.round((s.money - out.cost) * 100) / 100; s[out.ok ? 'ok' : 'bad']++; const got = this.arrive(); if (got.length) out.text += '. Delivery aayi: ' + got.join(', '); return out; }
  // what a person in the lab could know (hidden dirt is not told until inspected)
  view() {
    const s = this.s, W = s.w; return { day: this.day, days_left: LIMIT.days - this.day, money_lakh: r1(s.money), wafer_in_hand: W && { no: W.no, cleaned: W.clean, oxide: W.oxide, pattern_nm: W.pat?.nm ?? null, windows_open: W.open, doped: W.doped, metal: W.metal, annealed: W.anneal, last_test: W.res ?? null }, machines: Object.fromEntries(Object.entries(s.mach).map(([k, m]) => [k, m.down ? 'BROKEN' : m.hp > .8 ? 'good' : m.hp > .55 ? 'worn' : 'bad'])), orders_coming: s.orders.map(o => `${o.id} x${o.qty} in ${Math.max(1, Math.ceil((o.at - s.h) / 24))} days`), best_result: s.best };
  }
}
