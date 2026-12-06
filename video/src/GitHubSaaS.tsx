import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring, useCurrentFrame} from 'remotion';

// SaaS-motion walkthrough: creating a GitHub repository. 1920x1080, 30 fps, UI rebuilt in code.
const W = 1920;
const H = 1080;
const WW = 1180;
const WH = 780;
const WX = 370;
const WY = 200;
const G = '#1f883d';
const BLUE = '#3b5bfd';
const INK = '#1f2328';
const DIM = '#656d76';
const LINE = 'rgba(31,35,40,.1)';
const SANS = 'Inter, system-ui, -apple-system, "Segoe UI", sans-serif';
const MONO = 'JetBrains Mono, monospace';
const REPO = 'my-gta-game';
const USER = 'your-name';

const T = [0, 78, 196, 400, 470, 590];
export const GHS_FRAMES = 690;

const cl = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const io = Easing.bezier(0.65, 0, 0.35, 1);
const out = Easing.bezier(0.16, 1, 0.3, 1);

const STEPS = [
  {k: 'STEP 1', t: 'Open GitHub.', s: 'Search github.com and sign in.'},
  {k: 'STEP 2', t: 'Click New.', s: 'The green button on your dashboard.'},
  {k: 'STEP 3', t: 'Name your repo.', s: 'Short name. Public. Add a README.'},
  {k: 'STEP 4', t: 'Create it.', s: 'One click on the green button.'},
  {k: 'STEP 5', t: 'Your repo is live.', s: 'Now you can push your game files.'},
];

// cursor path in window coordinates: [frame, x, y]
const PATH: [number, number, number][] = [
  [0, 980, 640], [14, 590, 318], [52, 590, 318], [62, 868, 318], [78, 868, 318],
  [118, 700, 420], [156, 267, 111], [196, 267, 111],
  [222, 459, 229], [272, 459, 229], [300, 320, 347], [322, 320, 347], [346, 1076, 453], [372, 1076, 453],
  [426, 172, 550], [470, 172, 550], [520, 760, 300], [590, 900, 520], [690, 900, 520],
];
const CLICKS = [16, 64, 160, 224, 302, 348, 430];

const cursorAt = (f: number) => {
  for (let i = 0; i < PATH.length - 1; i++) {
    const [a, ax, ay] = PATH[i];
    const [b, bx, by] = PATH[i + 1];
    if (f <= b) {
      const p = interpolate(f, [a, b], [0, 1], {...cl, easing: io});
      return {x: ax + (bx - ax) * p, y: ay + (by - ay) * p};
    }
  }
  const l = PATH[PATH.length - 1];
  return {x: l[1], y: l[2]};
};

const press = (f: number, at: number) => {
  const d = f - at;
  if (d < 0 || d > 9) return 1;
  return 1 - 0.06 * Math.sin((d / 9) * Math.PI);
};

const Skel: React.FC<{w: number | string; h?: number; o?: number; mt?: number}> = ({w, h = 12, o = 0.12, mt = 0}) => (
  <div style={{width: w, height: h, borderRadius: h, background: `rgba(31,35,40,${o})`, marginTop: mt}} />
);

const Pop: React.FC<{at: number; children: React.ReactNode; style?: React.CSSProperties}> = ({at, children, style}) => {
  const f = useCurrentFrame();
  const s = spring({frame: f - at, fps: 30, config: {damping: 14, stiffness: 170}});
  return <div style={{...style, opacity: interpolate(f - at, [0, 6], [0, 1], cl), transform: `translateY(${(1 - s) * 18}px) scale(${0.94 + s * 0.06})`}}>{children}</div>;
};

const Octo: React.FC<{s?: number}> = ({s = 30}) => (
  <svg width={s} height={s} viewBox="0 0 16 16"><path fill="#1f2328" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0016 8c0-4.42-3.58-8-8-8z" /></svg>
);

