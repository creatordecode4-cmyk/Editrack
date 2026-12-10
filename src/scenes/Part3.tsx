import React from "react";
import { random } from "remotion";
import { C, R } from "../theme";
import { ease, out, PresenceContext, sp, usePresence, useTime, W } from "../lib/time";
import { LiquidGlass } from "../components/LiquidGlass";
import { At, Chip, Fade, Icon, Pop, Scene, Txt } from "../components/ui";
import { Img3D } from "./Part1";

const CY = 450;

const TILE = 210;
const GAP = 14;
const COLS = 3;
const ROWS = 2;
const GRID_W = COLS * TILE + (COLS - 1) * GAP;
const GRID_H = ROWS * TILE + (ROWS - 1) * GAP;
const MISSING = 4; // bottom-middle piece

/** 0:45 Puzzle: pieces assemble, one goes missing, brain breaks, box flips over. */
export const ScenePuzzle: React.FC = () => {
  const t = useTime();
  const shakeT = t - W(139);
  const shake = shakeT > 0 ? Math.sin(shakeT * 55) * 18 * Math.max(0, 1 - shakeT / 0.9) : 0;
  const explode = ease(t, W(147) - 0.05, W(150) + 0.15);
  const left = 960 - GRID_W / 2;
  const top = CY + 20 - GRID_H / 2;
  const holeHot = t > W(139) ? (Math.sin(t * 14) + 1) / 2 : 0;
  return (
    <Scene from={W(116)} to={W(150)}>
      <Pop at={W(117)} x={960} y={CY - 290} until={W(129) - 0.1} from="down">
        <Chip label="Puzzle game" icon={<Icon.puzzle size={42} color={C.accent} />} size={42} />
      </Pop>
      <Pop at={W(129)} x={960} y={CY - 290} until={W(134) - 0.05} from="down">
        <Chip label="All pieces" icon={<Icon.check size={42} color={C.accent} />} size={42} />
      </Pop>
      <Pop at={W(139)} x={960} y={CY - 290} until={W(145)} from="scale">
        <Chip label="Dimaag kharab!" icon={<Icon.cross size={40} color={C.white} />} size={42} tint="dark" />
      </Pop>
      <Pop at={W(145)} x={960} y={CY - 290} from="down">
        <Chip label="Flip the whole box" icon={<Icon.sparkle size={40} color={C.accent} />} size={42} />
      </Pop>

      {/* the hole left by the missing piece */}
      {t > W(134) ? (
        <Fade>
          <div
            style={{
              position: "absolute",
              left: left + (MISSING % COLS) * (TILE + GAP) + shake,
              top: top + Math.floor(MISSING / COLS) * (TILE + GAP),
              width: TILE,
              height: TILE,
              borderRadius: R.tile,
              border: `4px dashed ${holeHot > 0 ? `rgba(214,60,94,${0.5 + holeHot * 0.5})` : "rgba(255,255,255,0.9)"}`,
              boxShadow: holeHot > 0 ? `0 0 ${30 * holeHot}px ${C.accentGlow}` : undefined,
              opacity: (1 - explode) * Math.min(1, (t - W(134)) * 4),
            }}
          />
        </Fade>
      ) : null}

      {Array.from({ length: COLS * ROWS }).map((_, i) => {
        const col = i % COLS;
        const row = Math.floor(i / COLS);
        const at = W(117) + i * 0.13;
        if (t < at - 0.02) return null;
        const p = sp(t, at, 14, 120);
        const rx = (random(`px${i}`) - 0.5) * 1100;
        const ry = (random(`py${i}`) - 0.5) * 700 - 200;
        const rr = (random(`pr${i}`) - 0.5) * 80;
        const cx = left + col * (TILE + GAP) + TILE / 2;
        const cy = top + row * (TILE + GAP) + TILE / 2;
        // missing piece leaves
        const leave = i === MISSING ? out(t, W(134) - 0.05, W(134) + 0.6) : 0;
        // explode outward
        const dirX = cx - 960 + (random(`ex${i}`) - 0.5) * 200;
        const dirY = cy - (CY + 20) + (random(`ey${i}`) - 0.5) * 200;
        const ex = dirX * 3.2 * explode;
        const ey = dirY * 3.2 * explode + explode * explode * 300;
        const x = cx + rx * (1 - p) + leave * 360 + ex + shake;
        const y = cy + ry * (1 - p) - leave * 230 + ey;
        const rot = rr * (1 - p) + leave * 32 + explode * (random(`er${i}`) - 0.5) * 220;
        const presence = Math.min(1, p) * (1 - leave * 0.85) * (1 - explode);
        if (presence <= 0.01) return null;
        return (
          <PieceWrap key={i} presence={presence}>
            <div
              style={{
                position: "absolute",
                left: x - TILE / 2,
                top: y - TILE / 2,
                transform: `rotate(${rot}deg) scale(${1 + explode * 0.3 - leave * 0.15})`,
              }}
            >
              <LiquidGlass width={TILE} height={TILE} radius={R.tile} blur={3} refraction={50}>
                <Fade style={{ position: "absolute", inset: 8, borderRadius: R.tile - 8, overflow: "hidden" }}>
                  <div style={{ position: "absolute", left: -col * (TILE + GAP) - 31 - 8, top: -row * (TILE + GAP) - 143 - 8 }}>
                    <Img3D name="blob" size={720} t={t} speed={0.4} />
                  </div>
                </Fade>
              </LiquidGlass>
            </div>
          </PieceWrap>
        );
      })}
      <Pop at={W(135)} x={960} y={CY + 300} until={W(145)} from="up">
        <Chip label="1 piece missing" size={36} tint="dark" />
      </Pop>
    </Scene>
  );
};

