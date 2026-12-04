import React from 'react';
import {AbsoluteFill} from 'remotion';
import {E, SANS, SERIF, a} from './theme';

/* Kinetic keywords on the talking-head shots (style taken from the creator's reference clip):
   one or two short phrases float in the empty wall space beside the head, large,
   a mix of a clean sans, a serif italic and wide thin capitals.
   Each phrase wipes in left -> right through a soft edge while it de-blurs, then keeps drifting sideways
   until the hard cut. No pill, no full sentence.
   Times are frames on the edit timeline, matched to the spoken word. */
type Kind = 'sans' | 'serif' | 'caps';
type Item = {t: number; text: string; kind: Kind; x: number; y: number; size: number; drift?: number; accent?: boolean};
type Shot = {from: number; to: number; items: Item[]};

const INK = '#1C1030';
const ACCENT = '#4B23B8';

export const FACE_WORDS: Shot[] = [
  // "Some of you must think I'm crazy"  (crazy = 40.91 s)
  {from: 1187, to: 1254, items: [
    {t: 1192, text: 'Some of you think', kind: 'sans', x: 1236, y: 318, size: 58, drift: -0.5},
    {t: 1225, text: "I'm crazy.", kind: 'serif', x: 1222, y: 378, size: 170, drift: 0.6, accent: true},
  ]},
  // "But what's the harm in trying once?"
  {from: 2150, to: 2250, items: [
    {t: 2156, text: "What's the harm", kind: 'sans', x: 1290, y: 300, size: 62, drift: 0.5},
    {t: 2196, text: 'in trying once?', kind: 'serif', x: 1262, y: 362, size: 112, drift: -0.6, accent: true},
  ]},
  // "I can't even describe it in words."  (describe = 329.45 s, words = 331.59 s)
  {from: 9865, to: 9969, items: [
    {t: 9882, text: "Can't describe it", kind: 'sans', x: 1300, y: 312, size: 62, drift: -0.5},
    {t: 9946, text: 'in words.', kind: 'serif', x: 1292, y: 378, size: 176, drift: 0.6, accent: true},
  ]},
  // "The character is doing lunges ... What do I do, bro?"  (lunges = 491.58 s)
  {from: 14719, to: 14824, items: [
    {t: 14745, text: 'LUNGES', kind: 'caps', x: 1190, y: 262, size: 146, drift: -0.7},
    {t: 14786, text: 'What do I do?', kind: 'serif', x: 1236, y: 446, size: 122, drift: 0.6, accent: true},
  ]},
  // "So that's it. I won't give up."  (give up = 617.4 s)
  {from: 18474, to: 18554, items: [
    {t: 18478, text: "So that's it.", kind: 'sans', x: 1150, y: 300, size: 62, drift: 0.5},
    {t: 18520, text: "I won't give up.", kind: 'serif', x: 1110, y: 366, size: 150, drift: -0.6, accent: true},
  ]},
];

const font = (k: Kind, size: number): React.CSSProperties =>
  k === 'serif'
    ? {fontFamily: SERIF, fontStyle: 'italic', fontWeight: 400, fontSize: size, letterSpacing: '-0.01em', lineHeight: 1}
    : k === 'caps'
      ? {fontFamily: '"Inter", system-ui, sans-serif', fontWeight: 200, fontSize: size, letterSpacing: '0.08em', lineHeight: 1}
      : {fontFamily: SANS, fontWeight: 500, fontSize: size, letterSpacing: '-0.02em', lineHeight: 1};

const Phrase: React.FC<{it: Item; f: number}> = ({it, f}) => {
  const lf = f - it.t;
  if (lf < 0) return null;
  const D = it.kind === 'sans' ? 12 : 16;
  const p = a(lf, 0, D, 0, 1, E.out);
  // soft-edged wipe, left -> right
  const edge = p * 130;
  const mask = `linear-gradient(90deg, #000 ${(edge - 30).toFixed(1)}%, transparent ${edge.toFixed(1)}%)`;
  const blur = (1 - p) * 10;
  const x = it.x + (1 - p) * -26 + lf * (it.drift ?? 0);
  const col = it.accent ? ACCENT : INK;
  return (
    <div
      style={{
        position: 'absolute',
        left: x,
        top: it.y,
        whiteSpace: 'nowrap',
        color: col,
        opacity: 0.94,
        filter: `blur(${blur.toFixed(2)}px) drop-shadow(0 ${it.size * 0.05}px ${it.size * 0.12}px rgba(28,16,48,0.16))`,
        WebkitMaskImage: mask,
        maskImage: mask,
        ...font(it.kind, it.size),
      }}
    >
      {it.text}
    </div>
  );
};

export const FaceWords: React.FC<{f: number}> = ({f}) => {
  const shot = FACE_WORDS.find((s) => f >= s.from && f < s.to);
  if (!shot) return null;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {shot.items.map((it, k) => (
        <Phrase key={k} it={it} f={f} />
      ))}
    </AbsoluteFill>
  );
};
