import React from 'react';
import { AbsoluteFill, Composition } from 'remotion';
import storyboard from './storyboard.json';
import { Gallery, GalleryProps } from './dev/Gallery';

// Placeholder until gate 6 (scenes S1-S12 as <Sequence>s driven by storyboard.json).
const Placeholder: React.FC = () => <AbsoluteFill style={{ background: '#050507' }} />;

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="GrokBotPromo"
      component={Placeholder}
      durationInFrames={storyboard.meta.durationInFrames}
      fps={storyboard.meta.fps}
      width={storyboard.meta.width}
      height={storyboard.meta.height}
    />
    <Composition
      id="Gallery"
      component={Gallery}
      durationInFrames={400}
      fps={60}
      width={1920}
      height={1080}
      defaultProps={{ sheet: 'cards', grid: false } as GalleryProps}
    />
  </>
);
