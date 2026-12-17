import React from 'react';
import {AbsoluteFill, Audio, staticFile, useCurrentFrame} from 'remotion';
import '@fontsource/playfair-display/400.css';
import '@fontsource/poppins/300.css';
import {C} from './theme';
import {LINES, SCENES, TRANSITIONS, VO_SRC} from './timeline';
import {SceneClip} from './components/SceneClip';
import {Transition} from './components/Transitions';
import {GlowLine} from './components/GlowLine';
import {EndCard} from './components/EndCard';
import {Finish} from './components/Finish';

const sceneAt = (f: number) => SCENES.find((r) => f >= r.start && f < r.end) ?? SCENES[SCENES.length - 1];
const renderScene = (id: number, f: number) => {
  const row = SCENES[id - 1];
  return row.folder ? <SceneClip row={row} frame={f} /> : <EndCard local={f - row.start} />;
};

export const AloeAd: React.FC = () => {
  const f = useCurrentFrame();
  const tr = TRANSITIONS.find((t) => f >= t.at - t.len / 2 && f < t.at + t.len / 2);
  let body: React.ReactNode;
  if (tr) {
    const a = sceneAt(tr.at - 1).id;
    const b = sceneAt(tr.at).id;
    body = (
      <Transition kind={tr.kind} frameInT={f - (tr.at - tr.len / 2)} len={tr.len}
        A={renderScene(a, f)} B={renderScene(b, f)} />
    );
  } else {
    body = renderScene(sceneAt(f).id, f);
  }
  return (
    <AbsoluteFill style={{background: C.void}}>
      {body}
      {LINES.map((l) => (
        <GlowLine key={l.text} {...l} />
      ))}
      <Finish />
      {/* Audio-ready slot: silent by design. Put the VO file in public/ and set VO_SRC in timeline.ts. */}
      {VO_SRC ? <Audio src={staticFile(VO_SRC)} /> : null}
    </AbsoluteFill>
  );
};
