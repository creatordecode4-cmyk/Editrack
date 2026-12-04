import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BgName, a, E} from './theme';

/* Premium animated backgrounds, built in code (no stock clips):
   base gradient (the creator's five colour families) + slow aurora blobs + a masked dot grid that
   travels a little on every scene change (camera feel) + thin breathing rings + dust + static grain. */
const GRADS: Record<BgName, string> = {
  dark: 'linear-gradient(180deg,#000000 0%,#06010d 20%,#14022a 44%,#2a0658 66%,#3b0a75 80%,#4e0093 100%)',
  purple: 'linear-gradient(180deg,#ffffff 0%,#f9f0fe 25%,#e7cdff 50%,#d19afe 75%,#ba68fd 100%)',
  blue: 'linear-gradient(180deg,#ffffff 0%,#f4f5fe 25%,#d8dcfb 50%,#b4b8fa 75%,#8d96f8 100%)',
  pink: 'linear-gradient(180deg,#ffffff 0%,#fbf3fc 25%,#f8d9f8 50%,#f3b6f2 75%,#eb90ea 100%)',
  grey: 'linear-gradient(180deg,#ffffff 0%,#f4f4f6 25%,#dcdbe2 50%,#b9b7c4 75%,#9794a6 100%)',
};
// two tinted aurora colours per light tone
const TINT: Record<BgName, [string, string]> = {
  dark: ['', ''],
  purple: ['rgba(150,70,255,0.30)', 'rgba(255,110,200,0.24)'],
  blue: ['rgba(80,100,255,0.30)', 'rgba(170,100,255,0.22)'],
  pink: ['rgba(235,80,215,0.28)', 'rgba(255,150,120,0.22)'],
  grey: ['rgba(120,110,160,0.26)', 'rgba(170,110,255,0.16)'],
};

const Orb: React.FC<{x: number; y: number; r: number; c: string; sx?: number}> = ({x, y, r, c, sx = 1}) => (
  <div
    style={{
      position: 'absolute',
      left: x - r * sx,
      top: y - r,
      width: r * 2 * sx,
      height: r * 2,
      borderRadius: '50%',
      background: `radial-gradient(closest-side, ${c} 0%, transparent 100%)`,
    }}
  />
);

const rnd = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};
const DUST = Array.from({length: 22}, (_, k) => ({x: rnd(k) * 1920, y: rnd(k + 50) * 1200, s: 3 + rnd(k + 90) * 6, v: 0.18 + rnd(k + 130) * 0.5, ph: rnd(k + 170) * 6.28}));

const Grain: React.FC<{o: number}> = ({o}) => (
  <AbsoluteFill style={{mixBlendMode: 'overlay', opacity: o}}>
    {[0, 1, 2, 3].map((cx) => [0, 1, 2].map((cy) => <Img key={`${cx}-${cy}`} src={staticFile('bg/grain.png')} style={{position: 'absolute', left: cx * 512, top: cy * 512, width: 512, height: 512}} />))}
  </AbsoluteFill>
);

