import data from '../src/data/captions.json';
import {STORY} from '../src/storyboard';
const FPS = 30;
const caps = (data as any).caps as {s: number; e: number}[];
const TOTAL = Math.round((data as any).total * FPS);
const cue = (c: number) => { const k = Math.max(0, Math.min(Math.floor(c), caps.length - 1)); const cp = caps[k]; return (cp.s + (c - k) * (cp.e - cp.s)) * FPS; };
const starts = STORY.map((s: any, k: number) => (k === 0 ? 0 : Math.max(0, Math.round(cue(s.i)) - 3)));
const out = STORY.map((s: any, k: number) => ({k, start: starts[k], end: k < STORY.length - 1 ? starts[k + 1] : TOTAL, type: s.type, enter: s.enter ?? null, exit: s.exit ?? null, bg: s.bg ?? null}));
console.log(JSON.stringify(out));
// typing runs (absolute frames): Prompt prompt text and typed Chat messages
const typing: any[] = [];
STORY.forEach((s: any, k: number) => {
  const base = Math.floor(s.i);
  const T = (x: number) => cue(base + x);
  const p = s.p ?? {};
  if (s.type === 'Prompt') typing.push({k, from: T(p.at ?? 0) + 6, text: p.prompt, cps: p.cps ?? 2});
  if (s.type === 'Chat') (p.msgs ?? []).forEach((m: any) => { if (m.typed) typing.push({k, from: T(m.at) + 4, text: m.t, cps: 2}); });
});
require('fs').writeFileSync('sfx/typing.json', JSON.stringify(typing));
