import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {COPY} from '../copy';
import {C, FONT, SPRING_UI, T} from '../theme';
import {DotGlow, GlassBackdrop, LiquidGlass} from '../components/LiquidGlass';
import {OrbitRing} from '../components/Creative';
import {clamp, keys, prog, sp} from '../lib';
import {Logo2D, LogoGlow, driftFrame} from '../components/Primitives';
import {camX} from './Benefits';

// 26.0-30.0 s CTA. Arrives with the MOTION-BLUR CAROUSEL PAN (same camX as Benefits, lands with
// ~3.5% overshoot). Logo centred with the gradient glowing behind it, headline, URL pill that
// lands with a squash + thud. Everything is still from frame 855 (final 1.5 s hold).

const PILL_LAND = 810;
const PILL_W = 620; // "Get started at [URL]" Semibold 48 = 486 px + padding
const PILL_H = 108;

export const CTA: React.FC = () => {
  const f0 = useCurrentFrame();
  const f = driftFrame(f0);
  const shift = 2100 - camX(f);

  const glowPulse = 0.5 + 0.07 * Math.sin((f - 790) / 11) * (1 - prog(f, 835, T.hold));
  const glowIn = clamp((f - 770) / 20);

  // URL pill: drops in, stretch -> squash (6%) -> jiggle; settles by ~frame 830
  const st = PILL_LAND - 8;
  const s = sp(f, st, SPRING_UI);
  const y = (1 - s) * -70;
  const k = [PILL_LAND - 6, PILL_LAND - 2, PILL_LAND, PILL_LAND + 3, PILL_LAND + 8, PILL_LAND + 13, PILL_LAND + 18];
  const sx = keys(f, k, [0.96, 0.97, 1, 1.06, 0.98, 1.01, 1]);
  const sy = keys(f, k, [1.06, 1.04, 1, 0.94, 1.03, 0.99, 1]);
  const sweep = prog(f, 826, 848);

  return (
    <AbsoluteFill style={{transform: `translateX(${shift}px)`}}>
      {/* dot-matrix halo behind the logo (Gemini 3 halftone bloom) */}
      <div style={{position: 'absolute', left: 960 - 360, top: 292 - 360, transform: `scale(${0.8 + 0.2 * sp(f, 772, SPRING_UI)})`}}>
        <DotGlow size={720} opacity={0.42 * glowIn} spacing={15} />
      </div>
      {/* gradient glow behind the logo */}
      <div style={{position: 'absolute', left: 960 - 250, top: 292 - 250, opacity: glowPulse * glowIn}}>
        <LogoGlow size={500} />
      </div>
      <OrbitRing f={f} cx={960} cy={292} rx={290} ry={64} tilt={-10} start={782} part="back" />
      <div style={{position: 'absolute', left: 960 - 105, top: 292 - 105}}>
        <Logo2D size={210} />
      </div>
      <OrbitRing f={f} cx={960} cy={292} rx={290} ry={64} tilt={-10} start={782} part="front" />
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 500,
          textAlign: 'center',
          fontFamily: FONT,
          fontWeight: 700,
          fontSize: 112,
          letterSpacing: '-0.025em',
          color: C.white,
          lineHeight: 1.1,
        }}
      >
        {COPY.cta.headline}
      </div>
      {/* Gemini light behind the pill so the liquid glass has colour to refract */}
      <GlassBackdrop x={960} y={758} w={720} h={120} opacity={0.7 * clamp((f - 790) / 18)} rot={0} blur={26} />
      {f >= st ? (
        <div
          style={{
            position: 'absolute',
            left: 960 - PILL_W / 2,
            top: 704,
            transform: `translateY(${y}px) scale(${sx}, ${sy})`,
          }}
        >
          <LiquidGlass w={PILL_W} h={PILL_H} radius={PILL_H / 2} bezel={36} refract={64} tint={0.26} opacity={clamp((f - st) / 4)}>
            <div
              style={{
                position: 'absolute',
                inset: 0,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontFamily: FONT,
                fontWeight: 600,
                fontSize: 48,
                color: C.white,
                letterSpacing: '-0.01em',
                textShadow: '0 2px 12px rgba(0,0,0,0.35)',
              }}
            >
              {COPY.cta.button}
            </div>
            <div style={{position: 'absolute', inset: 0, borderRadius: PILL_H / 2, overflow: 'hidden'}}>
              {sweep > 0 && sweep < 1 ? (
                <div
                  style={{
                    position: 'absolute',
                    top: 0,
                    bottom: 0,
                    left: `${-30 + 160 * sweep}%`,
                    width: '25%',
                    background: 'linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.3), rgba(255,255,255,0))',
                  }}
                />
              ) : null}
            </div>
          </LiquidGlass>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

export const CTA_PILL_LAND = PILL_LAND;
