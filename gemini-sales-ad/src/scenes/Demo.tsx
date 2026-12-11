import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {COPY} from '../copy';
import {C, FONT, SPRING_SNAP, SPRING_UI, T} from '../theme';
import {clamp, easeInCubic, easeInOutCubic, exitIn, keys, lerp, prog, sp} from '../lib';
import {Logo2D} from '../components/Primitives';
import {GlowWordsReveal, TypewriterLine} from '../components/TextAnims';
import {Cursor3D} from '../components/Cursor3D';
import {DotGlow, LiquidGlass} from '../components/LiquidGlass';
import {GeminiBorder} from '../components/Creative';

// 13.0-22.0 s PRODUCT DEMO (UI-first).
// The Gemini app UI is rebuilt in code from the supplied screenshot
// (reference/gemini_app_screenshot.jpg): black screen with a blue glow at the bottom, sparkle +
// "Ready when you are", three suggestion rows with line icons, Chat / Task toggle, dark prompt
// pill with +, mic and the round blue button. Laid out landscape for 16:9 so type stays >= 28 px.
// Colours sampled from the screenshot. Icons are simple line icons drawn in code.

const UI = {
  text: '#E0E0E0',
  textDim: 'rgba(224,224,224,0.6)',
  bar: '#1C1C1C',
  upgrade: '#1F3B9C',
  avatar: '#EB6D06',
  send: '#192967',
  card: '#141518',
  cardEdge: 'rgba(255,255,255,0.09)',
  bubble: '#26272B',
};

export const PANEL = {x: 176, y: 160, w: 1568, h: 780}; // + 16 px glass bezel: stays inside the 120 px margins at the 2.5 % push
const BAR = {x: 104, y: 660, w: 1360, h: 104};
const BTN = {w: 72, h: 72, circle: 72}; // round send button: waveform (empty) -> blue up-arrow (text typed), as in the Gemini app
const BTN_X = BAR.w - 16 - BTN.w;
export const BTN_SCREEN = {
  x: PANEL.x + BAR.x + BTN_X,
  y: PANEL.y + BAR.y + (BAR.h - BTN.h) / 2,
  w: BTN.w,
  h: BTN.h,
  cx: PANEL.x + BAR.x + BTN_X + BTN.w / 2,
  cy: PANEL.y + BAR.y + BAR.h / 2,
};

// demo beats (global frames)
const B = {
  panel: 384,
  typeStart: 452,
  fpc: 1.1,
  cursorIn: 510,
  arrive: 526,
  anticip: 533,
  press: 537,
  bubble: 544,
  think: 541, // "Analyzing..." glow pill (borrowed from the Gemini 3 reference ad)
  thinkOut: 556,
  icon: 558,
  blocks: 560,
  cursorOut: 630,
  cursorGone: 656,
};

// cursor path (screen space)
const P0 = {x: 1990, y: 1030};
const PC = {x: 1820, y: 760};
const P1 = {x: BTN_SCREEN.cx - 8, y: BTN_SCREEN.cy + 4};
const P2 = {x: 2010, y: 1160};
const bez = (t: number) => ({
  x: (1 - t) * (1 - t) * P0.x + 2 * (1 - t) * t * PC.x + t * t * P1.x,
  y: (1 - t) * (1 - t) * P0.y + 2 * (1 - t) * t * PC.y + t * t * P1.y,
});
const DIR = (() => {
  const dx = P1.x - PC.x;
  const dy = P1.y - PC.y;
  const l = Math.hypot(dx, dy);
  return {x: dx / l, y: dy / l};
})();

export const cursorPos = (f: number) => {
  if (f < B.arrive) return bez(easeInOutCubic(prog(f, B.cursorIn, B.arrive)));
  if (f < B.cursorOut) {
    const ft = 3 * Math.sin(Math.PI * prog(f, B.arrive, B.anticip)); // follow-through ~3 px
    const pb = keys(f, [B.anticip, B.anticip + 3, B.press], [0, 3, 0]); // anticipation pull-back
    return {x: P1.x + DIR.x * ft - pb * 0.7, y: P1.y + DIR.y * ft - pb};
  }
  const u = easeInCubic(prog(f, B.cursorOut, B.cursorGone)); // exit: ease-in, no bounce
  return {x: lerp(P1.x, P2.x, u), y: lerp(P1.y, P2.y, u)};
};

