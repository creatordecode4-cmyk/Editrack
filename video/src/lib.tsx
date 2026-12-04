import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {a, E, Tone, SANS, SERIF, MONO} from './theme';
import {ASSETS} from './assets';

/* ---------- Liquid-glass card ---------- */
export const Glass: React.FC<{
  tone: Tone;
  r?: number;
  pad?: number | string;
  style?: React.CSSProperties;
  children?: React.ReactNode;
  shine?: number; // 0..1 position of the specular sweep, undefined = static
}> = ({tone, r = 40, pad = 36, style, children, shine}) => (
  <div
    style={{
      position: 'relative',
      borderRadius: r,
      padding: pad,
      background: tone.cardFill,
      backdropFilter: 'blur(16px) saturate(1.25)',
      WebkitBackdropFilter: 'blur(16px) saturate(1.25)',
      border: `1px solid ${tone.cardBorder}`,
      boxShadow: tone.cardShadow,
      overflow: 'hidden',
      ...style,
    }}
  >
    {/* top-left rim light */}
    <div
      style={{
        position: 'absolute',
        inset: 0,
        borderRadius: r,
        background: tone.dark
          ? 'linear-gradient(180deg, rgba(255,255,255,0.12) 0%, transparent 30%)'
          : 'linear-gradient(180deg, rgba(255,255,255,0.55) 0%, transparent 30%)',
        pointerEvents: 'none',
      }}
    />
    {shine !== undefined && shine > 0 && shine < 1 ? (
      <div
        style={{
          position: 'absolute',
          top: '-20%',
          bottom: '-20%',
          width: '34%',
          left: `${-40 + shine * 150}%`,
          transform: 'skewX(-18deg)',
          background: `linear-gradient(90deg, transparent, rgba(255,255,255,${tone.dark ? 0.16 : 0.55}), transparent)`,
          pointerEvents: 'none',
        }}
      />
    ) : null}
    <div style={{position: 'relative'}}>{children}</div>
  </div>
);

/* ---------- Entrance wrapper ----------
   Motion weight: 'heavy' = cards / images (longer, soft landing), default = medium pop,
   'light' = chips / tags (quick, small travel). Same three settings everywhere. */
export const Pop: React.FC<{
  f: number;
  at: number;
  dur?: number;
  y?: number;
  x?: number;
  s?: number;
  blur?: number;
  rot?: number;
  w?: 'heavy' | 'light';
  style?: React.CSSProperties;
  children?: React.ReactNode;
  ease?: (n: number) => number;
}> = ({f, at, w, dur, y = 34, x = 0, s = 0.92, blur, rot = 0, style, children, ease}) => {
  const D = dur ?? (w === 'heavy' ? 24 : w === 'light' ? 11 : 16);
  const EZ = ease ?? (w === 'heavy' ? E.heavy : w === 'light' ? E.out : E.back);
  const B = blur ?? (w === 'heavy' ? 14 : w === 'light' ? 5 : 10);
  const k = w === 'light' ? 0.45 : 1;
  const o = a(f, at, D * 0.6, 0, 1, E.out);
  if (o <= 0) return <div style={{...style, opacity: 0}}>{children}</div>;
  const p = a(f, at, D, 0, 1, EZ);
  const b = a(f, at, D * 0.7, B, 0, E.out);
  return (
    <div
      style={{
        ...style,
        opacity: o,
        transform: `translate(${(1 - p) * x * k}px, ${(1 - p) * y * k}px) scale(${s + (1 - s) * p}) rotate(${(1 - p) * rot}deg)`,
        filter: b > 0.2 ? `blur(${b}px)` : undefined,
      }}
    >
      {children}
    </div>
  );
};

/* ---------- Ghost slot: dashed outline that holds the place of an element that has not arrived yet,
   so the frame stays balanced while a row builds. Fades out as the real element lands. ---------- */
