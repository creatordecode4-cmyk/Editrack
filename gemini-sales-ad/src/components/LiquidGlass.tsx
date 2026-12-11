import React, {useMemo, useState} from 'react';
import {continueRender, delayRender} from 'remotion';

// LIQUID GLASS (Apple-style thick glass): the backdrop is refracted at the rim through an SVG
// displacement map (rounded-rect normals, convex profile), then frosted, saturated and lit with a
// bright top-left key rim, a softer bottom-right rim, an inner specular sheen and a contact shadow.
// Works in Chromium (backdrop-filter: url(#filter)), which is what Remotion renders with.

const mapCache = new Map<string, string>();

const makeMap = (w: number, h: number, r: number, bezel: number) => {
  const key = `${w}x${h}r${r}b${bezel}`;
  const hit = mapCache.get(key);
  if (hit) return hit;
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d')!;
  const im = ctx.createImageData(w, h);
  const rr = Math.min(r, w / 2, h / 2);
  for (let j = 0; j < h; j++) {
    for (let i = 0; i < w; i++) {
      const px = i + 0.5 - w / 2;
      const py = j + 0.5 - h / 2;
      const qx = Math.abs(px) - (w / 2 - rr);
      const qy = Math.abs(py) - (h / 2 - rr);
      let d: number;
      let nx: number;
      let ny: number;
      if (qx > 0 && qy > 0) {
        const l = Math.hypot(qx, qy) || 1;
        d = rr - l;
        nx = qx / l;
        ny = qy / l;
      } else if (qx > qy) {
        d = rr - qx;
        nx = 1;
        ny = 0;
      } else {
        d = rr - qy;
        nx = 0;
        ny = 1;
      }
      nx *= Math.sign(px) || 1;
      ny *= Math.sign(py) || 1;
      let m = 0;
      if (d >= 0 && d < bezel) {
        const t = 1 - d / bezel;
        m = Math.pow(t, 2.2); // convex lens profile: strongest bend right at the edge
      }
      const k = (j * w + i) * 4;
      im.data[k] = 128 + nx * m * 127;
      im.data[k + 1] = 128 + ny * m * 127;
      im.data[k + 2] = 128;
      im.data[k + 3] = 255;
    }
  }
  ctx.putImageData(im, 0, 0);
  const url = c.toDataURL();
  mapCache.set(key, url);
  return url;
};

let uid = 0;

