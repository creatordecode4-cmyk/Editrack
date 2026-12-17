// text-animation-library, rebuilt for 60 fps with ACCENT as the glow colour.
// Commands: /text-typewriter, /text-glow-word, /text-glow-bounce, /text-pixelate, /text-slide-in (caption fix).
import React from 'react';
import { spring } from 'remotion';
import { ACCENT, colors, coolToWhite, fonts, type, withAlpha } from '../../theme';
import { clamp, easeInOutCubic, easeOutCubic, easeOutExpo, prog, rand } from '../../lib/anim';
import { measure } from '../../lib/measure';

const hotShadow = (k: number, strong = 1) =>
  k <= 0.01 ? 'none' : `0 0 ${12 * strong}px ${withAlpha(ACCENT, 0.8 * k)}, 0 0 ${30 * strong}px ${withAlpha(ACCENT, 0.4 * k)}`;

export type Word = { text: string; special?: boolean };
/** 'One message. Everything moves.' + 'moves' -> words with the special flag */
export const toWords = (line: string, special?: string): Word[] =>
  line.split(' ').map((w) => ({ text: w, special: !!special && w.replace(/[.,!?]/g, '') === special }));

type LineProps = {
  words: Word[];
  t: number; // local frame
  arrivals: number[]; // local frame each word arrives
  size?: number;
  weight?: number;
  y?: number; // centre line y in the 1920x1080 frame
  x?: number; // centre x
  exitAt?: number; // local frame to start a 6-frame fade-out (LineClear)
  style?: React.CSSProperties;
};

const wordWidth = (w: Word, size: number, weight: number) =>
  w.special ? measure(w.text, fonts.serif, size * 1.18, 400, true) : measure(w.text, fonts.sans, size, weight, false, -0.025);

/** Animated width so the line re-centres smoothly as words are added (ease-in-out, 12 frames). */
const grow = (t: number, a: number) => easeInOutCubic(prog(t, a, 12));

// ------------------------------------------------------------------ /text-glow-word
export const GlowWords: React.FC<LineProps> = ({ words, t, arrivals, size = type.headline, weight = 600, y = 540, x = 960, exitAt, style }) => {
  const space = size * 0.27;
  const out = exitAt !== undefined ? 1 - prog(t, exitAt, 8) : 1;
  return (
    <div style={{ position: 'absolute', left: 0, width: 1920, top: y - size * 0.75, height: size * 1.5, display: 'flex', justifyContent: 'center', transform: `translateX(${x - 960}px)`, opacity: out, ...style }}>
      {words.map((w, i) => {
        const a = arrivals[i];
        const p = easeOutCubic(prog(t, a, 18));
        const next = arrivals[i + 1] ?? a + 26;
        const cool = prog(t, next, 16);
        const hot = t >= a ? 1 - cool : 0;
        const ww = wordWidth(w, size, weight);
        const g = grow(t, a);
        return (
          <div key={i} style={{ width: (ww + (i < words.length - 1 ? space : 0)) * g, height: '100%', position: 'relative', flexShrink: 0 }}>
            <span
              style={{
                position: 'absolute',
                left: 0,
                top: w.special ? -size * 0.04 : 0,
                whiteSpace: 'nowrap',
                fontFamily: w.special ? fonts.serif : fonts.sans,
                fontStyle: w.special ? 'italic' : 'normal',
                fontWeight: w.special ? 400 : weight,
                fontSize: w.special ? size * 1.18 : size,
                letterSpacing: w.special ? '0' : type.headlineTracking,
                lineHeight: `${size * 1.5}px`,
                color: coolToWhite(ACCENT, t >= a ? cool : 0),
                textShadow: hotShadow(hot * p),
                opacity: p,
                filter: `blur(${8 * (1 - p)}px)`,
                transform: `translateY(${14 * (1 - p)}px) scale(${0.95 + 0.05 * p})`,
                transformOrigin: '50% 60%',
              }}
            >
              {w.text}
            </span>
            {/* star glyph riding the newest word */}
            {hot > 0.02 && p > 0.2 && (
              <span style={{ position: 'absolute', left: ww + size * 0.06, top: size * 0.18, fontSize: size * 0.34, color: ACCENT, opacity: hot * p, textShadow: hotShadow(hot) }}>✦</span>
            )}
          </div>
        );
      })}
    </div>
  );
};