const cursorSquash = (f: number) =>
  keys(f, [B.anticip, B.anticip + 3, B.press, B.press + 1, B.press + 2, B.press + 4, B.press + 7, B.press + 10], [1, 1.03, 0.92, 0.92, 1.0, 1.04, 0.99, 1]);

// ------------------------------------------------------------ line icons (original, drawn in code)
const Ico: React.FC<{kind: string; size?: number; color?: string}> = ({kind, size = 40, color = UI.text}) => {
  const p = {fill: 'none', stroke: color, strokeWidth: 1.7, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" style={{display: 'block'}}>
      {kind === 'menu' && <path d="M4 9h16M4 15h16" {...p} strokeWidth={2} />}
      {kind === 'caret' && <path d="M7 10l5 5 5-5" {...p} />}
      {kind === 'newchat' && (
        <>
          <circle cx="11" cy="13" r="8" {...p} strokeDasharray="1.2 2.4" />
          <path d="M12.5 11.5l6.5-6.5M17 4.8l2.2 2.2" {...p} />
        </>
      )}
      {kind === 'book' && <path d="M12 7.5c-2.2-1.6-5-2-8-1.6v11.6c3-.4 5.8 0 8 1.6 2.2-1.6 5-2 8-1.6V5.9c-3-.4-5.8 0-8 1.6zM12 7.5v11.6" {...p} />}
      {kind === 'clip' && <path d="M15.5 7.5v8a3.5 3.5 0 0 1-7 0V6.8a2.3 2.3 0 0 1 4.6 0v8.2a1.1 1.1 0 0 1-2.2 0V8" {...p} />}
      {kind === 'store' && (
        <>
          <path d="M4.5 9.5l1.3-4.5h12.4l1.3 4.5a2.6 2.6 0 0 1-5 .8 2.6 2.6 0 0 1-5 0 2.6 2.6 0 0 1-5-.8z" {...p} />
          <path d="M5.5 11v8h13v-8M10 19v-4.5h4V19" {...p} />
        </>
      )}
      {kind === 'plus' && <path d="M12 5v14M5 12h14" {...p} strokeWidth={1.8} />}
      {kind === 'mic' && (
        <>
          <rect x="9" y="3.5" width="6" height="11" rx="3" {...p} />
          <path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v2.5" {...p} />
        </>
      )}
      {kind === 'wave' && <path d="M8 9v6M12 6v12M16 9v6" {...p} strokeWidth={2} />}
      {kind === 'up' && <path d="M12 19V5.5M6 11.5l6-6 6 6" {...p} strokeWidth={2} />}
    </svg>
  );
};

const Block: React.FC<{f: number; i: number}> = ({f, i}) => {
  const st = B.blocks + i * 6; // 6-frame stagger
  const s = sp(f, st, SPRING_UI);
  const y = (1 - s) * -48; // drop with bounce
  const air = clamp(1 - s); // shadow shifts as the block lands
  const a = COPY.demo.answers[i];
  return (
    <div
      style={{
        position: 'absolute',
        left: 200,
        top: 190 + i * 140,
        width: 1280,
        height: 128,
        opacity: clamp((f - st) / 5),
        transform: `translateY(${y}px)`,
        borderRadius: 24,
        background: `linear-gradient(180deg, #1A1B1F, ${UI.card})`,
        border: `1px solid ${UI.cardEdge}`,
        boxShadow: `inset 0 1px 0 rgba(255,255,255,0.08), 0 ${14 + 26 * air}px ${26 + 30 * air}px rgba(0,0,0,${0.5 - 0.15 * air})`,
      }}
    >
      <div style={{position: 'absolute', left: 30, top: 18, fontFamily: FONT, fontWeight: 600, fontSize: 32, color: C.white}}>{a.title}</div>
      <div style={{position: 'absolute', left: 30, top: 66}}>
        <GlowWordsReveal f={f} text={a.body} keys={a.keys} start={st + 8} gap={2} size={32} weight={300} />
      </div>
    </div>
  );
};

