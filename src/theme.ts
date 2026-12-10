import "@fontsource/sora/200.css";
import "@fontsource/sora/300.css";
import "@fontsource/sora/400.css";
import "@fontsource/sora/500.css";
import "@fontsource/sora/600.css";
import "@fontsource/sora/700.css";
import "@fontsource/sora/800.css";

export const FPS = 30;
export const WIDTH = 1920;
export const HEIGHT = 1080;

// Palette taken from the user's backgrounds (rose swirl, salmon, orange glow).
// 60% warm cream/peach canvas, 30% glass + deep rose ink, 10% hot rose accent.
export const C = {
  ink: "#3a0f1a", // main text on light glass
  inkSoft: "rgba(58,15,26,0.62)",
  accent: "#d63c5e", // one accent: active word, key number, active tab
  accentGlow: "rgba(255,90,120,0.55)",
  cream: "#fff4ec",
  white: "#ffffff",
  shadow: "rgba(110,28,40,0.22)",
};

// Fonts from the user's references: Sora for everything, Cropar for hero display words.
// Cropar is a commercial font: drop its file at public/fonts/Cropar.otf (or .ttf) and it is
// picked up automatically; until then display words fall back to Sora.
export const FONT = {
  sans: "Sora, sans-serif",
  display: "Cropar, Sora, sans-serif",
};

// One radius system for every glass element.
export const R = {
  pill: 999,
  card: 44,
  tile: 30,
  chip: 22,
};

export const BRAND = {
  name: "Motion Series",
  tagline: "Design first. Motion next.",
};
