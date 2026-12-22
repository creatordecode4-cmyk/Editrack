import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {E, H, W, a} from './theme';

/* ---------------------------------------------------------------- image inserts */
const Slides: React.FC<{files: string[]; per: number}> = ({files, per}) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {files.map((src, i) => {
        const t = f - i * per;
        if (t < -1 || t > per + 8) return null;
        const o = i === 0 ? 1 : a(t, 0, 8, 0, 1, E.lin);
        const s = 1 + 0.05 * Math.max(0, Math.min(1, t / (per + 8)));
        return (
          <AbsoluteFill key={src} style={{opacity: o}}>
            <Img src={staticFile(src)} style={{width: W, height: H, objectFit: 'cover', transform: `scale(${s})`}} />
          </AbsoluteFill>
        );
      })}
    </AbsoluteFill>
  );
};
export const BAD_PER = 60;
export const GOOD_PER = 45;
export const BadResults: React.FC = () => <Slides files={['extras/bad1.jpg', 'extras/bad2.jpg']} per={BAD_PER} />;
export const GoodResults: React.FC = () => (
  <Slides files={[1, 2, 3, 4, 5, 6, 7].map((i) => `extras/good${i}.jpg`)} per={GOOD_PER} />
);

/* ---------------------------------------------------------------- GitHub steps */
const SW = 720;
const SH = 1604;
const PH = 940; // phone screen height on canvas
const K = PH / SH;
const PW = SW * K;
type Step = {img: string; title: string; sub: string; tap?: [number, number]; type?: {x: number; y: number; text: string}};
const STEPS: Step[] = [
  {img: 'extras/gh1.jpg', title: 'Search "GitHub"', sub: 'Open Google and tap the first result.', tap: [105, 905]},
  {img: 'extras/gh3.jpg', title: 'Sign in', sub: 'You land on your dashboard. Tap the menu.', tap: [63, 240]},
  {img: 'extras/gh4.jpg', title: 'Open the menu', sub: 'This is where your repositories live.', tap: [190, 640]},
  {img: 'extras/gh5.jpg', title: 'New repository', sub: 'Give it a short name.', type: {x: 135, y: 1021, text: 'my-gta-game'}},
  {img: 'extras/gh6.jpg', title: 'Create repository', sub: 'Scroll down and tap the green button.', tap: [553, 1100]},
];
export const GH_STEP = 84;
export const GH_FRAMES = STEPS.length * GH_STEP + 66;

