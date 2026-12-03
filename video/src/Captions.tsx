import React from 'react';
import {a, E, FPS, SANS, TONES} from './theme';
import data from './data/captions.json';

type Chunk = {from: number; to: number; text: string; times: number[]};
const clean = (w: string) => w.replace(/^[*^~]/, '').replace(/_/g, ' ');

/** Split long captions into readable chunks and give every word a reveal frame. */
const build = (): Chunk[] => {
  const out: Chunk[] = [];
  const caps = data.caps as {i: number; s: number; e: number; text: string}[];
  caps.forEach((c, ci) => {
    const words = c.text.split(/\s+/).filter(Boolean);
    const n = words.length;
    const parts = Math.max(1, Math.ceil(n / 9));
    const cuts: number[] = [0];
    for (let k = 1; k < parts; k++) {
      const ideal = Math.round((n * k) / parts);
      let best = ideal;
      for (const d of [0, -1, 1, -2, 2]) {
        const j = ideal + d;
        if (j > cuts[cuts.length - 1] + 2 && j < n - 2 && /[,.:?!…]$/.test(words[j - 1])) {
          best = j;
          break;
        }
      }
      cuts.push(best);
    }
    cuts.push(n);
    const len = (ws: string[]) => ws.reduce((s, w) => s + clean(w).length + 1, 0);
    const total = len(words);
    const s = c.s * FPS;
    const e = c.e * FPS;
    const nextS = ci < caps.length - 1 ? caps[ci + 1].s * FPS : e + 30;
    for (let k = 0; k < cuts.length - 1; k++) {
      const ws = words.slice(cuts[k], cuts[k + 1]);
      const f0 = s + ((e - s) * len(words.slice(0, cuts[k]))) / total;
      const f1 = s + ((e - s) * len(words.slice(0, cuts[k + 1]))) / total;
      const last = k === cuts.length - 2;
      const to = last ? Math.min(nextS - 1, e + 20) : f1;
      const span = (f1 - f0) * 0.72;
      const L = len(ws);
      let acc = 0;
      const times = ws.map((w) => {
        const t = f0 + (span * acc) / L;
        acc += clean(w).length + 1;
        return t;
      });
      out.push({from: f0 - 2, to, text: ws.join(' '), times});
    }
  });
  return out;
};
const CHUNKS = build();

export const Captions: React.FC<{f: number; show: number}> = ({f, show}) => {
  if (show <= 0) return null;
  const ch = CHUNKS.find((c) => f >= c.from && f < c.to);
  if (!ch) return null;
  const tone = TONES.dark;
  const inn = a(f, ch.from, 6, 0, 1, E.out);
  const out = 1 - a(f, ch.to - 4, 4, 0, 1, E.lin);
  const toks = ch.text.split(/\s+/).filter(Boolean);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, bottom: 58, display: 'flex', justifyContent: 'center', opacity: show * Math.min(inn, out)}}>
      <div
        style={{
          maxWidth: 1480,
          padding: '15px 30px 17px',
          borderRadius: 30,
          background: 'linear-gradient(180deg, rgba(26,10,52,0.82), rgba(12,4,28,0.86))',
          border: '1.5px solid rgba(255,255,255,0.16)',
          boxShadow: '0 18px 44px -12px rgba(10,0,40,0.55), inset 0 1.5px 0 rgba(255,255,255,0.22)',
          transform: `translateY(${(1 - inn) * 14}px) scale(${0.97 + 0.03 * inn})`,
          fontFamily: SANS,
          fontSize: 44,
          fontWeight: 600,
          lineHeight: 1.24,
          letterSpacing: '-0.015em',
          textAlign: 'center',
          color: '#fff',
        }}
      >
        {toks.map((tk, k) => {
          const key = tk[0] === '^' || tk[0] === '*';
          const lit = a(f, ch.times[k], 5, 0, 1, E.out);
          const word = clean(tk);
          return (
            <span key={k} style={{position: 'relative', display: 'inline-block', whiteSpace: 'pre', margin: key ? '0 0.17em' : '0 0.13em', padding: key ? '0 0.2em' : 0, opacity: key ? 1 : 0.4 + 0.6 * lit, transform: `translateY(${(1 - lit) * 3}px)`}}>
              {key ? <span style={{position: 'absolute', inset: '0.07em 0 0.03em 0', borderRadius: 11, backgroundImage: tone.accent, opacity: 0.16 + 0.84 * lit, transform: `scale(${0.96 + 0.04 * lit})`}} /> : null}
              <span style={{position: 'relative', color: key ? (lit > 0.5 ? tone.accentInk : 'rgba(255,255,255,0.55)') : undefined}}>{word}</span>
            </span>
          );
        })}
      </div>
    </div>
  );
};
