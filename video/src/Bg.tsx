import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BgName, a, E} from './theme';

/* Backgrounds: four-corner mesh gradients.
   blue / pink / purple are the creator's own backgrounds (corner colours sampled from his file);
   dark and sky are built here in the same structure. On top: a slow flow of the mesh itself,
   one drifting light, dust in three depth tiers and a little static grain against banding. */
type Mesh = {tl: string; tr: string; bl: string; br: string};
const MESH: Partial<Record<BgName, Mesh>> = {
  blue: {tl: '#625ae0', tr: '#eae8fa', bl: '#e8e6f8', br: '#6859e1'},
  pink: {tl: '#ca8abb', tr: '#f7f1f6', bl: '#f6ebf3', br: '#d0a3c7'},
  purple: {tl: '#9456d0', tr: '#f2ecf7', bl: '#b7aec0', br: '#a681d2'},
  sky: {tl: '#5f9cf0', tr: '#f0f5fe', bl: '#eef0fc', br: '#8f7df2'},
  dark: {tl: '#4a2fd6', tr: '#07040f', bl: '#0a0516', br: '#7a22c8'},
};

const hex = (c: string) => [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16));
const mix = (c0: string, c1: string, t: number) => {
  const x = hex(c0);
  const y = hex(c1);
  return `rgb(${x.map((v, k) => Math.round(v + (y[k] - v) * t)).join(',')})`;
};
const N = 10;
/** left -> right ramp with a smoothstep profile, shifted by `sh` percent */
const row = (c0: string, c1: string, sh: number) => {
  const stops: string[] = [];
  for (let k = 0; k <= N; k++) {
    const t = k / N;
    stops.push(`${mix(c0, c1, t * t * (3 - 2 * t))} ${(t * 100 + sh).toFixed(2)}%`);
  }
  return `linear-gradient(90deg, ${stops.join(', ')})`;
};

const rnd = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};
// far dust: small and faint, mid dust: larger and softer
const DUST = Array.from({length: 26}, (_, k) => ({x: rnd(k) * 1920, y: rnd(k + 50) * 1200, s: k % 3 === 0 ? 7 + rnd(k + 90) * 7 : 2.5 + rnd(k + 90) * 4, v: 0.16 + rnd(k + 130) * 0.42, ph: rnd(k + 170) * 6.28, near: k % 3 === 0}));

const Grain: React.FC<{o: number}> = ({o}) => (
  <AbsoluteFill style={{mixBlendMode: 'overlay', opacity: o}}>
    {[0, 1, 2, 3].map((cx) => [0, 1, 2].map((cy) => <Img key={`${cx}-${cy}`} src={staticFile('bg/grain.png')} style={{position: 'absolute', left: cx * 512, top: cy * 512, width: 512, height: 512}} />))}
  </AbsoluteFill>
);

// the creator's own still backgrounds (rotated to landscape, same 16:9 ratio, so nothing is stretched)
const PLATE: Partial<Record<BgName, string>> = {peach: 'bg/peach.jpg', rose: 'bg/rose.jpg'};

const PlateLayer: React.FC<{file: string; f: number; travel: number}> = ({file, f, travel}) => {
  const t = f / 30;
  const tr = travel / 92;
  // slow breathing drift, plus a small shift at every scene change
  const sc = 1.1 + Math.sin(t * 0.13) * 0.025;
  const x = Math.sin(t * 0.11) * 34 + Math.sin(tr * 0.8) * 22;
  const y = Math.cos(t * 0.09) * 20 + Math.cos(tr * 0.6) * 14;
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: '#f3dccf'}}>
      <Img src={staticFile(file)} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, transform: `translate(${x}px, ${y}px) scale(${sc})`}} />
      {DUST.map((d, k) => {
        const yy = (((d.y - f * d.v - travel * 0.4) % 1200) + 1200) % 1200 - 60;
        const tw = 0.6 + 0.4 * Math.sin(t * 0.9 + d.ph);
        return <div key={k} style={{position: 'absolute', left: d.x + Math.sin(t * 0.3 + d.ph) * 18, top: yy, width: d.s * 2, height: d.s * 2, borderRadius: '50%', background: 'radial-gradient(closest-side, rgba(255,255,255,1) 0%, transparent 100%)', opacity: 0.55 * tw * (d.near ? 0.42 : 1)}} />;
      })}
      <Grain o={0.12} />
    </AbsoluteFill>
  );
};

