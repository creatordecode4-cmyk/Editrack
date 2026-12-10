import React, { useId, useMemo } from "react";
import { R } from "../theme";
import { usePresence } from "../lib/time";

/**
 * Liquid glass panel, modelled on the two references:
 * - the "Pink Sky" card: thick frosted glass, bright 1px rim, darker glass buttons
 * - the nav pill: clear glass that bends the background at its rounded edges
 *
 * Refraction: an SVG displacement map (red = x, blue = y gradients, neutral grey
 * centre) is applied through backdrop-filter, so only the rim bends what is
 * behind it, like a real lens edge. Frost, rim light and specular sheen are
 * layered on top.
 */

type Tint = "light" | "dark" | "clear";

type Props = {
  width: number;
  height: number;
  radius?: number;
  tint?: Tint;
  refraction?: number; // displacement scale in px
  blur?: number;
  sheen?: number; // 0..1 position of the moving highlight sweep, -1 = none
  opacity?: number;
  solid?: boolean; // plain soft card, no glass
  style?: React.CSSProperties;
  children?: React.ReactNode;
};

const displacementMap = (w: number, h: number, r: number, edge: number) => {
  const inner = Math.max(4, Math.min(w, h) * 0.5 - edge);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
<defs>
<linearGradient id="x" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#f00"/></linearGradient>
<linearGradient id="y" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#00f"/></linearGradient>
<filter id="b" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="${edge * 0.45}"/></filter>
</defs>
<rect width="${w}" height="${h}" fill="#000"/>
<rect width="${w}" height="${h}" rx="${r}" fill="url(#x)"/>
<rect width="${w}" height="${h}" rx="${r}" fill="url(#y)" style="mix-blend-mode:screen"/>
<rect x="${edge}" y="${edge}" width="${w - edge * 2}" height="${h - edge * 2}" rx="${Math.min(r, inner)}" fill="#808080" filter="url(#b)"/>
</svg>`;
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
};

const SOLID: Record<Tint, string> = {
  light: "linear-gradient(165deg, #fffbf8, #fce8e0)",
  clear: "linear-gradient(165deg, #fffbf8, #fce8e0)",
  dark: "linear-gradient(165deg, #8e2c40, #5e1526)",
};

const TINTS: Record<Tint, { fill: string; rim: string; inner: string }> = {
  light: {
    fill: "linear-gradient(160deg, rgba(255,255,255,0.34), rgba(255,240,235,0.14) 55%, rgba(255,255,255,0.22))",
    rim: "rgba(255,255,255,0.85)",
    inner: "rgba(255,255,255,0.35)",
  },
  clear: {
    fill: "linear-gradient(160deg, rgba(255,255,255,0.16), rgba(255,255,255,0.04) 60%, rgba(255,255,255,0.12))",
    rim: "rgba(255,255,255,0.9)",
    inner: "rgba(255,255,255,0.3)",
  },
  dark: {
    fill: "linear-gradient(160deg, rgba(120,32,48,0.42), rgba(70,14,26,0.34))",
    rim: "rgba(255,225,230,0.55)",
    inner: "rgba(255,200,210,0.18)",
  },
};

export const LiquidGlass: React.FC<Props> = ({
  width,
  height,
  radius = R.card,
  tint = "light",
  refraction = 70,
  blur = 10,
  sheen = -1,
  opacity = 1,
  solid = false,
  style,
  children,
}) => {
  const rawId = useId();
  const id = "lg" + rawId.replace(/[^a-zA-Z0-9]/g, "");
  const w = Math.max(2, Math.round(width));
  const h = Math.max(2, Math.round(height));
  const r = Math.min(radius, h / 2, w / 2);
  const edge = Math.max(10, Math.min(w, h) * 0.16);
  const map = useMemo(() => displacementMap(w, h, r, edge), [w, h, r, edge]);
  const t = TINTS[tint];
  // Opacity is applied to the layers themselves, never to an ancestor of the
  // backdrop-filter element (that would cut the glass off from the background).
  const o = opacity * usePresence();
  const oStyle = o < 0.999 ? { opacity: Math.max(0, o) } : {};

  if (solid) {
    return (
      <div style={{ position: "relative", width: w, height: h, borderRadius: r, ...style }}>
        <div
          style={{
            position: "absolute",
            inset: 0,
            borderRadius: r,
            background: SOLID[tint],
            ...oStyle,
            boxShadow: [
              `inset 0 0 0 1px ${tint === "dark" ? "rgba(255,210,220,0.25)" : "rgba(255,255,255,0.95)"}`,
              `0 ${Math.round(h * 0.06 + 6)}px ${Math.round(h * 0.16 + 20)}px rgba(110,28,40,0.16)`,
              `0 3px 8px rgba(110,28,40,0.08)`,
            ].join(", "),
            overflow: "hidden",
          }}
        />
        <div style={{ position: "relative", width: "100%", height: "100%", ...oStyle }}>{children}</div>
      </div>
    );
  }

  return (
    <div
      style={{
        position: "relative",
        width: w,
        height: h,
        borderRadius: r,
        ...style,
      }}
    >
      <svg width="0" height="0" style={{ position: "absolute" }}>
        <filter
          id={id}
          x="0"
          y="0"
          width={w}
          height={h}
          filterUnits="userSpaceOnUse"
          primitiveUnits="userSpaceOnUse"
          colorInterpolationFilters="sRGB"
        >
          <feImage href={map} x="0" y="0" width={w} height={h} result="map" preserveAspectRatio="none" />
          <feDisplacementMap in="SourceGraphic" in2="map" scale={-refraction} xChannelSelector="R" yChannelSelector="B" />
        </filter>
      </svg>
      {/* refracting + frosted backdrop */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          borderRadius: r,
          backdropFilter: `url(#${id}) blur(${blur}px) saturate(1.7) brightness(1.06)`,
          WebkitBackdropFilter: `blur(${blur}px) saturate(1.7)`,
          background: t.fill,
          ...oStyle,
          boxShadow: [
            `inset 0 0 0 1.5px ${t.rim}`,
            `inset 2px 3px 2px -1px rgba(255,255,255,0.75)`,
            `inset -3px -4px 6px -2px rgba(255,255,255,0.35)`,
            `inset 0 0 ${Math.round(Math.min(w, h) * 0.18)}px ${t.inner}`,
            `0 ${Math.round(h * 0.08 + 8)}px ${Math.round(h * 0.18 + 24)}px rgba(110,28,40,0.20)`,
            `0 4px 12px rgba(110,28,40,0.10)`,
          ].join(", "),
          overflow: "hidden",
        }}
      >
        {/* top specular arc, like light catching the glass lip */}
        <div
          style={{
            position: "absolute",
            left: "6%",
            right: "6%",
            top: 2,
            height: Math.min(h * 0.45, 60),
            borderRadius: r,
            background: "linear-gradient(180deg, rgba(255,255,255,0.55), rgba(255,255,255,0))",
            opacity: tint === "dark" ? 0.35 : 0.6,
          }}
        />
        {sheen >= 0 ? (
          <div
            style={{
              position: "absolute",
              top: -h,
              bottom: -h,
              width: Math.max(80, w * 0.18),
              left: -w * 0.3 + sheen * w * 1.6,
              transform: "rotate(18deg)",
              background:
                "linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,0.55), rgba(255,255,255,0))",
              filter: "blur(6px)",
            }}
          />
        ) : null}
      </div>
      <div style={{ position: "relative", width: "100%", height: "100%", ...oStyle }}>{children}</div>
    </div>
  );
};