export const Ghost: React.FC<{f: number; tone: Tone; until: number; from?: number; r?: number; style?: React.CSSProperties; children?: React.ReactNode}> = ({f, tone, until, from = 8, r = 40, style, children}) => {
  if (until - from < 14) return null;
  const o = a(f, from, 14, 0, 1, E.out) * (1 - a(f, until - 2, 9, 0, 1, E.out));
  if (o <= 0.01) return null;
  const sw = ((f + 20) % 96) / 96;
  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        borderRadius: r,
        boxSizing: 'border-box',
        border: `2.5px dashed ${tone.dark ? 'rgba(255,255,255,0.27)' : 'rgba(23,11,44,0.2)'}`,
        background: tone.dark ? 'rgba(255,255,255,0.035)' : 'rgba(255,255,255,0.26)',
        opacity: o,
        overflow: 'hidden',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: tone.dark ? 'rgba(255,255,255,0.3)' : 'rgba(23,11,44,0.24)',
        fontFamily: MONO,
        fontWeight: 600,
        ...style,
      }}
    >
      <div style={{position: 'absolute', top: '-20%', bottom: '-20%', width: '36%', left: `${-45 + sw * 190}%`, transform: 'skewX(-18deg)', background: `linear-gradient(90deg, transparent, rgba(255,255,255,${tone.dark ? 0.07 : 0.4}), transparent)`}} />
      <div style={{position: 'relative'}}>{children}</div>
    </div>
  );
};

/** slow idle float for cards during long holds (px) */
export const bob = (f: number, k = 0, amp = 4) => Math.sin(f / 36 + k * 1.9) * amp;

/* ---------- Word-by-word text ----------
   Markup per word:  *word  = accent gradient + serif italic (the special word)
                     ^word  = accent highlight box
                     ~word  = dimmed connector word
                     |      = line break
   Motion (one system for the whole video):
     normal words  – rise out of a mask while the blur clears, overlapping cascade
     *accent words – letter by letter, flying in from "near the camera" (big + blurred -> sharp),
                     then one light bar sweeps across the finished word
     ^box words    – the box wipes in and the word lands with a damped bounce
*/
const seedRnd = (n: number) => {
  const x = Math.sin(n * 91.7 + 13.3) * 43758.5453;
  return x - Math.floor(x);
};
const Accent: React.FC<{word: string; f: number; t0: number; size: number; tone: Tone}> = ({word, f, t0, size, tone}) => {
  const letters = Array.from(word);
  const n = letters.length;
  const st = Math.min(1.5, 9 / n);
  const sAt = t0 + n * st + 15;
  const sweeping = f >= sAt && f <= sAt + 22;
  const c = a(f, sAt, 22, -14, 114, E.inOut);
  const bw = tone.dark ? 9 : 8;
  const img = sweeping ? `linear-gradient(100deg, transparent ${c - bw}%, ${tone.glint} ${c}%, transparent ${c + bw}%), ${tone.accent}` : tone.accent;
  return (
    <span style={{display: 'inline-block', whiteSpace: 'nowrap', marginRight: '0.26em', paddingRight: '0.06em', fontFamily: SERIF, fontStyle: 'italic', fontWeight: 400, fontSize: size * 1.12, letterSpacing: '-0.01em'}}>
      {letters.map((ch, j) => {
        const d = Math.max(0, (j + (seedRnd(j * 7.3 + n) - 0.5) * 1.7) * st);
        const p = a(f, t0 + d, 16, 0, 1, E.heavy);
        const o = a(f, t0 + d, 6, 0, 1, E.lin);
        const b = a(f, t0 + d, 11, size * 0.17, 0, E.out);
        return (
          <span
            key={j}
            style={{
              display: 'inline-block',
              whiteSpace: 'pre',
              padding: '0 0.12em 0.12em 0.04em',
              margin: '0 -0.12em -0.12em -0.04em',
              backgroundImage: img,
              backgroundSize: `${n * 100}% 100%`,
              backgroundPosition: `${n > 1 ? (j / (n - 1)) * 100 : 0}% 0`,
              backgroundRepeat: 'no-repeat',
              WebkitBackgroundClip: 'text',
              backgroundClip: 'text',
              color: 'transparent',
              opacity: o,
              transform: `translateY(${(1 - p) * 0.3}em) scale(${1 + (1 - p) * 0.75}) rotate(${(1 - p) * (j % 2 ? 7 : -7)}deg)`,
              filter: b > 0.3 ? `blur(${b}px)` : undefined,
            }}
          >
            {ch}
          </span>
        );
      })}
    </span>
  );
};

