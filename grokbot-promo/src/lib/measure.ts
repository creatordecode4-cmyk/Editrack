// Text width measuring with the real (loaded) fonts. Only call after <FontGate> has opened.
const cache = new Map<string, number>();
let ctx: CanvasRenderingContext2D | null = null;

export const measure = (text: string, family: string, size: number, weight = 600, italic = false, letterSpacingEm = 0) => {
  const key = `${text}|${family}|${size}|${weight}|${italic}|${letterSpacingEm}`;
  const hit = cache.get(key);
  if (hit !== undefined) return hit;
  if (!ctx) ctx = document.createElement('canvas').getContext('2d');
  ctx!.font = `${italic ? 'italic ' : ''}${weight} ${size}px "${family}"`;
  const w = ctx!.measureText(text).width + letterSpacingEm * size * text.length;
  cache.set(key, w);
  return w;
};
