import React from 'react';
import {AbsoluteFill, staticFile, useCurrentFrame} from 'remotion';
import {COPY} from '../copy';
import {SPRING_CAM, T} from '../theme';
import {clamp, easeOutCubic, exitIn, keys, prog, sp} from '../lib';
import {FlatSparkle, Logo2D, LogoGlow, SpinSparkle, driftFrame} from '../components/Primitives';
import {SlideInWords} from '../components/TextAnims';

// 8.0-13.0 s REVEAL. Enters through the STAR-MATTE. The 3D sparkle settles to face camera,
// anticipates (pull-back), flattens (Blender flatten sequence) and swaps to the supplied 2D logo
// with a thud bounce + refraction sweep. "Meet Gemini." + sub-line slide in from the right.
// Exit: TILT-ORBIT.

const D = 533; // 3D render display size (tip radius ~210 px)
const L = Math.round(D * 0.7998); // matching 2D logo size (measured from flat_23 vs logo silhouette)
const CX = 560;
const CY = 540;

export const Reveal: React.FC = () => {
  const f = useCurrentFrame();
  const fl = T.flatten;
  // entry: content lands inside the matte with a ~3.5% overshoot
  const enter = sp(f, T.starMatte.from, SPRING_CAM);
  const enterScale = 1.08 - 0.08 * enter;

  // sparkle state
  const angle = 50 * (1 - easeOutCubic(prog(f, 226, fl.anticipate)));
  const wobble = 3 * Math.sin((f / 30) * Math.PI * 2 * 0.42) * (1 - prog(f, 248, fl.anticipate));
  const anticip = keys(f, [fl.anticipate, fl.from, fl.from + 10], [1, 0.95, 1]);
  const thud = keys(f, [fl.land, fl.land + 3, fl.land + 8, fl.land + 13], [1, 1.045, 0.99, 1]);
  const phase = f < fl.from ? 'spin' : f < fl.land ? 'flat' : 'logo';
  const glowOp = 0.42 + 0.06 * Math.sin(driftFrame(f) / 10);

  // refraction sweep across the logo after it lands
  const sweep = prog(f, fl.land + 4, fl.land + 24);

  // tilt-orbit exit (ease-in, no bounce)
  const ex = prog(f, T.tiltOrbit.from, T.tiltOrbit.from + 16);
  const exE = ex * ex * ex;

  return (
    <AbsoluteFill
      style={{
        transform: `perspective(1400px) translateX(${-300 * exE}px) rotateY(${-38 * exE}deg) scale(${enterScale})`,
        transformOrigin: '30% 50%',
        opacity: exitIn(f, T.tiltOrbit.from, T.tiltOrbit.from + 12),
      }}
    >
      {/* bloom behind the hero */}
      <div style={{position: 'absolute', left: CX - D * 0.8, top: CY - D * 0.8, opacity: glowOp}}>
        <LogoGlow size={D * 1.6} />
      </div>
      <div
        style={{
          position: 'absolute',
          left: CX - D / 2,
          top: CY - D / 2,
          width: D,
          height: D,
          transform: `scale(${anticip * thud}) rotate(${wobble}deg)`,
        }}
      >
        {phase === 'spin' && <SpinSparkle angle={angle} size={D} />}
        {phase === 'flat' && <FlatSparkle index={f - fl.from} size={D} />}
        {phase === 'logo' && (
          <div style={{position: 'absolute', left: (D - L) / 2, top: (D - L) / 2, width: L, height: L}}>
            {f < fl.land + 5 ? (
              <div style={{position: 'absolute', left: -(D - L) / 2, top: -(D - L) / 2}}>
                <FlatSparkle index={23} size={D} />
              </div>
            ) : null}
            <Logo2D size={L} style={{opacity: clamp((f - fl.land + 1) / 5), position: 'relative'}} />
            {/* subtle refraction: a soft light band clipped to the logo shape */}
            {sweep > 0 && sweep < 1 ? (
              <div
                style={{
                  position: 'absolute',
                  inset: 0,
                  WebkitMaskImage: `url(${staticFile('img/gemini-sparkle-clean.png')})`,
                  WebkitMaskSize: '100% 100%',
                  maskImage: `url(${staticFile('img/gemini-sparkle-clean.png')})`,
                  maskSize: '100% 100%',
                  background: `linear-gradient(115deg, rgba(255,255,255,0) ${-30 + 160 * sweep}%, rgba(255,255,255,0.55) ${-15 + 160 * sweep}%, rgba(255,255,255,0) ${0 + 160 * sweep}%)`,
                  mixBlendMode: 'screen',
                }}
              />
            ) : null}
          </div>
        )}
      </div>
      {/* headline + sub-line (/text-slide-in) */}
      <div style={{position: 'absolute', left: 900, top: 420}}>
        <SlideInWords f={f} words={COPY.reveal.headline} start={fl.land - 4} gap={6} size={120} weight={700} />
      </div>
      <div style={{position: 'absolute', left: 904, top: 588, opacity: 0.92}}>
        <SlideInWords f={f} words={COPY.reveal.sub} start={fl.land + 12} gap={3} size={52} weight={600} letterSpacing="-0.01em" />
      </div>
    </AbsoluteFill>
  );
};
