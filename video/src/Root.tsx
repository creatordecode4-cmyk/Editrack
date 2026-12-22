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
  // reference-style set: same desk + night room, calm face, icons linked by glowing lines
  RefClaude: {bg: 'extras/desk.jpg', vid: 'extras/desk.mp4', cam: 'in', icons: [{kind: 'question', side: -1, at: 18, swapTo: 'claude', swapAt: 58, x: 470, y: 600, enter: 'pop', size: 220}, {kind: 'bulb', side: 1, at: 90, x: 960, y: 770, enter: 'pop', size: 150, link: [0]}]},
  RefGemini: {bg: 'extras/desk2.jpg', vid: 'extras/desk2.mp4', cam: 'out', icons: [{kind: 'claude', side: -1, at: 18, x: 430, y: 560, enter: 'pop', size: 220}, {kind: 'gemini', side: 1, at: 52, x: 1480, y: 560, enter: 'pop', size: 220}, {kind: 'question', side: 1, at: 86, swapTo: 'bulb', swapAt: 124, x: 1160, y: 800, enter: 'pop', size: 150, link: [0, 1]}]},
  RefBlender: {bg: 'extras/desk3.jpg', vid: 'extras/desk3.mp4', cam: 'in', icons: [{kind: 'claude', side: -1, at: 18, x: 430, y: 730, enter: 'pop', size: 220}, {kind: 'blender', side: 1, at: 50, x: 1500, y: 730, enter: 'pop', size: 220, link: [0]}, {kind: 'bulb', side: 1, at: 96, x: 1500, y: 430, enter: 'spin', size: 150, link: [1]}]},
  RefGitHub: {bg: 'extras/desk.jpg', vid: 'extras/desk.mp4', cam: 'out', icons: [{kind: 'github', side: -1, at: 18, x: 470, y: 600, enter: 'pop', size: 220}, {kind: 'claude', side: 1, at: 54, x: 1450, y: 600, enter: 'pop', size: 220}, {kind: 'bulb', side: 1, at: 92, x: 960, y: 770, enter: 'pop', size: 150, link: [0, 1]}]},
  RefBugs: {bg: 'extras/desk4.jpg', vid: 'extras/desk4.mp4', cam: 'in', icons: [{kind: 'bug', side: -1, at: 20, x: 400, y: 520, enter: 'pop', size: 190}, {kind: 'bug', side: 1, at: 44, x: 1520, y: 680, enter: 'pop', size: 160}, {kind: 'bug', side: -1, at: 68, x: 300, y: 840, enter: 'pop', size: 140}, {kind: 'question', side: 1, at: 100, x: 960, y: 800, enter: 'pop', size: 150, link: [1, 2]}]},
  ToonNotebook: {bg: 'extras/scene5.jpg', vid: 'extras/scene5.mp4', cam: 'shake', pulse: 'radial-gradient(circle at 50% 50%, rgba(255,40,40,0) 30%, rgba(255,30,30,.9) 100%)', icons: [{kind: 'bug', side: -1, at: 24, x: 340, y: 330, enter: 'pop'}, {kind: 'bug', side: 1, at: 52, x: 1400, y: 200, enter: 'drop', size: 170}, {kind: 'bug', side: -1, at: 80, x: 430, y: 640, enter: 'slide', size: 150}, {kind: 'bug', side: 1, at: 104, x: 1560, y: 660, enter: 'spin', size: 150}]},
};

// 8-second reference-style set (06-10): same night room, calm face, slow push-in
const REF8_FRAMES = 240;
const REF8: Record<string, ToonProps> = {
  Ref06Building: {bg: 'extras/b06.jpg', vid: 'extras/b06.mp4', cam: 'in', icons: [
    {kind: 'moon', side: -1, at: 18, x: 630, y: 330, enter: 'pop', size: 210, swaps: [{at: 54, to: 'sun'}, {at: 90, to: 'moon'}, {at: 146, to: 'sun'}, {at: 184, to: 'moon'}]},
    {kind: 'cube', side: 1, at: 112, x: 1390, y: 290, enter: 'pop', size: 190},
  ]},
  Ref07Problems: {bg: 'extras/b07.jpg', vid: 'extras/b07.mp4', cam: 'in', icons: [
    {kind: 'warning', side: -1, at: 18, x: 635, y: 290, enter: 'pop', size: 200, shake: true},
    {kind: 'bug', side: 1, at: 50, x: 1490, y: 230, enter: 'pop', size: 180, shake: true},
    {kind: 'bug', side: -1, at: 82, x: 300, y: 740, enter: 'pop', size: 160, shake: true},
  ]},
  Ref08Waiting: {bg: 'extras/b08.jpg', vid: 'extras/b08.mp4', cam: 'in', icons: [
    {kind: 'question', side: -1, at: 18, x: 615, y: 290, enter: 'pop', size: 190},
    {kind: 'loading', side: 1, at: 44, x: 1475, y: 260, enter: 'pop', size: 180, fill: [60, 200, 0.92]},
  ]},
  // 09/10: the joining line passes behind his head (feathered hole), so it never crosses his face
  Ref09Online: {bg: 'extras/b09.jpg', vid: 'extras/b09.mp4', cam: 'in', icons: [
    {kind: 'live', side: -1, at: 18, x: 430, y: 260, enter: 'pop', size: 180},
    {kind: 'controller', side: 1, at: 50, x: 1480, y: 250, enter: 'pop', size: 190, link: [0], behind: {x: 950, y: 330, rx: 300, ry: 360}},
  ]},
  Ref10CommentLink: {bg: 'extras/b10.jpg', vid: 'extras/b10.mp4', cam: 'in', icons: [
    {kind: 'chat', side: -1, at: 18, x: 430, y: 250, enter: 'pop', size: 180, link: [1], fly: true, linkAt: 96, behind: {x: 950, y: 320, rx: 300, ry: 360}},
    {kind: 'plane', side: 1, at: 60, x: 1480, y: 270, enter: 'pop', size: 180},
  ]},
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
    {Object.entries(REF8).map(([id, p]) => (
      <Composition key={id} id={id} component={Toon} defaultProps={p} width={W} height={H} fps={FPS} durationInFrames={REF8_FRAMES} />
    ))}
  </>
);

