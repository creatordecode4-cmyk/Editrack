import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import { ACCENT, colors, withAlpha } from '../../theme';
import manifest from '../../assets3d.json';

/** Layered background, all 3D plates from Blender:
 *  A backdrop (dark cyclorama)  ->  ACCENT glow blob (code, follows ACCENT)  ->  B floor grid (60f loop)
 *  ->  C bokeh depth layer (drifts)  ->  vignette 40%  ->  grain < 3%. */
export type BgProps = {
  t: number; // frame for drift / loops
  plate?: number; // 0..1 backdrop opacity
  glow?: { x: number; y: number; r: number; o: number };
  grid?: { o: number; speed: number; y?: number; scale?: number }; // speed: loop frames advanced per film frame
  bokeh?: { o: number; dx?: number; dy?: number; scale?: number };
  vignette?: number;
  grain?: number;
  tint?: string; // optional colour wash (warm morning etc.)
};

const pad = (n: number) => String(n).padStart(4, '0');

export const Background: React.FC<BgProps> = ({ t, plate = 1, glow = { x: 960, y: 470, r: 760, o: 0.32 }, grid, bokeh, vignette = 0.4, grain = 0.028, tint }) => {
  let gridLayer: React.ReactNode = null;
  if (grid && grid.o > 0) {
    const p = t * grid.speed;
    const n = manifest.gridSeq ? 60 : 1;
    const i0 = ((Math.floor(p) % n) + n) % n;
    const i1 = (i0 + 1) % n;
    const frac = manifest.gridSeq ? p - Math.floor(p) : 0;
    const style: React.CSSProperties = {
      position: 'absolute',
      left: 0,
      top: grid.y ?? 0,
      width: 1920,
      height: 1080,
      transform: `scale(${grid.scale ?? 1})`,
      transformOrigin: '50% 70%',
    };
    gridLayer = (
      <div style={{ position: 'absolute', inset: 0, opacity: grid.o }}>
        <Img src={staticFile(`3d/plates/B_grid/${pad(i0)}.png`)} style={{ ...style, opacity: 1 - frac }} />
        {frac > 0.01 && <Img src={staticFile(`3d/plates/B_grid/${pad(i1)}.png`)} style={{ ...style, opacity: frac }} />}
      </div>
    );
  }
  return (
    <AbsoluteFill style={{ background: colors.bg, overflow: 'hidden' }}>
      <Img src={staticFile('3d/plates/A_backdrop.png')} style={{ position: 'absolute', inset: 0, width: 1920, height: 1080, opacity: plate }} />
      {/* accent glow blob behind and slightly above the hero (drifts 1-2 % of the frame) */}
      {glow.o > 0 && (
        <div
          style={{
            position: 'absolute',
            left: glow.x - glow.r + Math.sin(t / 140) * 24,
            top: glow.y - glow.r * 0.7 + Math.cos(t / 170) * 14,
            width: glow.r * 2,
            height: glow.r * 1.4,
            borderRadius: '50%',
            background: `radial-gradient(closest-side, ${withAlpha(ACCENT, glow.o)} 0%, ${withAlpha(ACCENT, glow.o * 0.35)} 45%, rgba(0,0,0,0) 100%)`,
            mixBlendMode: 'screen',
          }}
        />
      )}
      {tint && <div style={{ position: 'absolute', inset: 0, background: tint, mixBlendMode: 'soft-light' }} />}
      {gridLayer}
      {bokeh && bokeh.o > 0 && (
        <Img
          src={staticFile('3d/plates/C_bokeh.png')}
          style={{
            position: 'absolute',
            left: -60 + (bokeh.dx ?? 0) + Math.sin(t / 200) * 20,
            top: -40 + (bokeh.dy ?? 0),
            width: 2040,
            height: 1160,
            opacity: bokeh.o,
            transform: `scale(${bokeh.scale ?? 1})`,
            mixBlendMode: 'screen',
          }}
        />
      )}
    </AbsoluteFill>
  );
};

/** Top-most finishing layer: vignette + film grain. Mount above everything in the film. */
export const FinishFx: React.FC<{ t: number; vignette?: number; grain?: number }> = ({ t, vignette = 0.4, grain = 0.028 }) => {
  const ox = Math.floor(((Math.sin(t * 12.9898) * 43758.5453) % 1) * 512);
  const oy = Math.floor(((Math.sin(t * 78.233) * 12345.6789) % 1) * 512);
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      <div style={{ position: 'absolute', inset: 0, background: `radial-gradient(ellipse 75% 75% at 50% 48%, rgba(0,0,0,0) 50%, rgba(0,0,0,${vignette}) 100%)` }} />
      <div
        style={{
          position: 'absolute',
          inset: 0,
          backgroundImage: `url(${staticFile('fx/grain.png')})`,
          backgroundPosition: `${ox}px ${oy}px`,
          opacity: grain,
          mixBlendMode: 'overlay',
        }}
      />
    </AbsoluteFill>
  );
};
