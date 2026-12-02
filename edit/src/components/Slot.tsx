import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {ASSETS} from '../data/assets';
import {SANS, useT} from '../theme';

/**
 * Image slot. If the PNG for `id` exists in public/assets it is shown; otherwise a slow
 * purple gradient stands in until the creator supplies the image.
 */
export const Slot: React.FC<{id: string; label?: string; style?: React.CSSProperties; radius?: number; hue?: number; fit?: 'cover' | 'contain'; children?: React.ReactNode}> = ({id, label, style, radius = 26, hue = 0, fit = 'cover', children}) => {
  const f = useCurrentFrame();
  const t = useT();
  const file = ASSETS[id];
  const a = 130 + hue + Math.sin(f / 70) * 18;
  return (
    <div style={{position: 'relative', borderRadius: radius, overflow: 'hidden', background: `linear-gradient(${a}deg, #3B1178 0%, #7C3AED 36%, #C45CFF 66%, #F0ABFC 100%)`, ...style}}>
      {file ? (
        <Img src={staticFile(`assets/${file}`)} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: fit}} />
      ) : (
        <>
          <div style={{position: 'absolute', inset: '-30%', background: `radial-gradient(circle at ${52 + Math.sin(f / 55) * 22}% ${40 + Math.cos(f / 48) * 18}%, rgba(255,255,255,0.5) 0%, rgba(255,255,255,0) 42%)`}} />
          <div style={{position: 'absolute', inset: '-30%', background: `radial-gradient(circle at ${28 + Math.cos(f / 62) * 20}% ${80 + Math.sin(f / 50) * 12}%, rgba(20,6,50,0.55) 0%, rgba(20,6,50,0) 46%)`}} />
          {label ? <div style={{position: 'absolute', left: 22, bottom: 18, fontFamily: SANS, fontSize: 20, fontWeight: 500, letterSpacing: '0.2em', textTransform: 'uppercase', color: 'rgba(255,255,255,0.78)'}}>{label}</div> : null}
        </>
      )}
      {children}
      <div style={{position: 'absolute', inset: 0, borderRadius: radius, boxShadow: `inset 0 0 0 1px ${t.dark ? 'rgba(255,255,255,0.2)' : 'rgba(122,34,201,0.2)'}`, pointerEvents: 'none'}} />
    </div>
  );
};
