import React from 'react';
import { Img, staticFile } from 'remotion';
import { ACCENT, colors, fonts, withAlpha } from '../../theme';
import { mock } from '../../copy';
import { clamp, easeOutCubic, prog } from '../../lib/anim';
import screenJson from '../../../public/3d/phone_bed/screen.json';

/** Phone screen UI, designed at the 3D screen's aspect (0.069 x 0.152 m). */
export const SCREEN = { w: 414, h: 912 };

export const PhoneScreen: React.FC<{
  t: number;
  state: 'night' | 'morning';
  notifStart?: number; // frame the notifications start stacking
  children?: React.ReactNode; // extra layer (e.g. the landing bubble in S11)
}> = ({ t, state, notifStart = 0, children }) => {
  const night = state === 'night';
  return (
    <div
      style={{
        position: 'absolute',
        width: SCREEN.w,
        height: SCREEN.h,
        borderRadius: 46,
        overflow: 'hidden',
        background: night
          ? `radial-gradient(120% 70% at 50% 0%, ${withAlpha(ACCENT, 0.22)} 0%, rgba(0,0,0,0) 60%), linear-gradient(180deg, #0B1022 0%, #05060A 100%)`
          : 'linear-gradient(180deg, #1A1410 0%, #0B0907 100%)',
        fontFamily: fonts.sans,
        color: colors.text,
      }}
    >
      {/* status bar */}
      <div style={{ position: 'absolute', top: 22, left: 34, right: 34, display: 'flex', justifyContent: 'space-between', fontSize: 15, fontWeight: 600, opacity: 0.8 }}>
        <span>{night ? '2:14' : '7:02'}</span>
        <span style={{ fontFamily: fonts.mono, fontSize: 13 }}>100%</span>
      </div>
      {night ? (
        <>
          <div style={{ position: 'absolute', top: 96, width: '100%', textAlign: 'center', fontSize: 92, fontWeight: 300, letterSpacing: '-0.04em' }}>2:14</div>
          <div style={{ position: 'absolute', top: 210, width: '100%', textAlign: 'center', fontSize: 17, color: colors.textDim }}>Thursday</div>
          {mock.notifications.map((n, i) => {
            const a = easeOutCubic(prog(t, notifStart + i * 34, 16));
            // newest on top: older cards push down
            const newer = mock.notifications.filter((_, j) => j > i && t >= notifStart + j * 34).length;
            return (
              <div
                key={i}
                style={{
                  position: 'absolute',
                  left: 20,
                  right: 20,
                  top: 290 + newer * 96,
                  height: 84,
                  borderRadius: 22,
                  background: 'rgba(255,255,255,0.1)',
                  border: '1px solid rgba(255,255,255,0.12)',
                  padding: '14px 18px',
                  boxSizing: 'border-box',
                  opacity: a * (1 - 0.18 * newer),
                  transform: `translateY(${(1 - a) * -40}px) scale(${0.94 + 0.06 * a})`,
                  transition: 'none',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12.5, color: colors.textDim, fontWeight: 600 }}>
                  <span style={{ width: 18, height: 18, borderRadius: 6, background: ACCENT, display: 'inline-block' }} />
                  BOT · now
                </div>
                <div style={{ fontSize: 16, fontWeight: 700, marginTop: 5 }}>{n.title}</div>
                <div style={{ fontSize: 13.5, color: colors.textDim, marginTop: 1 }}>{n.body}</div>
              </div>
            );
          })}
        </>
      ) : (
        <>
          <div style={{ position: 'absolute', top: 80, left: 28, fontSize: 15, color: colors.textDim, fontWeight: 600 }}>Messages</div>
          {/* one clean message from the bot */}
          <div
            style={{
              position: 'absolute',
              top: 130,
              left: 24,
              right: 40,
              borderRadius: '26px 26px 26px 8px',
              background: 'rgba(255,255,255,0.1)',
              border: `1px solid ${withAlpha(ACCENT, 0.4)}`,
              padding: '22px 22px',
              opacity: easeOutCubic(prog(t, 6, 18)),
              transform: `translateY(${(1 - easeOutCubic(prog(t, 6, 18))) * 24}px)`,
            }}
          >
            <div style={{ fontSize: 24, fontWeight: 700, letterSpacing: '-0.02em', lineHeight: 1.2 }}>{mock.morningMessage}</div>
            <div style={{ marginTop: 16, display: 'flex', flexDirection: 'column', gap: 10 }}>
              {mock.morningSummary.map((s, i) => (
                <div key={s} style={{ display: 'flex', alignItems: 'center', gap: 10, fontSize: 16, color: colors.textDim, opacity: clamp((t - 26 - i * 8) / 10) }}>
                  <span style={{ width: 8, height: 8, borderRadius: 99, background: ACCENT }} />
                  {s}
                </div>
              ))}
            </div>
          </div>
        </>
      )}
      {children}
      {/* glass sheen */}
      <div style={{ position: 'absolute', inset: 0, background: 'linear-gradient(125deg, rgba(255,255,255,0.08) 0%, rgba(255,255,255,0) 35%)', pointerEvents: 'none' }} />
    </div>
  );
};

