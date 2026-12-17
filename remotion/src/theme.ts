// Brand sheet. Palette is ONLY 3 colours, used 60-30-10, plus black for voids.
export const C = {
  green: '#0B2A1C', // 60 %
  lime: '#B6FF3B', // 30 %
  gold: '#D4A24C', // 10 %
  void: '#050806',
  ice: '#BFE9F5', // scene 5 tint only
  // bright look (client reference): sage tints of the deep green carry the 60 %
  sage: '#94BA80',
  sageLight: '#C8E0B4',
  sageDark: '#4F7146',
};
// Placeholder only. Replace with the client's real, original brand name.
export const BRAND_NAME = 'BRAND NAME';
export const PRODUCT_LINE = 'Aloe Vera Gel Cream';
export const W = 1920;
export const H = 1080;
export const FPS = 30;
export const TOTAL = 1800;
// safe zones (16:9): keep top 15 % and bottom 20 % clean of product/text
export const SAFE_TOP = Math.round(H * 0.15);
export const SAFE_BOTTOM = Math.round(H * 0.8);