export const Words: React.FC<{
  text: string;
  f: number;
  at?: number;
  stagger?: number;
  times?: number[];
  size: number;
  weight?: number;
  tone: Tone;
  color?: string;
  align?: 'left' | 'center' | 'right';
  lh?: number;
  track?: number;
  style?: React.CSSProperties;
}> = ({text, f, at = 0, stagger = 3, times, size, weight = 700, tone, color, align = 'center', lh = 1.08, track = -0.03, style}) => {
  const toks = text.split(/\s+/).filter(Boolean);
  let wi = 0;
  return (
    <div
      style={{
        fontFamily: SANS,
        fontSize: size,
        fontWeight: weight,
        color: color ?? tone.ink,
        textAlign: align,
        lineHeight: lh,
        letterSpacing: `${track}em`,
        filter: `drop-shadow(0 ${size * 0.04}px ${size * 0.1}px rgba(${tone.sh},${tone.dark ? 0.35 : 0.14}))`,
        ...style,
      }}
    >
      {toks.map((tk, k) => {
        if (tk === '|') return <br key={k} />;
        const idx = wi++;
        const t0 = times ? times[Math.min(idx, times.length - 1)] : at + idx * stagger;
        const kind = tk[0] === '*' ? 'acc' : tk[0] === '^' ? 'box' : tk[0] === '~' ? 'dim' : 'n';
        const w = kind === 'n' ? tk : tk.slice(1);
        const word = w.replace(/_/g, ' ');
        if (kind === 'acc') return <Accent key={k} word={word} f={f} t0={t0} size={size} tone={tone} />;
        const p = a(f, t0, 15, 0, 1, E.rise);
        const o = a(f, t0, 5, 0, 1, E.lin);
        const b = a(f, t0, 10, size * 0.1, 0, E.out);
        if (kind === 'box') {
          const bx = a(f, t0 + 1, 10, 0, 1, E.out);
          const u = (f - t0) / 20;
          const sc = u <= 0 ? 0.82 : 1 - Math.exp(-6 * u) * Math.cos(10 * u) * 0.18;
          return (
            <span key={k} style={{display: 'inline-block', position: 'relative', padding: '0 0.22em', marginRight: '0.3em', whiteSpace: 'pre', color: tone.accentInk, opacity: o, transform: `scale(${sc})`}}>
              <span
                style={{
                  position: 'absolute',
                  inset: '0.06em 0 0.02em 0',
                  borderRadius: size * 0.2,
                  backgroundImage: tone.accent,
                  transform: `scaleX(${bx})`,
                  transformOrigin: 'left center',
                  boxShadow: `0 ${size * 0.08}px ${size * 0.28}px -${size * 0.08}px rgba(${tone.sh},0.35)`,
                }}
              />
              <span style={{position: 'relative', display: 'inline-block', transform: `translateY(${(1 - p) * 0.35}em)`}}>{word}</span>
            </span>
          );
        }
        return (
          <span key={k} style={{display: 'inline-block', clipPath: 'inset(-0.4em -0.3em -0.2em -0.3em)', marginRight: '0.26em', whiteSpace: 'pre'}}>
            <span
              style={{
                display: 'inline-block',
                opacity: o,
                transform: `translateY(${(1 - p) * 1.25}em) rotate(${(1 - p) * 5}deg)`,
                transformOrigin: '0% 100%',
                filter: b > 0.3 ? `blur(${b}px)` : undefined,
                color: kind === 'dim' ? tone.sub : undefined,
                fontWeight: kind === 'dim' ? Math.min(weight, 500) : weight,
              }}
            >
              {word}
            </span>
          </span>
        );
      })}
    </div>
  );
};

