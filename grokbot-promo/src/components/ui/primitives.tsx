import React from 'react';
import { Img, staticFile } from 'remotion';
import { ACCENT, colors, fonts, LOGO_SRC, radius, shadow, type, withAlpha } from '../../theme';
import { clamp, easeOutCubic } from '../../lib/anim';

/** SVG filter defs used across the film. Mount ONCE at the root. */
export const FxDefs: React.FC = () => {
  const h = ACCENT.replace('#', '');
  const n = parseInt(h, 16);
  const r = ((n >> 16) & 255) / 255;
  const g = ((n >> 8) & 255) / 255;
  const b = (n & 255) / 255;
  return (
    <svg width={0} height={0} style={{ position: 'absolute' }}>
      <defs>
        {/* white RGBA mask -> ACCENT (the 3D renders' accent pass) */}
        <filter id="accentTint" colorInterpolationFilters="sRGB">
          <feColorMatrix type="matrix" values={`${r} 0 0 0 0  0 ${g} 0 0 0  0 0 ${b} 0 0  0 0 0 1 0`} />
        </filter>
        {/* /text-pixelate mosaic: sample one pixel per S x S tile, then grow it to a block */}
        {[8, 4, 2].map((S) => (
          <filter key={S} id={`pix${S}`} x="0" y="0" width="100%" height="100%">
            <feFlood x={S / 2} y={S / 2} width={1} height={1} />
            <feComposite width={S} height={S} />
            <feTile result="tiles" />
            <feComposite in="SourceGraphic" in2="tiles" operator="in" />
            <feMorphology operator="dilate" radius={S / 2} />
          </filter>
        ))}
      </defs>
    </svg>
  );
};

/** 30% layer: glass card. No backdrop-filter (tiles under 3D moves); depth comes from fill + border + shadow. */
export const GlassCard: React.FC<{
  w: number;
  h: number;
  r?: number;
  style?: React.CSSProperties;
  active?: number; // 0..1 accent border glow (active state)
  children?: React.ReactNode;
}> = ({ w, h, r = radius.card, style, active = 0, children }) => (
  <div
    style={{
      position: 'absolute',
      width: w,
      height: h,
      borderRadius: r,
      background: `linear-gradient(180deg, ${colors.glassFillStrong} 0%, ${colors.glassFill} 38%, rgba(255,255,255,0.035) 100%), ${withAlpha(colors.bgDeep, 0.72)}`,
      border: `1px solid ${active > 0 ? withAlpha(ACCENT, 0.25 + 0.5 * active) : colors.glassBorder}`,
      boxShadow: `${shadow.card}${active > 0 ? `, 0 0 ${40 * active}px ${withAlpha(ACCENT, 0.35 * active)}` : ''}`,
      overflow: 'hidden',
      boxSizing: 'border-box',
      ...style,
    }}
  >
    {/* top sheen: the strip highlight */}
    <div
      style={{
        position: 'absolute',
        inset: 0,
        borderRadius: r,
        background: 'linear-gradient(180deg, rgba(255,255,255,0.10) 0%, rgba(255,255,255,0) 22%)',
        pointerEvents: 'none',
      }}
    />
    {children}
  </div>
);

export const LabelChip: React.FC<{ text: string; dot?: boolean; style?: React.CSSProperties; size?: number }> = ({
  text,
  dot = true,
  style,
  size = type.uiSmall,
}) => (
  <div
    style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: size * 0.6,
      padding: `${size * 0.5}px ${size * 1}px`,
      borderRadius: radius.pill,
      background: colors.glassFillStrong,
      border: `1px solid ${colors.glassBorder}`,
      color: colors.text,
      fontFamily: fonts.sans,
      fontWeight: 600,
      fontSize: size,
      letterSpacing: '-0.01em',
      whiteSpace: 'nowrap',
      ...style,
    }}
  >
    {dot && <span style={{ width: size * 0.55, height: size * 0.55, borderRadius: 99, background: ACCENT, boxShadow: `0 0 10px ${ACCENT}` }} />}
    {text}
  </div>
);

