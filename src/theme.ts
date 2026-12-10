import "@fontsource/poppins/300.css";
import "@fontsource/poppins/400.css";
import "@fontsource/poppins/500.css";
import "@fontsource/poppins/600.css";
import "@fontsource/poppins/700.css";
import "@fontsource/poppins/800.css";
import "@fontsource/instrument-serif/400.css";
import "@fontsource/instrument-serif/400-italic.css";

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

export const FONT = {
  sans: "Poppins, sans-serif",
  serif: "'Instrument Serif', serif",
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