/* ---------- Rotating light that runs around the border of the active card ---------- */
export const GlowBorder: React.FC<{f: number; tone: Tone; r: number; o: number; w?: number; speed?: number}> = ({f, tone, r, o, w = 3.5, speed = 4.2}) =>
  o <= 0.01 ? null : (
    <div
      style={{
        position: 'absolute',
        inset: -w,
        borderRadius: r + w,
        padding: w,
        background: `conic-gradient(from ${f * speed}deg, transparent 0deg, transparent 190deg, ${tone.accentSolid} 285deg, #ffffff 335deg, transparent 360deg)`,
        WebkitMask: 'linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0)',
        WebkitMaskComposite: 'xor',
        maskComposite: 'exclude',
        opacity: o,
        pointerEvents: 'none',
        boxSizing: 'border-box',
      }}
    />
  );

/* ---------- One ring that pulses outward when something lands ---------- */
export const Pulse: React.FC<{f: number; at: number; color: string; size: number; dur?: number; grow?: number; w?: number}> = ({f, at, color, size, dur = 26, grow = 1.9, w = 3}) => {
  if (f < at || f > at + dur) return null;
  const p = a(f, at, dur, 0, 1, E.out);
  return <div style={{position: 'absolute', left: '50%', top: '50%', width: size, height: size, marginLeft: -size / 2, marginTop: -size / 2, borderRadius: '50%', border: `${w}px solid ${color}`, transform: `scale(${1 + (grow - 1) * p})`, opacity: (1 - p) * 0.8, pointerEvents: 'none'}} />;
};

/* ---------- Small pill ---------- */
export const Chip: React.FC<{tone: Tone; children: React.ReactNode; size?: number; solid?: boolean; mono?: boolean; style?: React.CSSProperties}> = ({
  tone,
  children,
  size = 24,
  solid,
  mono,
  style,
}) => (
  <div
    style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: size * 0.45,
      padding: `${size * 0.42}px ${size * 0.85}px`,
      borderRadius: 999,
      fontFamily: mono ? MONO : SANS,
      fontSize: size,
      fontWeight: 600,
      letterSpacing: mono ? '0.02em' : '0.01em',
      color: solid ? tone.accentInk : tone.ink,
      background: solid ? tone.accent : tone.chipFill,
      border: solid ? 'none' : `1.5px solid ${tone.cardBorder}`,
      boxShadow: solid
        ? `0 8px 20px -6px rgba(${tone.sh},0.35), inset 0 1px 0 rgba(255,255,255,0.35)`
        : tone.dark
          ? 'inset 0 1px 0 rgba(255,255,255,0.3), 0 8px 20px -8px rgba(0,0,0,0.5)'
          : `inset 0 1px 0 #fff, 0 2px 4px rgba(${tone.sh},0.06), 0 8px 20px -6px rgba(${tone.sh},0.18)`,
      whiteSpace: 'nowrap',
      ...style,
    }}
  >
    {children}
  </div>
);

