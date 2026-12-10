import React from "react";
import { C, R } from "../theme";
import { ease, lerp, out, sp, useTime, W } from "../lib/time";
import { LiquidGlass } from "../components/LiquidGlass";
import { At, Chip, Fade, Icon, Pop, Scene, Txt } from "../components/ui";
import { Img3D } from "./Part1";

const CY = 460;
const CARD_W = 1000;
const CARD_H = 560;
const SCREEN_W = 920;
const SCREEN_H = 400;

type ScreenProps = {
  weak?: boolean;
  busy?: number; // 0..1 random bouncy motion
  alive?: number; // 0..1 gentle premium motion
  smooth?: number; // 0..1 smooth glide (weak frame)
  grid?: number; // 0..1 rule-of-thirds overlay
};

/** A mini composition shown inside the player card. */
const FrameScreen: React.FC<ScreenProps> = ({ weak, busy = 0, alive = 0, smooth = 0, grid = 0 }) => {
  const t = useTime();
  const b = (i: number) => Math.sin(t * 9 + i * 1.9) * 16 * busy;
  const a = (i: number) => Math.sin(t * 2.2 + i * 1.3) * 10 * alive;
  const g = (i: number, amp: number) => Math.sin(t * 1.6 + i) * amp * smooth;

  const els = weak
    ? {
        obj: { x: 700 + g(0, 60), y: 250 + g(1, 30), s: 360, r: 0 },
        title: { x: 40 + g(2, 40), y: 40 + g(3, 20), w: 360, r: 9 },
        l1: { x: 170 + g(4, 50), y: 140, w: 470, r: -4 },
        l2: { x: 80, y: 300 + g(5, 30), w: 180, r: 6 },
        chip: { x: 380 + g(6, 70), y: 210 + g(7, 40), r: -12 },
      }
    : {
        obj: { x: 300, y: 200 + b(0) + a(0), s: 300, r: b(1) * 0.6 },
        title: { x: 520, y: 135 + b(2) + a(1), w: 300, r: 0 },
        l1: { x: 520, y: 190 + b(3) + a(2), w: 340, r: 0 },
        l2: { x: 520, y: 224 + b(4) + a(3), w: 250, r: 0 },
        chip: { x: 520, y: 270 + b(5) + a(4), r: b(6) * 0.4 },
      };

  return (
    <div
      style={{
        position: "absolute",
        left: (CARD_W - SCREEN_W) / 2,
        top: 40,
        width: SCREEN_W,
        height: SCREEN_H,
        borderRadius: 30,
        overflow: "hidden",
        background: weak
          ? "linear-gradient(135deg, rgba(120,190,255,0.35), rgba(255,255,255,0.35))"
          : "linear-gradient(135deg, rgba(255,246,240,0.55), rgba(255,220,210,0.35))",
        boxShadow: "inset 0 0 0 1.5px rgba(255,255,255,0.75)",
      }}
    >
      <Fade style={{ position: "absolute", inset: 0 }}>
        <div
          style={{
            position: "absolute",
            left: els.obj.x - els.obj.s / 2,
            top: els.obj.y - els.obj.s / 2,
            transform: `rotate(${els.obj.r}deg)`,
          }}
        >
          <Img3D name={weak ? "capsule" : "torus"} size={els.obj.s} t={t} speed={weak ? 0.3 : 0.6} />
        </div>
        <Bar {...els.title} h={34} color={weak ? "#3c6df0" : C.ink} />
        <Bar {...els.l1} h={18} color={weak ? "#7bd75a" : "rgba(58,15,26,0.35)"} />
        <Bar {...els.l2} h={18} color={weak ? "#f2c230" : "rgba(58,15,26,0.25)"} />
        <div
          style={{
            position: "absolute",
            left: els.chip.x,
            top: els.chip.y,
            width: 150,
            height: 48,
            borderRadius: 24,
            background: weak ? "#9b59f5" : C.accent,
            transform: `rotate(${els.chip.r}deg)`,
          }}
        />
        {grid > 0
          ? [1, 2].map((k) => (
              <React.Fragment key={k}>
                <div style={{ position: "absolute", left: (SCREEN_W / 3) * k, top: 0, bottom: 0, width: 2, background: `rgba(255,255,255,${grid})` }} />
                <div style={{ position: "absolute", top: (SCREEN_H / 3) * k, left: 0, right: 0, height: 2, background: `rgba(255,255,255,${grid})` }} />
              </React.Fragment>
            ))
          : null}
      </Fade>
    </div>
  );
};

const Bar: React.FC<{ x: number; y: number; w: number; r: number; h: number; color: string }> = ({ x, y, w, r, h, color }) => (
  <div
    style={{
      position: "absolute",
      left: x,
      top: y,
      width: w,
      height: h,
      borderRadius: h / 2,
      background: color,
      transform: `rotate(${r}deg)`,
    }}
  />
);

