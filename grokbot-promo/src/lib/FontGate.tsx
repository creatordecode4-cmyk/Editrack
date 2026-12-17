import React, { useEffect, useState } from 'react';
import { continueRender, delayRender, staticFile } from 'remotion';

const faces: { family: string; file: string; weight: string; style?: string }[] = [
  { family: 'Inter', file: 'inter-latin-400-normal.woff2', weight: '400' },
  { family: 'Inter', file: 'inter-latin-500-normal.woff2', weight: '500' },
  { family: 'Inter', file: 'inter-latin-600-normal.woff2', weight: '600' },
  { family: 'Inter', file: 'inter-latin-700-normal.woff2', weight: '700' },
  { family: 'Inter', file: 'inter-latin-800-normal.woff2', weight: '800' },
  { family: 'JetBrains Mono', file: 'jetbrains-mono-latin-400-normal.woff2', weight: '400' },
  { family: 'JetBrains Mono', file: 'jetbrains-mono-latin-600-normal.woff2', weight: '600' },
  { family: 'Instrument Serif', file: 'instrument-serif-latin-400-italic.woff2', weight: '400', style: 'italic' },
];

let promise: Promise<void> | null = null;
const loadAll = () => {
  if (!promise) {
    promise = Promise.all(
      faces.map((f) =>
        new FontFace(f.family, `url(${staticFile(`fonts/${f.file}`)}) format('woff2')`, { weight: f.weight, style: f.style ?? 'normal' })
          .load()
          .then((ff) => {
            document.fonts.add(ff);
          }),
      ),
    ).then(() => undefined);
  }
  return promise;
};

/** Renders children only after every font is loaded, so text measuring is exact on frame 1. */
export const FontGate: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender('Loading fonts'));
  useEffect(() => {
    loadAll()
      .then(() => {
        setReady(true);
        continueRender(handle);
      })
      .catch((e) => {
        console.error(e);
        setReady(true);
        continueRender(handle);
      });
  }, [handle]);
  return ready ? <>{children}</> : null;
};
