// Component check sheets (gate 4). Not part of the film. Render a still with:
// npx remotion still Gallery out.png --props='{"sheet":"cards"}' --frame=60
import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from 'remotion';
import { Background, FinishFx } from '../components/bg/Background';
import { GridOverlay } from '../components/dev/GridOverlay';
import { CtaPill, FxDefs, GlassCard, LabelChip, LogoSlot, Finger } from '../components/ui/primitives';
import { MINI, MiniId } from '../components/ui/mini';
import { SplitPanels } from '../components/ui/SplitPanels';
import { DesktopBrowser } from '../components/ui/DesktopBrowser';
import { PhoneOnBed, PhoneScreen } from '../components/ui/Phone';
import { BotGrid, botGridSize, Bubble3D, ClockSweep, DraftCard, DRAFT, ShardBurst } from '../components/ui/scenesUi';
import { BounceWords, CaptionLine, GlowWords, KineticFlash, PixelType, toWords, TypewriterGlow } from '../components/text/TextAnims';
import { LightLeak, StarReveal } from '../components/camera/Camera';
import { FontGate } from '../lib/FontGate';
import { captions, chips, CTA, headlines, TAGLINE_SPECIAL_WORD, TAGLINE_UNOFFICIAL } from '../copy';
import { s3Cards } from '../theme';

export type GalleryProps = { sheet: string; grid?: boolean };

