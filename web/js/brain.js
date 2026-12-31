// Claude's side: one question per round holds a separate private section for each character; the answer is checked here. Asks through the viewer's own Claude account and never more than the limit.
import { SHELVES } from './items.js'; import { JOBS, LIMIT, MACHINES, MINE, SITE } from './rules.js'; import { CREW, whoIs } from './crew.js';
export const MAX_CALLS = 20;
const cut = (s, n) => { s = String(s ?? '').replace(/\s+/g, ' ').trim(); return s.length > n ? s.slice(0, n - 1).trimEnd() + '…' : s; }, name = i => CREW[i]?.name || i;
const KIND = ['idea', 'ask', 'answer', 'agree', 'disagree', 'info'];
const rules = ids => `You play ${ids.length} separate people who work together in a simulated research lab in India: ${ids.map(i => `${i} = ${name(i)}, ${CREW[i].role}`).join('; ')}. Shared mission: get as close as they can to an Nvidia-class AI chip with this lab. A world engine, not you, decides what succeeds. Failure is normal and the ending is open: nobody has planned the story.

Separate minds, the most important rule
- Each person has a PRIVATE section below. A person may only think, say or do things based on their own private section, the public lab information, and lines spoken to them in this round's talk. If only one person knows something, the others must not act on it or mention it until it is told to them.
- They are not one voice. Let each follow their own role, goal and nature. They split work, ask for help, refuse, bargain, change their minds, and disagree when their goals or knowledge really differ. Do not force a quarrel and do not force harmony.

Answer with only one JSON object, no other text, in this order:
{"soch":{${ids.map(i => `"${i}":"private thought"`).join(',')}},
"talk":[{"who":"${ids[0]}","to":"all or one id","kind":"idea|ask|answer|agree|disagree|info","text":"what is said"}],
"goal":"the team goal for now, as ${name(ids[0])} would write it on the board",
"plan":{${ids.map(i => `"${i}":{"agla":"next action","kyun":"why","steps":[],"yaad":"one thing to remember"}`).join(',')}}}
- talk: 2 to ${Math.min(8, ids.length * 2)} lines in the order they are spoken; a later line can answer an earlier one the speaker heard. A line to one id is a quiet talk heard by that person only. At most 95 characters each.
- steps: 0 to 2 jobs per person: {"do":"job","at":"machine","use":[{"id":"item id","qty":1}],"care":"fast|normal|careful"}. Extra fields when they fit: "wafer":"W1", "design":"D1", "feature_nm":180, "days":3, "who":"teammate id" for help or watch, "bench":"A" for survey or dig, "to":"mine" for travel, "after":"teammate id" to start only when that teammate has finished this round (use it to hand over a wafer). The second job is skipped if the first fails.
- There are two places: lab and mine (see who_is_where). A person can only use machines where they are now; travel takes most of a day and costs a little money. The second job of the same day may already be at the new place. help and watch only work in the same place. Talking to somebody at the other place is a phone call and works as usual.
- One round is one working day. Everybody works at the same time. One machine and one wafer serve one person at a time, others queue, so split the work. If everybody uses only wait, days are skipped.
- To end the run because it makes no sense to go on, give everybody "steps":[].
- All texts in simple Hinglish in Roman letters, short and natural, like real colleagues. soch, agla, kyun, yaad: at most 110 characters each. Never use he or she words for each other's gender; use names.
- Use only item ids, jobs and machines from the lists. qty is sealed packs, 1 to 3, at most 2 items per job. To start a new wafer put {"id":"wafer","qty":1} first in "use".
- Keep chemistry high level. Never give temperatures, concentrations, mixing ratios, volumes or real procedures.`;
const jobs = Object.entries(JOBS).map(([k, j]) => `${k}${j.at ? ` @ ${[].concat(j.at).length > 2 ? 'the machine itself (lab or mine)' : [].concat(j.at).join(' or ')}` : ''}: ${j.en}${j.wafer ? ' [needs wafer]' : ''}`).join('\n');
const TAG = { in: 'made in India', imp: 'import', pur: 'Indian, not chip pure', unk: 'not checked' };
const shelf = s => SHELVES.flat().map(i => `${i.id}: ${i.n}, ${TAG[i.st]}, purity ${s.grade[i.id]}N, stock ${s.stock[i.id]}`).join('\n'), list = (a, n, none) => a.length ? a.slice(-n).map(x => '- ' + x).join('\n') : '- ' + none;
export function question(lab, ids, know, log, call, max, msg) {
  const last = log.at(-1);
  return `${rules(ids)}

PUBLIC: everybody can see this
Jobs
${jobs}
At the lab (${SITE.lab}): ${Object.entries(MACHINES).filter(([k]) => !MINE.includes(k)).map(([k, v]) => `${k} (${v})`).join(', ')}, the material rack and the wafer tray
At the mine (${SITE.mine}): ${MINE.map(k => `${k} (${MACHINES[k]})`).join(', ')}. Runs on its own diesel. Chain: survey, dig, crush, wash, grade, send. The sand arrives at the lab as item quartz.
A working test transistor needs an oxide, a pattern from a design, open windows (etch), doping inside the windows and a metal contact, in a sensible order. Dirt and rough lines kill devices. A design can hide a mistake.
Total time ${LIMIT.days} days. Facts: this lab has no EUV scanner. India's running government fab works at 180 nm. In this simulation washed sand reaches at most 2.8N; silicon for chips needs 9N to 11N, and India has no commercial polysilicon plant. An Nvidia H100 has 80 billion transistors on a TSMC 4N process.
Rack labels
${shelf(lab.s)}
Lab notice board (JSON): ${JSON.stringify(lab.shared())}
Team goal on the board: ${last?.goal || 'nothing written yet'}
${ids.map(i => { const k = know[i], p = last?.plan[i]; return `
PRIVATE: only ${name(i)} (${i}) knows this
Role: ${CREW[i].role}. Goal: ${CREW[i].goal} Nature: ${CREW[i].nature}
${lab.own(i)}
Own last plan: ${p ? `${p.agla} (${p.kyun})` : 'none, first day'}
Did or saw with own eyes:
${list(k.saw, 9, 'nothing yet')}
Said or heard:
${list(k.heard, 9, 'nothing yet')}
Own memory notes:
${list(k.notes, 6, 'none yet')}`; }).join('\n')}
${msg ? `\nThe visitor who watches this experiment (friendly, not their boss) has just told the whole team, as JSON text: ${JSON.stringify(msg)}\nEverybody heard it. Each person decides freely whether to follow, question, answer or ignore it, and somebody should react to it in the talk.\n` : ''}
This is round ${call} of at most ${max - 1}, day ${lab.day}. Decide now for all ${ids.length} people, each from inside their own head.`;
}
export function reportQuestion(lab, ids, rec, end) {
  const L = rec.log.map(t => [`Round ${t.call}, day ${t.day}. Goal: ${t.goal}${t.msg ? ` | Visitor said: ${JSON.stringify(t.msg)}` : ''}`, ...t.talk.map(l => `  ${name(l.who)} to ${l.to === 'all' ? 'all' : name(l.to)} [${l.kind}]: ${l.text}`), ...(t.ev || []).map(e => `  EVENT: ${e.text}`), ...ids.flatMap(i => (t.steps[i] || []).filter(s => s.what).map(s => `  ${name(i)}: ${s.what} -> ${s.refused ? 'NOT POSSIBLE' : s.skipped ? 'SKIPPED' : s.ok ? 'OK' : 'FAILED'}: ${s.text}`))].join('\n'));
  return `You watched ${ids.length} AI characters work in a simulated Indian chip lab (${ids.map(i => `${i} = ${name(i)}, ${CREW[i].role}`).join('; ')}). The run is over (${end}). Report honestly to the person who set up the experiment. Do not make the result look better than it is.

Log
${L.join('\n')}
Final notice board: ${JSON.stringify(lab.shared())}. Money left: ${Math.round(lab.s.money * 10) / 10} lakh. Best test: ${lab.s.best ? `${lab.s.best.n} of 100 devices at ${lab.s.best.nm} nm` : 'no working transistor'}.

Reply with only one JSON object. Simple Hinglish in Roman letters, each string at most 170 characters, no he or she words:
{"kiya":"what the team achieved","atka":"where they got stuck","disagree":[{"who":"id","with":"id","about":"what they disagreed about and how it ended"}],"surprise":"what surprised you as the observer","facts":["things the log really shows, max 3"],"andaze":["your guesses or simulation assumptions, max 3"]}
Use "disagree":[] if nobody really disagreed.`;
}
// keep only what the world can use; one person's missing part never breaks the others
export const clean = (d, ids) => {
  if (!d || typeof d !== 'object' || Array.isArray(d)) return null; const P = d.plan && typeof d.plan === 'object' ? d.plan : {}, S = d.soch && typeof d.soch === 'object' ? d.soch : {}, o = { goal: cut(d.goal, 120), soch: {}, plan: {}, steps: {}, talk: [] }; let some = false;
  for (const i of ids) { const p = P[i] && typeof P[i] === 'object' ? P[i] : {}; if (P[i] && typeof P[i] === 'object') some = true; o.soch[i] = cut(S[i], 150); o.plan[i] = { agla: cut(p.agla, 130), kyun: cut(p.kyun, 130), yaad: cut(p.yaad, 130) }; o.steps[i] = (Array.isArray(p.steps) ? p.steps : []).slice(0, 2); }
  for (const l of (Array.isArray(d.talk) ? d.talk : []).slice(0, 8)) { const who = whoIs(l?.who), to = /^(all|team|sab)/i.test(l?.to || 'all') ? 'all' : whoIs(l.to), text = cut(l?.text, 120); if (ids.includes(who) && text && who !== to) o.talk.push({ who, to: ids.includes(to) ? to : 'all', kind: KIND.includes(l.kind) ? l.kind : 'info', text }); } return some ? o : null;
};
export const cleanReport = (d, ids) => { if (!d || typeof d !== 'object') return null; const L = a => (Array.isArray(a) ? a : a ? [a] : []).slice(0, 3).map(x => cut(x, 190)).filter(Boolean); return { kiya: cut(d.kiya, 220), atka: cut(d.atka, 220), surprise: cut(d.surprise, 220), facts: L(d.facts), andaze: L(d.andaze), disagree: (Array.isArray(d.disagree) ? d.disagree : []).slice(0, 5).map(x => ({ who: whoIs(x?.who), with: whoIs(x?.with), about: cut(x?.about, 200) })).filter(x => ids.includes(x.who) && ids.includes(x.with) && x.about) }; };
const MSG = { not_granted: 'Aapne Claude ki ijazat nahi di, isliye run ruk gaya.', sampling_disabled: 'Is account mein Claude calls band hain.', rate_limited: 'Claude ki limit abhi poori ho gayi. Thodi der baad naya run chalao.', session_expired: 'Claude mein dobara sign in karo.', refused: 'Claude ne is sawal ka jawab nahi diya.', cancelled: 'Run roka gaya.' };
export const why = e => MSG[e?.code] || 'Claude se jawab nahi aaya. Internet dekho aur naya run chalao.';
export class Brain {
  constructor(max) { this.max = Math.min(MAX_CALLS, Math.max(2, max | 0)); this.used = 0; this.ctl = null; }
  static async ready() { try { return window.claude ? await window.claude.use('sample') : null; } catch { return null; } }
  get left() { return this.max - this.used; }
  // the only place that talks to Claude. It counts before it sends, so no path can pass the limit.
  async ask(prompt, onPart) {
    if (this.left <= 0) throw { code: 'limit' }; const fn = await Brain.ready(); if (!fn) throw { code: 'not_here' }; if (this.left <= 0) throw { code: 'limit' }; this.used++; this.ctl = new AbortController();
    try { return await fn.json(prompt, { cache: false, signal: this.ctl.signal, onText: ({ text }) => { const m = /"soch"\s*:\s*\{([^}]*)/.exec(text), o = {}; if (m && onPart) { for (const q of m[1].matchAll(/"(\w+)"\s*:\s*"((?:[^"\\]|\\.)*)/g)) o[q[1]] = cut(q[2].replace(/\\n/g, ' ').replace(/\\(.)/g, '$1'), 150); onPart(o); } } }); } finally { this.ctl = null; }
  }
  stop() { this.ctl?.abort(); }
}
