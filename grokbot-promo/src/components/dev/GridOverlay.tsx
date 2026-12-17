import React from 'react';
import { AbsoluteFill } from 'remotion';
import { safe } from '../../theme';

/** 3x3 composition check: thirds, the centre box and the title-safe margin. Preview only. */
export const GridOverlay: React.FC = () => (
  <AbsoluteFill style={{ pointerEvents: 'none' }}>
    <svg width={1920} height={1080}>
      {[640, 1280].map((x) => (
        <line key={`x${x}`} x1={x} y1={0} x2={x} y2={1080} stroke="rgba(255,60,60,0.55)" strokeWidth={1.5} />
      ))}
      {[360, 720].map((y) => (
        <line key={`y${y}`} x1={0} y1={y} x2={1920} y2={y} stroke="rgba(255,60,60,0.55)" strokeWidth={1.5} />
      ))}
      <rect x={640} y={360} width={640} height={360} fill="none" stroke="rgba(255,220,60,0.8)" strokeWidth={2} />
      <rect x={safe.x} y={safe.y} width={1920 - 2 * safe.x} height={1080 - 2 * safe.y} fill="none" stroke="rgba(60,200,255,0.5)" strokeDasharray="10 8" strokeWidth={1.5} />
    </svg>
  </AbsoluteFill>
);
