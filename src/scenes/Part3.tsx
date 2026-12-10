import React from "react";
import { random } from "remotion";
import { C, FONT, R } from "../theme";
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

/*
 * 0:59 Pipeline, motion borrowed from a "workflow run" reference (reanimate's
 * vercel-workflow recording): a parent bar grows with the clock, the steps fill in
 * as a waterfall, each one starting where the last ended, a live counter inside
 * every bar, status Running -> Completed. Here each step starts on its spoken word.
 */
const STEPS = [
  { name: "Creative ideation", from: () => W(166), to: () => W(170) },
  { name: "Meaningful frame", from: () => W(170), to: () => W(172) },
  { name: "Aesthetic look", from: () => W(172), to: () => W(174) },
  { name: "Frame build", from: () => W(174), to: () => W(177) },
  { name: "Animate", from: () => W(177), to: () => W(182) },
];

const PW = 1240; // panel
const PH = 600;
const LABEL_W = 330;
const TRACK_X = 40 + LABEL_W;
const TRACK_W = PW - TRACK_X - 50;
const ROW_Y = 226;
const ROW_H = 62;

export const ScenePipeline: React.FC = () => {
  const t = useTime();
  const p = usePresence();
  const T0 = W(166);
  const T1 = W(182);
  const span = T1 - T0;
  const x = (time: number) => ((time - T0) / span) * TRACK_W;
  const clock = Math.max(0, Math.min(t, T1) - T0);
  const done = t >= T1;
  const doneP = sp(t, T1, 13, 180);
  const pulse = 0.55 + 0.45 * Math.sin(t * 9);
  const bar = (left: number, width: number, parent: boolean, active: boolean, label: string, key: string) => (
    <div
      key={key}
      style={{
        position: "absolute",
        left,
        top: 0,
        width: Math.max(4, width),
        height: parent ? 44 : 38,
        borderRadius: 12,
        background: parent
          ? "linear-gradient(90deg, rgba(255,255,255,0.92), rgba(255,240,234,0.92))"
          : `linear-gradient(90deg, #e8577a, ${C.accent})`,
        border: parent ? `2px solid ${C.accent}` : "none",
        boxShadow: active ? `0 0 26px ${C.accentGlow}` : "0 4px 12px rgba(58,15,26,0.12)",
        display: "flex",
        alignItems: "center",
        paddingLeft: 14,
        overflow: "hidden",
        fontFamily: FONT.sans,
        fontWeight: 600,
        fontSize: 22,
        color: parent ? C.accent : "#fff",
        whiteSpace: "nowrap",
        opacity: p,
      }}
    >
      {width > 70 ? label : ""}
    </div>
  );
  const fmt = (s: number) => `${s.toFixed(1)}s`;
  return (
    <Scene from={W(164)} to={W(184)}>
      <Pop at={W(164) + 0.2} x={960} y={CY - 318} from="down" dist={20}>
        <Txt size={40} weight={500} color={C.inkSoft} style={{ letterSpacing: "0.12em" }}>
          WHAT THE SERIES COVERS
        </Txt>
      </Pop>
      <Pop at={W(164) + 0.05} x={960} y={CY + 10} from="up" dist={60}>
        <LiquidGlass width={PW} height={PH} radius={R.card} blur={12} refraction={60} sheen={out(t, T1, T1 + 1.2)}>
          {/* header */}
          <div style={{ position: "absolute", left: 40, top: 34, display: "flex", alignItems: "center", gap: 18 }}>
            <Txt size={38} weight={700}>motion-series</Txt>
            <Txt size={26} weight={400} color={C.inkSoft}>run_ep01-06</Txt>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 10,
                padding: "8px 18px",
                borderRadius: R.pill,
                background: done ? C.accent : "rgba(255,255,255,0.75)",
                transform: `scale(${done ? 0.9 + 0.1 * doneP : 1})`,
                opacity: p,
              }}
            >
              {done ? (
                <Icon.check size={24} color="#fff" />
              ) : (
                <div style={{ width: 14, height: 14, borderRadius: 7, background: "#f2a33a", opacity: pulse, boxShadow: "0 0 10px #f2a33a" }} />
              )}
              <span style={{ fontFamily: FONT.sans, fontWeight: 600, fontSize: 24, color: done ? "#fff" : C.ink }}>
                {done ? "Completed" : t >= T0 ? "Running" : "Queued"}
              </span>
            </div>
          </div>
          {/* meta */}
          <div style={{ position: "absolute", left: 40, top: 100, display: "flex", gap: 60, opacity: p }}>
            {[
              ["Episodes", "6"],
              ["Steps", "5"],
              ["Duration", fmt(clock)],
            ].map(([k, v]) => (
              <div key={k} style={{ fontFamily: FONT.sans }}>
                <div style={{ fontSize: 20, color: C.inkSoft, fontWeight: 400 }}>{k}</div>
                <div style={{ fontSize: 28, color: C.ink, fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>{v}</div>
              </div>
            ))}
          </div>
          {/* grid lines + ruler */}
          {[0, 1, 2, 3, 4].map((k) => (
            <div key={k} style={{ position: "absolute", left: TRACK_X + (k / 4) * TRACK_W, top: ROW_Y - 40, height: PH - ROW_Y, opacity: p }}>
              <div style={{ position: "absolute", top: 0, left: 6, fontFamily: FONT.sans, fontSize: 18, color: C.inkSoft, whiteSpace: "nowrap" }}>
                {fmt((k / 4) * span)}
              </div>
              <div style={{ position: "absolute", top: 30, width: 0, height: PH - ROW_Y - 50, borderLeft: "2px dashed rgba(58,15,26,0.12)" }} />
            </div>
          ))}
          {/* rows */}
          {[{ name: "series", parent: true }, ...STEPS.map((s) => ({ ...s, parent: false }))].map((r, i) => {
            const y = ROW_Y + i * ROW_H;
            const from = r.parent ? T0 : (r as (typeof STEPS)[number]).from();
            const to = r.parent ? T1 : (r as (typeof STEPS)[number]).to();
            const started = t >= from;
            const now = Math.min(t, to);
            const active = started && t < to;
            const w = started ? x(now) - x(from) : 0;
            const len = Math.max(0, now - from);
            return (
              <React.Fragment key={r.name}>
                <div
                  style={{
                    position: "absolute",
                    left: 40,
                    top: y,
                    height: 44,
                    display: "flex",
                    alignItems: "center",
                    gap: 12,
                    fontFamily: FONT.sans,
                    fontSize: 25,
                    fontWeight: r.parent || active ? 700 : 500,
                    color: started ? C.ink : "rgba(58,15,26,0.4)",
                    opacity: p,
                  }}
                >
                  <span style={{ color: C.accent, width: 22 }}>{r.parent ? "◆" : t >= to ? "✓" : "›"}</span>
                  {r.name}
                </div>
                <div style={{ position: "absolute", left: TRACK_X, top: y + (r.parent ? 0 : 3) }}>
                  {/* start tick before the bar arrives, as in the reference */}
                  {!started ? (
                    <div style={{ position: "absolute", left: x(from), top: 12, width: 2, height: 16, background: "rgba(58,15,26,0.18)", opacity: p }} />
                  ) : (
                    bar(x(from), w, r.parent, active, fmt(len), r.name)
                  )}
                </div>
              </React.Fragment>
            );
          })}
        </LiquidGlass>
      </Pop>
      <Pop at={W(182)} x={960} y={CY + 360} from="up">
        <Chip label="Everything covered" icon={<Icon.check size={38} color={C.accent} />} size={36} />
      </Pop>
    </Scene>
  );
};

