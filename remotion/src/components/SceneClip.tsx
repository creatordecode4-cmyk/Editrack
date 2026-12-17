import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {HANDLE, SceneRow} from '../timeline';

// Shows the Blender PNG frame that belongs to global frame `frame` (handles included).
export const SceneClip: React.FC<{row: SceneRow; frame: number; style?: React.CSSProperties}> = ({row, frame, style}) => {
  if (!row.folder) return null;
  const total = row.end - row.start + 2 * HANDLE;
  const idx = Math.max(1, Math.min(total, Math.floor(frame) - row.start + HANDLE + 1));
  const src = staticFile(`${row.folder}/${String(idx).padStart(4, '0')}.png`);
  return (
    <AbsoluteFill style={style}>
      <Img src={src} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
    </AbsoluteFill>
  );
};