// ------------------------------------------------------------------ /text-glow-bounce
export const BounceWords: React.FC<LineProps & { fps: number }> = ({ words, t, arrivals, fps, size = type.headline, weight = 700, y = 540, x = 960, exitAt, style }) => {
  const space = size * 0.27;
  const out = exitAt !== undefined ? 1 - prog(t, exitAt, 8) : 1;
  return (
    <div style={{ position: 'absolute', left: 0, width: 1920, top: y - size * 0.75, height: size * 1.5, display: 'flex', justifyContent: 'center', transform: `translateX(${x - 960}px)`, opacity: out, ...style }}>
      {words.map((w, i) => {
        const a = arrivals[i];
        const s = spring({ frame: t - a, fps, config: { damping: 9, stiffness: 240, mass: 0.6 } }); // overshoots ~8-10 px
        const visible = t >= a;
        const next = arrivals[i + 1] ?? a + 30;
        const cool = prog(t, next, 16);
        const hot = visible ? 1 - cool : 0;
        const bob = visible ? Math.sin((t - a) / 5) * 2.5 * clamp(1 - (t - a) / 40) : 0;
        const ww = wordWidth(w, size, weight);
        const g = grow(t, a);
        const rot = (i % 2 ? 3 : -3) * (1 - clamp(s));
        return (
          <div key={i} style={{ width: (ww + (i < words.length - 1 ? space : 0)) * g, height: '100%', position: 'relative', flexShrink: 0 }}>
            <span
              style={{
                position: 'absolute',
                left: 0,
                top: 0,
                whiteSpace: 'nowrap',
                fontFamily: fonts.sans,
                fontWeight: weight,
                fontSize: size,
                letterSpacing: type.headlineTracking,
                lineHeight: `${size * 1.5}px`,
                color: coolToWhite(ACCENT, visible ? cool * 0.999 : 0),
                textShadow: hotShadow(hot, 1.4),
                opacity: visible ? clamp((t - a) / 4) : 0,
                transform: `translateY(${-38 * (1 - s) + bob}px) rotate(${rot}deg)`,
              }}
            >
              {w.text}
            </span>
          </div>
        );
      })}
    </div>
  );
};

// ------------------------------------------------------------------ /text-typewriter
/** Advance Typewriter: 1 char per `fpc` frames with 1-3 frame jitter, glowing cursor streak. */
export const TypewriterGlow: React.FC<{
  text: string;
  t: number; // local frame; typing starts at `start`
  start?: number;
  fpc?: number;
  size?: number;
  y?: number;
  blinkBefore?: boolean;
}> = ({ text, t, start = 0, fpc = 4, size = 84, y = 540, blinkBefore = true }) => {
  const arrivals: number[] = [];
  let acc = start;
  for (let i = 0; i < text.length; i++) {
    acc += i === 0 ? 0 : fpc + Math.round(rand(i * 7.1) * 2) - 1;
    arrivals.push(acc);
  }
  const shown = arrivals.filter((a) => t >= a).length;
  const done = shown >= text.length;
  const fullW = measure(text, fonts.mono, size, 600);
  const charW = fullW / text.length;
  const headX = shown * charW;
  // cursor: blinks before/after typing, flickers 80-100% while typing
  const typing = shown > 0 && !done;
  const lastArr = arrivals[arrivals.length - 1];
  const blinkOn = Math.floor((t - (t < start ? 0 : lastArr)) / 30) % 2 === 0;
  const cursorO = typing ? 0.8 + 0.2 * rand(t) : (t < start && !blinkBefore) ? 0 : blinkOn ? 1 : 0.05;
  const speed = typing ? 1 : 0;
  return (
    <div style={{ position: 'absolute', left: 960 - fullW / 2, top: y - size * 0.62, height: size * 1.24, fontFamily: fonts.mono, fontWeight: 600, fontSize: size, lineHeight: `${size * 1.24}px`, whiteSpace: 'pre' }}>
      {text.split('').map((c, i) => {
        const a = arrivals[i];
        if (t < a) return null;
        const age = t - a;
        const snap = clamp(age / 4);
        const cool = clamp((age - 2) / 8);
        return (
          <span
            key={i}
            style={{
              position: 'absolute',
              left: i * charW,
              color: coolToWhite(ACCENT, cool),
              textShadow: hotShadow(1 - cool),
              filter: `blur(${2.5 * (1 - snap)}px)`,
              transform: `skewX(${-14 * (1 - snap)}deg)`,
            }}
          >
            {c}
          </span>
        );
      })}
      {/* motion-blur streak trailing the head over the last 1-2 letters */}
      {speed > 0 && (
        <div style={{ position: 'absolute', left: headX - charW * 1.8, top: size * 0.22, width: charW * 1.8, height: size * 0.8, background: `linear-gradient(90deg, rgba(0,0,0,0), ${withAlpha(ACCENT, 0.35)})`, filter: 'blur(6px)' }} />
      )}
      <div
        style={{
          position: 'absolute',
          left: headX + size * 0.04,
          top: size * 0.08,
          width: size * 0.09,
          height: size * 1.08,
          borderRadius: 3,
          background: ACCENT,
          opacity: cursorO,
          boxShadow: `0 0 14px ${ACCENT}, 0 0 36px ${withAlpha(ACCENT, 0.6)}`,
        }}
      />
    </div>
  );
};
/** Head x of the typewriter cursor in frame px (for the S1 zoom-into-cursor). */
export const typewriterCursorX = (text: string, size: number) => 960 + measure(text, fonts.mono, size, 600) / 2 + size * 0.085;

