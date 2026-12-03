import React, {useEffect, useState} from 'react';
import {Composition, continueRender, delayRender} from 'remotion';
import '@fontsource/instrument-serif/400-italic.css';
import '@fontsource/instrument-serif/400.css';
import '@fontsource/jetbrains-mono/500.css';
import '@fontsource/jetbrains-mono/600.css';
import '@fontsource/jetbrains-mono/700.css';
import '@fontsource/caveat/700.css';
import {Main, TOTAL} from './Main';
import {FPS, H, W} from './theme';

const FontGate: React.FC = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all([
      document.fonts.load('italic 400 40px "Instrument Serif"'),
      document.fonts.load('500 20px "JetBrains Mono"'),
      document.fonts.load('600 20px "JetBrains Mono"'),
      document.fonts.load('700 20px "JetBrains Mono"'),
      document.fonts.load('700 40px "Caveat"'),
    ])
      .catch(() => undefined)
      .then(() => continueRender(h));
  }, [h]);
  return <Main />;
};

export const Root: React.FC = () => <Composition id="Main" component={FontGate} width={W} height={H} fps={FPS} durationInFrames={TOTAL} />;
