import React from 'react';
import {AbsoluteFill} from 'remotion';
import {C, W} from '../theme';
import {TransitionKind} from '../timeline';
import {clamp, easeIn, easeOut, lerp, s} from './ease';

// Camera-led transitions (v2). Each one has three parts, in frames relative to the join `at` (t = 0):
//   pre-roll  (t < 0)  : scene A alone, the camera starts moving and speeds up (ease-in),
//   switch    (t ~ 0)  : A hands over to B at the speed peak, hidden by blur, light or a matched object,
//   post-roll (t > 0)  : scene B alone, the same move slows down (ease-out).
// Speeds match across the switch: A covers `a` of the move in `pre` frames and B the rest in `post`, with
// a / pre = (1 - a) / post, so the velocity never jumps. Where A and B share an object (crack, leaf, jar),
// the move is centred on it so one becomes the other.
const H = 1080;
type Layers = {A: React.ReactNode; B: React.ReactNode};

const layer = (node: React.ReactNode, style: React.CSSProperties) => (
  <AbsoluteFill style={{...style, willChange: 'transform'}}>{node}</AbsoluteFill>
);
const glow = (x: number, y: number, r: number, color: string, alpha: number, blur = 40) => (
  <div
    style={{
      position: 'absolute', left: x - r, top: y - r, width: 2 * r, height: 2 * r, borderRadius: '50%',
      background: `radial-gradient(circle, ${color} 0%, ${color}00 70%)`, opacity: clamp(alpha),
      mixBlendMode: 'screen', filter: `blur(${blur}px)`,
    }}
  />
);
// soft horizontal or vertical light bar (seam light for the pans)
const bar = (pos: number, vertical: boolean, thick: number, color: string, alpha: number) => (
  <div
    style={{
      position: 'absolute', ...(vertical ? {left: pos - thick / 2, top: 0, width: thick, height: H} : {top: pos - thick / 2, left: 0, height: thick, width: W}),
      background: `linear-gradient(${vertical ? '90deg' : '180deg'}, ${color}00, ${color} 50%, ${color}00)`,
      opacity: clamp(alpha), mixBlendMode: 'screen', filter: 'blur(18px)',
    }}
  />
);

// Ramps. rin: 0 -> 1 over the pre-roll (ease-in, ends at full speed). rout: 0 -> 1 over the post-roll (starts at full speed).
const rin = (t: number, pre: number) => easeIn((t + pre) / pre);
const rout = (t: number, post: number) => easeOut(t / post);
// One continuous move 0 -> 1 across the whole window, with its speed peak exactly on the switch (t = 0).
const move = (t: number, pre: number, post: number) => {
  const a = pre / (pre + post);
  return t < 0 ? a * rin(t, pre) : a + (1 - a) * rout(t, post);
};
// cross-fade weight of B over t in [-w, w]
const xf = (t: number, w: number) => s((t + w) / (2 * w));
// zoom a rotated 16:9 layer needs so its corners stay outside the frame (rotation about the centre)
const cover = (deg: number) => {
  const r = (Math.abs(deg) * Math.PI) / 180;
  return Math.abs(Math.cos(r)) + (W / H) * Math.abs(Math.sin(r));
};

export type TransitionSpec = {at: number; pre: number; post: number; kind: TransitionKind};

