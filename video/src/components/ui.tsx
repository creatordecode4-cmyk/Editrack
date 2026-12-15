import React from 'react';
import {spring, useCurrentFrame, useVideoConfig, interpolate} from 'remotion';
import {C, F, R, glass, darkGlass, clamp01, easeOutCubic, smoother} from '../theme';

/** Spring-in helper. Returns 0..1 (can overshoot slightly) */
export const useIn = (at: number, damping = 15, mass = 0.8) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  return spring({frame: f - at, fps, config: {damping, mass, stiffness: 140}});
};

type AppearProps = {
  at: number; // local frame
  out?: number; // local frame when it exits
  from?: 'up' | 'down' | 'left' | 'right' | 'scale' | 'blur';
  dist?: number;
  style?: React.CSSProperties;
  children: React.ReactNode;
  damping?: number;
};

/** Element entrance: blur + rise/slide + scale, spring. Exit: quick fade/blur. */
export const Appear: React.FC<AppearProps> = ({at, out, from = 'up', dist = 40, style, children, damping = 15}) => {
  const f = useCurrentFrame();
  const p = useIn(at, damping);
  const o = out === undefined ? 0 : clamp01((f - out) / 8);
  if (f < at - 1) return null;
  const inv = 1 - Math.min(p, 1);
  let tx = 0, ty = 0, sc = 1;
  if (from === 'up') ty = dist * inv;
  if (from === 'down') ty = -dist * inv;
  if (from === 'left') tx = -dist * inv * 2;
  if (from === 'right') tx = dist * inv * 2;
  if (from === 'scale') sc = 0.85 + 0.15 * p;
  if (from === 'blur') sc = 1.04 - 0.04 * p;
  const blur = 12 * inv + 10 * o;
  return (
    <div
      style={{
        ...style,
        opacity: clamp01(p * 1.4) * (1 - o),
        transform: `${style?.transform ?? ''} translate(${tx}px, ${ty - o * 14}px) scale(${sc})`,
        filter: blur > 0.3 ? `blur(${blur}px)` : undefined,
      }}
    >
      {children}
    </div>
  );
};

export const Glass: React.FC<{style?: React.CSSProperties; dark?: boolean; alpha?: number; children?: React.ReactNode}> = ({style, dark, alpha, children}) => (
  <div style={{...(dark ? darkGlass(alpha) : glass(alpha)), position: 'relative', overflow: 'hidden', ...style}}>
    {/* sheen */}
    <div
      style={{
        position: 'absolute', inset: 0, borderRadius: 'inherit', pointerEvents: 'none',
        background: dark
          ? 'radial-gradient(120% 80% at 10% 0%, rgba(255,157,126,0.16), transparent 60%)'
          : 'radial-gradient(120% 80% at 10% 0%, rgba(255,255,255,0.55), transparent 55%)',
      }}
    />
    <div style={{position: 'relative', width: '100%', height: '100%'}}>{children}</div>
  </div>
);

export const Pill: React.FC<{children: React.ReactNode; color?: string; bg?: string; size?: number; style?: React.CSSProperties; border?: string}> = ({
  children, color = C.ink, bg = 'rgba(255,255,255,0.75)', size = 30, style, border = '1.5px solid rgba(255,255,255,0.9)',
}) => (
  <div
    style={{
      display: 'inline-flex', alignItems: 'center', gap: size * 0.4, padding: `${size * 0.42}px ${size * 0.85}px`,
      borderRadius: R.pill, background: bg, color, fontFamily: F.sans, fontWeight: 600, fontSize: size,
      border, boxShadow: '0 12px 30px rgba(90,40,35,0.14)', whiteSpace: 'nowrap', ...style,
    }}
  >
    {children}
  </div>
);

