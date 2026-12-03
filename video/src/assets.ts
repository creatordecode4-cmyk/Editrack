/** Every image slot in the edit. `file` = path inside /public. No file => an animated gradient box is shown. */
export type AssetDef = {label: string; file?: string};
export const ASSETS: Record<string, AssetDef> = {
  gta6: {label: 'GTA VI cover', file: 'img/gta6.jpg'},
  ps5: {label: 'PS5', file: 'img/ps5.jpg'},
  playstore: {label: 'Play Store', file: 'img/playstore.jpg'},
  A01: {label: 'your gameplay recording'},
  A02: {label: 'open-world city on a phone'},
  A03: {label: 'gaming PC setup'},
  A04: {label: 'story chat screenshot'},
  A05: {label: 'first (bad) character result'},
  A06: {label: 'final hero character'},
  A07: {label: 'second character'},
  A08: {label: 'car concept'},
  A09: {label: 'clay version'},
  A10: {label: '3D model by Claude'},
  A11: {label: 'first broken build'},
  A12: {label: 'stickman blockout build'},
  A13: {label: 'curved / detailed build'},
  A15: {label: 'second 3D example'},
};