/* ---------- Image or gradient placeholder box ---------- */
// placeholder boxes: one hue family each (violet / indigo / mauve), so they read as calm slots
const PH = [
  ['#B9A2FF', '#7C5CE0', '#5B3DC4'],
  ['#C9B8F5', '#8E6FD9', '#6A4BBF'],
  ['#AFC4FF', '#6B7FE6', '#4E5FC2'],
  ['#D6B3E8', '#9A6BC9', '#724AA6'],
  ['#BDB2F0', '#7F72DB', '#5E52B8'],
];
export const Asset: React.FC<{
  id: string;
  f: number;
  r?: number;
  style?: React.CSSProperties;
  fit?: 'cover' | 'contain';
  tag?: boolean;
  pos?: string;
}> = ({id, f, r = 28, style, fit = 'cover', tag = true, pos = 'center'}) => {
  const as = ASSETS[id];
  const n = Object.keys(ASSETS).indexOf(id);
  if (as?.file) {
    return (
      <div style={{position: 'relative', borderRadius: r, overflow: 'hidden', boxShadow: '0 6px 16px -6px rgba(20,8,40,0.28)', ...style, ...(as.bg ? {background: as.bg} : {})}}>
        <Img src={staticFile(as.file)} style={{width: '100%', height: '100%', objectFit: as.fit ?? fit, objectPosition: pos, display: 'block'}} />
      </div>
    );
  }
  const c = PH[(n + PH.length) % PH.length];
  const ang = 125 + Math.sin(f / 50 + n) * 35;
  const sx = 50 + Math.sin(f / 37 + n * 1.7) * 30;
  const sy = 40 + Math.cos(f / 43 + n) * 25;
  return (
    <div
      style={{
        position: 'relative',
        borderRadius: r,
        overflow: 'hidden',
        boxShadow: '0 6px 16px -6px rgba(20,8,40,0.28)',
        background: `linear-gradient(${ang}deg, ${c[0]} 0%, ${c[1]} 60%, ${c[2]} 100%)`,
        ...style,
      }}
    >
      <div style={{position: 'absolute', inset: 0, background: `radial-gradient(60% 60% at ${sx}% ${sy}%, rgba(255,255,255,0.22) 0%, transparent 70%)`}} />
      <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(180deg, rgba(255,255,255,0.18) 0%, transparent 35%, rgba(20,0,60,0.28) 100%)'}} />
      {tag && as ? (
        <div style={{position: 'absolute', left: 14, bottom: 11, fontFamily: MONO, fontSize: 15, fontWeight: 500, color: 'rgba(255,255,255,0.78)', letterSpacing: '0.04em'}}>
          {id} · {as.label}
        </div>
      ) : null}
    </div>
  );
};