/** Signature element: glossy Sora orb */
export const Orb: React.FC<{size: number; style?: React.CSSProperties; pulse?: number; hue?: 'warm' | 'cool'}> = ({size, style, pulse = 0, hue = 'warm'}) => {
  const f = useCurrentFrame();
  const breathe = 1 + Math.sin(f / 18) * 0.025 + pulse * 0.12;
  const grad =
    hue === 'warm'
      ? `radial-gradient(circle at 32% 28%, #FFFFFF 0%, #FFE9DA 10%, ${C.peach} 26%, ${C.orange} 52%, ${C.blue} 100%)`
      : `radial-gradient(circle at 32% 28%, #FFFFFF 0%, #DDEEFF 12%, ${C.sky} 32%, ${C.blue} 70%, #1A2C9E 100%)`;
  return (
    <div style={{position: 'absolute', width: size, height: size, ...style, transform: `${style?.transform ?? ''} scale(${breathe})`}}>
      <div
        style={{
          position: 'absolute', inset: -size * 0.35, borderRadius: '50%',
          background: `radial-gradient(circle, rgba(255,138,61,${0.35 + pulse * 0.4}) 0%, rgba(252,209,186,0.25) 45%, transparent 70%)`,
          filter: `blur(${size * 0.12}px)`,
        }}
      />
      <div
        style={{
          position: 'absolute', inset: 0, borderRadius: '50%', background: grad,
          boxShadow: `inset -${size * 0.08}px -${size * 0.1}px ${size * 0.2}px rgba(110,40,40,0.35), inset ${size * 0.05}px ${size * 0.05}px ${size * 0.1}px rgba(255,255,255,0.6), 0 ${size * 0.15}px ${size * 0.3}px rgba(90,40,35,0.25)`,
        }}
      />
      <div
        style={{
          position: 'absolute', left: '18%', top: '12%', width: '34%', height: '22%', borderRadius: '50%',
          background: 'linear-gradient(180deg, rgba(255,255,255,0.95), rgba(255,255,255,0))', transform: 'rotate(-28deg)',
        }}
      />
    </div>
  );
};

export const Sparkle: React.FC<{size: number; color?: string; style?: React.CSSProperties; spin?: boolean}> = ({size, color = C.accent, style, spin = true}) => {
  const f = useCurrentFrame();
  return (
    <svg width={size} height={size} viewBox="-50 -50 100 100" style={{position: 'absolute', overflow: 'visible', ...style, transform: `${style?.transform ?? ''} rotate(${spin ? f * 1.5 : 0}deg)`}}>
      <defs>
        <filter id="spg" x="-1" y="-1" width="3" height="3">
          <feGaussianBlur stdDeviation="6" />
        </filter>
      </defs>
      <path d="M0,-50 C4,-12 12,-4 50,0 C12,4 4,12 0,50 C-4,12 -12,4 -50,0 C-12,-4 -4,-12 0,-50Z" fill={color} filter="url(#spg)" opacity={0.7} />
      <path d="M0,-50 C4,-12 12,-4 50,0 C12,4 4,12 0,50 C-4,12 -12,4 -50,0 C-12,-4 -4,-12 0,-50Z" fill={color} />
    </svg>
  );
};

