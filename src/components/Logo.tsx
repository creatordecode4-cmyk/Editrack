import React from "react";
import { interpolate } from "remotion";
import { BRAND, C, FONT } from "../theme";
import { ease, lerp, out, sp, useTime } from "../lib/time";
import { LiquidGlass } from "./LiquidGlass";

/** The mark: an "M" drawn like a motion curve, with a keyframe diamond on its middle vertex. */
export const LogoMark: React.FC<{ size: number; draw?: number; opacity?: number }> = ({
  size,
  draw = 1,
  opacity = 1,
}) => {
  const len = 230;
  return (
    <LiquidGlass solid width={size} height={size} radius={size * 0.3} tint="light" blur={6} refraction={40} opacity={opacity}>
      <svg viewBox="0 0 100 100" width={size} height={size} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <linearGradient id="logoGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#d63c5e" />
            <stop offset="1" stopColor="#f08a4b" />
          </linearGradient>
        </defs>
        <path
          d="M24 72 V34 Q24 25 31 31 L50 52 L69 31 Q76 25 76 34 V72"
          fill="none"
          stroke="url(#logoGrad)"
          strokeWidth={10}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeDasharray={len}
          strokeDashoffset={len * (1 - draw)}
        />
        <rect
          x={50 - 6}
          y={52 - 6 + 9}
          width={12}
          height={12}
          rx={2.5}
          fill={C.ink}
          transform={`rotate(45 50 ${52 + 9}) scale(1)`}
          opacity={interpolate(draw, [0.55, 0.8], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}
        />
      </svg>
    </LiquidGlass>
  );
};

const Wordmark: React.FC<{ size: number; reveal: number }> = ({ size, reveal }) => (
  <div
    style={{
      display: "flex",
      alignItems: "baseline",
      gap: size * 0.22,
      clipPath: `inset(-20% ${100 - reveal * 100}% -20% 0)`,
      transform: `translateX(${(1 - reveal) * -30}px)`,
    }}
  >
    <span style={{ fontFamily: FONT.display, fontWeight: 700, fontSize: size, color: C.ink, letterSpacing: "0.01em" }}>
      {BRAND.name.split(" ")[0]}
    </span>
    <span style={{ fontFamily: FONT.sans, fontWeight: 300, fontSize: size, color: C.accent, letterSpacing: "-0.03em" }}>
      {BRAND.name.split(" ").slice(1).join(" ")}
    </span>
  </div>
);

/** Logo intro (0 - 1.9 s) that then docks as a small badge in the top-left corner. */
export const LogoIntro: React.FC<{ dockAt: number }> = ({ dockAt }) => {
  const t = useTime();
  const pop = sp(t, 0.05, 13, 140);
  const draw = out(t, 0.25, 1.25);
  const reveal = out(t, 0.75, 1.45);
  const dock = ease(t, dockAt, dockAt + 0.7);
  const tagline = out(t, 1.0, 1.5) * (1 - ease(t, dockAt - 0.2, dockAt + 0.1));

  const tile = 190;
  // big state: group centred; docked state: small, top-left
  const groupW = 720;
  const x = lerp(960 - groupW / 2, 56, dock);
  const y = lerp(540 - tile / 2 - 30, 44, dock);
  const s = lerp(1, 0.36, dock) * (0.5 + 0.5 * Math.min(pop, 1.05));

  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        transformOrigin: "0 0",
        transform: `scale(${s})`,
        display: "flex",
        alignItems: "center",
        gap: 36,
      }}
    >
      <LogoMark size={tile} draw={draw} opacity={Math.min(1, pop * 1.4)} />
      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        <Wordmark size={92} reveal={reveal} />
        <div
          style={{
            fontFamily: FONT.sans,
            fontWeight: 500,
            fontSize: 30,
            color: C.inkSoft,
            letterSpacing: "0.02em",
            opacity: tagline,
            transform: `translateY(${(1 - tagline) * 12}px)`,
            height: lerp(40, 0, dock),
          }}
        >
          {BRAND.tagline}
        </div>
      </div>
    </div>
  );
};
