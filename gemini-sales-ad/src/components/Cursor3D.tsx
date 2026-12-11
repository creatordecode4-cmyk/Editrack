import React from 'react';
import {C, FONT} from '../theme';
import {clamp, easeOutCubic} from '../lib';

// "Gemini pointer": a creative cursor built in code (vector, so it stays crisp at any scale).
// White glass body with a four-colour Gemini rim, inner highlight, soft blue glow, a four-colour
// comet trail while moving, a "You" tag (multiplayer-cursor style) and a sparkle burst on click.
// Positioned by its tip. `squash` scales around the tip, `lift` moves the shadow (hover vs pressed).

const S = 4; // 24-unit path -> 96 px box
const TIP = {x: 2.2 * S, y: 2 * S};
const ARROW = 'M2.2 2 L2.2 19.6 L6.9 15.3 L10.2 22.4 L13.5 20.9 L10.3 13.9 L16.9 13.9 Z';

const COLS = [C.blue, C.green, C.yellow, C.red];

const Star: React.FC<{size: number; color: string}> = ({size, color}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={{display: 'block', overflow: 'visible'}}>
    <path d="M12 0 C12.8 7.2 16.8 11.2 24 12 C16.8 12.8 12.8 16.8 12 24 C11.2 16.8 7.2 12.8 0 12 C7.2 11.2 11.2 7.2 12 0 Z" fill={color} style={{filter: `drop-shadow(0 0 4px ${color})`}} />
  </svg>
);

export const Cursor3D: React.FC<{
  x: number;
  y: number;
  squash?: number;
  lift?: number;
  opacity?: number;
  trail?: {x: number; y: number}[];
  burst?: number; // 0..1 progress of the click burst, outside = none
  tag?: string;
  tagOpacity?: number;
}> = ({x, y, squash = 1, lift = 1, opacity = 1, trail = [], burst = -1, tag = 'You', tagOpacity = 1}) => {
  // comet trail: tapered four-colour segments behind the cursor body
  const pts = [{x, y}, ...trail].map((p) => ({x: p.x + 14, y: p.y + 30}));
  const segs: React.ReactNode[] = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const k = 1 - i / (pts.length - 1);
    segs.push(
      <line
        key={i}
        x1={pts[i].x}
        y1={pts[i].y}
        x2={pts[i + 1].x}
        y2={pts[i + 1].y}
        stroke={COLS[i % 4]}
        strokeWidth={2 + 14 * k}
        strokeLinecap="round"
        opacity={0.75 * k}
      />,
    );
  }

  return (
    <div style={{position: 'absolute', inset: 0, opacity, pointerEvents: 'none'}}>
      {segs.length ? (
        <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', filter: 'blur(3px)'}}>
          {segs}
        </svg>
      ) : null}

      {/* click burst: 8 small four-colour sparkles fly out from the tip */}
      {burst >= 0 && burst < 1
        ? Array.from({length: 8}).map((_, i) => {
            const a = (i / 8) * Math.PI * 2 + 0.3;
            const e = easeOutCubic(burst);
            const r = 22 + 110 * e;
            const sz = (i % 2 ? 22 : 32) * (1 - 0.6 * burst);
            return (
              <div
                key={i}
                style={{
                  position: 'absolute',
                  left: x + Math.cos(a) * r - sz / 2,
                  top: y + Math.sin(a) * r - sz / 2,
                  opacity: clamp(1 - burst * 1.1),
                  transform: `rotate(${burst * 90}deg)`,
                }}
              >
                <Star size={sz} color={COLS[i % 4]} />
              </div>
            );
          })
        : null}

      <div
        style={{
          position: 'absolute',
          left: x - TIP.x,
          top: y - TIP.y,
          width: 24 * S,
          height: 24 * S,
          transformOrigin: `${TIP.x}px ${TIP.y}px`,
          transform: `scale(${squash})`,
          filter: `drop-shadow(${3 + 7 * lift}px ${6 + 12 * lift}px ${5 + 9 * lift}px rgba(0,0,0,${0.55 - 0.15 * lift})) drop-shadow(0 0 14px rgba(66,133,244,0.55))`,
        }}
      >
        <svg width={24 * S} height={24 * S} viewBox="0 0 24 24" style={{overflow: 'visible'}}>
          <defs>
            <linearGradient id="cur-rim" x1="2" y1="2" x2="17" y2="22" gradientUnits="userSpaceOnUse">
              <stop offset="0" stopColor={C.blue} />
              <stop offset="0.38" stopColor={C.green} />
              <stop offset="0.66" stopColor={C.yellow} />
              <stop offset="1" stopColor={C.red} />
            </linearGradient>
            <linearGradient id="cur-body" x1="2" y1="2" x2="14" y2="22" gradientUnits="userSpaceOnUse">
              <stop offset="0" stopColor="#FFFFFF" />
              <stop offset="0.55" stopColor="#EAF1FF" />
              <stop offset="1" stopColor="#C9D8F5" />
            </linearGradient>
          </defs>
          {/* gradient rim (under the body so it reads as a glowing edge) */}
          <path d={ARROW} fill="none" stroke="url(#cur-rim)" strokeWidth={2.6} strokeLinejoin="round" />
          <path d={ARROW} fill="url(#cur-body)" stroke="rgba(255,255,255,0.9)" strokeWidth={0.6} strokeLinejoin="round" />
          {/* glass highlight along the left edge (key light top-left) */}
          <path d="M3.6 5 L3.6 15.6 L6.2 13.3" fill="none" stroke="#fff" strokeWidth={0.9} strokeLinecap="round" opacity={0.95} />
          {/* tiny sparkle set into the body */}
          <path d="M8.4 9.2 C8.6 10.6 9.4 11.4 10.8 11.6 C9.4 11.8 8.6 12.6 8.4 14 C8.2 12.6 7.4 11.8 6 11.6 C7.4 11.4 8.2 10.6 8.4 9.2 Z" fill="url(#cur-rim)" />
        </svg>
      </div>

      {/* multiplayer-style tag */}
      {tag && tagOpacity > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            left: x + 58,
            top: y + 60,
            opacity: tagOpacity,
            height: 46,
            padding: '0 18px',
            borderRadius: 23,
            background: 'linear-gradient(90deg, #4285F4, #3367D6)',
            border: '1px solid rgba(255,255,255,0.5)',
            boxShadow: '0 8px 18px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.45)',
            display: 'flex',
            alignItems: 'center',
            fontFamily: FONT,
            fontWeight: 600,
            fontSize: 28,
            color: '#fff',
            transformOrigin: '-58px -60px',
            transform: `scale(${(0.6 + 0.4 * tagOpacity) * (0.9 + 0.1 * squash)})`,
          }}
        >
          {tag}
        </div>
      ) : null}
    </div>
  );
};
