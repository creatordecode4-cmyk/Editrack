import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {COPY} from '../copy';
import {SPRING_CAM, SPRING_UI, T} from '../theme';
import {clamp, easeOutCubic, sp} from '../lib';
import {LogoGlow, SpinSparkle} from '../components/Primitives';
import {DotGlow} from '../components/LiquidGlass';
import {ConvergeSparks} from '../components/Creative';
import {GlowBounceWords} from '../components/TextAnims';

// 0.0-3.0 s HOOK. Sparkle grows from the centre with a soft bloom, slow spin + 3 deg wobble.
// Exit: PUSH INTO UI WINDOW (camera pushes past the hook, foreground scales up fastest).
export const SPARKLE_DISPLAY_HOOK = 432; // tip radius ~170 px

export const Hook: React.FC = () => {
  const f = useCurrentFrame();
  const grow = sp(f, 9, SPRING_UI); // sparkle is born when the converging sparks meet (f12)
  // spin stays in the clean 0-50 deg range (the key light mirrors on the face between -33 and -6 deg)
  const angle = 4 + 46 * easeOutCubic(f / 100);
  const wobble = 3 * Math.sin((f / 30) * Math.PI * 2 * 0.42);
  const bloomPulse = 0.5 + 0.08 * Math.sin(f / 9);

  // push-into-window camera: hook layers fly past the camera
  const c = sp(f, T.push.from, SPRING_CAM);
  const fgScale = 1 + 2.6 * c;
  const fgOp = 1 - clamp(c * 1.8);
  const textScale = 1 + 3.2 * c; // text is nearer the camera -> moves faster (parallax)

  return (
    <AbsoluteFill style={{opacity: fgOp}}>
      {/* midground: sparkle + bloom */}
      <AbsoluteFill style={{transform: `scale(${fgScale})`, transformOrigin: '960px 540px'}}>
        {/* dot-matrix bloom (Gemini 3 halftone glow) expanding from the sparkle */}
        <div style={{position: 'absolute', left: 960 - 380, top: 365 - 380, transform: `scale(${0.55 + 0.5 * easeOutCubic(clamp(f / 45))})`}}>
          <DotGlow size={760} opacity={0.5 * clamp(f / 12) * (0.85 + 0.15 * Math.sin(f / 9))} spacing={15} dot={2.2} />
        </div>
        <div
          style={{
            position: 'absolute',
            left: 960 - 330,
            top: 365 - 330,
            transform: `scale(${grow})`,
            opacity: bloomPulse * clamp(grow),
          }}
        >
          <LogoGlow size={660} />
        </div>
        <div
          style={{
            position: 'absolute',
            left: 960 - SPARKLE_DISPLAY_HOOK / 2,
            top: 365 - SPARKLE_DISPLAY_HOOK / 2,
            transform: `scale(${grow}) rotate(${wobble}deg)`,
          }}
        >
          <SpinSparkle angle={angle} size={SPARKLE_DISPLAY_HOOK} />
        </div>
        <ConvergeSparks f={f} cx={960} cy={365} start={0} meet={12} />
      </AbsoluteFill>
      {/* foreground: headline (/text-glow-bounce) */}
      <AbsoluteFill style={{transform: `scale(${textScale})`, transformOrigin: '960px 540px'}}>
        <div style={{position: 'absolute', left: 0, right: 0, top: 612}}>
          <GlowBounceWords f={f} words={COPY.hook[0]} starts={[6, 10, 14]} size={104} weight={700} />
        </div>
        <div style={{position: 'absolute', left: 0, right: 0, top: 734}}>
          <GlowBounceWords f={f} words={COPY.hook[1]} starts={[20, 25]} size={104} weight={700} />
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
