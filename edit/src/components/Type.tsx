import React from 'react';
import {C} from '../theme';

/** Small uppercase eyebrow label. */
export const Eyebrow: React.FC<{children: React.ReactNode; color?: string; style?: React.CSSProperties}> = ({children, color = C.violet, style}) => (
  <div style={{fontSize: 26, fontWeight: 800, letterSpacing: '0.16em', textTransform: 'uppercase', color, lineHeight: 1, ...style}}>{children}</div>
);

/** Big bold key words (1–2 lines). */
export const Title: React.FC<{children: React.ReactNode; size?: number; style?: React.CSSProperties}> = ({children, size = 84, style}) => (
  <div style={{fontSize: size, fontWeight: 800, letterSpacing: '-0.035em', lineHeight: 1.04, color: C.navy, ...style}}>{children}</div>
);

export const Sub: React.FC<{children: React.ReactNode; size?: number; style?: React.CSSProperties}> = ({children, size = 34, style}) => (
  <div style={{fontSize: size, fontWeight: 600, letterSpacing: '-0.012em', lineHeight: 1.25, color: C.navySoft, ...style}}>{children}</div>
);

export const Accent: React.FC<{children: React.ReactNode}> = ({children}) => <span style={{color: C.violet}}>{children}</span>;