export const LiquidGlass: React.FC<{
  w: number;
  h: number;
  radius: number;
  bezel?: number; // width of the refracting rim in px
  refract?: number; // displacement strength in px
  frost?: number; // backdrop blur in px
  tint?: number; // dark tint 0-1 keeps white text readable over bright backdrops
  shadow?: boolean;
  mapW?: number; // fixed map size for elements whose size animates (the map is stretched)
  mapH?: number;
  opacity?: number; // applied per layer: an ancestor with opacity < 1 would cut the glass off from its backdrop
  style?: React.CSSProperties;
  children?: React.ReactNode;
}> = ({w, h, radius, bezel = 36, refract = 60, frost = 4, tint = 0.22, shadow = true, mapW, mapH, opacity = 1, style, children}) => {
  const W = Math.round(w);
  const H = Math.round(h);
  const [id] = useState(() => `lg${uid++}`);
  const [handle] = useState(() => delayRender('liquid glass map'));
  const MW = Math.round(mapW ?? W);
  const MH = Math.round(mapH ?? H);
  const href = useMemo(() => makeMap(MW, MH, radius, bezel), [MW, MH, radius, bezel]);
  // the data-URI map decodes asynchronously: hold the frame until it is ready
  useMemo(() => {
    const img = new Image();
    img.src = href;
    img
      .decode()
      .catch(() => undefined)
      .then(() => requestAnimationFrame(() => requestAnimationFrame(() => continueRender(handle))));
  }, [href, handle]);

  return (
    <div style={{position: 'relative', width: W, height: H, ...style}}>
      <svg width={0} height={0} style={{position: 'absolute'}}>
        <filter id={id} x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
          <feImage href={href} x="0" y="0" width={W} height={H} preserveAspectRatio="none" result="map" />
          <feDisplacementMap in="SourceGraphic" in2="map" scale={refract} xChannelSelector="R" yChannelSelector="G" />
        </filter>
      </svg>
      {/* glass body: refraction + frost + saturation */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          opacity,
          borderRadius: radius,
          backdropFilter: `url(#${id}) blur(${frost}px) saturate(1.7) brightness(1.06)`,
          WebkitBackdropFilter: `url(#${id}) blur(${frost}px) saturate(1.7) brightness(1.06)`,
          background: `linear-gradient(180deg, rgba(255,255,255,0.13) 0%, rgba(255,255,255,0.04) 45%, rgba(255,255,255,0.07) 100%), rgba(8,12,24,${tint})`,
          boxShadow: [
            'inset 2px 3px 1.5px -1px rgba(255,255,255,0.75)', // key light rim, top-left
            'inset -2px -3px 1.5px -1px rgba(255,255,255,0.32)', // softer rim, bottom-right
            'inset 0 0 0 1px rgba(255,255,255,0.14)', // 1 px light edge
            `inset 0 0 ${Math.round(Math.min(W, H) * 0.25)}px rgba(255,255,255,0.06)`, // inner glow
            shadow ? `0 ${Math.round(H * 0.16) + 10}px ${Math.round(H * 0.3) + 20}px rgba(0,0,0,0.42)` : '',
          ]
            .filter(Boolean)
            .join(', '),
        }}
      />
      {/* specular sheen: soft highlight across the upper half */}
      <div
        style={{
          position: 'absolute',
          left: radius * 0.4,
          right: radius * 0.4,
          top: 3,
          height: Math.min(H * 0.42, 120),
          borderRadius: `${radius}px ${radius}px ${radius * 0.6}px ${radius * 0.6}px`,
          background: 'linear-gradient(180deg, rgba(255,255,255,0.16), rgba(255,255,255,0))',
          pointerEvents: 'none',
          opacity,
        }}
      />
      <div style={{position: 'absolute', inset: 0, borderRadius: radius, opacity}}>{children}</div>
    </div>
  );
};

/** Soft Gemini-colour light that sits BEHIND glass so the refraction has something to bend. */
export const GlassBackdrop: React.FC<{x: number; y: number; w: number; h: number; opacity?: number; rot?: number; blur?: number}> = ({
  x,
  y,
  w,
  h,
  opacity = 0.6,
  rot = 0,
  blur = 40,
}) => (
  <div
    style={{
      position: 'absolute',
      left: x - w / 2,
      top: y - h / 2,
      width: w,
      height: h,
      borderRadius: '50%',
      background: 'conic-gradient(from 200deg, #4285F4, #34A853, #FBBC04, #EA4335, #4285F4)',
      filter: `blur(${blur}px)`,
      opacity,
      transform: `rotate(${rot}deg)`,
    }}
  />
);

/** Dot-matrix glow (Gemini 3 style halftone bloom): a grid of light-blue dots faded by a radial mask. */
export const DotGlow: React.FC<{size: number; opacity?: number; color?: string; spacing?: number; dot?: number; style?: React.CSSProperties}> = ({
  size,
  opacity = 0.6,
  color = '#8AB4F8',
  spacing = 14,
  dot = 2.2,
  style,
}) => {
  const mask = 'radial-gradient(closest-side, #000 0%, rgba(0,0,0,0.55) 40%, rgba(0,0,0,0) 100%)';
  return (
    <div
      style={{
        width: size,
        height: size,
        backgroundImage: `radial-gradient(circle, ${color} ${dot}px, rgba(0,0,0,0) ${dot + 0.8}px)`,
        backgroundSize: `${spacing}px ${spacing}px`,
        backgroundPosition: 'center',
        WebkitMaskImage: mask,
        maskImage: mask,
        opacity,
        ...style,
      }}
    />
  );
};