const Sheet: React.FC<GalleryProps> = ({ sheet, grid }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  let body: React.ReactNode = null;
  switch (sheet) {
    case 'cards': {
      const ids: MiniId[] = ['inbox', 'calendar', 'flights', 'research'];
      body = (
        <>
          <Background t={f} grid={{ o: 0.18, speed: 1 }} bokeh={{ o: 0.35 }} />
          {ids.map((id, i) => {
            const UI = MINI[id];
            const p = s3Cards.pos[i];
            return (
              <GlassCard key={id} w={s3Cards.w} h={s3Cards.h} style={{ left: p.x - s3Cards.w / 2, top: p.y - s3Cards.h / 2 }}>
                <UI w={s3Cards.w} h={s3Cards.h} t={f} mode="card" />
              </GlassCard>
            );
          })}
          <BounceWords words={toWords(headlines.s3.join(' '))} t={f} arrivals={[0, 30, 60, 90]} fps={fps} y={540} size={56} />
        </>
      );
      break;
    }
    case 'panels':
      body = (
        <>
          <Background t={f} glow={{ x: 960, y: 480, r: 900, o: 0.18 }} />
          <SplitPanels t={f} tickAt={[180, 210, 240, 270]} />
          <CaptionLine text={captions.s4} t={f} dur={400} />
        </>
      );
      break;
    case 'desktop':
      body = (
        <>
          <Background t={f} glow={{ x: 960, y: 420, r: 800, o: 0.2 }} />
          <div style={{ position: 'absolute', left: 160, top: 70, transform: 'scale(1)' }}>
            <DesktopBrowser t={f} fps={fps} />
          </div>
          <LabelChip text={chips.computer} size={18} style={{ position: 'absolute', left: 190, top: 112 }} />
          <PixelType text={headlines.s5} t={f} start={10} y={1010} size={40} />
        </>
      );
      break;
    case 'phone':
      body = (
        <>
          <Background t={f} glow={{ x: 400, y: 460, r: 500, o: 0.12 }} />
          <PhoneOnBed night={0.85} phoneX={1340} phoneY={540} screen={<PhoneScreen t={f} state="night" notifStart={0} />} />
          <div style={{ position: 'absolute', left: 170, top: 300 }}>
            <ClockSweep u={0.7} size={360} />
          </div>
          <CaptionLine text={captions.s6} t={40} dur={400} />
        </>
      );
      break;
    case 'morning':
      body = (
        <>
          <PhoneOnBed night={0} morning={1} phoneX={640} phoneY={540} scale={1.06} screen={<PhoneScreen t={f} state="morning" />} />
          <GlowWords words={toWords(headlines.s7, headlines.s7Special)} t={f} arrivals={[0, 18, 36, 54]} x={1360} size={58} />
        </>
      );
      break;
    case 'bots': {
      const g = botGridSize();
      body = (
        <>
          <Background t={f} grid={{ o: 0.25, speed: 0.5 }} glow={{ x: 960, y: 500, r: 900, o: 0.22 }} />
          <div style={{ position: 'absolute', left: 960 - g.w / 2, top: 480 - g.h / 2, transform: 'perspective(1600px) rotateX(18deg) scale(0.92)', transformOrigin: '50% 50%' }}>
            <BotGrid t={f} fps={fps} />
          </div>
          <CaptionLine text={captions.s8} t={40} dur={400} />
        </>
      );
      break;
    }
    case 'draft':
      body = (
        <>
          <Background t={f} glow={{ x: 960, y: 520, r: 600, o: 0.1 }} />
          <DraftCard style={{ left: 960 - DRAFT.w / 2, top: 470 - DRAFT.h / 2 }} press={0} sent={0} />
          <Finger x={960 - DRAFT.w / 2 + DRAFT.send.x + DRAFT.send.w / 2 + 10} y={470 - DRAFT.h / 2 + DRAFT.send.y + 34} scale={0.62} />
          <CaptionLine text={captions.s10} t={40} dur={400} />
        </>
      );
      break;
    case 'bubble':
      body = (
        <>
          <Background t={f} grid={{ o: 0.22, speed: 1 }} bokeh={{ o: 0.4 }} />
          <Bubble3D frame={f} size={800} style={{ left: 560, top: 110 }} />
          <CaptionLine text={captions.s2} t={40} dur={400} />
        </>
      );
      break;
    case 'shards':
      body = (
        <>
          <Background t={f} grid={{ o: 0.22, speed: 1 }} />
          <ShardBurst frame={22} />
          <LightLeak u={0.35} />
        </>
      );
      break;
    case 'hook':
      body = (
        <>
          <Background t={f} plate={0.35} glow={{ x: 960, y: 540, r: 500, o: 0.08 }} />
          <TypewriterGlow text={headlines.s1} t={f} start={24} />
        </>
      );
      break;
    case 'montage':
      body = (
        <>
          <Background t={f} />
          <DraftCard style={{ left: 960 - DRAFT.w / 2, top: 460 - DRAFT.h / 2 }} />
          <KineticFlash word={headlines.s9[3]} t={f} x={150} y={930} align="left" size={104} />
        </>
      );
      break;
    case 'end':
      body = (
        <>
          <AbsoluteFill style={{ background: '#000' }} />
          <StarReveal u={1}>
            <Background t={f} plate={0.4} glow={{ x: 960, y: 400, r: 560, o: 0.3 }} />
            <LogoSlot size={360} preview style={{ left: 960 - 180, top: 330 }} />
            <GlowWords words={toWords(TAGLINE_UNOFFICIAL, TAGLINE_SPECIAL_WORD)} t={f} arrivals={[0, 14, 28]} y={640} size={60} />
            <CtaPill text={CTA} style={{ left: 960, top: 780 }} />
          </StarReveal>
        </>
      );
      break;
    case 'endstar':
      body = (
        <>
          <AbsoluteFill style={{ background: '#05060A' }} />
          <StarReveal u={0.45}>
            <Background t={f} plate={0.4} glow={{ x: 960, y: 400, r: 560, o: 0.3 }} />
            <CtaPill text={CTA} style={{ left: 960, top: 780 }} />
          </StarReveal>
        </>
      );
      break;
  }
  return (
    <AbsoluteFill style={{ background: '#050507' }}>
      <FxDefs />
      {body}
      <FinishFx t={f} />
      {grid && <GridOverlay />}
    </AbsoluteFill>
  );
};

export const Gallery: React.FC<GalleryProps> = (p) => (
  <FontGate>
    <Sheet {...p} />
  </FontGate>
);
