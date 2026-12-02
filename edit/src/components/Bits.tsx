import {Check, X} from 'lucide-react';
import React from 'react';
import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {clamp, easeOut, enterExit, pop} from '../anim';
import {C, SANS, STAGE, SpeakerMode, W, useT} from '../theme';

/**
 * Stage: places a graphic in the zone for the current speaker layout, brings it in softly,
 * lets it drift a little the whole time, and takes it out with a short fade.
 */
export const Stage: React.FC<{dur: number; mode: SpeakerMode; children: React.ReactNode; y?: number; width?: number; align?: 'center' | 'left'; drift?: number; outLen?: number}> = ({dur, mode, children, y, width = W - 144, align = 'center', drift = 1, outLen = 7}) => {
  const f = useCurrentFrame();
  const a = enterExit(f, dur, 0, outLen);
  const breathe = 1 + (f / Math.max(dur, 1)) * 0.022 * drift;
  const cy = y ?? STAGE[mode].y;
  return (
    <AbsoluteFill style={{fontFamily: SANS}}>
      <div style={{position: 'absolute', left: (W - width) / 2, width, top: cy, transform: `translateY(-50%) translateY(${a.y * 0.5}px) scale(${(0.97 + 0.03 * a.p) * breathe})`, opacity: a.opacity, display: 'flex', flexDirection: 'column', alignItems: align === 'center' ? 'center' : 'flex-start'}}>{children}</div>
    </AbsoluteFill>
  );
};

/** Pops its child in at frame `at`. */
export const Pop: React.FC<{at: number; children: React.ReactNode; style?: React.CSSProperties; from?: 'up' | 'left' | 'right' | 'scale'; dist?: number; cfg?: 'soft' | 'pop' | 'slow'}> = ({at, children, style, from = 'up', dist = 30, cfg = 'soft'}) => {
  const f = useCurrentFrame();
  const p = pop(f, at, cfg);
  const o = interpolate(f, [at, at + 6], [0, 1], clamp);
  const tr = from === 'up' ? `translateY(${(1 - p) * dist}px)` : from === 'left' ? `translateX(${-(1 - p) * dist}px)` : from === 'right' ? `translateX(${(1 - p) * dist}px)` : '';
  return <div style={{opacity: o, transform: `${tr} scale(${0.92 + 0.08 * p})`, ...style}}>{children}</div>;
};

/** Soft-clay 3D prop (rendered in Blender) floating over a pool of magenta light. */
export const Prop3D: React.FC<{name: string; size: number; at?: number; style?: React.CSSProperties; bob?: number; tilt?: number; glow?: boolean}> = ({name, size, at = 0, style, bob = 10, tilt = 2.2, glow = true}) => {
  const f = useCurrentFrame();
  const t = useT();
  const p = pop(f, at, 'slow');
  const y = Math.sin((f + 20) / 28) * bob;
  const r = Math.sin(f / 41) * tilt;
  return (
    <div style={{position: 'relative', width: size, height: size, opacity: interpolate(f, [at, at + 8], [0, 1], clamp), ...style}}>
      {glow ? <div style={{position: 'absolute', inset: '-12%', borderRadius: '50%', background: `radial-gradient(closest-side, ${t.dark ? 'rgba(190,70,255,0.55)' : 'rgba(180,76,255,0.34)'} 0%, rgba(0,0,0,0) 100%)`, transform: `scale(${0.7 + 0.3 * p})`}} /> : null}
      <div style={{position: 'absolute', left: '20%', right: '20%', bottom: size * 0.02, height: size * 0.08, borderRadius: '50%', background: t.dark ? 'rgba(0,0,0,0.6)' : 'rgba(90,20,160,0.28)', filter: `blur(${size * 0.035}px)`, transform: `scale(${(0.8 + 0.2 * p) * (1 - y / 260)})`}} />
      <Img src={staticFile(`assets3d/${name}.png`)} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'contain', transform: `translateY(${(1 - p) * 60 + y}px) rotate(${r}deg) scale(${0.86 + 0.14 * p})`}} />
    </div>
  );
};

