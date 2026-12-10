import React from "react";
import { Img, staticFile } from "remotion";
import { C, FONT, R } from "../theme";
import { ease, lerp, out, sp, useTime, W } from "../lib/time";
import { LiquidGlass } from "../components/LiquidGlass";
import { At, Chip, Fade, Icon, Pop, Scene, Txt } from "../components/ui";

const CY = 450; // optical centre of the content area (captions live below)

/** 0:02 Animation + Graphic Design = Motion Design */
export const SceneCombo: React.FC = () => {
  const t = useTime();
  const merge = ease(t, W(6) + 0.05, W(8) + 0.05);
  const big = sp(t, W(8), 13, 140);
  return (
    <Scene from={W(0)} to={W(10)}>
      <Pop at={W(5)} x={960} y={CY - 170} from="down" dist={20}>
        <Txt size={58} serif italic color={C.accent}>
          deadly combination
        </Txt>
      </Pop>
      <Pop at={W(0)} x={lerp(600, 960, merge)} y={CY} until={W(8) - 0.12} from="left">
        <Chip label="Animation" icon={<Icon.play size={46} color={C.accent} />} size={52} />
      </Pop>
      <Pop at={W(1)} x={960} y={CY} until={W(7)} from="scale">
        <LiquidGlass solid width={110} height={110} radius={R.pill} tint="dark" blur={6}>
          <At x={55} y={55}>
            <Txt size={70} weight={500} color={C.white}>
              +
            </Txt>
          </At>
        </LiquidGlass>
      </Pop>
      <Pop at={W(2)} x={lerp(1340, 960, merge)} y={CY} until={W(8) - 0.12} from="right">
        <Chip label="Graphic Design" icon={<Icon.frame size={46} color={C.accent} />} size={52} />
      </Pop>
      <Pop at={W(8)} x={960} y={CY} from="scale">
        <LiquidGlass width={1080} height={250} radius={R.pill} sheen={out(t, W(8) + 0.2, W(8) + 1.4)} blur={8}>
          <At x={540} y={125}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 28, transform: `scale(${0.9 + 0.1 * Math.min(big, 1)})` }}>
              <Txt size={112} weight={800} display>
                Motion
              </Txt>
              <Txt size={140} serif italic color={C.accent}>
                Design
              </Txt>
            </div>
          </At>
        </LiquidGlass>
      </Pop>
    </Scene>
  );
};

/** 0:05 Inside motion design, Design comes first, Motion after. */
export const SceneOrder: React.FC = () => {
  const t = useTime();
  const swap = sp(t, W(16), 16, 110);
  const focus = ease(t, W(15), W(15) + 0.3);
  const arc = Math.sin(Math.PI * Math.min(1, Math.max(0, swap))) * 90;
  const designX = lerp(1250, 670, swap);
  const motionX = lerp(670, 1250, swap);
  const tile = (label: string, serif: boolean, icon: React.ReactNode, glow: number) => (
    <LiquidGlass solid width={470} height={300} radius={R.card} blur={8} sheen={glow > 0 ? glow : -1}>
      <At x={235} y={115}>
        <Fade>{icon}</Fade>
      </At>
      <At x={235} y={205}>
        {serif ? (
          <Txt size={104} serif italic color={C.accent}>
            {label}
          </Txt>
        ) : (
          <Txt size={80} weight={800} display>
            {label}
          </Txt>
        )}
      </At>
    </LiquidGlass>
  );
  const badge = (n: string, sub: string) => (
    <Chip label={`${n}  ${sub}`} size={32} tint="dark" />
  );
  return (
    <Scene from={W(10)} to={W(24)}>
      <Pop at={W(10)} x={960} y={CY - 240} from="down" dist={20}>
        <Txt size={40} weight={500} color={C.inkSoft} style={{ letterSpacing: "0.12em" }}>
          INSIDE MOTION DESIGN
        </Txt>
      </Pop>
      <Pop at={W(11)} x={motionX} y={CY + 30 + arc} from="up">
        {tile("Motion", false, <Icon.play size={64} color={C.ink} />, -1)}
      </Pop>
      <Pop at={W(12)} x={designX} y={CY + 30 - arc} from="up">
        {tile("Design", true, <Icon.frame size={64} color={C.accent} />, focus > 0 ? out(t, W(15), W(15) + 1) : -1)}
      </Pop>
      <Pop at={W(16)} x={670} y={CY - 145} from="down">
        {badge("01", "first")}
      </Pop>
      <Pop at={W(19)} x={1250} y={CY - 145} from="down">
        {badge("02", "then")}
      </Pop>
      <Pop at={W(19) + 0.1} x={960} y={CY + 30} from="scale">
        <LiquidGlass solid width={100} height={100} radius={R.pill} tint="dark" blur={6}>
          <At x={50} y={50}>
            <Fade>
              <Icon.arrow size={50} color={C.white} />
            </Fade>
          </At>
        </LiquidGlass>
      </Pop>
    </Scene>
  );
};

const RESULT_TITLES: { text: string; at: number }[][] = [
  [
    { text: "How", at: W(37) },
    { text: "to", at: W(38) },
    { text: "create", at: W(39) },
    { text: "Folk", at: W(40) },
    { text: "style", at: W(41) },
    { text: "animation", at: W(42) },
  ],
  [
    { text: "How", at: W(43) },
    { text: "to", at: W(44) },
    { text: "create", at: W(45) },
    { text: "…", at: W(46) },
    { text: "style", at: W(48) },
  ],
];

