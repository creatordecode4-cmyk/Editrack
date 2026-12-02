import {Check, Gamepad2, Monitor, Smartphone, X} from 'lucide-react';
import React from 'react';
import {AbsoluteFill, Sequence, interpolate, useCurrentFrame} from 'remotion';
import {clamp, easeOut, pop} from '../anim';
import {Background} from '../components/Background';
import {Captions} from '../components/Captions';
import {Chip, Glass} from '../components/Glass';
import {Slot} from '../components/Slot';
import {Stage} from '../components/Stage';
import {Accent, Eyebrow, Sub, Title} from '../components/Type';
import type {Word} from '../data/types';
import {ensureFonts} from '../fonts';
import {C, FONT, R} from '../theme';

ensureFonts();

const demo: Word[] = 'GTA 6, terah saal wait karne ke baad ye sirf PS5 mein aata hai aur jinke paas PC hai wo toh'.split(' ').map((t, i) => ({t, s: i * 0.32, e: i * 0.32 + 0.26}));

const Counter: React.FC<{dur: number}> = ({dur}) => {
  const f = useCurrentFrame();
  const n = Math.round(interpolate(f, [6, 46], [0, 13], {...clamp, easing: easeOut}));
  return (
    <Stage dur={dur}>
      <Chip tone="glass" size={30} style={{marginBottom: 34}}>
        <Gamepad2 size={34} color={C.violet} strokeWidth={2.4} /> GTA 6
      </Chip>
      <Glass style={{width: 760, textAlign: 'center'}} pad="56px 48px 60px">
        <Eyebrow>Wait time</Eyebrow>
        <div style={{fontSize: 330, fontWeight: 800, letterSpacing: '-0.06em', lineHeight: 0.95, color: C.violet, fontVariantNumeric: 'tabular-nums', marginTop: 14}}>{n}</div>
        <Title size={76} style={{marginTop: 6}}>saal ka wait</Title>
      </Glass>
    </Stage>
  );
};

const Devices: React.FC<{dur: number}> = ({dur}) => {
  const f = useCurrentFrame();
  const items = [
    {icon: Gamepad2, name: 'Console', ok: true},
    {icon: Monitor, name: 'PC', ok: false},
    {icon: Smartphone, name: 'Mobile', ok: false},
  ];
  return (
    <Stage dur={dur}>
      <Title size={78} style={{textAlign: 'center', marginBottom: 44}}>
        Sirf <Accent>console</Accent> par
      </Title>
      <div style={{display: 'flex', gap: 26}}>
        {items.map((it, i) => {
          const p = pop(f, 4 + i * 5);
          const mark = pop(f, 26 + i * 8, 'pop');
          const Icon = it.icon;
          return (
            <Glass key={it.name} radius={R.sub + 10} pad="40px 0 34px" tone={it.ok ? 'strong' : 'glass'} style={{width: 270, textAlign: 'center', transform: `translateY(${(1 - p) * 40}px) scale(${0.92 + 0.08 * p})`, opacity: p}}>
              <Icon size={110} color={it.ok ? C.violet : C.navyFaint} strokeWidth={1.7} />
              <div style={{fontSize: 38, fontWeight: 800, letterSpacing: '-0.02em', marginTop: 18, color: it.ok ? C.navy : C.navySoft}}>{it.name}</div>
              <div style={{position: 'absolute', top: -20, right: -14, width: 64, height: 64, borderRadius: 32, background: it.ok ? C.violet : C.white, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${mark})`, boxShadow: '0 12px 24px -8px rgba(96,58,220,0.45)'}}>
                {it.ok ? <Check size={38} color="#fff" strokeWidth={3.2} /> : <X size={36} color={C.navySoft} strokeWidth={3} />}
              </div>
            </Glass>
          );
        })}
      </div>
    </Stage>
  );
};

const Steps: React.FC<{dur: number}> = ({dur}) => {
  const f = useCurrentFrame();
  const steps = ['Story likho', 'Characters & objects', 'Story ko game mein daalo', 'Bugs fix karo', 'Aur advance banao'];
  return (
    <Stage dur={dur} width={880}>
      <Glass style={{width: 880}} pad="52px 52px 44px">
        <Eyebrow>Mera structure</Eyebrow>
        <Title size={72} style={{marginTop: 14, marginBottom: 30}}>5 simple steps</Title>
        {steps.map((s, i) => {
          const p = pop(f, 10 + i * 9);
          const on = i === 0;
          return (
            <div key={s} style={{display: 'flex', alignItems: 'center', gap: 26, padding: '20px 0', borderTop: i ? `1.5px solid ${C.navyHair}` : 'none', opacity: p, transform: `translateX(${(1 - p) * 36}px)`}}>
              <div style={{width: 70, height: 70, borderRadius: 24, background: on ? C.violet : C.violetMist, color: on ? '#fff' : C.violetDeep, fontSize: 34, fontWeight: 800, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: on ? '0 14px 26px -10px rgba(106,61,240,0.6)' : 'none'}}>{i + 1}</div>
              <div style={{fontSize: 44, fontWeight: 700, letterSpacing: '-0.025em', color: C.navy}}>{s}</div>
            </div>
          );
        })}
      </Glass>
    </Stage>
  );
};

const SlotDemo: React.FC<{dur: number}> = ({dur}) => (
  <Stage dur={dur}>
    <Glass pad={22} style={{width: 640}}>
      <Slot id="char_final" label="Character image" style={{width: '100%', height: 700}} />
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '24px 14px 8px'}}>
        <div>
          <div style={{fontSize: 40, fontWeight: 800, letterSpacing: '-0.025em'}}>Main character</div>
          <Sub size={28}>Gemini se generate kiya</Sub>
        </div>
        <Chip tone="violet" size={26}>
          <Check size={28} strokeWidth={3} /> Final
        </Chip>
      </div>
    </Glass>
  </Stage>
);

export const Lookdev: React.FC = () => (
  <AbsoluteFill style={{fontFamily: FONT, color: C.navy}}>
    <Background />
    <Sequence durationInFrames={75}>
      <Counter dur={75} />
    </Sequence>
    <Sequence from={75} durationInFrames={75}>
      <Devices dur={75} />
    </Sequence>
    <Sequence from={150} durationInFrames={90}>
      <Steps dur={90} />
    </Sequence>
    <Sequence from={240} durationInFrames={60}>
      <SlotDemo dur={60} />
    </Sequence>
    <Captions words={demo} />
  </AbsoluteFill>
);
