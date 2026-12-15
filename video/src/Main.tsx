import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile} from 'remotion';
import {Background, BgSeg, BgName} from './components/Background';
import {Captions} from './components/Captions';
import {SceneWrap, TransitionOverlay, TDUR, TKind} from './components/Transitions';
import {Hook, Problem, Tools, Question} from './scenes/scenesA';
import {Myth, Reveal, Website} from './scenes/scenesB';
import {Export, Frames, Free, Warning} from './scenes/scenesC';
import {StyleSkill, Hire, StyleDoc, References} from './scenes/scenesD';
import {Teaser, Proof, Giveaway} from './scenes/scenesE';
import cueData from './data/cues.json';

export const TOTAL = 5082; // 169.4 s @ 30 fps
const FPS = 30;
const CUES = cueData as Record<string, number>; // seconds

const cueF = (name: string) => (CUES[name] !== undefined ? Math.round(CUES[name] * FPS) : undefined);

type SceneDef = {id: string; start: string; comp: React.FC<any>; props?: any; enter?: TKind; bg: BgName};

// scene starts are named cues (word starts, seconds) — see scripts/align.py
const SCENES: SceneDef[] = [
  {id: 'hook', start: '@0', comp: Hook, bg: 'silk'},
  {id: 'problem', start: 'claude_pro_scene', comp: Problem, enter: 'whip', bg: 'aura'},
  {id: 'tools', start: 'tools_scene', comp: Tools, enter: 'cut', bg: 'aura'},
  {id: 'teaser', start: 'teaser_scene', comp: Teaser, enter: 'star', bg: 'rose'},
  {id: 'proof', start: 'proof_scene', comp: Proof, enter: 'pan', bg: 'peach'},
  {id: 'giveaway', start: 'giveaway_scene', comp: Giveaway, enter: 'cut', bg: 'blush'},
  {id: 'question', start: 'q1_scene', comp: Question, props: {line1: 'AI exactly', line2: 'video edit kaise karta hai?', icon: 'video'}, enter: 'push', bg: 'silk'},
  {id: 'myth', start: 'myth_scene', comp: Myth, enter: 'fly', bg: 'peach'},
  {id: 'reveal', start: 'reveal_scene', comp: Reveal, enter: 'orbit', bg: 'reeded'},
  {id: 'website', start: 'website_scene', comp: Website, enter: 'glow', bg: 'blush'},
  {id: 'export', start: 'export_scene', comp: Export, enter: 'cut', bg: 'blush'},
  {id: 'frames', start: 'frames_scene', comp: Frames, enter: 'cut', bg: 'blush'},
  {id: 'free', start: 'free_scene', comp: Free, enter: 'leak', bg: 'silk'},
  {id: 'warning', start: 'warning_scene', comp: Warning, enter: 'scale', bg: 'dusk'},
  {id: 'skill', start: 'skill_scene', comp: StyleSkill, enter: 'morph', bg: 'reeded'},
  {id: 'hire', start: 'hire_scene', comp: Hire, enter: 'cut', bg: 'aura'},
  {id: 'styledoc', start: 'styledoc_scene', comp: StyleDoc, enter: 'cut', bg: 'aura'},
  {id: 'refs', start: 'refs_scene', comp: References, enter: 'circle', bg: 'rose'},
];

const startOf = (s: SceneDef) => (s.start === '@0' ? 0 : (cueF(s.start) ?? 0));

export const Main: React.FC = () => {
  const starts = SCENES.map(startOf);
  const bgSegs: BgSeg[] = [];
  SCENES.forEach((s, i) => {
    const from = starts[i];
    const to = i + 1 < SCENES.length ? starts[i + 1] : TOTAL;
    const last = bgSegs[bgSegs.length - 1];
    if (last && last.name === s.bg) last.to = to;
    else bgSegs.push({from, to, name: s.bg});
  });
  const warnI = SCENES.findIndex((s) => s.id === 'warning');
  return (
    <AbsoluteFill style={{background: '#F6E6D7'}}>
      <Background segs={bgSegs} />
      {SCENES.map((s, i) => {
        const st = starts[i];
        const en = i + 1 < SCENES.length ? starts[i + 1] : TOTAL;
        const nextEnter = SCENES[i + 1]?.enter;
        const preIn = s.enter ? Math.floor(TDUR[s.enter] / 2) : 0;
        const postOut = nextEnter ? Math.ceil(TDUR[nextEnter] / 2) : 0;
        const from = Math.max(0, st - preIn);
        const len = Math.min(TOTAL, en + postOut) - from;
        // cue helper in scene-local frames (relative to the scene's real start)
        const c = (name: string, fb = 0) => {
          const g = cueF(name);
          return (g === undefined ? st + fb : g) - from;
        };
        const Comp = s.comp;
        return (
          <Sequence key={s.id} from={from} durationInFrames={len} name={s.id}>
            <SceneWrap len={len} enter={s.enter} exit={nextEnter}>
              <Comp len={len} c={c} {...(s.props ?? {})} />
            </SceneWrap>
          </Sequence>
        );
      })}
      {SCENES.map((s, i) => (s.enter ? <TransitionOverlay key={`t${i}`} kind={s.enter} at={starts[i]} /> : null))}
      <Captions darkFrom={starts[warnI]} darkTo={starts[warnI + 1]} />
      <Audio src={staticFile('voice.mp3')} />
    </AbsoluteFill>
  );
};
