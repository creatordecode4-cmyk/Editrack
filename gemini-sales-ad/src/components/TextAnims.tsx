import React from 'react';
import {C, FONT, SPRING_TEXT} from '../theme';
import {clamp, mix, prog, sp} from '../lib';

// Shared "heat cooling": newest unit glows Gemini blue, then cools to white.
const BLUE_LIGHT: [number, number, number] = [174, 203, 250];
const WHITE: [number, number, number] = [255, 255, 255];
const glowShadow = (k: number) =>
  k <= 0.01 ? 'none' : `0 0 ${12 * k}px rgba(66,133,244,${0.85 * k}), 0 0 ${32 * k}px rgba(66,133,244,${0.45 * k})`;

type Base = {f: number; size: number; weight: number; color?: string; letterSpacing?: string};

/** /text-glow-bounce : words drop from 32px, single soft overshoot (<8% of size), -3deg -> 0. */
export const GlowBounceWords: React.FC<Base & {words: string[]; starts: number[]}> = ({f, words, starts, size, weight, letterSpacing = '-0.02em'}) => (
  <div style={{display: 'flex', justifyContent: 'center', gap: size * 0.26, fontFamily: FONT, fontWeight: weight, fontSize: size, letterSpacing, lineHeight: 1.12}}>
    {words.map((w, i) => {
      const s = sp(f, starts[i], {stiffness: 140, damping: 13});
      const y = (1 - s) * -32;
      const rot = (1 - s) * -3;
      const cool = prog(f, starts[i] + 6, starts[i] + 16);
      const op = clamp((f - starts[i]) / 5);
      return (
        <span
          key={i}
          style={{
            display: 'inline-block',
            transform: `translateY(${y}px) rotate(${rot}deg)`,
            opacity: op,
            color: mix(BLUE_LIGHT, WHITE, cool),
            textShadow: glowShadow(1 - cool),
          }}
        >
          {w}
        </span>
      );
    })}
  </div>
);

/** /text-slide-in : each word slides in from the right (56px) with a spring overshoot; newest glows. */
export const SlideInWords: React.FC<Base & {words: string[]; start: number; gap?: number; align?: 'left' | 'center'}> = ({
  f,
  words,
  start,
  gap = 6,
  size,
  weight,
  color = C.white,
  align = 'left',
  letterSpacing = '-0.02em',
}) => (
  <div
    style={{
      display: 'flex',
      justifyContent: align === 'left' ? 'flex-start' : 'center',
      gap: size * 0.27,
      fontFamily: FONT,
      fontWeight: weight,
      fontSize: size,
      letterSpacing,
      lineHeight: 1.15,
      whiteSpace: 'nowrap',
    }}
  >
    {words.map((w, i) => {
      const st = start + i * gap;
      const s = sp(f, st, SPRING_TEXT);
      const x = (1 - s) * 56;
      const blur = 8 * (1 - clamp((f - st) / 8));
      const cool = prog(f, st + 6, st + 16);
      return (
        <span
          key={i}
          style={{
            display: 'inline-block',
            transform: `translateX(${x}px)`,
            opacity: clamp((f - st) / 6),
            filter: blur > 0.05 && f >= st ? `blur(${blur}px)` : undefined,
            color: color === C.white ? mix(BLUE_LIGHT, WHITE, cool) : color,
            textShadow: glowShadow(1 - cool),
          }}
        >
          {w}
        </span>
      );
    })}
  </div>
);

/** /text-typewriter : chars appear at `fpc` frames per char, newest char glows and snaps white,
 *  caret blinks with a small bounce. Returns the line plus caret. */
export const TypewriterLine: React.FC<
  Base & {text: string; start: number; fpc: number; showCaret?: boolean; caretUntil?: number; caretColor?: string}
> = ({f, text, start, fpc, size, weight, color = C.white, showCaret = true, caretUntil = 99999, letterSpacing = '-0.01em', caretColor = C.blueSoft}) => {
  const n = clamp(Math.floor((f - start) / fpc) + 1, 0, text.length);
  const typing = f >= start && n < text.length;
  const done = f >= start + text.length * fpc;
  // caret: solid while typing, blinks (15f period) after; each blink-on pops with a small bounce
  const since = f - (start + text.length * fpc);
  const blinkOn = typing || f < start || Math.floor(Math.max(since, 0) / 15) % 2 === 0;
  const blinkStart = start + text.length * fpc + Math.floor(Math.max(since, 0) / 30) * 30;
  const pop = done ? sp(f, blinkStart, {stiffness: 260, damping: 14}) : 1;
  const caretVisible = showCaret && f >= start - 10 && f < caretUntil && blinkOn;
  return (
    <div style={{fontFamily: FONT, fontWeight: weight, fontSize: size, letterSpacing, lineHeight: 1.15, color, whiteSpace: 'pre', display: 'flex', alignItems: 'center'}}>
      <span>
        {text.slice(0, Math.max(n - 1, 0))}
        {n > 0 ? (
          <span
            style={{
              color: mix(BLUE_LIGHT, WHITE, prog(f, start + (n - 1) * fpc + 1, start + (n - 1) * fpc + 4)),
              textShadow: glowShadow(1 - prog(f, start + (n - 1) * fpc, start + (n - 1) * fpc + 4)),
            }}
          >
            {text[n - 1]}
          </span>
        ) : null}
      </span>
      <span
        style={{
          display: 'inline-block',
          width: Math.max(3, size * 0.06),
          height: size * 1.05,
          marginLeft: size * 0.06,
          borderRadius: 3,
          background: caretColor,
          boxShadow: `0 0 12px ${caretColor}`,
          opacity: caretVisible ? 1 : 0,
          transform: `scaleY(${0.82 + 0.18 * pop})`,
        }}
      />
    </div>
  );
};

/** Glow word reveal for answer text: words fade up from blur, keywords stay lit (light blue). */
export const GlowWordsReveal: React.FC<Base & {text: string; keys: string[]; start: number; gap?: number}> = ({
  f,
  text,
  keys,
  start,
  gap = 2,
  size,
  weight,
}) => {
  const words = text.split(' ');
  return (
    <div style={{fontFamily: FONT, fontSize: size, lineHeight: 1.3, letterSpacing: '-0.005em', whiteSpace: 'nowrap'}}>
      {words.map((w, i) => {
        const st = start + i * gap;
        const u = clamp((f - st) / 9);
        const isKey = keys.includes(w);
        const cool = prog(f, st + 6, st + 16);
        const baseCol = isKey ? C.blueSoft : 'rgba(255,255,255,0.88)';
        return (
          <span
            key={i}
            style={{
              display: 'inline-block',
              marginRight: size * 0.28,
              opacity: u,
              transform: `scale(${0.95 + 0.05 * u})`,
              filter: u < 1 && u > 0 ? `blur(${8 * (1 - u)}px)` : undefined,
              fontWeight: isKey ? 600 : weight,
              color: isKey ? baseCol : f < st + 16 ? mix(BLUE_LIGHT, [235, 238, 245], cool) : baseCol,
              textShadow: isKey ? `0 0 ${14 - 6 * cool}px rgba(66,133,244,${0.75 - 0.35 * cool})` : glowShadow(1 - cool),
            }}
          >
            {w}
          </span>
        );
      })}
    </div>
  );
};
