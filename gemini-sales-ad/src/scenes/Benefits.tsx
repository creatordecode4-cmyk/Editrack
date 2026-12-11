import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {COPY} from '../copy';
import {FONT, SPRING_CAM, SPRING_UI, T} from '../theme';
import {clamp, easeOutCubic, keys, lerp, prog, smootherstep, sp} from '../lib';
import {Logo2D, SpinSparkle} from '../components/Primitives';
import {GlassBackdrop, LiquidGlass} from '../components/LiquidGlass';
import {OrbitApps} from '../components/Creative';
import {SlideInWords} from '../components/TextAnims';
import {BTN_SCREEN} from './Demo';

// 22.0-26.0 s BENEFITS. Enters with the GLOW PILL MORPH: the Generate pill detaches, stretches
// into a long glowing bar (one light sweep), then becomes benefit pill 1. Pills 2 and 3 drop in
// with squash-and-stretch (~6%) and a soft jiggle. Exit: MOTION-BLUR CAROUSEL PAN (camX).

const PW = 1040;
const PH = 124;
const PY = [380, 540, 700];
const ENTRY = [672, 690, 710]; // landing / entry frames

export const camX = (f: number) => 2100 * sp(f, T.carousel.from, SPRING_CAM);

const squashKeys = (f: number, land: number) => {
  // land = first contact frame. 6% squash then recover, soft jiggle.
  const sx = keys(f, [land - 6, land - 2, land, land + 3, land + 8, land + 13, land + 18], [0.96, 0.97, 1, 1.06, 0.98, 1.01, 1]);
  const sy = keys(f, [land - 6, land - 2, land, land + 3, land + 8, land + 13, land + 18], [1.06, 1.04, 1, 0.94, 1.03, 0.99, 1]);
  return {sx, sy};
};

const PillContent: React.FC<{f: number; i: number; start: number}> = ({f, i, start}) => {
  const b = COPY.benefits[i];
  const op = clamp((f - start) / 6);
  return (
    <>
      <div style={{position: 'absolute', left: 34, top: (PH - 52) / 2, opacity: op, transform: `scale(${sp(f, start, SPRING_UI)})`}}>
        <Logo2D size={52} />
      </div>
      <div style={{position: 'absolute', left: 112, top: (PH - 66) / 2}}>
        <SlideInWords f={f} words={b.line.split(' ')} start={start + 2} gap={4} size={56} weight={600} letterSpacing="-0.015em" />
      </div>
      <div
        style={{
          position: 'absolute',
          right: 30,
          top: (PH - 52) / 2,
          height: 52,
          padding: '0 18px',
          borderRadius: 26,
          border: '1px solid rgba(255,255,255,0.28)',
          display: 'flex',
          alignItems: 'center',
          fontFamily: FONT,
          fontWeight: 300,
          fontSize: 30,
          color: 'rgba(255,255,255,0.72)',
          opacity: clamp((f - start - 10) / 8),
        }}
      >
        {b.claim}
      </div>
    </>
  );
};

export const Benefits: React.FC = () => {
  const f = useCurrentFrame();
  const shift = -camX(f);

  // ---- pill 1 = glow pill morph from the Generate button
  const u = prog(f, T.glowMorph.from, ENTRY[0]);
  const pos = smootherstep(u);
  const wE = easeOutCubic(u);
  const cx = lerp(BTN_SCREEN.cx, 960, pos);
  const cy = lerp(BTN_SCREEN.cy, PY[0], pos);
  const w = lerp(BTN_SCREEN.w, PW, wE);
  const h = lerp(BTN_SCREEN.h, PH, wE);
  const glowK = Math.sin(Math.PI * clamp(u * 1.1)) * (f < ENTRY[0] + 20 ? 1 : 0);
  const sweep = prog(f, T.glowMorph.from + 10, T.glowMorph.from + 24); // one light sweep (0.47 s)
  const fill = clamp((f - (ENTRY[0] - 6)) / 10); // blue button colour fades into frosted glass
  const sq0 = squashKeys(f, ENTRY[0]);

  return (
    <AbsoluteFill style={{transform: `translateX(${shift}px)`}}>
      {/* colour behind the glass: big slow-turning 3D sparkle + soft Gemini light (what the glass refracts) */}
      <div
        style={{
          position: 'absolute',
          left: 960 - 470,
          top: 540 - 470,
          opacity: 0.9 * clamp((f - T.glowMorph.from) / 14),
          transform: `scale(${0.85 + 0.15 * sp(f, T.glowMorph.from, SPRING_UI)})`,
          filter: 'blur(2px)',
        }}
      >
        <SpinSparkle angle={8 + 36 * prog(f, T.glowMorph.from, 800)} size={940} />
      </div>
      <GlassBackdrop x={960} y={560} w={1300} h={420} opacity={0.35 * clamp((f - T.glowMorph.from) / 14)} rot={(f - 648) * 0.4} blur={60} />

      {/* "works across your apps": glass app chips orbit the sparkle, seen through the liquid glass */}
      <OrbitApps f={f} cx={960} cy={540} rx={700} ry={210} start={ENTRY[0] + 4} />

      {/* pill 1 */}
      <div
        style={{
          position: 'absolute',
          left: cx - w / 2,
          top: cy - h / 2,
          width: w,
          height: h,
          transform: `scale(${sq0.sx}, ${sq0.sy})`,
        }}
      >
        {/* glow behind the morphing pill (a sibling, so the glass keeps its backdrop) */}
        <div style={{position: 'absolute', inset: 0, borderRadius: h / 2, boxShadow: `0 0 ${60 * glowK}px rgba(66,133,244,${0.6 * glowK})`}} />
        <LiquidGlass w={w} h={h} radius={h / 2} mapW={PW} mapH={PH} bezel={40} refract={70} tint={0.38}>
          {/* blue button colour fading into clear glass */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              borderRadius: h / 2,
              background: 'linear-gradient(90deg, #2A4FC4, #1F3B9C)',
              opacity: 1 - fill,
              overflow: 'hidden',
            }}
          />
          <div style={{position: 'absolute', inset: 0, borderRadius: h / 2, overflow: 'hidden'}}>
            {sweep > 0 && sweep < 1 ? (
              <div
                style={{
                  position: 'absolute',
                  top: 0,
                  bottom: 0,
                  left: `${-30 + 160 * sweep}%`,
                  width: '30%',
                  background: 'linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.55), rgba(255,255,255,0))',
                }}
              />
            ) : null}
          </div>
          {f >= ENTRY[0] - 2 ? <PillContent f={f} i={0} start={ENTRY[0] - 2} /> : null}
        </LiquidGlass>
      </div>

      {/* pills 2 and 3: drop in, stretch while moving, squash on landing */}
      {[1, 2].map((i) => {
        const st = ENTRY[i];
        if (f < st) return null;
        const s = sp(f, st, SPRING_UI);
        const y = PY[i] + (1 - s) * 90;
        const land = st + 7;
        const sq = squashKeys(f, land);
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: 960 - PW / 2,
              top: y - PH / 2,
              transform: `scale(${sq.sx}, ${sq.sy})`,
            }}
          >
            <LiquidGlass w={PW} h={PH} radius={PH / 2} bezel={40} refract={70} tint={0.38} opacity={clamp((f - st) / 5)}>
              <PillContent f={f} i={i} start={st + 3} />
            </LiquidGlass>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};
