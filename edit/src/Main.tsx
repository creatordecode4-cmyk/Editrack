import React from 'react';
import {AbsoluteFill, Audio, Sequence, interpolate, spring, staticFile, useCurrentFrame} from 'remotion';
import {clamp} from './anim';
import {Background} from './components/Background';
import {Captions} from './components/Captions';
import {SPEAKER_RECT, Speaker, mixRect} from './components/Speaker';
import edit from './data/edit.json';
import type {Word} from './data/types';
import {ensureFonts} from './fonts';
import {RESOLVED} from './storyboard';
import {C, DARK, FPS, LIGHT, SANS, STAGE, ThemeCtx} from './theme';

ensureFonts();

const words = edit.words as Word[];

/** Quiet section index in the top-left corner: "03 — Game build" over a hairline of five ticks. */
const Header: React.FC<{label: string; step: number; light: number; o: number}> = ({label, step, light, o}) => {
  const col = light > 0.5 ? C.purple : '#FFFFFF';
  return (
    <div style={{position: 'absolute', left: 72, top: 276, opacity: o * 0.92, fontFamily: SANS, color: col}}>
      <div style={{display: 'flex', alignItems: 'baseline', gap: 14, fontSize: 25, fontWeight: 500, letterSpacing: '0.2em', textTransform: 'uppercase', textShadow: light > 0.5 ? 'none' : '0 2px 16px rgba(6,3,14,0.8)'}}>
        {step > 0 ? <span>0{step}</span> : null}
        {step > 0 ? <span style={{opacity: 0.5}}>—</span> : null}
        <span>{label}</span>
      </div>
      {step > 0 ? (
        <div style={{display: 'flex', gap: 6, marginTop: 12}}>
          {[1, 2, 3, 4, 5].map((k) => (
            <div key={k} style={{width: k === step ? 54 : 22, height: 3, borderRadius: 2, background: col, opacity: k <= step ? 1 : 0.3}} />
          ))}
        </div>
      ) : null}
    </div>
  );
};

export const Main: React.FC = () => {
  const frame = useCurrentFrame();
  let idx = 0;
  for (let i = 0; i < RESOLVED.length; i++) if (frame >= RESOLVED[i].from) idx = i;
  const cur = RESOLVED[idx];
  const prev = RESOLVED[Math.max(0, idx - 1)];
  const local = frame - cur.from;

  // one continuous talking-head window that glides between layouts
  const p = idx === 0 ? 1 : spring({frame: local, fps: FPS, config: {damping: 24, stiffness: 110, mass: 1}});
  const rect = mixRect(SPEAKER_RECT[prev.speaker], SPEAKER_RECT[cur.speaker], p);
  const light = idx === 0 ? (cur.light ? 1 : 0) : interpolate(local, [0, 10], [prev.light ? 1 : 0, cur.light ? 1 : 0], clamp);
  const glowY = STAGE[prev.speaker].y + (STAGE[cur.speaker].y - STAGE[prev.speaker].y) * p;
  // keep the slow push-in continuous while consecutive beats stay in the same layout
  let since = cur.from;
  for (let i = idx; i > 0 && RESOLVED[i - 1].speaker === cur.speaker; i--) since = RESOLVED[i - 1].from;
  const push = Math.min(1, (frame - since) / 300);
  const headerO = cur.label && !(cur.speaker === 'off' && local < 0) ? interpolate(local, [0, 8], [prev.label === cur.label ? 1 : 0, 1], clamp) : 0;

  return (
    <AbsoluteFill style={{fontFamily: SANS, backgroundColor: '#07040E'}}>
      <Background light={light} glowY={glowY} />
      <Speaker rect={rect} face={edit.face} light={light} push={push} />
      {RESOLVED.map((b, i) =>
        b.render ? (
          <Sequence key={i} from={b.from} durationInFrames={b.dur} layout="none">
            <ThemeCtx.Provider value={b.light ? LIGHT : DARK}>
              <AbsoluteFill>{b.render({dur: b.dur, mode: b.speaker, cues: b.cueFrames})}</AbsoluteFill>
            </ThemeCtx.Provider>
          </Sequence>
        ) : null,
      )}
      {cur.label ? <Header label={cur.label} step={cur.stepN} light={light} o={headerO} /> : null}
      <Captions words={words} light={light} />
      <Audio src={staticFile('cut.wav')} />
    </AbsoluteFill>
  );
};
