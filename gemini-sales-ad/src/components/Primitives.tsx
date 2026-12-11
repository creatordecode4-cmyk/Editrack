import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {C, T} from '../theme';
import {clamp} from '../lib';

/** Frame used for ambient drift: frozen after T.hold so the end card is truly static. */
export const driftFrame = (f: number) => Math.min(f, T.hold);

/** Navy base (60%) with slow-drifting soft glows. Background depth layer for every scene. */
// Floating 3D glass sparkles (Blender turntable renders) used as depth garnish in the outer grid
// squares: far ones small + blurred (bokeh), near ones bigger. Kept low-contrast so the hero stays the focus.
const GARNISH = [
  {x: 6, y: 14, s: 70, blur: 5, op: 0.32, ph: 0.0, sp: 0.5},
  {x: 90, y: 9, s: 46, blur: 7, op: 0.24, ph: 1.7, sp: 0.7},
  {x: 93, y: 82, s: 120, blur: 9, op: 0.3, ph: 3.1, sp: 0.4},
  {x: 3, y: 86, s: 40, blur: 6, op: 0.22, ph: 4.4, sp: 0.6},
  {x: 70, y: 95, s: 30, blur: 4, op: 0.18, ph: 2.2, sp: 0.8},
];

export const Background: React.FC<{tint?: number; garnish?: number}> = ({tint = 1, garnish = 1}) => {
  const f = driftFrame(useCurrentFrame());
  const t = f / 30;
  const b1x = 30 + Math.sin(t * 0.21) * 4;
  const b1y = 22 + Math.cos(t * 0.17) * 3;
  const b2x = 74 + Math.cos(t * 0.19) * 4;
  const b2y = 78 + Math.sin(t * 0.23) * 3;
  return (
    <AbsoluteFill style={{background: C.navy}}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(60% 55% at ${b1x}% ${b1y}%, rgba(66,133,244,${0.16 * tint}) 0%, rgba(66,133,244,0) 70%),
            radial-gradient(50% 50% at ${b2x}% ${b2y}%, rgba(52,168,83,${0.07 * tint}) 0%, rgba(52,168,83,0) 70%),
            radial-gradient(45% 40% at 85% 12%, rgba(234,67,53,${0.05 * tint}) 0%, rgba(234,67,53,0) 70%)`,
        }}
      />
      {/* horizon glow: deep Gemini blue rising from the bottom edge (the app screen's own glow) */}
      <AbsoluteFill
        style={{
          background: `radial-gradient(70% 38% at 50% ${108 - Math.sin(t * 0.3) * 2}%, rgba(30,79,255,${0.3 * tint}) 0%, rgba(20,38,100,${0.16 * tint}) 45%, rgba(11,15,26,0) 100%)`,
        }}
      />
      {/* thin horizon line of light */}
      <div
        style={{
          position: 'absolute',
          left: '10%',
          right: '10%',
          top: 1046,
          height: 2,
          background: 'linear-gradient(90deg, rgba(138,180,248,0), rgba(138,180,248,0.35), rgba(138,180,248,0))',
          filter: 'blur(1px)',
          opacity: tint,
        }}
      />
      {garnish > 0
        ? GARNISH.map((g, i) => {
            const ang = 25 + 25 * Math.sin(t * g.sp + g.ph); // stays in the clean 0-50 deg render range
            const dy = Math.sin(t * 0.35 + g.ph) * 10;
            const dx = Math.cos(t * 0.27 + g.ph) * 6;
            return (
              <div
                key={i}
                style={{
                  position: 'absolute',
                  left: `calc(${g.x}% - ${g.s / 2}px)`,
                  top: `calc(${g.y}% - ${g.s / 2}px)`,
                  transform: `translate(${dx}px, ${dy}px)`,
                  filter: `blur(${g.blur}px)`,
                  opacity: g.op * garnish,
                }}
              >
                <SpinSparkle angle={ang} size={g.s} />
              </div>
            );
          })
        : null}
      {/* vignette: corners darker, keeps the focal point central */}
      <AbsoluteFill style={{background: 'radial-gradient(75% 75% at 50% 50%, rgba(0,0,0,0) 55%, rgba(3,5,10,0.55) 100%)'}} />
      {/* fine film grain (static, ~3%) so the gradients never band */}
      <AbsoluteFill style={{opacity: 0.05, mixBlendMode: 'overlay'}}>
        <svg width="1920" height="1080">
          <filter id="grain">
            <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="7" />
            <feColorMatrix type="saturate" values="0" />
          </filter>
          <rect width="1920" height="1080" filter="url(#grain)" />
        </svg>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/** Frosted liquid-glass surface: 1px light edge, soft inner highlight, backdrop blur, soft shadow. */
export const glass = (radius: number, strong = false, blur = 26): React.CSSProperties => ({
  borderRadius: radius,
  background: `linear-gradient(160deg, rgba(255,255,255,${strong ? 0.15 : 0.1}) 0%, rgba(255,255,255,${strong ? 0.07 : 0.045}) 55%, rgba(255,255,255,${strong ? 0.09 : 0.06}) 100%)`,
  border: `1px solid ${C.glassEdge}`,
  boxShadow: `inset 0 1px 0 ${C.glassInner}, inset 0 0 24px rgba(255,255,255,0.04), 0 30px 70px rgba(0,0,0,0.45), 0 8px 18px rgba(0,0,0,0.25)`,
  backdropFilter: `blur(${blur}px) saturate(140%)`,
  WebkitBackdropFilter: `blur(${blur}px) saturate(140%)`,
});

/** Supplied Gemini sparkle (white background keyed out, colours untouched). */
export const Logo2D: React.FC<{size: number; style?: React.CSSProperties}> = ({size, style}) => (
  <Img src={staticFile('img/gemini-sparkle-clean.png')} style={{width: size, height: size, display: 'block', ...style}} />
);

/** Pre-blurred gradient glow version of the sparkle (bloom / matte edge). */
export const LogoGlow: React.FC<{size: number; opacity?: number; style?: React.CSSProperties}> = ({size, opacity = 1, style}) => (
  <Img src={staticFile('img/sparkle-glow.png')} style={{width: size, height: size, display: 'block', opacity, ...style}} />
);

/** 3D sparkle turntable (Blender PNG sequence). Angle in degrees; blends neighbouring renders
 * (1.5 deg apart) for sub-frame-smooth slow rotation. Rendered ranges: -60..-1.5 and 0..138 deg. */
export const SpinSparkle: React.FC<{angle: number; size: number}> = ({angle, size}) => {
  const step = 1.5;
  const a = clamp(angle, -60, 138);
  const fi = a / step;
  const i0 = Math.floor(fi);
  const fr = fi - i0;
  const name = (i: number) => {
    const k = ((i % 240) + 240) % 240;
    return staticFile(`3d/sparkle/spin_${String(k).padStart(3, '0')}.png`);
  };
  const i1 = Math.min(i0 + 1, 92);
  return (
    <div style={{position: 'relative', width: size, height: size}}>
      <Img src={name(i0)} style={{position: 'absolute', inset: 0, width: size, height: size}} />
      {fr > 0.02 && i1 !== i0 ? (
        <Img src={name(i1)} style={{position: 'absolute', inset: 0, width: size, height: size, opacity: fr}} />
      ) : null}
    </div>
  );
};

/** Flatten sequence (24 renders): tilt + thickness go to zero. */
export const FlatSparkle: React.FC<{index: number; size: number}> = ({index, size}) => (
  <Img
    src={staticFile(`3d/sparkle/flat_${String(clamp(Math.round(index), 0, 23)).padStart(2, '0')}.png`)}
    style={{width: size, height: size, display: 'block'}}
  />
);
