import {continueRender, delayRender, staticFile} from 'remotion';

// Sora (official OFL files, bundled in public/fonts). No fallback font is allowed:
// if any weight fails to load, rendering fails instead of silently substituting.
const WEIGHTS: [string, string][] = [
  ['300', 'fonts/Sora-Light.ttf'],
  ['600', 'fonts/Sora-SemiBold.ttf'],
  ['700', 'fonts/Sora-Bold.ttf'],
];

let started = false;
export const loadSora = () => {
  if (started || typeof document === 'undefined') return;
  started = true;
  const handle = delayRender('Loading Sora');
  Promise.all(
    WEIGHTS.map(([weight, file]) => {
      const face = new FontFace('Sora', `url(${staticFile(file)}) format('truetype')`, {weight, style: 'normal'});
      return face.load().then((f) => {
        (document.fonts as any).add(f);
        return f;
      });
    }),
  )
    .then(() => document.fonts.ready)
    .then(() => {
      for (const [weight] of WEIGHTS) {
        if (!document.fonts.check(`${weight} 64px Sora`)) {
          throw new Error(`Sora ${weight} not available - refusing to render with a fallback font`);
        }
      }
      continueRender(handle);
    })
    .catch((e) => {
      throw e;
    });
};
