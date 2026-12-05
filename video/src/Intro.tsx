import React from 'react';
import {AbsoluteFill, Audio, Freeze, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {a, E, MONO, TONES} from './theme';
import {Chip} from './lib';
import intro from './data/intro.json';

/* "Everyone says GTA 6" montage, cut in right after the creator's own "GTA 6." line.
   It starts and ends on a still of that exact frame (intro/base.png), so both cuts are invisible:
   the frame softens and sinks back, five creator cards land in a row one by one (each plays its
   own "GTA 6" line with sound), then the cards lift away and the frame comes back into focus. */

type Clip = {file: string; name: string; from: number; dur: number; gain?: number; tile?: number};
const CLIPS = intro.clips as Clip[];
const tone = TONES.blue;

export const IN = 12; // frames for the base frame to sink back
const GAP = 2; // frames between one line ending and the next card's line starting
const LAND = 9; // a card starts flying in this many frames before its line
const HOLD = 14; // all five visible together
const OUT = 22; // cards lift away, base frame returns

/** frame (in this composition) where each clip's line starts */
export const STARTS = CLIPS.reduce<number[]>((acc, c, i) => [...acc, i === 0 ? IN + 4 : acc[i - 1] + CLIPS[i - 1].dur + GAP], []);
const LAST_END = STARTS[STARTS.length - 1] + CLIPS[CLIPS.length - 1].dur;
export const INTRO_FRAMES = LAST_END + HOLD + OUT;

const N = CLIPS.length;
// grid the cards settle into (16:9 tiles): 3 on top, the rest centred below
const TW = 560, TH = 315, TG = 40;
const slot = (i: number) => {
  const top = Math.min(3, N);
  const row = i < top ? 0 : 1;
  const inRow = row === 0 ? top : N - top;
  const j = row === 0 ? i : i - top;
  return {x: 960 + (j - (inRow - 1) / 2) * (TW + TG), y: (N > 3 ? 345 : 540) + row * (TH + TG + 30)};
};
// the speaking card: big, centred
const BW = 1280;
const BIG = {x: 960, y: 540, s: BW / TW};

const Card: React.FC<{i: number; f: number}> = ({i, f}) => {
  const c = CLIPS[i];
  const s = STARTS[i];
  const e = s + c.dur;
  if (f < s - LAND) return null;
  const pin = a(f, s - LAND, LAND + 4, 0, 1, E.heavy); // flies up into the centre
  const toSlot = a(f, e - 2, 12, 0, 1, E.inOut); // after its line it shrinks into its tile
  const outAt = LAST_END + HOLD + Math.abs(i - (N - 1) / 2) * 2;
  const pout = a(f, outAt, OUT - 8, 0, 1, E.in);
  const sl = slot(i);
  const x = BIG.x + (sl.x - BIG.x) * toSlot;
  const y = BIG.y + (1 - pin) * 700 + (sl.y - BIG.y) * toSlot - pout * 60;
  const sc = (BIG.s + (1 - BIG.s) * toSlot) * (0.9 + 0.1 * pin) * (1 + 0.1 * pout);
  const rot = (1 - pin) * (i % 2 ? 5 : -5);
  const op = Math.min(1, pin * 1.8) * (1 - pout);
  const speaking = toSlot < 0.5;
  const vid = <OffthreadVideo src={staticFile(`intro/${c.file}`)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />;
  return (
    <div style={{position: 'absolute', left: x - TW / 2, top: y - TH / 2, width: TW, height: TH, transform: `rotate(${rot}deg) scale(${sc})`, opacity: op, zIndex: speaking ? 20 + i : 1 + i}}>
      <div
        style={{
          position: 'absolute', inset: 0, borderRadius: 14 + 6 * toSlot, overflow: 'hidden', background: '#1b1530',
          border: `${2.5 + 2.5 * toSlot}px solid rgba(255,255,255,0.94)`,
          boxShadow: `0 2px 4px rgba(${tone.sh},0.1), 0 20px 44px -16px rgba(${tone.sh},0.42), 0 50px 100px -40px rgba(${tone.sh},0.45)`,
        }}
      >
        {f < s ? (
          <Freeze frame={c.from}>{vid}</Freeze>
        ) : f >= e ? (
          <Freeze frame={c.from + (c.tile ?? c.dur - 1)}>{vid}</Freeze>
        ) : (
          <Sequence from={s - c.from} layout="none">
            {vid}
          </Sequence>
        )}
      </div>
      {/* name: sits inside the big card's corner while speaking, under the tile afterwards */}
      <div style={{position: 'absolute', left: 0, right: 0, top: TH + 14, display: 'flex', justifyContent: 'center', opacity: a(f, e, 8) * (1 - pout)}}>
        <Chip tone={tone} size={20} style={{fontWeight: 700}}>{c.name}</Chip>
      </div>
      <div style={{position: 'absolute', left: 14, bottom: 14, transformOrigin: 'left bottom', transform: `scale(${1 / BIG.s})`, opacity: a(f, s - 2, 6) * (1 - a(f, e - 4, 5))}}>
        <Chip tone={tone} size={34} solid style={{fontWeight: 700}}>{c.name}</Chip>
      </div>
    </div>
  );
};

export const Intro: React.FC = () => {
  const f = useCurrentFrame();
  const back = a(f, 0, IN, 0, 1, E.inOut) * (1 - a(f, INTRO_FRAMES - OUT + 4, OUT - 5, 0, 1, E.inOut));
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
