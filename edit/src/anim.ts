import {Easing, interpolate, spring} from 'remotion';
import {FPS, SPRING} from './theme';

export const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
export const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
export const easeInOut = Easing.bezier(0.65, 0, 0.35, 1);

/** 0→1 soft spring starting at `at` (frames). */
export const pop = (frame: number, at = 0, cfg: keyof typeof SPRING = 'soft') =>
  spring({frame: frame - at, fps: FPS, config: SPRING[cfg]});

/** 0→1 eased ramp between two frames. */
export const ramp = (frame: number, from: number, to: number, ease = easeOut) =>
  interpolate(frame, [from, to], [0, 1], {...clamp, easing: ease});

/** Entrance (soft spring: scale + rise) and exit (small fade/scale) for a card. */
export const enterExit = (frame: number, dur: number, at = 0, outLen = 9) => {
  const p = pop(frame, at);
  const out = ramp(frame, dur - outLen, dur, Easing.in(Easing.cubic));
  return {
    opacity: Math.min(1, ramp(frame, at, at + 7)) * (1 - out),
    scale: (0.9 + 0.1 * p) * (1 - 0.04 * out),
    y: (1 - p) * 46 - out * 10,
    p,
    out,
  };
};

export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