/** Solve the homography mapping the screen rect onto the 4 projected corners -> CSS matrix3d. */
const homography = (w: number, h: number, dst: number[][]) => {
  const src = [
    [0, 0],
    [w, 0],
    [w, h],
    [0, h],
  ];
  const A: number[][] = [];
  const b: number[] = [];
  for (let i = 0; i < 4; i++) {
    const [x, y] = src[i];
    const [u, v] = dst[i];
    A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]);
    b.push(u);
    A.push([0, 0, 0, x, y, 1, -v * x, -v * y]);
    b.push(v);
  }
  // Gaussian elimination
  const n = 8;
  for (let c = 0; c < n; c++) {
    let p = c;
    for (let r = c + 1; r < n; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
    [A[c], A[p]] = [A[p], A[c]];
    [b[c], b[p]] = [b[p], b[c]];
    for (let r = c + 1; r < n; r++) {
      const f = A[r][c] / A[c][c];
      for (let k = c; k < n; k++) A[r][k] -= f * A[c][k];
      b[r] -= f * b[c];
    }
  }
  const x = new Array(n).fill(0);
  for (let r = n - 1; r >= 0; r--) {
    let s = b[r];
    for (let k = r + 1; k < n; k++) s -= A[r][k] * x[k];
    x[r] = s / A[r][r];
  }
  const [h0, h1, h2, h3, h4, h5, h6, h7] = x;
  return `matrix3d(${h0},${h3},0,${h6},${h1},${h4},0,${h7},0,0,1,0,${h2},${h5},0,1)`;
};

const PLATE = { w: screenJson.width, h: screenJson.height };
const SCREEN_MATRIX = homography(SCREEN.w, SCREEN.h, screenJson.corners);
/** Phone position inside the plate (centre of the screen quad), for framing. */
export const PHONE_IN_PLATE = {
  x: screenJson.corners.reduce((a, c) => a + c[0], 0) / 4,
  y: screenJson.corners.reduce((a, c) => a + c[1], 0) / 4,
};
export const PLATE_SIZE = PLATE;

/** Phone on a bed: lighting stills crossfaded (light is additive, so this equals keyframing
 *  the light colour), plus the code-built screen mapped onto the 3D screen.
 *  Place it with `phoneX/phoneY`: where the phone should sit in the 1920x1080 frame. */
export const PhoneOnBed: React.FC<{
  night: number; // 0 = day, 1 = night
  morning?: number; // 0..1 morning on top
  phoneX: number;
  phoneY: number;
  scale?: number;
  screen: React.ReactNode; // a <PhoneScreen/>
  screenGlow?: number;
}> = ({ night, morning = 0, phoneX, phoneY, scale = 1, screen, screenGlow = 0.6 }) => {
  const left = phoneX - PHONE_IN_PLATE.x * scale;
  const top = phoneY - PHONE_IN_PLATE.y * scale;
  return (
    <div style={{ position: 'absolute', left, top, width: PLATE.w, height: PLATE.h, transform: `scale(${scale})`, transformOrigin: '0 0' }}>
      <Img src={staticFile('3d/phone_bed/day.png')} style={{ position: 'absolute', inset: 0 }} />
      <Img src={staticFile('3d/phone_bed/night.png')} style={{ position: 'absolute', inset: 0, opacity: night }} />
      {morning > 0 && <Img src={staticFile('3d/phone_bed/morning.png')} style={{ position: 'absolute', inset: 0, opacity: morning }} />}
      {/* screen light spilling on the duvet */}
      <div
        style={{
          position: 'absolute',
          left: PHONE_IN_PLATE.x - 520,
          top: PHONE_IN_PLATE.y - 420,
          width: 1040,
          height: 840,
          borderRadius: '50%',
          background: `radial-gradient(closest-side, ${withAlpha(ACCENT, 0.22 * screenGlow)} 0%, rgba(0,0,0,0) 100%)`,
          mixBlendMode: 'screen',
        }}
      />
      <div style={{ position: 'absolute', left: 0, top: 0, width: SCREEN.w, height: SCREEN.h, transformOrigin: '0 0', transform: SCREEN_MATRIX }}>{screen}</div>
    </div>
  );
};
