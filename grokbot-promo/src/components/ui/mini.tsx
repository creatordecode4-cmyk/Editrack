import React from 'react';
import { ACCENT, colors, fonts, radius, withAlpha } from '../../theme';
import { mock } from '../../copy';
import { clamp, easeOutCubic, prog, smootherstep } from '../../lib/anim';
import { ProgressTick } from './primitives';

/** Shared props. t = local frame (already speed-scaled by the caller if needed). */
export type MiniProps = {
  w: number;
  h: number;
  t: number;
  mode: 'card' | 'panel';
  tick?: number; // 0..1 progress tick (panel mode)
};

const k = (w: number, h: number) => Math.min(w / 420, h / 280);

const Header: React.FC<{ title: string; sub?: string; kk: number; tick?: number; icon: React.ReactNode }> = ({ title, sub, kk, tick, icon }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 10 * kk, marginBottom: 14 * kk }}>
    <div
      style={{
        width: 30 * kk,
        height: 30 * kk,
        borderRadius: 9 * kk,
        background: withAlpha(ACCENT, 0.14),
        border: `1px solid ${withAlpha(ACCENT, 0.35)}`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      {icon}
    </div>
    <div style={{ fontFamily: fonts.sans, fontWeight: 700, fontSize: 19 * kk, color: colors.text, letterSpacing: '-0.02em' }}>{title}</div>
    {sub && <div style={{ fontFamily: fonts.sans, fontWeight: 500, fontSize: 13 * kk, color: colors.textDim }}>{sub}</div>}
    <div style={{ flex: 1 }} />
    {tick !== undefined && <ProgressTick p={tick} size={30 * kk} />}
  </div>
);

const Ico: React.FC<{ d: string; kk: number }> = ({ d, kk }) => (
  <svg width={16 * kk} height={16 * kk} viewBox="0 0 24 24" fill="none" stroke={ACCENT} strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round">
    <path d={d} />
  </svg>
);
export const icons = {
  inbox: 'M3 13h5l2 3h4l2-3h5 M5 5h14l2 8v6H3v-6z',
  calendar: 'M4 6h16v14H4z M4 10h16 M9 3v5 M15 3v5',
  flight: 'M2 16l20-6-3-2-7 2-5-5-2 1 3 6-5 2z',
  notes: 'M6 3h9l4 4v14H6z M9 11h7 M9 15h7 M9 7h3',
  bot: 'M5 9h14v10H5z M12 4v5 M9 14h.01 M15 14h.01',
};

const Line: React.FC<{ w: number | string; kk: number; o?: number; c?: string }> = ({ w, kk, o = 0.14, c }) => (
  <div style={{ width: w, height: 8 * kk, borderRadius: 6, background: c ?? `rgba(255,255,255,${o})` }} />
);

/** Typed text helper (1 char per `fpc` frames from `start`). */
export const typed = (text: string, t: number, start: number, fpc: number) => text.slice(0, Math.max(0, Math.floor((t - start) / fpc)));

// ---------------------------------------------------------------- Inbox
export const InboxUI: React.FC<MiniProps> = ({ w, h, t, mode, tick }) => {
  const kk = k(w, h);
  if (mode === 'panel') {
    // email draft typing at 4x speed (1 char per frame)
    const body = typed(mock.emailDraft, t, 10, 1);
    const caret = Math.floor(t / 15) % 2 === 0 && body.length < mock.emailDraft.length;
    return (
      <div style={{ padding: 22 * kk, height: '100%', boxSizing: 'border-box' }}>
        <Header title="Inbox" sub="New draft" kk={kk} tick={tick} icon={<Ico d={icons.inbox} kk={kk} />} />
        {[
          ['To', mock.person],
          ['Subject', mock.draft.subject],
        ].map(([a, b]) => (
          <div key={a} style={{ display: 'flex', gap: 12 * kk, padding: `${7 * kk}px 0`, borderBottom: '1px solid rgba(255,255,255,0.08)', fontFamily: fonts.sans, fontSize: 14 * kk }}>
            <span style={{ color: colors.textFaint, width: 70 * kk }}>{a}</span>
            <span style={{ color: colors.text, fontWeight: 500 }}>{b}</span>
          </div>
        ))}
        <div style={{ marginTop: 14 * kk, fontFamily: fonts.sans, fontSize: 16 * kk, lineHeight: 1.45, color: colors.text, maxWidth: '96%' }}>
          {body}
          {caret && <span style={{ display: 'inline-block', width: 2, height: 18 * kk, background: ACCENT, marginLeft: 2, verticalAlign: 'middle' }} />}
        </div>
      </div>
    );
  }
  return (
    <div style={{ padding: 20 * kk, height: '100%', boxSizing: 'border-box' }}>
      <Header title="Inbox" sub={`${Math.max(0, 3 - Math.floor(clamp((t - 20) / 42) * 3))} new`} kk={kk} icon={<Ico d={icons.inbox} kk={kk} />} />
      {mock.inbox.map((m, i) => {
        const d = easeOutCubic(prog(t, 20 + i * 14, 10));
        return (
          <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 12 * kk, padding: `${9 * kk}px 0`, borderBottom: '1px solid rgba(255,255,255,0.07)', opacity: 1 - 0.45 * d }}>
            <div style={{ width: 28 * kk, height: 28 * kk, borderRadius: 99, background: 'rgba(255,255,255,0.12)', color: colors.text, fontFamily: fonts.sans, fontWeight: 600, fontSize: 12 * kk, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              {m.from[0]}
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ fontFamily: fonts.sans, fontWeight: 600, fontSize: 14 * kk, color: colors.text }}>{m.from}</div>
              <div style={{ fontFamily: fonts.sans, fontSize: 12.5 * kk, color: colors.textDim }}>{m.subject}</div>
            </div>
            <ProgressTick p={d} size={20 * kk} />
          </div>
        );
      })}
    </div>
  );
};

