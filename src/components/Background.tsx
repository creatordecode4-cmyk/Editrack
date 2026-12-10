import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile } from "remotion";
import { ease, lerp, sp, useTime } from "../lib/time";
import { LiquidGlass } from "./LiquidGlass";

/**
 * Background sections change only at topic changes. Each change is covered by
 * a tall liquid-glass slab that sweeps across the frame (the "glass wipe").
 */
export const SECTIONS: { from: number; bg: string; layout: number }[] = [
  { from: 0, bg: "bg/bg1.jpg", layout: 0 }, // intro + search
  { from: 25.9, bg: "bg/bg3.jpg", layout: 1 }, // free, learner, process
  { from: 45.4, bg: "bg/bg4.jpg", layout: 2 }, // puzzle, series, pipeline
  { from: 65.6, bg: "bg/bg3.jpg", layout: 3 }, // frame vs animation
  { from: 81.2, bg: "bg/bg1.jpg", layout: 4 }, // frame first + episode title
];

const WIPE = 0.7; // seconds the glass slab takes to cross

type Obj = { name: string; size: number; frames: number; speed: number };
const OBJECTS: Obj[] = [
  { name: "torus", size: 470, frames: 72, speed: 0.6 },
  { name: "pearl", size: 300, frames: 72, speed: 0.5 },
  { name: "blob", size: 380, frames: 72, speed: 0.45 },
  { name: "capsule", size: 250, frames: 72, speed: 0.7 },
];

// Positions (x, y as % of frame, scale, blur px) for each object, per layout.
// Objects sit in the corner zones so the centre stays free for the hero glass.
const LAYOUTS: [number, number, number, number][][] = [
  [[78, 18, 1, 0], [12, 78, 0.9, 2], [88, 82, 0.8, 4], [8, 16, 0.8, 3]],
  [[10, 22, 0.9, 2], [86, 74, 1, 0], [84, 12, 0.7, 4], [14, 84, 0.9, 1]],
  [[84, 76, 1.05, 0], [10, 14, 0.75, 3], [14, 80, 0.85, 1], [90, 14, 0.8, 4]],
  [[12, 76, 0.95, 1], [88, 20, 0.95, 0], [86, 86, 0.7, 4], [10, 14, 0.75, 3]],
  [[82, 22, 1, 0], [12, 74, 1, 1], [90, 84, 0.7, 4], [8, 18, 0.7, 3]],
];

const pad = (n: number) => String(n).padStart(4, "0");

const sectionAt = (t: number) => {
  let i = 0;
  SECTIONS.forEach((s, k) => {
    if (t >= s.from) i = k;
  });
  return i;
};

export const Background: React.FC<{ frame: number }> = ({ frame }) => {
  const t = useTime();
  const idx = sectionAt(t);
  const cur = SECTIONS[idx];
  const prev = SECTIONS[Math.max(0, idx - 1)];
  // Cross-fade during the first half of the wipe.
  const mix = idx === 0 ? 1 : ease(t, cur.from, cur.from + WIPE * 0.8);

  const kb = (from: number) => {
    const local = t - from;
    return {
      scale: 1.12 + local * 0.004,
      x: Math.sin(local * 0.15) * 30,
      y: Math.cos(local * 0.12) * 20,
    };
  };

  const bgLayer = (src: string, from: number, opacity: number, key: string) => {
    const k = kb(from);
    return (
      <Img
        key={key}
        src={staticFile(src)}
        style={{
          position: "absolute",
          inset: 0,
          width: "100%",
          height: "100%",
          objectFit: "cover",
          opacity,
          transform: `translate(${k.x}px, ${k.y}px) scale(${k.scale})`,
        }}
      />
    );
  };

  // 3D object layout blends between the previous and current section layouts.
  const move = idx === 0 ? 1 : sp(t, cur.from + 0.15, 22, 60);
  const fromL = LAYOUTS[prev.layout];
  const toL = LAYOUTS[cur.layout];

  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#f3d9cc" }}>
      {idx > 0 ? bgLayer(prev.bg, prev.from, 1, "prev") : null}
      {bgLayer(cur.bg, cur.from, mix, "cur")}

      {/* soft moving light pools, the "liquid" in the background */}
      {[0, 1].map((i) => {
        const a = t * (0.18 + i * 0.07) + i * 2.1;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: `${50 + Math.cos(a) * 32}%`,
              top: `${50 + Math.sin(a * 1.3) * 28}%`,
              width: 900,
              height: 900,
              marginLeft: -450,
              marginTop: -450,
              borderRadius: "50%",
              background:
                i === 0
                  ? "radial-gradient(circle, rgba(255,250,245,0.55), rgba(255,250,245,0) 65%)"
                  : "radial-gradient(circle, rgba(214,60,94,0.22), rgba(214,60,94,0) 65%)",
            }}
          />
        );
      })}

      {OBJECTS.map((o, i) => {
        const [x0, y0, s0, b0] = fromL[i];
        const [x1, y1, s1, b1] = toL[i];
        const x = lerp(x0, x1, move);
        const y = lerp(y0, y1, move);
        const s = lerp(s0, s1, move);
        const b = lerp(b0, b1, move);
        const bob = Math.sin(t * 0.9 + i * 1.7) * 14;
        const f = Math.floor((frame * o.speed) % o.frames) + 1;
        const size = o.size * s;
        return (
          <Img
            key={o.name}
            src={staticFile(`3d/${o.name}/f${pad(f)}.png`)}
            style={{
              position: "absolute",
              width: size,
              height: size,
              left: `calc(${x}% - ${size / 2}px)`,
              top: `calc(${y}% - ${size / 2}px)`,
              transform: `translateY(${bob}px)`,
              filter:
                [o.name === "pearl" ? "sepia(0.45) saturate(1.8) hue-rotate(-12deg) brightness(1.04)" : "", b > 0.3 ? `blur(${b}px)` : ""]
                  .join(" ")
                  .trim() || undefined,
              opacity: 0.97,
            }}
          />
        );
      })}

    </AbsoluteFill>
  );
};

/** Tall clear-glass slab that sweeps over each section change. */
export const GlassWipe: React.FC = () => {
  const t = useTime();
  const active = SECTIONS.slice(1).find((s) => t >= s.from - 0.05 && t <= s.from + WIPE + 0.05);
  if (!active) return null;
  const p = ease(t, active.from - 0.05, active.from + WIPE);
  const x = interpolate(p, [0, 1], [-700, 1920 + 200]);
  return (
    <LiquidGlass
      width={520}
      height={1500}
      radius={260}
      tint="clear"
      blur={2}
      refraction={140}
      style={{
        position: "absolute",
        left: x,
        top: -210,
        transform: "rotate(12deg)",
      }}
    />
  );
};
