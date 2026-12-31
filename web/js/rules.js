// World rules for the team. Claude proposes, this file decides. No AI here and no fixed ending: a seeded dice, material purity, machine health, skill, money and time.
// All chances, prices, hours and event sizes are assumptions made for the simulation. Chemistry stays high level: sealed packs, no recipes.
import { ITEMS, qtyText } from './items.js'; import { CREW, IDS, whoIs } from './crew.js';
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), r1 = v => Math.round(v * 10) / 10;
export const MACHINES = { hood: 'Fume hood', furnace: 'Furnace', coater: 'Metal coating machine', probe: 'Probe station', sem: 'SEM', scope: 'Optical microscope', pc: 'Design computer', board: 'Whiteboard', desk: 'Order computer' };
export const POWERED = ['hood', 'furnace', 'coater', 'probe', 'sem', 'scope', 'pc'], REAL = ['hood', 'furnace', 'coater', 'probe', 'sem', 'scope'];
const RAW = ['quartz', 'metsi', 'copper', 'aluminium', 'titanium', 'silver', 'gold', 'tin', 'rare', 'fluorspar', 'phosphate', 'borax', 'hafnium', 'gallium'], METALS = ['copper', 'aluminium', 'titanium', 'tungsten', 'cobalt', 'tantalum', 'hafnium', 'gold', 'silver', 'tin', 'indium'], DOPE = ['dopant', 'phosphate', 'borax', 'antimony'];
// what each job needs. any = one of these items. wafer = works on a wafer (one from the tray, or a new one from the rack)
export const JOBS = {
  design: { at: 'pc', t: 'Chip layout design karna', h: 6, p: .92, en: 'draw a new transistor layout. set feature_nm 5-5000. A layout can hide a mistake' },
  check: { at: 'board', t: 'Design ki jaanch', h: 2, p: .9, en: 'review a design and fix mistakes. set design. Somebody other than its author finds more' },
  clean: { at: 'hood', t: 'Wafer ki safai', any: ['cleankit'], wafer: 1, h: 1.5, p: .95, en: 'clean the wafer. use cleankit' },
  etch: { at: 'hood', t: 'Oxide mein khidki kholna (etching)', any: ['hf'], wafer: 1, h: 2, p: .87, en: 'etch the oxide through the pattern. use hf' },
  purify: { at: 'hood', t: 'Material ko shuddh karna', any: RAW, plus: ['cleankit'], h: 8, p: .66, en: 'raise the purity of one raw material at lab scale. use that material + cleankit' },
  oxidise: { at: 'furnace', t: 'Oxide ki parat ugana', any: ['gas'], wafer: 1, h: 4, p: .92, en: 'grow an oxide layer. use gas' },
  dope: { at: 'furnace', t: 'Doping', any: DOPE, wafer: 1, h: 5, p: .85, en: 'dope the silicon. use dopant (or a raw source such as phosphate, borax)' },
  anneal: { at: 'furnace', t: 'Annealing (garmi se sudhaar)', any: ['gas'], wafer: 1, h: 2.5, p: .94, en: 'heat treatment that repairs damage and improves contacts. use gas' },
  melt: { at: 'furnace', t: 'Pighlakar silicon ya crystal banana', any: ['quartz', 'metsi', 'polysi'], h: 6, p: .5, en: 'try to make silicon or a crystal from raw material' },
  deposit: { at: 'coater', t: 'Metal ki parat chadhana', any: METALS, wafer: 1, h: 3, p: .88, en: 'coat metal contacts. use one or two metals (first = lower layer)' },
  pattern: { at: 'sem', t: 'Electron beam se pattern likhna', any: ['resist'], wafer: 1, h: 3, p: .92, en: 'write a design onto the wafer with the electron beam. use resist, set design. Tiny test area only' },
  inspect: { at: ['sem', 'scope'], t: 'Jaanch', wafer: 1, h: 1, p: .97, en: 'look for dirt and defects. sem sees fine lines, scope only above about 500 nm' },
  test: { at: 'probe', t: 'Transistor test', wafer: 1, h: 1.5, p: .97, en: 'electrical test of 100 test devices' },
  repair: { at: REAL, t: 'Machine ki marammat', h: 6, p: .84, en: 'service or repair the machine named in at. costs 2 lakh' },
  order: { at: 'desk', t: 'Order dena', h: .5, p: 1, en: 'order packs. use = up to 2 items with qty. arrives after days, can be refused' },
  help: { at: null, t: 'Saath dena', h: 0, p: 1, en: 'stand with a teammate during their job this round, raises their chance. set who' },
  watch: { at: null, t: 'Paas se dekhna', h: 0, p: 1, en: 'watch a teammate work, to see the result yourself. set who' },
  wait: { at: null, t: 'Intezaar', h: 0, p: 1, en: 'rest. set days 1-10; days are only skipped if everybody waits' }
};
export const LIMIT = { money: 30, days: 45 };
export class Lab {
  constructor(seed) {
    this.s = { seed: seed >>> 0, r: seed >>> 0, h: 8.4, money: LIMIT.money, stock: Object.fromEntries(Object.values(ITEMS).map(i => [i.id, i.stock])), grade: Object.fromEntries(Object.values(ITEMS).map(i => [i.id, i.grade])), mach: Object.fromEntries(REAL.map(k => [k, { hp: k === 'furnace' ? .86 : .94, down: false }])), skill: Object.fromEntries(IDS.map(i => [i, { ...CREW[i].skill }])),
      w: {}, nw: 0, designs: {}, nd: 0, orders: [], best: null, ok: 0, bad: 0, power: true, backAt: 0, ban: 0 }; this.newDay();
  }
  rnd() { let a = this.s.r = (this.s.r + 0x6D2B79F5) >>> 0; a = Math.imul(a ^ a >>> 15, a | 1); a ^= a + Math.imul(a ^ a >>> 7, a | 61); return ((a ^ a >>> 14) >>> 0) / 4294967296; }
  get day() { return Math.floor(this.s.h / 24) + 1; }
  get over() { return this.s.money <= 0 ? 'Paisa khatam' : this.day > LIMIT.days ? 'Samay khatam' : null; }
  newDay() { this.cur = Object.fromEntries(IDS.map(i => [i, 0])); this.busy = {}; }
  // tidy one step coming from Claude: only known jobs, machines, items and sane numbers survive
  static tidy(x) {
    x = x && typeof x === 'object' ? x : {}; const job = String(x.do || '').toLowerCase(), J = JOBS[job]; let at = String(x.at || ''); if (J) { const a = [].concat(J.at); if (!a.includes(at)) at = a[0]; }
    const use = (Array.isArray(x.use) ? x.use : []).slice(0, 3).map(u => ({ id: String(u?.id ?? u), qty: clamp(Math.round(+u?.qty || 1), 1, 3) })).filter((u, i, a) => a.findIndex(q => q.id === u.id) === i), fresh = use.some(u => u.id === 'wafer') && !!J?.wafer, rest = use.filter(u => !fresh || u.id !== 'wafer').slice(0, 2);
    return { do: job, at, use: fresh ? [{ id: 'wafer', qty: 1 }, ...rest] : rest, care: ['fast', 'normal', 'careful'].includes(x.care) ? x.care : 'normal', nm: clamp(Math.round(+x.feature_nm || 1000), 5, 5000), days: clamp(Math.round(+x.days || 1), 1, 10), wafer: /^W\d+$/i.test(x.wafer) ? String(x.wafer).toUpperCase() : null, design: /^D\d+$/i.test(x.design) ? String(x.design).toUpperCase() : null, who: whoIs(x.who), after: whoIs(x.after) };
  }
  lastDesign() { return Object.keys(this.s.designs).pop() || null; }
  // reasons the world refuses before anything is touched. w = the wafer the runner found for this job
  refuse(who, x, w) {
    const s = this.s, J = JOBS[x.do]; if (!J) return `"${x.do.slice(0, 24)}" naam ka kaam is lab mein nahi hota`; if (['help', 'watch'].includes(x.do)) return !x.who || x.who === who ? 'Kiska saath dena hai, yeh nahi bataya' : null; if (x.do === 'wait') return null; const bad = x.use.find(u => !ITEMS[u.id]); if (bad) return `"${bad.id.slice(0, 24)}" rack par nahi hai`;
    if (x.do === 'order') return x.use.length ? null : 'Order mein koi cheez nahi likhi'; if (!s.power && POWERED.includes(x.at) && x.do !== 'repair') return 'Bijli nahi hai'; if (x.do === 'repair' || x.do === 'design') return null;
    if (x.do === 'check') return s.designs[x.design || this.lastDesign()] ? null : 'Jaanchne ke liye koi design nahi hai'; if (s.mach[x.at]?.down) return `${MACHINES[x.at]} kharab hai, pehle marammat`; const fresh = x.use.some(u => u.id === 'wafer');
    if (J.wafer && !fresh && !w) return x.wafer && !s.w[x.wafer] ? `${x.wafer} naam ka wafer hai hi nahi` : 'Tray par koi wafer nahi: rack se naya wafer lena hoga'; if (x.do === 'pattern' && !s.designs[x.design || this.lastDesign()]) return 'Koi design nahi hai: pehle layout banana hoga';
    const main = x.use.filter(u => u.id !== 'wafer'); if (J.any && !main.some(u => J.any.includes(u.id))) return `Is kaam ke liye sahi material nahi liya (chahiye: ${J.any.slice(0, 3).map(i => ITEMS[i].n).join(' / ')})`; if (J.plus && !J.plus.every(i => main.some(u => u.id === i))) return `Saath mein ${J.plus.map(i => ITEMS[i].n).join(', ')} chahiye`;
    const low = x.use.find(u => s.stock[u.id] < u.qty); return low ? s.stock[low.id] ? `${ITEMS[low.id].n} sirf ${s.stock[low.id]} bacha hai` : `${ITEMS[low.id].n} khatam hai: order karna padega` : null;
  }
  take(id, q) { this.s.stock[id] -= q; }
  newWafer() { const id = 'W' + ++this.s.nw; this.s.w[id] = { clean: false, dirt: .35, oxide: false, pat: null, open: false, doped: null, metal: [], anneal: false }; return id; }
  label(x, w) { const J = JOBS[x.do]; if (!J) return x.do || 'kuch nahi'; if (x.do === 'help' || x.do === 'watch') return `${CREW[x.who]?.name || '?'} ${x.do === 'help' ? 'ka saath dena' : 'ka kaam dekhna'}`; if (x.do === 'wait') return 'Intezaar'; if (x.do === 'design') return `${J.t}, ${x.nm} nm`; if (x.do === 'check' || x.do === 'pattern') return `${J.t} (${x.design || this.lastDesign() || '?'})`; if (x.do === 'order') return `Order: ${x.use.map(u => `${ITEMS[u.id]?.n || u.id} (${ITEMS[u.id] ? qtyText(u.id, u.qty) : u.qty})`).join(', ')}`; if (x.do === 'repair') return `${MACHINES[x.at]} ki marammat`; return J.t + (w ? ` (${w})` : ''); }
  hours(x) { const J = JOBS[x.do]; let h = J.h; if (x.do === 'pattern') h += Math.min(20, 600 / (this.s.designs[x.design || this.lastDesign()]?.nm || 1000)); return r1(h * (x.do === 'order' ? 1 : { fast: .6, normal: 1, careful: 1.5 }[x.care])); }
  // the work is done: roll the dice and change the world. Items were already taken from the rack. stop = something happened during the work (power cut, breakdown)
  run(who, x, w, { helper, stop } = {}) {
    const s = this.s, J = JOBS[x.do], h = this.hours(x), main = x.use.map(u => u.id).filter(i => i !== 'wafer'), out = { ok: true, h, cost: 0, chance: null, roll: null, text: '' }; let cost = h * .05, contam = 0;
    const start = Math.max(this.cur[who], this.busy[x.at] || 0, this.busy[w] || 0), end = start + h; this.cur[who] = end; this.busy[x.at] = end; if (w) this.busy[w] = end; out.t = [r1(start), r1(end)];
    const done = (ok, text) => { out.ok = ok; out.text = text; }, close = () => { out.cost = Math.round(cost * 100) / 100; s.money = Math.round((s.money - out.cost) * 100) / 100; s[out.ok ? 'ok' : 'bad']++; return out; }, sk = s.skill[who][x.do] ?? CREW[who].base;
    if (x.do === 'order') {
      const yes = [], no = []; for (const u of x.use) { const I = ITEMS[u.id], imp = I.st === 'imp' || I.st === 'unk'; if (imp && s.ban > s.h) { no.push(`${I.n} (import band hai)`); continue; } if (this.rnd() < I.risk * (1.6 - sk)) { no.push(I.n); continue; } const d = Math.max(1, Math.round(I.days * (.6 + this.rnd() * .5) * (1.15 - sk * .3))); s.orders.push({ id: u.id, qty: u.qty, at: s.h + d * 24 - 6, imp }); cost += I.cost * u.qty * (1.15 - sk * .25); yes.push(`${I.n} ${d} din mein`); }
      done(yes.length > 0, [yes.length && 'Order laga: ' + yes.join(', '), no.length && 'Mana hua: ' + no.join(', ')].filter(Boolean).join('. ')); return close();
    }
    if (stop) { const M = s.mach[x.at]; if (w) s.w[w].dirt += .2; if (/kharab/.test(stop) && M) M.down = true; done(false, stop); return close(); }
    const M = s.mach[x.at] || { hp: 1 }; let p = J.p * (.58 + .42 * sk) * (.52 + .48 * M.hp) * { fast: .86, normal: 1, careful: 1.09 }[x.care] + (helper ? .1 : 0); const D = s.designs[x.design || this.lastDesign()], nm = x.do === 'design' ? x.nm : D?.nm || 1000, W = w && s.w[w], g = i => s.grade[i];
    if (x.do === 'pattern') p *= nm >= 1000 ? 1 : nm >= 180 ? .9 : nm >= 65 ? .7 : nm >= 20 ? .42 : .2; if (x.do === 'design') p *= nm >= 65 ? 1 : nm >= 20 ? .85 : .65; if (x.do === 'deposit' && main.some(i => ['tungsten', 'tantalum', 'cobalt', 'hafnium'].includes(i))) p *= .7; if (x.do === 'purify') p *= main.some(i => ['quartz', 'metsi', 'phosphate', 'fluorspar'].includes(i)) ? .85 : 1; p = clamp(p, .02, .98);
    for (const i of main) if (J.any?.includes(i)) contam += clamp((6 - g(i)) * .11, 0, .5); const real = !!s.mach[x.at], fault = real && x.do !== 'repair' && this.rnd() < (1 - M.hp) * .25 + .01, roll = this.rnd(); if (real) M.hp = clamp(M.hp - (.02 + this.rnd() * .04), .15, 1); out.chance = Math.round(p * 100); out.roll = Math.round(roll * 100); const ok = roll < p; s.skill[who][x.do] = clamp(sk + (ok ? .06 : .09), 0, 1);
    if (x.do === 'repair') { cost += 2; if (ok) { M.hp = .95; M.down = false; } done(ok, ok ? `${MACHINES[x.at]} phir se theek` : 'Marammat poori nahi hui'); return close(); }
    if (fault) { M.down = true; if (W) W.dirt += .15; out.chance = out.roll = null; done(false, `${MACHINES[x.at]} beech mein kharab ho gayi. Marammat chahiye`); return close(); }
    const lose = t => { if (W) W.dirt += .12; done(false, t); };
    switch (x.do) {
      case 'design': if (ok) { const id = 'D' + ++s.nd; s.designs[id] = { nm: x.nm, by: who, flaw: this.rnd() < (x.care === 'careful' ? .22 : x.care === 'fast' ? .5 : .34) + (x.nm < 65 ? .1 : 0), checked: false }; out.design = id; done(true, `Design ${id} taiyar: ${x.nm} nm. Jaanch baaki hai`); } else done(false, 'Layout adhoora raha, rules pass nahi hue'); break;
      case 'check': { const id = x.design || this.lastDesign(), other = D.by !== who, found = D.flaw && this.rnd() < (other ? .9 : .4); if (!ok) { done(false, `${id} ki jaanch adhoori rahi`); break; } D.checked = true; if (found) { D.flaw = false; done(true, `${id} mein galti mili aur theek kar di`); } else done(true, `${id} mein galti nahi mili${other ? '' : ' (apna hi design jaancha)'}`); break; }
      case 'clean': if (ok) { W.dirt *= .3; W.clean = true; done(true, `${w} saaf dikh raha hai`); } else lose('Safai theek nahi hui, daag dikh rahe hain'); break;
      case 'oxidise': if (ok) { if (!W.clean) W.dirt += .25; W.dirt += contam * .4; W.oxide = true; W.open = false; done(true, 'Oxide ki parat ug gayi'); } else lose('Parat barabar nahi aayi'); break;
      case 'pattern': if (ok) { W.pat = { nm, q: clamp(.55 + this.rnd() * .45, 0, 1), d: x.design || this.lastDesign(), flaw: D.flaw }; done(true, `Pattern likha gaya (${W.pat.d}), target ${nm} nm`); } else lose(`${nm} nm ki line toot gayi, resist bekaar`); break;
      case 'etch': if (!W.oxide) done(false, 'Wafer par oxide hai hi nahi, etch karne ko kuch nahi tha'); else if (!W.pat) { W.oxide = false; done(false, 'Pattern nahi tha, isliye poori oxide hat gayi'); } else if (ok) { W.open = true; done(true, 'Pattern ke andar khidkiyan khul gayi'); } else { W.pat.q *= .6; lose('Etching zyada ho gayi, kinare kharab'); } break;
      case 'dope': if (ok) { W.dirt += contam * 1.6; W.doped = W.open ? 'khidki' : 'poora'; done(W.open, W.open ? 'Doping khidkiyon ke andar gayi' : W.oxide ? 'Oxide ne doping rok di, silicon tak kam pahunchi' : 'Poore wafer par ek jaisi doping hui, alag hisse nahi bane'); } else lose('Doping barabar nahi hui'); break;
      case 'deposit': if (ok) { W.metal = main.filter(i => METALS.includes(i)); W.dirt += contam * .5; W.cu = W.metal.includes('copper') && !['titanium', 'tantalum', 'cobalt'].includes(W.metal[0]); W.anneal = false; done(true, `${W.metal.map(i => ITEMS[i].n).join(' + ')} chadh gaya`); } else lose('Metal ukhad raha hai, chipka nahi'); break;
      case 'anneal': if (ok) { W.anneal = true; W.dirt *= .85; if (W.cu) W.dirt += .8; done(true, 'Garmi ka kaam poora, bahar se theek dikhta hai'); } else lose('Tapmaan sthir nahi raha'); break;
      case 'melt': done(false, 'Silicon lagbhag 1,414 °C par pighalta hai. Yeh furnace 1,100 °C tak hi jaati hai, kuch nahi pighla'); break;
      case 'purify': { const i = main.find(k => RAW.includes(k)), was = g(i); if (ok) { s.grade[i] = Math.min(5, r1(was + .6 + this.rnd() * 1.1)); s.stock[i] += 1; done(true, `${ITEMS[i].n}: shuddhata ${was}N se ${s.grade[i]}N. Chip ka silicon 9N se 11N hota hai`); } else done(false, `${ITEMS[i].n} shuddh nahi hua, thoda maal barbaad`); break; }
      case 'inspect': { const fine = W.pat && (x.at === 'sem' || W.pat.nm >= 500), d = W.dirt; if (!ok) { done(false, 'Tasveer dhundhli aayi'); break; } done(true, [`${w}: gandagi ${d < .15 ? 'bahut kam' : d < .4 ? 'thodi' : d < .8 ? 'zyada' : 'bahut zyada'}`, W.pat && (fine ? `line lagbhag ${Math.round(W.pat.nm * (1 + (1 - W.pat.q) * .5))} nm, kinare ${W.pat.q > .8 ? 'saaf' : W.pat.q > .55 ? 'thode tedhe' : 'kharab'}` : 'line itni patli ki yeh microscope dekh nahi paata'), W.cu && W.anneal && 'tamba silicon mein ghus gaya hai'].filter(Boolean).join(', ')); break; }
      case 'test': {
        const miss = [!W.oxide && 'oxide', !W.open && 'khuli khidki (pattern + etch)', W.doped !== 'khidki' && 'sahi doping', !W.metal.length && 'metal contact'].filter(Boolean); if (!ok) { done(false, 'Needle ka contact theek nahi baitha, reading nahi mili'); break; } if (miss.length) { done(false, `100 mein se 0 transistor chale. Kami: ${miss.join(', ')}`); W.res = 0; break; } if (W.pat.flaw) { done(false, `100 mein se 0 transistor chale. Current galat jagah ja raha hai: ${W.pat.d} ke layout mein galti lagti hai`); W.res = 0; break; }
        const Y = Math.exp(-(W.dirt * 2 + (1 - W.pat.q) * 1.2 + (W.anneal ? 0 : .55) + Math.max(0, Math.log2(1000 / W.pat.nm)) * .11)); let n = 0; for (let i = 0; i < 100; i++) if (this.rnd() < Y) n++; W.res = n; if (n && (!s.best || n / W.pat.nm > s.best.n / s.best.nm)) s.best = { n, nm: W.pat.nm, wafer: w, day: this.day };
        done(n > 0, `100 mein se ${n} transistor chale, line ${W.pat.nm} nm${W.anneal ? '' : ', contact kamzor'}`); break;
      }
    }
    return close();
  }
  // things the viewer throws at the team. Returns what happened and who gets to know it
  event(kind, machine) {
    const s = this.s; if (kind === 'power') { s.power = false; s.backAt = s.h + (this.rnd() < .5 ? 12 : 36); return { kind, text: 'Poori lab ki bijli chali gayi', know: 'all' }; }
    if (kind === 'ban') { s.ban = s.h + 24 * (8 + Math.floor(this.rnd() * 9)); const lost = s.orders.filter(o => o.imp); s.orders = s.orders.filter(o => !o.imp); return { kind, text: `Import band ho gaya${lost.length ? `. Raste ka maal bhi ruk gaya: ${lost.map(o => ITEMS[o.id].n).join(', ')}` : ''}`, know: ['mining'] }; }
    if (kind === 'budget') { const cut = r1(s.money * .4); s.money = r1(s.money - cut); return { kind, text: `Budget se ₹${cut} lakh kaat liye gaye, ₹${s.money} lakh bache`, know: ['lead'] }; }
    const up = REAL.filter(k => !s.mach[k].down), k = machine || up[Math.floor(this.rnd() * up.length)]; if (!k) return null; s.mach[k].down = true; s.mach[k].hp = Math.min(s.mach[k].hp, .5); return { kind: 'break', machine: k, text: `${MACHINES[k]} kharab ho gayi`, know: 'near' };
  }
  // the working day ends; the next one starts at 8:30. Days are skipped only when everybody waits
  endDay(skip) { const s = this.s, d0 = this.day, last = s.h + Math.max(...Object.values(this.cur)), d = Math.max(Math.floor(last / 24), d0 - 1) + 1 + Math.max(0, (skip || 1) - 1), out = []; s.h = d * 24 + 8.5; s.money = Math.round((s.money - (this.day - d0) * .4) * 100) / 100; const got = this.arrive(); if (got.length) out.push({ text: 'Delivery aayi: ' + got.join(', '), know: 'all' }); if (!s.power && s.h >= s.backAt) { s.power = true; out.push({ text: 'Bijli wapas aa gayi', know: 'all' }); } if (s.ban && s.h >= s.ban) { s.ban = 0; out.push({ text: 'Import phir se khul gaya', know: ['mining'] }); } this.newDay(); return out; }
  arrive() { const s = this.s, got = []; s.orders = s.orders.filter(o => { if (o.at > s.h) return true; s.stock[o.id] += o.qty; got.push(`${ITEMS[o.id].n} (${qtyText(o.id, o.qty)})`); return false; }); return got; }
  // what anybody can read off the lab: the card on each wafer, the design list, the calendar
  shared() { const s = this.s; return { day: this.day, days_left: LIMIT.days - this.day, power: s.power ? 'on' : 'OFF', wafers_on_tray: Object.fromEntries(Object.entries(s.w).map(([k, W]) => [k, { cleaned: W.clean, oxide: W.oxide, pattern: W.pat ? `${W.pat.d} ${W.pat.nm} nm` : null, windows_open: W.open, doped: W.doped, metal: W.metal, annealed: W.anneal }])), designs: Object.fromEntries(Object.entries(s.designs).map(([k, d]) => [k, `${d.nm} nm by ${CREW[d.by].name}, ${d.checked ? 'checked' : 'NOT checked'}`])), deliveries_expected: s.orders.map(o => `${o.id} x${o.qty} in about ${Math.max(1, Math.ceil((o.at - s.h) / 24))} days`) }; }
  // what only one person knows by virtue of the job
  own(who) { const s = this.s; return who === 'lead' ? `Budget left: ${r1(s.money)} lakh rupees (only you see the account).` : who === 'fab' ? `Machine condition by your own log: ${REAL.map(k => `${k} ${s.mach[k].hp > .8 ? 'good' : s.mach[k].hp > .55 ? 'worn' : 'poor'}`).join(', ')}.` : who === 'mining' ? `Your price list (lakh rupees per pack / usual days): ${Object.values(ITEMS).map(i => `${i.id} ${i.cost}/${i.days}`).join(', ')}.` : ''; }
}
