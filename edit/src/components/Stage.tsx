import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {enterExit} from '../anim';
import {FONT, GRID, W} from '../theme';

/**
 * Hero stage: centres its children in the centre box of the frame, pops them in with a soft
 * spring, lets them breathe with a slow drift, and removes them with a small fade/scale.
 */
export const Stage: React.FC<{dur: number; children: React.ReactNode; y?: number; width?: number; drift?: number; outLen?: number}> = ({dur, children, y = GRID.stageY, width = 900, drift = 1, outLen = 9}) => {
  const f = useCurrentFrame();
  const a = enterExit(f, dur, 0, outLen);
  const breathe = 1 + (f / Math.max(dur, 1)) * 0.022 * drift;
  const floatY = Math.sin(f / 46) * 5 * drift;
  return (
    <AbsoluteFill style={{fontFamily: FONT}}>
      <div
        style={{
          position: 'absolute',
          left: (W - width) / 2,
          width,
          top: y,
          transform: `translateY(-50%) translateY(${a.y + floatY}px) scale(${a.scale * breathe})`,
          opacity: a.opacity,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >
        {children}
      </div>
    </AbsoluteFill>
  );
};
