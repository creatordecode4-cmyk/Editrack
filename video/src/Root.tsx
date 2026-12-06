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
import {GHS_FRAMES, GitHubSaaS} from './GitHubSaaS';
import {BAD_PER, BadResults, GH_FRAMES, GOOD_PER, GitHubSteps, GoodResults, TOON_FRAMES, Toon, ToonProps} from './Extras';

const TOONS: Record<string, ToonProps> = {
  ToonClaude: {bg: 'extras/scene1.jpg', vid: 'extras/scene1.mp4', cam: 'panR', icons: [{kind: 'question', side: -1, at: 20, swapTo: 'claude', swapAt: 62, x: 500, y: 350, enter: 'pop', size: 230}, {kind: 'bulb', side: -1, at: 88, x: 840, y: 190, enter: 'spin', size: 170}]},
  ToonGemini: {bg: 'extras/scene2.jpg', vid: 'extras/scene2.mp4', cam: 'in', icons: [{kind: 'claude', side: 1, at: 18, x: 1230, y: 360, enter: 'slide', size: 230}, {kind: 'gemini', side: 1, at: 60, x: 1590, y: 620, enter: 'slide', size: 230}]},
  ToonBlender: {bg: 'extras/scene3.jpg', vid: 'extras/scene3.mp4', cam: 'out', icons: [{kind: 'claude', side: -1, at: 20, x: 400, y: 430, enter: 'drop'}, {kind: 'blender', side: 1, at: 48, x: 1500, y: 470, enter: 'drop'}, {kind: 'bulb', side: -1, at: 90, x: 672, y: 215, enter: 'spin', size: 170}]},
  ToonGitHub: {bg: 'extras/scene4.jpg', vid: 'extras/scene4.mp4', cam: 'tiltUp', icons: [{kind: 'github', side: -1, at: 22, x: 560, y: 270, enter: 'drop', size: 230}, {kind: 'claude', side: 1, at: 66, x: 1370, y: 250, enter: 'spin', size: 230}]},
  ToonRef: {bg: 'extras/desk.jpg', cam: 'in', icons: [{kind: 'gemini', side: -1, at: 18, x: 470, y: 600, enter: 'pop', size: 220}, {kind: 'claude', side: 1, at: 50, x: 1450, y: 600, enter: 'pop', size: 220}, {kind: 'question', side: 1, at: 84, swapTo: 'bulb', swapAt: 126, x: 960, y: 760, enter: 'pop', size: 170, link: [0, 1]}]},
  ToonNotebook: {bg: 'extras/scene5.jpg', vid: 'extras/scene5.mp4', cam: 'shake', pulse: 'radial-gradient(circle at 50% 50%, rgba(255,40,40,0) 30%, rgba(255,30,30,.9) 100%)', icons: [{kind: 'bug', side: -1, at: 24, x: 340, y: 330, enter: 'pop'}, {kind: 'bug', side: 1, at: 52, x: 1400, y: 200, enter: 'drop', size: 170}, {kind: 'bug', side: -1, at: 80, x: 430, y: 640, enter: 'slide', size: 150}, {kind: 'bug', side: 1, at: 104, x: 1560, y: 660, enter: 'spin', size: 150}]},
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
    <Composition id="GitHubSaaS" component={() => <FontGate C={GitHubSaaS} />} width={W} height={H} fps={FPS} durationInFrames={GHS_FRAMES} />
    {Object.entries(TOONS).map(([id, p]) => (
      <Composition key={id} id={id} component={Toon} defaultProps={p} width={W} height={H} fps={FPS} durationInFrames={TOON_FRAMES} />
    ))}
  </>
);

