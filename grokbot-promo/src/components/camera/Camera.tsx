// camera-transitions skill, rebuilt in Remotion at 60 fps. Every command is a pure function of
// progress u (0..1) so scenes can drive it from storyboard.json frames.
import React, { useId } from 'react';
import { ACCENT, withAlpha } from '../../theme';
import { clamp, easeInOutCubic, easeOutCubic, lerp, smootherstep } from '../../lib/anim';

// ------------------------------------------------------------------ Camera wrapper
export type Shot = {
  x?: number; // px translate
  y?: number;
  z?: number;
  scale?: number;
  rotX?: number;
  rotY?: number;
  rotZ?: number;
  blur?: number; // isotropic px
  blurX?: number; // directional (motion streak) px
  blurY?: number;
  rgb?: number; // RGB split px
  opacity?: number;
  originX?: number; // focus point (frame px)
  originY?: number;
};

/** Directional blur + RGB split via an inline SVG filter (no backdrop-filter anywhere). */
const FxFilter: React.FC<{ id: string; bx: number; by: number; rgb: number }> = ({ id, bx, by, rgb }) => (
  <svg width={0} height={0} style={{ position: 'absolute' }}>
    <defs>
      <filter id={id} x="-10%" y="-10%" width="120%" height="120%" colorInterpolationFilters="sRGB">
        <feGaussianBlur in="SourceGraphic" stdDeviation={`${bx} ${by}`} result="b" />
        {rgb > 0.3 ? (
          <>
            <feColorMatrix in="b" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="r" />
            <feOffset in="r" dx={rgb} dy={0} result="ro" />
            <feColorMatrix in="b" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="g" />
            <feColorMatrix in="b" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="bl" />
            <feOffset in="bl" dx={-rgb} dy={0} result="bo" />
            <feBlend in="ro" in2="g" mode="screen" result="rg" />
            <feBlend in="rg" in2="bo" mode="screen" />
          </>
        ) : null}
      </filter>
    </defs>
  </svg>
);

export const Cam: React.FC<{ shot: Shot; perspective?: number; children: React.ReactNode; style?: React.CSSProperties }> = ({ shot, perspective = 1400, children, style }) => {
  const id = useId().replace(/:/g, '');
  const { x = 0, y = 0, z = 0, scale = 1, rotX = 0, rotY = 0, rotZ = 0, blur = 0, blurX = 0, blurY = 0, rgb = 0, opacity = 1, originX = 960, originY = 540 } = shot;
  const fx = blurX > 0.3 || blurY > 0.3 || rgb > 0.3;
  const filters = [fx ? `url(#fx${id})` : '', blur > 0.2 ? `blur(${blur}px)` : ''].filter(Boolean).join(' ');
  return (
    <div style={{ position: 'absolute', inset: 0, perspective, perspectiveOrigin: `${originX}px ${originY}px`, opacity, ...style }}>
      {fx && <FxFilter id={`fx${id}`} bx={blurX} by={blurY} rgb={rgb} />}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          transformOrigin: `${originX}px ${originY}px`,
          transform: `translate3d(${x}px, ${y}px, ${z}px) rotateX(${rotX}deg) rotateY(${rotY}deg) rotateZ(${rotZ}deg) scale(${scale})`,
          filter: filters || undefined,
          transformStyle: 'preserve-3d',
        }}
      >
        {children}
      </div>
    </div>
  );
};

// ------------------------------------------------------------------ commands (pure maths)
/** /cam-fly-through (40 f): outgoing scales 2.4x with blur up to 18 px and fades; incoming arrives
 *  from translateZ -900, translateY 140, rotateX 32. */
export const flyThrough = (u: number) => {
  const s = smootherstep(u);
  return {
    out: { scale: 1 + 1.4 * s * s, blur: 18 * s, opacity: 1 - clamp((u - 0.35) / 0.5) } as Shot,
    in: { z: -900 * (1 - s), y: 140 * (1 - s), rotX: 32 * (1 - s), opacity: clamp(u / 0.4), blur: 8 * (1 - s) } as Shot,
  };
};

/** /cam-whip-pan (18 f): 8 frames out to the left, cut, 8 frames in from the right.
 *  Shift 150 px * t^2, zoom up to 1.2x, horizontal blur up to 150 px, RGB split 6 px. */
