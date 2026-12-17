import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {BRAND_NAME, C, PRODUCT_LINE} from '../theme';
import {clamp, s} from './ease';

// Scene 8: dark-to-centre green radial gradient, soft glow behind the jar, gold logo (crisp, vector text).
// `local` = frames since the end card started. Jar = Blender PNG sequence with alpha (renders/scene08).
export const EndCard: React.FC<{local: number; jarFrame?: number; jarSrc?: string}> = ({local, jarFrame, jarSrc}) => {
  const idx = jarFrame ?? Math.max(1, Math.min(222, Math.floor(local) + 7));
  const src = jarSrc ?? staticFile(`renders/scene08/${String(idx).padStart(4, '0')}.png`);
  const logo = s((local - 24) / 30);
  const line = s((local - 44) / 26);
  const sub = s((local - 58) / 24);
  const glowPulse = 0.85 + 0.15 * Math.sin(local / 18);
  const breathe = 1 + 0.015 * s(local / 210);
  return (
    <AbsoluteFill style={{background: `radial-gradient(ellipse 70% 80% at 42% 52%, ${C.green} 0%, #08200F 40%, ${C.void} 100%)`}}>
      {/* soft glow behind the jar */}
      <div
        style={{
          position: 'absolute', left: 640 - 380, top: 520 - 380, width: 760, height: 760, borderRadius: '50%',
          background: `radial-gradient(circle, ${C.lime}55 0%, ${C.lime}10 45%, ${C.lime}00 70%)`,
          filter: 'blur(30px)', opacity: glowPulse,
        }}
      />
      <AbsoluteFill style={{transform: `scale(${breathe})`, transformOrigin: '33% 50%'}}>
        <Img src={src} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </AbsoluteFill>
      {/* logo block on the right third, inside the safe zone */}
      <div style={{position: 'absolute', left: 1280, top: 470, transform: 'translate(-50%, -50%)', textAlign: 'center'}}>
        <div
          style={{
            fontFamily: 'Playfair Display', fontSize: 92, color: C.gold, whiteSpace: 'nowrap',
            letterSpacing: `${0.22 - 0.1 * logo}em`, opacity: logo, filter: `blur(${(1 - logo) * 12}px)`,
            textShadow: `0 0 ${10 + 30 * clamp(1 - (local - 40) / 40)}px rgba(212,162,76,0.45)`,
          }}
        >
          {BRAND_NAME}
        </div>
        <div style={{height: 1.5, background: C.gold, margin: '26px auto 22px', width: 320 * line, opacity: 0.85}} />
        <div
          style={{
            fontFamily: 'Poppins', fontWeight: 300, fontSize: 26, letterSpacing: '0.32em', textTransform: 'uppercase',
            color: C.gold, opacity: 0.85 * sub, transform: `translateY(${(1 - sub) * 10}px)`, whiteSpace: 'nowrap',
          }}
        >
          {PRODUCT_LINE}
        </div>
      </div>
    </AbsoluteFill>
  );
};