export const BgLayer: React.FC<{name: BgName; f: number; travel?: number}> = ({name, f, travel = 0}) => {
  const t = f / 30;
  const dx = Math.sin(t * 0.21) * 150;
  const dy = Math.cos(t * 0.17) * 70;
  const dark = name === 'dark';
  const gy = -(f * 0.22 + travel) % 46;
  const gx = (Math.sin(t * 0.1) * 20) % 46;
  const dot = dark ? 'rgba(255,255,255,0.15)' : 'rgba(40,14,90,0.13)';
  const ring = dark ? 'rgba(255,255,255,0.07)' : 'rgba(255,255,255,0.6)';
  const par = travel * 0.35;
  return (
    <AbsoluteFill style={{background: GRADS[name], overflow: 'hidden'}}>
      {dark ? (
        <>
          <Orb x={960 + dx} y={470 + dy - (par % 60) * 0.3} r={380} c="rgba(78,56,205,0.50)" sx={1.5} />
          <Orb x={300 - dx * 0.7} y={930 + dy * 0.6} r={560} c="rgba(150,40,255,0.26)" />
          <Orb x={1640 + dx * 0.5} y={880 - dy} r={500} c="rgba(255,60,170,0.16)" />
          <Orb x={1500 - dx * 0.4} y={120 + dy * 0.5} r={420} c="rgba(60,90,255,0.14)" sx={1.4} />
          <Orb x={960} y={1130} r={300} c="rgba(255,150,90,0.10)" sx={3.4} />
          <AbsoluteFill style={{background: 'radial-gradient(ellipse 70% 42% at 50% -6%, rgba(150,120,255,0.20) 0%, transparent 100%)'}} />
        </>
      ) : (
        <>
          <Orb x={520 + dx} y={300 + dy} r={560} c="rgba(255,255,255,0.80)" />
          <Orb x={1560 - dx * 0.8} y={820 - dy} r={560} c={TINT[name][0]} sx={1.3} />
          <Orb x={260 + dx * 0.6} y={980 + dy * 0.7} r={480} c={TINT[name][1]} sx={1.4} />
          <Orb x={1500 - dx} y={200 - dy * 0.5} r={420} c="rgba(255,255,255,0.55)" />
        </>
      )}
      {/* thin rings rising from below the frame */}
      {[0, 1, 2].map((k) => {
        const r = 760 + k * 250 + Math.sin(t * 0.25 + k) * 26;
        return <div key={k} style={{position: 'absolute', left: 960 - r, top: 1560 - r, width: r * 2, height: r * 2, borderRadius: '50%', border: `1.5px solid ${ring}`, opacity: 1 - k * 0.28}} />;
      })}
      {/* dot grid, strongest in a soft band, fading to the edges */}
      <AbsoluteFill
        style={{
          backgroundImage: `radial-gradient(${dot} 1.5px, transparent 2.1px)`,
          backgroundSize: '46px 46px',
          backgroundPosition: `${gx}px ${gy}px`,
          WebkitMaskImage: 'radial-gradient(ellipse 78% 72% at 50% 46%, #000 12%, rgba(0,0,0,0.35) 52%, transparent 82%)',
          maskImage: 'radial-gradient(ellipse 78% 72% at 50% 46%, #000 12%, rgba(0,0,0,0.35) 52%, transparent 82%)',
        }}
      />
      {/* dust */}
      {DUST.map((d, k) => {
        const y = (((d.y - f * d.v - travel * 0.5) % 1200) + 1200) % 1200 - 60;
        const tw = 0.55 + 0.45 * Math.sin(t * 0.9 + d.ph);
        return <div key={k} style={{position: 'absolute', left: d.x + Math.sin(t * 0.3 + d.ph) * 18, top: y, width: d.s * 2, height: d.s * 2, borderRadius: '50%', background: `radial-gradient(closest-side, ${dark ? 'rgba(255,255,255,0.9)' : 'rgba(255,255,255,1)'} 0%, transparent 100%)`, opacity: (dark ? 0.34 : 0.75) * tw}} />;
      })}
      {dark ? <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 52%, transparent 46%, rgba(0,0,0,0.44) 100%)'}} /> : <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, transparent 55%, rgba(40,10,90,0.10) 100%)'}} />}
      <Grain o={dark ? 0.2 : 0.14} />
    </AbsoluteFill>
  );
};

export type BgCue = {from: number; name: BgName};

/** Persistent background: cross-dissolves whenever the cue changes, drifts all the time,
 *  and the grid/dust travel a little at every scene start (`starts`) so cuts feel like camera moves. */
export const BackgroundTrack: React.FC<{cues: BgCue[]; f: number; starts?: number[]}> = ({cues, f, starts = []}) => {
  let i = 0;
  for (let k = 0; k < cues.length; k++) if (cues[k].from <= f) i = k;
  const cur = cues[i];
  const prev = i > 0 ? cues[i - 1] : null;
  const X = 16;
  const p = prev ? a(f, cur.from, X, 0, 1, E.inOut) : 1;
  let travel = 0;
  for (const s of starts) {
    if (s - 8 > f) break;
    travel += a(f, s - 8, 30, 0, 92, E.inOut);
  }
  return (
    <AbsoluteFill>
      {prev && p < 1 ? <BgLayer name={prev.name} f={f} travel={travel} /> : null}
      <AbsoluteFill style={{opacity: p}}>
        <BgLayer name={cur.name} f={f} travel={travel} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
