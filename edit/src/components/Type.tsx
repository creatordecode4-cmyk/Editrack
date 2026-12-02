import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {clamp, easeOut} from '../anim';
import {SANS, SERIF, useT} from '../theme';

type Tok = {t: string; serif: boolean; accent: boolean; dim: boolean};

/** "*word*" = serif italic · "_word_" = accent colour · "~word~" = dimmed. Markers can be combined: "*_word_*". */
const parse = (line: string): Tok[] => {
  const on = {'*': false, _: false, '~': false} as Record<string, boolean>;
  return line
    .split(' ')
    .filter(Boolean)
    .map((raw) => {
      let t = raw;
      // opening markers
      while (t.length > 1 && '*_~'.includes(t[0])) {
        on[t[0]] = true;
        t = t.slice(1);
      }
      const closing: string[] = [];
      while (t.length > 1 && '*_~'.includes(t[t.length - 1])) {
        closing.push(t[t.length - 1]);
        t = t.slice(0, -1);
      }
      const tok = {t: t.length > 1 ? t.replace(/\+/g, '\u00A0') : t, serif: on['*'], accent: on._, dim: on['~']};
      closing.forEach((c) => (on[c] = false));
      return tok;
    });
};

/**
 * Editorial display type: light sans with serif-italic special words. Words drift up out of a
 * short soft blur one after another, then stay perfectly sharp.
 */
export const Big: React.FC<{
  lines: string[];
  size: number;
  at?: number;
  /** per-line start frames (overrides at + stagger) */
  cues?: number[];
  stagger?: number;
  align?: 'left' | 'center' | 'right';
  color?: string;
  accent?: string;
  weight?: number;
  leading?: number;
  style?: React.CSSProperties;
  lineGap?: number;
  /** shrink any line whose estimated width would exceed this many px */
  maxWidth?: number;
}> = ({lines, size, at = 0, cues, stagger = 3, align = 'left', color, accent, weight = 300, leading = 0.98, style, lineGap = 7, maxWidth}) => {
  const f = useCurrentFrame();
  const th = useT();
  let n = 0;
  return (
    <div style={{textAlign: align, lineHeight: leading, color: color ?? th.text, ...style}}>
      {lines.map((line, li) => {
        const toks = parse(line);
        const est = toks.reduce((n, tk) => n + tk.t.length * (tk.serif ? 0.47 : 0.53) + 0.24, 0) * size;
        const k = maxWidth && est > maxWidth ? maxWidth / est : 1;
        const base = cues && cues[li] !== undefined ? cues[li] : at + li * lineGap;
        if (cues && cues[li] !== undefined) n = 0;
        return (
          <div key={li} style={{whiteSpace: 'nowrap'}}>
            {toks.map((tk, wi) => {
              const start = base + (cues && cues[li] !== undefined ? wi : n) * stagger;
              n++;
              const p = interpolate(f, [start, start + 10], [0, 1], {...clamp, easing: easeOut});
              return (
                <span
                  key={wi}
                  style={{
                    display: 'inline-block',
                    marginRight: wi < toks.length - 1 ? (tk.serif ? '0.2em' : '0.22em') : 0,
                    fontFamily: tk.serif ? SERIF : SANS,
                    fontStyle: tk.serif ? 'italic' : 'normal',
                    fontWeight: tk.serif ? 400 : weight,
                    fontSize: (tk.serif ? size * 1.13 : size) * k,
                    letterSpacing: tk.serif ? '-0.015em' : '-0.045em',
                    color: tk.accent ? accent ?? th.accent : undefined,
                    opacity: p * (tk.dim ? 0.45 : 1),
                    transform: `translateY(${(1 - p) * size * k * 0.22}px)`,
                    filter: p < 1 ? `blur(${(1 - p) * size * k * 0.08}px)` : undefined,
                  }}
                >
                  {tk.t}
                </span>
              );
            })}
          </div>
        );
      })}
    </div>
  );
};

/** Small tracked label (the only uppercase in the system). */
export const Kicker: React.FC<{children: React.ReactNode; style?: React.CSSProperties; color?: string; size?: number}> = ({children, style, color, size = 24}) => {
  const th = useT();
  return <div style={{fontFamily: SANS, fontSize: size, fontWeight: 500, letterSpacing: '0.22em', textTransform: 'uppercase', color: color ?? th.soft, lineHeight: 1, ...style}}>{children}</div>;
};

/** Body / UI text. */
export const Txt: React.FC<{children: React.ReactNode; size?: number; weight?: number; color?: string; style?: React.CSSProperties}> = ({children, size = 34, weight = 400, color, style}) => {
  const th = useT();
  return <div style={{fontFamily: SANS, fontSize: size, fontWeight: weight, letterSpacing: '-0.015em', lineHeight: 1.2, color: color ?? th.body, ...style}}>{children}</div>;
};
