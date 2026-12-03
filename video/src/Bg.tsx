import React from 'react';
import {AbsoluteFill} from 'remotion';
import {BgName, a, E} from './theme';

// The five gradients the creator supplied (sampled from his background clip), rebuilt in CSS so they never band.
const GRADS: Record<BgName, string> = {
  dark: 'linear-gradient(180deg,#000000 0%,#06010d 20%,#14022a 44%,#2a0658 66%,#3b0a75 80%,#4e0093 100%)',
  purple: 'linear-gradient(180deg,#ffffff 0%,#f9f0fe 25%,#e7cdff 50%,#d19afe 75%,#ba68fd 100%)',
  blue: 'linear-gradient(180deg,#ffffff 0%,#f4f5fe 25%,#d8dcfb 50%,#b4b8fa 75%,#8d96f8 100%)',
  pink: 'linear-gradient(180deg,#ffffff 0%,#fbf3fc 25%,#f8d9f8 50%,#f3b6f2 75%,#eb90ea 100%)',
  grey: 'linear-gradient(180deg,#ffffff 0%,#f4f4f4 25%,#dadada 50%,#b6b6b6 75%,#919191 100%)',
};

const Orb: React.FC<{x: number; y: number; r: number; c: string}> = ({x, y, r, c}) => (
  <div
    style={{
      position: 'absolute',
      left: x - r,
      top: y - r,
      width: r * 2,
      height: r * 2,
      borderRadius: '50%',
      background: `radial-gradient(circle, ${c} 0%, transparent 68%)`,
    }}
  />
);

export const BgLayer: React.FC<{name: BgName; f: number}> = ({name, f}) => {
  const t = f / 30;
  const dx = Math.sin(t * 0.21) * 130;
  const dy = Math.cos(t * 0.17) * 60;
  return (
    <AbsoluteFill style={{background: GRADS[name], overflow: 'hidden'}}>
      {name === 'dark' ? (
        <>
          <Orb x={960 + dx} y={500 + dy} r={330} c="rgba(72,52,190,0.50)" />
          <Orb x={380 - dx * 0.7} y={900 + dy * 0.6} r={520} c="rgba(150,40,255,0.22)" />
          <Orb x={1580 + dx * 0.5} y={860 - dy} r={460} c="rgba(255,60,170,0.13)" />
          <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 55%, transparent 45%, rgba(0,0,0,0.42) 100%)'}} />
        </>
      ) : (
        <>
          <Orb x={520 + dx} y={330 + dy} r={520} c="rgba(255,255,255,0.75)" />
          <Orb x={1500 - dx} y={760 - dy} r={520} c="rgba(255,255,255,0.32)" />
          <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, transparent 55%, rgba(40,10,90,0.10) 100%)'}} />
        </>
      )}
    </AbsoluteFill>
  );
};

export type BgCue = {from: number; name: BgName};

/** Persistent background: cross-dissolves (24 f) whenever the cue changes, drifts all the time. */
export const BackgroundTrack: React.FC<{cues: BgCue[]; f: number}> = ({cues, f}) => {
  let i = 0;
  for (let k = 0; k < cues.length; k++) if (cues[k].from <= f) i = k;
  const cur = cues[i];
  const prev = i > 0 ? cues[i - 1] : null;
  const X = 16;
  const p = prev ? a(f, cur.from, X, 0, 1, E.inOut) : 1;
  return (
    <AbsoluteFill>
      {prev && p < 1 ? <BgLayer name={prev.name} f={f} /> : null}
      <AbsoluteFill style={{opacity: p}}>
        <BgLayer name={cur.name} f={f} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
