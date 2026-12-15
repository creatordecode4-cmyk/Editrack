export const FPS = 30;
export const W = 1920;
export const H = 1080;

export const C = {
  // rose / peach / cream world (sampled from the user's BG references)
  blue: '#B5615E', // deep rose (secondary)
  sky: '#E7B4A6', // light rose
  peach: '#FCD1BA',
  orange: '#E8875F', // warm terracotta-peach
  accent: '#D9452B', // vermilion: keywords only (10 %)
  accentGlow: '#FF9D7E',
  ink: '#2A1517', // deep cocoa text
  inkMuted: '#7A5550',
  cream: '#FFF6F0',
  navy: '#2B1013', // dark beat base
  red: '#B3261E',
  green: '#3E8E5E',
};

export const F = {
  sans: 'Sora, sans-serif',
  serif: '"Instrument Serif", serif',
  mono: '"JetBrains Mono", monospace',
};

export const R = {card: 28, sub: 18, pill: 999};

export const glass = (alpha = 0.62): React.CSSProperties => ({
  background: `linear-gradient(160deg, rgba(255,255,255,${alpha + 0.12}) 0%, rgba(255,255,255,${alpha}) 55%, rgba(255,236,226,${alpha - 0.05}) 100%)`,
  border: '1.5px solid rgba(255,255,255,0.85)',
  boxShadow: '0 30px 60px rgba(90,40,35,0.16), inset 0 1px 0 rgba(255,255,255,0.9)',
  borderRadius: R.card,
});

export const darkGlass = (alpha = 0.55): React.CSSProperties => ({
  background: `linear-gradient(160deg, rgba(60,22,26,${alpha + 0.15}), rgba(34,12,15,${alpha + 0.25}))`,
  border: '1.5px solid rgba(255,255,255,0.14)',
  boxShadow: '0 30px 70px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.12)',
  borderRadius: R.card,
});

// easing helpers
export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const smoother = (u: number) => {
  const x = clamp01(u);
  return x * x * x * (x * (x * 6 - 15) + 10);
};
export const easeOutCubic = (u: number) => 1 - Math.pow(1 - clamp01(u), 3);
export const easeInOutCubic = (u: number) => {
  const x = clamp01(u);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};
export const easeOutExpo = (u: number) => {
  const x = clamp01(u);
  return x === 1 ? 1 : 1 - Math.pow(2, -10 * x);
};
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
