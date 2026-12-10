import React from "react";
import { AbsoluteFill, random } from "remotion";
import { SECTIONS } from "./Background";
import { C, FONT } from "../theme";
import { W, ease, useTime } from "../lib/time";

/*
 * Effects layer. Everything here is either behind the scenes, on top of them
 * as a sibling, or a transform on their container: never a filter/opacity on
 * an ancestor of the liquid glass, which would break its backdrop-filter.
 */

type Hit = { at: number; punch: number; shake?: number; ring?: boolean; spark?: number };

/** Emphasis moments, timed to the spoken word. */
export const HITS: Hit[] = [
  { at: W(5), punch: 0.025, spark: 6 }, // deadly
  { at: W(8), punch: 0.05, ring: true, spark: 10 }, // Motion Design
  { at: W(16), punch: 0.02 }, // pehle
  { at: W(29), punch: 0.025 }, // YouTube
  { at: W(52), punch: 0.015, shake: 6 }, // problem
  { at: W(61), punch: 0.06, ring: true, spark: 12 }, // free
  { at: W(77), punch: 0.02, shake: 10 }, // nahi (strike)
  { at: W(93), punch: 0.02 }, // research
  { at: W(114), punch: 0.03, spark: 8 }, // share
  { at: W(135), punch: 0.03 }, // missing
  { at: W(140), punch: 0.03, shake: 18 }, // dimaag kharab
  { at: W(150), punch: 0.06, ring: true, spark: 12 }, // ulat (box flip)
  { at: W(155), punch: 0.04, ring: true }, // chhe
  { at: W(160), punch: 0.02 }, // sirf chhe
  { at: W(182), punch: 0.035, spark: 10 }, // cover
  { at: W(200), punch: 0.03 }, // sach
  { at: W(214), punch: 0.03, spark: 10 }, // zinda
  { at: W(220), punch: 0.02, shake: 10 }, // kamzor
  { at: W(237), punch: 0.05, ring: true, shake: 6 }, // smoothly kamzor
  { at: W(251), punch: 0.025 }, // frame
  { at: W(260), punch: 0.05, ring: true, spark: 14 }, // pehla episode
  { at: W(262), punch: 0.03 }, // Design principles
];

/** Scene cuts inside a section get a small push; section changes a bigger whip. */
const CUTS = [W(10), W(24), W(68), W(87), W(164), W(184), W(217), W(242)];

const bump = (dt: number, rise = 0.07, decay = 6) =>
  dt < 0 ? 0 : Math.sin((Math.min(dt / rise, 1) * Math.PI) / 2) * Math.exp(-Math.max(0, dt - rise) * decay);

