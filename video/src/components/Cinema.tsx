import React from 'react';
import {AbsoluteFill, Loop, OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
import {CameraMotionBlur} from '@remotion/motion-blur';
import {clamp01, easeOutCubic, smoother} from '../theme';

/**
 * Cinematic camera layer (camera-transitions skill: /cam-multi-angle + /cam-punch-cut).
 * A scene is covered by a shot list. Each shot frames a focus point (fx, fy) at a scale
 * and a 3D tilt; inside a shot the camera keeps dollying in a little and drifting toward
 * the focus. Shots change with a hard cut that gets punch-cut post-FX
 * (zoom-blur in, RGB split, soft flash).
 */
export type Shot = {at: number; s: number; fx?: number; fy?: number; rx?: number; ry?: number};

// screen point the focus lands on (a little above centre: the caption strip lives low)
const AX = 960;
const AY = 430;
export const PUNCH = 8; // frames of punch-in settle after a cut

export type CamState = {s: number; fx: number; fy: number; rx: number; ry: number; sinceCut: number; toCut: number};

export const camAt = (shots: Shot[], f: number, end: number, punchIn = false, cutOut = false): CamState => {
  let i = 0;
  for (let k = 0; k < shots.length; k++) if (f >= shots[k].at) i = k;
  const sh = shots[i];
  const next = shots[i + 1]?.at ?? end;
  const dur = Math.max(1, next - sh.at);
  const u = clamp01((f - sh.at) / dur);
  const e = easeOutCubic(u);
  const fx = sh.fx ?? 960;
  const fy = sh.fy ?? AY;
  // inside a shot: dolly in 6 %, let the tilt relax 35 %
  return {
    s: sh.s * (1 + 0.06 * e),
    fx,
    fy,
    rx: (sh.rx ?? 0) * (1 - 0.35 * e),
    ry: (sh.ry ?? 0) * (1 - 0.35 * e),
    sinceCut: i === 0 && !punchIn ? 999 : f - sh.at,
    toCut: shots[i + 1] ? next - f : cutOut ? end - f : 999,
  };
};

/** RGB split as an inline SVG filter (red/blue shifted horizontally). */
const RGBFilter: React.FC<{id: string; dx: number}> = ({id, dx}) => (
  <svg width={0} height={0} style={{position: 'absolute'}}>
    <filter id={id} x="-5%" y="-5%" width="110%" height="110%" colorInterpolationFilters="sRGB">
      <feColorMatrix in="SourceGraphic" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="r" />
      <feOffset in="r" dx={dx} dy={0} result="r2" />
      <feColorMatrix in="SourceGraphic" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="g" />
      <feColorMatrix in="SourceGraphic" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="b" />
      <feOffset in="b" dx={-dx} dy={0} result="b2" />
      <feBlend in="r2" in2="g" mode="screen" result="rg" />
      <feBlend in="rg" in2="b2" mode="screen" />
    </filter>
  </svg>
);

/** Wraps a scene: shot framing + punch-cut FX. `offset` maps local frames to scene-shot time. */
export const ShotCam: React.FC<{shots: Shot[]; offset: number; end: number; id: string; punchIn?: boolean; cutOut?: boolean; children: React.ReactNode}> = ({shots, offset, end, id, punchIn, cutOut, children}) => {
  const f = useCurrentFrame() + offset;
  const c = camAt(shots, f, end, punchIn, cutOut);
  // punch-cut: last 2 frames before a cut zoom in a touch; after the cut the new shot
  // starts 8 % tighter and settles in PUNCH frames
  let punch = 1;
  let zoomBlur = 0;
  let rgb = 0;
  if (c.toCut <= 2) {
    punch = c.toCut <= 1 ? 1.05 : 1.02;
    zoomBlur = c.toCut <= 1 ? 3 : 1.5;
  }
  if (c.sinceCut >= 0 && c.sinceCut < PUNCH) {
    const p = easeOutCubic(c.sinceCut / PUNCH);
    punch = 1 + 0.08 * (1 - p);
    zoomBlur = c.sinceCut < 4 ? 4 * (1 - c.sinceCut / 4) : 0;
    rgb = 5 * (1 - p);
  }
  const s = c.s * punch;
  const tx = AX - c.fx;
  const ty = AY - c.fy;
  const fid = `rgb-${id}`;
  const filters = [rgb > 0.5 ? `url(#${fid})` : '', zoomBlur > 0.2 ? `blur(${zoomBlur}px)` : ''].filter(Boolean).join(' ');
  return (
    <AbsoluteFill style={{perspective: 1400, perspectiveOrigin: `${AX}px ${AY}px`}}>
      {rgb > 0.5 && <RGBFilter id={fid} dx={rgb} />}
      <AbsoluteFill
        style={{
          transformOrigin: `${AX}px ${AY}px`,
          transform: `scale(${s}) rotateX(${c.rx}deg) rotateY(${c.ry}deg) translate(${tx}px, ${ty}px)`,
          filter: filters || undefined,
        }}
      >
        {children}
      </AbsoluteFill>
      {c.sinceCut >= 0 && c.sinceCut < 3 && (
        <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'screen', background: `rgba(255,214,200,${0.22 * (1 - c.sinceCut / 3)})`}} />
      )}
    </AbsoluteFill>
  );
};

/** Motion blur only where things move fast (transition windows, punch-ins): 180° shutter. */
export const MaybeBlur: React.FC<{active: boolean; children: React.ReactNode}> = ({active, children}) =>
  active ? (
    <CameraMotionBlur shutterAngle={180} samples={6}>
      {children}
    </CameraMotionBlur>
  ) : (
    <>{children}</>
  );

/** Film finish: animated grain, lens vignette, anamorphic letterbox that opens and closes. */
export const Finish: React.FC<{total: number}> = ({total}) => {
  const f = useCurrentFrame();
  const open = smoother(clamp01((f - 6) / 34));
  const close = smoother(clamp01((f - (total - 40)) / 34));
  const bar = 138 * (1 - open) + 138 * close; // 2.39:1 bars at the very start and end
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <AbsoluteFill style={{mixBlendMode: 'overlay', opacity: 0.32}}>
        <Loop durationInFrames={60}>
          <OffthreadVideo src={staticFile('fx/grain.mp4')} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
        </Loop>
      </AbsoluteFill>
      <AbsoluteFill style={{background: 'radial-gradient(85% 85% at 50% 46%, transparent 55%, rgba(40,12,14,0.22) 100%)'}} />
      {bar > 0.5 && (
        <>
          <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: bar, background: '#0E0606'}} />
          <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: bar, background: '#0E0606'}} />
        </>
      )}
    </AbsoluteFill>
  );
};
