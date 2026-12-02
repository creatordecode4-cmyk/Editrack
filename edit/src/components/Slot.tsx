import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {C, R} from '../theme';
import {ASSETS} from '../data/assets';

/**
 * Image slot. If the PNG for `id` exists in public/assets it is shown; otherwise a soft
 * animated gradient stands in (the creator supplies the image later).
 */
export const Slot: React.FC<{id: string; label?: string; style?: React.CSSProperties; radius?: number; hue?: number; fit?: 'cover' | 'contain'}> = ({id, label, style, radius = R.slot, hue = 0, fit = 'cover'}) => {
  const f = useCurrentFrame();
  const file = ASSETS[id];
  const a = 120 + hue + Math.sin(f / 70) * 18;
  return (
    <div
      style={{
        position: 'relative',
        borderRadius: radius,
        overflow: 'hidden',
        background: `linear-gradient(${a}deg, #CDBBFF 0%, #EADFFF 34%, #F7D9F3 62%, #C9DDFF 100%)`,
        boxShadow: 'inset 0 0 0 1.5px rgba(255,255,255,0.85)',
        ...style,
      }}
    >
      {file ? (
        <Img src={staticFile(`assets/${file}`)} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: fit}} />
      ) : (
        <>
          <div
            style={{
              position: 'absolute',
              inset: '-30%',
              background: `radial-gradient(circle at ${50 + Math.sin(f / 55) * 22}% ${42 + Math.cos(f / 48) * 18}%, rgba(255,255,255,0.85) 0%, rgba(255,255,255,0) 46%)`,
            }}
          />
          <div
            style={{
              position: 'absolute',
              inset: '-30%',
              background: `radial-gradient(circle at ${30 + Math.cos(f / 62) * 20}% ${78 + Math.sin(f / 50) * 12}%, rgba(122,84,255,0.42) 0%, rgba(122,84,255,0) 44%)`,
            }}
          />
          {label ? (
            <div style={{position: 'absolute', left: 0, right: 0, bottom: 22, textAlign: 'center', fontSize: 22, fontWeight: 700, letterSpacing: '0.08em', textTransform: 'uppercase', color: 'rgba(79,39,201,0.55)'}}>{label}</div>
          ) : null}
        </>
      )}
      <div style={{position: 'absolute', inset: 0, borderRadius: radius, boxShadow: `inset 0 0 0 1.5px rgba(255,255,255,0.8)`, pointerEvents: 'none'}} />
    </div>
  );
};

export const hasAsset = (id: string) => Boolean(ASSETS[id]);
export const _c = C;
