import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {BRAND_NAME, C, PRODUCT_LINE} from '../theme';
import {clamp, s} from './ease';

// Scene 8: dark-to-centre green radial gradient, soft glow behind the jar, gold logo (crisp, vector text).
// `local` = frames since the end card started. Jar = Blender PNG sequence with alpha (renders/scene08).
export const EndCard: React.FC<{local: number; jarFrame?: number; jarSrc?: string}> = ({local, jarFrame, jarSrc}) => {
  // Blender plate (jar on podium, sage studio) + Remotion radial gradient, soft glow and the crisp logo.
  const idx = jarFrame ?? Math.max(1, Math.min(222, Math.floor(local) + 7));
  const src = jarSrc ?? staticFile(`renders/scene08/${String(idx).padStart(4, '0')}.png`);
  const logo = s((local - 24) / 30);
  const line = s((local - 44) / 26);
  const sub = s((local - 58) / 24);
  const glowPulse = 0.8 + 0.2 * Math.sin(local / 18);
  const breathe = 1 + 0.015 * s(local / 210);
  return (
    <AbsoluteFill style={{background: C.sage}}>
      <AbsoluteFill style={{transform: `scale(${breathe})`, transformOrigin: '33% 55%'}}>
        <Img src={src} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </AbsoluteFill>
      {/* darker-edge radial gradient toward a light centre, like the reference */}
      <AbsoluteFill
        style={{background: `radial-gradient(ellipse 75% 85% at 40% 50%, rgba(200,224,180,0) 35%, rgba(79,113,70,0.55) 100%)`}}
      />
      {/* soft glow behind the jar */}
      <div
        style={{
          position: 'absolute', left: 640 - 360, top: 500 - 360, width: 720, height: 720, borderRadius: '50%',
          background: `radial-gradient(circle, rgba(255,255,240,0.55) 0%, rgba(182,255,59,0.12) 45%, rgba(182,255,59,0) 70%)`,
          mixBlendMode: 'screen', filter: 'blur(30px)', opacity: glowPulse,
        }}
      />
      {/* logo block on the right third, inside the safe zone */}
      <div style={{position: 'absolute', left: 1290, top: 480, transform: 'translate(-50%, -50%)', textAlign: 'center'}}>
        <div
          style={{
            fontFamily: 'Playfair Display', fontSize: 96, color: C.green, whiteSpace: 'nowrap',
            letterSpacing: `${0.22 - 0.1 * logo}em`, opacity: logo, filter: `blur(${(1 - logo) * 12}px)`,
            textShadow: `0 0 ${18 + 30 * clamp(1 - (local - 40) / 40)}px rgba(255,255,240,0.7)`,
          }}
        >
          {BRAND_NAME}
        </div>
        <div style={{height: 2, background: C.gold, margin: '26px auto 22px', width: 340 * line, boxShadow: '0 0 12px rgba(212,162,76,0.8)'}} />
        <div
          style={{
            fontFamily: 'Poppins', fontWeight: 300, fontSize: 26, letterSpacing: '0.32em', textTransform: 'uppercase',
            color: C.green, opacity: 0.9 * sub, transform: `translateY(${(1 - sub) * 10}px)`, whiteSpace: 'nowrap',
          }}
        >
          {PRODUCT_LINE}
        </div>
      </div>
    </AbsoluteFill>
  );
};
