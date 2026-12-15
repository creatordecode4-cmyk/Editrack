import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {Background, BgSeg, BgName} from './components/Background';
import {Captions} from './components/Captions';
import {SceneWrap, TransitionOverlay, TDUR, TKind} from './components/Transitions';
import {ShotCam, MaybeBlur, Finish, Shot, camAt, PUNCH} from './components/Cinema';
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

/** Shot: [cut-on cue ('' = scene start), scale, focusX, focusY, rotateY, rotateX] */
type ShotDef = [string, number, number?, number?, number?, number?];

// lead: cues whose visuals must already be on screen right after the scene starts (no empty openings)
type SceneDef = {id: string; start: string; comp: React.FC<any>; props?: any; enter?: TKind; bg: BgName; shots: ShotDef[]; lead?: string[]};

// scene starts are named cues (word starts, seconds) — see scripts/distribute.py
// shots: macro (tilted, close) → front medium → wide from the other side; cuts land on spoken words
const SCENES: SceneDef[] = [
  {id: 'hook', start: '@0', comp: Hook, bg: 'silk', shots: [['', 1.0, 960, 430, 0], ['nobody', 1.18, 960, 400, -8, 4]]},
  {id: 'problem', start: 'claude_pro_scene', comp: Problem, enter: 'whip', bg: 'aura', shots: [['', 1.4, 520, 380, -12, 5], ['limits', 1.0, 960, 430, 7]]},
  {id: 'tools', start: 'tools_scene', comp: Tools, enter: 'cut', bg: 'aura', shots: [['', 1.3, 960, 300, 10, 4], ['higgsfield', 1.04, 960, 430, -5]], lead: ['images']},
  {id: 'teaser', start: 'teaser_scene', comp: Teaser, enter: 'star', bg: 'rose', shots: [['', 1.45, 960, 360, -14, 6], ['claudecode', 1.12, 960, 420, 4], ['honestly0', 1.0, 960, 430, 8]]},
  {id: 'proof', start: 'proof_scene', comp: Proof, enter: 'pan', bg: 'peach', shots: [['', 1.4, 760, 400, -12, 5], ['quality', 1.0, 960, 430, 7], ['teach', 1.16, 960, 400, -4]], lead: ['third']},
  {id: 'giveaway', start: 'giveaway_scene', comp: Giveaway, enter: 'cut', bg: 'blush', shots: [['', 1.35, 560, 360, 12, 4], ['aipro', 1.0, 960, 430, -6], ['comment1', 1.35, 1320, 600, -12, 5]], lead: ['lucky']},
  {id: 'question', start: 'q1_scene', comp: Question, props: {line1: 'AI exactly', line2: 'video edit kaise karta hai?', icon: 'video'}, enter: 'push', bg: 'silk', shots: [['', 1.12, 960, 380, -8, 5]]},
  {id: 'myth', start: 'myth_scene', comp: Myth, enter: 'fly', bg: 'peach', shots: [['', 1.4, 960, 440, -14, 6], ['premiere', 1.08, 960, 430, 4], ['wrong', 1.3, 960, 500, 10, 4], ['download', 1.0, 960, 430, -6]], lead: ['claude3', 'antigravity1', 'laptop']},
  {id: 'reveal', start: 'reveal_scene', comp: Reveal, enter: 'orbit', bg: 'reeded', shots: [['', 1.45, 420, 420, -16, 5], ['hyperframes1', 1.1, 760, 420, 5], ['coding1', 1.0, 960, 430, 8]]},
  {id: 'website', start: 'website_scene', comp: Website, enter: 'glow', bg: 'blush', shots: [['', 1.4, 960, 360, -12, 6], ['scroll', 1.1, 960, 420, 6], ['coding2', 1.0, 960, 430, -6]]},
  {id: 'export', start: 'export_scene', comp: Export, enter: 'cut', bg: 'blush', shots: [['', 1.45, 460, 340, -14, 5], ['animations', 1.0, 960, 430, 7], ['mp4', 1.12, 960, 430, -5]]},
  {id: 'frames', start: 'frames_scene', comp: Frames, enter: 'cut', bg: 'blush', shots: [['', 1.35, 960, 320, -10, 5], ['merge', 1.0, 960, 430, 7], ['final', 1.18, 960, 450, -6]], lead: ['frames1']},
  {id: 'free', start: 'free_scene', comp: Free, enter: 'leak', bg: 'silk', shots: [['', 1.35, 960, 300, 12, 5], ['free1', 1.0, 960, 430, -6]]},
  {id: 'warning', start: 'warning_scene', comp: Warning, enter: 'scale', bg: 'dusk', shots: [['', 1.18, 960, 430, -6], ['upload', 1.3, 620, 470, -12, 5], ['bekaar', 1.0, 960, 430, 8]]},
  {id: 'skill', start: 'skill_scene', comp: StyleSkill, enter: 'morph', bg: 'reeded', shots: [['', 1.3, 960, 400, -12, 5], ['skill', 1.08, 960, 430, 6]]},
  {id: 'hire', start: 'hire_scene', comp: Hire, enter: 'cut', bg: 'aura', shots: [['', 1.4, 480, 420, -12, 5], ['samjhate', 1.1, 900, 430, 6], ['same', 1.0, 960, 430, -6]], lead: ['hire']},
  {id: 'styledoc', start: 'styledoc_scene', comp: StyleDoc, enter: 'cut', bg: 'aura', shots: [['', 1.45, 720, 330, -14, 6], ['fonts', 1.1, 960, 420, 5], ['colors', 1.35, 1200, 540, 12, 4]]},
  {id: 'refs', start: 'refs_scene', comp: References, enter: 'circle', bg: 'rose', shots: [['', 1.3, 960, 380, 10, 5], ['identify', 1.0, 960, 430, -6]]},
];

