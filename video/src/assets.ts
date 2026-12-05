/** Every image slot in the edit. `file` = path inside /public. No file => an animated gradient box is shown. */
export type AssetDef = {label: string; file?: string; fit?: 'cover' | 'contain'; bg?: string};
export const ASSETS: Record<string, AssetDef> = {
  gta6: {label: 'GTA VI cover', file: 'img/gta6.jpg'},
  ps5: {label: 'PS5', file: 'img/ps5.jpg'},
  playstore: {label: 'Play Store', file: 'img/playstore.jpg'},
  A01: {label: 'your gameplay recording'},
  A02: {label: 'open-world city on a phone'},
  A03: {label: 'gaming PC setup'},
  A04: {label: 'story chat screenshot'},
  A05: {label: 'first (bad) character result', file: 'img/a05.jpg'},
  A06: {label: 'final hero character', file: 'img/a06.jpg', fit: 'contain', bg: '#e7e7e7'},
  A07: {label: 'second character', file: 'img/a07.jpg', fit: 'contain', bg: '#e9e9e9'},
  A08: {label: 'car concept', file: 'img/a08.jpg', fit: 'contain', bg: '#000000'},
  A09: {label: 'clay version', file: 'img/a09_clay.png', fit: 'contain', bg: '#1d1d1d'},
  A10: {label: '3D model by Claude', file: 'img/a10.jpg', fit: 'contain', bg: '#f9f9f9'},
  A11: {label: 'first broken build', file: 'img/a11.jpg'},
  A12: {label: 'stickman blockout build'},
  A13: {label: 'curved / detailed build'},
  A15: {label: 'second 3D example', file: 'img/a15.jpg', fit: 'contain', bg: '#f8f8f8'},
  A16: {label: 'curved tower', file: 'img/a16.jpg', fit: 'contain', bg: '#010101'},
  A17: {label: 'hourglass tower', file: 'img/a17.jpg', fit: 'contain', bg: '#020202'},
};
