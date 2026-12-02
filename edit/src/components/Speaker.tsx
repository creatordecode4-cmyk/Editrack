import React from 'react';
import {OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
import {SpeakerMode, W} from '../theme';

type Face = {step: number; cx: number[]; cy: number[]; size: number[]};
export type Rect = {y: number; h: number; zoom: number; o: number; fade: number};

const SRC_W = 1280;
const SRC_H = 720;

/** Window geometry per layout: top edge, height, footage scale, opacity, and how much of the bottom melts away. */
export const SPEAKER_RECT: Record<SpeakerMode, Rect> = {
  hero: {y: 236, h: 950, zoom: 1.42, o: 1, fade: 0.4},
  top: {y: 236, h: 560, zoom: 1080 / 1280 + 0.06, o: 1, fade: 0.24},
  off: {y: 236, h: 560, zoom: 1080 / 1280 + 0.02, o: 0, fade: 0.24},
};

export const mixRect = (a: Rect, b: Rect, t: number): Rect => ({
  y: a.y + (b.y - a.y) * t,
  h: a.h + (b.h - a.h) * t,
  zoom: a.zoom + (b.zoom - a.zoom) * t,
  o: a.o + (b.o - a.o) * t,
  fade: a.fade + (b.fade - a.fade) * t,
});

const sample = (arr: number[], pos: number) => {
  const i = Math.max(0, Math.min(arr.length - 1, pos));
  const i0 = Math.floor(i);
  const i1 = Math.min(arr.length - 1, i0 + 1);
  return arr[i0] + (arr[i1] - arr[i0]) * (i - i0);
};

/**
 * The talking head as an edge-to-edge window that melts into the canvas (no card, no border).
 * The crop follows the tracked face; on the dark canvas a purple vignette turns the plain wall
 * into the moody purple room of the reference, leaving the face untouched.
 */
/** Set to false to show the footage exactly as shot (no violet light on the wall). */
export const ROOM_TINT = true;

export const Speaker: React.FC<{rect: Rect; face: Face; light: number; push?: number}> = ({rect, face, light, push = 0}) => {
  const f = useCurrentFrame();
  if (rect.o <= 0.01) return null;
  const pos = f / face.step;
  const cx = sample(face.cx, pos);
  const cy = sample(face.cy, pos);
  const fs = sample(face.size, pos);
  const tall = rect.h > 760;
  // in the tall layout, ease the zoom back when he leans into the camera so the face keeps its size
  const fit = tall ? Math.max(rect.h / SRC_H + 0.01, Math.min(rect.zoom, 330 / (fs * SRC_H))) : rect.zoom;
  const z = fit * (1 + 0.035 * push);
  const vw = SRC_W * z;
  const vh = SRC_H * z;
  const faceY = rect.h * (tall ? 0.36 : 0.47);
  const left = Math.min(0, Math.max(W - vw, W / 2 - cx * vw));
  const top = Math.min(0, Math.max(rect.h - vh, faceY - cy * vh));
  const fx = left + cx * vw;
  const fy = top + cy * vh;
  const faceH = fs * SRC_H * z;
  const dark = ROOM_TINT ? 1 - light : 0;
  const mask = `linear-gradient(to bottom, rgba(0,0,0,0) 0%, #000 ${tall ? 6 : 9}%, #000 ${(1 - rect.fade) * 100}%, rgba(0,0,0,0) 100%)`;
  return (
    <div style={{position: 'absolute', left: 0, top: rect.y, width: W, height: rect.h, opacity: rect.o, WebkitMaskImage: mask, maskImage: mask}}>
      <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#D9D0EE'}}>
        <OffthreadVideo muted src={staticFile('cut.mp4')} style={{position: 'absolute', left, top, width: vw, height: vh, maxWidth: 'none'}} />
        {dark > 0.01 ? (
          <>
            {/* violet light on everything except the face */}
            <div style={{position: 'absolute', inset: 0, opacity: dark, mixBlendMode: 'multiply', background: `radial-gradient(ellipse ${faceH * 0.66}px ${faceH * 0.84}px at ${fx}px ${fy + faceH * 0.04}px, #FFFFFF 0%, #FFFFFF 40%, #C9B8F8 72%, #9F82F0 100%)`}} />
            <div style={{position: 'absolute', inset: 0, opacity: dark, mixBlendMode: 'multiply', background: 'linear-gradient(100deg, #C77BF2 0%, #FFFFFF 30%, #FFFFFF 66%, #8E7BF5 100%)'}} />
            <div style={{position: 'absolute', inset: 0, opacity: dark, background: 'linear-gradient(90deg, rgba(10,4,24,0.5) 0%, rgba(10,4,24,0) 22%, rgba(10,4,24,0) 78%, rgba(10,4,24,0.5) 100%)'}} />
          </>
        ) : null}
      </div>
    </div>
  );
};