const PlayerCard: React.FC<ScreenProps & { playing: number }> = ({ playing, ...screen }) => {
  const t = useTime();
  const prog = (t * 0.08) % 1;
  return (
    <LiquidGlass width={CARD_W} height={CARD_H} radius={R.card} blur={9}>
      <FrameScreen {...screen} />
      <div style={{ position: "absolute", left: 40, top: SCREEN_H + 62, display: "flex", alignItems: "center", gap: 26 }}>
        <LiquidGlass solid width={70} height={70} radius={R.pill} tint="dark" blur={4}>
          <At x={36} y={35}>
            <Fade>{playing > 0.5 ? <Icon.play size={30} color={C.white} /> : <PauseIcon />}</Fade>
          </At>
        </LiquidGlass>
        <Fade>
          <div style={{ width: CARD_W - 190, height: 10, borderRadius: 6, background: "rgba(58,15,26,0.15)" }}>
            <div style={{ width: `${prog * 100}%`, height: "100%", borderRadius: 6, background: C.accent }} />
          </div>
        </Fade>
      </div>
    </LiquidGlass>
  );
};

const PauseIcon = () => (
  <div style={{ display: "flex", gap: 7 }}>
    <div style={{ width: 8, height: 26, borderRadius: 3, background: "white" }} />
    <div style={{ width: 8, height: 26, borderRadius: 3, background: "white" }} />
  </div>
);

/** 1:05 We think animation made it good; truth: the frame was already good; animation only brings it to life. */
export const SceneFrameTruth: React.FC = () => {
  const t = useTime();
  const busy = ease(t, W(196) - 0.1, W(196) + 0.3) * (1 - ease(t, W(199), W(200)));
  const grid = ease(t, W(206), W(208)) * (1 - ease(t, W(213), W(214))) * 0.85;
  const alive = ease(t, W(214) - 0.1, W(214) + 0.6);
  return (
    <Scene from={W(184)} to={W(217)}>
      <Pop at={W(185)} x={960} y={118} until={W(199) - 0.1} from="down" dist={20}>
        <div style={{ display: "flex", alignItems: "baseline", gap: 18 }}>
          <Txt size={52} weight={600}>What we</Txt>
          <Txt size={62} serif italic color={C.accent}>think</Txt>
        </div>
      </Pop>
      <Pop at={W(200)} x={960} y={118} from="down" dist={20}>
        <div style={{ display: "flex", alignItems: "baseline", gap: 18 }}>
          <Txt size={52} weight={600}>The</Txt>
          <Txt size={62} serif italic color={C.accent}>truth</Txt>
        </div>
      </Pop>
      <Pop at={W(184) + 0.1} x={960} y={CY} from="up" dist={60}>
        <PlayerCard busy={busy} grid={grid} alive={alive} playing={busy > 0.1 || alive > 0.1 ? 1 : 0} />
      </Pop>
      <Pop at={W(196)} x={1400} y={210} until={W(199)} from="scale">
        <Chip label="Good animation?" icon={<Icon.sparkle size={36} color={C.accent} />} size={34} />
      </Pop>
      <Pop at={W(208)} x={960} y={800} until={W(213) - 0.1} from="up">
        <Chip label="The frame was already good" icon={<Icon.check size={38} color={C.accent} />} size={36} />
      </Pop>
      <Pop at={W(214)} x={960} y={800} from="up">
        <Chip label="Animation = bringing it alive" icon={<Icon.sparkle size={36} color={C.white} />} size={36} tint="dark" />
      </Pop>
    </Scene>
  );
};

/** 1:15 Weak frame + smooth animation = smoothly weak. */
export const SceneWeak: React.FC = () => {
  const t = useTime();
  const smooth = ease(t, W(223) - 0.1, W(223) + 0.7);
  return (
    <Scene from={W(217)} to={W(242)}>
      <Pop at={W(220)} x={960} y={118} from="down" dist={20}>
        <Chip label="Weak frame" icon={<Icon.cross size={36} color={C.white} />} size={38} tint="dark" />
      </Pop>
      <Pop at={W(217) + 0.1} x={960} y={CY} from="up" dist={60}>
        <PlayerCard weak smooth={smooth} playing={smooth > 0.1 ? 1 : 0} />
      </Pop>
      <Pop at={W(223)} x={960} y={800} until={W(237) - 0.15} from="up">
        <Chip label="+ smooth animation" icon={<Icon.play size={34} color={C.accent} />} size={36} />
      </Pop>
      <Pop at={W(237)} x={960} y={CY + 10} from="scale">
        <div style={{ transform: "rotate(-5deg)" }}>
          <LiquidGlass width={860} height={210} radius={R.pill} blur={12} sheen={out(t, W(237) + 0.1, W(237) + 1.1)}>
            <At x={430} y={105}>
              <div style={{ display: "flex", alignItems: "baseline", gap: 22 }}>
                <Txt size={124} serif italic color={C.accent}>
                  Smoothly
                </Txt>
                <Txt size={96} weight={800} display>
                  weak.
                </Txt>
              </div>
            </At>
          </LiquidGlass>
        </div>
      </Pop>
    </Scene>
  );
};