export const Demo: React.FC = () => {
  const f = useCurrentFrame();

  // panel entrance (tilt-orbit): overshoots ~2% and settles
  const s = sp(f, B.panel, SPRING_UI);
  const pScale = 0.6 + 0.4 * s;
  const rx = -22 * (1 - s);
  const ry = 18 * (1 - s);
  const pOp = clamp((f - B.panel) / 6);
  // inner wave: 4 frames after the panel, 3-frame stagger, top to bottom
  const inner = (k: number) => sp(f, B.panel + 4 + k * 3, SPRING_UI);
  const rise = (k: number): React.CSSProperties => ({opacity: clamp(inner(k) * 1.3), transform: `translateY(${(1 - inner(k)) * 18}px)`});

  // in-scene camera: gentle push toward Generate while typing, back for the answer
  const push = 0.025 * easeInOutCubic(prog(f, 450, 530)) * (1 - easeInOutCubic(prog(f, 540, 572)));
  const camScale = 1 + push;

  // glow-pill-morph exit: panel recedes (ease-in), the send button detaches and becomes benefit pill 1 (Benefits scene)
  const out = prog(f, T.glowMorph.from, T.glowMorph.from + 12);
  const outScale = 1 - 0.06 * out * out;
  const outOp = exitIn(f, T.glowMorph.from, T.glowMorph.from + 11);

  // empty state leaves right after the click (ease-in)
  const emptyOp = exitIn(f, B.press + 1, B.press + 9);
  const promptOp = f < B.press + 2 ? 1 : exitIn(f, B.press + 2, B.press + 8);
  const phOp = f < B.typeStart ? 1 : f > B.press + 18 ? clamp((f - (B.press + 18)) / 8) : 0;

  // send button: round waveform -> blue up-arrow as soon as typing starts (pops with SPRING_SNAP)
  const morph = sp(f, B.typeStart + 2, SPRING_SNAP);
  const swapPop = 1 + 0.12 * Math.sin(Math.PI * clamp(morph)) ; // small pop as the icon swaps
  const hover = clamp((f - (B.arrive - 4)) / 6) * (1 - clamp((f - B.cursorOut) / 8));
  const btnPress = keys(f, [B.press, B.press + 2, B.press + 3], [1, 0.95, 0.95]);
  const btnRel = f >= B.press + 3 ? 0.95 + 0.05 * sp(f, B.press + 3, SPRING_SNAP) : btnPress;
  const btnHidden = f >= T.glowMorph.from; // the pill becomes the morph element
  const micOp = 1; // mic stays, as in the app

  const rp = prog(f, B.press, B.press + 18); // click ripple

  // cursor
  const showCursor = f >= B.cursorIn && f < B.cursorGone;
  const cp = cursorPos(f);
  const trail: {x: number; y: number}[] = [];
  const moving = (f > B.cursorIn && f < B.arrive + 2) || (f > B.cursorOut && f < B.cursorGone);
  if (moving) {
    for (let k = 1; k <= 9; k++) trail.push(cursorPos(f - k * 0.6)); // comet trail (~5 frames long)
  }
  const burst = f >= B.press && f < B.press + 16 ? (f - B.press) / 16 : -1; // sparkle burst on click
  const tagOp = 1 - clamp((f - (B.arrive - 6)) / 6); // "You" tag shows while travelling, tucks away before the click
  const lift = f >= B.press && f < B.press + 3 ? 0.2 : 1;

  const bubbleS = sp(f, B.bubble, SPRING_UI);
  const iconS = sp(f, B.icon, SPRING_SNAP);
  const sugW = 760;
  // the screen's blue floor glow breathes a little brighter while Gemini answers
  const glowLift = 0.35 * clamp((f - B.think) / 8) * (1 - prog(f, B.thinkOut, B.thinkOut + 40));

  return (
    <AbsoluteFill
      style={{
        transform: `scale(${camScale * outScale})`,
        transformOrigin: `${BTN_SCREEN.cx}px ${BTN_SCREEN.cy}px`,
        opacity: outOp,
      }}
    >
      {/* contact shadow + blue spill on the "floor" under the panel */}
      <div
        style={{
          position: 'absolute',
          left: PANEL.x + 80,
          top: PANEL.y + PANEL.h - 40,
          width: PANEL.w - 160,
          height: 110,
          borderRadius: '50%',
          background: 'radial-gradient(closest-side, rgba(0,0,0,0.65), rgba(0,0,0,0))',
          opacity: pOp,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: PANEL.x - 60,
          top: PANEL.y + PANEL.h - 120,
          width: PANEL.w + 120,
          height: 220,
          borderRadius: '50%',
          background: 'radial-gradient(closest-side, rgba(40,80,210,0.35), rgba(40,80,210,0))',
          opacity: pOp * (0.8 + glowLift * 2),
          filter: 'blur(20px)',
        }}
      />
      {/* liquid-glass bezel around the app screen: refracts the background at its rim */}
      <LiquidGlass
        w={PANEL.w + 32}
        h={PANEL.h + 32}
        radius={56}
        bezel={20}
        refract={48}
        frost={5}
        tint={0.12}
        opacity={pOp}
        style={{
          position: 'absolute',
          left: PANEL.x - 16,
          top: PANEL.y - 16,
          transform: `perspective(1200px) rotateX(${rx}deg) rotateY(${ry}deg) scale(${pScale})`,
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: PANEL.x,
          top: PANEL.y,
          width: PANEL.w,
          height: PANEL.h,
          opacity: pOp,
          transform: `perspective(1200px) rotateX(${rx}deg) rotateY(${ry}deg) scale(${pScale})`,
          borderRadius: 40,
          overflow: 'hidden',
          // app screen: pure black that turns deep blue at the bottom (sampled from the screenshot)
          background: `linear-gradient(180deg, #000000 0%, #000000 46%, #04081A 66%, #0B1846 86%, rgb(${20 + 20 * glowLift},${38 + 30 * glowLift},${100 + 60 * glowLift}) 100%)`,
          border: '1px solid rgba(255,255,255,0.16)',
          boxShadow: 'inset 0 1px 0 rgba(255,255,255,0.22), 0 40px 90px rgba(0,0,0,0.6)',
        }}
      >
        {/* glass edge highlight (key light top-left) */}
        <div style={{position: 'absolute', inset: 0, borderRadius: 40, background: 'linear-gradient(135deg, rgba(255,255,255,0.07) 0%, rgba(255,255,255,0) 28%)', pointerEvents: 'none'}} />

        {/* top bar */}
        <div style={{position: 'absolute', left: 40, top: 28, display: 'flex', alignItems: 'center', gap: 34, ...rise(0)}}>
          <Ico kind="menu" size={44} />
          <div style={{display: 'flex', alignItems: 'center', gap: 8, fontFamily: FONT, fontWeight: 300, fontSize: 36, color: UI.text}}>
            {COPY.demo.appName}
            <Ico kind="caret" size={34} />
          </div>
        </div>
        <div style={{position: 'absolute', right: 40, top: 22, display: 'flex', alignItems: 'center', gap: 26, ...rise(0)}}>
          <Ico kind="newchat" size={44} />
          <div
            style={{
              height: 60,
              padding: '0 28px',
              borderRadius: 30,
              background: UI.upgrade,
              display: 'flex',
              alignItems: 'center',
              fontFamily: FONT,
              fontWeight: 300,
              fontSize: 30,
              color: '#D6E2FF',
            }}
          >
            {COPY.demo.upgrade}
          </div>
          <div
            style={{
              width: 56,
              height: 56,
              borderRadius: 28,
              background: UI.avatar,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontFamily: FONT,
              fontWeight: 300,
              fontSize: 30,
              color: C.white,
            }}
          >
            {COPY.demo.avatar}
          </div>
        </div>

        {/* empty state: sparkle + greeting */}
        <div style={{position: 'absolute', left: 0, right: 0, top: 140, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 22, opacity: emptyOp}}>
          <div style={rise(1)}>
            <Logo2D size={68} />
          </div>
          <div style={{fontFamily: FONT, fontWeight: 300, fontSize: 64, color: UI.text, letterSpacing: '-0.015em', ...rise(1)}}>{COPY.demo.greeting}</div>
        </div>

        {/* suggestion rows */}
        <div style={{position: 'absolute', left: (PANEL.w - sugW) / 2, top: 352, width: sugW, opacity: emptyOp}}>
          {COPY.demo.suggestions.map((t, i) => (
            <div key={i} style={{display: 'flex', alignItems: 'center', gap: 28, height: 58, ...rise(2 + i)}}>
              <Ico kind={['book', 'clip', 'store'][i]} size={40} />
              <div style={{fontFamily: FONT, fontWeight: 300, fontSize: 32, color: UI.text, whiteSpace: 'nowrap'}}>{t}</div>
            </div>
          ))}
        </div>

        {/* Chat / Task toggle */}
        <div style={{position: 'absolute', left: 0, right: 0, top: 560, display: 'flex', justifyContent: 'center', gap: 18, opacity: emptyOp}}>
          {COPY.demo.modes.map((m, i) => (
            <div
              key={m}
              style={{
                height: 60,
                padding: '0 30px',
                borderRadius: 30,
                display: 'flex',
                alignItems: 'center',
                fontFamily: FONT,
                fontWeight: 300,
                fontSize: 30,
                color: UI.text,
                background: i === 0 ? UI.bar : 'transparent',
                border: i === 0 ? '1px solid rgba(255,255,255,0.28)' : '1px solid transparent',
                ...rise(5),
              }}
            >
              {m}
            </div>
          ))}
        </div>

        {/* user prompt bubble (after Generate) */}
        {f >= B.bubble ? (
          <div
            style={{
              position: 'absolute',
              right: 120,
              top: 104,
              padding: '14px 30px',
              borderRadius: 28,
              background: UI.bubble,
              fontFamily: FONT,
              fontWeight: 300,
              fontSize: 30,
              color: C.white,
              opacity: clamp(bubbleS * 1.5),
              transform: `translateY(${(1 - bubbleS) * 24}px) scale(${0.96 + 0.04 * bubbleS})`,
              transformOrigin: 'right center',
              whiteSpace: 'nowrap',
            }}
          >
            {COPY.demo.prompt}
          </div>
        ) : null}

        {/* Analyzing... glow pill: blooms in after the click, then shrinks away as the answer lands */}
        {f >= B.think && f < B.thinkOut + 8 ? (
          <div
            style={{
              position: 'absolute',
              left: PANEL.w / 2 - 190,
              top: 330,
              width: 380,
              height: 92,
              opacity: clamp((f - B.think) / 4) * exitIn(f, B.thinkOut, B.thinkOut + 7),
              transform: `scale(${(0.85 + 0.15 * sp(f, B.think, SPRING_SNAP)) * (1 - 0.12 * clamp((f - B.thinkOut) / 7))})`,
            }}
          >
            <div style={{position: 'absolute', left: -160, top: -240}}>
              <DotGlow size={700} opacity={0.35} spacing={14} />
            </div>
            <div
              style={{
                position: 'absolute',
                inset: 0,
                borderRadius: 46,
                background: 'linear-gradient(180deg, #4A8CFF, #2A63E0)',
                border: '1px solid rgba(255,255,255,0.45)',
                boxShadow: `inset 0 2px 1px rgba(255,255,255,0.55), 0 0 ${40 + 50 * clamp((f - B.think) / 12)}px rgba(66,133,244,0.85), 0 0 ${120 * clamp((f - B.think) / 12)}px rgba(66,133,244,0.5)`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 18,
                fontFamily: FONT,
                fontWeight: 600,
                fontSize: 36,
                color: C.white,
              }}
            >
              <svg width={36} height={36} viewBox="0 0 24 24" style={{transform: `rotate(${(f - B.think) * 26}deg)`}}>
                <circle cx="12" cy="12" r="9" fill="none" stroke="rgba(255,255,255,0.3)" strokeWidth="2.6" />
                <circle cx="12" cy="12" r="9" fill="none" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" strokeDasharray="20 60" />
              </svg>
              {'Analyzing\u2026'}
            </div>
          </div>
        ) : null}

        {/* answer: sparkle icon + blocks */}
        {f >= B.icon ? (
          <div style={{position: 'absolute', left: 126, top: 202, transform: `scale(${iconS}) rotate(${(1 - iconS) * -40}deg)`}}>
            <Logo2D size={48} />
          </div>
        ) : null}
        {f >= B.blocks ? [0, 1, 2].map((i) => <Block key={i} f={f} i={i} />) : null}

        {/* the Gemini thread: a running four-colour border wraps the prompt while it types and thinks */}
        <div style={{position: 'absolute', left: BAR.x, top: BAR.y, width: BAR.w, height: BAR.h}}>
          <GeminiBorder
            f={f}
            w={BAR.w}
            h={BAR.h}
            radius={BAR.h / 2}
            width={3}
            opacity={clamp((f - B.typeStart) / 10) * exitIn(f, B.thinkOut, B.thinkOut + 12)}
          />
        </div>
        {/* prompt bar */}
        <div
          style={{
            position: 'absolute',
            left: BAR.x,
            top: BAR.y,
            width: BAR.w,
            height: BAR.h,
            borderRadius: BAR.h / 2,
            background: UI.bar,
            border: '1px solid rgba(255,255,255,0.06)',
            boxShadow: `inset 0 1px 0 rgba(255,255,255,0.07), 0 0 ${34 * clamp((f - B.typeStart) / 10) * (1 - prog(f, B.press + 10, B.press + 30))}px rgba(66,133,244,0.4)`,
            ...rise(6),
          }}
        >
          <div style={{position: 'absolute', left: 30, top: (BAR.h - 44) / 2}}>
            <Ico kind="plus" size={44} />
          </div>
          <div style={{position: 'absolute', left: 104, top: 31, fontFamily: FONT, fontWeight: 300, fontSize: 34, color: UI.textDim, opacity: phOp}}>
            {COPY.demo.inputPlaceholder}
          </div>
          {f >= B.typeStart ? (
            <div style={{position: 'absolute', left: 104, top: 32, opacity: promptOp}}>
              <TypewriterLine f={f} text={COPY.demo.prompt} start={B.typeStart} fpc={B.fpc} size={32} weight={300} caretUntil={B.press} />
            </div>
          ) : null}
          <div style={{position: 'absolute', right: 16 + BTN.circle + 26, top: (BAR.h - 42) / 2, opacity: micOp}}>
            <Ico kind="mic" size={42} />
          </div>
          {/* send button: round waveform -> blue up-arrow (the user's reference) */}
          <div
            style={{
              position: 'absolute',
              right: 16,
              top: (BAR.h - BTN.h) / 2,
              width: BTN.w,
              height: BTN.h,
              borderRadius: BTN.h / 2,
              background: morph > 0.05 ? (hover > 0.05 ? `rgb(${31 + 20 * hover},${59 + 30 * hover},${156 + 50 * hover})` : UI.upgrade) : UI.send,
              boxShadow: `0 0 ${6 + 30 * hover}px rgba(66,133,244,${0.2 + 0.5 * hover}), inset 0 1px 0 rgba(255,255,255,0.22)`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              overflow: 'hidden',
              transform: `scale(${btnRel * (morph > 0.02 && morph < 1.2 ? swapPop : 1)})`,
              transformOrigin: 'center',
              opacity: btnHidden ? 0 : 1,
            }}
          >
            <div style={{position: 'absolute', opacity: 1 - clamp(morph * 2)}}>
              <Ico kind="wave" size={44} color="#FFFFFF" />
            </div>
            <div style={{position: 'absolute', opacity: clamp((morph - 0.3) * 2), transform: `translateY(${(1 - clamp(morph)) * 10}px)`}}>
              <Ico kind="up" size={44} color="#FFFFFF" />
            </div>
          </div>
        </div>
      </div>

      {/* click ripple */}
      {rp > 0 && rp < 1 ? (
        <div
          style={{
            position: 'absolute',
            left: P1.x - 80 * rp,
            top: P1.y - 80 * rp,
            width: 160 * rp,
            height: 160 * rp,
            borderRadius: '50%',
            border: `${3 - 2 * rp}px solid rgba(174,203,250,${0.85 * (1 - rp)})`,
            boxShadow: `0 0 24px rgba(66,133,244,${0.5 * (1 - rp)})`,
          }}
        />
      ) : null}

      {showCursor ? <Cursor3D x={cp.x} y={cp.y} squash={cursorSquash(f)} lift={lift} trail={trail} burst={burst} tagOpacity={tagOp} /> : null}
    </AbsoluteFill>
  );
};

export const DEMO_BEATS = B;
export const TYPE_DONE = (B.typeStart + COPY.demo.prompt.length * B.fpc) | 0;
