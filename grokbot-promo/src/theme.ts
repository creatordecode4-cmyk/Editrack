// Grok Bot promo: brand sheet (60-30-10). Every colour, size, radius and easing lives here.

// ---------------------------------------------------------------------------
// ACCENT is a PLACEHOLDER. Swap it for the official Grok Bot accent colour
// (from assets/brand/colours.json) in this ONE line. All 3D renders follow it,
// because their glow is rendered as a white mask and tinted here at runtime.
export const ACCENT = '#00E5FF';
// ---------------------------------------------------------------------------

export const LOGO_SRC: string | null = null; // 'brand/logo.svg' once the official logo is supplied

export const colors = {
  // 60%: near-black canvas
  bg: '#050507',
  bgDeep: '#0B0D12',
  // 30%: glass cards
  glassFill: 'rgba(255,255,255,0.06)',
  glassFillStrong: 'rgba(255,255,255,0.09)',
  glassBorder: 'rgba(255,255,255,0.12)',
  glassHighlight: 'rgba(255,255,255,0.18)',
  // text
  text: '#FFFFFF',
  textDim: 'rgba(255,255,255,0.62)',
  textFaint: 'rgba(255,255,255,0.38)',
  caption: 'rgba(255,255,255,0.7)',
  // 10%: ACCENT (cursor, key words, active states, glow)
  accent: ACCENT,
};

export const fonts = {
  sans: 'Inter', // ~80% of all text
  mono: 'JetBrains Mono', // typed prompts and code
  serif: 'Instrument Serif', // italic, ONE special word per line only
};

export const type = {
  headline: 60, // ~5.5% of frame height
  headlineTracking: '-0.025em',
  caption: 30, // VO captions: smaller than headlines
  ui: 18,
  uiSmall: 14,
  label: 13,
};

export const radius = { window: 24, card: 16, pill: 999 };

export const shadow = {
  card: '0 24px 60px rgba(0,0,0,0.55), 0 2px 0 rgba(255,255,255,0.04) inset',
  soft: '0 12px 32px rgba(0,0,0,0.45)',
};

export const frame = { w: 1920, h: 1080, fps: 60 };
// Title-safe margins: nothing important closer than this to the edge.
export const safe = { x: 120, y: 80 };
// 3x3 grid: centre box and thirds (px)
export const grid = { colW: 640, rowH: 360, thirdsX: [640, 1280], thirdsY: [360, 720] };
// Lower-third caption baseline (centre of the bottom row, raised into title-safe)
export const captionY = 930;

// S3 card layout: must match blender/bubble.py TARGETS (px offsets from centre, y down here)
export const s3Cards = {
  w: 420,
  h: 280,
  pos: [
    { x: 960 - 480, y: 540 - 250 },
    { x: 960 + 480, y: 540 - 250 },
    { x: 960 - 480, y: 540 + 250 },
    { x: 960 + 480, y: 540 + 250 },
  ],
};

// Animation logic: spring for UI, smootherstep for camera, nothing linear.
export const springs = {
  ui: { damping: 14, stiffness: 170, mass: 0.7 }, // 85% -> 102% -> 100%
  hype: { damping: 12, stiffness: 260, mass: 0.6 }, // fast and rigid beats (S3, S4, S5, S9)
  calm: { damping: 22, stiffness: 90, mass: 1 }, // smooth and slow beats (S6, S7, S10, S12)
};

/** ACCENT (or any #RRGGBB) with alpha. */
export const withAlpha = (hex: string, a: number) => {
  const h = hex.replace('#', '');
  const n = parseInt(h.length === 3 ? h.split('').map((c) => c + c).join('') : h, 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
};

/** Mix ACCENT toward white (t=0 accent, t=1 white): used for "cooling" glow text. */
export const coolToWhite = (hex: string, t: number) => {
  const h = hex.replace('#', '');
  const n = parseInt(h, 16);
  const r = (n >> 16) & 255;
  const g = (n >> 8) & 255;
  const b = n & 255;
  const k = Math.max(0, Math.min(1, t));
  const m = (c: number) => Math.round(c + (255 - c) * k);
  return `rgb(${m(r)},${m(g)},${m(b)})`;
};
