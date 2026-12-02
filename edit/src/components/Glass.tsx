import React from 'react';
import {C, R, SHADOW} from '../theme';

type GlassProps = {
  style?: React.CSSProperties;
  children?: React.ReactNode;
  radius?: number;
  tone?: 'glass' | 'strong' | 'violet' | 'navy';
  blur?: boolean;
  shadow?: keyof typeof SHADOW | 'none';
  pad?: number | string;
};

/** Frosted white glass card: translucent fill, thin white border, violet-tinted floating shadow. */
export const Glass: React.FC<GlassProps> = ({style, children, radius = R.card, tone = 'glass', blur = true, shadow = 'card', pad = 44}) => {
  const fill =
    tone === 'violet'
      ? `linear-gradient(155deg, #8A63FF 0%, ${C.violet} 48%, ${C.violetDeep} 100%)`
      : tone === 'navy'
        ? 'linear-gradient(160deg, #262A66 0%, #171A45 100%)'
        : tone === 'strong'
          ? 'linear-gradient(160deg, rgba(255,255,255,0.94) 0%, rgba(255,255,255,0.78) 100%)'
          : 'linear-gradient(160deg, rgba(255,255,255,0.78) 0%, rgba(255,255,255,0.50) 100%)';
  const dark = tone === 'violet' || tone === 'navy';
  return (
    <div
      style={{
        position: 'relative',
        borderRadius: radius,
        padding: pad,
        background: fill,
        border: dark ? '1.5px solid rgba(255,255,255,0.28)' : `1.5px solid ${C.glassBorder}`,
        boxShadow: `${shadow === 'none' ? '' : (tone === 'violet' ? SHADOW.accent : SHADOW[shadow]) + ', '}inset 0 1.5px 0 rgba(255,255,255,${dark ? 0.35 : 0.95}), inset 0 -1px 0 rgba(120,90,230,0.06)`,
        backdropFilter: blur && !dark ? 'blur(26px) saturate(150%)' : undefined,
        WebkitBackdropFilter: blur && !dark ? 'blur(26px) saturate(150%)' : undefined,
        color: dark ? C.white : C.navy,
        boxSizing: 'border-box',
        ...style,
      }}
    >
      {children}
    </div>
  );
};

/** Small pill chip. */
export const Chip: React.FC<{children: React.ReactNode; tone?: 'glass' | 'violet' | 'navy' | 'mist'; style?: React.CSSProperties; size?: number}> = ({children, tone = 'glass', style, size = 28}) => {
  const bg = tone === 'violet' ? C.violet : tone === 'navy' ? C.navy : tone === 'mist' ? C.violetMist : 'rgba(255,255,255,0.78)';
  const fg = tone === 'violet' || tone === 'navy' ? C.white : tone === 'mist' ? C.violetDeep : C.navy;
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: size * 0.4,
        padding: `${size * 0.42}px ${size * 0.82}px`,
        borderRadius: R.chip,
        background: bg,
        color: fg,
        fontSize: size,
        fontWeight: 700,
        letterSpacing: '-0.01em',
        lineHeight: 1,
        border: tone === 'glass' ? `1.5px solid ${C.glassBorder}` : 'none',
        boxShadow: tone === 'violet' ? SHADOW.accent : SHADOW.chip,
        whiteSpace: 'nowrap',
        ...style,
      }}
    >
      {children}
    </div>
  );
};