/** Simple rounded-stroke icons (no brand logos) */
export const Icon: React.FC<{name: string; size?: number; color?: string; stroke?: number}> = ({name, size = 40, color = C.ink, stroke = 2.4}) => {
  const p = {fill: 'none', stroke: color, strokeWidth: stroke, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
  const paths: Record<string, React.ReactNode> = {
    play: <path {...p} d="M8 5l12 7-12 7z" />,
    code: <><path {...p} d="M8 7l-5 5 5 5" /><path {...p} d="M16 7l5 5-5 5" /><path {...p} d="M13.5 4l-3 16" /></>,
    download: <><path {...p} d="M12 4v11" /><path {...p} d="M7 10l5 5 5-5" /><path {...p} d="M4 19h16" /></>,
    x: <><path {...p} d="M6 6l12 12" /><path {...p} d="M18 6L6 18" /></>,
    check: <path {...p} d="M5 12.5l4.5 4.5L19 7" />,
    warn: <><path {...p} d="M12 3l10 18H2z" /><path {...p} d="M12 10v5" /><path {...p} d="M12 18v.2" /></>,
    user: <><circle {...p} cx="12" cy="8" r="4" /><path {...p} d="M4 21c1-4.5 4-6.5 8-6.5s7 2 8 6.5" /></>,
    film: <><rect {...p} x="3" y="4" width="18" height="16" rx="2.5" /><path {...p} d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4" /></>,
    laptop: <><rect {...p} x="4" y="5" width="16" height="11" rx="1.5" /><path {...p} d="M2 19h20" /></>,
    image: <><rect {...p} x="3" y="4" width="18" height="16" rx="2.5" /><circle {...p} cx="9" cy="10" r="2" /><path {...p} d="M21 16l-5-5-9 9" /></>,
    video: <><rect {...p} x="2.5" y="6" width="13" height="12" rx="2.5" /><path {...p} d="M15.5 10.5l6-3.5v10l-6-3.5" /></>,
    sound: <><path {...p} d="M4 10v4M8 7v10M12 4v16M16 8v8M20 11v2" /></>,
    sparkle: <path {...p} d="M12 3c.6 4.6 2.4 6.4 7 7-4.6.6-6.4 2.4-7 7-.6-4.6-2.4-6.4-7-7 4.6-.6 6.4-2.4 7-7z" />,
    globe: <><circle {...p} cx="12" cy="12" r="9" /><path {...p} d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18" /></>,
    palette: <><path {...p} d="M12 3a9 9 0 100 18c1.5 0 2-1 2-2s-1-1.5-1-2.5 1-1.5 2-1.5h2a4 4 0 004-4c0-4.4-4-8-9-8z" /><circle cx="7.5" cy="11" r="1.3" fill={color} /><circle cx="10" cy="7" r="1.3" fill={color} /><circle cx="15" cy="7" r="1.3" fill={color} /></>,
    type: <><path {...p} d="M5 6V4h14v2M12 4v16M9 20h6" /></>,
    doc: <><path {...p} d="M6 3h8l4 4v14H6z" /><path {...p} d="M14 3v4h4M9 12h6M9 16h6" /></>,
    lock: <><rect {...p} x="5" y="11" width="14" height="10" rx="2" /><path {...p} d="M8 11V8a4 4 0 018 0v3" /></>,
    bolt: <path {...p} d="M13 2L4 14h7l-1 8 9-12h-7z" />,
    layers: <><path {...p} d="M12 3l9 5-9 5-9-5z" /><path {...p} d="M3 13l9 5 9-5" /></>,
    chat: <path {...p} d="M4 5h16v11H9l-5 4z" />,
    send: <path {...p} d="M4 12l16-8-6 16-2.5-6.5z" />,
    youtube: <><rect {...p} x="2.5" y="5.5" width="19" height="13" rx="4" /><path {...p} d="M10 9.5l5 2.5-5 2.5z" /></>,
    insta: <><rect {...p} x="3.5" y="3.5" width="17" height="17" rx="5" /><circle {...p} cx="12" cy="12" r="4" /><circle cx="17" cy="7" r="1.1" fill={color} /></>,
    eye: <><path {...p} d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" /><circle {...p} cx="12" cy="12" r="3" /></>,
    rupee: <><path {...p} d="M6 4h12M6 9h12M6 4h3a5 5 0 010 10H6l8 7" /></>,
    clock: <><circle {...p} cx="12" cy="12" r="9" /><path {...p} d="M12 7v5l3 2" /></>,
    gauge: <><path {...p} d="M4 17a8 8 0 1116 0" /><path {...p} d="M12 17l4-6" /></>,
  };
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" style={{display: 'block', overflow: 'visible'}}>
      {paths[name] ?? paths.sparkle}
    </svg>
  );
};

