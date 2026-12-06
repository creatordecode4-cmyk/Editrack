import React, {useEffect, useState} from 'react';
import {Composition, continueRender, delayRender} from 'remotion';
import '@fontsource/instrument-serif/400-italic.css';
import '@fontsource/instrument-serif/400.css';
import '@fontsource/jetbrains-mono/500.css';
import '@fontsource/jetbrains-mono/600.css';
import '@fontsource/jetbrains-mono/700.css';
import '@fontsource/caveat/700.css';
import {Main, TOTAL} from './Main';
import {Intro, INTRO_FRAMES} from './Intro';
import {MobileClip, MOB_FRAMES, PC_FRAMES, PcSad} from './Inserts';
import {FPS, H, W} from './theme';
import {BAD_PER, BadResults, GH_FRAMES, GOOD_PER, GitHubSteps, GoodResults, TOON_FRAMES, Toon, ToonProps} from './Extras';

const TOONS: Record<string, ToonProps> = {
  ToonClaude: {bg: 'extras/me_phone.jpg', icons: [{kind: 'question', side: -1, at: 22, swapTo: 'claude', swapAt: 62}, {kind: 'bulb', side: 1, at: 84}]},
  ToonGemini: {bg: 'extras/me_phone.jpg', icons: [{kind: 'claude', side: -1, at: 20}, {kind: 'gemini', side: 1, at: 62}]},
  ToonBlender: {bg: 'extras/me_phone.jpg', icons: [{kind: 'claude', side: -1, at: 20}, {kind: 'blender', side: 1, at: 50}, {kind: 'bulb', side: -1, at: 92}]},
  ToonGitHub: {bg: 'extras/me_phone.jpg', icons: [{kind: 'github', side: -1, at: 20}, {kind: 'claude', side: 1, at: 62}]},
  ToonNotebook: {bg: 'extras/me_notebook.jpg', prop: 'notebook', icons: [{kind: 'bug', side: -1, at: 36}, {kind: 'bug', side: 1, at: 66}, {kind: 'bug', side: -1, at: 96}]},
};

const FontGate: React.FC<{C?: React.FC}> = ({C = Main}) => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all([
      document.fonts.load('italic 400 40px "Instrument Serif"'),
      document.fonts.load('500 20px "JetBrains Mono"'),
      document.fonts.load('600 20px "JetBrains Mono"'),
      document.fonts.load('700 20px "JetBrains Mono"'),
      document.fonts.load('700 40px "Caveat"'),
    ])
      .catch(() => undefined)
      .then(() => continueRender(h));
  }, [h]);
  return <C />;
};
const IntroGate: React.FC = () => <FontGate C={Intro} />;
const PcGate: React.FC = () => <FontGate C={PcSad} />;
const MobGate: React.FC = () => <FontGate C={MobileClip} />;

export const Root: React.FC = () => (
  <>
    <Composition id="Main" component={FontGate} width={W} height={H} fps={FPS} durationInFrames={TOTAL} />
    <Composition id="Intro" component={IntroGate} width={W} height={H} fps={FPS} durationInFrames={INTRO_FRAMES} />
    <Composition id="PcSad" component={PcGate} width={W} height={H} fps={FPS} durationInFrames={PC_FRAMES} />
    <Composition id="Mobile" component={MobGate} width={W} height={H} fps={FPS} durationInFrames={MOB_FRAMES} />
    <Composition id="BadResults" component={BadResults} width={W} height={H} fps={FPS} durationInFrames={BAD_PER * 2} />
    <Composition id="GoodResults" component={GoodResults} width={W} height={H} fps={FPS} durationInFrames={GOOD_PER * 7} />
    <Composition id="GitHubSteps" component={() => <FontGate C={GitHubSteps} />} width={W} height={H} fps={FPS} durationInFrames={GH_FRAMES} />
    {Object.entries(TOONS).map(([id, p]) => (
      <Composition key={id} id={id} component={Toon} defaultProps={p} width={W} height={H} fps={FPS} durationInFrames={TOON_FRAMES} />
    ))}
  </>
);

