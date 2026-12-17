import React from 'react';
import { GlassCard } from './primitives';
import { MINI, MiniId, miniRadius } from './mini';
import { prog } from '../../lib/anim';

/** S4: 2x2 split screen, 24 px gutters. Each panel runs its task at 4x speed and its
 *  progress tick completes at tickAt (local frames). Layout sits above the caption line. */
export const SPLIT = { x: 200, y: 96, w: 1520, h: 760, gap: 24 };
export const splitRect = (i: number) => {
  const pw = (SPLIT.w - SPLIT.gap) / 2;
  const ph = (SPLIT.h - SPLIT.gap) / 2;
  return { x: SPLIT.x + (i % 2) * (pw + SPLIT.gap), y: SPLIT.y + Math.floor(i / 2) * (ph + SPLIT.gap), w: pw, h: ph };
};
export const PANEL_ORDER: MiniId[] = ['inbox', 'calendar', 'flights', 'research'];

export const SplitPanels: React.FC<{ t: number; tickAt: number[]; tickDur?: number }> = ({ t, tickAt, tickDur = 24 }) => (
  <>
    {PANEL_ORDER.map((id, i) => {
      const r = splitRect(i);
      const UI = MINI[id];
      const tick = prog(t, tickAt[i] - tickDur, tickDur);
      return (
        <GlassCard key={id} w={r.w} h={r.h} r={miniRadius('panel')} active={tick >= 1 ? 0.35 : 0} style={{ left: r.x, top: r.y }}>
          <UI w={r.w} h={r.h} t={t} mode="panel" tick={tick} />
        </GlassCard>
      );
    })}
  </>
);
