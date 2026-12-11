import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {COPY} from '../copy';
import {C, FONT, SPRING_CAM, SPRING_UI, T} from '../theme';
import {clamp, prog, sp} from '../lib';
import {glass} from '../components/Primitives';
import {LiquidGlass} from '../components/LiquidGlass';
import {Badge} from '../components/Creative';
import {TypewriterLine} from '../components/TextAnims';

// 3.0-8.0 s PROBLEM. Background: workspace window crowded with tabs. Midground/foreground:
// three Blender glass tiles drifting in depth (each lags the camera push, then settles with overshoot).
// Text: /text-typewriter "Too many tabs." / "Too little time."

const WIN_W = 1640;
const WIN_H = 800;

const Icon: React.FC<{kind: number}> = ({kind}) => {
  const p = {fill: 'none', stroke: '#fff', strokeWidth: 2.4, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
  return (
    <svg width={46} height={46} viewBox="0 0 24 24">
      {kind === 0 && (
        <>
          <rect x="3" y="5.5" width="18" height="13" rx="2.5" {...p} />
          <path d="M3.8 7l8.2 6 8.2-6" {...p} />
        </>
      )}
      {kind === 1 && (
        <>
          <path d="M4 20V10M10 20V5M16 20v-7M21 20H3" {...p} />
        </>
      )}
      {kind === 2 && (
        <>
          <rect x="3" y="4.5" width="18" height="12" rx="2" {...p} />
          <path d="M12 16.5V20M8.5 20h7M7 9h6M7 12h9" {...p} />
        </>
      )}
    </svg>
  );
};

const Tabs: React.FC<{f: number}> = ({f}) => {
  // tabs keep popping in while the line types: "too many tabs"
  const total = 15;
  return (
    <div style={{position: 'absolute', left: 150, top: 14, display: 'flex', gap: 8}}>
      {Array.from({length: total}).map((_, i) => {
        const st = i < 5 ? 0 : 110 + (i - 5) * 4;
        const s = i < 5 ? 1 : sp(f, st, SPRING_UI);
        return (
          <div
            key={i}
            style={{
              width: 88,
              height: 40,
              borderRadius: '12px 12px 4px 4px',
              background: i === 4 ? 'rgba(255,255,255,0.16)' : 'rgba(255,255,255,0.07)',
              border: '1px solid rgba(255,255,255,0.1)',
              transform: `scale(${s})`,
              transformOrigin: 'bottom center',
              opacity: clamp(s * 2),
              display: 'flex',
              alignItems: 'center',
              paddingLeft: 12,
              gap: 8,
            }}
          >
            <div style={{width: 12, height: 12, borderRadius: 6, background: 'rgba(255,255,255,0.45)'}} />
            <div style={{width: 40, height: 6, borderRadius: 3, background: 'rgba(255,255,255,0.18)'}} />
          </div>
        );
      })}
    </div>
  );
};

const TILE_IMG_W = 600; // tile face ~437 x 301 inside a 600 x 438 render box
const TILE_IMG_H = 438;

const Tile: React.FC<{f: number; i: number; cx: number; cy: number}> = ({f, i, cx, cy}) => {
  const lag = [3, 5, 7][i];
  const c = sp(f, T.push.from + lag, SPRING_UI); // lags the camera, settles with a soft overshoot
  const depth = 0.18 + 0.82 * c;
  const t = Math.max(f - 100, 0) / 30;
  const drift = clamp((f - 96) / 20);
  const dy = 7 * Math.sin(t * 1.25 + i * 1.9) * drift;
  const dz = 0.014 * Math.sin(t * 0.95 + i * 1.7) * drift;
  const ry = (i - 1) * 4 + 2.5 * Math.sin(t * 0.7 + i) * drift;
  const rx = 3 * Math.sin(t * 0.6 + i * 0.8) * drift;
  const op = clamp(c * 3);
  const x = 960 + (cx - 960) * depth;
  const y = 540 + (cy - 540) * depth + dy;
  // star-matte exit: tiles keep their own depth (scale) while the scene recedes
  return (
    <div
      style={{
        position: 'absolute',
        left: x - TILE_IMG_W / 2,
        top: y - TILE_IMG_H / 2,
        width: TILE_IMG_W,
        height: TILE_IMG_H,
        transform: `perspective(1400px) scale(${depth * (1 + dz)}) rotateY(${ry}deg) rotateX(${rx}deg)`,
      }}
    >
      {/* soft contact shadow */}
      <div
        style={{
          position: 'absolute',
          left: 110,
          right: 110,
          top: 330,
          opacity: op,
          height: 50,
          borderRadius: '50%',
          background: 'radial-gradient(closest-side, rgba(0,0,0,0.45), rgba(0,0,0,0))',
          filter: 'blur(6px)',
          transform: `translateY(${18 - dy * 0.6}px)`,
        }}
      />
      {/* liquid glass tile (refracts the coloured app content in the window behind it) */}
      <LiquidGlass w={436} h={300} radius={34} bezel={34} refract={56} frost={3} tint={0.24} opacity={op} style={{position: 'absolute', left: 82, top: 69}} />
      <div style={{position: 'absolute', left: 82 + 34, top: 69 + 34, display: 'flex', alignItems: 'center', gap: 18, opacity: op}}>
        <Icon kind={i} />
        <div style={{fontFamily: FONT, fontWeight: 600, fontSize: 48, color: C.white, letterSpacing: '-0.01em'}}>{COPY.problem.tiles[i]}</div>
      </div>
      {/* notification badge: counts keep climbing while "Too many tabs." types */}
      <div style={{position: 'absolute', left: 82 + 436 - 44, top: 69 - 22}}>
        <Badge f={f} start={[118, 128, 138][i]} from={[3, 1, 2][i]} to={[99, 27, 14][i]} />
      </div>
      {[0, 1, 2].map((k) => (
        <div
          key={k}
          style={{
            position: 'absolute',
            left: 82 + 36,
            top: 69 + 150 + k * 34,
            width: [330, 270, 200][k],
            height: 14,
            borderRadius: 7,
            background: 'rgba(255,255,255,0.22)',
            opacity: op,
          }}
        />
      ))}
    </div>
  );
};

export const Problem: React.FC = () => {
  const f = useCurrentFrame();
  const appear = clamp((f - 70) / 8);
  const c = sp(f, T.push.from, SPRING_CAM); // camera push, ~3.5% overshoot on landing
  const winScale = 0.34 + 0.66 * c;
  const t = f / 30;
  const camDrift = 1 + 0.012 * prog(f, 104, 226); // never fully static

  return (
    <AbsoluteFill style={{opacity: appear, transform: `scale(${camDrift})`}}>
      {/* background layer: crowded workspace window */}
      <div
        style={{
          position: 'absolute',
          left: 960 - WIN_W / 2,
          top: 540 - WIN_H / 2,
          width: WIN_W,
          height: WIN_H,
          transform: `scale(${winScale})`,
          ...glass(34, false, 18),
          background: 'linear-gradient(160deg, rgba(255,255,255,0.07), rgba(255,255,255,0.025))',
          overflow: 'hidden',
        }}
      >
        <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 64, borderBottom: '1px solid rgba(255,255,255,0.08)', background: 'rgba(255,255,255,0.03)'}} />
        <div style={{position: 'absolute', left: 30, top: 26, display: 'flex', gap: 10}}>
          {[0, 1, 2].map((k) => (
            <div key={k} style={{width: 14, height: 14, borderRadius: 7, background: 'rgba(255,255,255,0.25)'}} />
          ))}
        </div>
        <Tabs f={f} />
        {/* busy app content behind the tiles (Mail red, Sheets green, Slides yellow): gives the glass colour to bend */}
        {[
          {x: 360, c: '#EA4335'},
          {x: 840, c: '#34A853'},
          {x: 1320, c: '#FBBC04'},
        ].map((b, k) => (
          <React.Fragment key={k}>
            <div
              style={{
                position: 'absolute',
                left: b.x - 150 + Math.sin(t * 0.8 + k) * 14,
                top: 150,
                width: 300,
                height: 200,
                borderRadius: 40,
                background: `radial-gradient(closest-side, ${b.c}, ${b.c}00)`,
                opacity: 0.75,
                filter: 'blur(10px)',
              }}
            />
            {[0, 1, 2].map((l) => (
              <div
                key={l}
                style={{
                  position: 'absolute',
                  left: b.x - 230,
                  top: 140 + l * 70,
                  width: 460,
                  height: 3,
                  borderRadius: 2,
                  background: l === 1 ? 'rgba(255,255,255,0.5)' : 'rgba(138,180,248,0.35)',
                }}
              />
            ))}
          </React.Fragment>
        ))}
        {/* faint background busy-ness, far from the text area */}
        <div style={{position: 'absolute', left: 60, top: 110, width: 340, height: 12, borderRadius: 6, background: 'rgba(255,255,255,0.06)', transform: `translateX(${Math.sin(t) * 4}px)`}} />
      </div>
      {/* midground: glass tiles */}
      {[0, 1, 2].map((i) => (
        <Tile key={i} f={f} i={i} cx={960 + (i - 1) * 480} cy={392} />
      ))}
      {/* foreground: typewriter line on a clean area */}
      <div style={{position: 'absolute', left: 592, top: 600}}>
        <TypewriterLine f={f} text={COPY.problem.line1} start={112} fpc={2} size={96} weight={700} caretUntil={146} />
      </div>
      <div style={{position: 'absolute', left: 592, top: 716}}>
        <TypewriterLine f={f} text={COPY.problem.line2} start={148} fpc={2} size={96} weight={700} showCaret={f >= 146} />
      </div>
    </AbsoluteFill>
  );
};
