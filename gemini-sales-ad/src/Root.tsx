import React from 'react';
import {Composition} from 'remotion';
import {GeminiSalesAd} from './GeminiSalesAd';
import {FPS, H, W} from './theme';

export const RemotionRoot: React.FC = () => (
  <Composition id="GeminiSalesAd30s" component={GeminiSalesAd} durationInFrames={900} fps={FPS} width={W} height={H} />
);