/** Camera rig for the scene layer: slow handheld drift, word punches, shakes, whips. */
export const CameraRig: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const t = useTime();
  let scale = 1 + 0.012 * Math.sin(t * 0.35); // breathing
  let x = 6 * Math.sin(t * 0.23) + 3 * Math.sin(t * 0.61);
  let y = 4 * Math.cos(t * 0.29);
  let rot = 0.15 * Math.sin(t * 0.17);

  for (const h of HITS) {
    const dt = t - h.at;
    if (dt < -0.1 || dt > 1.2) continue;
    scale += h.punch * bump(dt);
    if (h.shake && dt >= 0 && dt < 0.5) {
      const d = Math.exp(-dt * 7) * h.shake;
      x += d * Math.sin(dt * 95);
      y += d * 0.7 * Math.cos(dt * 120);
      rot += d * 0.04 * Math.sin(dt * 80);
    }
  }
  for (const c of CUTS) {
    const dt = t - c;
    if (dt > -0.3 && dt < 1) scale += 0.025 * bump(dt + 0.25, 0.25, 4);
  }
  for (const s of SECTIONS.slice(1)) {
    const dt = t - s.from;
    if (dt > -0.5 && dt < 1.2) {
      // Push in towards the cut, then recoil with a little tilt.
      scale += 0.07 * bump(dt + 0.35, 0.35, 5);
      rot += -1.2 * bump(dt + 0.35, 0.35, 6);
      x += -40 * bump(dt + 0.35, 0.35, 6);
    }
  }
  return (
    <AbsoluteFill
      style={{
        transform: `translate(${x}px, ${y}px) rotate(${rot}deg) scale(${scale})`,
        transformOrigin: "50% 46%",
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

/* ---------------------------------------------------------------- behind */

/** Giant outlined words drifting behind each scene: kinetic type layer. */
const BIG_WORDS: { from: number; to: number; text: string }[] = [
  { from: W(0), to: W(24), text: "MOTION" },
  { from: W(24), to: W(49), text: "SEARCH" },
  { from: W(49), to: W(68), text: "FREE" },
  { from: W(68), to: W(87), text: "LEARNER" },
  { from: W(87), to: W(116), text: "PROCESS" },
  { from: W(116), to: W(150), text: "PUZZLE" },
  { from: W(150), to: W(164), text: "06" },
  { from: W(164), to: W(184), text: "BUILD" },
  { from: W(184), to: W(217), text: "FRAME" },
  { from: W(217), to: W(242), text: "WEAK" },
  { from: W(242), to: W(262), text: "FRAME FIRST" },
  { from: W(262), to: 999, text: "EP 01" },
];

const BigWords: React.FC<{ t: number }> = ({ t }) => (
  <>
    {BIG_WORDS.map((b, i) => {
      if (t < b.from - 0.2 || t > b.to + 0.8) return null;
      const inP = ease(t, b.from, b.from + 0.8);
      const outP = ease(t, b.to, b.to + 0.6);
      const dir = i % 2 ? -1 : 1;
      const x = dir * (220 - (t - b.from) * 24) + dir * outP * -600;
      const fill = Math.max(0, Math.min(1, (t - b.from - 0.6) / 1.2));
      return (
        <div
          key={i}
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            top: 300,
            textAlign: "center",
            fontFamily: FONT.sans,
            fontWeight: 800,
            fontSize: b.text.length > 7 ? 300 : 380,
            letterSpacing: "-0.04em",
            lineHeight: 1,
            whiteSpace: "nowrap",
            color: `rgba(255, 246, 240, ${0.1 * fill})`,
            WebkitTextStroke: "3px rgba(255, 250, 246, 0.55)",
            opacity: inP * (1 - outP) * 0.55,
            transform: `translateX(${x}px) skewX(${-8 * (1 - inP)}deg)`,
          }}
        >
          {b.text}
        </div>
      );
    })}
  </>
);

/** Soft bokeh dust floating up, two depths for parallax. */
const Bokeh: React.FC<{ t: number }> = ({ t }) => (
  <>
    {new Array(26).fill(0).map((_, i) => {
      const near = i % 3 === 0;
      const size = near ? 40 + random(`bs${i}`) * 50 : 8 + random(`bs${i}`) * 18;
      const speed = near ? 34 : 14;
      const x0 = random(`bx${i}`) * 1920;
      const y = 1180 - (((random(`by${i}`) * 1300 + t * speed) % 1300));
      const x = x0 + 30 * Math.sin(t * 0.4 + i);
      const tw = 0.5 + 0.5 * Math.sin(t * (1 + random(`bt${i}`)) + i);
      const warm = i % 4 === 0;
      const col = warm ? "255, 196, 150" : "255, 244, 236";
      return (
        <div
          key={i}
          style={{
            position: "absolute",
            left: x - size / 2,
            top: y - size / 2,
            width: size,
            height: size,
            borderRadius: "50%",
            background: `radial-gradient(circle, rgba(${col}, ${near ? 0.35 : 0.7}) 0%, rgba(${col}, 0) 70%)`,
            opacity: 0.35 + 0.65 * tw,
          }}
        />
      );
    })}
  </>
);

/** Expanding shockwave rings behind the hero on big hits. */
const Rings: React.FC<{ t: number }> = ({ t }) => (
  <>
    {HITS.filter((h) => h.ring).map((h, i) => {
      const dt = t - h.at;
      if (dt < 0 || dt > 1.3) return null;
      return [0, 0.14].map((lag, k) => {
        const p = Math.max(0, Math.min(1, (dt - lag) / 1.1));
        if (p <= 0) return null;
        const e = 1 - Math.pow(1 - p, 3);
        const r = 120 + e * 900;
        return (
          <div
            key={`${i}-${k}`}
            style={{
              position: "absolute",
              left: 960 - r,
              top: 500 - r,
              width: r * 2,
              height: r * 2,
              borderRadius: "50%",
              border: `${k ? 2 : 5}px solid rgba(255, 248, 242, ${(1 - p) * 0.75})`,
              boxShadow: `0 0 40px rgba(255, 190, 170, ${(1 - p) * 0.5}), inset 0 0 40px rgba(255, 220, 200, ${(1 - p) * 0.35})`,
            }}
          />
        );
      });
    })}
  </>
);

export const FXBehind: React.FC = () => {
  const t = useTime();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <Bokeh t={t} />
      <BigWords t={t} />
      <Rings t={t} />
    </AbsoluteFill>
  );
};

/* ----------------------------------------------------------------- front */

