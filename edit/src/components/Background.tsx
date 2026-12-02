import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {H, W} from '../theme';

const Blob: React.FC<{x: number; y: number; w: number; h?: number; color: string; o: number}> = ({x, y, w, h, color, o}) => (
  <div style={{position: 'absolute', left: x - w / 2, top: y - (h ?? w) / 2, width: w, height: h ?? w, borderRadius: '50%', background: `radial-gradient(closest-side, ${color} 0%, rgba(0,0,0,0) 100%)`, opacity: o}} />
);

// fine static grain so the dark gradients do not band after compression
const GRAIN = `url("data:image/svg+xml;utf8,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.55 0"/></filter><rect width="240" height="240" filter="url(#n)"/></svg>')}")`;

/**
 * Canvas. light = 0: near-black with deep purple and magenta light pooling from the bottom
 * (the reference's dark inserts). light = 1: lavender-to-white with a magenta glow (its UI inserts).
 */
export const Background: React.FC<{light?: number; glowY?: number}> = ({light = 0, glowY = 900}) => {
  const f = useCurrentFrame();
  const t = f / 30;
  return (
    <AbsoluteFill style={{backgroundColor: '#07040E'}}>
      {light < 1 ? (
        <AbsoluteFill style={{background: 'linear-gradient(180deg, #06030C 0%, #0B0518 34%, #170A2E 70%, #2A0D4A 100%)'}}>
          <Blob x={W * 0.2 + Math.sin(t * 0.16) * 70} y={H * 0.93 + Math.cos(t * 0.12) * 40} w={1500} h={1000} color="rgba(190,60,255,0.62)" o={0.75} />
          <Blob x={W * 0.95 + Math.cos(t * 0.13) * 60} y={H * 0.74 + Math.sin(t * 0.1) * 60} w={1200} h={1100} color="rgba(96,52,235,0.6)" o={0.6} />
          <Blob x={W * 0.5 + Math.sin(t * 0.2) * 40} y={glowY} w={1300} h={1000} color="rgba(124,58,237,0.42)" o={0.5} />
          <Blob x={W * 0.08} y={H * 0.06} w={900} color="rgba(217,70,239,0.28)" o={0.5} />
          <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(180deg, rgba(4,2,9,0.55) 0%, rgba(4,2,9,0) 26%)'}} />
        </AbsoluteFill>
      ) : null}
      {light > 0 ? (
        <AbsoluteFill style={{opacity: light, background: 'linear-gradient(180deg, #E9DEFF 0%, #F3ECFF 30%, #FAF7FF 64%, #FFFFFF 100%)'}}>
          <Blob x={W * 0.86 + Math.sin(t * 0.15) * 50} y={H * 0.1 + Math.cos(t * 0.12) * 40} w={1100} color="rgba(196,92,255,0.5)" o={0.6} />
          <Blob x={W * 0.05 + Math.cos(t * 0.11) * 60} y={H * 0.62 + Math.sin(t * 0.14) * 50} w={1000} color="rgba(255,150,240,0.42)" o={0.5} />
          <Blob x={W * 0.6} y={H * 1.02} w={1400} h={700} color="rgba(170,110,255,0.45)" o={0.6} />
        </AbsoluteFill>
      ) : null}
      <AbsoluteFill style={{backgroundImage: GRAIN, opacity: 0.05 + 0.03 * (1 - light), mixBlendMode: 'overlay'}} />
    </AbsoluteFill>
  );
};