/** 1:21 Before animation, learn to build a great frame -> today's first episode. */
export const SceneFrameFirst: React.FC = () => {
  const t = useTime();
  const split = sp(t, W(251) - 0.05, 16, 120);
  const animX = lerp(960, 1250, Math.min(1.02, split));
  const tile = (label: string, serif: boolean, icon: React.ReactNode) => (
    <LiquidGlass solid width={440} height={290} radius={R.card} blur={8}>
      <At x={220} y={105}>
        <Fade>{icon}</Fade>
      </At>
      <At x={220} y={200}>
        {serif ? (
          <Txt size={100} serif italic color={C.accent}>
            {label}
          </Txt>
        ) : (
          <Txt size={70} weight={800} display>
            {label}
          </Txt>
        )}
      </At>
    </LiquidGlass>
  );
  return (
    <Scene from={W(242)} to={W(262)}>
      <Pop at={W(250)} x={960} y={150} until={W(256)} from="down" dist={20}>
        <div style={{ display: "flex", alignItems: "baseline", gap: 18 }}>
          <Txt size={56} weight={600}>First, a great</Txt>
          <Txt size={68} serif italic color={C.accent}>frame.</Txt>
        </div>
      </Pop>
      <Pop at={W(243)} x={animX} y={CY} until={W(256)} from="up">
        {tile("Animation", false, <Icon.play size={64} color={C.ink} />)}
      </Pop>
      <Pop at={W(251) - 0.05} x={670} y={CY} until={W(256)} from="left">
        {tile("Frame", true, <Icon.frame size={64} color={C.accent} />)}
      </Pop>
      <Pop at={W(252)} x={670} y={CY - 175} until={W(256)} from="down">
        <Chip label="01  first" size={30} tint="dark" />
      </Pop>
      <Pop at={W(253)} x={1250} y={CY - 175} until={W(256)} from="down">
        <Chip label="02  then" size={30} tint="dark" />
      </Pop>
      <Pop at={W(258)} x={960} y={CY} from="scale">
        <LiquidGlass width={400} height={400} radius={R.card + 20} blur={8} sheen={out(t, W(260), W(260) + 1.2)}>
          <At x={200} y={110}>
            <Txt size={40} weight={600} color={C.inkSoft} style={{ letterSpacing: "0.16em" }}>
              EPISODE
            </Txt>
          </At>
          <At x={200} y={225}>
            <Txt size={160} weight={800} color={C.accent} display style={{ textShadow: `0 0 40px ${C.accentGlow}` }}>
              01
            </Txt>
          </At>
          <At x={200} y={330}>
            <Txt size={46} serif italic>
              today
            </Txt>
          </At>
        </LiquidGlass>
      </Pop>
    </Scene>
  );
};

/** 1:28 Title: Design Principles & Composition. */
export const SceneTitle: React.FC = () => {
  const t = useTime();
  const query = "design principles rules";
  const typed = Math.floor(query.length * out(t, W(267), W(272) + 0.3));
  return (
    <Scene from={W(262) - 0.1} to={999}>
      <Pop at={W(262) - 0.1} x={960} y={200} from="down">
        <Chip label="Episode 01" icon={<Icon.play size={34} color={C.white} />} size={38} tint="dark" />
      </Pop>
      <Pop at={W(262)} x={960} y={CY + 20} from="up" dist={60}>
        <LiquidGlass width={1340} height={380} radius={R.card + 10} blur={9} sheen={out(t, W(265), W(265) + 1.3)}>
          <At x={670} y={125}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 26 }}>
              <Txt size={108} weight={800} display>
                Design
              </Txt>
              {t >= W(263) - 0.03 ? (
                <Txt size={108} weight={800} display>
                  Principles
                </Txt>
              ) : null}
            </div>
          </At>
          <At x={670} y={265}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 26, opacity: t >= W(264) - 0.03 ? 1 : 0 }}>
              <Txt size={136} serif italic color={C.accent}>
                &amp;
              </Txt>
              <Txt size={108} weight={800} display style={{ opacity: t >= W(265) - 0.03 ? 1 : 0 }}>
                Composition
              </Txt>
            </div>
          </At>
        </LiquidGlass>
      </Pop>
      <Pop at={W(267) - 0.1} x={960} y={790} from="up">
        <LiquidGlass solid width={720} height={92} radius={R.pill} tint="clear" blur={6}>
          <div style={{ position: "absolute", left: 34, top: 0, bottom: 0, display: "flex", alignItems: "center", gap: 18 }}>
            <Fade>
              <Icon.search size={38} color={C.inkSoft} />
            </Fade>
            <Txt size={38} weight={500}>
              {query.slice(0, typed)}
              <span style={{ color: C.accent, opacity: Math.floor(t * 2.5) % 2 === 0 ? 1 : 0 }}>|</span>
            </Txt>
          </div>
        </LiquidGlass>
      </Pop>
    </Scene>
  );
};
