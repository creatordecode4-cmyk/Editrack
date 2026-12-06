// v9: exact frames for the continuous animations that need their own sounds (load bar, footsteps, sliding stick)
import data from '../src/data/captions.json';
import {STORY} from '../src/storyboard';
const FPS = 30;
const caps = (data as any).caps as {s: number; e: number}[];
const TOTAL = Math.round((data as any).total * FPS);
const cue = (c: number) => { const k = Math.max(0, Math.min(Math.floor(c), caps.length - 1)); const cp = caps[k]; return (cp.s + (c - k) * (cp.e - cp.s)) * FPS; };
const starts = STORY.map((s: any, k: number) => (k === 0 ? 0 : Math.max(0, Math.round(cue(s.i)) - 3)));
const ends = STORY.map((_: any, k: number) => (k < STORY.length - 1 ? starts[k + 1] : TOTAL));
const out: any = {};
STORY.forEach((s: any, k: number) => {
  const T = (x: number) => cue(Math.floor(s.i) + x);
  const p = s.p ?? {};
  if (s.type === 'PhoneLag') out.lag = {k, start: starts[k], end: ends[k], load0: T(0.15), load1: T(0.95), fps0: T(0.9), fps1: T(2.2), lagOn: T(1), spin: T(2), chip1: T(1) + 2, chip2: T(2) + 2};
  if (s.type === 'Blockout') out.blockout = {k, start: starts[k], end: ends[k], line: T(0), bAt: T(0.72), stickAt: T(0.35)};
  if (s.type === 'BugDemo') (out.bug ??= []).push({k, start: starts[k], end: ends[k], kind: p.kind, at: T(p.demoAt ?? 0.4)});
});
console.log(JSON.stringify(out));
