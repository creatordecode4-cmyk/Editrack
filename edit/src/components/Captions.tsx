import React, {useMemo} from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {clamp, easeOut} from '../anim';
import type {CaptionGroup, Word} from '../data/types';
import {C, FONT, FPS, GRID, W} from '../theme';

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
    const to = nextStart !== undefined && nextStart - lastEnd < 0.9 ? nextStart : lastEnd + 0.45;
    groups.push({from, to, words: cur, i0});
    cur = [];
  };
  words.forEach((w, i) => {
    if (!cur.length) i0 = i;
    cur.push(w);
    const next = words[i + 1];
    const chars = cur.reduce((n, x) => n + x.t.length + 1, 0);
    const gap = next ? next.s - w.e : 99;
    const punct = /[.,!?…]$/.test(w.t);
    const nextChars = next ? next.t.length : 0;
    if (!next || w.br || gap > 0.42 || (punct && cur.length >= 2) || cur.length >= MAX_WORDS || chars + nextChars > MAX_CHARS) {
      flush(next?.s);
    }
  });
  return groups;
};

const strip = (t: string) => t.replace(/[.,]$/g, '');

export const Captions: React.FC<{words: Word[]; y?: number; size?: number}> = ({words, y = GRID.captionY, size = 66}) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const groups = useMemo(() => groupWords(words), [words]);
  const g = groups.find((x) => t >= x.from - 0.05 && t < x.to);
  if (!g) return null;
  const local = (t - (g.from - 0.05)) * FPS;
  const left = (g.to - t) * FPS;
  const inP = interpolate(local, [0, 6], [0, 1], {...clamp, easing: easeOut});
  const outP = interpolate(left, [0, 4], [0, 1], clamp);
  return (
    <div
      style={{
        position: 'absolute',
        left: (W - 900) / 2,
        width: 900,
        top: y,
        transform: `translateY(-50%) translateY(${(1 - inP) * 14}px)`,
        opacity: inP * (0.25 + 0.75 * outP),
        display: 'flex',
        flexWrap: 'wrap',
        justifyContent: 'center',
        alignItems: 'baseline',
        columnGap: size * 0.3,
        rowGap: size * 0.1,
        fontFamily: FONT,
        fontSize: size,
        fontWeight: 800,
        letterSpacing: '-0.025em',
        lineHeight: 1.16,
        textAlign: 'center',
      }}
    >
      {g.words.map((w, i) => {
        const active = t >= w.s - 0.03 && t < (g.words[i + 1]?.s ?? w.e + 0.3) - 0.03;
        const spoken = t >= w.s - 0.03;
        const since = (t - (w.s - 0.03)) * FPS;
        const bump = active ? interpolate(since, [0, 3, 9], [0.96, 1.06, 1.0], clamp) : 1;
        return (
          <span
            key={g.i0 + i}
            style={{
              display: 'inline-block',
              color: active ? C.violet : C.navy,
              opacity: spoken ? 1 : 0.34,
              transform: `scale(${bump})`,
              transformOrigin: '50% 70%',
              textShadow: '0 2px 18px rgba(255,255,255,0.9)',
            }}
          >
            {strip(w.t)}
          </span>
        );
      })}
    </div>
  );
};
