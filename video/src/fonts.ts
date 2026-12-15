import {continueRender, delayRender, staticFile} from 'remotion';

const FONTS: [string, string, string, string][] = [
  ['Sora', 'sora-latin-300-normal.woff2', '300', 'normal'],
  ['Sora', 'sora-latin-600-normal.woff2', '600', 'normal'],
  ['Sora', 'sora-latin-700-normal.woff2', '700', 'normal'],
  ['Instrument Serif', 'instrument-serif-latin-400-italic.woff2', '400', 'italic'],
  ['JetBrains Mono', 'jetbrains-mono-latin-500-normal.woff2', '500', 'normal'],
];

let loaded = false;
export const loadFonts = () => {
  if (loaded || typeof document === 'undefined') return;
  loaded = true;
  const h = delayRender('fonts');
  Promise.all(
    FONTS.map(([fam, file, weight, style]) => {
      const ff = new FontFace(fam, `url(${staticFile('fonts/' + file)}) format('woff2')`, {weight, style});
      return ff.load().then((x) => (document as any).fonts.add(x));
    })
  )
    .then(() => continueRender(h))
    .catch((e) => {
      console.error(e);
      continueRender(h);
    });
};