/* ---------- Icons (stroke, rounded caps) ---------- */
const P: Record<string, string> = {
  check: 'M5 12.5l4.5 4.5L19 7.5',
  x: 'M6 6l12 12M18 6L6 18',
  lock: 'M7 11V8a5 5 0 0110 0v3M5.5 11h13v9h-13z',
  shield: 'M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6l8-3z',
  phone: 'M8 2.5h8a1.5 1.5 0 011.5 1.5v16a1.5 1.5 0 01-1.5 1.5H8A1.5 1.5 0 016.5 20V4A1.5 1.5 0 018 2.5zM11 18.5h2',
  pc: 'M3 4.5h18v11H3zM9 20h6M12 15.5V20',
  pad: 'M7 8h10a4 4 0 014 4l-.7 4.2a2.2 2.2 0 01-3.9 1L14.5 15h-5l-1.9 2.2a2.2 2.2 0 01-3.9-1L3 12a4 4 0 014-4zM7.5 11v3M6 12.5h3M15.5 11.8h.01M17.5 13.3h.01',
  bug: 'M9 8a3 3 0 016 0M7 10h10v5a5 5 0 01-10 0v-5zM7 12H3.5M20.5 12H17M7 16l-3 2M17 16l3 2M8 9L5.5 6.5M16 9l2.5-2.5M12 10v10',
  spark: 'M12 3l1.9 5.6L19.5 10.5l-5.6 1.9L12 18l-1.9-5.6L4.5 10.5l5.6-1.9L12 3z',
  play: 'M8 5.5v13l11-6.5-11-6.5z',
  book: 'M4 5a2 2 0 012-2h13v16H6a2 2 0 00-2 2V5zM4 19a2 2 0 012-2h13M9 7h6',
  user: 'M12 12a4 4 0 100-8 4 4 0 000 8zM4.5 20.5a7.5 7.5 0 0115 0',
  film: 'M4 4h16v16H4zM8 4v16M16 4v16M4 8h4M4 12h4M4 16h4M16 8h4M16 12h4M16 16h4',
  rocket: 'M5 19c0-2 1-3.5 2.5-4M9.5 14.5l-2-2c1.5-5 5-8.5 11-9 -.5 6-4 9.500-9 11zM14.500 9.5h.01M10 19l1.500-3M5 14l3-1.500',
  clock: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 7v5l3 2',
  heart: 'M12 20s-7.500-4.600-7.500-10A4.500 4.500 0 0112 7.200 4.500 4.500 0 0119.500 10c0 5.400-7.500 10-7.500 10z',
  msg: 'M4 5h16v11H9l-5 4V5z',
  bolt: 'M13 2L4.500 13.500H11L10 22l8.500-11.500H12L13 2z',
  code: 'M8.500 7L3.500 12l5 5M15.500 7l5 5-5 5M13.500 4.500l-3 15',
  cube: 'M12 2.500l8 4.500v10l-8 4.500-8-4.500v-10l8-4.500zM4 7l8 4.500 8-4.500M12 11.500V21.500',
  eye: 'M2.500 12s3.500-6.500 9.500-6.500 9.500 6.500 9.500 6.500-3.500 6.500-9.500 6.500S2.500 12 2.500 12zM12 14.500a2.500 2.500 0 100-5 2.500 2.500 0 000 5z',
  cash: 'M3 6.500h18v11H3zM12 14.500a2.500 2.500 0 100-5 2.500 2.500 0 000 5zM6 9.500v.01M18 14.500v.01',
  git: 'M6 3.500v11M6 20.500a2.500 2.500 0 100-5 2.500 2.500 0 000 5zM18 8.500a2.500 2.500 0 100-5 2.500 2.500 0 000 5zM18 8.500c0 5-6 3-9 7',
  bell: 'M6 16.500V11a6 6 0 0112 0v5.500l1.500 2h-15l1.500-2zM10 20.500a2 2 0 004 0',
  warn: 'M12 3.500l9.500 16.500h-19L12 3.500zM12 10v4.500M12 17.300v.01',
  layers: 'M12 3l9 5-9 5-9-5 9-5zM3 12.500l9 5 9-5M3 17l9 5 9-5',
  arrow: 'M5 12h14M13 6l6 6-6 6',
  wand: 'M5 19L16 8M14.500 6.500l3 3M18.500 3v3M17 4.500h3M7 4v2M6 5h2M19.500 12.500v2M18.500 13.500h2',
};
export const Icon: React.FC<{n: string; size?: number; color?: string; w?: number; draw?: number; fill?: string}> = ({n, size = 28, color = 'currentColor', w = 1.9, draw, fill = 'none'}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill={fill} stroke={color} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" style={{display: 'block', flex: 'none'}}>
    <path d={P[n] ?? P.spark} pathLength={1} strokeDasharray={draw !== undefined ? 1 : undefined} strokeDashoffset={draw !== undefined ? 1 - draw : undefined} />
  </svg>
);

/** The real Claude app icon (from the creator's phone) */
export const ClaudeMark: React.FC<{size: number; style?: React.CSSProperties}> = ({size, style}) => (
  <Img src={staticFile('img/claude.png')} style={{width: size, height: size, borderRadius: size * 0.24, display: 'block', flex: 'none', boxShadow: '0 8px 20px -8px rgba(90,30,10,0.45)', ...style}} />
);