/** Icon in a soft gradient circle */
export const IconBubble: React.FC<{name: string; size?: number; tone?: 'warm' | 'cool' | 'red' | 'ink'; style?: React.CSSProperties}> = ({name, size = 84, tone = 'cool', style}) => {
  const bg = {
    warm: `linear-gradient(135deg, ${C.peach}, ${C.orange})`,
    cool: `linear-gradient(135deg, ${C.sky}, ${C.blue})`,
    red: `linear-gradient(135deg, #FF9A9E, ${C.red})`,
    ink: `linear-gradient(135deg, #2A3566, ${C.ink})`,
  }[tone];
  return (
    <div
      style={{
        width: size, height: size, borderRadius: size * 0.3, background: bg, display: 'flex', alignItems: 'center', justifyContent: 'center',
        boxShadow: '0 14px 30px rgba(90,40,35,0.25), inset 0 1px 0 rgba(255,255,255,0.6)', flexShrink: 0, ...style,
      }}
    >
      <Icon name={name} size={size * 0.5} color="#fff" stroke={2.6} />
    </div>
  );
};

/** Typewriter text (mono) with blinking orange caret */
export const Typewriter: React.FC<{text: string; start: number; cpf?: number; style?: React.CSSProperties; caret?: boolean; render?: (s: string) => React.ReactNode}> = ({
  text, start, cpf = 0.6, style, caret = true, render,
}) => {
  const f = useCurrentFrame();
  const n = Math.max(0, Math.min(text.length, Math.floor((f - start) * cpf)));
  const shown = text.slice(0, n);
  const done = n >= text.length;
  const blink = done ? Math.floor(f / 15) % 2 === 0 : true;
  return (
    <span style={{fontFamily: F.mono, whiteSpace: 'pre', ...style}}>
      {render ? render(shown) : shown}
      {caret && f >= start && (
        <span style={{display: 'inline-block', width: '0.55em', height: '1.05em', marginLeft: 2, verticalAlign: '-0.15em', background: C.accent, borderRadius: 3, opacity: blink ? 1 : 0, boxShadow: `0 0 14px ${C.accent}`}} />
      )}
    </span>
  );
};

/** Strike-through line drawing over content */
export const Strike: React.FC<{p: number; color?: string; thickness?: number; angle?: number}> = ({p, color = C.red, thickness = 10, angle = -8}) => (
  <div style={{position: 'absolute', left: '-4%', right: '-4%', top: '50%', height: thickness, transform: `rotate(${angle}deg)`, transformOrigin: 'left center'}}>
    <div style={{width: `${smoother(p) * 100}%`, height: '100%', background: color, borderRadius: thickness, boxShadow: `0 0 18px ${color}88`}} />
  </div>
);

/** Camera: slow push + handheld life. Wrap the whole foreground of a scene. */
export const Camera: React.FC<{dur: number; from?: number; to?: number; children: React.ReactNode; ox?: string; oy?: string}> = ({dur, from = 1, to = 1.06, children, ox = '50%', oy = '45%'}) => {
  const f = useCurrentFrame();
  const s = interpolate(f, [0, dur], [from, to], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const rx = Math.sin(f / 46) * 1.0;
  const ry = Math.cos(f / 58) * 1.3;
  return (
    <div style={{position: 'absolute', inset: 0, perspective: 1600, perspectiveOrigin: `${ox} ${oy}`}}>
      <div style={{position: 'absolute', inset: 0, transformOrigin: `${ox} ${oy}`, transform: `scale(${s}) rotateX(${rx}deg) rotateY(${ry}deg)`, transformStyle: 'preserve-3d'}}>
        {children}
      </div>
    </div>
  );
};

/** Big headline word with optional accent glow */
export const Glow: React.FC<{children: React.ReactNode; size: number; color?: string; glow?: number; weight?: number; style?: React.CSSProperties; serif?: boolean}> = ({
  children, size, color = C.accent, glow = 1, weight = 700, style, serif,
}) => (
  <span
    style={{
      fontFamily: serif ? F.serif : F.sans, fontStyle: serif ? 'italic' : 'normal', fontWeight: serif ? 400 : weight, fontSize: size, color,
      letterSpacing: serif ? 0 : '-0.03em', lineHeight: 1,
      textShadow: glow > 0 ? `0 0 ${18 * glow}px ${C.accentGlow}cc, 0 0 ${48 * glow}px ${C.accent}66` : undefined, whiteSpace: 'nowrap', ...style,
    }}
  >
    {children}
  </span>
);

export const progress = (f: number, a: number, b: number) => clamp01((f - a) / (b - a));
export {easeOutCubic};
