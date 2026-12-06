import data from '../src/data/captions.json';
import {STORY} from '../src/storyboard';
const FPS = 30;
const caps = (data as any).caps as {s: number; e: number; t?: string; text?: string}[];
const TOTAL = Math.round((data as any).total * FPS);
const cue = (c: number) => { const k = Math.max(0, Math.min(Math.floor(c), caps.length - 1)); const cp = caps[k]; return (cp.s + (c - k) * (cp.e - cp.s)) * FPS; };
const starts = STORY.map((s: any, k: number) => (k === 0 ? 0 : Math.max(0, Math.round(cue(s.i)) - 3)));
const strs = (o: any): string[] => typeof o === 'string' ? [o] : Array.isArray(o) ? o.flatMap(strs) : o && typeof o === 'object' ? Object.values(o).flatMap(strs) : [];
STORY.forEach((s: any, k: number) => {
  const end = k < STORY.length - 1 ? starts[k + 1] : TOTAL;
  const said = caps.slice(Math.floor(s.i), k < STORY.length - 1 ? Math.floor(STORY[k + 1].i) : caps.length).map((c: any) => c.t ?? c.text ?? '').join(' ');
  console.log(JSON.stringify({k, m0: starts[k], m1: end, type: s.type, text: strs(s.p ?? {}).filter((x) => x.length > 2 && !/^[a-z0-9_]+$/.test(x)).join(' | ').slice(0, 140), said: said.slice(0, 220)}));
});
