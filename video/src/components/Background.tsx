import React from 'react';
import {AbsoluteFill, Loop, OffthreadVideo, Sequence, staticFile, useCurrentFrame, interpolate} from 'remotion';

export type BgName = 'rose' | 'peach' | 'blush' | 'dusk' | 'silk' | 'reeded' | 'aura';
export type BgSeg = {from: number; to: number; name: BgName};
const SRC_FRAMES: Record<BgName, number> = {rose: 150, peach: 150, blush: 150, dusk: 150, silk: 120, reeded: 120, aura: 120};

const XF = 18; // crossfade frames
const RATE = 0.6;

const BgLayer: React.FC<{seg: BgSeg; first: boolean; last: boolean}> = ({seg, first, last}) => {
  const f = useCurrentFrame(); // local to sequence
  const len = seg.to - seg.from + (first ? 0 : XF);
  const op = first ? 1 : interpolate(f, [0, XF], [0, 1], {extrapolateRight: 'clamp'});
  const s = interpolate(f, [0, len], [1.08, 1.02]);
  return (
    <AbsoluteFill style={{opacity: op, transform: `scale(${s})`}}>
      <Loop durationInFrames={Math.round(SRC_FRAMES[seg.name] / RATE)}>
        <OffthreadVideo src={staticFile(`bg/${seg.name}.mp4`)} muted playbackRate={RATE} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </Loop>
    </AbsoluteFill>
  );
};

export const Background: React.FC<{segs: BgSeg[]}> = ({segs}) => (
  <AbsoluteFill style={{background: '#F6E6D7'}}>
    {segs.map((seg, i) => {
      const start = i === 0 ? seg.from : seg.from - XF;
      const end = i === segs.length - 1 ? seg.to : segs[i + 1].from;
      return (
        <Sequence key={i} from={start} durationInFrames={end - start} layout="none">
          <BgLayer seg={seg} first={i === 0} last={i === segs.length - 1} />
        </Sequence>
      );
    })}
    {/* soft light vignette for text legibility */}
    <AbsoluteFill style={{background: 'radial-gradient(70% 70% at 50% 45%, rgba(255,250,246,0.18), rgba(255,250,246,0) 60%, rgba(60,20,20,0.10) 100%)'}} />
  </AbsoluteFill>
);
