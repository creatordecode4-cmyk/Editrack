import React from 'react';
import {Composition, AbsoluteFill} from 'remotion';

// Placeholder until storyboard is approved. Real scenes are built in step 6.
const Placeholder: React.FC = () => (
  <AbsoluteFill style={{background: '#050507', color: '#fff', justifyContent: 'center', alignItems: 'center', fontFamily: 'Inter', fontSize: 64}}>
    setup check
  </AbsoluteFill>
);

export const RemotionRoot: React.FC = () => (
  <Composition id="GrokBotPromo" component={Placeholder} durationInFrames={3600} fps={60} width={1920} height={1080} />
);
