import React from 'react';
import {AbsoluteFill, Audio, staticFile, useCurrentFrame} from 'remotion';
import {CameraMotionBlur} from '@remotion/motion-blur';
import {T} from './theme';
import {prog, smootherstep} from './lib';
import {loadSora} from './fonts';
import {Background, LogoGlow} from './components/Primitives';
import {Hook} from './scenes/Hook';
import {Problem} from './scenes/Problem';
import {Reveal} from './scenes/Reveal';
import {Demo} from './scenes/Demo';
import {Benefits} from './scenes/Benefits';
import {CTA} from './scenes/CTA';

loadSora();

const in_ = (f: number, r: {from: number; to: number}) => f >= r.from && f < r.to;

/** Star-matte reveal: the Reveal scene shows through a growing Gemini sparkle; gradient glow on the edge. */
const StarMatte: React.FC<{children: React.ReactNode}> = ({children}) => {
  const f = useCurrentFrame();
  if (f >= T.starMatte.to) return <>{children}</>;
  const u = smootherstep(prog(f, T.starMatte.from, T.starMatte.to));
  const size = 4600 * u; // mask image: star tip radius = 0.4808 * size
  const glowSize = size * 1.5 * 1.05; // glow png: tip radius = 0.3206 * size
  const glowOp = 0.95 * (1 - prog(f, T.starMatte.to - 8, T.starMatte.to));
  const mask = staticFile('img/gemini-sparkle-clean.png');
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: 960 - glowSize / 2, top: 540 - glowSize / 2, opacity: glowOp}}>
        <LogoGlow size={glowSize} />
      </div>
      <AbsoluteFill
        style={{
          WebkitMaskImage: `url(${mask})`,
          WebkitMaskSize: `${size}px ${size}px`,
          WebkitMaskPosition: 'center',
          WebkitMaskRepeat: 'no-repeat',
          maskImage: `url(${mask})`,
          maskSize: `${size}px ${size}px`,
          maskPosition: 'center',
          maskRepeat: 'no-repeat',
        }}
      >
        <Background />
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Scenes: React.FC = () => {
  const f = useCurrentFrame();
  // outgoing problem scene under the star matte: camera keeps pushing and the scene dims
  const pm = prog(f, T.starMatte.from, T.starMatte.to);
  return (
    <AbsoluteFill>
      <Background />
      {in_(f, T.problem) ? (
        <AbsoluteFill style={{transform: `scale(${1 + 0.08 * pm})`, filter: pm > 0 ? `brightness(${1 - 0.45 * pm})` : undefined}}>
          <Problem />
        </AbsoluteFill>
      ) : null}
      {in_(f, T.hook) ? <Hook /> : null}
      {in_(f, T.reveal) ? (
        <StarMatte>
          <Reveal />
        </StarMatte>
      ) : null}
      {in_(f, T.demo) ? <Demo /> : null}
      {in_(f, T.benefits) ? <Benefits /> : null}
      {f >= T.cta.from ? <CTA /> : null}
    </AbsoluteFill>
  );
};

export const GeminiSalesAd: React.FC = () => {
  const f = useCurrentFrame();
  // light motion blur only on PUSH INTO UI WINDOW and MOTION-BLUR CAROUSEL PAN
  const blur = (f >= T.push.from + 1 && f <= T.push.to - 4) || (f >= T.carousel.from + 1 && f <= T.carousel.to - 6);
  return (
    <AbsoluteFill style={{background: '#0B0F1A'}}>
      {blur ? (
        <CameraMotionBlur shutterAngle={180} samples={8}>
          <Scenes />
        </CameraMotionBlur>
      ) : (
        <Scenes />
      )}
      <Audio src={staticFile('audio/gemini_ad_mix.wav')} />
    </AbsoluteFill>
  );
};
