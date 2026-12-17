import React from 'react';
import { ACCENT, colors, fonts, radius, withAlpha } from '../../theme';
import { mock } from '../../copy';
import { clamp, easeInOutCubic, easeOutCubic, lerp, prog, springAt } from '../../lib/anim';
import { AccentImg, GlassCard, LabelChip, ProgressTick } from './primitives';

// ------------------------------------------------------------ ClockSweep (S6)
/** Analog clock: hands sweep from 2 PM to 11:30 PM; face cools from warm to deep blue. u = 0..1 */
export const ClockSweep: React.FC<{ u: number; size?: number }> = ({ u, size = 380 }) => {
  const e = easeInOutCubic(u);
  const startMin = 14 * 60;
  const endMin = 23 * 60 + 30;
  const mins = lerp(startMin, endMin, e);
  const minuteDeg = (mins % 60) * 6;
  const hourDeg = ((mins / 60) % 12) * 30;
  const warm = 1 - e;
  const hh = Math.floor(mins / 60);
  const mm = Math.floor(mins % 60);
  const label = `${((hh + 11) % 12) + 1}:${String(mm).padStart(2, '0')} ${hh >= 12 ? 'PM' : 'AM'}`;
  const c = size / 2;
  return (
    <div style={{ position: 'absolute', width: size, height: size + 70 }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <defs>
          <radialGradient id="clockFace" cx="50%" cy="40%" r="65%">
            <stop offset="0" stopColor={`rgba(${Math.round(lerp(40, 255, warm))},${Math.round(lerp(60, 170, warm))},${Math.round(lerp(140, 90, warm))},0.22)`} />
            <stop offset="1" stopColor="rgba(255,255,255,0.03)" />
          </radialGradient>
        </defs>
        <circle cx={c} cy={c} r={c - 4} fill="url(#clockFace)" stroke="rgba(255,255,255,0.14)" strokeWidth={1.5} />
        {Array.from({ length: 60 }).map((_, i) => {
          const a = (i / 60) * Math.PI * 2;
          const big = i % 5 === 0;
          const r1 = c - 18;
          const r2 = c - (big ? 38 : 26);
          return (
            <line
              key={i}
              x1={c + r1 * Math.sin(a)}
              y1={c - r1 * Math.cos(a)}
              x2={c + r2 * Math.sin(a)}
              y2={c - r2 * Math.cos(a)}
              stroke={big ? 'rgba(255,255,255,0.55)' : 'rgba(255,255,255,0.18)'}
              strokeWidth={big ? 3 : 1.5}
              strokeLinecap="round"
            />
          );
        })}
        {/* sweep trail of the minute hand */}
        <circle cx={c} cy={c} r={c - 60} fill="none" stroke={withAlpha(ACCENT, 0.25)} strokeWidth={2} strokeDasharray={`${(2 * Math.PI * (c - 60) * ((mins - startMin) % 60)) / 60} 9999`} transform={`rotate(-90 ${c} ${c})`} />
        <line x1={c} y1={c} x2={c + (c * 0.45) * Math.sin((hourDeg * Math.PI) / 180)} y2={c - (c * 0.45) * Math.cos((hourDeg * Math.PI) / 180)} stroke="#fff" strokeWidth={8} strokeLinecap="round" />
        <line x1={c} y1={c} x2={c + (c * 0.7) * Math.sin((minuteDeg * Math.PI) / 180)} y2={c - (c * 0.7) * Math.cos((minuteDeg * Math.PI) / 180)} stroke={ACCENT} strokeWidth={4} strokeLinecap="round" />
        <circle cx={c} cy={c} r={9} fill={ACCENT} />
      </svg>
      <div style={{ textAlign: 'center', marginTop: 18, fontFamily: fonts.mono, fontSize: 24, color: colors.textDim, letterSpacing: '0.02em' }}>{label}</div>
    </div>
  );
};

// ------------------------------------------------------------ BotGrid (S8)
export const BOT_GRID = { cols: 4, rows: 3, cellW: 300, cellH: 250, gap: 28 };
/** Grid slots ordered so 'Research' sits in the centre-most cell and the ripple spreads from it. */
const slots = (() => {
  const { cols, rows } = BOT_GRID;
  const all: { c: number; r: number; d: number }[] = [];
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) all.push({ c, r, d: Math.hypot(c - 1, r - 1) });
  return all.sort((a, b) => a.d - b.d || a.r - b.r || a.c - b.c);
})();

export const BotGrid: React.FC<{ t: number; fps: number; rippleStart?: number; stepFrames?: number }> = ({ t, fps, rippleStart = 0, stepFrames = 6 }) => {
  const { cols, rows, cellW, cellH, gap } = BOT_GRID;
  const W = cols * cellW + (cols - 1) * gap;
  const H = rows * cellH + (rows - 1) * gap;
  return (
    <div style={{ position: 'absolute', width: W, height: H }}>
      {slots.map((s, i) => {
        const role = mock.bots[i];
        const litAt = rippleStart + Math.round(s.d * 2) * stepFrames;
        const lit = springAt(t, litAt, fps, { damping: 13, stiffness: 220, mass: 0.6 });
        const flash = clamp(1 - (t - litAt) / 14) * (t >= litAt ? 1 : 0);
        return (
          <GlassCard
            key={role}
            w={cellW}
            h={cellH}
            r={radius.window}
            active={clamp(lit) * 0.6 + flash * 0.4}
            style={{ left: s.c * (cellW + gap), top: s.r * (cellH + gap), transform: `scale(${0.96 + 0.04 * clamp(lit)})` }}
          >
            <AccentImg beauty="3d/bot/beauty/0000.png" mask="3d/bot/accent/0000.png" lit={clamp(lit)} glow={10} style={{ left: (cellW - 168) / 2, top: 14, width: 168, height: 168 }} />
            <div style={{ position: 'absolute', bottom: 18, width: '100%', display: 'flex', justifyContent: 'center' }}>
              <LabelChip text={role} dot={lit > 0.5} size={15} style={{ opacity: 0.55 + 0.45 * clamp(lit) }} />
            </div>
          </GlassCard>
        );
      })}
    </div>
  );
};
export const botGridSize = () => ({
  w: BOT_GRID.cols * BOT_GRID.cellW + (BOT_GRID.cols - 1) * BOT_GRID.gap,
  h: BOT_GRID.rows * BOT_GRID.cellH + (BOT_GRID.rows - 1) * BOT_GRID.gap,
});

