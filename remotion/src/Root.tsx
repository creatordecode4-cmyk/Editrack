import React from 'react';
import {Composition, staticFile} from 'remotion';
import '@fontsource/playfair-display/400.css';
import '@fontsource/poppins/300.css';
import {AloeAd} from './AloeAd';
import {EndCard} from './components/EndCard';
import {FPS, H, TOTAL, W} from './theme';

const EndCardTest: React.FC<{local: number}> = ({local}) => (
  <EndCard local={local} jarSrc={staticFile('renders/stills/scene08_f0111.png')} />
);

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="AloeAd" component={AloeAd} durationInFrames={TOTAL} fps={FPS} width={W} height={H} />
    <Composition id="EndCardTest" component={EndCardTest} durationInFrames={1} fps={FPS} width={W} height={H}
      defaultProps={{local: 150}} />
  </>
);
