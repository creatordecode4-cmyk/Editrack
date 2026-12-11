import React from 'react';
import {C, FONT, SPRING_SNAP} from '../theme';
import {clamp, easeInCubic, easeOutCubic, prog, sp} from '../lib';

// The "Gemini thread": one glowing four-colour line of light that runs through the ad.
// Hook: sparks converge into the sparkle. Demo: a running gradient border on the prompt.
// Benefits: app icons orbit the sparkle. CTA: a light ring orbits the logo.

const COLS = [C.red, C.yellow, C.green, C.blue];

// deterministic pseudo-random
const rnd = (i: number, k: number) => {
  const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453;
  return x - Math.floor(x);
};

/** Sparks spiral in from all around and meet at (cx, cy) at frame `meet`, then a small outward pop. */
export const ConvergeSparks: React.FC<{f: number; cx: number; cy: number; start: number; meet: number; n?: number}> = ({f, cx, cy, start, meet, n = 56}) => {
  if (f > meet + 26) return null;
  const parts: React.ReactNode[] = [];
  for (let i = 0; i < n; i++) {
    const a0 = rnd(i, 1) * Math.PI * 2;
    const r0 = 520 + rnd(i, 2) * 520;
    const delay = rnd(i, 3) * 8;
    const col = COLS[i % 4];
    const size = 3 + rnd(i, 4) * 5;
    const t0 = start + delay;
    if (f < meet) {
      const u = clamp((f - t0) / (meet - t0));
      if (u <= 0) continue;
      const e = easeInCubic(u);
      const spin = 1.6 * (1 - e); // spiral: angle unwinds as it falls in
      const r = r0 * (1 - e);
      const x = cx + Math.cos(a0 + spin) * r;
      const y = cy + Math.sin(a0 + spin) * r * 0.82;
      // streak along the motion direction
      const len = 6 + 46 * e;
      const ang = Math.atan2(cy - y, cx - x) * (180 / Math.PI);
      parts.push(
        <div
          key={i}
          style={{
            position: 'absolute',
            left: x - len,
            top: y - size / 2,
            width: len,
            height: size,
            borderRadius: size,
            background: `linear-gradient(90deg, ${col}00, ${col})`,
            boxShadow: `0 0 ${size * 3}px ${col}`,
            transformOrigin: `${len}px ${size / 2}px`,
            transform: `rotate(${ang}deg)`,
            opacity: clamp(u * 3) * 0.95,
          }}
        />,
      );
    } else if (i % 3 === 0) {
      // outward pop: a few sparks fly off and fade (the "spark" of the idea)
      const u = clamp((f - meet) / 24);
      const e = easeOutCubic(u);
      const r = 40 + e * (220 + rnd(i, 5) * 260);
      const x = cx + Math.cos(a0) * r;
      const y = cy + Math.sin(a0) * r * 0.82;
      parts.push(
        <div
          key={i}
          style={{
            position: 'absolute',
            left: x - size / 2,
            top: y - size / 2,
            width: size,
            height: size,
            borderRadius: size,
            background: col,
            boxShadow: `0 0 ${size * 4}px ${col}`,
            opacity: 1 - u,
          }}
        />,
      );
    }
  }
  // flash at the meeting point
  const fl = f >= meet - 2 ? clamp(1 - (f - meet + 2) / 14) : 0;
  return (
    <>
      {parts}
      {fl > 0 ? (
        <div
          style={{
            position: 'absolute',
            left: cx - 160,
            top: cy - 160,
            width: 320,
            height: 320,
            borderRadius: '50%',
            background: 'radial-gradient(closest-side, rgba(255,255,255,0.95), rgba(174,203,250,0.5) 35%, rgba(66,133,244,0) 100%)',
            opacity: fl,
            transform: `scale(${0.6 + 0.6 * (1 - fl)})`,
          }}
        />
      ) : null}
    </>
  );
};