const Nav: React.FC<{title: string}> = ({title}) => (
  <div style={{height: 64, display: 'flex', alignItems: 'center', gap: 16, padding: '0 28px', borderBottom: `1px solid ${LINE}`}}>
    <Octo />
    <div style={{color: INK, fontSize: 20, fontWeight: 600}}>{title}</div>
    <div style={{flex: 1}} />
    <div style={{width: 260, height: 34, borderRadius: 8, border: `1px solid ${LINE}`, display: 'flex', alignItems: 'center', padding: '0 12px', color: DIM, fontSize: 15}}>Type / to search</div>
    <div style={{width: 34, height: 34, borderRadius: 34, background: 'linear-gradient(135deg,#8957e5,#2ea043)'}} />
  </div>
);

// ---------- screens ----------
const Search: React.FC<{f: number}> = ({f}) => {
  const txt = 'github.com';
  const n = Math.max(0, Math.min(txt.length, Math.floor((f - 20) / 3)));
  const caret = f > 16 && Math.floor(f / 8) % 2 === 0;
  return (
    <div style={{position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
      <div style={{marginTop: 190, color: INK, fontSize: 44, fontWeight: 700, letterSpacing: '-0.03em'}}>Search</div>
      <div style={{marginTop: 34, width: 640, height: 68, borderRadius: 68, background: 'rgba(31,35,40,.06)', border: `1px solid ${f > 16 ? 'rgba(31,136,61,.6)' : 'rgba(31,35,40,.14)'}`, boxShadow: f > 16 ? '0 0 40px rgba(31,136,61,.2)' : 'none', display: 'flex', alignItems: 'center', padding: '0 12px 0 28px'}}>
        <div style={{flex: 1, color: INK, fontSize: 26, fontFamily: MONO, fontWeight: 500}}>
          {txt.slice(0, n)}
          <span style={{opacity: caret ? 1 : 0, color: G}}>|</span>
        </div>
        <div style={{width: 48, height: 48, borderRadius: 48, background: G, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${press(f, 64)})`}}>
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12h14M13 6l6 6-6 6" /></svg>
        </div>
      </div>
      <Pop at={52} style={{marginTop: 26, width: 640, display: 'flex', alignItems: 'center', gap: 16, padding: '16px 22px', borderRadius: 16, background: 'rgba(31,35,40,.05)', border: `1px solid ${LINE}`, boxSizing: 'border-box'}}>
        <Octo s={34} />
        <div>
          <div style={{color: INK, fontSize: 20, fontWeight: 600}}>GitHub</div>
          <div style={{color: DIM, fontSize: 15, fontFamily: MONO}}>https://github.com</div>
        </div>
      </Pop>
    </div>
  );
};

const Dashboard: React.FC<{f: number}> = ({f}) => (
  <div style={{position: 'absolute', inset: 0}}>
    <Nav title="Dashboard" />
    <div style={{display: 'flex', height: WH - 52 - 64}}>
      <div style={{width: 340, borderRight: `1px solid ${LINE}`, padding: 28, boxSizing: 'border-box'}}>
        <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
          <div style={{color: INK, fontSize: 17, fontWeight: 600}}>Top repositories</div>
          <div style={{background: G, color: '#fff', fontSize: 16, fontWeight: 600, padding: '8px 16px', borderRadius: 8, display: 'flex', gap: 8, alignItems: 'center', transform: `scale(${press(f, 160)})`, boxShadow: f > 130 ? `0 0 ${interpolate(f, [130, 160], [0, 34], cl)}px rgba(31,136,61,.55)` : 'none'}}>
            <span style={{fontSize: 18, lineHeight: 1}}>+</span> New
          </div>
        </div>
        <div style={{marginTop: 22, height: 36, borderRadius: 8, border: `1px solid ${LINE}`}} />
        {[0, 1, 2, 3].map((i) => (
          <Pop key={i} at={84 + i * 4} style={{display: 'flex', alignItems: 'center', gap: 12, marginTop: 22}}>
            <div style={{width: 22, height: 22, borderRadius: 22, background: 'rgba(31,35,40,.14)'}} />
            <Skel w={150 + ((i * 37) % 70)} />
          </Pop>
        ))}
      </div>
      <div style={{flex: 1, padding: 32}}>
        <div style={{color: INK, fontSize: 26, fontWeight: 700}}>Home</div>
        {[0, 1, 2].map((i) => (
          <Pop key={i} at={88 + i * 5} style={{marginTop: 20, padding: 22, borderRadius: 16, background: 'rgba(31,35,40,.04)', border: `1px solid ${LINE}`}}>
            <div style={{display: 'flex', gap: 12, alignItems: 'center'}}>
              <div style={{width: 30, height: 30, borderRadius: 30, background: 'rgba(31,35,40,.14)'}} />
              <Skel w={220} />
            </div>
            <Skel w="92%" mt={18} o={0.08} />
            <Skel w="64%" mt={10} o={0.08} />
          </Pop>
        ))}
      </div>
    </div>
  </div>
);

const Radio: React.FC<{on: boolean}> = ({on}) => (
  <div style={{width: 20, height: 20, borderRadius: 20, border: `2px solid ${on ? '#0969da' : DIM}`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0}}>
    {on && <div style={{width: 10, height: 10, borderRadius: 10, background: '#0969da'}} />}
  </div>
);

const Form: React.FC<{f: number}> = ({f}) => {
  const n = Math.max(0, Math.min(REPO.length, Math.floor((f - 232) / 3)));
  const focus = f >= 224 && f < 296;
  const caret = focus && Math.floor(f / 8) % 2 === 0;
  const pub = f >= 302;
  const readme = f >= 348;
  const tog = interpolate(f, [348, 356], [0, 1], cl);
  const creating = f >= 430;
  const prog = interpolate(f, [432, 468], [0, 1], {...cl, easing: out});
  return (
    <div style={{position: 'absolute', inset: 0}}>
      <Nav title="New repository" />
      <div style={{padding: '26px 60px'}}>
        <div style={{color: INK, fontSize: 30, fontWeight: 700, letterSpacing: '-0.02em'}}>Create a new repository</div>
        <div style={{color: DIM, fontSize: 16, marginTop: 6}}>A repository holds all your project files and their history.</div>
        <div style={{display: 'flex', gap: 14, alignItems: 'flex-end', marginTop: 26}}>
          <div>
            <div style={{color: INK, fontSize: 15, fontWeight: 600, marginBottom: 8}}>Owner *</div>
            <div style={{height: 46, padding: '0 16px', borderRadius: 8, border: `1px solid ${LINE}`, background: 'rgba(31,35,40,.05)', display: 'flex', alignItems: 'center', gap: 10, color: INK, fontSize: 17}}>
              <div style={{width: 22, height: 22, borderRadius: 22, background: 'linear-gradient(135deg,#8957e5,#2ea043)'}} />
              {USER}
            </div>
          </div>
          <div style={{color: DIM, fontSize: 28, paddingBottom: 6}}>/</div>
          <div>
            <div style={{color: INK, fontSize: 15, fontWeight: 600, marginBottom: 8}}>Repository name *</div>
            <div style={{width: 400, height: 46, padding: '0 16px', boxSizing: 'border-box', borderRadius: 8, border: `2px solid ${focus ? '#0969da' : LINE}`, boxShadow: focus ? '0 0 0 4px rgba(9,105,218,.18)' : 'none', display: 'flex', alignItems: 'center', color: INK, fontSize: 19, fontFamily: MONO, fontWeight: 500}}>
              {REPO.slice(0, n)}
              <span style={{opacity: caret ? 1 : 0, color: '#0969da'}}>|</span>
            </div>
          </div>
        </div>
        <div style={{height: 26, marginTop: 10}}>
          {f >= 270 && (
            <Pop at={270} style={{color: '#1a7f37', fontSize: 16, fontWeight: 600, display: 'flex', gap: 8, alignItems: 'center'}}>
              <span>✓</span> {REPO} is available.
            </Pop>
          )}
        </div>
        <div style={{display: 'flex', gap: 18, marginTop: 14}}>
          {[
            {t: 'Public', d: 'Anyone can see this repository.', on: pub},
            {t: 'Private', d: 'You choose who can see it.', on: false},
          ].map((o, i) => (
            <div key={o.t} style={{flex: 1, padding: '18px 20px', borderRadius: 14, border: `1px solid ${o.on ? '#0969da' : LINE}`, background: o.on ? 'rgba(9,105,218,.07)' : 'rgba(31,35,40,.03)', display: 'flex', gap: 14, alignItems: 'center', transform: `scale(${i === 0 ? press(f, 302) : 1})`}}>
              <Radio on={o.on} />
              <div>
                <div style={{color: INK, fontSize: 18, fontWeight: 600}}>{o.t}</div>
                <div style={{color: DIM, fontSize: 14, marginTop: 3}}>{o.d}</div>
              </div>
            </div>
          ))}
        </div>
        <div style={{marginTop: 18, padding: '18px 20px', borderRadius: 14, border: `1px solid ${LINE}`, background: 'rgba(31,35,40,.03)', display: 'flex', alignItems: 'center'}}>
          <div style={{flex: 1}}>
            <div style={{color: INK, fontSize: 18, fontWeight: 600}}>Add README</div>
            <div style={{color: DIM, fontSize: 14, marginTop: 3}}>A short page that explains your project.</div>
          </div>
          <div style={{width: 58, height: 32, borderRadius: 32, background: readme ? G : 'rgba(31,35,40,.22)', position: 'relative', transform: `scale(${press(f, 348)})`}}>
            <div style={{position: 'absolute', top: 4, left: 4 + tog * 26, width: 24, height: 24, borderRadius: 24, background: '#fff'}} />
          </div>
        </div>
        <div style={{marginTop: 26, display: 'flex', alignItems: 'center', gap: 20}}>
          <div style={{position: 'relative', overflow: 'hidden', width: 230, height: 52, borderRadius: 10, background: creating ? '#8fd0a0' : G, color: '#fff', fontSize: 18, fontWeight: 600, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${press(f, 430)})`, boxShadow: f > 405 ? `0 0 ${interpolate(f, [405, 430], [0, 40], cl)}px rgba(31,136,61,.55)` : 'none'}}>
            {creating && <div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: `${prog * 100}%`, background: 'linear-gradient(90deg,#1f883d,#2da44e)'}} />}
            <span style={{position: 'relative'}}>{creating ? 'Creating…' : 'Create repository'}</span>
          </div>
          {creating && <div style={{color: DIM, fontSize: 18, fontFamily: MONO, fontVariantNumeric: 'tabular-nums'}}>{Math.round(prog * 100)}%</div>}
        </div>
      </div>
    </div>
  );
};