const Frame: React.FC<{kind: TransitionKind; t: number; pre: number; post: number} & Layers> = ({kind, t, pre, post, A, B}) => {
  switch (kind) {
    case 'flyThroughCrack': {
      // Push into the glowing crack of scene 1 (it sits at 50 % / 55 %), fly through a flare of light and
      // come out of the same crack in scene 2 (50 % / 52 %), still moving forward and slowing down.
      const Z = Math.log(3.2);
      const la = Z * rin(t, pre);
      const lb = Z * (post / pre) * (1 - rout(t, post));
      const k = xf(t, 4);
      const flare = Math.exp(-((t / 5) ** 2));
      return (
        <AbsoluteFill style={{background: C.sage}}>
          {t < 6 && layer(A, {transform: `scale(${Math.exp(la)})`, transformOrigin: '50% 55%', opacity: 1 - k, filter: `brightness(${1 + 0.35 * rin(t, pre)})`})}
          {t > -6 && layer(B, {transform: `scale(${Math.exp(lb)})`, transformOrigin: '50% 52%', opacity: k, filter: `brightness(${1 + 0.35 * (1 - rout(t, post))})`})}
          {glow(W * 0.5, H * 0.54, lerp(120, 1400, flare), C.gold, 0.55 * flare, 50)}
          {glow(W * 0.5, H * 0.54, lerp(80, 900, flare), C.lime, 0.75 * flare, 40)}
        </AbsoluteFill>
      );
    }
    case 'glowMorph': {
      // The gel (49 % / 55 %) starts to glow and the camera leans in; the glow swells over the frame, then
      // drifts up and condenses into the soft moon of scene 3 (80 % / 25 %) while the camera settles back.
      const p = move(t, pre, post);
      const za = Math.exp(Math.log(1.22) * rin(t, pre));
      const zb = Math.exp(Math.log(1.22) * (post / pre) * (1 - rout(t, post)));
      const k = xf(t, 5);
      const path = s((t + 6) / 20);
      const gx = lerp(W * 0.49, W * 0.8, path);
      const gy = lerp(H * 0.55, H * 0.25, path);
      const r = t < 0 ? lerp(160, 1250, easeIn((t + pre) / pre)) : lerp(1250, 240, easeOut(t / post));
      const alpha = t < 0 ? 0.95 * easeIn((t + pre) / pre) : 0.95 * (1 - easeOut(t / post));
      return (
        <AbsoluteFill style={{background: C.sage}}>
          {t < 6 && layer(A, {transform: `scale(${za})`, transformOrigin: '49% 55%', opacity: 1 - k})}
          {t > -6 && layer(B, {transform: `scale(${zb})`, transformOrigin: '80% 25%', opacity: k})}
          {glow(gx, gy, r, C.lime, alpha * 0.8, 60)}
          {glow(gx, gy, r * 0.55, '#F4FFE6', alpha * (0.5 + 0.5 * (1 - p)), 40)}
        </AbsoluteFill>
      );
    }
    case 'pushWindow': {
      // The camera drives into the middle aloe leaf of scene 3 (63 % / 70 %) and a vertical gap of light
      // opens in the centre; scene 4 pushes through the gap toward us (its leaf already centred) and the
      // gap widens to full frame. One direction: forward.
      const za = Math.exp(Math.log(1.9) * rin(t, pre));
      const open = s((t + 6) / 12); // gap fully open by t = +6, when A runs out of frames
      const zb = Math.exp(Math.log(1.35) * (1 - rout(t + 6, post + 6)));
      const half = (W / 2) * open;
      const edge = Math.sin(Math.PI * open);
      return (
        <AbsoluteFill style={{background: C.sage}}>
          {t < 7 && layer(A, {transform: `scale(${za})`, transformOrigin: '63% 70%', filter: `brightness(${1 - 0.15 * open})`})}
          {t > -7 && (
            <AbsoluteFill style={{clipPath: `inset(0px ${W / 2 - half}px 0px ${W / 2 - half}px)`}}>
              {layer(B, {transform: `scale(${zb})`, transformOrigin: '50% 45%'})}
            </AbsoluteFill>
          )}
          {t > -7 && t < 7 && bar(W / 2 - half, true, 140, '#E9FFD0', 0.9 * edge)}
          {t > -7 && t < 7 && bar(W / 2 + half, true, 140, '#E9FFD0', 0.9 * edge)}
        </AbsoluteFill>
      );
    }
    case 'whipPan': {
      // Whip-pan to the left on one continuous film strip: scene 5 rides in right behind scene 4, so there is
      // never a gap; the speed peaks on the seam, which carries a cold ice light leak.
      const d = W * move(t, pre, post);
      const seam = W - d;
      const peak = Math.exp(-((t / 4) ** 2));
      return (
        <AbsoluteFill style={{background: C.sage}}>
          {seam > 0 && layer(A, {transform: `translateX(${-d}px)`})}
          {seam < W && layer(B, {transform: `translateX(${seam}px)`})}
          {bar(seam, true, 260, C.ice, 0.85 * peak)}
          {glow(seam, H * 0.45, 700, C.ice, 0.45 * peak, 60)}
        </AbsoluteFill>
      );
    }
    case 'tiltOrbit': {
      // The camera tilts down and arcs over the frosted leaf onto the jar: both scenes sit on one curved
      // vertical strip (A leaves at the top tipping away, B rises from below tipping toward us), with a band
      // of mist on the seam.
      const p = move(t, pre, post);
      const d = H * p;
      const seam = H - d;
      const peak = Math.exp(-((t / 5) ** 2));
      const tiltA = 26 * p;
      const tiltB = -26 * (1 - p);
      // px of soft overlap between the two plates; shrinks to 0 as B settles so B ends exactly in place
      const FEATHER = 240 * Math.min(1, 3 * (1 - p));
      return (
        <AbsoluteFill style={{background: C.sageLight, perspective: 1300, perspectiveOrigin: `50% ${clamp(seam / H, 0, 1) * 100}%`}}>
          {seam > -40 && layer(A, {
            transform: `translateY(${-d}px) rotateX(${tiltA}deg) scale(1.18)`, transformOrigin: '50% 100%',
            WebkitMaskImage: `linear-gradient(to bottom, #000 0%, #000 ${100 - 22}%, transparent 100%)`,
          })}
          {seam < H + 40 && layer(B, {
            transform: `translateY(${seam - FEATHER}px) rotateX(${tiltB}deg) scale(1.18)`, transformOrigin: '50% 0%',
            WebkitMaskImage: `linear-gradient(to bottom, transparent 0px, #000 ${FEATHER}px, #000 100%)`,
          })}
          {bar(seam - FEATHER / 2, false, 520, '#EEF6E8', 0.55 * peak)}
        </AbsoluteFill>
      );
    }
    case 'whipSpin': {
      // Clockwise whip-spin around the jar: scene 6 spins up around its jar (60 % / 50 %), the cut sits on the
      // fastest frame under a lime flash, and scene 7 spins down around its own jar (35 % / 50 %). Each jar is
      // slid to the frame centre, the spin turns about the centre, so the jar keeps its place across the cut.
      const angA = 45 * rin(t, pre);
      const angB = -45 * (post / pre) * (1 - rout(t, post));
      const zA = (1 + 0.12 * rin(t, pre)) * cover(angA);
      const zB = (1 + 0.12 * (1 - rout(t, post))) * cover(angB);
      // slide each jar to the frame centre while spinning, so A's jar hands over to B's jar
      const ax = -0.1 * W * rin(t, pre);
      const bx = 0.15 * W * (1 - rout(t, post));
      const flash = Math.exp(-((t / 2.2) ** 2));
      return (
        <AbsoluteFill style={{background: C.sage}}>
          {t < 0
            ? layer(A, {transform: `rotate(${angA}deg) scale(${zA}) translateX(${ax}px)`})
            : layer(B, {transform: `rotate(${angB}deg) scale(${zB}) translateX(${bx}px)`})}
          {glow(W * 0.5, H * 0.5, 900, C.lime, 0.5 * flash, 60)}
          {glow(W * 0.5, H * 0.5, 500, '#F4FFE6', 0.6 * flash, 40)}
        </AbsoluteFill>
      );
    }
    case 'carryThrough': {
      // Match dissolve on the jar: scene 7's jar and the end-card jar are lined up (same place, same size),
      // so the jar holds still while the wet slate turns into the clean end-card set around it. A warm gold
      // leak sweeps across and both plates share one gentle camera push.
      const k = xf(t, 6);
      const bump = 1 + 0.04 * Math.sin(Math.PI * clamp((t + pre) / (pre + post)));
      const settle = rout(t + 6, post + 6);
      const bAlign = `translate(${lerp(0.025 * W, 0, settle)}px, 0px) scale(${lerp(1.08, 1, settle)})`;
      const sweep = (t + pre) / (pre + post);
      const leak = Math.sin(Math.PI * clamp(sweep));
      return (
        <AbsoluteFill style={{background: C.sage}}>
          <AbsoluteFill style={{transform: `scale(${bump})`, transformOrigin: '34% 58%'}}>
            {t < 7 && layer(A, {opacity: 1 - k})}
            {t > -7 && layer(B, {transform: bAlign, transformOrigin: '33% 58%', opacity: k})}
          </AbsoluteFill>
          {glow(lerp(-W * 0.15, W * 1.15, sweep), H * 0.45, 700, C.gold, 0.7 * leak, 60)}
          {glow(lerp(-W * 0.05, W * 1.05, sweep), H * 0.55, 380, '#FFE9C4', 0.45 * leak, 40)}
        </AbsoluteFill>
      );
    }
  }
};

// 180-degree shutter: average N sub-frames spread over half a frame (progressive-opacity stacking).
// `t` = frames from the join (fractional for sub-frames).
export const Transition: React.FC<{kind: TransitionKind; t: number; pre: number; post: number; samples?: number} & Layers> = ({
  kind, t, pre, post, A, B, samples = 8,
}) => {
  const subs = Array.from({length: samples}, (_, i) => t + (i / (samples - 1) - 0.5) * 0.5);
  return (
    <AbsoluteFill style={{background: C.sage}}>
      {subs.map((ts, i) => (
        <AbsoluteFill key={i} style={{opacity: 1 / (i + 1)}}>
          <Frame kind={kind} t={clamp(ts, -pre, post)} pre={pre} post={post} A={A} B={B} />
        </AbsoluteFill>
      ))}
    </AbsoluteFill>
  );
};