export const whipPan = (u: number) => {
  if (u < 0.5) {
    const k = clamp(u / 0.5);
    return { side: 'out' as const, shot: { x: -150 * k * k * 6, scale: 1 + 0.2 * k * k, blurX: 150 * k * k, rgb: 6 * k } as Shot };
  }
  const k = 1 - clamp((u - 0.5) / 0.5);
  return { side: 'in' as const, shot: { x: 150 * k * k * 6, scale: 1 + 0.2 * k * k, blurX: 150 * k * k, rgb: 6 * k } as Shot };
};

/** /cam-whip-spin (24 f): roll 0 -> 90 with s(u); cut at u = 0.5; incoming rolls in from -90.
 *  Blur = min(40, 60 sin(pi u)) in the travel direction. */
export const whipSpin = (u: number) => {
  const r = 90 * smootherstep(u);
  const b = Math.min(40, 60 * Math.sin(Math.PI * clamp(u)));
  return u < 0.5
    ? { side: 'out' as const, shot: { rotZ: r, blurX: b, scale: 1 + 0.15 * Math.sin(Math.PI * u) } as Shot }
    : { side: 'in' as const, shot: { rotZ: r - 90, blurX: b, scale: 1 + 0.15 * Math.sin(Math.PI * u) } as Shot };
};

/** /cam-tilt-orbit (48 f), per panel i: rotateX -22 -> 0, rotateY 18 -> 0, z = i*40 -> 0, staggered. */
export const tiltOrbit = (u: number, i: number) => {
  const ui = clamp((u - i * 0.06) / 0.7);
  const s = smootherstep(ui);
  return { rotX: lerp(-22, 0, s), rotY: lerp(18, 0, s), z: (i * 40 + 120) * (1 - s), s };
};

/** /cam-push-window (72 f): push to 1.35x (first 60 %), then pull back with a 6 deg tilt. */
export const pushWindow = (u: number, peak = 1.35) => {
  if (u < 0.6) return { scale: 1 + (peak - 1) * easeInOutCubic(u / 0.6), rotX: 0 };
  const v = smootherstep((u - 0.6) / 0.4);
  return { scale: peak - (peak - 1) * v, rotX: 6 * v };
};

/** /cam-pullback-open (100 f): open at 3.1x, ease to 1.0x with s(u), rotateX 14 -> 0,
 *  blur 9 -> 0 over the first 60 %. reverse=true plays it the other way (wide -> close). */
export const pullbackOpen = (u: number, reverse = false, from = 3.1) => {
  const uu = reverse ? 1 - u : u;
  const s = smootherstep(uu);
  return { scale: lerp(from, 1, s), rotX: lerp(14, 0, s), blur: 9 * (1 - clamp(uu / 0.6)) };
};

/** /cam-punch-cut (2 + 7 f). f = frames relative to the cut (negative = before). */
export const punchCut = (f: number): Shot & { flash: number } => {
  if (f < -2 || f >= 7) return { flash: 0 };
  if (f < 0) {
    const s = f === -2 ? 1.02 : 1.05;
    return { scale: s, blur: (s - 1) * 60, flash: 0 };
  }
  const k = f / 7;
  return {
    scale: 1.08 - 0.08 * easeOutCubic(k),
    blur: f < 4 ? 6 * (1 - f / 4) : 0,
    rgb: 9 * (1 - k),
    flash: f < 2 ? 0.55 * (1 - f / 2) : 0,
  };
};

// ------------------------------------------------------------------ overlays
/** /cam-light-leak (30-40 f): screen-blended warm (or accent) blob sweeping across, sin(pi u) envelope. */
export const LightLeak: React.FC<{ u: number; color?: string; color2?: string; dir?: 1 | -1; max?: number }> = ({
  u,
  color = '#FF8C46',
  color2 = '#FF7896',
  dir = 1,
  max = 0.75,
}) => {
  if (u <= 0 || u >= 1) return null;
  const a = Math.sin(Math.PI * u) * max;
  const x = dir > 0 ? lerp(-500, 1900, u) : lerp(1900, -500, u);
  return (
    <div style={{ position: 'absolute', inset: 0, mixBlendMode: 'screen', pointerEvents: 'none', opacity: a }}>
      <div style={{ position: 'absolute', left: x - 700, top: -300, width: 1400, height: 1500, background: `radial-gradient(closest-side, ${color} 0%, ${withAlpha(color, 0.35)} 45%, rgba(0,0,0,0) 100%)`, filter: 'blur(40px)' }} />
      <div style={{ position: 'absolute', left: x - 200, top: 200, width: 900, height: 700, background: `radial-gradient(closest-side, ${color2} 0%, rgba(0,0,0,0) 100%)`, filter: 'blur(60px)', opacity: 0.8 }} />
    </div>
  );
};

