import React, {useMemo} from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {clamp, easeOut} from '../anim';
import type {CaptionGroup, Word} from '../data/types';
import {FPS, GRID, SANS, W} from '../theme';

const MAX_CHARS = 26;
const MAX_WORDS = 5;

/** Split the word stream into short caption phrases (1–2 lines), breaking on pauses and punctuation. */
export const groupWords = (words: Word[]): CaptionGroup[] => {
  const groups: CaptionGroup[] = [];
  let cur: Word[] = [];
  let i0 = 0;
  const flush = (nextStart?: number) => {
    if (!cur.length) return;
    const from = cur[0].s;
    const lastEnd = cur[cur.length - 1].e;
    const to = nextStart !== undefined && nextStart - lastEnd < 0.8 ? nextStart : lastEnd + 0.4;
    groups.push({from, to, words: cur, i0});
    cur = [];
  };
  words.forEach((w, i) => {
    if (!cur.length) i0 = i;
    cur.push(w);
    const next = words[i + 1];
    const chars = cur.reduce((n, x) => n + x.t.length + 1, 0);
    const gap = next ? next.s - w.e : 99;
    const hard = /[.?!:]$/.test(w.t) || /\.\.\.$/.test(w.t);
    const soft = /,$/.test(w.t);
    const nextChars = next ? next.t.length : 0;
    if (!next || w.br || hard || gap > 0.5 || (soft && cur.length >= 3) || cur.length >= MAX_WORDS || chars + nextChars > MAX_CHARS) {
      flush(next?.s);
    }
  });
  // fold a lone short word into the phrase before it, so no caption is a single stray word
  const out: CaptionGroup[] = [];
  const len = (x: CaptionGroup) => x.words.reduce((n, w) => n + w.t.length + 1, 0);
  for (const g of groups) {
    const prev = out[out.length - 1];
    if (prev && g.words.length === 1 && g.words[0].t.length <= 7 && g.from - prev.words[prev.words.length - 1].e < 0.3 && len(prev) + len(g) <= 32 && prev.words.length < 6) {
      prev.words = [...prev.words, ...g.words];
      prev.to = g.to;
    } else {
      out.push({...g});
    }
  }
  return out;
};

const strip = (t: string) => t.replace(/[.,:]+$/g, '');
const mix = (a: number[], b: number[], t: number) => `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * t)).join(',')})`;
const INK = [27, 11, 51];
const WHITE = [255, 255, 255];
const HOT_DARK = [221, 168, 255];
const HOT_LIGHT = [132, 40, 214];

/** Word-by-word captions on the lower third; the word being spoken turns violet. `light` (0..1) follows the canvas. */
export const Captions: React.FC<{words: Word[]; y?: number; size?: number; light?: number}> = ({words, y = GRID.captionY, size = 60, light = 0}) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const groups = useMemo(() => groupWords(words), [words]);
  const g = groups.find((x) => t >= x.from - 0.05 && t < x.to);
  if (!g) return null;
  const local = (t - (g.from - 0.05)) * FPS;
  const left = (g.to - t) * FPS;
  const inP = interpolate(local, [0, 5], [0, 1], {...clamp, easing: easeOut});
  const outP = interpolate(left, [0, 3], [0, 1], clamp);
  const base = mix(WHITE, INK, light);
  const hot = mix(HOT_DARK, HOT_LIGHT, light);
  return (
    <div
      style={{
        position: 'absolute',
        left: (W - 900) / 2,
        width: 900,
        top: y,
        transform: `translateY(-50%) translateY(${(1 - inP) * 10}px)`,
        opacity: inP * (0.3 + 0.7 * outP),
        display: 'flex',
        flexWrap: 'wrap',
        justifyContent: 'center',
        alignItems: 'baseline',
        columnGap: size * 0.27,
        rowGap: size * 0.06,
        fontFamily: SANS,
        fontSize: size,
        fontWeight: 500,
        letterSpacing: '-0.025em',
        lineHeight: 1.14,
        textAlign: 'center',
      }}
    >
      {g.words.map((w, i) => {
        const nextS = g.words[i + 1]?.s ?? w.e + 0.35;
        const active = t >= w.s - 0.03 && t < nextS - 0.03;
        const spoken = t >= w.s - 0.03;
        return (
          <span
            key={g.i0 + i}
            style={{
              display: 'inline-block',
              color: active ? hot : base,
              opacity: spoken ? 1 : 0.38,
              textShadow: light < 0.5 ? `0 2px 22px rgba(6,3,14,0.85)${active ? ', 0 0 26px rgba(190,90,255,0.55)' : ''}` : '0 2px 18px rgba(255,255,255,0.9)',
            }}
          >
            {strip(w.t)}
          </span>
        );
      })}
    </div>
  );
};
