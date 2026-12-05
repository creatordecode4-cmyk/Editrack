import React from 'react';
import {AbsoluteFill, Audio, Freeze, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {a, E, MONO, TONES} from './theme';
import {Chip} from './lib';
import intro from './data/intro.json';

/* "Everyone says GTA 6" montage, cut in right after the creator's own "GTA 6." line.
   It starts and ends on a still of that exact frame (intro/base.png), so both cuts are invisible:
   the frame softens and sinks back, five creator cards land in a row one by one (each plays its
   own "GTA 6" line with sound), then the cards lift away and the frame comes back into focus. */

type Clip = {file: string; name: string; from: number; dur: number; gain?: number};
const CLIPS = intro.clips as Clip[];
const tone = TONES.blue;

export const IN = 12; // frames for the base frame to sink back
const GAP = 2; // frames between one line ending and the next card's line starting
const LAND = 10; // a card starts flying in this many frames before its line
const HOLD = 14; // all five visible together
const OUT = 22; // cards lift away, base frame returns

/** frame (in this composition) where each clip's line starts */
export const STARTS = CLIPS.reduce<number[]>((acc, c, i) => [...acc, i === 0 ? IN + 4 : acc[i - 1] + CLIPS[i - 1].dur + GAP], []);
const LAST_END = STARTS[STARTS.length - 1] + CLIPS[CLIPS.length - 1].dur;
export const INTRO_FRAMES = LAST_END + HOLD + OUT;

const CW = 300; // card size in the row (9:16)
const CH = Math.round((CW * 16) / 9);
const GAPX = 34;
const N = CLIPS.length;
const ROW = N * CW + (N - 1) * GAPX;
const slotX = (i: number) => 960 - ROW / 2 + i * (CW + GAPX) + CW / 2;
const CY = 520;

const Card: React.FC<{i: number; f: number}> = ({i, f}) => {
  const c = CLIPS[i];
  const s = STARTS[i];
  const e = s + c.dur;
  const outAt = LAST_END + HOLD; // all leave together, from the centre outwards
  const stagger = Math.abs(i - (N - 1) / 2) * 2;
  // fly in from below, land with a soft overshoot
  const pin = a(f, s - LAND, LAND + 6, 0, 1, E.heavy);
  // speaking card is lifted and fully lit, the others sit back
  const lit = a(f, s - 4, 6, 0, 1, E.out) * (1 - a(f, e, 8, 0, 1, E.inOut));
  const done = f >= e;
  const pout = a(f, outAt + stagger, OUT - 6, 0, 1, E.in);
  const scale = (0.82 + 0.18 * pin) * (1 + 0.14 * lit) * (1 + 0.12 * pout);
  const y = CY + (1 - pin) * 620 - lit * 18 + pout * -40;
  const rot = (1 - pin) * (i % 2 ? 7 : -7);
  const op = Math.min(1, pin * 1.6) * (1 - pout);
  const dim = done ? 0.86 : 1;
  if (f < s - LAND) return null;
  const vid = <OffthreadVideo src={staticFile(`intro/${c.file}`)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />;
  return (
    <div style={{position: 'absolute', left: slotX(i) - CW / 2, top: y - CH / 2, width: CW, height: CH, transform: `rotate(${rot}deg) scale(${scale})`, opacity: op, zIndex: lit > 0.01 ? 10 : 1}}>
      <div
        style={{
          position: 'absolute', inset: 0, borderRadius: 30, overflow: 'hidden', background: '#1b1530',
          border: '6px solid rgba(255,255,255,0.92)',
          boxShadow: `0 2px 4px rgba(${tone.sh},0.1), 0 24px 50px -16px rgba(${tone.sh},${0.35 + 0.2 * lit}), 0 60px 110px -40px rgba(${tone.sh},0.45)`,
          filter: `saturate(${dim}) brightness(${0.94 + 0.06 * (1 - (done ? 1 : 0)) + 0.04 * lit})`,
        }}
      >
        {f < s ? (
          <Freeze frame={c.from}>{vid}</Freeze>
        ) : done ? (
          <Freeze frame={c.from + c.dur - 1}>{vid}</Freeze>
        ) : (
          <Sequence from={s - c.from} layout="none">
            {vid}
          </Sequence>
        )}
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, top: CH + 22, display: 'flex', justifyContent: 'center', opacity: a(f, s - 2, 8)}}>
        <Chip tone={tone} size={22} solid={lit > 0.5} style={{fontWeight: 700}}>
          {c.name}
        </Chip>
      </div>
    </div>
  );
};

export const Intro: React.FC = () => {
  const f = useCurrentFrame();
  const back = a(f, 0, IN, 0, 1, E.inOut) * (1 - a(f, INTRO_FRAMES - OUT + 4, OUT - 4, 0, 1, E.inOut));
  const head = a(f, IN - 2, 12, 0, 1, E.out) * (1 - a(f, LAST_END + HOLD - 2, 12, 0, 1, E.inOut));
  return (
    <AbsoluteFill style={{background: '#e8e6f8', overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: `scale(${1 - 0.07 * back})`, filter: `blur(${16 * back}px)`}}>
        <Img src={staticFile('intro/base.png')} style={{width: '100%', height: '100%'}} />
      </AbsoluteFill>
      <AbsoluteFill style={{background: `rgba(232,230,250,${0.42 * back})`}} />
      <div style={{position: 'absolute', top: 96, left: 0, right: 0, display: 'flex', justifyContent: 'center', opacity: head, transform: `translateY(${(1 - head) * -16}px)`}}>
        <Chip tone={tone} size={26} mono style={{letterSpacing: '0.12em', fontWeight: 700, fontFamily: MONO}}>
          EVERYONE IS SAYING IT
        </Chip>
      </div>
      {CLIPS.map((_, i) => (
        <Card key={i} i={i} f={f} />
      ))}
      {CLIPS.map((c, i) => (
        <Sequence key={`a${i}`} from={STARTS[i]} durationInFrames={c.dur}>
          <Audio src={staticFile(`intro/${c.file}`)} startFrom={c.from} volume={(fr) => (c.gain ?? 1) * Math.min(1, fr / 2, (c.dur - fr) / 3)} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
