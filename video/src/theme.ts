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
  sub: 'rgba(23,11,44,0.74)',
  faint: 'rgba(23,11,44,0.18)',
  accent,
  accentSolid,
  accentInk: '#FFFFFF',
  cardFill: 'linear-gradient(140deg, rgba(255,255,255,0.86) 0%, rgba(255,255,255,0.46) 100%)',
  cardBorder: 'rgba(255,255,255,0.95)',
  cardShadow:
    '0 40px 80px -20px rgba(60,20,120,0.28), 0 8px 24px rgba(60,20,120,0.10), inset 0 1.5px 0 rgba(255,255,255,1), inset 0 -1px 0 rgba(120,80,200,0.10)',
  chipFill: 'rgba(255,255,255,0.7)',
});

export const TONES: Record<BgName, Tone> = {
  dark: {
    name: 'dark',
    dark: true,
    ink: '#FFFFFF',
    sub: 'rgba(255,255,255,0.64)',
    faint: 'rgba(255,255,255,0.14)',
    accent: 'linear-gradient(92deg, #FF5FA8 0%, #FF8A5B 55%, #FFC14D 100%)',
    accentSolid: '#FF6BA0',
    accentInk: '#1A0530',
    cardFill: 'linear-gradient(140deg, rgba(255,255,255,0.17) 0%, rgba(255,255,255,0.05) 60%, rgba(190,140,255,0.09) 100%)',
    cardBorder: 'rgba(255,255,255,0.24)',
    cardShadow:
      '0 40px 90px -20px rgba(0,0,0,0.65), 0 10px 30px rgba(0,0,0,0.35), inset 0 1.5px 0 rgba(255,255,255,0.42), inset 0 -1px 0 rgba(255,255,255,0.08), inset 0 0 40px rgba(170,110,255,0.10)',
    chipFill: 'rgba(255,255,255,0.10)',
  },
  // light meshes are mid-tone, so the key-word gradients are deep enough to stay readable on them
  purple: light('purple', '#6A14E0', 'linear-gradient(92deg, #4A0FD0 0%, #8A12C4 55%, #C2127E 100%)'),
  blue: light('blue', '#3526D8', 'linear-gradient(92deg, #2A16C8 0%, #6410D2 55%, #A8109C 100%)'),
  pink: light('pink', '#B81E9E', 'linear-gradient(92deg, #7A12C6 0%, #BE1694 55%, #DE2E52 100%)'),
  sky: light('sky', '#2B4BE6', 'linear-gradient(92deg, #1B43D8 0%, #5A24E2 55%, #A01CCB 100%)'),
};
