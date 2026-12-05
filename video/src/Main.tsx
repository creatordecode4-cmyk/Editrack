import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {a, BgName, FPS, TONES} from './theme';
import {BackgroundTrack, BgCue, Foreground, travelAt} from './Bg';
import {EXIT, Shell} from './lib';
import {Captions} from './Captions';
import {FaceWords} from './FaceWords';
import {Hud} from './Hud';
import {camera} from './camera';
import {CHAPTERS, STORY} from './storyboard';
import data from './data/captions.json';
import * as B from './scenes/basic';
import * as C from './scenes/custom';

const REG: Record<string, React.FC<any>> = {...(B as any), ...(C as any)};
const caps = data.caps as {i: number; s: number; e: number}[];
const segs = data.segs as [number, number, number][];
export const TOTAL = Math.round(data.total * FPS);

/** output frame of caption cue c (integer = caption start, fraction = part-way through it) */
const cue = (c: number) => {
  const k = Math.max(0, Math.min(Math.floor(c), caps.length - 1));
  const cp = caps[k];
  return (cp.s + (c - k) * (cp.e - cp.s)) * FPS;
};
const LEAD = 3;
/** how much each scene type is scaled up to fill the frame (p.zoom overrides) */
const ZOOM: Record<string, number> = {List: 1.16, Chat: 1.16, Prompt: 1.14, Repo: 1.1, Race: 1.12, Loop: 1.14, CopyMeter: 1.14, Compare: 1.1, Security: 1.1, Notebook: 1.08, BugDemo: 1.1, Gallery: 1.06, Devices: 1.08, PhoneLag: 1.06};

type Built = {k: number; start: number; dur: number; bg: BgName; type: string; noCap: boolean; p: any; base: number};
const build = (): {scenes: Built[]; bgCues: BgCue[]} => {
  const starts = STORY.map((s, k) => (k === 0 ? 0 : Math.max(0, Math.round(cue(s.i)) - LEAD)));
  let bg: BgName = 'blue';
  const bgCues: BgCue[] = [];
  const scenes = STORY.map((s, k) => {
    if (s.bg && (s.bg !== bg || k === 0)) {
      bg = s.bg;
      bgCues.push({from: Math.max(0, starts[k] - 15), name: bg}); // 30-frame dissolve centred on the cut
    }
    const start = starts[k];
    const end = k < STORY.length - 1 ? starts[k + 1] : TOTAL;
    let p = s.p ?? {};
    if (s.type === 'Face') {
      // map the scene window back onto the raw footage, piece by piece, so lips stay in sync across cuts
      const t0 = start / FPS;
      const t1 = end / FPS;
      const hit = segs.filter(([rs, re, os]) => os < t1 && os + (re - rs) > t0);
      const pieces = hit.map(([rs, , os], j) => {
        const so = j === 0 ? t0 : Math.max(os, t0);
        const eo = j === hit.length - 1 ? t1 : hit[j + 1][2];
        return {from: Math.round((so - t0) * FPS), dur: Math.max(1, Math.round((eo - so) * FPS) + 1), raw: Math.max(0, Math.round((rs + (so - os)) * FPS))};
      });
      p = {...p, pieces};
    }
    return {k, start, dur: end - start, bg, type: s.type, noCap: !!s.noCap, p, base: Math.floor(s.i)};
  });
  return {scenes, bgCues};
};
const {scenes: SCENES, bgCues: BG} = build();
const STARTS = SCENES.filter((s) => s.k > 0 && s.type !== 'Face').map((s) => s.start);

export const Main: React.FC = () => {
  const f = useCurrentFrame();
  let ci = 0;
  for (let k = 0; k < SCENES.length; k++) if (SCENES[k].start <= f) ci = k;
  const cur = SCENES[ci];
  const lf = f - cur.start;
  const isFace = cur.type === 'Face';
  const tone = TONES[isFace ? 'dark' : cur.bg];

  // no caption pill anywhere: graphics scenes carry their own text, face shots get kinetic keywords
  const capShow = 0;

  // chapter chip
  let capIdx = 0;
  for (let k = 0; k < caps.length; k++) if (caps[k].s * FPS <= f + LEAD) capIdx = k;
  const chap = CHAPTERS.find((c) => capIdx >= c.from && capIdx <= c.to);
  const hudOff = isFace || cur.type === 'Steps' || cur.type === 'ChapterTitle';
  const hudO = chap && !hudOff ? Math.min(a(lf, 6, 10, 0, 1), 1 - a(lf, cur.dur - 2, 6, 0, 1) * (ci < SCENES.length - 1 && ['Face', 'Steps', 'ChapterTitle'].includes(SCENES[ci + 1].type) ? 1 : 0)) : 0;

  return (
    <AbsoluteFill style={{background: '#000'}}>
      <BackgroundTrack cues={BG} f={f} starts={STARTS} />
      {/* scenes, newest underneath so the outgoing one zooms away on top */}
      {[...SCENES].reverse().map((s) => {
        const Comp = REG[s.type];
        const def = STORY[s.k];
        const last = s.k === SCENES.length - 1;
        const face = s.type === 'Face';
        const prevFace = s.k > 0 && SCENES[s.k - 1].type === 'Face';
        const nextFace = !last && SCENES[s.k + 1].type === 'Face';
        const enter = face || prevFace ? 'cut' : (def.enter ?? 'zoom');
        const exit = face || nextFace ? 'cut' : (def.exit ?? 'zoom');
        return (
          <Sequence key={s.k} from={s.start} durationInFrames={s.dur + (last || exit === 'cut' ? 0 : EXIT)} layout="none">
            <SceneHost s={s} Comp={Comp} enter={enter} exit={exit} first={s.k === 0} last={last} face={face} />
          </Sequence>
        );
      })}
      {/* depth of field: out-of-focus discs in front of the scene (not over the face) */}
      <Foreground dark={tone.dark} f={f} travel={travelAt(f, STARTS)} o={isFace ? 0 : 1} />
      {chap ? <Hud tone={tone} n={chap.n} name={chap.name} o={hudO} /> : null}
      <FaceWords f={f} />
      <Captions f={f} show={capShow} />
      <Audio src={staticFile('audio.wav')} />
    </AbsoluteFill>
  );
};

const SceneHost: React.FC<{s: Built; Comp: React.FC<any>; enter: any; exit: any; first: boolean; last: boolean; face: boolean}> = ({s, Comp, enter, exit, first, last, face}) => {
  const f = useCurrentFrame();
  const T = (x: number) => cue(s.base + x) - s.start;
  const tone = TONES[face ? 'dark' : s.bg];
  const c = camera(s.type, s.p, f, s.dur, T); // scene-aware camera (src/camera.ts)
  return (
    <Shell f={f} dur={s.dur} enter={enter} exit={exit} first={first} last={last} cam={0}>
      <AbsoluteFill style={{transform: `translate(${c.tx}px, ${c.ty}px) scale(${c.s})`, transformOrigin: c.origin}}>
        <AbsoluteFill style={{transform: `scale(${s.p.zoom ?? ZOOM[s.type] ?? 1})`, transformOrigin: '50% 485px'}}>
          <Comp f={f} dur={s.dur} tone={tone} T={T} p={s.p} />
        </AbsoluteFill>
      </AbsoluteFill>
    </Shell>
  );
};
