import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, H, W} from '../theme';
import {clamp, s} from './ease';

// Glow-word reveal: each word blurs up into place; the newest word carries a warm gold glow
// that cools down over ~14 frames. Exit is a soft blur-fade.
export const GlowLine: React.FC<{text: string; from: number; to: number; x: number; y: number; size?: number; font?: string}> = ({
  text, from, to, x, y, size = 58, font = 'Playfair Display',
}) => {
  const f = useCurrentFrame();
  if (f < from || f > to) return null;
  const words = text.split(' ');
  const exit = s((f - (to - 14)) / 14);
  return (
    <div
      style={{
        position: 'absolute', left: x * W, top: y * H, transform: 'translate(-50%, -50%)', whiteSpace: 'nowrap',
        fontFamily: font, fontSize: size, color: C.green, letterSpacing: '0.02em', opacity: 1 - exit,
        filter: `blur(${exit * 8}px)`,
      }}
    >
      {words.map((w, i) => {
        const t0 = from + i * 7;
        const p = s((f - t0) / 12);
        const heat = clamp(1 - (f - t0 - 6) / 16);
        return (
          <span
            key={i}
            style={{
              display: 'inline-block', marginRight: i < words.length - 1 ? '0.28em' : 0, opacity: p,
              transform: `translateY(${(1 - p) * 16}px)`, filter: `blur(${(1 - p) * 10}px)`,
              textShadow: `0 0 ${10 + 24 * heat}px rgba(255,255,240,${0.55 + 0.4 * heat}), 0 0 ${50 * heat}px rgba(212,162,76,${0.55 * heat})`,
            }}
          >
            {w}
          </span>
        );
      })}
    </div>
  );
};
