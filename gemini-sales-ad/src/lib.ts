import {Easing, interpolate, spring} from 'remotion';
import {FPS} from './theme';

export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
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
export const prog = (f: number, a: number, b: number) => clamp((f - a) / (b - a));

/** Spring that starts at frame `start`. Returns 0 before start. */
export const sp = (f: number, start: number, config: {stiffness: number; damping: number; mass?: number}) =>
  f < start ? 0 : spring({frame: f - start, fps: FPS, config: {mass: 1, ...config}});

export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** Ease-in exit (no bounce). 1 = fully present, 0 = gone. */
export const exitIn = (f: number, a: number, b: number) => 1 - easeInCubic(prog(f, a, b));

export const mix = (c1: [number, number, number], c2: [number, number, number], t: number) => {
  const k = clamp(t);
  return `rgb(${Math.round(lerp(c1[0], c2[0], k))},${Math.round(lerp(c1[1], c2[1], k))},${Math.round(lerp(c1[2], c2[2], k))})`;
};

/** Keyframe helper with cubic in-out between keys. */
export const keys = (f: number, frames: number[], values: number[]) =>
  interpolate(f, frames, values, {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.cubic),
  });
