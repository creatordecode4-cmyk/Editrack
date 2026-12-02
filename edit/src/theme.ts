// Brand sheet for this edit (from the creator's background brief).
// 60% lavender/white canvas, 30% white glass cards, 10% one violet accent.
export const W = 1080;
export const H = 1920;
export const FPS = 30;

export const C = {
  bgTop: '#E3DAFF',
  bgMid: '#EFEAFF',
  bgBottom: '#FFFFFF',
  navy: '#171A45',
  navySoft: 'rgba(23,26,69,0.62)',
  navyFaint: 'rgba(23,26,69,0.34)',
  navyHair: 'rgba(23,26,69,0.10)',
  violet: '#6A3DF0',
  violetDeep: '#4F27C9',
  violetSoft: '#B9A4FF',
  violetMist: '#E7DEFF',
  white: '#FFFFFF',
  glass: 'rgba(255,255,255,0.62)',
  glassStrong: 'rgba(255,255,255,0.82)',
  glassBorder: 'rgba(255,255,255,0.95)',
};

export const FONT = '"Plus Jakarta Sans Variable", "Inter", system-ui, sans-serif';

// One radius system: very round.
export const R = {card: 56, sub: 34, chip: 999, slot: 40};

// Violet-tinted shadows so cards float.
export const SHADOW = {
  card: '0 44px 90px -34px rgba(96,58,220,0.36), 0 14px 34px -14px rgba(96,58,220,0.16)',
  soft: '0 24px 50px -24px rgba(96,58,220,0.30), 0 6px 18px -8px rgba(96,58,220,0.12)',
  chip: '0 10px 24px -10px rgba(96,58,220,0.30)',
  accent: '0 22px 44px -16px rgba(106,61,240,0.55)',
};

// Rule-of-thirds anchors (vertical frame).
export const GRID = {
  x1: W / 3,
  x2: (2 * W) / 3,
  y1: H / 3,
  y2: (2 * H) / 3,
  // Instagram UI safe area
  safeTop: 230,
  safeBottom: 1560,
  side: 76,
  // centre of the hero stage and of the caption block
  stageY: 800,
  captionY: 1335,
};

// One animation logic: smooth and slow.
export const SPRING = {
  soft: {damping: 20, stiffness: 90, mass: 1},
  pop: {damping: 15, stiffness: 120, mass: 0.9},
  slow: {damping: 26, stiffness: 60, mass: 1.1},
};
