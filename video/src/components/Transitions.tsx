import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {clamp01, smoother, easeInOutCubic, easeOutCubic, C} from '../theme';

export type TKind = 'whip' | 'push' | 'orbit' | 'glow' | 'leak' | 'scale' | 'morph' | 'circle' | 'star' | 'pan' | 'fly' | 'cut';
export const TDUR: Record<TKind, number> = {whip: 16, push: 20, orbit: 22, glow: 18, leak: 24, scale: 16, morph: 22, circle: 26, star: 28, pan: 18, fly: 22, cut: 4};

type Style = React.CSSProperties;

const exitStyle = (k: TKind, p: number): Style => {
  const s = smoother(p);
  switch (k) {
    case 'whip':
      return {transform: `rotate(${80 * s}deg) scale(${1 + 0.25 * s})`, filter: `blur(${Math.sin(Math.PI * p) * 26}px)`, opacity: p < 0.5 ? 1 : 0};
    case 'push': {
      const e = easeInOutCubic(p);
      return {transform: `scale(${1 + 3 * e * e})`, transformOrigin: '50% 42%', filter: `blur(${18 * e}px)`, opacity: 1 - clamp01((p - 0.5) / 0.4)};
    }
    case 'orbit':
      return {transform: `perspective(1400px) translateX(${-620 * s}px) rotateY(${-70 * s}deg)`, opacity: 1 - clamp01((p - 0.35) / 0.55), filter: `blur(${8 * s}px)`};
    case 'glow':
      return {transform: `scale(${1 + 0.08 * s})`, filter: `blur(${30 * s}px) brightness(${1 + 0.9 * s})`, opacity: 1 - clamp01((p - 0.45) / 0.5)};
    case 'leak':
      return {opacity: 1 - s, filter: `blur(${10 * s}px)`, transform: `translateX(${-60 * s}px)`};
    case 'scale': {
      const e = p * p;
      return {transform: `scale(${1 + 2.2 * e})`, filter: `blur(${22 * e}px)`, opacity: 1 - clamp01((p - 0.4) / 0.45)};
    }
    case 'morph':
      return {
        clipPath: `inset(${30 * s}% ${34 * s}% ${30 * s}% ${34 * s}% round ${28 + 20 * s}px)`,
        transform: `scale(${1 - 0.1 * s})`, opacity: 1 - clamp01((p - 0.6) / 0.35),
      };
    case 'star':
      return {transform: `scale(${1 + 0.12 * s})`, filter: `brightness(${1 + 0.5 * s})`};
    case 'pan': {
      const e = p * p;
      return {transform: `translateX(${-1500 * e}px) scale(${1 + 0.2 * e})`, filter: `blur(${Math.min(40, 90 * e)}px)`, opacity: p < 0.5 ? 1 : 0};
    }
    case 'fly': {
      const e = p * p;
      return {transform: `scale(${1 + 1.4 * e})`, filter: `blur(${18 * e}px)`, opacity: 1 - clamp01((p - 0.3) / 0.5)};
    }
    case 'cut': // hard punch-cut (zoom/RGB/flash FX live in ShotCam)
      return {opacity: p < 0.5 ? 1 : 0};
    default:
      return {};
  }
};