/** Progress tick: ring fills, then a check pops in ACCENT. p = 0..1 */
export const ProgressTick: React.FC<{ p: number; size?: number; style?: React.CSSProperties }> = ({ p, size = 28, style }) => {
  const ring = clamp(p / 0.8);
  const done = clamp((p - 0.8) / 0.2);
  const c = 2 * Math.PI * (size / 2 - 2);
  return (
    <svg width={size} height={size} style={style} viewBox={`0 0 ${size} ${size}`}>
      <circle cx={size / 2} cy={size / 2} r={size / 2 - 2} fill="none" stroke="rgba(255,255,255,0.15)" strokeWidth={2} />
      <circle
        cx={size / 2}
        cy={size / 2}
        r={size / 2 - 2}
        fill={done > 0 ? withAlpha(ACCENT, 0.9 * done) : 'none'}
        stroke={ACCENT}
        strokeWidth={2}
        strokeDasharray={c}
        strokeDashoffset={c * (1 - ring)}
        transform={`rotate(-90 ${size / 2} ${size / 2})`}
        strokeLinecap="round"
      />
      {done > 0 && (
        <path
          d={`M ${size * 0.3} ${size * 0.52} L ${size * 0.44} ${size * 0.66} L ${size * 0.72} ${size * 0.36}`}
          fill="none"
          stroke={colors.bg}
          strokeWidth={2.4}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeDasharray={30}
          strokeDashoffset={30 * (1 - easeOutCubic(done))}
        />
      )}
    </svg>
  );
};

/** Accent pointer cursor with motion streak and click ripple. */
export const Cursor: React.FC<{
  x: number;
  y: number;
  trail?: { x: number; y: number }[]; // previous positions (newest first) for the streak
  click?: number; // 0..1 progress of a click (ripple + press)
  size?: number;
}> = ({ x, y, trail = [], click = 0, size = 30 }) => {
  const press = click > 0 && click < 1 ? 1 - 0.12 * Math.sin(Math.PI * clamp(click * 3)) : 1;
  return (
    <>
      {trail.length > 1 && (
        <svg width={1920} height={1080} style={{ position: 'absolute', left: 0, top: 0, overflow: 'visible' }}>
          <polyline
            points={[{ x, y }, ...trail].map((p) => `${p.x + 4},${p.y + 4}`).join(' ')}
            fill="none"
            stroke={withAlpha(ACCENT, 0.55)}
            strokeWidth={size * 0.35}
            strokeLinecap="round"
            strokeLinejoin="round"
            style={{ filter: `blur(3px)` }}
          />
        </svg>
      )}
      {click > 0 && click < 1 && (
        <div
          style={{
            position: 'absolute',
            left: x - 40 * easeOutCubic(click),
            top: y - 40 * easeOutCubic(click),
            width: 80 * easeOutCubic(click),
            height: 80 * easeOutCubic(click),
            borderRadius: 999,
            border: `2px solid ${withAlpha(ACCENT, 1 - click)}`,
          }}
        />
      )}
      <svg
        width={size}
        height={size * 1.3}
        viewBox="0 0 24 31"
        style={{ position: 'absolute', left: x, top: y, transform: `scale(${press})`, transformOrigin: '0 0', filter: `drop-shadow(0 0 8px ${withAlpha(ACCENT, 0.8)})` }}
      >
        <path d="M2 2 L2 25 L8.5 19 L13 29 L17 27.2 L12.6 17.6 L21.5 17.2 Z" fill={ACCENT} stroke="#FFFFFF" strokeWidth={1.6} strokeLinejoin="round" />
      </svg>
    </>
  );
};

/** Stylised fingertip (no real person): a soft frosted capsule entering from the lower right at
 *  an angle, fading out along its length, with a contact glow when pressing. (x, y) = the tip. */