/** Running four-colour gradient border with bloom (sits behind an opaque element of the same shape). */
export const GeminiBorder: React.FC<{f: number; w: number; h: number; radius: number; opacity: number; width?: number}> = ({f, w, h, radius, opacity, width = 3}) => {
  if (opacity <= 0.001) return null;
  const ang = f * 6;
  const grad = `conic-gradient(from ${ang}deg, ${C.blue}, ${C.green}, ${C.yellow}, ${C.red}, ${C.blue})`;
  return (
    <>
      <div
        style={{
          position: 'absolute',
          left: -width - 10,
          top: -width - 10,
          width: w + 2 * width + 20,
          height: h + 2 * width + 20,
          borderRadius: radius + width + 10,
          background: grad,
          filter: 'blur(22px)',
          opacity: opacity * 0.55,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: -width,
          top: -width,
          width: w + 2 * width,
          height: h + 2 * width,
          borderRadius: radius + width,
          background: grad,
          opacity,
        }}
      />
    </>
  );
};

// ---- generic app glyphs (original line icons, not product logos)
const Glyph: React.FC<{k: number; size: number}> = ({k, size}) => {
  const p = {fill: 'none', stroke: '#fff', strokeWidth: 1.8, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
  return (
    <svg width={size} height={size} viewBox="0 0 24 24">
      {k === 0 && (
        <>
          <rect x="3" y="5.5" width="18" height="13" rx="2.5" {...p} />
          <path d="M3.8 7l8.2 6 8.2-6" {...p} />
        </>
      )}
      {k === 1 && <path d="M7 3h7l4 4v14H7zM14 3v4h4M9.5 12h6M9.5 15h6M9.5 18h4" {...p} />}
      {k === 2 && (
        <>
          <rect x="4" y="4" width="16" height="16" rx="2" {...p} />
          <path d="M4 10h16M4 15h16M10 4v16" {...p} />
        </>
      )}
      {k === 3 && (
        <>
          <rect x="4" y="5.5" width="16" height="14.5" rx="2" {...p} />
          <path d="M4 10h16M8.5 3.5v4M15.5 3.5v4" {...p} />
        </>
      )}
      {k === 4 && (
        <>
          <rect x="3" y="5" width="18" height="12" rx="2" {...p} />
          <path d="M12 17v3.5M8.5 20.5h7" {...p} />
        </>
      )}
      {k === 5 && <path d="M4 5h16v11H9l-5 4z" {...p} />}
    </svg>
  );
};

const APP_COLS = [C.red, C.blue, C.green, C.yellow, '#A142F4', C.blue];

/** Glass app chips orbiting a centre on a tilted ellipse (rendered behind the pills, seen through the glass). */
export const OrbitApps: React.FC<{f: number; cx: number; cy: number; rx: number; ry: number; start: number}> = ({f, cx, cy, rx, ry, start}) => {
  const items = Array.from({length: 6}).map((_, i) => {
    const st = start + i * 3;
    const s = sp(f, st, SPRING_SNAP);
    const th = (i / 6) * Math.PI * 2 + (f - start) * 0.022 - 0.6;
    const depth = (Math.sin(th) + 1) / 2; // 0 back .. 1 front
    const x = cx + Math.cos(th) * rx;
    const y = cy + Math.sin(th) * ry - 30 * Math.cos(th) * 0.4;
    const scale = (0.62 + 0.45 * depth) * s;
    return {i, x, y, scale, depth, op: clamp((f - st) / 6) * (0.45 + 0.55 * depth)};
  });
  items.sort((a, b) => a.depth - b.depth);
  return (
    <>
      {items.map(({i, x, y, scale, op, depth}) => (
        <div
          key={i}
          style={{
            position: 'absolute',
            left: x - 48,
            top: y - 48,
            width: 96,
            height: 96,
            borderRadius: 26,
            background: `linear-gradient(145deg, ${APP_COLS[i]}cc, ${APP_COLS[i]}55)`,
            border: '1px solid rgba(255,255,255,0.45)',
            boxShadow: `inset 1px 2px 1px rgba(255,255,255,0.6), 0 ${10 + 14 * depth}px ${24 + 16 * depth}px rgba(0,0,0,0.45), 0 0 30px ${APP_COLS[i]}66`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            transform: `scale(${scale})`,
            opacity: op,
            filter: depth < 0.35 ? `blur(${(0.35 - depth) * 8}px)` : undefined,
          }}
        >
          <Glyph k={i} size={50} />
        </div>
      ))}
    </>
  );
};

/** Light ring orbiting the logo: back half drawn behind the logo, front half in front. */
export const OrbitRing: React.FC<{f: number; cx: number; cy: number; rx: number; ry: number; tilt: number; start: number; part: 'back' | 'front'}> = ({
  f,
  cx,
  cy,
  rx,
  ry,
  tilt,
  start,
  part,
}) => {
  const draw = easeOutCubic(prog(f, start, start + 28));
  if (draw <= 0) return null;
  const id = `ring-${part}`;
  // half ellipse path: back = upper half (sweeps behind), front = lower half
  const d = part === 'back' ? `M ${cx - rx} ${cy} A ${rx} ${ry} 0 0 1 ${cx + rx} ${cy}` : `M ${cx + rx} ${cy} A ${rx} ${ry} 0 0 1 ${cx - rx} ${cy}`;
  const halfLen = Math.PI * Math.sqrt((rx * rx + ry * ry) / 2); // approx half perimeter
  const comet = ((f - start) * 14) % (halfLen * 2);
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', transform: `rotate(${tilt}deg)`, transformOrigin: `${cx}px ${cy}px`}}>
      <defs>
        <linearGradient id={id} x1={cx - rx} y1={cy} x2={cx + rx} y2={cy} gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor={C.blue} />
          <stop offset="0.35" stopColor={C.green} />
          <stop offset="0.65" stopColor={C.yellow} />
          <stop offset="1" stopColor={C.red} />
        </linearGradient>
        <filter id={`${id}-glow`} x="-20%" y="-50%" width="140%" height="200%">
          <feGaussianBlur stdDeviation="6" />
        </filter>
      </defs>
      <path d={d} fill="none" stroke={`url(#${id})`} strokeWidth={8} opacity={part === 'back' ? 0.35 : 0.6} filter={`url(#${id}-glow)`} strokeDasharray={halfLen} strokeDashoffset={halfLen * (1 - draw)} />
      <path d={d} fill="none" stroke={`url(#${id})`} strokeWidth={part === 'back' ? 2 : 3} opacity={part === 'back' ? 0.55 : 0.95} strokeLinecap="round" strokeDasharray={halfLen} strokeDashoffset={halfLen * (1 - draw)} />
      {/* travelling white comet head */}
      <path
        d={d}
        fill="none"
        stroke="#fff"
        strokeWidth={part === 'back' ? 2.5 : 4}
        strokeLinecap="round"
        strokeDasharray={`60 ${halfLen * 2}`}
        strokeDashoffset={-(part === 'back' ? comet : comet - halfLen)}
        opacity={draw * (part === 'back' ? 0.5 : 0.9)}
        filter={`url(#${id}-glow)`}
      />
    </svg>
  );
};

/** Red notification badge with a rolling count (Problem scene tension). */
export const Badge: React.FC<{f: number; start: number; from: number; to: number}> = ({f, start, from, to}) => {
  if (f < start) return null;
  const s = sp(f, start, SPRING_SNAP);
  const u = easeOutCubic(prog(f, start + 4, start + 70));
  const v = Math.round(from + (to - from) * u);
  const label = v >= 99 ? '99+' : String(v);
  const tick = Math.floor(from + (to - from) * u) !== Math.floor(from + (to - from) * easeOutCubic(prog(f - 1, start + 4, start + 70)));
  return (
    <div
      style={{
        minWidth: 58,
        height: 58,
        padding: '0 14px',
        borderRadius: 29,
        background: C.red,
        border: '2px solid rgba(255,255,255,0.85)',
        boxShadow: '0 6px 16px rgba(0,0,0,0.45), 0 0 18px rgba(234,67,53,0.6)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        fontFamily: FONT,
        fontWeight: 600,
        fontSize: 28,
        color: '#fff',
        fontVariantNumeric: 'tabular-nums',
        transform: `scale(${s * (tick ? 1.08 : 1)})`,
      }}
    >
      {label}
    </div>
  );
};
