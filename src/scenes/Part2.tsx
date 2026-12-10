import React from "react";
import { C, R } from "../theme";
import { ease, lerp, out, sp, useTime, W } from "../lib/time";
import { LiquidGlass } from "../components/LiquidGlass";
import { Appear, At, Chip, Fade, Icon, Pop, Scene, Txt } from "../components/ui";
import { Img3D } from "./Part1";

const CY = 450;

/** 0:26 Problem -> Solution -> totally free of cost. */
export const SceneFree: React.FC = () => {
  const t = useTime();
  const arrow = out(t, W(54) - 0.1, W(54) + 0.35);
  const settle = ease(t, W(64), W(66));
  return (
    <Scene from={W(49)} to={W(68)}>
      <Pop at={W(52)} x={600} y={CY} until={W(60) - 0.15} from="left">
        <Chip label="Problem" icon={<Icon.cross size={44} color={C.white} />} size={50} tint="dark" />
      </Pop>
      <Pop at={W(54) - 0.1} x={960} y={CY} until={W(60) - 0.15} from="scale">
        <svg width={200} height={40} viewBox="0 0 200 40">
          <path
            d="M10 20 H180 M162 6 L184 20 L162 34"
            fill="none"
            stroke="white"
            strokeWidth={6}
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeDasharray={260}
            strokeDashoffset={260 * (1 - arrow)}
          />
        </svg>
      </Pop>
      <Pop at={W(54)} x={1320} y={CY} until={W(60) - 0.15} from="right">
        <Chip label="Solution" icon={<Icon.check size={44} color={C.accent} />} size={50} />
      </Pop>
      <Pop at={W(60)} x={960} y={CY - settle * 20} from="scale">
        <LiquidGlass width={820} height={400} radius={R.card} blur={8} sheen={out(t, W(61), W(61) + 1.4)}>
          <At x={410} y={170}>
            <Txt
              size={180}
              weight={800}
              display
              color={C.accent}
              style={{ textShadow: `0 0 40px ${C.accentGlow}`, letterSpacing: "0.02em" }}
            >
              FREE
            </Txt>
          </At>
          <At x={410} y={310}>
            <Txt size={58} serif italic>
              totally free of cost
            </Txt>
          </At>
        </LiquidGlass>
      </Pop>
      <Pop at={W(63)} x={960 + 380} y={CY - 200} from="scale">
        <LiquidGlass solid width={150} height={150} radius={R.pill} tint="dark" blur={6}>
          <At x={75} y={75}>
            <Txt size={58} weight={700} color={C.white}>
              ₹0
            </Txt>
          </At>
        </LiquidGlass>
      </Pop>
    </Scene>
  );
};

/** 0:33 "I'm not a pro, I'm learning too": profile card in the style of the Pink Sky reference. */
export const SceneLearner: React.FC = () => {
  const t = useTime();
  const strike = (i: number) => out(t, W(77) + i * 0.12, W(77) + i * 0.12 + 0.3);
  const progress = out(t, W(84), W(86) + 0.6) * 0.42;
  const cardW = 1040;
  const cardH = 560;
  return (
    <Scene from={W(68)} to={W(87)}>
      <Pop at={W(68)} x={960} y={CY + 10} from="up" dist={60}>
        <div style={{ position: "relative", width: cardW, height: cardH }}>
          {/* outer frosted shell */}
          <LiquidGlass width={cardW} height={cardH} radius={60} blur={10} tint="clear" refraction={80} />
          {/* inner card, nested like the reference */}
          <div style={{ position: "absolute", left: 26, top: 120, width: cardW - 52 }}>
            <LiquidGlass solid width={cardW - 52} height={cardH - 146} radius={44} blur={6} />
          </div>
          {/* avatar: glossy 3D pearl inside a glass ring */}
          <div style={{ position: "absolute", left: 70, top: 40 }}>
            <LiquidGlass solid width={220} height={220} radius={R.pill} tint="dark" blur={4} refraction={40}>
              <At x={110} y={110}>
                <Fade>
                  <Img3D name="pearl" size={240} t={t} />
                </Fade>
              </At>
            </LiquidGlass>
          </div>
          <div style={{ position: "absolute", left: 330, top: 150 }}>
            <Txt size={66} weight={700}>
              Just a learner
            </Txt>
          </div>
          <div style={{ position: "absolute", left: 330, top: 240, display: "flex", gap: 16 }}>
            {[
              { label: "Pro", at: W(73) },
              { label: "Experienced", at: W(74) },
              { label: "Motion Designer", at: W(75) },
            ].map((c, i) => (
              <Appear key={c.label} at={c.at}>
                <Chip label={c.label} size={30} tint="clear" strike={strike(i)} />
              </Appear>
            ))}
          </div>
          <div style={{ position: "absolute", left: 80, top: 318 }}>
            <Appear at={W(79)}>
              <Txt size={40} weight={500} color={C.inkSoft}>
                Not a pro. Learning it myself, with you.
              </Txt>
            </Appear>
          </div>
          {/* bottom row: progress pill + round buttons, like Follow / mail / bell */}
          <div style={{ position: "absolute", left: 70, top: 410, display: "flex", gap: 24, alignItems: "center" }}>
            <LiquidGlass solid width={560} height={110} radius={R.pill} tint="dark" blur={6}>
              <div style={{ position: "absolute", left: 40, top: 0, bottom: 0, display: "flex", alignItems: "center", gap: 18 }}>
                <Fade>
                  <Icon.book size={40} color={C.white} />
                </Fade>
                <Txt size={40} weight={600} color={C.white}>
                  {t >= W(84) ? "Learning…" : "Learner"}
                </Txt>
              </div>
              <div style={{ position: "absolute", right: 40, top: 49, width: 170, height: 12, borderRadius: 8, background: "rgba(255,255,255,0.25)" }}>
                <div style={{ width: `${progress * 100}%`, height: "100%", borderRadius: 8, background: "linear-gradient(90deg,#ffd2c2,#ff8fa5)" }} />
              </div>
            </LiquidGlass>
            {[Icon.notes, Icon.sparkle].map((Ic, i) => (
              <LiquidGlass solid key={i} width={110} height={110} radius={R.pill} tint="dark" blur={6}>
                <At x={55} y={55}>
                  <Fade>
                    <Ic size={44} color={C.white} />
                  </Fade>
                </At>
              </LiquidGlass>
            ))}
          </div>
        </div>
      </Pop>
    </Scene>
  );
};