/** Screen-blend flash (punch-cut frames 0-1, tap flash). */
export const Flash: React.FC<{ a: number; color?: string }> = ({ a, color = '#FFFFFF' }) =>
  a > 0.01 ? <div style={{ position: 'absolute', inset: 0, background: color, opacity: a, mixBlendMode: 'screen', pointerEvents: 'none' }} /> : null;

/** 4-point star polygon (camera-transitions formula), radius R, centre cx, cy. */
const starPath = (cx: number, cy: number, R: number, n = 160) => {
  const pts: string[] = [];
  for (let i = 0; i < n; i++) {
    const t = (i / n) * Math.PI * 2;
    const r = R / Math.pow(Math.pow(Math.abs(Math.cos(t)), 0.5) + Math.pow(Math.abs(Math.sin(t)), 0.5), 2);
    pts.push(`${(cx + r * Math.cos(t)).toFixed(1)},${(cy + r * Math.sin(t)).toFixed(1)}`);
  }
  return `M ${pts.join(' L ')} Z`;
};

/** /cam-star-reveal (54 f): the incoming scene shows through a growing star matte with an ACCENT edge glow.
 *  R = half the diagonal * 1.3 (* 4 because the star's arms are thin). */
export const StarReveal: React.FC<{ u: number; cx?: number; cy?: number; children: React.ReactNode }> = ({ u, cx = 960, cy = 540, children }) => {
  if (u <= 0) return null;
  const Rmax = Math.hypot(960, 540) * 1.3 * 4;
  const R = Rmax * smootherstep(u);
  const d = starPath(cx, cy, Math.max(1, R));
  return (
    <>
      <div style={{ position: 'absolute', inset: 0, clipPath: u >= 1 ? undefined : `path('${d}')` }}>{children}</div>
      {u < 1 && (
        <svg width={1920} height={1080} style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
          <path d={d} fill="none" stroke={ACCENT} strokeWidth={10} style={{ filter: 'blur(10px)' }} opacity={0.9 * (1 - smootherstep(u))} />
          <path d={d} fill="none" stroke="#FFFFFF" strokeWidth={2} opacity={0.7 * (1 - smootherstep(u))} />
        </svg>
      )}
    </>
  );
};

/** /cam-glow-morph (36 f): a pill grows from w0 to w1 (easeOutCubic) with one light sweep in 0.4 s. */
export const GlowMorph: React.FC<{ u: number; x: number; y: number; w0?: number; w1: number; h0: number; h1: number; r?: number }> = ({ u, x, y, w0 = 140, w1, h0, h1, r }) => {
  if (u <= 0 || u >= 1.2) return null;
  const e = easeOutCubic(u);
  const w = lerp(w0, w1, e);
  const h = lerp(h0, h1, e);
  const sweep = clamp(u / 0.67);
  return (
    <div
      style={{
        position: 'absolute',
        left: x - w / 2,
        top: y - h / 2,
        width: w,
        height: h,
        borderRadius: r ?? h / 2,
        background: withAlpha(ACCENT, 0.85 * (1 - clamp((u - 0.6) / 0.4))),
        boxShadow: `0 0 ${60 + 80 * e}px ${withAlpha(ACCENT, 0.7)}`,
        overflow: 'hidden',
      }}
    >
      <div style={{ position: 'absolute', top: 0, bottom: 0, left: lerp(-0.3, 1.3, sweep) * w - w * 0.2, width: w * 0.4, background: 'linear-gradient(90deg, transparent, rgba(255,255,255,0.9), transparent)', opacity: 0.6 }} />
    </div>
  );
};
