import {Tone} from '../theme';
export type SP<P = any> = {f: number; dur: number; tone: Tone; T: (x: number) => number; p: P};
/** evenly spread word reveal times between two frames */
export const spread = (text: string, f0: number, f1: number, minS = 2, maxS = 7) => {
  const n = text.split(/\s+/).filter((w) => w && w !== '|').length;
  const st = Math.max(minS, Math.min(maxS, (f1 - f0) / Math.max(n, 1)));
  return Array.from({length: n}, (_, k) => f0 + k * st);
};