export const Finger: React.FC<{ x: number; y: number; press?: number; scale?: number; angle?: number }> = ({ x, y, press = 0, scale = 1, angle = -28 }) => {
  const w = 96 * scale;
  const h = 340 * scale;
  return (
    <div
      style={{
        position: 'absolute',
        left: x - w / 2,
        top: y - 10 * scale,
        width: w,
        height: h,
        transformOrigin: `50% ${10 * scale}px`,
        transform: `rotate(${angle}deg) translateY(${-6 * press * scale}px) scale(${1 - 0.04 * press})`,
      }}
    >
      <div
        style={{
          position: 'absolute',
          inset: 0,
          borderRadius: `${w / 2}px ${w / 2}px ${w / 3}px ${w / 3}px`,
          background: 'linear-gradient(90deg, #9EA4B1 0%, #E9ECF2 38%, #F7F8FB 55%, #B9BECA 100%)',
          WebkitMaskImage: 'linear-gradient(180deg, #000 0%, #000 35%, rgba(0,0,0,0) 92%)',
          maskImage: 'linear-gradient(180deg, #000 0%, #000 35%, rgba(0,0,0,0) 92%)',
          boxShadow: '0 30px 60px rgba(0,0,0,0.5)',
        }}
      />
      {/* nail highlight */}
      <div style={{ position: 'absolute', left: w * 0.2, top: h * 0.035, width: w * 0.6, height: h * 0.2, borderRadius: w * 0.3, background: 'linear-gradient(180deg, rgba(255,255,255,0.85), rgba(255,255,255,0.25))' }} />
    </div>
  );
};

/** One 3D render layer: beauty image + ACCENT-tinted mask (+ glow). `lit` 0..1 scales the accent pass. */
export const AccentImg: React.FC<{
  beauty: string;
  mask?: string;
  lit?: number;
  glow?: number; // glow radius px
  style?: React.CSSProperties;
}> = ({ beauty, mask, lit = 1, glow = 18, style }) => (
  <div style={{ position: 'absolute', ...style }}>
    <Img src={staticFile(beauty)} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }} />
    {mask && lit > 0 && (
      <>
        <Img
          src={staticFile(mask)}
          style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', filter: `url(#accentTint) blur(${glow * 2.2}px)`, opacity: 0.55 * lit, mixBlendMode: 'screen' }}
        />
        <Img
          src={staticFile(mask)}
          style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', filter: `url(#accentTint) blur(${glow * 0.5}px)`, opacity: 0.7 * lit, mixBlendMode: 'screen' }}
        />
        <Img
          src={staticFile(mask)}
          style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', filter: 'url(#accentTint)', opacity: lit, mixBlendMode: 'screen' }}
        />
      </>
    )}
  </div>
);

/** End-card logo. Until the official logo is supplied the slot is empty in final renders,
 *  and a dashed placeholder shows only when `preview` is true. */
export const LogoSlot: React.FC<{ size: number; preview?: boolean; style?: React.CSSProperties }> = ({ size, preview = false, style }) => {
  if (LOGO_SRC) {
    return <Img src={staticFile(LOGO_SRC)} style={{ position: 'absolute', width: size, height: size, objectFit: 'contain', ...style }} />;
  }
  if (!preview) return null;
  return (
    <div
      style={{
        position: 'absolute',
        width: size,
        height: size * 0.5,
        border: '2px dashed rgba(255,255,255,0.35)',
        borderRadius: radius.card,
        color: 'rgba(255,255,255,0.45)',
        fontFamily: fonts.mono,
        fontSize: 18,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        ...style,
      }}
    >
      LOGO (official asset pending)
    </div>
  );
};

/** CTA pill: ACCENT fill, dark text. */
export const CtaPill: React.FC<{ text: string; style?: React.CSSProperties; scale?: number }> = ({ text, style, scale = 1 }) => (
  <div
    style={{
      position: 'absolute',
      padding: '18px 38px',
      borderRadius: radius.pill,
      background: ACCENT,
      color: colors.bg,
      fontFamily: fonts.sans,
      fontWeight: 700,
      fontSize: 26,
      letterSpacing: '-0.01em',
      boxShadow: `0 0 40px ${withAlpha(ACCENT, 0.45)}, 0 12px 30px rgba(0,0,0,0.5)`,
      transform: `translate(-50%, -50%) scale(${scale})`,
      whiteSpace: 'nowrap',
      ...style,
    }}
  >
    {text}
  </div>
);