const NAV = [
  { label: "Research", icon: Icon.search, at: () => W(93) },
  { label: "Tutorials", icon: Icon.play, at: () => W(95) },
  { label: "Notes", icon: Icon.notes, at: () => W(97) },
  { label: "Reels", icon: Icon.reel, at: () => W(101) },
  { label: "Share", icon: Icon.share, at: () => W(114) },
];

/** 0:38 Nothing invented: research, tutorials, notes, reels, share. Nav pill like the reference. */
export const SceneProcess: React.FC = () => {
  const t = useTime();
  const pillW = 1400;
  const pillH = 190;
  const slot = pillW / NAV.length;
  // active index + spring between slots
  let idx = 0;
  NAV.forEach((n, i) => {
    if (t >= n.at()) idx = i;
  });
  const prevIdx = Math.max(0, idx - 1);
  const move = Math.min(1.04, sp(t, NAV[idx].at(), 15, 170));
  const bubbleX = lerp(prevIdx, idx, idx === 0 ? 1 : move) * slot + 14;
  const stretch = 1 + Math.sin(Math.PI * Math.min(1, move)) * (idx === 0 ? 0 : 0.18);
  return (
    <Scene from={W(87)} to={W(116)}>
      <Pop at={W(87) + 0.15} x={960} y={CY - 200} from="down" dist={20}>
        <div style={{ display: "flex", alignItems: "baseline", gap: 24 }}>
          <Txt size={72} weight={700}>
            Nothing
          </Txt>
          <Txt size={84} serif italic color={C.accent}>
            invented.
          </Txt>
        </div>
      </Pop>
      <Pop at={W(93) - 0.15} x={960} y={CY + 40} from="up" dist={50}>
        <LiquidGlass width={pillW} height={pillH} radius={R.pill} tint="clear" blur={3} refraction={90}>
          {t >= NAV[0].at() ? (
            <div
              style={{
                position: "absolute",
                left: bubbleX,
                top: 14,
                transformOrigin: "50% 50%",
                transform: `scaleX(${stretch})`,
              }}
            >
              <LiquidGlass solid width={slot - 28} height={pillH - 28} radius={R.pill} tint="dark" blur={4} refraction={40} />
            </div>
          ) : null}
          {NAV.map((n, i) => {
            const at = n.at();
            if (t < at - 0.05) return null;
            const active = i === idx;
            const Ic = n.icon;
            return (
              <Pop key={n.label} at={at - 0.05} x={slot * i + slot / 2} y={pillH / 2} from="scale">
                <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
                  <Fade>
                    <Ic size={58} color={active ? C.white : C.ink} />
                  </Fade>
                  <Txt size={32} weight={600} color={active ? C.white : C.ink}>
                    {n.label}
                  </Txt>
                </div>
              </Pop>
            );
          })}
        </LiquidGlass>
      </Pop>
      <Pop at={W(106)} x={960} y={CY + 230} until={W(114) - 0.1} from="up" dist={20}>
        <Txt size={42} weight={500} color={C.inkSoft}>
          whatever I understood
        </Txt>
      </Pop>
      <Pop at={W(113)} x={960} y={CY + 230} from="up" dist={20}>
        <div style={{ display: "flex", alignItems: "baseline", gap: 16 }}>
          <Txt size={42} weight={500} color={C.inkSoft}>
            shared
          </Txt>
          <Txt size={52} serif italic color={C.accent}>
            with you
          </Txt>
        </div>
      </Pop>
    </Scene>
  );
};
