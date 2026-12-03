import React from 'react';
import {MONO, SANS, Tone} from './theme';

/** Chapter chip, top-left. Tells the viewer where we are in the 5-step plan. */
export const Hud: React.FC<{tone: Tone; n: number; name: string; o: number}> = ({tone, n, name, o}) => {
  if (o <= 0) return null;
  return (
    <div
      style={{
        position: 'absolute',
        left: 52,
        top: 42,
        opacity: o,
        transform: `translateY(${(1 - o) * -16}px)`,
        display: 'flex',
        alignItems: 'center',
        gap: 16,
        padding: '11px 22px 11px 12px',
        borderRadius: 999,
        background: tone.chipFill,
        border: `1.5px solid ${tone.cardBorder}`,
        boxShadow: tone.dark ? 'inset 0 1px 0 rgba(255,255,255,0.3), 0 12px 30px -10px rgba(0,0,0,0.5)' : 'inset 0 1px 0 #fff, 0 10px 26px -8px rgba(60,20,120,0.22)',
      }}
    >
      <div style={{fontFamily: MONO, fontWeight: 700, fontSize: 19, letterSpacing: '0.04em', padding: '7px 14px', borderRadius: 999, backgroundImage: tone.accent, color: tone.accentInk}}>{n ? `STEP ${n}/5` : 'PLAN'}</div>
      <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 21, letterSpacing: '0.06em', color: tone.ink}}>{name}</div>
      {n ? (
        <div style={{display: 'flex', gap: 6, marginLeft: 2}}>
          {[1, 2, 3, 4, 5].map((k) => (
            <div key={k} style={{width: k === n ? 22 : 8, height: 8, borderRadius: 4, background: k <= n ? tone.accentSolid : tone.faint}} />
          ))}
        </div>
      ) : null}
    </div>
  );
};