const enterStyle = (k: TKind, p: number): Style => {
  const s = smoother(p);
  switch (k) {
    case 'whip':
      return {transform: `rotate(${-80 * (1 - s)}deg) scale(${1.25 - 0.25 * s})`, filter: `blur(${Math.sin(Math.PI * p) * 26}px)`, opacity: p < 0.5 ? 0 : 1};
    case 'push': {
      const e = easeOutCubic(clamp01((p - 0.35) / 0.65));
      return {
        clipPath: `inset(${32 * (1 - e)}% ${30 * (1 - e)}% ${32 * (1 - e)}% ${30 * (1 - e)}% round ${28 + 40 * (1 - e)}px)`,
        transform: `scale(${0.92 + 0.08 * e})`, opacity: p < 0.35 ? 0 : 1,
      };
    }
    case 'orbit':
      return {transform: `perspective(1400px) translateX(${620 * (1 - s)}px) rotateY(${70 * (1 - s)}deg)`, opacity: clamp01(p / 0.5)};
    case 'glow':
      return {transform: `scale(${0.92 + 0.08 * s})`, filter: `blur(${30 * (1 - s)}px) brightness(${1.9 - 0.9 * s})`, opacity: clamp01((p - 0.3) / 0.5)};
    case 'leak':
      return {opacity: s, filter: `blur(${10 * (1 - s)}px)`, transform: `translateX(${60 * (1 - s)}px)`};
    case 'scale':
      return {transform: `scale(${0.7 + 0.3 * s})`, filter: `blur(${16 * (1 - s)}px)`, opacity: clamp01((p - 0.25) / 0.5)};
    case 'morph':
      return {
        clipPath: `inset(${30 * (1 - s)}% ${34 * (1 - s)}% ${30 * (1 - s)}% ${34 * (1 - s)}% round ${28 + 20 * (1 - s)}px)`,
        opacity: clamp01((p - 0.2) / 0.3),
      };
    case 'circle':
      return {clipPath: `circle(${Math.max(0.01, 120 * easeInOutCubic(p))}% at 50% 45%)`};
    case 'star': {
      // four-point star matte grown from the centre
      const R = 160 * easeInOutCubic(p);
      const pts: string[] = [];
      for (let i = 0; i <= 64; i++) {
        const t = (i / 64) * Math.PI * 2;
        const r = R / Math.pow(Math.pow(Math.abs(Math.cos(t)), 0.5) + Math.pow(Math.abs(Math.sin(t)), 0.5), 2);
        pts.push(`${50 + r * Math.cos(t) * 0.5625}% ${45 + r * Math.sin(t)}%`);
      }
      return {clipPath: p >= 1 ? undefined : `polygon(${pts.join(',')})`};
    }
    case 'pan': {
      const e = (1 - p) * (1 - p);
      return {transform: `translateX(${1500 * e}px) scale(${1 + 0.2 * e})`, filter: `blur(${Math.min(40, 90 * e)}px)`, opacity: p < 0.5 ? 0 : 1};
    }
    case 'fly':
      return {
        transform: `perspective(1400px) translateY(${140 * (1 - s)}px) translateZ(${-900 * (1 - s)}px) rotateX(${32 * (1 - s)}deg)`,
        opacity: clamp01((p - 0.2) / 0.4),
      };
    case 'cut':
      return {opacity: p < 0.5 ? 0 : 1};
    default:
      return {};
  }
};

/** Wrap a scene: enter transition over the first D frames, exit over the last D frames. */
export const SceneWrap: React.FC<{len: number; enter?: TKind; exit?: TKind; children: React.ReactNode}> = ({len, enter, exit, children}) => {
  const f = useCurrentFrame();
  let st: Style = {};
  if (enter) {
    const D = TDUR[enter];
    if (f < D) st = enterStyle(enter, f / D);
  }
  if (exit) {
    const D = TDUR[exit];
    if (f > len - D) st = {...st, ...exitStyle(exit, (f - (len - D)) / D)};
  }
  return <AbsoluteFill style={{...st, willChange: 'transform'}}>{children}</AbsoluteFill>;
};

