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
// identity cues: moments that mean something (success / error / strike / counting), from each component's own timing
const idc: any[] = [];
STORY.forEach((s: any, k: number) => {
  const base = Math.floor(s.i);
  const T = (x: number) => cue(base + x);
  const p = s.p ?? {};
  if (s.type === 'Steps' && p.mode !== 'build' && p.done !== undefined && (p.doneAt ?? 0.25) > -1) idc.push({k, f: T(p.doneAt ?? 0.25) + 1, kind: 'success', pan: 0});
  if (s.type === 'Devices') {
    idc.push({k, f: T(0.55) + 1, kind: 'success', pan: -0.35});
    idc.push({k, f: T(3.45) + 4, kind: 'strike', pan: 0});
    idc.push({k, f: T(3.7) + 1, kind: 'error', pan: 0.35});
  }
  if (s.type === 'Prompt' && p.verdict) idc.push({k, f: T(p.verdictAt ?? 1.5) + 1, kind: p.verdict === 'bad' ? 'error' : 'success', pan: 0.3});
  if (s.type === 'Repo') idc.push({k, f: T(2.3) + 1, kind: 'error', pan: 0});
  if (s.type === 'Chapters') {
    idc.push({k, f: T(1.1), kind: 'error', pan: 0});
    const tOne = T(3), span = Math.max(T(3.85) - tOne, 30);
    for (let j = 0; j < 10; j++) idc.push({k, f: tOne + (j * span) / 10 + 1, kind: 'check', step: j, pan: -0.5 + j * 0.11});
  }
  if (s.type === 'Days') {
    const at = T(p.at ?? 0), n = p.total, t0 = Math.min(at, T(0) + 4), lead = at - t0 > 24;
    const fa = (j: number) => (lead ? t0 + 10 + (j * (at - 4 - (t0 + 10))) / n : at + 10 + j * (p.step ?? 6));
    for (let j = 0; j < p.filled; j++) idc.push({k, f: fa(j) + 1, kind: 'count', step: j, pan: -0.45 + (j * 0.9) / Math.max(1, n - 1)});
  }
});
require('fs').writeFileSync('sfx/identity.json', JSON.stringify(idc));
// more identity cues: number landings and rolls, list items, the cube->curve morph, the lag chips
const bez = (x1: number, y1: number, x2: number, y2: number) => (x: number) => {
  let t = x;
  for (let i = 0; i < 20; i++) {
    const cx = 3 * x1 * t * (1 - t) ** 2 + 3 * x2 * t * t * (1 - t) + t ** 3 - x;
    const d = 3 * x1 * (1 - t) ** 2 + 6 * (x2 - x1) * t * (1 - t) + 3 * (1 - x2) * t * t;
    if (Math.abs(d) < 1e-6) break;
    t = Math.min(1, Math.max(0, t - cx / d));
  }
  return 3 * y1 * t * (1 - t) ** 2 + 3 * y2 * t * t * (1 - t) + t ** 3;
};
const inOut = bez(0.65, 0, 0.35, 1);
const idc2: any[] = [];
STORY.forEach((s: any, k: number) => {
  const base = Math.floor(s.i);
  const T = (x: number) => cue(base + x);
  const p = s.p ?? {};
  if (s.type === 'BigNumber') {
    const at = T(p.at ?? 0), t0 = Math.min(at, T(0) + 4);
    const land = p.text ? at : at + (p.roll ?? 34) * 0.35;
    if (!p.text) {
      const dur = Math.max(land - t0, 12);
      let last = p.from ?? 0;
      for (let f = Math.ceil(t0); f < land; f++) {
        const v = Math.round((p.from ?? 0) + (p.to - (p.from ?? 0)) * inOut(Math.min(1, (f - t0) / dur)));
        if (v !== last && v < p.to) idc2.push({k, f, kind: 'roll', step: v, pan: 0});
        last = v;
      }
    }
    idc2.push({k, f: land, kind: 'thud', pan: 0});
  }
  if (s.type === 'List') (p.items ?? []).forEach((it: any, j: number) => idc2.push({k, f: T(it.at ?? j * 0.3) + 1, kind: it.bad ? 'item_bad' : 'item', step: j, pan: p.cols === 2 ? (j % 2 ? 0.35 : -0.35) : 0}));
  if (s.type === 'CubeCurve') idc2.push({k, f: T(p.morphAt ?? 0.5), kind: 'morph', pan: 0});
  if (s.type === 'PhoneLag') {
    idc2.push({k, f: T(1) + 3, kind: 'error', pan: 0.3});
    idc2.push({k, f: T(2) + 3, kind: 'item_bad', step: 0, pan: 0.3});
  }
});
require('fs').writeFileSync('sfx/identity.json', JSON.stringify([...idc, ...idc2]));