/** Icon inside a glossy accent circle */
export const IconDot: React.FC<{n: string; tone: Tone; size?: number; solid?: boolean; color?: string}> = ({n, tone, size = 84, solid = true, color}) =>
  n === 'claude' ? (
    <ClaudeMark size={size} />
  ) : (
  <div
    style={{
      width: size,
      height: size,
      borderRadius: size * 0.32,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      background: solid ? (color ?? tone.accent) : tone.chipFill,
      border: solid ? 'none' : `1.5px solid ${tone.cardBorder}`,
      boxShadow: solid ? '0 12px 26px -12px rgba(30,10,70,0.35), inset 0 1px 0 rgba(255,255,255,0.4)' : 'inset 0 1px 0 rgba(255,255,255,0.35)',
      color: solid ? tone.accentInk : tone.ink,
      flex: 'none',
    }}
  >
    <Icon n={n} size={size * 0.52} w={2.1} />
  </div>
  );

/* ---------- Scene shell: continuous zoom-through / push transitions ---------- */
export type Trans = 'zoom' | 'push' | 'rise' | 'drop' | 'cut' | 'iris';
export const EXIT = 12; // exit overlaps the next scene by 0.4 s
export const Shell: React.FC<{
  f: number;
  dur: number; // frames this scene owns; the exit plays over the EXIT frames after it
  enter?: Trans;
  exit?: Trans;
  cam?: number; // total camera push over the scene (0.04 = 4 %)
  children: React.ReactNode;
  first?: boolean;
  last?: boolean;
}> = ({f, dur, enter = 'zoom', exit = 'zoom', cam = 0.035, children, first, last}) => {
  const IN = 18;
  const pin = first || enter === 'cut' ? 1 : a(f, 0, IN, 0, 1, E.out);
  const pout = last || exit === 'cut' ? 0 : a(f, dur, EXIT, 0, 1, E.inOut);
  if (exit === 'cut' && f >= dur) return null;
  let tx = 0,
    ty = 0,
    sc = 1 + cam * (f / Math.max(dur, 1));
  let blur = 0;
  if (enter === 'zoom') {
    sc *= 0.9 + 0.1 * pin;
    blur += (1 - pin) * 12;
  } else if (enter === 'push') {
    tx += (1 - pin) * 260;
    blur += (1 - pin) * 10;
  } else if (enter === 'rise') {
    ty += (1 - pin) * 150;
    blur += (1 - pin) * 10;
  } else if (enter === 'drop') {
    ty -= (1 - pin) * 150;
    blur += (1 - pin) * 10;
  } else if (enter === 'iris') {
    sc *= 1.06 - 0.06 * pin;
  }
  if (exit === 'zoom') {
    sc *= 1 + pout * 0.12;
    blur += pout * 14;
  } else if (exit === 'push') {
    tx -= pout * 260;
    blur += pout * 10;
  } else if (exit === 'rise') {
    ty -= pout * 150;
    blur += pout * 10;
  } else if (exit === 'drop') {
    ty += pout * 150;
    blur += pout * 10;
  } else if (exit === 'iris') {
    sc *= 1 + pout * 0.05;
  }
  const op = Math.min(a(f, 0, first || enter === 'cut' ? 0.01 : 9, 0, 1, E.out), 1 - a(f, dur + 1, EXIT - 2, 0, 1, E.lin));
  const clip = enter === 'iris' ? `circle(${a(f, 0, 20, 0, 75, E.inOut)}% at 50% 50%)` : undefined;
  return (
    <AbsoluteFill
      style={{
        opacity: last ? Math.min(a(f, 0, 9, 0, 1), 1) : op,
        transform: `translate(${tx}px, ${ty}px) scale(${sc})`,
        filter: blur > 0.4 ? `blur(${blur}px)` : undefined,
        clipPath: clip,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

export const Center: React.FC<{children: React.ReactNode; style?: React.CSSProperties; gap?: number}> = ({children, style, gap = 0}) => (
  <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', flexDirection: 'column', gap, ...style}}>{children}</AbsoluteFill>
);

/** rolling counter text */
export const count = (f: number, at: number, dur: number, from: number, to: number) => Math.round(a(f, at, dur, from, to, E.out));
