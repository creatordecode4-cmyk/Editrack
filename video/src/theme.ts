import {Easing, interpolate} from 'remotion';

export const FPS = 30;
export const W = 1920;
export const H = 1080;

export const E = {
  out: Easing.bezier(0.16, 1, 0.3, 1),
  quint: Easing.bezier(0.22, 1, 0.36, 1),
  inOut: Easing.bezier(0.65, 0, 0.35, 1),
  back: Easing.bezier(0.34, 1.45, 0.64, 1),
  rise: Easing.bezier(0.18, 0.9, 0.22, 1), // text rising out of its mask
  heavy: Easing.bezier(0.2, 1.1, 0.3, 1), // big cards: long, soft landing, tiny overshoot
  in: Easing.bezier(0.6, 0, 0.9, 0.5),
  lin: Easing.linear,
};

/** clamp-interpolate helper: value goes from -> to between start and start+dur */
export const a = (
  f: number,
  start: number,
  dur: number,
  from = 0,
  to = 1,
  ease: (n: number) => number = E.out,
) =>
  interpolate(f, [start, start + Math.max(dur, 0.001)], [from, to], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: ease,
  });

export const SANS = '"Inter Display", "Inter", system-ui, sans-serif';
export const SERIF = '"Instrument Serif", "Playfair Display", Georgia, serif';
export const MONO = '"JetBrains Mono", ui-monospace, monospace';
export const HAND = '"Caveat", cursive';

export type BgName = 'dark' | 'purple' | 'blue' | 'pink' | 'sky';

export type Tone = {
  name: BgName;
  dark: boolean;
  ink: string;
  sub: string;
  faint: string;
  accent: string; // gradient for key words
  accentSolid: string;
  accentInk: string; // text colour on top of accent fill
  cardFill: string;
  cardBorder: string;
  cardShadow: string;
  chipFill: string;
};

const light = (name: BgName, accentSolid: string, accent: string): Tone => ({
  name,
  dark: false,
  ink: '#170B2C',
  sub: 'rgba(23,11,44,0.7)',
  faint: 'rgba(23,11,44,0.16)',
  accent,
  accentSolid,
  accentInk: '#FFFFFF',
  cardFill: 'linear-gradient(150deg, rgba(255,255,255,0.34) 0%, rgba(255,255,255,0.12) 100%)',
  cardBorder: 'rgba(255,255,255,0.7)',
  cardShadow:
    '0 30px 60px -28px rgba(50,20,110,0.22), inset 0 1px 0 rgba(255,255,255,0.9), inset 0 -1px 0 rgba(255,255,255,0.25)',
  chipFill: 'rgba(255,255,255,0.4)',
});

export const TONES: Record<BgName, Tone> = {
  dark: {
    name: 'dark',
    dark: true,
    ink: '#FFFFFF',
    sub: 'rgba(255,255,255,0.64)',
    faint: 'rgba(255,255,255,0.14)',
    accent: 'linear-gradient(180deg, #B9A2FF 0%, #A38BF7 100%)',
    accentSolid: '#A38BF7',
    accentInk: '#140729',
    cardFill: 'linear-gradient(150deg, rgba(255,255,255,0.10) 0%, rgba(255,255,255,0.03) 100%)',
    cardBorder: 'rgba(255,255,255,0.22)',
    cardShadow:
      '0 30px 60px -24px rgba(0,0,0,0.5), inset 0 1px 0 rgba(255,255,255,0.28)',
    chipFill: 'rgba(255,255,255,0.10)',
  },
  // light meshes are mid-tone, so the key-word gradients are deep enough to stay readable on them
  purple: light('purple', '#6A2BD9', 'linear-gradient(180deg, #7433E0 0%, #6226D0 100%)'),
  blue: light('blue', '#3F3BD6', 'linear-gradient(180deg, #4B45E0 0%, #3B36CC 100%)'),
  pink: light('pink', '#A3289A', 'linear-gradient(180deg, #B1319F 0%, #942B8E 100%)'),
  sky: light('sky', '#2F4FD0', 'linear-gradient(180deg, #3B5CDB 0%, #2D4BC4 100%)'),
};
