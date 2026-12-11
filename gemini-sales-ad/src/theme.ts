// Brand tokens + master timeline for GeminiSalesAd30s (30 fps, 900 frames).
export const FPS = 30;
export const W = 1920;
export const H = 1080;
export const SAFE = 120; // safe margin on every side

// 60% base, 30% frosted white glass, 10% Gemini gradient
export const C = {
  navy: '#0B0F1A',
  navy2: '#111729',
  white: '#FFFFFF',
  glassFill: 'rgba(255,255,255,0.075)',
  glassFillStrong: 'rgba(255,255,255,0.11)',
  glassEdge: 'rgba(255,255,255,0.22)',
  glassInner: 'rgba(255,255,255,0.32)',
  textDim: 'rgba(255,255,255,0.62)',
  red: '#EA4335',
  yellow: '#FBBC04',
  green: '#34A853',
  blue: '#4285F4',
  blueLight: '#AECBFA',
  blueSoft: '#8AB4F8',
};

export const GEMINI_GRADIENT = `linear-gradient(120deg, ${C.red} 0%, ${C.yellow} 30%, ${C.green} 58%, ${C.blue} 85%)`;

export const FONT = 'Sora';

// Springs (see EFFECTS.md). One family of bounce for the whole film.
export const SPRING_UI = {stiffness: 170, damping: 18, mass: 1}; // ~5% single soft overshoot
export const SPRING_TEXT = {stiffness: 140, damping: 16, mass: 1}; // gentler
export const SPRING_SNAP = {stiffness: 260, damping: 20, mass: 1}; // cursor + buttons
export const SPRING_CAM = {stiffness: 170, damping: 19, mass: 1}; // transitions: ~3.5% overshoot

// Master timeline (frames). Scene windows overlap where a transition runs.
export const T = {
  hook: {from: 0, to: 104},
  push: {from: 78, to: 104}, // PUSH INTO UI WINDOW
  problem: {from: 70, to: 256},
  starMatte: {from: 226, to: 252}, // STAR-MATTE REVEAL
  reveal: {from: 226, to: 410},
  flatten: {anticipate: 262, from: 268, frames: 24, land: 292},
  tiltOrbit: {from: 378, to: 408}, // TILT-ORBIT
  demo: {from: 378, to: 676},
  glowMorph: {from: 648, to: 674}, // GLOW PILL MORPH
  benefits: {from: 648, to: 800},
  carousel: {from: 766, to: 800}, // MOTION-BLUR CAROUSEL PAN
  cta: {from: 766, to: 900},
  hold: 855, // everything is static from here to frame 899 (1.5 s)
};