// ------------------------------------------------------------ DraftCard + SendButton (S9, S10)
export const DRAFT = { w: 640, h: 400, send: { x: 640 - 32 - 150, y: 400 - 32 - 56, w: 150, h: 56 } };

export const SendButton: React.FC<{ press: number; sent: number }> = ({ press, sent }) => {
  const s = press > 0 && press < 1 ? 1 - 0.05 * Math.sin(Math.PI * press) : 1;
  return (
    <div
      style={{
        position: 'absolute',
        left: DRAFT.send.x,
        top: DRAFT.send.y,
        width: DRAFT.send.w,
        height: DRAFT.send.h,
        borderRadius: radius.pill,
        background: sent > 0 ? withAlpha(ACCENT, 0.15 + 0.85 * (1 - sent)) : ACCENT,
        border: `1.5px solid ${ACCENT}`,
        boxShadow: `0 0 ${24 + 30 * press}px ${withAlpha(ACCENT, 0.45)}`,
        color: sent > 0.5 ? ACCENT : colors.bg,
        fontFamily: fonts.sans,
        fontWeight: 700,
        fontSize: 19,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 8,
        transform: `scale(${s})`,
      }}
    >
      {sent > 0.5 ? (
        <>
          <ProgressTick p={0.8 + 0.2 * clamp((sent - 0.5) * 2)} size={22} /> Sent
        </>
      ) : (
        'Send'
      )}
    </div>
  );
};

export const DraftCard: React.FC<{ press?: number; sent?: number; style?: React.CSSProperties }> = ({ press = 0, sent = 0, style }) => (
  <GlassCard w={DRAFT.w} h={DRAFT.h} r={radius.window} style={style}>
    <div style={{ padding: 32, fontFamily: fonts.sans, color: colors.text }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <LabelChip text="Draft ready for review" size={14} />
      </div>
      <div style={{ marginTop: 22, display: 'flex', gap: 14, fontSize: 15, color: colors.textDim }}>
        <span style={{ width: 64 }}>To</span>
        <span style={{ color: colors.text, fontWeight: 600 }}>{mock.draft.to}</span>
      </div>
      <div style={{ marginTop: 8, display: 'flex', gap: 14, fontSize: 15, color: colors.textDim, paddingBottom: 14, borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
        <span style={{ width: 64 }}>Subject</span>
        <span style={{ color: colors.text, fontWeight: 600 }}>{mock.draft.subject}</span>
      </div>
      <div style={{ marginTop: 16, fontSize: 18, lineHeight: 1.55 }}>
        {mock.draft.body.map((l) => (
          <div key={l}>{l}</div>
        ))}
      </div>
    </div>
    <div style={{ position: 'absolute', left: 32, top: DRAFT.send.y, height: DRAFT.send.h, display: 'flex', alignItems: 'center', fontFamily: fonts.sans, fontSize: 16, color: colors.textFaint }}>
      Nothing goes out without your yes.
    </div>
    <SendButton press={press} sent={sent} />
  </GlassCard>
);

// ------------------------------------------------------------ 3D players
import bubbleMeta from '../../../public/3d/bubble/meta.json';
import manifest from '../../assets3d.json';

const pad = (n: number) => String(n).padStart(4, '0');

/** Glowing 3D chat bubble (48-frame loop). `size` = displayed px of the square render. */
export const Bubble3D: React.FC<{ frame: number; size: number; lit?: number; style?: React.CSSProperties }> = ({ frame, size, lit = 1, style }) => {
  const n = bubbleMeta.loopFrames;
  const i = ((Math.floor(frame) % n) + n) % n;
  const dir = manifest.bubbleSeq ? '3d/bubble' : '3d/bubble/still';
  const f = manifest.bubbleSeq ? i : 0;
  return <AccentImg beauty={`${dir}/beauty/${pad(f)}.png`} mask={`${dir}/accent/${pad(f)}.png`} lit={lit} glow={size / 40} style={{ width: size, height: size, ...style }} />;
};
/** Bubble width in px when the square render is shown at `size`. */
export const bubbleWidthAt = (size: number) => size * bubbleMeta.bubbleWidthFrac;

/** Shard burst: 48 frames rendered full-frame at 960x540, displayed at 1920x1080. */
export const ShardBurst: React.FC<{ frame: number; lit?: number; style?: React.CSSProperties }> = ({ frame, lit = 1, style }) => {
  const i = clamp(Math.floor(frame), 0, 47);
  const dir = manifest.shardsSeq ? '3d/shards' : '3d/shards/still';
  const f = manifest.shardsSeq ? i : 22;
  return <AccentImg beauty={`${dir}/beauty/${pad(f)}.png`} mask={`${dir}/accent/${pad(f)}.png`} lit={lit} glow={14} style={{ left: 0, top: 0, width: 1920, height: 1080, ...style }} />;
};

export { easeOutCubic };
