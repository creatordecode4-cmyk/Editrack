import React from 'react';
import {Composition} from 'remotion';
import {Main, TOTAL} from './Main';
import {loadFonts} from './fonts';

loadFonts();

export const RemotionRoot: React.FC = () => (
  <Composition id="Main" component={Main} durationInFrames={TOTAL} fps={30} width={1920} height={1080} />
);