/** Thin-ring ✓ / ✕ mark that draws in at `at`. */
export const Mark: React.FC<{ok: boolean; at: number; size?: number; style?: React.CSSProperties}> = ({ok, at, size = 56, style}) => {
  const f = useCurrentFrame();
  const t = useT();
  const s = pop(f, at, 'pop');
  return (
    <div style={{width: size, height: size, borderRadius: size / 2, background: ok ? `linear-gradient(140deg, ${C.orchid}, ${C.violet})` : 'transparent', border: ok ? 'none' : `2px solid ${t.faint}`, boxSizing: 'border-box', display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${s})`, flexShrink: 0, boxShadow: ok ? '0 10px 28px -8px rgba(180,76,255,0.8)' : 'none', ...style}}>
      {ok ? <Check size={size * 0.56} color="#fff" strokeWidth={2.6} /> : <X size={size * 0.5} color={t.soft} strokeWidth={2.2} />}
    </div>
  );
};

/** Number that rolls with a strong ease-out. */
export const Num: React.FC<{to: number; from?: number; at?: number; len?: number; style?: React.CSSProperties; fmt?: (n: number) => string}> = ({to, from = 0, at = 0, len = 36, style, fmt}) => {
  const f = useCurrentFrame();
  const n = Math.round(interpolate(f, [at, at + len], [from, to], {...clamp, easing: easeOut}));
  return <span style={{fontVariantNumeric: 'tabular-nums', ...style}}>{fmt ? fmt(n) : n}</span>;
};

/** Typed text with a thin caret. */
export const Typed: React.FC<{text: string; at?: number; speed?: number; style?: React.CSSProperties; caret?: boolean}> = ({text, at = 0, speed = 0.7, style, caret = true}) => {
  const f = useCurrentFrame();
  const t = useT();
  const n = Math.max(0, Math.min(text.length, Math.floor((f - at) * speed)));
  const done = n >= text.length;
  const blink = Math.floor(f / 8) % 2 === 0;
  return (
    <span style={style}>
      {text.slice(0, n)}
      {caret ? <span style={{display: 'inline-block', width: '0.05em', height: '0.95em', marginLeft: '0.06em', verticalAlign: '-0.1em', background: t.dark ? C.lilac : C.purple, opacity: done && !blink ? 0 : 1}} /> : null}
    </span>
  );
};

/** Hairline progress bar. */
export const Bar: React.FC<{value: number; height?: number; style?: React.CSSProperties; color?: string}> = ({value, height = 10, style, color}) => {
  const t = useT();
  return (
    <div style={{height, borderRadius: height, background: t.hair, overflow: 'hidden', ...style}}>
      <div style={{height: '100%', width: `${Math.max(0, Math.min(1, value)) * 100}%`, borderRadius: height, background: color ?? `linear-gradient(90deg, ${C.violet}, ${C.orchid} 60%, ${C.magenta})`}} />
    </div>
  );
};

/** Flat UI panel with the thin corner brackets from the reference's dashboards. */
export const Panel: React.FC<{children?: React.ReactNode; style?: React.CSSProperties; pad?: number | string; brackets?: boolean; radius?: number}> = ({children, style, pad = 34, brackets = true, radius = 30}) => {
  const t = useT();
  const b = (pos: React.CSSProperties, bw: string): React.CSSProperties => ({position: 'absolute', width: 26, height: 26, borderColor: t.dark ? C.lilac : C.purple, borderStyle: 'solid', borderWidth: bw, opacity: 0.85, ...pos});
  return (
    <div style={{position: 'relative', borderRadius: radius, padding: pad, background: t.panel, border: `1px solid ${t.panelBorder}`, boxShadow: t.dark ? '0 40px 80px -40px rgba(0,0,0,0.8)' : '0 40px 80px -40px rgba(90,20,160,0.35)', color: t.body, boxSizing: 'border-box', fontFamily: SANS, ...style}}>
      {brackets ? (
        <>
          <div style={b({left: 12, top: 12, borderTopLeftRadius: radius - 14}, '2px 0 0 2px')} />
          <div style={b({right: 12, top: 12, borderTopRightRadius: radius - 14}, '2px 2px 0 0')} />
          <div style={b({left: 12, bottom: 12, borderBottomLeftRadius: radius - 14}, '0 0 2px 2px')} />
          <div style={b({right: 12, bottom: 12, borderBottomRightRadius: radius - 14}, '0 2px 2px 0')} />
        </>
      ) : null}
      {children}
    </div>
  );
};

/** Small outlined tag. */
export const Tag: React.FC<{children: React.ReactNode; solid?: boolean; style?: React.CSSProperties; size?: number}> = ({children, solid, style, size = 24}) => {
  const t = useT();
  return (
    <div style={{display: 'inline-flex', alignItems: 'center', gap: size * 0.4, padding: `${size * 0.38}px ${size * 0.8}px`, borderRadius: 999, fontFamily: SANS, fontSize: size, fontWeight: 500, letterSpacing: '-0.005em', lineHeight: 1, whiteSpace: 'nowrap', color: solid ? '#fff' : t.dark ? '#fff' : C.purple, background: solid ? `linear-gradient(120deg, ${C.violet}, ${C.orchid})` : 'transparent', border: solid ? 'none' : `1.5px solid ${t.dark ? 'rgba(255,255,255,0.4)' : 'rgba(122,34,201,0.45)'}`, ...style}}>{children}</div>
  );
};