const startOf = (s: SceneDef) => (s.start === '@0' ? 0 : (cueF(s.start) ?? 0));
const MIN_SHOT = 30; // never cut sooner than 1 s after the previous cut

const starts = SCENES.map(startOf);
const ends = SCENES.map((_, i) => (i + 1 < SCENES.length ? starts[i + 1] : TOTAL));
// shot lists in global frames
const SHOTS: Shot[][] = SCENES.map((s, i) => {
  const out: Shot[] = [];
  for (const [cue, sc, fx, fy, ry, rx] of s.shots) {
    const at = cue === '' ? starts[i] : cueF(cue);
    if (at === undefined) continue;
    const last = out[out.length - 1];
    if (last && (at - last.at < MIN_SHOT || ends[i] - at < MIN_SHOT)) continue;
    out.push({at, s: sc, fx, fy, ry, rx});
  }
  return out;
});

/** global camera state for the background (depth of field + parallax) */
const camGlobal = (f: number) => {
  let i = 0;
  for (let k = 0; k < starts.length; k++) if (f >= starts[k]) i = k;
  return camAt(SHOTS[i], f, ends[i]);
};

const SceneBody: React.FC<{i: number; from: number; len: number; children: React.ReactNode}> = ({i, from, len, children}) => {
  const f = useCurrentFrame();
  const s = SCENES[i];
  const nextEnter = SCENES[i + 1]?.enter;
  const g = f + from;
  const inEnter = s.enter ? f < TDUR[s.enter] + PUNCH : false;
  const inExit = nextEnter ? f > len - TDUR[nextEnter] - 2 : false;
  const inPunch = SHOTS[i].some((sh, k) => k > 0 && g >= sh.at - 2 && g < sh.at + PUNCH);
  return (
    <MaybeBlur active={inEnter || inExit || inPunch}>
      <SceneWrap len={len} enter={s.enter} exit={nextEnter}>
        <ShotCam shots={SHOTS[i]} offset={from} end={ends[i]} id={s.id} punchIn={s.enter === 'cut'} cutOut={nextEnter === 'cut'}>
          {children}
        </ShotCam>
      </SceneWrap>
    </MaybeBlur>
  );
};

export const Main: React.FC = () => {
  const bgSegs: BgSeg[] = [];
  SCENES.forEach((s, i) => {
    const last = bgSegs[bgSegs.length - 1];
    if (last && last.name === s.bg) last.to = ends[i];
    else bgSegs.push({from: starts[i], to: ends[i], name: s.bg});
  });
  const warnI = SCENES.findIndex((s) => s.id === 'warning');
  return (
    <AbsoluteFill style={{background: '#F6E6D7'}}>
      <Background segs={bgSegs} cam={camGlobal} />
      {SCENES.map((s, i) => {
        const st = starts[i];
        const en = ends[i];
        const nextEnter = SCENES[i + 1]?.enter;
        const preIn = s.enter ? Math.floor(TDUR[s.enter] / 2) : 0;
        const postOut = nextEnter ? Math.ceil(TDUR[nextEnter] / 2) : 0;
        const from = Math.max(0, st - preIn);
        const len = Math.min(TOTAL, en + postOut) - from;
        // cue helper in scene-local frames (relative to the scene's real start)
        const c = (name: string, fb = 0) => {
          const g = cueF(name);
          let t = g === undefined ? st + fb : g;
          const li = s.lead?.indexOf(name) ?? -1;
          if (li >= 0) t = Math.min(t, st + 10 + li * 12);
          return t - from;
        };
        const Comp = s.comp;
        return (
          <Sequence key={s.id} from={from} durationInFrames={len} name={s.id}>
            <SceneBody i={i} from={from} len={len}>
              <Comp len={len} c={c} {...(s.props ?? {})} />
            </SceneBody>
          </Sequence>
        );
      })}
      {SCENES.map((s, i) => (s.enter ? <TransitionOverlay key={`t${i}`} kind={s.enter} at={starts[i]} /> : null))}
      <Captions darkFrom={starts[warnI]} darkTo={starts[warnI + 1]} />
      <Finish total={TOTAL} />
      <Audio src={staticFile('voice.mp3')} />
    </AbsoluteFill>
  );
};
