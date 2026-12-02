import React from 'react';

// Theme "Orchid editorial" — rebuilt from the creator's reference video:
// talking head as the canvas, large light-weight sans + serif-italic type on top of it,
// deep purple / magenta full-screen inserts, light lavender UI inserts.
export const W = 1080;
export const H = 1920;
export const FPS = 30;

export const C = {
  ink: '#07040E',
  plum: '#1B0B33',
  violet: '#7C3AED',
  purple: '#7A22C9',
  orchid: '#B44CFF',
  magenta: '#D946EF',
  lilac: '#E4CCFF',
  white: '#FFFFFF',
  paper: '#F4EEFF',
};

export type Theme = {
  dark: boolean;
  text: string; // display type
  body: string; // UI text
  soft: string;
  faint: string;
  hair: string;
  accent: string; // accent word colour
  panel: string;
  panelBorder: string;
};

export const DARK: Theme = {
  dark: true,
  text: '#FFFFFF',
  body: '#FFFFFF',
  soft: 'rgba(255,255,255,0.62)',
  faint: 'rgba(255,255,255,0.34)',
  hair: 'rgba(255,255,255,0.16)',
  accent: '#D9B3FF',
  panel: 'rgba(255,255,255,0.055)',
  panelBorder: 'rgba(255,255,255,0.14)',
};

export const LIGHT: Theme = {
  dark: false,
  text: '#7A22C9',
  body: '#1B0B33',
  soft: 'rgba(27,11,51,0.60)',
  faint: 'rgba(27,11,51,0.34)',
  hair: 'rgba(122,34,201,0.16)',
  accent: '#B44CFF',
  panel: 'rgba(255,255,255,0.92)',
  panelBorder: 'rgba(122,34,201,0.16)',
};

export const ThemeCtx = React.createContext<Theme>(DARK);
export const useT = () => React.useContext(ThemeCtx);

// Two fonts only: a light geometric sans for almost everything, a serif italic for the special words.
export const SANS = '"Outfit Variable", "Inter", system-ui, sans-serif';
export const SERIF = '"Instrument Serif", "Times New Roman", serif';
export const FONT = SANS;

export type SpeakerMode = 'hero' | 'top' | 'off';

/** Graphic zone for each speaker layout (y = centre, h = usable height). Safe for Instagram UI. */
export const STAGE: Record<SpeakerMode, {y: number; h: number}> = {
  off: {y: 790, h: 1040},
  top: {y: 1062, h: 520},
  hero: {y: 800, h: 0},
};

export const GRID = {captionY: 1408, margin: 72};

// One animation logic: smooth and slow.
export const SPRING = {
  soft: {damping: 20, stiffness: 90, mass: 1},
  pop: {damping: 15, stiffness: 120, mass: 0.9},
  slow: {damping: 26, stiffness: 60, mass: 1.1},
};