/** 0:09 Searching YouTube: endless "how to create X style" results. */
export const SceneSearch: React.FC = () => {
  const t = useTime();
  const query = "motion design kaise seekhe?";
  const typed = Math.floor(query.length * out(t, W(31), W(33) + 0.4));
  const caret = Math.floor(t * 2.5) % 2 === 0;
  const scroll = ease(t, W(43) - 0.6, W(49)) * 330;
  const winW = 1260;
  const winH = 660;
  return (
    <Scene from={W(24)} to={W(49)}>
      <Pop at={W(27)} x={960} y={CY} from="up" dist={60}>
        <LiquidGlass width={winW} height={winH} radius={R.card} blur={10}>
          {/* header: generic video app icon + search pill */}
          <div style={{ position: "absolute", left: 44, top: 40, display: "flex", alignItems: "center", gap: 26 }}>
            <Fade>
              <div
                style={{
                  width: 86,
                  height: 62,
                  borderRadius: 18,
                  background: "linear-gradient(160deg, #e2475f, #b8213d)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  boxShadow: "inset 0 2px 2px rgba(255,255,255,0.45)",
                }}
              >
                <Icon.play size={40} color="#fff" />
              </div>
            </Fade>
            <LiquidGlass solid width={winW - 44 * 2 - 112} height={84} radius={R.pill} tint="clear" blur={4}>
              <div style={{ position: "absolute", left: 30, top: 0, bottom: 0, display: "flex", alignItems: "center", gap: 18 }}>
                <Fade>
                  <Icon.search size={40} color={C.inkSoft} />
                </Fade>
                <Txt size={38} weight={500}>
                  {query.slice(0, typed)}
                  <span style={{ color: C.accent, opacity: caret && t < W(37) ? 1 : 0 }}>|</span>
                </Txt>
              </div>
            </LiquidGlass>
          </div>
          {/* results */}
          <div
            style={{
              position: "absolute",
              left: 44,
              right: 44,
              top: 160,
              bottom: 30,
              overflow: "hidden",
              borderRadius: 24,
            }}
          >
            <div style={{ transform: `translateY(${-scroll}px)` }}>
              {Array.from({ length: 6 }).map((_, i) => (
                <ResultRow key={i} index={i} t={t} />
              ))}
            </div>
          </div>
        </LiquidGlass>
      </Pop>
    </Scene>
  );
};

const ResultRow: React.FC<{ index: number; t: number }> = ({ index, t }) => {
  const appear = index < 3 ? W(34) + index * 0.14 : W(43) + (index - 3) * 0.9;
  const p = Math.min(1, sp(t, appear, 16, 170));
  if (t < appear) return <div style={{ height: 160 }} />;
  const title = RESULT_TITLES[index];
  const focus = index === 0 ? ease(t, W(40), W(40) + 0.3) * (1 - ease(t, W(43) - 0.2, W(43) + 0.2)) : index === 1 ? ease(t, W(43), W(43) + 0.3) : 0;
  const shimmer = (Math.sin(t * 5 + index) + 1) / 2;
  return (
    <div
      style={{
        height: 140,
        marginBottom: 20,
        borderRadius: 26,
        background: `rgba(255,255,255,${0.28 + focus * 0.2})`,
        boxShadow: `inset 0 0 0 1.5px rgba(255,255,255,0.7)${focus > 0 ? `, 0 0 0 ${3 * focus}px ${C.accent}` : ""}`,
        display: "flex",
        alignItems: "center",
        gap: 30,
        padding: "0 24px",
        opacity: p,
        transform: `translateX(${(1 - p) * 60}px)`,
      }}
    >
      <div
        style={{
          width: 190,
          height: 106,
          borderRadius: 18,
          flex: "none",
          background: `linear-gradient(135deg, hsl(${350 + index * 9} 60% ${62 - index * 2}%), hsl(${20 + index * 8} 80% 70%))`,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          boxShadow: "inset 0 2px 3px rgba(255,255,255,0.5)",
        }}
      >
        <Icon.play size={40} color="rgba(255,255,255,0.95)" />
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 16, flex: 1 }}>
        {title ? (
          <div style={{ display: "flex", gap: 14, fontFamily: FONT.sans, fontWeight: 600, fontSize: 40, color: C.ink, height: 50 }}>
            {title.map((w, k) => {
              const q = Math.min(1, sp(t, w.at - 0.03, 14, 220));
              if (t < w.at - 0.03) return null;
              const hot = w.text === "Folk" || w.text === "…";
              if (w.text === "…") {
                return (
                  <div
                    key={k}
                    style={{
                      width: 220,
                      height: 40,
                      marginTop: 6,
                      borderRadius: 12,
                      background: `linear-gradient(90deg, rgba(214,60,94,0.25), rgba(214,60,94,${0.35 + shimmer * 0.3}), rgba(214,60,94,0.25))`,
                      opacity: q,
                    }}
                  />
                );
              }
              return (
                <span key={k} style={{ opacity: q, color: hot ? C.accent : C.ink, transform: `translateY(${(1 - q) * 12}px)`, display: "inline-block" }}>
                  {w.text}
                </span>
              );
            })}
          </div>
        ) : (
          <div style={{ width: `${55 + (index % 3) * 12}%`, height: 30, borderRadius: 10, background: `rgba(58,15,26,${0.12 + shimmer * 0.06})` }} />
        )}
        <div style={{ width: "38%", height: 20, borderRadius: 8, background: "rgba(58,15,26,0.1)" }} />
      </div>
    </div>
  );
};

export const Img3D: React.FC<{ name: string; size: number; speed?: number; t: number; style?: React.CSSProperties }> = ({
  name,
  size,
  speed = 0.6,
  t,
  style,
}) => {
  const f = Math.floor((t * 30 * speed) % 72) + 1;
  return (
    <Img
      src={staticFile(`3d/${name}/f${String(f).padStart(4, "0")}.png`)}
      style={{ width: size, height: size, ...style }}
    />
  );
};
