// Claude's side: builds the question, asks through the viewer's own Claude account, checks the answer. Never asks more than the limit.
import { ITEMS, SHELVES } from './items.js'; import { JOBS, LIMIT, MACHINES } from './rules.js';
export const MAX_CALLS = 15;
const cut = (s, n) => { s = String(s ?? '').replace(/\s+/g, ' ').trim(); return s.length > n ? s.slice(0, n - 1).trimEnd() + '…' : s; };
const RULES = `You control one character in a simulated research lab in India. He is the Lead Scientist: curious, impatient, honest about failure, thinks from first principles, likes a cheap test before an expensive one. His mission: get as close as he can to an Nvidia-class AI chip with this lab. A world engine, not you, decides what succeeds. Failure is normal. Nobody has planned the story: decide for yourself what to try, change plans when results surprise you, and stop if it makes no sense to go on.

Rules for your answer
- Reply with only one JSON object, no other text:
{"soch":"what he is thinking now","agla":"what he will do next","kyun":"why","steps":[{"do":"job","at":"machine","use":[{"id":"item id","qty":1}],"care":"fast|normal|careful"}],"yaad":"one thing to remember"}
- steps: 1 or 2 jobs. The second job is skipped if the first fails. Add "feature_nm" for pattern and "days" for wait. To end the run early use "steps":[] and say why in "kyun".
- soch, agla, kyun, yaad: simple Hinglish in Roman letters, short and natural, like a person talking to himself. At most 130 characters each. Be specific to this moment.
- Use only item ids, jobs and machines from the lists. qty is sealed packs, 1 to 3. A job takes at most 2 items. To start on a new wafer include {"id":"wafer","qty":1} with the job; the wafer in hand is replaced.
- Keep chemistry high level. Never give temperatures, concentrations, mixing ratios, volumes or real procedures.`;
const jobs = Object.entries(JOBS).map(([k, j]) => `${k} @ ${[].concat(j.at).length > 2 ? 'any machine' : [].concat(j.at).join(' or ')}: ${j.en}${j.wafer ? ' [needs wafer]' : ''}`).join('\n');
const TAG = { in: 'made in India', imp: 'import', pur: 'Indian, not chip pure', unk: 'not checked' };
const shelf = s => SHELVES.flat().map(i => `${i.id}: ${i.n}, ${TAG[i.st]}, purity ${s.grade[i.id]}N, stock ${s.stock[i.id]}, order ${i.cost} lakh / about ${i.days} days`).join('\n');
export function question(lab, log, call, max, notes) {
  const past = log.flatMap(t => [`Call ${t.call}. Plan: ${t.d.agla} | Why: ${t.d.kyun}`, ...t.steps.map(s => `   ${s.what} -> ${s.refused ? 'REFUSED' : s.skipped ? 'SKIPPED' : s.ok ? 'OK' : 'FAILED'}: ${s.text}`)]).slice(-34).join('\n');
  return `${RULES}

Jobs
${jobs}
Machines: ${Object.entries(MACHINES).map(([k, v]) => `${k} (${v})`).join(', ')}
A working test transistor needs an oxide, a pattern, open windows, doping inside the windows and a metal contact. Dirt and rough lines kill devices.
Budget: ${LIMIT.money} lakh rupees and ${LIMIT.days} days in total. Facts: this lab has no EUV scanner. India's running government fab works at 180 nm. An Nvidia H100 has 80 billion transistors on a TSMC 4N process.

Rack now
${shelf(lab.s)}

Lab now
${JSON.stringify(lab.view())}

His memory notes
${notes.length ? notes.slice(-6).map(n => '- ' + n).join('\n') : '- none yet'}

What happened so far
${past || 'Nothing yet. This is the first decision.'}

This is decision ${call} of at most ${max - 1}. Decide now.`;
}
export function reportQuestion(lab, log, end) {
  return `You were the Lead Scientist in a simulated Indian chip lab. The run is over (${end}). Look back honestly.

Log
${log.flatMap(t => [`${t.call}. ${t.d.soch} | ${t.d.agla} | ${t.d.kyun}`, ...t.steps.map(s => `   ${s.what} -> ${s.refused ? 'REFUSED' : s.skipped ? 'SKIPPED' : s.ok ? 'OK' : 'FAILED'}: ${s.text}`)]).join('\n')}
Final state: ${JSON.stringify(lab.view())}

Reply with only one JSON object. Simple Hinglish in Roman letters, each string at most 160 characters:
{"kiya":"what he did","atka":"where he got stuck","surprise":"what surprised him","facts":["things the log really shows, max 3"],"andaze":["his guesses or simulation assumptions, max 3"]}`;
}
export const clean = d => { if (!d || typeof d !== 'object' || Array.isArray(d)) return null; const o = { soch: cut(d.soch, 170), agla: cut(d.agla, 150), kyun: cut(d.kyun, 170), yaad: cut(d.yaad, 150), steps: (Array.isArray(d.steps) ? d.steps : []).slice(0, 2) }; return o.soch || o.agla ? o : null; };
export const cleanReport = d => { if (!d || typeof d !== 'object') return null; const L = a => (Array.isArray(a) ? a : a ? [a] : []).slice(0, 3).map(x => cut(x, 190)).filter(Boolean); return { kiya: cut(d.kiya, 220), atka: cut(d.atka, 220), surprise: cut(d.surprise, 220), facts: L(d.facts), andaze: L(d.andaze) }; };
const MSG = { not_granted: 'Aapne Claude ki ijazat nahi di, isliye run ruk gaya.', sampling_disabled: 'Is account mein Claude calls band hain.', rate_limited: 'Claude ki limit abhi poori ho gayi. Thodi der baad naya run chalao.', session_expired: 'Claude mein dobara sign in karo.', refused: 'Claude ne is sawal ka jawab nahi diya.', cancelled: 'Run roka gaya.' };
export const why = e => MSG[e?.code] || 'Claude se jawab nahi aaya. Internet dekho aur naya run chalao.';
export class Brain {
  constructor(max) { this.max = Math.min(MAX_CALLS, Math.max(2, max | 0)); this.used = 0; this.ctl = null; }
  static async ready() { try { return window.claude ? await window.claude.use('sample') : null; } catch { return null; } }
  get left() { return this.max - this.used; }
  // the only place that talks to Claude. It counts before it sends, so no path can pass the limit.
  async ask(prompt, onPart) {
    if (this.left <= 0) throw { code: 'limit' }; const fn = await Brain.ready(); if (!fn) throw { code: 'not_here' }; this.used++; this.ctl = new AbortController();
    try { return await fn.json(prompt, { cache: false, signal: this.ctl.signal, onText: ({ text }) => { const m = /"(?:soch|kiya)"\s*:\s*"((?:[^"\\]|\\.)*)/.exec(text); if (m && onPart) onPart(cut(m[1].replace(/\\n/g, ' ').replace(/\\(.)/g, '$1'), 170)); } }); } finally { this.ctl = null; }
  }
  stop() { this.ctl?.abort(); }
}
