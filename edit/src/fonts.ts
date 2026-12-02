import '@fontsource-variable/plus-jakarta-sans/wght.css';
import {continueRender, delayRender} from 'remotion';

let started = false;
export const ensureFonts = () => {
  if (started || typeof document === 'undefined') return;
  started = true;
  const handle = delayRender('fonts');
  Promise.all([400, 500, 600, 700, 800].map((w) => document.fonts.load(`${w} 40px "Plus Jakarta Sans Variable"`)))
    .then(() => document.fonts.ready)
    .then(() => continueRender(handle))
    .catch(() => continueRender(handle));
};