export const GitHubSteps: React.FC = () => {
  const f = useCurrentFrame();
  const n = STEPS.length;
  const idx = Math.min(n - 1, Math.floor(f / GH_STEP));
  const done = f >= n * GH_STEP;
  const px = W - 300 - PW;
  const py = (H - PH) / 2;
  return (
    <AbsoluteFill style={{background: 'radial-gradient(1200px 800px at 70% 50%, #1b2233 0%, #0b0e15 70%)', fontFamily: 'JetBrains Mono, monospace'}}>
      {/* left: step text */}
      <div style={{position: 'absolute', left: 150, top: 250, width: 820}}>
        <div style={{color: '#7d8590', fontSize: 30, letterSpacing: 6, fontWeight: 600}}>HOW TO CREATE A REPOSITORY</div>
        {STEPS.map((s, i) => {
          const t = f - i * GH_STEP;
          if (i !== idx || done) return null;
          const o = a(t, 2, 12) * (i < n - 1 ? a(t, GH_STEP - 8, 8, 1, 0, E.lin) : 1);
          return (
            <div key={i} style={{opacity: o, transform: `translateY(${a(t, 2, 16, 40, 0)}px)`, marginTop: 60}}>
              <div style={{color: '#3fb950', fontSize: 40, fontWeight: 700}}>STEP {i + 1}</div>
              <div style={{color: '#fff', fontSize: 96, fontFamily: 'Instrument Serif, serif', lineHeight: 1.05, marginTop: 14}}>{s.title}</div>
              <div style={{color: '#c9d1d9', fontSize: 34, marginTop: 28, lineHeight: 1.4}}>{s.sub}</div>
            </div>
          );
        })}
        {done && (
          <div style={{opacity: a(f, n * GH_STEP, 12), transform: `scale(${a(f, n * GH_STEP, 18, 0.9, 1, E.back)})`, transformOrigin: 'left top', marginTop: 60}}>
            <div style={{color: '#3fb950', fontSize: 40, fontWeight: 700}}>DONE</div>
            <div style={{color: '#fff', fontSize: 96, fontFamily: 'Instrument Serif, serif', lineHeight: 1.05, marginTop: 14}}>Repository created.</div>
          </div>
        )}
        {/* progress dots */}
        <div style={{position: 'absolute', top: 560, display: 'flex', gap: 14}}>
          {STEPS.map((_, i) => (
            <div key={i} style={{width: i === idx && !done ? 64 : 22, height: 10, borderRadius: 5, background: i < idx || done ? '#3fb950' : i === idx ? '#fff' : '#30363d'}} />
          ))}
        </div>
      </div>
      {/* right: phone */}
      <div
        style={{
          position: 'absolute', left: px - 16, top: py - 16, width: PW + 32, height: PH + 32, borderRadius: 54, background: '#05070a',
          boxShadow: '0 40px 120px rgba(0,0,0,.7), 0 0 0 2px #2a3140', transform: `translateY(${a(f, 0, 22, 80, 0)}px)`, opacity: a(f, 0, 12),
        }}
      >
        <div style={{position: 'absolute', left: 16, top: 16, width: PW, height: PH, borderRadius: 40, overflow: 'hidden', background: '#0d1117'}}>
          {STEPS.map((s, i) => {
            const t = f - i * GH_STEP;
            if (t < -1 || (i < n - 1 && t > GH_STEP + 14)) return null;
            const slide = i === 0 ? 0 : a(t, 0, 14, PW, 0, E.quint);
            const tapAt = 46;
            const typ = s.type;
            const chars = typ ? Math.max(0, Math.min(typ.text.length, Math.floor((t - 22) / 3.2))) : 0;
            return (
              <div key={i} style={{position: 'absolute', inset: 0, transform: `translateX(${slide}px)`}}>
                <Img src={staticFile(s.img)} style={{width: PW, height: PH}} />
                {typ && (
                  <div style={{position: 'absolute', left: typ.x * K, top: (typ.y - 22) * K, color: '#e6edf3', fontSize: 30 * K * 1.25, fontFamily: 'system-ui, sans-serif', whiteSpace: 'pre'}}>
                    {typ.text.slice(0, chars)}
                    <span style={{opacity: Math.floor(t / 8) % 2 ? 0 : 1, color: '#58a6ff'}}>|</span>
                  </div>
                )}
                {typ && (
                  <div style={{position: 'absolute', left: 113 * K, top: 989 * K, width: 576 * K, height: 64 * K, borderRadius: 8, border: '2px solid #58a6ff', opacity: a(t, 14, 8), boxShadow: '0 0 18px rgba(88,166,255,.6)'}} />
                )}
                {s.tap && t >= tapAt - 22 && (
                  <>
                    {/* finger dot travels to the target, presses, ripple goes out */}
                    <div
                      style={{
                        position: 'absolute', width: 44, height: 44, borderRadius: 22, background: 'rgba(255,255,255,.92)', boxShadow: '0 4px 16px rgba(0,0,0,.6)',
                        left: s.tap[0] * K - 22 + a(t, tapAt - 22, 20, 120, 0), top: s.tap[1] * K - 22 + a(t, tapAt - 22, 20, 160, 0),
                        opacity: a(t, tapAt - 22, 6) * a(t, tapAt + 14, 8, 1, 0, E.lin),
                        transform: `scale(${t >= tapAt && t < tapAt + 6 ? 0.72 : 1})`,
                      }}
                    />
                    {t >= tapAt && (
                      <div
                        style={{
                          position: 'absolute', left: s.tap[0] * K - 60, top: s.tap[1] * K - 60, width: 120, height: 120, borderRadius: 60,
                          border: '4px solid #58a6ff', opacity: a(t, tapAt, 18, 0.9, 0, E.lin), transform: `scale(${a(t, tapAt, 18, 0.3, 1.5)})`,
                        }}
                      />
                    )}
                  </>
                )}
              </div>
            );
          })}
          {done && (
            <div style={{position: 'absolute', inset: 0, background: 'rgba(13,17,23,.92)', opacity: a(f, n * GH_STEP, 10), display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 24}}>
              <div style={{width: 150, height: 150, borderRadius: 75, background: '#238636', display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${a(f, n * GH_STEP + 4, 16, 0, 1, E.back)})`}}>
                <svg width="84" height="84" viewBox="0 0 24 24"><path d="M4 12.5l5 5L20 6.5" stroke="#fff" strokeWidth="3" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
              </div>
              <div style={{color: '#e6edf3', fontSize: 30, fontWeight: 600}}>my-gta-game</div>
            </div>
          )}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------------------------------------------------------- 2D cartoon of the creator */
export type IconKind =
  | 'claude' | 'gemini' | 'blender' | 'bulb' | 'question' | 'bug' | 'github'
  | 'moon' | 'sun' | 'cube' | 'warning' | 'loading' | 'live' | 'controller' | 'chat' | 'plane';
const TILE_C: Record<IconKind, [string, string]> = {
  claude: ['#e58a66', '#c9603c'], gemini: ['#1b2440', '#0e1326'], blender: ['#f4f4f6', '#d5d8e0'], bulb: ['#ffd95a', '#f2a81d'],
  question: ['#6b4fd8', '#40288f'], bug: ['#ef5a5a', '#a82222'], github: ['#2b3140', '#11151c'],
  moon: ['#3d4ca3', '#1b225c'], sun: ['#ffcf4d', '#f28a1e'], cube: ['#4fb8ff', '#2a5fd6'], warning: ['#ff7448', '#c4291f'],
  loading: ['#2f4080', '#151d42'], live: ['#3ddc84', '#14894b'], controller: ['#9b6bff', '#5a2fc4'], chat: ['#53a0ff', '#2a5ee0'],
  plane: ['#3fd0e0', '#1580a8'],
};
const TILE_GLOW: Partial<Record<IconKind, string>> = {blender: '#ff9a3c', gemini: '#5aa2ff', github: '#9aa7c0', moon: '#8ea2ff', loading: '#6fb6ff'};
/** prog: 0..1 fill of the loading ring; f: frame, for the small looping glyph motions (sun rays, live pulse, chat dots) */
const Tile: React.FC<{kind: IconKind; size: number; prog?: number; f?: number}> = ({kind, size, prog = 0, f = 0}) => {
  const [c0, c1] = TILE_C[kind];
  const glow = TILE_GLOW[kind] ?? c0;
  const ring = 2 * Math.PI * 30;
  return (
    <div style={{width: size, height: size, borderRadius: size * 0.26, background: `linear-gradient(160deg, ${c0}, ${c1})`, boxShadow: `0 0 ${size * 0.5}px ${glow}aa, 0 0 0 3px rgba(255,255,255,.25) inset, 0 16px 40px rgba(0,0,0,.5)`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      <svg width={size * 0.64} height={size * 0.64} viewBox="-50 -50 100 100">
        {kind === 'claude' && [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((i) => (
          <rect key={i} x={-4.2} y={-46 + (i % 2) * 6} width={8.4} height={40 - (i % 2) * 6} rx={4.2} fill="#fff" transform={`rotate(${i * 30})`} />
        ))}
        {kind === 'gemini' && (
          <>
            <defs><linearGradient id="gm" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#6fb0ff" /><stop offset="1" stopColor="#b08cff" /></linearGradient></defs>
            <path d="M0 -46 C4 -16 16 -4 46 0 C16 4 4 16 0 46 C-4 16 -16 4 -46 0 C-16 -4 -4 -16 0 -46Z" fill="url(#gm)" />
          </>
        )}
        {kind === 'blender' && (
          <>
            <path d="M-44 14 L4 -30 L-22 -30" stroke="#f5792a" strokeWidth="11" fill="none" strokeLinecap="round" strokeLinejoin="round" />
            <ellipse cx="10" cy="8" rx="34" ry="30" fill="#f5792a" />
            <circle cx="12" cy="8" r="17" fill="#fff" />
            <circle cx="12" cy="8" r="10" fill="#2a6fc9" />
          </>
        )}
        {kind === 'bulb' && (
          <>
            <path d="M0 -42 C-24 -42 -34 -22 -30 -6 C-27 6 -16 12 -14 24 L14 24 C16 12 27 6 30 -6 C34 -22 24 -42 0 -42Z" fill="#fff" />
            <rect x="-13" y="29" width="26" height="8" rx="4" fill="#fff" /><rect x="-9" y="40" width="18" height="7" rx="3.5" fill="#fff" />
          </>
        )}
        {kind === 'question' && <text x="0" y="30" textAnchor="middle" fontSize="92" fontWeight="800" fontFamily="system-ui, sans-serif" fill="#fff">?</text>}
        {kind === 'bug' && (
          <>
            {[-1, 1].map((s) => [-18, 2, 22].map((y) => <path key={`${s}${y}`} d={`M${s * 18} ${y} L${s * 42} ${y - 8}`} stroke="#fff" strokeWidth="7" strokeLinecap="round" />))}
            <ellipse cx="0" cy="6" rx="24" ry="32" fill="#fff" /><circle cx="0" cy="-30" r="14" fill="#fff" />
            <path d="M0 -20 L0 36" stroke="#c23030" strokeWidth="5" />
          </>
        )}
        {kind === 'moon' && (
          <g transform="translate(6 -3)">
            <path d="M10 -32 A34 34 0 1 0 32 12 A26.6 26.6 0 0 1 10 -32Z" fill="#fff6d2" />
            <circle cx="25" cy="-27" r="3.4" fill="#fff" opacity={0.75 + 0.25 * Math.sin(f / 7)} />
            <circle cx="37" cy="-9" r="2.3" fill="#fff" opacity={0.7 + 0.3 * Math.sin(f / 5 + 2)} />
          </g>
        )}
        {kind === 'sun' && (
          <>
            {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => (
              <rect key={i} x={-4.5} y={-46} width={9} height={14} rx={4.5} fill="#fff" transform={`rotate(${i * 45 + f * 0.6})`} />
            ))}
            <circle r="22" fill="#fff" />
          </>
        )}
        {kind === 'cube' && (
          <g transform="translate(0 -1)">
            <path d="M0 -40 L36 -20 L0 0 L-36 -20Z" fill="#fff" />
            <path d="M-36 -20 L0 0 L0 42 L-36 22Z" fill="#fff" opacity={0.8} />
            <path d="M0 0 L36 -20 L36 22 L0 42Z" fill="#fff" opacity={0.55} />
          </g>
        )}
        {kind === 'warning' && (
          <g transform="translate(0 3)">
            <path d="M0 -36 L38 30 L-38 30Z" fill="#fff" stroke="#fff" strokeWidth="12" strokeLinejoin="round" />
            <rect x="-5.5" y="-14" width="11" height="28" rx="5.5" fill={c1} />
            <circle cx="0" cy="22" r="6" fill={c1} />
          </g>
        )}
        {kind === 'loading' && (
          <>
            <circle r="30" fill="none" stroke="rgba(255,255,255,.22)" strokeWidth="11" />
            {prog > 0.005 && (
              <circle r="30" fill="none" stroke="#fff" strokeWidth="11" strokeLinecap="round" strokeDasharray={ring} strokeDashoffset={ring * (1 - prog)} transform="rotate(-90)" />
            )}
          </>
        )}
        {kind === 'live' && (
          <>
            {[0, 1].map((k) => {
              const ph = (f / 42 + k * 0.5) % 1;
              return <circle key={k} r={13 + 30 * ph} fill="none" stroke="#fff" strokeWidth={1 + 5 * (1 - ph)} opacity={1 - ph} />;
            })}
            <circle r="14" fill="#fff" />
          </>
        )}
        {kind === 'controller' && (
          <g transform="translate(0 -7)">
            <path d="M-28 -16 L28 -16 C40 -16 46 -8 48 4 C50 18 47 30 38 30 C30 30 27 22 21 15 L-21 15 C-27 22 -30 30 -38 30 C-47 30 -50 18 -48 4 C-46 -8 -40 -16 -28 -16Z" fill="#fff" />
            <rect x="-36" y="-3.5" width="20" height="7" rx="2" fill={c1} />
            <rect x="-29.5" y="-10" width="7" height="20" rx="2" fill={c1} />
            {[[24, -5], [32, 3], [16, 3], [24, 11]].map(([x, y]) => <circle key={`${x}${y}`} cx={x} cy={y} r="4.3" fill={c1} />)}
          </g>
        )}
        {kind === 'chat' && (
          <g transform="translate(0 -2)">
            <rect x="-40" y="-34" width="80" height="56" rx="18" fill="#fff" />
            <path d="M-20 16 L-27 38 L4 18Z" fill="#fff" />
            {[-17, 0, 17].map((x, k) => (
              <circle key={x} cx={x} cy="-6" r="6" fill={c1} opacity={0.45 + 0.55 * Math.max(0, Math.sin(f / 6 - k * 0.9))} />
            ))}
          </g>
        )}
        {kind === 'plane' && (
          <g transform="translate(-1 1)">
            <path d="M-42 -4 L40 -34 L-4 10Z" fill="#fff" />
            <path d="M-4 10 L40 -34 L16 34Z" fill="#fff" opacity={0.78} />
            <path d="M-4 10 L2 32 L9 20Z" fill="#fff" opacity={0.55} />
          </g>
        )}
        {kind === 'github' && (
          <>
            <circle r="44" fill="#fff" />
            <path d="M-22 30 C-30 4 -24 -8 -20 -12 L-24 -30 L-8 -22 C-2 -24 2 -24 8 -22 L24 -30 L20 -12 C24 -8 30 4 22 30 C14 40 -14 40 -22 30Z" fill="#11151c" />
          </>
        )}
      </svg>
    </div>
  );
};

const SKIN = '#c98d63';
const SKIN_D = '#a86f49';
const HAIR = '#15131a';
const SHIRT = '#8d7c69';
const SHIRT_D = '#6c5d4d';

const Kid: React.FC<{f: number; prop: 'phone' | 'notebook'; look: number}> = ({f, prop, look}) => {
  const bob = Math.sin(f / 22) * 4;
  const blinkT = f % 96;
  const blink = blinkT < 5 ? 1 - Math.abs(blinkT - 2.5) / 2.5 : 0;
  const ex = look * 7; // pupils follow the icons
  const brow = -Math.abs(look) * 3;
  return (
    <svg viewBox="0 0 900 900" width={900} height={900} style={{overflow: 'visible'}}>
      <defs>
        <radialGradient id="face" cx="0.45" cy="0.4" r="0.75"><stop offset="0" stopColor="#dba276" /><stop offset="0.7" stopColor={SKIN} /><stop offset="1" stopColor={SKIN_D} /></radialGradient>
        <linearGradient id="shirt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#9c8a76" /><stop offset="1" stopColor={SHIRT_D} /></linearGradient>
        <linearGradient id="hair" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#2c2836" /><stop offset="1" stopColor={HAIR} /></linearGradient>
        <radialGradient id="glowp" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stopColor="#9fd0ff" stopOpacity="0.3" /><stop offset="1" stopColor="#9fd0ff" stopOpacity="0" /></radialGradient>
      </defs>
      {/* body */}
      <g transform={`translate(0 ${bob * 0.4})`}>
        <path d="M150 900 C150 720 250 640 360 620 L540 620 C650 640 750 720 750 900Z" fill="url(#shirt)" />
        <path d="M360 620 L450 720 L540 620 L520 600 L380 600Z" fill={SKIN_D} />
        <path d="M340 612 L450 728 L404 770 L318 660Z" fill="#a39280" />
        <path d="M560 612 L450 728 L496 770 L582 660Z" fill="#a39280" />
        <circle cx="450" cy="790" r="7" fill={SHIRT_D} /><circle cx="450" cy="840" r="7" fill={SHIRT_D} />
        {/* neck */}
        <path d="M392 540 L392 630 Q450 680 508 630 L508 540Z" fill={SKIN_D} />
      </g>
      {/* head */}
      <g transform={`translate(0 ${bob}) rotate(${look * 2.2} 450 560)`}>
        <ellipse cx="292" cy="410" rx="30" ry="44" fill={SKIN} /><ellipse cx="608" cy="410" rx="30" ry="44" fill={SKIN} />
        <ellipse cx="294" cy="412" rx="13" ry="24" fill={SKIN_D} /><ellipse cx="606" cy="412" rx="13" ry="24" fill={SKIN_D} />
        <path d="M300 370 C300 250 370 200 450 200 C530 200 600 250 600 370 C600 500 540 590 450 590 C360 590 300 500 300 370Z" fill="url(#face)" />
        {/* hair: thick messy fringe */}
        <path d="M278 372 C250 250 300 150 420 132 C400 112 440 100 470 118 C560 104 650 180 628 330 C622 366 612 384 604 392 C606 340 590 300 566 280 C548 318 520 316 506 286 C494 322 458 326 440 292 C424 326 388 322 376 290 C352 318 318 330 302 396 C292 392 282 384 278 372Z" fill="url(#hair)" />
        <path d="M420 132 C380 150 350 190 344 240" stroke="#3a3546" strokeWidth="8" fill="none" strokeLinecap="round" />
        <path d="M480 128 C520 150 540 190 540 232" stroke="#3a3546" strokeWidth="8" fill="none" strokeLinecap="round" />
        {/* brows */}
        <path d={`M346 ${362 + brow} Q384 ${342 + brow} 420 ${358 + brow}`} stroke={HAIR} strokeWidth="13" fill="none" strokeLinecap="round" />
        <path d={`M480 ${358 + brow} Q516 ${342 + brow} 554 ${362 + brow}`} stroke={HAIR} strokeWidth="13" fill="none" strokeLinecap="round" />
        {/* eyes */}
        {[386, 514].map((cx) => (
          <g key={cx}>
            <ellipse cx={cx} cy="412" rx="34" ry={34 * (1 - blink * 0.92)} fill="#fff" />
            {blink < 0.6 && (
              <>
                <circle cx={cx + ex} cy="416" r="21" fill="#3a2418" /><circle cx={cx + ex} cy="416" r="11" fill="#120b08" />
                <circle cx={cx + ex + 8} cy="406" r="7" fill="#fff" />
              </>
            )}
            <path d={`M${cx - 36} ${404 - 8 * (1 - blink)} Q${cx} ${374 + blink * 36} ${cx + 36} ${404 - 8 * (1 - blink)}`} stroke={HAIR} strokeWidth="7" fill="none" strokeLinecap="round" />
          </g>
        ))}
        {/* nose, mouth, cheeks */}
        <path d="M444 440 Q434 480 450 488 Q466 488 462 478" stroke={SKIN_D} strokeWidth="7" fill="none" strokeLinecap="round" />
        <path d="M410 528 Q450 556 492 526" stroke="#7a3f2a" strokeWidth="9" fill="none" strokeLinecap="round" />
        <ellipse cx="350" cy="480" rx="30" ry="18" fill="#e0876a" opacity="0.28" /><ellipse cx="550" cy="480" rx="30" ry="18" fill="#e0876a" opacity="0.28" />
        {prop === 'phone' && <ellipse cx="450" cy="520" rx="170" ry="120" fill="url(#glowp)" />}
      </g>
      {/* hands + prop */}
      {prop === 'phone' ? (
        <g transform={`translate(0 ${bob * 0.6})`}>
          <rect x="356" y="700" width="188" height="230" rx="26" fill="#0c0f16" stroke="#3b4458" strokeWidth="5" />
          <circle cx="450" cy="745" r="20" fill="#1c2230" /><circle cx="450" cy="745" r="9" fill="#2f3a52" />
          <ellipse cx="350" cy="820" rx="44" ry="62" fill={SKIN} /><ellipse cx="550" cy="820" rx="44" ry="62" fill={SKIN} />
          <path d="M332 790 Q360 780 384 800" stroke={SKIN_D} strokeWidth="6" fill="none" /><path d="M568 790 Q540 780 516 800" stroke={SKIN_D} strokeWidth="6" fill="none" />
        </g>
      ) : (
        <g transform={`translate(0 ${bob * 0.3})`}>
          <g transform="rotate(-6 450 830)">
            <rect x="250" y="760" width="400" height="170" rx="10" fill="#f3efe4" /><rect x="250" y="760" width="400" height="170" rx="10" fill="none" stroke="#c9c2b0" strokeWidth="4" />
            <line x1="450" y1="762" x2="450" y2="928" stroke="#c9c2b0" strokeWidth="4" />
            {[0, 1, 2, 3].map((i) => {
              const p = Math.max(0, Math.min(1, (f - 30 - i * 22) / 18));
              return <line key={i} x1="476" y1={792 + i * 30} x2={476 + 140 * p} y2={792 + i * 30} stroke="#3d4a6b" strokeWidth="6" strokeLinecap="round" />;
            })}
            {[0, 1, 2].map((i) => <line key={i} x1="276" y1={792 + i * 30} x2={400 - i * 20} y2={792 + i * 30} stroke="#9aa3b8" strokeWidth="6" strokeLinecap="round" />)}
          </g>
          <g transform={`translate(${Math.sin(f / 2.2) * 5 + Math.min(60, Math.max(0, f - 30) * 0.5)} ${Math.cos(f / 1.7) * 3})`}>
            <rect x="520" y="700" width="16" height="130" rx="6" fill="#ffcc3d" transform="rotate(24 528 765)" />
            <ellipse cx="540" cy="800" rx="46" ry="54" fill={SKIN} />
          </g>
          <ellipse cx="300" cy="850" rx="46" ry="54" fill={SKIN} />
        </g>
      )}
    </svg>
  );
};

export type ToonProps = {
  icons: {
    kind: IconKind; side: -1 | 1; at: number; swapTo?: IconKind; swapAt?: number; x?: number; y?: number; enter?: 'pop' | 'drop' | 'slide' | 'spin'; size?: number; link?: number[];
    swaps?: {at: number; to: IconKind}[]; // several swaps (e.g. moon -> sun -> moon)
    shake?: boolean; // small shake after landing, then short bursts
    fill?: [number, number, number]; // loading ring: start frame, end frame, final fill (0..1)
    fly?: boolean; // this icon's links fly out as a glowing comet
    linkAt?: number; // frame the link starts drawing (default: 6 frames after both icons are in)
    behind?: {x: number; y: number; rx: number; ry: number}; // links fade out inside this ellipse, so they pass behind his head
  }[];
  prop?: 'phone' | 'notebook';
  bg?: string;
  vid?: string;
  cam?: 'in' | 'out' | 'panL' | 'panR' | 'tiltUp' | 'shake';
  pulse?: string;
};
export const TOON_FRAMES = 150;
const FLY_FRAMES = 26;
export const Toon: React.FC<ToonProps> = ({icons, prop = 'phone', bg, vid, cam = 'in', pulse}) => {
  const f = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const p = f / durationInFrames;
  const zoom = cam === 'out' ? 1.2 - 0.14 * p : cam === 'in' ? 1.04 + 0.1 * p : cam === 'shake' ? 1.1 + 0.03 * p : 1.12;
  const camX = cam === 'panL' ? 60 - 120 * p : cam === 'panR' ? -60 + 120 * p : cam === 'shake' ? Math.sin(f * 1.7) * 5 * Math.max(0, Math.sin(f / 12)) : 0;
  const camY = cam === 'tiltUp' ? -50 + 100 * p : cam === 'shake' ? Math.cos(f * 2.1) * 4 * Math.max(0, Math.sin(f / 12)) : 0;
  // look toward the newest icon
  let look = 0;
  icons.forEach((ic) => {
    look += ic.side * a(f, ic.at, 10) * a(f, ic.at + 34, 14, 1, 0, E.inOut);
  });
  look = Math.max(-1, Math.min(1, look));
  return (
    <AbsoluteFill style={{background: '#0b0a1a', overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: `translate(${camX}px, ${camY}px) scale(${zoom})`, transformOrigin: '50% 45%'}}>
        {vid ? (
          <OffthreadVideo src={staticFile(vid)} muted style={{width: W, height: H, objectFit: 'cover'}} />
        ) : bg ? (
          <Img src={staticFile(bg)} style={{width: W, height: H, objectFit: 'cover'}} />
        ) : (
          <>
        {/* room */}
        <AbsoluteFill style={{background: 'linear-gradient(180deg, #151233 0%, #1d1740 55%, #120f28 100%)'}} />
        <div style={{position: 'absolute', left: 120, top: 110, width: 430, height: 520, borderRadius: 14, background: 'linear-gradient(180deg,#1f2a5c,#141a3d)', boxShadow: '0 0 0 10px #0f0d24', opacity: 0.9}}>
          <div style={{position: 'absolute', left: 210, top: 0, width: 10, height: 520, background: '#0f0d24'}} />
          <div style={{position: 'absolute', left: 0, top: 255, width: 430, height: 10, background: '#0f0d24'}} />
          {[[60, 70], [300, 120], [130, 200], [340, 330], [80, 400]].map(([x, y], i) => (
            <div key={i} style={{position: 'absolute', left: x, top: y, width: 6, height: 6, borderRadius: 3, background: '#fff', opacity: 0.4 + 0.4 * Math.sin(f / 9 + i * 2)}} />
          ))}
        </div>
        {/* shelf */}
        <div style={{position: 'absolute', right: 150, top: 260, width: 420, height: 16, borderRadius: 4, background: '#2a2350'}} />
        {[0, 1, 2, 3, 4].map((i) => (
          <div key={i} style={{position: 'absolute', right: 180 + i * 46, top: 260 - 90 - (i % 2) * 22, width: 34, height: 90 + (i % 2) * 22, borderRadius: 4, background: ['#3b3470', '#51407f', '#2f4a7a', '#6a4a86', '#3a5d8a'][i]}} />
        ))}
        {/* lamp light */}
        <div style={{position: 'absolute', right: -200, top: 200, width: 1100, height: 1100, borderRadius: 550, background: 'radial-gradient(circle, rgba(255,176,98,.42) 0%, rgba(255,176,98,.12) 38%, rgba(255,176,98,0) 68%)'}} />
        <svg style={{position: 'absolute', right: 150, top: 470}} width="300" height="430" viewBox="0 0 300 430">
          <path d="M150 150 L150 400" stroke="#0e0c20" strokeWidth="12" /><ellipse cx="150" cy="408" rx="80" ry="16" fill="#0e0c20" />
          <path d="M70 160 L110 30 L190 30 L230 160Z" fill="#ffc98a" /><path d="M70 160 L110 30 L190 30 L230 160Z" fill="url(#lg)" />
          <defs><linearGradient id="lg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#ff9d4a" stopOpacity="0.5" /><stop offset="1" stopColor="#fff2c9" stopOpacity="0.6" /></linearGradient></defs>
        </svg>
        {/* character */}
        <div style={{position: 'absolute', left: (W - 900) / 2, top: 150}}>
          <Kid f={f} prop={prop} look={look} />
        </div>
        {/* desk */}
        <div style={{position: 'absolute', left: -100, top: 965, width: W + 200, height: 300, background: 'linear-gradient(180deg,#3a2a3e,#1c1426)', boxShadow: '0 -8px 30px rgba(0,0,0,.5)'}} />
          </>
        )}
        {/* glowing connector lines between linked icons (reference style) */}
        <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
          <defs>
            <radialGradient id="behindHole">
              <stop offset="0" stopColor="#000" />
              <stop offset="0.78" stopColor="#000" />
              <stop offset="1" stopColor="#fff" />
            </radialGradient>
            {icons.map((ic, i) =>
              ic.behind ? (
                <mask key={i} id={`behind${i}`} maskUnits="userSpaceOnUse" x={0} y={0} width={W} height={H}>
                  <rect x={0} y={0} width={W} height={H} fill="#fff" />
                  <ellipse cx={ic.behind.x} cy={ic.behind.y} rx={ic.behind.rx} ry={ic.behind.ry} fill="url(#behindHole)" />
                </mask>
              ) : null,
            )}
          </defs>
          {icons.flatMap((ic, i) =>
            (ic.link ?? []).map((j) => {
              const o = icons[j];
              const t = f - (ic.linkAt ?? Math.max(ic.at, o.at) + 6);
              if (t < 0 || ic.x === undefined || o.x === undefined) return null;
              const x1 = ic.x, y1 = ic.y ?? 0, x2 = o.x, y2 = o.y ?? 0;
              const len = Math.hypot(x2 - x1, y2 - y1);
              const dur = ic.fly ? FLY_FRAMES : 16;
              const d = a(t, 0, dur, len, 0, ic.fly ? E.inOut : E.quint);
              const pr = 1 - d / len;
              const ho = ic.fly ? (t <= dur ? 1 : a(t, dur, 8, 1, 0, E.lin)) : 0;
              return (
                <g key={`${i}-${j}`} mask={ic.behind ? `url(#behind${i})` : undefined}>
                  <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#ffb46a" strokeWidth={14} strokeLinecap="round" opacity={0.25} strokeDasharray={len} strokeDashoffset={d} style={{filter: 'blur(8px)'}} />
                  <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#ffe2c2" strokeWidth={5} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={d} />
                  {ho > 0 && (
                    <>
                      <circle cx={x1 + (x2 - x1) * pr} cy={y1 + (y2 - y1) * pr} r={26} fill="#ffb46a" opacity={0.55 * ho} style={{filter: 'blur(10px)'}} />
                      <circle cx={x1 + (x2 - x1) * pr} cy={y1 + (y2 - y1) * pr} r={9} fill="#fff6e8" opacity={ho} />
                    </>
                  )}
                </g>
              );
            }),
          )}
        </svg>
        {/* icons */}
        {icons.map((ic, i) => {
          const t = f - ic.at;
          if (t < 0) return null;
          const en = ic.enter ?? 'pop';
          const size = ic.size ?? 210;
          const s = en === 'pop' || en === 'spin' ? a(t, 0, 16, 0, 1, E.back) : a(t, 0, 8, 0.6, 1);
          const fl = Math.sin((f + i * 30) / 16) * 12;
          const row = icons.slice(0, i).filter((o) => o.side === ic.side).length;
          const tx = ic.x ?? W / 2 + ic.side * (bg ? 640 : 560);
          const ty = ic.y ?? 355 + (ic.side > 0 ? 110 : 0) + row * 270;
          const x = tx - size / 2 + (en === 'slide' ? a(t, 0, 20, ic.side * 700, 0, E.quint) : en === 'pop' ? a(t, 0, 16, -ic.side * 200, 0) : 0);
          const y = ty - size / 2 + fl + (en === 'drop' ? a(t, 0, 22, -700, 0, E.back) : en === 'pop' ? a(t, 0, 16, 200, 0) : 0);
          const spin = en === 'spin' ? a(t, 0, 22, -220, 0) : 0;
          const o = a(t, 0, 5, 0, 1, E.lin);
          const swaps = ic.swaps ?? (ic.swapTo && ic.swapAt !== undefined ? [{at: ic.swapAt, to: ic.swapTo}] : []);
          let kind = ic.kind;
          let sw = 1;
          swaps.forEach((q) => {
            if (f >= q.at) kind = q.to;
            sw = Math.min(sw, 1 - 0.35 * Math.max(0, 1 - Math.abs(f - q.at) / 5));
          });
          let shx = 0;
          let shr = 0;
          if (ic.shake) {
            const land = t - 14;
            const c = (land - 16) % 46;
            const env = land < 0 ? 0 : land < 16 ? 1 - land / 16 : c < 12 ? 0.7 * Math.sin((c / 12) * Math.PI) : 0;
            shx = Math.sin(f * 2.4 + i * 1.7) * 4 * env;
            shr = Math.sin(f * 1.9 + i) * 3.5 * env;
          }
          const prog = ic.fill ? a(f, ic.fill[0], ic.fill[1] - ic.fill[0], 0, ic.fill[2], E.inOut) : 0;
          let bump = 1;
          icons.forEach((src) => {
            if (src.fly && (src.link ?? []).includes(i)) {
              const land = (src.linkAt ?? Math.max(src.at, ic.at) + 6) + FLY_FRAMES;
              bump = Math.max(bump, 1 + 0.14 * Math.max(0, 1 - Math.abs(f - land - 3) / 7));
            }
          });
          return (
            <div key={i} style={{position: 'absolute', left: x + shx, top: y, opacity: o, transform: `scale(${s * sw * bump}) rotate(${ic.side * -6 + fl * 0.3 + spin + shr}deg)`}}>
              <Tile kind={kind} size={size} prog={prog} f={f} />
            </div>
          );
        })}
        {pulse && <AbsoluteFill style={{background: pulse, mixBlendMode: 'screen', opacity: 0.18 + 0.14 * Math.sin(f / 5)}} />}
        {/* vignette */}
        <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 45%, rgba(4,3,12,.6) 100%)'}} />
      </AbsoluteFill>
      <AbsoluteFill style={{background: '#0b0a1a', opacity: a(f, 0, 8, 1, 0, E.lin)}} />
    </AbsoluteFill>
  );
};
