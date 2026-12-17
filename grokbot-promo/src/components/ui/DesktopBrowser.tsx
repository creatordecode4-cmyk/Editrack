import React from 'react';
import { ACCENT, colors, fonts, radius, withAlpha } from '../../theme';
import { mock } from '../../copy';
import { easeOutCubic, pathAt, prog, PKey, springAt } from '../../lib/anim';
import { Cursor, GlassCard, ProgressTick } from './primitives';
import { typed } from './mini';

/** Generic virtual desktop + browser that works by itself (S5). t = local frame at 60 fps.
 *  Desktop is 1600x900, placed by the scene. The cursor moves super fast with a streak. */
export const DESKTOP = { w: 1600, h: 900 };
const BROWSER = { x: 120, y: 92, w: 1360, h: 760 };
// field rows inside the page (desktop coordinates)
const FIELD_Y = [384, 470, 556];
const FIELD_X = 520;
const SUBMIT = { x: 520, y: 650, w: 260, h: 56 };

export const desktopCursorPath: PKey[] = [
  { f: 0, x: 1400, y: 820 },
  { f: 14, x: 470, y: 160 }, // new tab "+"
  { f: 26, x: 600, y: 160 },
  { f: 40, x: FIELD_X + 120, y: FIELD_Y[0] + 30 },
  { f: 70, x: FIELD_X + 120, y: FIELD_Y[1] + 30 },
  { f: 100, x: FIELD_X + 120, y: FIELD_Y[2] + 30 },
  { f: 138, x: SUBMIT.x + SUBMIT.w / 2, y: SUBMIT.y + SUBMIT.h / 2 },
  { f: 200, x: SUBMIT.x + SUBMIT.w / 2 + 40, y: SUBMIT.y + SUBMIT.h / 2 + 30 },
];
export const DESKTOP_SUBMIT_FRAME = 150;

