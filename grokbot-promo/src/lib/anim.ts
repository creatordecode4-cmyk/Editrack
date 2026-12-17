import { spring, SpringConfig } from 'remotion';

export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** Camera easing (camera-transitions skill): s(u) = 6u^5 - 15u^4 + 10u^3 */
export const smootherstep = (u: number) => {
  const x = clamp(u);
  return x * x * x * (x * (x * 6 - 15) + 10);
};
export const easeOutCubic = (u: number) => 1 - Math.pow(1 - clamp(u), 3);
export const easeInCubic = (u: number) => Math.pow(clamp(u), 3);
export const easeInOutCubic = (u: number) => {
  const x = clamp(u);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};
/** cubic-bezier(0.16,1,0.3,1) approximation (expo out) used for masked rises / slide-ins */
export const easeOutExpo = (u: number) => (clamp(u) >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp(u)));

/** Progress 0..1 of `frame` through [start, start+dur]. */
export const prog = (frame: number, start: number, dur: number) => clamp((frame - start) / dur);

/** Spring starting at `start` (UI motion). */
export const springAt = (frame: number, start: number, fps: number, config: Partial<SpringConfig>, durationInFrames?: number) =>
  spring({ frame: frame - start, fps, config, durationInFrames });

/** Deterministic pseudo-random in [0,1) */
export const rand = (seed: number) => {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
};

/** Piecewise interpolation over keyframes with an easing per segment. */
export type Key = { f: number; v: number };
export const keys = (frame: number, ks: Key[], ease: (u: number) => number = smootherstep) => {
  if (frame <= ks[0].f) return ks[0].v;
  for (let i = 0; i < ks.length - 1; i++) {
    const a = ks[i];
    const b = ks[i + 1];
    if (frame <= b.f) return lerp(a.v, b.v, ease((frame - a.f) / (b.f - a.f)));
  }
  return ks[ks.length - 1].v;
};

/** 2D point path with eased segments (cursor paths). */
export type PKey = { f: number; x: number; y: number };
export const pathAt = (frame: number, ks: PKey[], ease: (u: number) => number = easeInOutCubic) => ({
  x: keys(frame, ks.map((k) => ({ f: k.f, v: k.x })), ease),
  y: keys(frame, ks.map((k) => ({ f: k.f, v: k.y })), ease),
});

/** Never fully static: 1-2% slow push plus a tiny handheld drift. */
export const drift = (frame: number, dur: number, amount = 0.02) => ({
  scale: 1 + amount * smootherstep(frame / Math.max(1, dur)),
  rx: Math.sin(frame / 46) * 0.6,
  ry: Math.cos(frame / 58) * 0.8,
});
