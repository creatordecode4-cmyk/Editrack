// Print one representative frame per beat (late enough that cued elements are visible).
// Resolves markers the same way the storyboard does, including "name>word".
import fs from 'node:fs';
const edit = JSON.parse(fs.readFileSync('src/data/edit.json', 'utf8'));
const src = fs.readFileSync('src/storyboard.tsx', 'utf8');
const body = src.slice(src.indexOf('export const BEATS'));
const ats = [...body.matchAll(/\{\s*at: '([^']+)'/g)].map((m) => m[1]);
const T = (ref) => {
  const m = /^(\w+?)([+-]\d+(\.\d+)?)?$/.exec(ref);
  return edit.marks[m[1]] + (m[2] ? Number(m[2]) : 0);
};
const starts = ats.map((a, i) => (i === 0 ? 0 : Math.round(T(a) * 30) - 3));
const total = edit.frames + 45;
const pos = Number(process.argv[2] || 0.82);
const frames = starts.map((s, i) => {
  const e = i + 1 < starts.length ? starts[i + 1] : total;
  return Math.round(s + (e - s) * pos) - 2;
});
console.log(frames.join(','));
console.error(ats.length, 'beats');