export const DesktopBrowser: React.FC<{ t: number; fps: number }> = ({ t, fps }) => {
  const cur = pathAt(t, desktopCursorPath);
  const trail = [1, 2, 3, 4, 5, 6].map((d) => pathAt(t - d, desktopCursorPath));
  const tabsOpen = [0, 16, 28].map((f) => easeOutCubic(prog(t, f, 10)));
  const click = prog(t, DESKTOP_SUBMIT_FRAME, 24);
  const submitted = prog(t, DESKTOP_SUBMIT_FRAME + 6, 14);
  const pageIn = springAt(t, 30, fps, { damping: 16, stiffness: 200 });
  return (
    <div style={{ position: 'absolute', width: DESKTOP.w, height: DESKTOP.h, borderRadius: radius.window, overflow: 'hidden', border: `1px solid ${colors.glassBorder}`, boxShadow: '0 40px 90px rgba(0,0,0,0.6)' }}>
      {/* wallpaper */}
      <div style={{ position: 'absolute', inset: 0, background: `radial-gradient(80% 70% at 70% 20%, ${withAlpha(ACCENT, 0.16)} 0%, rgba(0,0,0,0) 60%), linear-gradient(160deg, #10131B 0%, #07080C 100%)` }} />
      {/* OS menu bar (generic) */}
      <div style={{ position: 'absolute', left: 0, right: 0, top: 0, height: 36, background: 'rgba(255,255,255,0.05)', borderBottom: '1px solid rgba(255,255,255,0.07)', display: 'flex', alignItems: 'center', padding: '0 18px', gap: 18, fontFamily: fonts.sans, fontSize: 13, color: colors.textDim }}>
        <div style={{ width: 14, height: 14, borderRadius: 4, background: withAlpha(ACCENT, 0.8) }} />
        <span style={{ color: colors.text, fontWeight: 600 }}>Desktop</span>
        <span>File</span>
        <span>View</span>
        <div style={{ flex: 1 }} />
        <span style={{ fontFamily: fonts.mono }}>09:41</span>
      </div>
      {/* browser window */}
      <GlassCard w={BROWSER.w} h={BROWSER.h} r={18} style={{ left: BROWSER.x, top: BROWSER.y, background: '#0E1118' }}>
        {/* tab strip */}
        <div style={{ height: 46, display: 'flex', alignItems: 'flex-end', gap: 6, padding: '0 14px', background: 'rgba(255,255,255,0.03)' }}>
          <div style={{ display: 'flex', gap: 7, alignSelf: 'center', marginRight: 14 }}>
            {['#3a3d46', '#3a3d46', '#3a3d46'].map((c, i) => (
              <div key={i} style={{ width: 12, height: 12, borderRadius: 99, background: c }} />
            ))}
          </div>
          {mock.browserTabs.map((name, i) => {
            const o = tabsOpen[i];
            const active = (i === 2 && t >= 28) || (i === 1 && t >= 16 && t < 28) || (i === 0 && t < 16);
            return (
              <div
                key={name}
                style={{
                  width: 190 * o,
                  height: 36,
                  overflow: 'hidden',
                  opacity: o,
                  borderRadius: '10px 10px 0 0',
                  background: active ? '#171B24' : 'rgba(255,255,255,0.04)',
                  borderTop: active ? `2px solid ${ACCENT}` : '2px solid transparent',
                  display: 'flex',
                  alignItems: 'center',
                  padding: '0 14px',
                  boxSizing: 'border-box',
                  fontFamily: fonts.sans,
                  fontSize: 13,
                  color: active ? colors.text : colors.textDim,
                  whiteSpace: 'nowrap',
                }}
              >
                {name}
              </div>
            );
          })}
          <div style={{ alignSelf: 'center', marginLeft: 8, color: colors.textDim, fontSize: 20, fontFamily: fonts.sans }}>+</div>
        </div>
        {/* address bar */}
        <div style={{ height: 50, display: 'flex', alignItems: 'center', padding: '0 18px', background: '#171B24', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
          <div style={{ flex: 1, height: 32, borderRadius: radius.pill, background: 'rgba(255,255,255,0.06)', display: 'flex', alignItems: 'center', padding: '0 16px', fontFamily: fonts.mono, fontSize: 14, color: colors.textDim }}>
            {typed(mock.url, t, 28, 0.6)}
          </div>
        </div>
        {/* page: booking form */}
        <div style={{ position: 'absolute', left: 0, right: 0, top: 96, bottom: 0, padding: '40px 0 0 300px', opacity: pageIn, transform: `translateY(${(1 - pageIn) * 20}px)` }}>
          <div style={{ fontFamily: fonts.sans, fontWeight: 700, fontSize: 28, color: colors.text, letterSpacing: '-0.02em' }}>Book a meeting</div>
          <div style={{ fontFamily: fonts.sans, fontSize: 15, color: colors.textDim, marginTop: 6 }}>Filled in by the bot, at 4x speed</div>
        </div>
      </GlassCard>
      {/* form fields (desktop coordinates, so the cursor path lines up) */}
      {mock.form.map((f, i) => {
        const start = 40 + i * 30;
        const val = typed(f.value, t, start, 1);
        const focus = t >= start - 4 && t < start + 30;
        return (
          <div key={f.label} style={{ position: 'absolute', left: FIELD_X, top: FIELD_Y[i], width: 560, opacity: pageIn }}>
            <div style={{ fontFamily: fonts.sans, fontSize: 13, color: colors.textDim, marginBottom: 6 }}>{f.label}</div>
            <div
              style={{
                height: 44,
                borderRadius: 12,
                background: 'rgba(255,255,255,0.05)',
                border: `1px solid ${focus ? ACCENT : 'rgba(255,255,255,0.1)'}`,
                boxShadow: focus ? `0 0 0 3px ${withAlpha(ACCENT, 0.18)}` : 'none',
                display: 'flex',
                alignItems: 'center',
                padding: '0 14px',
                fontFamily: fonts.sans,
                fontSize: 16,
                color: colors.text,
              }}
            >
              {val}
            </div>
          </div>
        );
      })}
      <div
        style={{
          position: 'absolute',
          left: SUBMIT.x,
          top: SUBMIT.y,
          width: SUBMIT.w,
          height: SUBMIT.h,
          borderRadius: radius.pill,
          background: submitted > 0 ? withAlpha(ACCENT, 0.18) : ACCENT,
          border: `1px solid ${ACCENT}`,
          color: submitted > 0 ? ACCENT : colors.bg,
          fontFamily: fonts.sans,
          fontWeight: 700,
          fontSize: 17,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          gap: 10,
          opacity: pageIn,
          transform: `scale(${click > 0 && click < 0.4 ? 0.95 : 1})`,
        }}
      >
        {submitted > 0 ? (
          <>
            <ProgressTick p={0.8 + 0.2 * submitted} size={24} /> Submitted
          </>
        ) : (
          'Submit'
        )}
      </div>
      <Cursor x={cur.x} y={cur.y} trail={trail} click={click} />
    </div>
  );
};