const RepoPage: React.FC<{f: number}> = ({f}) => (
  <div style={{position: 'absolute', inset: 0}}>
    <Nav title={`${USER} / ${REPO}`} />
    <div style={{padding: '24px 44px'}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
        <div style={{color: '#0969da', fontSize: 28, fontWeight: 700, fontFamily: MONO}}>{REPO}</div>
        <div style={{color: DIM, fontSize: 14, border: `1px solid ${LINE}`, borderRadius: 20, padding: '3px 12px'}}>Public</div>
      </div>
      <div style={{display: 'flex', gap: 30, marginTop: 20, borderBottom: `1px solid ${LINE}`}}>
        {['Code', 'Issues', 'Pull requests', 'Actions', 'Settings'].map((t, i) => (
          <div key={t} style={{color: i === 0 ? INK : DIM, fontSize: 17, fontWeight: i === 0 ? 600 : 400, paddingBottom: 12, borderBottom: i === 0 ? '3px solid #f78166' : '3px solid transparent'}}>{t}</div>
        ))}
      </div>
      <div style={{display: 'flex', gap: 28, marginTop: 24}}>
        <div style={{flex: 1}}>
          <Pop at={482} style={{display: 'inline-flex', alignItems: 'center', gap: 8, padding: '8px 16px', borderRadius: 8, border: `1px solid ${LINE}`, background: 'rgba(31,35,40,.05)', color: INK, fontSize: 16, fontFamily: MONO}}>
            <span style={{color: DIM}}>⑂</span> main
          </Pop>
          <Pop at={490} style={{marginTop: 16, borderRadius: 14, border: `1px solid ${LINE}`, overflow: 'hidden'}}>
            <div style={{padding: '14px 20px', background: 'rgba(31,35,40,.05)', display: 'flex', gap: 12, alignItems: 'center', color: INK, fontSize: 16}}>
              <div style={{width: 24, height: 24, borderRadius: 24, background: 'linear-gradient(135deg,#8957e5,#2ea043)'}} />
              <b>{USER}</b> <span style={{color: DIM}}>Initial commit</span>
              <div style={{flex: 1}} />
              <span style={{color: DIM, fontFamily: MONO}}>1 commit</span>
            </div>
            <div style={{padding: '14px 20px', borderTop: `1px solid ${LINE}`, display: 'flex', gap: 12, color: INK, fontSize: 16, fontFamily: MONO}}>
              <span style={{color: DIM}}>▤</span> README.md <div style={{flex: 1}} /> <span style={{color: DIM}}>now</span>
            </div>
          </Pop>
          <Pop at={500} style={{marginTop: 18, borderRadius: 14, border: `1px solid ${LINE}`, padding: 24}}>
            <div style={{color: DIM, fontSize: 15, fontFamily: MONO}}>README.md</div>
            <div style={{color: INK, fontSize: 30, fontWeight: 700, marginTop: 12, fontFamily: MONO}}>{REPO}</div>
            <Skel w="60%" mt={18} o={0.08} />
          </Pop>
        </div>
        <Pop at={496} style={{width: 280}}>
          <div style={{color: INK, fontSize: 17, fontWeight: 600}}>About</div>
          <Skel w="90%" mt={16} o={0.08} />
          <Skel w="60%" mt={10} o={0.08} />
          <div style={{marginTop: 22, color: DIM, fontSize: 15, lineHeight: 2}}>☆ 0 stars<br />⑂ 0 forks</div>
        </Pop>
      </div>
    </div>
    <Pop at={506} style={{position: 'absolute', right: 34, bottom: 30, padding: '14px 22px', borderRadius: 12, background: 'rgba(31,136,61,.1)', border: '1px solid rgba(46,160,67,.6)', color: '#1a7f37', fontSize: 17, fontWeight: 600}}>
      ✓ Repository created
    </Pop>
  </div>
);

const SCREENS = [Search, Dashboard, Form, Form, RepoPage];
// camera focus per step (window coords) and zoom
const CAM: {x: number; y: number; z: number}[] = [
  {x: 590, y: 300, z: 1.1}, {x: 110, y: 40, z: 1.2}, {x: 400, y: 300, z: 1.08}, {x: 150, y: 550, z: 1.16}, {x: 590, y: 390, z: 1.03},
];

export const GitHubSaaS: React.FC = () => {
  const f = useCurrentFrame();
  const idx = T.reduce((a, t, i) => (f >= t && i < 5 ? i : a), 0);
  const done = f >= T[5];
  const dp = interpolate(f, [T[5], T[5] + 16], [0, 1], {...cl, easing: io});
  const cur = cursorAt(f);
  const clickScale = Math.min(...CLICKS.map((c) => press(f, c)));

  // camera: ease from full view to the step focus, back out at each transition
  const start = T[idx];
  const end = idx < 4 ? T[idx + 1] : T[5];
  const zp = interpolate(f, [start + 10, start + (end - start) * 0.6], [0, 1], {...cl, easing: io});
  const c = CAM[idx];
  const z = 1 + (c.z - 1) * zp;
  return (
    <AbsoluteFill style={{background: '#F4F5F9', fontFamily: SANS, overflow: 'hidden'}}>
      {/* pastel washes */}
      <div style={{position: 'absolute', left: 1100 + Math.sin(f / 90) * 40, top: -260, width: 1000, height: 760, borderRadius: 1000, background: '#bdeee4', opacity: 0.75, filter: 'blur(160px)'}} />
      <div style={{position: 'absolute', left: -260, top: 520 + Math.cos(f / 110) * 30, width: 900, height: 760, borderRadius: 900, background: '#cdd2ff', opacity: 0.8, filter: 'blur(170px)'}} />
      <div style={{position: 'absolute', left: -200, top: -300, width: 700, height: 600, borderRadius: 700, background: '#e3dcff', opacity: 0.7, filter: 'blur(150px)'}} />
      {/* floating glossy shapes */}
      {[[150, 250, 150, 0], [1690, 800, 190, 2], [1730, 150, 90, 4]].map(([x, y, d, ph], i) => (
        <div key={i} style={{position: 'absolute', left: x + Math.sin(f / 70 + ph) * 16, top: y + Math.cos(f / 55 + ph) * 22, width: d, height: d, borderRadius: d, background: 'radial-gradient(circle at 32% 28%, #ffffff 0%, #e4e6ff 38%, #b9bdf2 78%, #a3a8ea 100%)', boxShadow: '0 30px 50px rgba(90,100,190,.25), inset -10px -14px 30px rgba(120,125,220,.35)'}} />
      ))}
      {[[1560, 330, 170, 34, 1], [120, 760, 210, 40, 3]].map(([x, y, d, w, ph], i) => (
        <div key={i} style={{position: 'absolute', left: x + Math.cos(f / 80 + ph) * 18, top: y + Math.sin(f / 60 + ph) * 20, width: d, height: d * 0.62, borderRadius: '50%', border: `${w}px solid #7fd6c8`, boxSizing: 'border-box', transform: `rotate(${-28 + Math.sin(f / 90 + ph) * 14}deg)`, boxShadow: 'inset 6px 8px 14px rgba(255,255,255,.75), inset -6px -8px 14px rgba(40,140,130,.35), 0 26px 40px rgba(60,150,150,.25)'}} />
      ))}

      {/* headline, top centre */}
      <div style={{position: 'absolute', left: 0, right: 0, top: 52, height: 130, opacity: 1 - dp}}>
        {STEPS.map((s, i) => {
          const a = interpolate(f, [T[i], T[i] + 16], [0, 1], {...cl, easing: out});
          const b = i < 4 ? interpolate(f, [T[i + 1] - 8, T[i + 1]], [0, 1], cl) : 0;
          if (a <= 0 || b >= 1) return null;
          const [w0, ...rest] = s.t.split(' ');
          return (
            <div key={i} style={{position: 'absolute', inset: 0, textAlign: 'center', opacity: a * (1 - b), transform: `translateY(${(1 - a) * 20 - b * 14}px)`, filter: `blur(${(1 - a) * 10}px)`}}>
              <div style={{fontSize: 72, fontWeight: 700, letterSpacing: '-0.035em', color: INK, lineHeight: 1}}><span style={{color: BLUE}}>{w0}</span> {rest.join(' ')}</div>
              <div style={{color: DIM, fontSize: 24, marginTop: 16}}>{s.s}</div>
            </div>
          );
        })}
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 1020, display: 'flex', gap: 10, justifyContent: 'center', opacity: 1 - dp}}>
        {STEPS.map((_, i) => (
          <div key={i} style={{width: i === idx ? 46 : 14, height: 6, borderRadius: 6, background: i <= idx ? BLUE : 'rgba(31,35,40,.16)'}} />
        ))}
      </div>

      {/* browser window */}
      <div style={{position: 'absolute', left: WX, top: WY, width: WW, height: WH, perspective: 2200, opacity: 1 - dp * 0.9, filter: `blur(${dp * 14}px)`}}>
        <div style={{width: '100%', height: '100%', borderRadius: 24, background: '#fff', border: '1px solid rgba(31,35,40,.08)', boxShadow: '0 50px 110px rgba(60,70,130,.22), 0 6px 20px rgba(60,70,130,.08)', overflow: 'hidden', transform: `rotateY(${interpolate(f, [0, 40], [-7, -1.5], {...cl, easing: out})}deg) rotateX(${interpolate(f, [0, 40], [4, 1], {...cl, easing: out})}deg) scale(${interpolate(f, [0, 24], [0.9, 1], {...cl, easing: out})})`, opacity: interpolate(f, [0, 10], [0, 1], cl)}}>
          <div style={{height: 52, display: 'flex', alignItems: 'center', gap: 9, padding: '0 20px', background: 'rgba(31,35,40,.04)', borderBottom: `1px solid ${LINE}`}}>
            {['#ff5f57', '#febc2e', '#28c840'].map((k) => <div key={k} style={{width: 13, height: 13, borderRadius: 13, background: k}} />)}
            <div style={{margin: '0 auto', width: 460, height: 30, borderRadius: 30, background: 'rgba(31,35,40,.06)', color: DIM, fontSize: 15, fontFamily: MONO, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
              {idx === 0 ? 'new tab' : idx === 1 ? 'github.com' : idx < 4 ? 'github.com/new' : `github.com/${USER}/${REPO}`}
            </div>
            <div style={{width: 57}} />
          </div>
          <div style={{position: 'relative', height: WH - 52, overflow: 'hidden'}}>
            <div style={{position: 'absolute', inset: 0, transform: `scale(${z})`, transformOrigin: `${c.x}px ${c.y}px`}}>
              {SCREENS.map((S, i) => {
                if (i === 3) return null;
                const s0 = T[i];
                const e0 = i === 2 ? T[4] : i === 4 ? 9999 : T[i + 1];
                if (f < s0 - 1 || f > e0 + 12) return null;
                const a = i === 0 ? 1 : interpolate(f, [s0, s0 + 12], [0, 1], {...cl, easing: out});
                const b = interpolate(f, [e0, e0 + 10], [0, 1], {...cl, easing: io});
                return (
                  <div key={i} style={{position: 'absolute', inset: 0, opacity: a * (1 - b), transform: `scale(${0.95 + a * 0.05 + b * 0.25})`, filter: `blur(${b * 12}px)`}}>
                    <S f={f} />
                  </div>
                );
              })}
              {/* cursor + click ripple */}
              {CLICKS.map((cf) => {
                const d = f - cf;
                if (d < 0 || d > 16) return null;
                const p = cursorAt(cf);
                return <div key={cf} style={{position: 'absolute', left: p.x - 40, top: p.y - 52 - 40 + 52, width: 80, height: 80, borderRadius: 80, border: '3px solid #3b5bfd', transform: `scale(${0.2 + (d / 16) * 1.2})`, opacity: 1 - d / 16}} />;
              })}
              <svg width="34" height="34" viewBox="0 0 24 24" style={{position: 'absolute', left: cur.x - 4, top: cur.y - 2, transform: `scale(${clickScale * clickScale})`, transformOrigin: '4px 2px', filter: 'drop-shadow(0 4px 8px rgba(0,0,0,.25))', opacity: interpolate(f, [4, 12], [0, 1], cl)}}>
                <path d="M4 2l15 9-7 1.6L9 20z" fill="#1f2328" stroke="#fff" strokeWidth="1.6" strokeLinejoin="round" />
              </svg>
            </div>
          </div>
        </div>
      </div>

      {/* done */}
      {done && (
        <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: dp}}>
          <div style={{width: 130, height: 130, borderRadius: 130, background: G, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 30px 70px rgba(31,136,61,.4)', transform: `scale(${spring({frame: f - T[5] - 4, fps: 30, config: {damping: 11, stiffness: 150}})})`}}>
            <svg width="70" height="70" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5" strokeDasharray="22" strokeDashoffset={interpolate(f, [T[5] + 10, T[5] + 24], [22, 0], cl)} /></svg>
          </div>
          <div style={{color: INK, fontSize: 96, fontWeight: 700, letterSpacing: '-0.035em', marginTop: 40, transform: `translateY(${(1 - dp) * 20}px)`}}>Repository <span style={{color: BLUE}}>created.</span></div>
          <div style={{marginTop: 22, padding: '12px 26px', borderRadius: 40, border: `1px solid ${LINE}`, background: '#fff', boxShadow: '0 16px 40px rgba(60,70,130,.16)', color: INK, fontSize: 26, fontFamily: MONO, opacity: interpolate(f, [T[5] + 20, T[5] + 32], [0, 1], cl)}}>github.com/{USER}/{REPO}</div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
