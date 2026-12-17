import React from 'react';
import {AbsoluteFill} from 'remotion';
import {C, W} from '../theme';
import {TransitionKind} from '../timeline';
import {clamp, easeIn, easeOut, env, lerp, s} from './ease';

type Layers = {A: React.ReactNode; B: React.ReactNode};
const layer = (node: React.ReactNode, style: React.CSSProperties) => (
  <AbsoluteFill style={{...style, willChange: 'transform'}}>{node}</AbsoluteFill>
);
const glow = (x: number, y: number, r: number, color: string, alpha: number, blur = 40) => (
  <div
    style={{
      position: 'absolute', left: x - r, top: y - r, width: 2 * r, height: 2 * r, borderRadius: '50%',
      background: `radial-gradient(circle, ${color} 0%, ${color}00 70%)`, opacity: alpha,
      mixBlendMode: 'screen', filter: `blur(${blur}px)`,
    }}
  />
);

// One sub-frame of a transition at progress u (0..1).
const Frame: React.FC<{kind: TransitionKind; u: number} & Layers> = ({kind, u, A, B}) => {
  switch (kind) {
    case 'flyThroughCrack': {
      // push into a crack: A accelerates toward the crack, B (green) arrives still moving forward
      const a = 1 + 1.7 * easeIn(u);
      const b = lerp(1.4, 1.0, easeOut(u));
      return (
        <AbsoluteFill style={{background: C.sage}}>
          {layer(A, {transform: `scale(${a})`, transformOrigin: '50% 56%', opacity: 1 - s((u - 0.3) / 0.5)})}
          {layer(B, {transform: `scale(${b})`, transformOrigin: '50% 56%', opacity: s((u - 0.3) / 0.5)})}
          {glow(W * 0.5, 1080 * 0.56, 700 * (0.3 + u), C.lime, 0.45 * env(u))}
        </AbsoluteFill>
      );
    }
    case 'glowMorph': {
      // the gel glow swells to fill the frame, then condenses into the soft moon of scene 3
      const grow = s(u / 0.5);
      const shrink = s((u - 0.5) / 0.5);
      const x = lerp(W * 0.5, W * 0.66, shrink);
      const y = lerp(1080 * 0.58, 1080 * 0.42, shrink);
      const r = u < 0.5 ? lerp(220, 1500, grow) : lerp(1500, 330, shrink);
      return (
        <AbsoluteFill style={{background: C.sage}}>
          {layer(A, {transform: `scale(${1 + 0.05 * grow})`, opacity: 1 - s((u - 0.35) / 0.3)})}
          {layer(B, {transform: `scale(${1.05 - 0.05 * shrink})`, opacity: s((u - 0.35) / 0.3)})}
          {glow(x, y, r, C.lime, 0.85 * env(u), 60)}
        </AbsoluteFill>
      );
    }
    case 'pushWindow': {
      // the leaf pushes forward through a closing dark-green gap, scene 4 opens inside it
      const a = 1 + 0.55 * s(u);
      const gap = s((u - 0.35) / 0.65);
      const insetX = lerp(46, 0, gap);
      const insetY = lerp(30, 0, gap);
      return (
        <AbsoluteFill style={{background: C.green}}>
          {layer(A, {transform: `translateX(${-6 * s(u)}%) scale(${a})`, filter: `brightness(${lerp(1, 0.25, s(u))})`})}
          {layer(B, {
            clipPath: `inset(${insetY}% ${insetX}% ${insetY}% ${insetX}% round ${lerp(24, 0, gap)}px)`,
            transform: `scale(${lerp(1.25, 1, gap)})`, opacity: s(u / 0.4),
          })}
        </AbsoluteFill>
      );
    }
    case 'whipPan': {
      // fast pan right-to-left with a cold light leak; cut hidden at the speed peak
      const out = easeIn(u / 0.5);
      const inn = easeOut((u - 0.5) / 0.5);
      return (
        <AbsoluteFill style={{background: C.sage}}>
          {u < 0.5 ? layer(A, {transform: `translateX(${-0.55 * W * out}px)`}) : layer(B, {transform: `translateX(${0.55 * W * (1 - inn)}px)`})}
          {glow(lerp(W * 1.1, -W * 0.1, u), 1080 * 0.45, 650, C.ice, 0.7 * env(u), 50)}
        </AbsoluteFill>
      );
    }
    case 'tiltOrbit': {
      // camera arcs down from the frosted leaf onto the jar on the black floor
      const t = s(u);
      return (
        <AbsoluteFill style={{background: '#8B967F', perspective: 1400, perspectiveOrigin: '50% 60%'}}>
          {/* layers stay oversized (scale grows faster than the slide) so no rotated frame edge ever enters the shot */}
          {layer(A, {transform: `translateY(${-25 * t}%) rotateX(${22 * t}deg) scale(${1 + 0.8 * t})`, opacity: 1 - s((u - 0.35) / 0.35)})}
          {layer(B, {transform: `translateY(${25 * (1 - t)}%) rotateX(${-22 * (1 - t)}deg) scale(${1 + 0.8 * (1 - t)})`, opacity: s((u - 0.3) / 0.35)})}
        </AbsoluteFill>
      );
    }
    case 'whipSpin': {
      // roll through the mirror floor into the wet slate; one direction (clockwise), cut at the peak.
      // cover(): the zoom a rotated 16:9 layer needs so its corners never enter the frame.
      const cover = (deg: number) => {
        const r = (Math.abs(deg) * Math.PI) / 180;
        return Math.cos(r) + (W / 1080) * Math.sin(r);
      };
      const out = easeIn(u / 0.5);
      const inn = easeOut((u - 0.5) / 0.5);
      const ra = 80 * out;
      const rb = -80 * (1 - inn);
      return (
        <AbsoluteFill style={{background: C.sage}}>
          {u < 0.5
            ? layer(A, {transform: `rotate(${ra}deg) scale(${(1 + 0.1 * out) * Math.max(1 + 0.35 * out, cover(ra))}) translateY(${-5 * out}%)`})
            : layer(B, {transform: `rotate(${rb}deg) scale(${(1 + 0.1 * (1 - inn)) * Math.max(1 + 0.35 * (1 - inn), cover(rb))}) translateY(${5 * (1 - inn)}%)`})}
          {glow(W * 0.5, 1080 * 0.6, 500, C.lime, 0.35 * env(u), 50)}
        </AbsoluteFill>
      );
    }
    case 'carryThrough': {
      // slow carry to the left into the end card, warm gold light leak
      const t = s(u);
      return (
        <AbsoluteFill style={{background: C.sage}}>
          {/* scale grows at least 2x the slide so no edge shows; short crossfade hidden under the gold leak */}
          {layer(A, {transform: `translateX(${-7 * t}%) scale(${1 + 0.16 * t})`, opacity: 1 - s((u - 0.3) / 0.4)})}
          {layer(B, {transform: `translateX(${7 * (1 - t)}%) scale(${1 + 0.16 * (1 - t)})`, opacity: s((u - 0.3) / 0.4)})}
          {glow(lerp(-W * 0.1, W * 1.1, u), 1080 * 0.5, 650, C.gold, 0.75 * env(u), 60)}
        </AbsoluteFill>
      );
    }
  }
};

// 180-degree shutter: average N sub-frames spread over half a frame (progressive-opacity stacking).
export const Transition: React.FC<{kind: TransitionKind; frameInT: number; len: number; samples?: number} & Layers> = ({
  kind, frameInT, len, A, B, samples = 8,
}) => {
  const subs = Array.from({length: samples}, (_, i) => (frameInT + 0.5 + (i / (samples - 1) - 0.5) * 0.5) / len);
  return (
    <AbsoluteFill style={{background: C.sage}}>
      {subs.map((u, i) => (
        <AbsoluteFill key={i} style={{opacity: 1 / (i + 1)}}>
          <Frame kind={kind} u={clamp(u)} A={A} B={B} />
        </AbsoluteFill>
      ))}
    </AbsoluteFill>
  );
};