const STAR = "M0,-1 C0.12,-0.12 0.12,-0.12 1,0 C0.12,0.12 0.12,0.12 0,1 C-0.12,0.12 -0.12,0.12 -1,0 C-0.12,-0.12 -0.12,-0.12 0,-1Z";

/** 4-point sparkles bursting outward from the hero on key words. */
const Sparkles: React.FC<{ t: number }> = ({ t }) => (
  <>
    {HITS.filter((h) => h.spark).map((h, i) => {
      const dt = t - h.at;
      if (dt < 0 || dt > 1) return null;
      return new Array(h.spark).fill(0).map((_, k) => {
        const seed = `${i}-${k}`;
        const ang = (k / (h.spark as number)) * Math.PI * 2 + random(`a${seed}`) * 0.5;
        const p = Math.min(1, dt / (0.7 + random(`d${seed}`) * 0.3));
        const e = 1 - Math.pow(1 - p, 3);
        const rad = 260 + e * (260 + random(`r${seed}`) * 220);
        const x = 960 + Math.cos(ang) * rad * 1.35;
        const y = 480 + Math.sin(ang) * rad * 0.8;
        const s = (14 + random(`s${seed}`) * 22) * Math.sin(Math.PI * Math.min(1, p * 1.15));
        const col = k % 3 === 0 ? C.accent : "#fff7f0";
        return (
          <svg
            key={seed}
            width={s * 2 + 4}
            height={s * 2 + 4}
            viewBox="-1.1 -1.1 2.2 2.2"
            style={{
              position: "absolute",
              left: x - s,
              top: y - s,
              transform: `rotate(${p * 160}deg)`,
              filter: `drop-shadow(0 0 ${s * 0.5}px ${k % 3 === 0 ? "rgba(214,60,94,0.8)" : "rgba(255,240,230,0.9)"})`,
            }}
          >
            <path d={STAR} fill={col} />
          </svg>
        );
      });
    })}
  </>
);

/** Warm light leaks: always drifting faintly, flaring on section changes. */
const LightLeaks: React.FC<{ t: number }> = ({ t }) => {
  let flare = 0;
  for (const s of SECTIONS.slice(1)) flare = Math.max(flare, bump(t - s.from + 0.15, 0.15, 3.5));
  for (const h of HITS) if (h.ring) flare = Math.max(flare, 0.45 * bump(t - h.at, 0.05, 5));
  const a = 0.1 + 0.55 * flare;
  const lx = 30 + 25 * Math.sin(t * 0.13);
  const ly = 20 + 15 * Math.cos(t * 0.11);
  return (
    <AbsoluteFill
      style={{
        mixBlendMode: "screen",
        opacity: a,
        background: `radial-gradient(ellipse 55% 45% at ${lx}% ${ly}%, rgba(255, 170, 110, 0.9), rgba(255, 120, 120, 0) 70%),
          radial-gradient(ellipse 40% 60% at ${100 - lx * 0.6}% ${90 - ly}%, rgba(255, 110, 150, 0.8), rgba(255, 110, 150, 0) 70%),
          linear-gradient(${100 + t * 6}deg, rgba(255, 220, 180, 0) 30%, rgba(255, 230, 200, ${0.5 * flare}) 50%, rgba(255, 220, 180, 0) 70%)`,
      }}
    />
  );
};

const GRAIN = `url("data:image/svg+xml;utf8,${encodeURIComponent(
  `<svg xmlns='http://www.w3.org/2000/svg' width='256' height='256'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0.5 0 0 0 0 0.5 0 0 0 0 0.5 0 0 0 1.4 -0.2'/></filter><rect width='256' height='256' filter='url(%23n)'/></svg>`,
)}")`;

/** Film grain + soft vignette to glue everything into one image. */
const Finish: React.FC<{ t: number }> = ({ t }) => {
  const f = Math.round(t * 30);
  return (
    <>
      <AbsoluteFill
        style={{
          background: "radial-gradient(ellipse 75% 70% at 50% 48%, rgba(58,15,26,0) 55%, rgba(58,15,26,0.28) 100%)",
        }}
      />
      <AbsoluteFill
        style={{
          backgroundImage: GRAIN,
          backgroundPosition: `${Math.floor(random(`gx${f}`) * 256)}px ${Math.floor(random(`gy${f}`) * 256)}px`,
          mixBlendMode: "overlay",
          opacity: 0.22,
        }}
      />
    </>
  );
};

export const FXFront: React.FC = () => {
  const t = useTime();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <Sparkles t={t} />
      <LightLeaks t={t} />
      <Finish t={t} />
    </AbsoluteFill>
  );
};
