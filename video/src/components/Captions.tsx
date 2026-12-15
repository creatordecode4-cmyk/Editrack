import React from 'react';
import {useCurrentFrame, spring, useVideoConfig} from 'remotion';
import {C, F, clamp01} from '../theme';
import captions from '../data/captions.json';
import {Sparkle} from './ui';

export type Word = {w: string; s: number; e: number; k: number}; // k: 0 normal, 1 keyword, 2 serif, 3 negative
export type Group = {s: number; e: number; words: Word[]; hide?: boolean; pos?: 'low' | 'mid'};

const GROUPS = captions as Group[];

const WordView: React.FC<{word: Word; fps: number; f: number; newest: boolean; size: number; dark: boolean}> = ({word, fps, f, newest, size, dark}) => {
  const at = Math.round(word.s * fps) - 2;
  const p = spring({frame: f - at, fps, config: {damping: 14, mass: 0.6, stiffness: 170}});
  if (f < at) return null;
  const heat = clamp01(1 - (f - at - 4) / 10); // glow cools after the word lands
  const isKey = word.k === 1;
  const isSerif = word.k === 2;
  const isNeg = word.k === 3;
  const baseInk = dark ? '#FFF3EC' : C.ink;
  const color = isKey ? C.accent : isNeg ? C.red : baseInk;
  const fs = isKey ? size * 1.32 : isSerif ? size * 1.22 : size;
  const glow = isKey ? `0 0 ${14 + 16 * heat}px ${C.accentGlow}${heat > 0.1 ? 'ee' : '99'}, 0 0 ${40}px ${C.accent}55` : heat > 0 ? `0 0 ${14 * heat}px rgba(255,157,126,${0.8 * heat})` : 'none';
  return (
    <span
      style={{
        position: 'relative', display: 'inline-block', marginRight: size * 0.26,
        fontFamily: isSerif ? F.serif : F.sans, fontStyle: isSerif ? 'italic' : 'normal',
        fontWeight: isSerif ? 400 : isKey ? 700 : 600, fontSize: fs, color,
        letterSpacing: isSerif ? 0 : '-0.02em', textShadow: glow,
        transform: `translateY(${(1 - Math.min(1, p)) * 22}px) scale(${isKey ? 0.85 + 0.15 * p : 1})`,
        opacity: clamp01(p * 1.6),
        filter: p < 0.95 ? `blur(${(1 - p) * 9}px)` : undefined,
        verticalAlign: 'baseline',
      }}
    >
      {word.w}
      {isKey && newest && <Sparkle size={size * 0.55} style={{right: -size * 0.38, top: -size * 0.32}} />}
    </span>
  );
};

export const Captions: React.FC<{darkFrom?: number; darkTo?: number}> = ({darkFrom = -1, darkTo = -1}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps;
  const idx = GROUPS.findIndex((g, i) => t >= g.s - 0.1 && t < (GROUPS[i + 1]?.s ?? 1e9) - 0.1);
  if (idx < 0) return null;
  const g = GROUPS[idx];
  if (g.hide) return null;
  const next = GROUPS[idx + 1];
  const endF = Math.round(((next?.s ?? g.e + 0.5) - 0.1) * fps);
  const lingerEnd = Math.round((g.e + 0.9) * fps);
  const outAt = Math.min(endF, lingerEnd);
  const out = clamp01((f - (outAt - 5)) / 5);
  const dark = f >= darkFrom && f < darkTo;
  const size = 54;
  let newestI = -1;
  g.words.forEach((w, i) => {
    if (f >= Math.round(w.s * fps) - 2) newestI = i;
  });
  if (newestI < 0) return null;
  const firstAt = Math.round(g.words[0].s * fps) - 2;
  const pillIn = clamp01((f - firstAt + 1) / 4);
  const y = g.pos === 'mid' ? 640 : 846;
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: y, display: 'flex', justifyContent: 'center', opacity: (1 - out) * pillIn, filter: out > 0 ? `blur(${out * 8}px)` : undefined}}>
      <div
        style={{
          maxWidth: 1480, textAlign: 'center', lineHeight: 1.22, padding: '18px 34px',
          borderRadius: 28,
          background: dark ? 'rgba(43,16,19,0.35)' : 'rgba(255,248,244,0.42)',
          boxShadow: dark ? '0 20px 50px rgba(0,0,0,0.25)' : '0 20px 50px rgba(90,40,35,0.10)',
          border: dark ? '1px solid rgba(255,255,255,0.12)' : '1px solid rgba(255,255,255,0.7)',
        }}
      >
        {g.words.map((w, i) => (
          <WordView key={i} word={w} fps={fps} f={f} newest={i === newestI} size={size} dark={dark} />
        ))}
      </div>
    </div>
  );
};