// ---------------------------------------------------------------- Calendar
export const CalendarUI: React.FC<MiniProps> = ({ w, h, t, mode, tick }) => {
  const kk = k(w, h);
  const hours = mode === 'panel' ? ['9:00', '10:00', '11:00', '12:00', '13:00'] : ['9:00', '10:00', '11:00', '12:00'];
  const rowH = (h - 90 * kk) / hours.length;
  // the "Team sync" block flies in from the right and snaps into the free 10:00 slot
  const land = mode === 'panel' ? smootherstep(prog(t, 30, 50)) : easeOutCubic(prog(t, 18, 30));
  const settle = 1 + 0.04 * Math.sin(Math.PI * clamp((land - 0.9) / 0.1));
  const busy = [0, 2];
  return (
    <div style={{ padding: 20 * kk, height: '100%', boxSizing: 'border-box', position: 'relative' }}>
      <Header title="Calendar" sub="Thu" kk={kk} tick={tick} icon={<Ico d={icons.calendar} kk={kk} />} />
      <div style={{ position: 'relative' }}>
        {hours.map((hh, i) => (
          <div key={hh} style={{ height: rowH, display: 'flex', alignItems: 'flex-start', borderTop: '1px solid rgba(255,255,255,0.07)' }}>
            <span style={{ width: 54 * kk, fontFamily: fonts.mono, fontSize: 11 * kk, color: colors.textFaint, paddingTop: 4 }}>{hh}</span>
            {busy.includes(i) && (
              <div style={{ flex: 1, height: rowH - 8, marginTop: 4, borderRadius: 8 * kk, background: 'rgba(255,255,255,0.08)', padding: `${5 * kk}px ${10 * kk}px`, boxSizing: 'border-box' }}>
                <Line w="40%" kk={kk} o={0.2} />
              </div>
            )}
            {i === 1 && land < 0.98 && (
              <div style={{ flex: 1, height: rowH - 8, marginTop: 4, borderRadius: 8 * kk, border: `1.5px dashed ${withAlpha(ACCENT, 0.45)}` }} />
            )}
          </div>
        ))}
        <div
          style={{
            position: 'absolute',
            left: 54 * kk,
            right: 0,
            top: rowH * 1 + 4,
            height: rowH - 8,
            borderRadius: 8 * kk,
            background: withAlpha(ACCENT, 0.18),
            border: `1.5px solid ${ACCENT}`,
            boxShadow: `0 0 ${18 * land}px ${withAlpha(ACCENT, 0.4)}`,
            transform: `translate(${(1 - land) * w * 0.7}px, ${(1 - land) * -rowH * 1.2}px) rotate(${(1 - land) * 6}deg) scale(${settle})`,
            opacity: clamp(land * 3),
            display: 'flex',
            alignItems: 'center',
            padding: `0 ${12 * kk}px`,
            fontFamily: fonts.sans,
            fontWeight: 600,
            fontSize: 14 * kk,
            color: colors.text,
            boxSizing: 'border-box',
          }}
        >
          {mock.calendarEvent}
        </div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- Flights
export const FlightsUI: React.FC<MiniProps> = ({ w, h, t, mode, tick }) => {
  const kk = k(w, h);
  const rows = mode === 'panel' ? [...mock.flights, ...mock.flights, ...mock.flights] : mock.flights.slice(0, 3);
  const rowH = 46 * kk;
  // panel: results scroll fast, then ease onto the chosen row (index 6 = 09:40 in 2nd block)
  const target = mode === 'panel' ? 6 : 1;
  const scroll = mode === 'panel' ? smootherstep(prog(t, 8, 120)) * (target - 1) * rowH : 0;
  const sel = mode === 'panel' ? prog(t, 128, 12) : prog(t, 24, 12);
  return (
    <div style={{ padding: 20 * kk, height: '100%', boxSizing: 'border-box', overflow: 'hidden' }}>
      <Header title="Flights" sub={mock.flight.route} kk={kk} tick={tick} icon={<Ico d={icons.flight} kk={kk} />} />
      <div style={{ position: 'relative', height: h - 90 * kk, overflow: 'hidden' }}>
        <div style={{ transform: `translateY(${-scroll}px)` }}>
          {rows.map((f, i) => {
            const on = i === target ? sel : 0;
            return (
              <div
                key={i}
                style={{
                  height: rowH - 8 * kk,
                  marginBottom: 8 * kk,
                  borderRadius: 10 * kk,
                  border: `1px solid ${on > 0 ? withAlpha(ACCENT, 0.3 + 0.7 * on) : 'rgba(255,255,255,0.08)'}`,
                  background: on > 0 ? withAlpha(ACCENT, 0.12 * on) : 'rgba(255,255,255,0.03)',
                  display: 'flex',
                  alignItems: 'center',
                  padding: `0 ${12 * kk}px`,
                  gap: 12 * kk,
                  fontFamily: fonts.sans,
                  fontSize: 13.5 * kk,
                  color: colors.text,
                  boxSizing: 'border-box',
                }}
              >
                <span style={{ fontFamily: fonts.mono, fontSize: 12.5 * kk, color: colors.textDim }}>{f.time}</span>
                <span style={{ flex: 1, fontWeight: 500 }}>{f.route}</span>
                <span style={{ fontWeight: 700, color: on > 0.5 ? ACCENT : colors.text }}>{f.price}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- Notes / Research
export const NotesUI: React.FC<MiniProps> = ({ w, h, t, mode, tick }) => {
  const kk = k(w, h);
  const fpc = mode === 'panel' ? 1 : 1.2;
  let start = mode === 'panel' ? 12 : 16;
  return (
    <div style={{ padding: 20 * kk, height: '100%', boxSizing: 'border-box' }}>
      <Header title={mode === 'panel' ? 'Notes' : 'Research'} sub="Summary" kk={kk} tick={tick} icon={<Ico d={icons.notes} kk={kk} />} />
      {mock.notes.map((n, i) => {
        const s = start;
        start += n.length * fpc + 6;
        const txt = typed(n, t, s, fpc);
        return (
          <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 10 * kk, margin: `${10 * kk}px 0`, fontFamily: fonts.sans, fontSize: 15 * kk, color: colors.text, minHeight: 20 * kk }}>
            <span style={{ width: 7 * kk, height: 7 * kk, borderRadius: 99, background: txt.length ? ACCENT : 'rgba(255,255,255,0.15)' }} />
            <span>{txt}</span>
          </div>
        );
      })}
      {mode === 'panel' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 9 * kk, marginTop: 18 * kk, opacity: 0.9 }}>
          <Line w="88%" kk={kk} />
          <Line w="72%" kk={kk} />
          <Line w="80%" kk={kk} />
        </div>
      )}
    </div>
  );
};

export const MINI = { inbox: InboxUI, calendar: CalendarUI, flights: FlightsUI, research: NotesUI } as const;
export type MiniId = keyof typeof MINI;

/** Card shell used by S3/S4: radius 16 for cards, 24 for panels (one radius system). */
export const miniRadius = (mode: 'card' | 'panel') => (mode === 'panel' ? radius.window : radius.card);