const PieceWrap: React.FC<{ presence: number; children: React.ReactNode }> = ({ presence, children }) => {
  const parent = usePresence();
  return <PresenceContext.Provider value={parent * presence}>{children}</PresenceContext.Provider>;
};

/** 0:55 The series: 6 episodes, only 6. */
export const SceneSeries: React.FC = () => {
  const t = useTime();
  const pulse = sp(t, W(159), 8, 200);
  const pulse2 = sp(t, W(160), 8, 200);
  const tileW = 210;
  const gap = 26;
  const total = 6 * tileW + 5 * gap;
  const x0 = 960 - total / 2 + tileW / 2;
  const bump = 1 + 0.12 * Math.sin(Math.PI * Math.min(1, pulse)) + 0.12 * Math.sin(Math.PI * Math.min(1, pulse2));
  return (
    <Scene from={W(150)} to={W(164)}>
      <Pop at={W(155) - 0.05} x={960} y={CY - 250} from="scale">
        <div style={{ display: "flex", alignItems: "center", gap: 30 }}>
          <div style={{ transform: `scale(${bump})` }}>
            <LiquidGlass solid width={160} height={160} radius={R.pill} tint="dark" blur={6}>
              <At x={80} y={84}>
                <Txt size={96} weight={800} color={C.white} display>
                  6
                </Txt>
              </At>
            </LiquidGlass>
          </div>
          <Txt size={92} serif italic>
            episodes
          </Txt>
        </div>
      </Pop>
      {Array.from({ length: 6 }).map((_, i) => (
        <Pop key={i} at={W(154) + i * 0.11} x={x0 + i * (tileW + gap)} y={CY + 60} from="down" dist={60}>
          <LiquidGlass solid width={tileW} height={250} radius={R.tile} blur={5} sheen={out(t, W(159) + i * 0.06, W(159) + 0.6 + i * 0.06)}>
            <At x={tileW / 2} y={78}>
              <Txt size={30} weight={600} color={C.inkSoft} style={{ letterSpacing: "0.14em" }}>
                EP
              </Txt>
            </At>
            <At x={tileW / 2} y={155}>
              <Txt size={84} weight={800} color={i === 0 ? C.accent : C.ink} display>
                {String(i + 1).padStart(2, "0")}
              </Txt>
            </At>
          </LiquidGlass>
        </Pop>
      ))}
      <Pop at={W(163) - 0.15} x={960} y={CY + 290} from="up">
        <Chip label="No more than 6" icon={<Icon.check size={38} color={C.accent} />} size={36} />
      </Pop>
    </Scene>
  );
};

const STEPS = [
  { title: "Creative", sub: "Ideation", icon: Icon.bulb, at: () => W(166) },
  { title: "Aesthetic", sub: "Frame build", icon: Icon.frame, at: () => W(172) },
  { title: "Animate", sub: "Bring it alive", icon: Icon.play, at: () => W(177) },
];

/** 0:59 Pipeline: ideation -> aesthetic frame -> animate, everything covered. */
export const ScenePipeline: React.FC = () => {
  const t = useTime();
  const xs = [520, 960, 1400];
  const line1 = out(t, W(170), W(172));
  const line2 = out(t, W(175), W(177));
  const done = t >= W(182);
  return (
    <Scene from={W(164)} to={W(184)}>
      {/* connectors */}
      {[line1, line2].map((p, i) => (
        <Fade key={i}>
          <div
            style={{
              position: "absolute",
              left: xs[i] + 170,
              top: CY + 20 - 3,
              width: (xs[i + 1] - xs[i] - 340) * p,
              height: 6,
              borderRadius: 4,
              background: "rgba(255,255,255,0.95)",
              boxShadow: `0 0 18px ${C.accentGlow}`,
            }}
          />
        </Fade>
      ))}
      {STEPS.map((s, i) => {
        const Ic = s.icon;
        const check = sp(t, W(182) + i * 0.1, 12, 200);
        return (
          <Pop key={s.title} at={s.at() - 0.05} x={xs[i]} y={CY + 20} from="up" dist={50}>
            <LiquidGlass solid width={340} height={360} radius={R.card} blur={7} sheen={out(t, s.at(), s.at() + 1)}>
              <At x={170} y={110}>
                <LiquidGlass solid width={120} height={120} radius={R.pill} tint="dark" blur={5}>
                  <At x={60} y={60}>
                    <Fade>
                      <Ic size={56} color={C.white} />
                    </Fade>
                  </At>
                </LiquidGlass>
              </At>
              <At x={170} y={230}>
                <Txt size={54} weight={700}>
                  {s.title}
                </Txt>
              </At>
              <At x={170} y={290}>
                <Txt size={44} serif italic color={C.accent}>
                  {s.sub}
                </Txt>
              </At>
              {done ? (
                <div style={{ position: "absolute", right: -16, top: -16, transform: `scale(${Math.min(1.1, check)})` }}>
                  <LiquidGlass solid width={76} height={76} radius={R.pill} tint="dark" blur={4}>
                    <At x={38} y={38}>
                      <Icon.check size={40} color={C.white} />
                    </At>
                  </LiquidGlass>
                </div>
              ) : null}
            </LiquidGlass>
          </Pop>
        );
      })}
      <Pop at={W(164) + 0.2} x={960} y={CY - 260} from="down" dist={20}>
        <Txt size={40} weight={500} color={C.inkSoft} style={{ letterSpacing: "0.12em" }}>
          WHAT THE SERIES COVERS
        </Txt>
      </Pop>
      <Pop at={W(182)} x={960} y={CY + 300} from="up">
        <Chip label="Everything covered" icon={<Icon.check size={38} color={C.accent} />} size={36} />
      </Pop>
    </Scene>
  );
};

