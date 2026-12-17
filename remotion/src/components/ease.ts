export const clamp = (x: number, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const s = (u: number) => {
  const x = clamp(u);
  return x * x * x * (x * (x * 6 - 15) + 10); // smootherstep, ease-in-out
};
export const easeIn = (u: number) => clamp(u) ** 2.2;
export const easeOut = (u: number) => 1 - (1 - clamp(u)) ** 2.2;
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const env = (u: number) => Math.sin(Math.PI * clamp(u)); // 0 -> 1 -> 0
