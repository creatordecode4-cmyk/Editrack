// Prints the raw-footage frame ranges used by the talking-head scenes (same mapping as Main.tsx build()).
import data from '../src/data/captions.json';
import {STORY} from '../src/storyboard';
const FPS = 30;
const caps = (data as any).caps as {s: number; e: number}[];
const segs = (data as any).segs as [number, number, number][];
const TOTAL = Math.round((data as any).total * FPS);
const cue = (c: number) => { const k = Math.max(0, Math.min(Math.floor(c), caps.length - 1)); const cp = caps[k]; return (cp.s + (c - k) * (cp.e - cp.s)) * FPS; };
const starts = STORY.map((s: any, k: number) => (k === 0 ? 0 : Math.max(0, Math.round(cue(s.i)) - 3)));
const out: any[] = [];
STORY.forEach((s: any, k: number) => {
  if (s.type !== 'Face') return;
  const start = starts[k], end = k < STORY.length - 1 ? starts[k + 1] : TOTAL;
  const t0 = start / FPS, t1 = end / FPS;
  const hit = segs.filter(([rs, re, os]) => os < t1 && os + (re - rs) > t0);
  hit.forEach(([rs, , os], j) => {
    const so = j === 0 ? t0 : Math.max(os, t0);
    const eo = j === hit.length - 1 ? t1 : hit[j + 1][2];
    out.push({scene: k, start, end, from: Math.round((so - t0) * FPS), dur: Math.max(1, Math.round((eo - so) * FPS) + 1), raw: Math.max(0, Math.round((rs + (so - os)) * FPS))});
  });
});
console.log(JSON.stringify(out));
