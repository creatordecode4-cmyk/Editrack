import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {C, GRID, H, W} from '../theme';

/** Lavender → white canvas with slow, very soft glows. `glowY` puts the main glow behind the hero. */
export const Background: React.FC<{glowY?: number; energy?: number}> = ({glowY = GRID.stageY, energy = 1}) => {
  const f = useCurrentFrame();
  const t = f / 30;
  const blob = (x: number, y: number, size: number, color: string, o: number) => (
    <div
      style={{
        position: 'absolute',
        left: x - size / 2,
        top: y - size / 2,
        width: size,
        height: size,
        borderRadius: '50%',
        background: `radial-gradient(circle at 50% 50%, ${color} 0%, rgba(255,255,255,0) 68%)`,
        opacity: o,
      }}
    />
  );
  return (
    <AbsoluteFill style={{background: `linear-gradient(180deg, ${C.bgTop} 0%, ${C.bgMid} 38%, #F8F5FF 70%, ${C.bgBottom} 100%)`}}>
      {blob(W * 0.5 + Math.sin(t * 0.21) * 40, glowY + Math.cos(t * 0.17) * 30, 1250, 'rgba(160,128,255,0.55)', 0.5 * energy)}
      {blob(W * 0.12 + Math.sin(t * 0.13 + 1) * 60, 300 + Math.cos(t * 0.11) * 50, 900, 'rgba(255,214,246,0.9)', 0.55)}
      {blob(W * 0.95 + Math.cos(t * 0.1) * 50, 1250 + Math.sin(t * 0.14 + 2) * 60, 1000, 'rgba(196,220,255,0.9)', 0.5)}
      {blob(W * 0.25, H * 0.98, 900, 'rgba(255,255,255,1)', 0.9)}
      {/* faint top sheen */}
      <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(180deg, rgba(255,255,255,0.35) 0%, rgba(255,255,255,0) 22%)'}} />
    </AbsoluteFill>
  );
};