/** Overlays that sit on top of a transition (centred on the cut frame) */
export const TransitionOverlay: React.FC<{kind: TKind; at: number}> = ({kind, at}) => {
  const f = useCurrentFrame();
  const D = TDUR[kind];
  const p = (f - (at - D / 2)) / D;
  if (p < 0 || p > 1) return null;
  const env = Math.sin(Math.PI * p);
  if (kind === 'whip' || kind === 'fly' || kind === 'orbit') {
    const x = (kind === 'orbit' ? 110 : -50) + (kind === 'orbit' ? -150 : 150) * p;
    return (
      <AbsoluteFill style={{mixBlendMode: 'screen', pointerEvents: 'none'}}>
        <div style={{position: 'absolute', left: `${x}%`, top: '-20%', width: '55%', height: '140%', background: `radial-gradient(closest-side, rgba(255,150,90,${0.55 * env}), rgba(255,120,150,${0.25 * env}) 55%, transparent 75%)`, filter: 'blur(50px)', transform: 'rotate(14deg)'}} />
        {kind !== 'orbit' && <AbsoluteFill style={{background: `rgba(255,246,240,${0.25 * env})`}} />}
      </AbsoluteFill>
    );
  }
  if (kind === 'leak') {
    const x = -40 + 160 * p;
    return (
      <AbsoluteFill style={{mixBlendMode: 'screen', pointerEvents: 'none'}}>
        <div style={{position: 'absolute', left: `${x}%`, top: '-30%', width: '70%', height: '160%', background: `radial-gradient(closest-side, rgba(255,140,70,${0.8 * env}), rgba(255,120,150,${0.4 * env}) 50%, transparent 75%)`, filter: 'blur(60px)', transform: 'rotate(18deg)'}} />
        <div style={{position: 'absolute', left: `${x - 25}%`, top: '10%', width: '40%', height: '90%', background: `radial-gradient(closest-side, rgba(255,214,186,${0.7 * env}), transparent 70%)`, filter: 'blur(50px)'}} />
      </AbsoluteFill>
    );
  }
  if (kind === 'glow' || kind === 'push') {
    return <AbsoluteFill style={{pointerEvents: 'none', background: `radial-gradient(circle at 50% 45%, rgba(255,250,246,${0.85 * env}) 0%, rgba(255,176,154,${0.45 * env}) 35%, transparent 70%)`}} />;
  }
  if (kind === 'circle') {
    const r = 120 * easeInOutCubic(p);
    return (
      <AbsoluteFill style={{pointerEvents: 'none'}}>
        <div style={{position: 'absolute', left: '50%', top: '45%', width: `${r * 2 * 22}px`, height: `${r * 2 * 22}px`, transform: 'translate(-50%,-50%)', borderRadius: '50%', border: `6px solid rgba(255,157,126,${env})`, boxShadow: `0 0 60px ${C.accentGlow}, inset 0 0 60px ${C.accentGlow}`}} />
      </AbsoluteFill>
    );
  }
  if (kind === 'star') {
    const sz = 40 + 1900 * easeInOutCubic(p);
    return (
      <AbsoluteFill style={{pointerEvents: 'none', alignItems: 'center', justifyContent: 'center', mixBlendMode: 'screen'}}>
        <div style={{position: 'absolute', left: '20%', top: '5%', width: '60%', height: '90%', background: `radial-gradient(closest-side, rgba(255,190,150,${0.6 * env}), transparent 70%)`, filter: 'blur(40px)'}} />
        <svg width={sz} height={sz} viewBox="-1 -1 2 2" style={{position: 'absolute', left: 960 - sz / 2, top: 486 - sz / 2, filter: 'blur(10px)', opacity: env}}>
          <path d="M0,-1 C0.08,-0.08 0.08,-0.08 1,0 C0.08,0.08 0.08,0.08 0,1 C-0.08,0.08 -0.08,0.08 -1,0 C-0.08,-0.08 -0.08,-0.08 0,-1Z" fill="none" stroke="rgba(255,176,154,0.95)" strokeWidth={0.04} />
        </svg>
      </AbsoluteFill>
    );
  }
  if (kind === 'pan') {
    return <AbsoluteFill style={{pointerEvents: 'none', background: `linear-gradient(90deg, transparent, rgba(255,240,230,${0.4 * env}), transparent)`}} />;
  }
  if (kind === 'scale') {
    return <AbsoluteFill style={{pointerEvents: 'none', background: `rgba(255,246,240,${0.35 * env})`}} />;
  }
  return null;
};