export const BgLayer: React.FC<{name: BgName; f: number; travel?: number}> = ({name, f, travel = 0}) => {
  const plate = PLATE[name];
  if (plate) return <PlateLayer file={plate} f={f} travel={travel} />;
  const t = f / 30;
  const m = MESH[name] ?? MESH.purple!;
  const dark = name === 'dark';
  const tr = travel / 92; // number of scene changes so far (fractional while one is happening)
  // the mesh itself flows: its ramps slide a few percent, and a little more at every scene change
  const hx = Math.sin(t * 0.23) * 6 + Math.sin(tr * 0.9) * 5;
  const hx2 = Math.sin(t * 0.19 + 1.7) * 6 - Math.sin(tr * 0.9) * 5;
  const vy = Math.cos(t * 0.17) * 7 + Math.cos(tr * 0.7) * 5;
  const mask = `linear-gradient(180deg, transparent ${vy.toFixed(2)}%, #000 ${(100 + vy).toFixed(2)}%)`;
  const lx = 960 + Math.sin(t * 0.21) * 420;
  const ly = 470 + Math.cos(t * 0.16) * 190;
  return (
    <AbsoluteFill style={{background: row(m.tl, m.tr, hx), overflow: 'hidden'}}>
      <AbsoluteFill style={{background: row(m.bl, m.br, hx2), WebkitMaskImage: mask, maskImage: mask}} />
      {/* one soft light drifting across */}
      <div style={{position: 'absolute', left: lx - 760, top: ly - 520, width: 1520, height: 1040, borderRadius: '50%', background: `radial-gradient(closest-side, ${dark ? 'rgba(120,96,255,0.22)' : 'rgba(255,255,255,0.20)'} 0%, transparent 100%)`}} />
      {dark ? <AbsoluteFill style={{background: 'radial-gradient(ellipse 60% 55% at 50% 50%, rgba(8,4,22,0.34) 0%, transparent 100%)'}} /> : null}
      {DUST.map((d, k) => {
        const y = (((d.y - f * d.v * (d.near ? 1.5 : 1) - travel * (d.near ? 0.8 : 0.4)) % 1200) + 1200) % 1200 - 60;
        const tw = 0.6 + 0.4 * Math.sin(t * 0.9 + d.ph);
        const o = (dark ? 0.34 : 0.8) * tw * (d.near ? 0.42 : 1);
        return <div key={k} style={{position: 'absolute', left: d.x + Math.sin(t * 0.3 + d.ph) * 18, top: y, width: d.s * 2, height: d.s * 2, borderRadius: '50%', background: 'radial-gradient(closest-side, rgba(255,255,255,1) 0%, transparent 100%)', opacity: o}} />;
      })}
      <Grain o={dark ? 0.16 : 0.1} />
    </AbsoluteFill>
  );
};

export type BgCue = {from: number; name: BgName};

/** how far the background has "travelled": it moves a little at every scene start, so cuts feel like camera moves */
export const travelAt = (f: number, starts: number[]) => {
  let travel = 0;
  for (const s of starts) {
    if (s - 8 > f) break;
    travel += a(f, s - 8, 30, 0, 92, E.inOut);
  }
  return travel;
};

/** Persistent background: cross-dissolves whenever the cue changes and flows all the time. */
export const BackgroundTrack: React.FC<{cues: BgCue[]; f: number; starts?: number[]}> = ({cues, f, starts = []}) => {
  let i = 0;
  for (let k = 0; k < cues.length; k++) if (cues[k].from <= f) i = k;
  const cur = cues[i];
  const prev = i > 0 ? cues[i - 1] : null;
  const X = 30; // one second cross-dissolve between background colours
  const p = prev ? a(f, cur.from, X, 0, 1, E.inOut) : 1;
  const travel = travelAt(f, starts);
  return (
    <AbsoluteFill>
      {prev && p < 1 ? <BgLayer name={prev.name} f={f} travel={travel} /> : null}
      <AbsoluteFill style={{opacity: p}}>
        <BgLayer name={cur.name} f={f} travel={travel} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/* Depth of field: the outer part of the frame is softly out of focus, the middle stays sharp.
   It blurs whatever is already drawn (scene + background), and HUD and captions sit above it, so text stays crisp. */
export const Foreground: React.FC<{dark: boolean; f: number; travel: number; o?: number}> = ({o = 1}) => {
  if (o <= 0) return null;
  const mask = 'radial-gradient(ellipse 66% 64% at 50% 48%, transparent 70%, rgba(0,0,0,0.5) 90%, #000 100%)';
  return (
    <AbsoluteFill
      style={{
        opacity: o,
        pointerEvents: 'none',
        backdropFilter: 'blur(3px)',
        WebkitBackdropFilter: 'blur(3px)',
        WebkitMaskImage: mask,
        maskImage: mask,
      }}
    />
  );
};