// ------------------------------------------------------------------ /text-pixelate
export const PixelType: React.FC<{ text: string; t: number; start?: number; fpc?: number; size?: number; y?: number; exitAt?: number }> = ({
  text,
  t,
  start = 0,
  fpc = 3,
  size = 52,
  y = 900,
  exitAt,
}) => {
  const fullW = measure(text, fonts.mono, size, 600);
  const charW = fullW / text.length;
  const shown = clamp(Math.floor((t - start) / fpc) + 1, 0, text.length);
  const done = shown >= text.length;
  const out = exitAt !== undefined ? 1 - prog(t, exitAt, 8) : 1;
  return (
    <div style={{ position: 'absolute', left: 960 - fullW / 2, top: y - size * 0.62, height: size * 1.24, fontFamily: fonts.mono, fontWeight: 600, fontSize: size, lineHeight: `${size * 1.24}px`, whiteSpace: 'pre', opacity: out }}>
      {text.split('').map((c, i) => {
        const a = start + i * fpc;
        if (t < a) return null;
        const age = t - a;
        const pix = age < 1 ? 'url(#pix8)' : age < 2 ? 'url(#pix4)' : age < 3 ? 'url(#pix2)' : 'none';
        const cool = clamp((age - 3) / 8);
        return (
          <span key={i} style={{ position: 'absolute', left: i * charW, color: coolToWhite(ACCENT, cool), filter: pix, textShadow: age >= 3 ? hotShadow((1 - cool) * 0.7) : 'none' }}>
            {c}
          </span>
        );
      })}
      {/* trailing pixel specks */}
      {!done &&
        [0, 1, 2, 3].map((k) => (
          <div
            key={k}
            style={{
              position: 'absolute',
              left: (shown - 1) * charW - rand(t * 3 + k) * charW * 1.5,
              top: size * (0.2 + rand(t * 5 + k) * 0.8),
              width: 6,
              height: 6,
              background: ACCENT,
              opacity: 0.4 + 0.5 * rand(t + k),
            }}
          />
        ))}
      {/* pixel block cursor (flickers like a low-res sprite) */}
      <div style={{ position: 'absolute', left: shown * charW + 4, top: size * 0.3, display: 'grid', gridTemplateColumns: 'repeat(2, 8px)', gap: 2, opacity: done ? (Math.floor(t / 30) % 2 ? 0 : 1) : 0.75 + 0.25 * rand(t) }}>
        {Array.from({ length: 6 }).map((_, k) => (
          <div key={k} style={{ width: 8, height: 8, background: rand(t * 7 + k) > 0.2 ? ACCENT : 'transparent' }} />
        ))}
      </div>
    </div>
  );
};

// ------------------------------------------------------------------ /text-slide-in (caption fix)
/** VO caption: the WHOLE line slides in from the right (expo-out, 18 f), no glow, white 70%,
 *  lower third, smaller than headlines. Fades out over the last 12 frames. */
export const CaptionLine: React.FC<{ text: string; t: number; dur: number; y?: number; size?: number }> = ({ text, t, dur, y = 930, size = type.caption }) => {
  if (t < 0 || t > dur) return null;
  const inn = easeOutExpo(prog(t, 0, 18));
  const outP = prog(t, dur - 12, 12);
  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        width: 1920,
        top: y - size * 0.7,
        textAlign: 'center',
        fontFamily: fonts.sans,
        fontWeight: 500,
        fontSize: size,
        letterSpacing: '-0.01em',
        color: colors.caption,
        textShadow: '0 2px 14px rgba(0,0,0,0.8)',
        opacity: clamp(inn * 1.3) * (1 - outP),
        transform: `translateX(${50 * (1 - inn)}px) translateY(${-6 * outP}px)`,
        filter: `blur(${3 * (1 - inn)}px)`,
      }}
    >
      {text}
    </div>
  );
};

// ------------------------------------------------------------------ S9 kinetic flash
/** Plain kinetic flash: hard-on, 5-frame settle from 1.06x, no glow, no cooling. */
export const KineticFlash: React.FC<{ word: string; t: number; size?: number; x?: number; y?: number; align?: 'center' | 'left' }> = ({ word, t, size = 112, x = 960, y = 540, align = 'center' }) => {
  const s = 1.06 - 0.06 * easeOutCubic(prog(t, 0, 5));
  return (
    <div
      style={{
        position: 'absolute',
        left: align === 'center' ? x - 960 : x,
        width: align === 'center' ? 1920 : undefined,
        top: y - size * 0.62,
        textAlign: align,
        fontFamily: fonts.sans,
        fontWeight: 800,
        fontSize: size,
        letterSpacing: '-0.035em',
        lineHeight: 1.24,
        color: colors.text,
        transform: `scale(${s})`,
        transformOrigin: align === 'center' ? '50% 50%' : '0% 50%',
        textShadow: '0 4px 30px rgba(0,0,0,0.7)',
      }}
    >
      {word}
    </div>
  );
};
