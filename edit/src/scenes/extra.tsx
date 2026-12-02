import {Bell, Bug, Check, Download, FileText, FolderGit2, Gamepad2, Heart, Plus, RefreshCw, Star, User} from 'lucide-react';
import React from 'react';
import {Img, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {clamp, easeInOut, easeOut, pop, ramp} from '../anim';
import {Bar, Num, Panel, Pop, Prop3D, Stage, Tag, Typed} from '../components/Bits';
import {Slot} from '../components/Slot';
import {Big, Kicker, Txt} from '../components/Type';
import {C, SANS, SERIF, W, useT} from '../theme';
import {SceneProps, cue} from './core';

const IW = W - 144;

/** Opening frame: the controller and the two words everybody is waiting for, too big for the frame. */
export const IHook: React.FC<SceneProps> = ({dur, mode}) => {
  const f = useCurrentFrame();
  const p = pop(f, 2, 'slow');
  return (
    <Stage dur={dur} mode={mode} drift={2}>
      <div style={{position: 'relative', width: IW, height: 1040}}>
        <Prop3D name="controller" size={760} style={{position: 'absolute', left: (IW - 760) / 2, top: 0}} bob={14} />
        <div style={{position: 'absolute', left: -40, right: -40, top: 590, textAlign: 'center', fontFamily: SANS, fontSize: 400, fontWeight: 200, letterSpacing: '-0.075em', lineHeight: 1, whiteSpace: 'nowrap', backgroundImage: 'linear-gradient(180deg, #FFFFFF 20%, #D9B3FF 70%, #B44CFF 100%)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', transform: `translateY(${(1 - p) * 60}px) translateX(${-f * 0.5}px)`, opacity: ramp(f, 2, 10), filter: p < 0.98 ? `blur(${(1 - p) * 16}px)` : undefined}}>GTA 6</div>
      </div>
    </Stage>
  );
};

/** Store listing: Install is pressed, the earnings run — or, with `hacked`, the listing gets breached. */
export const IStore: React.FC<SceneProps & {hacked?: boolean}> = ({dur, mode, cues, hacked}) => {
  const f = useCurrentFrame();
  const t = useT();
  const big = mode === 'off';
  const press = cue(cues, 0, 30);
  const earn = cue(cues, 1, press + 30);
  const installed = f >= press + 4;
  const hp = hacked ? pop(f, earn, 'pop') : 0;
  return (
    <Stage dur={dur} mode={mode}>
      <Panel style={{width: IW}} pad={big ? '44px 44px 40px' : '30px 34px 30px'}>
        <div style={{display: 'flex', gap: 28, alignItems: 'center'}}>
          <div style={{width: big ? 170 : 124, height: big ? 170 : 124, borderRadius: big ? 44 : 34, background: `linear-gradient(140deg, ${C.magenta} 0%, ${C.violet} 60%, #3B1178 100%)`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0}}>
            <Gamepad2 size={big ? 92 : 68} color="#fff" strokeWidth={1.5} />
          </div>
          <div style={{flex: 1}}>
            <Txt size={big ? 54 : 44} weight={400}>
              Mera Open-World Game
            </Txt>
            <Txt size={big ? 30 : 26} style={{opacity: 0.56, marginTop: 4}}>
              Action · Mobile + PC
            </Txt>
            <div style={{display: 'flex', gap: 5, marginTop: 10}}>
              {[0, 1, 2, 3, 4].map((i) => (
                <Star key={i} size={big ? 26 : 22} color={t.dark ? C.lilac : C.purple} fill={t.dark ? C.lilac : C.purple} style={{opacity: ramp(f, 8 + i * 3, 12 + i * 3)}} />
              ))}
            </div>
          </div>
          <div style={{height: big ? 86 : 70, padding: '0 34px', borderRadius: 43, background: installed ? 'transparent' : `linear-gradient(120deg, ${C.violet}, ${C.orchid})`, border: installed ? `1.5px solid ${t.panelBorder}` : 'none', color: installed ? t.soft : '#fff', display: 'flex', alignItems: 'center', gap: 10, fontSize: big ? 34 : 28, fontWeight: 500, transform: `scale(${interpolate(f, [press - 3, press, press + 6], [1, 0.93, 1], clamp)})`}}>
            {installed ? <Check size={30} strokeWidth={2.4} /> : <Download size={28} strokeWidth={2.2} />}
            {installed ? 'Installed' : 'Install'}
          </div>
        </div>
        <div style={{height: 1, background: t.hair, margin: big ? '34px 0 26px' : '22px 0 16px'}} />
        {hacked ? (
          <div style={{display: 'flex', alignItems: 'baseline', gap: 26, opacity: Math.min(1, hp * 1.5), transform: `translateY(${(1 - hp) * 16}px)`}}>
            <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: big ? 150 : 110, lineHeight: 1, color: t.accent}}>Hacked.</div>
            <Txt size={big ? 34 : 28} style={{opacity: 0.62}}>
              Security: thi hi nahi
            </Txt>
          </div>
        ) : (
          <div style={{display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', opacity: ramp(f, earn - 4, earn + 6)}}>
            <Kicker>Earnings</Kicker>
            <div style={{fontFamily: SANS, fontSize: big ? 170 : 120, fontWeight: 200, letterSpacing: '-0.06em', lineHeight: 1, color: t.text}}>
              ₹<Num to={48500} at={earn} len={50} fmt={(n) => n.toLocaleString('en-IN')} />
            </div>
          </div>
        )}
      </Panel>
    </Stage>
  );
};

/** "Copy level": slides from full copy down to zero, then nudges up to "thoda sa". */
export const ICopy: React.FC<SceneProps> = ({dur, mode, cues}) => {
  const f = useCurrentFrame();
  const t = useT();
  const nudge = cue(cues, 0, 80);
  const v = f < nudge ? interpolate(f, [10, 46], [1, 0], {...clamp, easing: easeInOut}) : interpolate(f, [nudge, nudge + 16], [0, 0.2], {...clamp, easing: easeOut});
  return (
    <Stage dur={dur} mode={mode} align="left">
      <Kicker style={{marginBottom: 6}}>Copy level</Kicker>
      <div style={{display: 'flex', alignItems: 'baseline', gap: 30, width: '100%'}}>
        <div style={{fontFamily: SANS, fontSize: 280, fontWeight: 200, letterSpacing: '-0.07em', lineHeight: 0.95, color: t.text, fontVariantNumeric: 'tabular-nums'}}>{Math.round(v * 100)}%</div>
        <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 110, color: t.accent, lineHeight: 1}}>{f < nudge ? 'copy' : 'thoda sa'}</div>
      </div>
      <div style={{position: 'relative', width: '100%', height: 4, background: t.hair, marginTop: 34}}>
        <div style={{width: `${v * 100}%`, height: '100%', background: `linear-gradient(90deg, ${C.violet}, ${C.magenta})`}} />
        <div style={{position: 'absolute', top: -17, left: `calc(${v * 100}% - 19px)`, width: 38, height: 38, borderRadius: 19, background: '#fff', boxShadow: '0 0 34px 6px rgba(190,90,255,0.75)'}} />
      </div>
    </Stage>
  );
};

/** An empty plan with a blinking caret: "kahan se shuru karun?" */
export const INote: React.FC<SceneProps> = ({dur, mode, cues}) => {
  const f = useCurrentFrame();
  const t = useT();
  const at = cue(cues, 0, 24);
  return (
    <Stage dur={dur} mode={mode} align="left">
      <div style={{display: 'flex', alignItems: 'center', gap: 14, marginBottom: 26}}>
        <FileText size={30} color={t.soft} strokeWidth={1.8} />
        <Kicker>game-plan · 0 lines</Kicker>
      </div>
      <div style={{fontFamily: SANS, fontSize: 118, fontWeight: 300, letterSpacing: '-0.045em', lineHeight: 1.0, color: t.text, minHeight: 240}}>
        <Typed text="Kahan se" at={at} speed={0.8} caret={f < at + 14} />
        <br />
        <span style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 134, letterSpacing: '-0.015em'}}>
          <Typed text="shuru karun?" at={at + 12} speed={0.8} caret={f >= at + 14} />
        </span>
      </div>
      {[70, 52].map((w, i) => (
        <div key={i} style={{height: 2, width: `${w}%`, marginTop: 30, background: t.hair, opacity: 0.5 + 0.5 * Math.sin(f / 14 + i)}} />
      ))}
    </Stage>
  );
};

/** Draft stack: v1 and v2 are rebuilt, v3 is the keeper. */
export const IVersions: React.FC<SceneProps & {name: string}> = ({dur, mode, cues, name}) => {
  const f = useCurrentFrame();
  const t = useT();
  const rebuild = cue(cues, 0, 40);
  const final = cue(cues, 1, rebuild + 50);
  const cards = [
    {v: 'v1', at: 6, ok: false, markAt: rebuild},
    {v: 'v2', at: rebuild + 6, ok: false, markAt: rebuild + 26},
    {v: 'v3', at: final - 8, ok: true, markAt: final},
  ];
  return (
    <Stage dur={dur} mode={mode}>
      <div style={{position: 'relative', width: IW, height: 430}}>
        {cards.map((c, i) => {
          const p = pop(f, c.at);
          const later = cards.filter((x, k) => k > i && f >= x.at).length;
          return (
            <Panel key={c.v} style={{position: 'absolute', left: i * 70, top: i * 62, width: IW - 140, transform: `translateY(${(1 - p) * 50}px) scale(${1 - later * 0.02})`, opacity: Math.min(1, p * 1.5) * (later ? 0.6 : 1)}} pad="26px 34px 30px">
              <div style={{display: 'flex', alignItems: 'baseline', gap: 16}}>
                <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 70, color: t.text, lineHeight: 1}}>{name}</div>
                <Txt size={40} weight={300} style={{opacity: 0.6}}>
                  {c.v}
                </Txt>
                <div style={{marginLeft: 'auto'}}>
                  {f >= c.markAt ? (
                    <Pop at={c.markAt} from="scale" cfg="pop">
                      <Tag solid={c.ok} size={24}>
                        {c.ok ? <Check size={24} strokeWidth={2.6} /> : <RefreshCw size={22} strokeWidth={2.2} />} {c.ok ? 'Final' : 'Rebuild'}
                      </Tag>
                    </Pop>
                  ) : null}
                </div>
              </div>
              {[92, 78, 60].map((w, k) => (
                <div key={k} style={{height: 10, borderRadius: 5, width: `${w}%`, marginTop: 20, background: t.dark ? 'rgba(255,255,255,0.14)' : 'rgba(27,11,51,0.1)'}} />
              ))}
            </Panel>
          );
        })}
      </div>
    </Stage>
  );
};

/** Repository: the helper file goes in first, before anything else. */
export const IRepo: React.FC<SceneProps & {file: string}> = ({dur, mode, cues, file}) => {
  const f = useCurrentFrame();
  const t = useT();
  const add = cue(cues, 0, 40);
  const p = pop(f, add, 'pop');
  const rows = ['src', 'assets', 'README.md'];
  return (
    <Stage dur={dur} mode={mode}>
      <Panel style={{width: IW}} pad="30px 36px 22px">
        <div style={{display: 'flex', alignItems: 'center', gap: 18, marginBottom: 16}}>
          <FolderGit2 size={46} color={t.dark ? C.lilac : C.purple} strokeWidth={1.6} />
          <Txt size={48} weight={400}>
            my-game
          </Txt>
          <Tag style={{marginLeft: 'auto'}} size={22}>
            Naya repository
          </Tag>
        </div>
        <div style={{height: f >= add ? 86 * Math.min(1, p) : 0, overflow: 'hidden'}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 16, padding: '16px 24px', borderRadius: 18, background: `linear-gradient(120deg, ${C.violet}, ${C.orchid})`, color: '#fff'}}>
            <Plus size={30} strokeWidth={2.4} />
            <div style={{fontSize: 38, fontWeight: 500, letterSpacing: '-0.02em'}}>{file}</div>
            <div style={{marginLeft: 'auto', fontFamily: SERIF, fontStyle: 'italic', fontSize: 38}}>sabse pehle</div>
          </div>
        </div>
        {rows.map((r, i) => (
          <div key={r} style={{display: 'flex', alignItems: 'center', gap: 16, padding: '15px 24px', borderTop: `1px solid ${t.hair}`, opacity: ramp(f, 6 + i * 4, 12 + i * 4)}}>
            <FileText size={28} color={t.soft} strokeWidth={1.8} />
            <Txt size={34} weight={300}>
              {r}
            </Txt>
          </div>
        ))}
      </Panel>
    </Stage>
  );
};

/** Less code written → more credits left. */
export const ICredits: React.FC<SceneProps> = ({dur, mode, cues}) => {
  const f = useCurrentFrame();
  const t = useT();
  const save = cue(cues, 0, 70);
  const code = interpolate(f, [12, 60], [1, 0.42], {...clamp, easing: easeInOut});
  return (
    <Stage dur={dur} mode={mode} align="left">
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', width: '100%', marginBottom: 14}}>
        <Txt size={44} weight={300}>
          Code jo AI likhta hai
        </Txt>
        <div style={{fontFamily: SANS, fontSize: 96, fontWeight: 200, letterSpacing: '-0.05em', color: t.text, fontVariantNumeric: 'tabular-nums', lineHeight: 1}}>{Math.round(code * 100)}%</div>
      </div>
      <Bar value={code} height={6} color={t.dark ? 'rgba(255,255,255,0.6)' : 'rgba(27,11,51,0.42)'} style={{width: '100%'}} />
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', width: '100%', marginTop: 44, opacity: ramp(f, save - 4, save + 6)}}>
        <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 104, color: t.accent, lineHeight: 1}}>Credits bachenge</div>
        <div style={{fontFamily: SANS, fontSize: 150, fontWeight: 200, letterSpacing: '-0.06em', color: t.text, lineHeight: 1}}>
          +<Num to={58} at={save} len={40} />%
        </div>
      </div>
    </Stage>
  );
};

/** Ten chapters. `all`: dumped at once, and bugs take over. `one`: fed one by one, clean. */
export const IChapters: React.FC<SceneProps & {kind: 'all' | 'one'}> = ({dur, mode, cues, kind}) => {
  const f = useCurrentFrame();
  const t = useT();
  const bugAt = cue(cues, 0, 60);
  const broken = [1, 3, 4, 6, 8, 9];
  const step = Math.max(4, Math.min(8, Math.floor((dur - 30) / 10)));
  return (
    <Stage dur={dur} mode={mode} align="left">
      <Big lines={[kind === 'all' ? 'Sab chapters *ek saath?*' : '*Ek-ek* chapter.']} size={84} at={3} style={{marginBottom: 22}} />
      <div style={{display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 14, width: '100%'}}>
        {Array.from({length: 10}).map((_, i) => {
          const at = kind === 'all' ? 6 : 8 + i * step;
          const p = pop(f, at, kind === 'all' ? 'pop' : 'soft');
          const bad = kind === 'all' && broken.includes(i) && f >= bugAt + i * 1.5;
          const done = kind === 'one' && f >= at + 5;
          return (
            <div key={i} style={{height: 124, borderRadius: 22, background: done ? `linear-gradient(140deg, ${C.orchid}, ${C.violet})` : 'transparent', border: done ? 'none' : `1px solid ${bad ? t.hair : t.panelBorder}`, boxSizing: 'border-box', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', color: done ? '#fff' : bad ? t.faint : t.text, transform: `scale(${0.8 + 0.2 * p}) rotate(${bad ? Math.sin(f * 1.5 + i) * 2 : 0}deg)`, opacity: Math.min(1, p * 1.6)}}>
              {bad ? <Bug size={44} strokeWidth={1.5} /> : done ? <Check size={46} strokeWidth={2.2} /> : <div style={{fontSize: 58, fontWeight: 200, letterSpacing: '-0.04em', lineHeight: 1}}>{i + 1}</div>}
              <div style={{fontSize: 17, fontWeight: 500, letterSpacing: '0.2em', marginTop: 8, opacity: 0.6}}>CH {i + 1}</div>
            </div>
          );
        })}
      </div>
      <div style={{marginTop: 16, height: 56}}>
        {kind === 'all' ? (
          <Pop at={bugAt} from="left">
            <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 54, color: t.accent}}>Bahut saare bugs.</div>
          </Pop>
        ) : (
          <Pop at={8 + 9 * step + 6} from="left">
            <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 54, color: t.accent}}>Saaf build, kam bugs.</div>
          </Pop>
        )}
      </div>
    </Stage>
  );
};

/** Research → new mistake → fix, round and round. */
export const ILoop: React.FC<SceneProps> = ({dur, mode, cues}) => {
  const f = useCurrentFrame();
  const t = useT();
  const nodes = [
    {label: 'Research', at: cue(cues, 0, 20), a: -90},
    {label: 'Nayi galti', at: cue(cues, 1, 60), a: 30},
    {label: 'Sudhaar', at: cue(cues, 2, 90), a: 150},
  ];
  const big = mode === 'off';
  const Rr = big ? 330 : 190;
  const box = big ? 900 : 480;
  const c = box / 2;
  const spin = (f * 2.2) % 360;
  return (
    <Stage dur={dur} mode={mode}>
      <div style={{position: 'relative', width: IW, height: box}}>
        <svg width={IW} height={box} style={{position: 'absolute', inset: 0}}>
          <circle cx={IW / 2} cy={c} r={Rr} fill="none" stroke={t.hair} strokeWidth={1.5} />
          <circle cx={IW / 2} cy={c} r={Rr} fill="none" stroke={C.orchid} strokeWidth={3} strokeLinecap="round" strokeDasharray={`${Rr * 1.2} ${Rr * 2 * Math.PI}`} transform={`rotate(${spin} ${IW / 2} ${c})`} />
        </svg>
        <div style={{position: 'absolute', left: 0, right: 0, top: c - (big ? 80 : 52), textAlign: 'center', fontFamily: SERIF, fontStyle: 'italic', fontSize: big ? 140 : 92, color: t.text, lineHeight: 1}}>baar-baar</div>
        {nodes.map((n) => {
          const p = pop(f, n.at, 'pop');
          const x = IW / 2 + Math.cos((n.a * Math.PI) / 180) * Rr;
          const y = c + Math.sin((n.a * Math.PI) / 180) * Rr;
          return (
            <div key={n.label} style={{position: 'absolute', left: x - 200, top: y - (big ? 44 : 34), width: 400, display: 'flex', justifyContent: 'center', transform: `scale(${0.7 + 0.3 * p})`, opacity: Math.min(1, p * 1.5)}}>
              <div style={{padding: big ? '16px 34px' : '10px 26px', borderRadius: 999, background: t.dark ? '#170A2E' : '#fff', border: `1.5px solid ${C.orchid}`, color: t.body, fontSize: big ? 46 : 36, fontWeight: 300, letterSpacing: '-0.02em', boxShadow: '0 0 40px -6px rgba(180,76,255,0.7)'}}>{n.label}</div>
            </div>
          );
        })}
      </div>
    </Stage>
  );
};

/** Bug notebook: lines are written while he plays, the count climbs. */
export const INotebook: React.FC<SceneProps> = ({dur, mode, cues}) => {
  const f = useCurrentFrame();
  const t = useT();
  const start = cue(cues, 0, 30);
  const lines = ['Walking style ajeeb', 'Body posture bekar', 'Objects cube jaise'];
  const gap = Math.max(14, Math.floor((dur - start - 20) / lines.length));
  const count = lines.filter((_, i) => f >= start + i * gap + 8).length;
  return (
    <Stage dur={dur} mode={mode} align="left">
      <div style={{display: 'flex', alignItems: 'baseline', width: '100%', marginBottom: 10}}>
        <div>
          <Kicker style={{marginBottom: 12}}>Pen + copy</Kicker>
          <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 96, color: t.text, lineHeight: 1}}>Bug list</div>
        </div>
        <div style={{marginLeft: 'auto', fontFamily: SANS, fontSize: 170, fontWeight: 200, letterSpacing: '-0.06em', color: t.accent, lineHeight: 0.9, fontVariantNumeric: 'tabular-nums'}}>{count * 7 + (count ? Math.floor((f - start) / 9) % 4 : 0)}</div>
      </div>
      {lines.map((l, i) => {
        const at = start + i * gap;
        return (
          <div key={l} style={{width: '100%', display: 'flex', alignItems: 'center', gap: 22, padding: '15px 0', borderTop: `1px solid ${t.hair}`, minHeight: 48}}>
            <div style={{fontFamily: SANS, fontSize: 26, fontWeight: 300, color: t.accent, width: 50, opacity: f >= at ? 1 : 0.3}}>0{i + 1}</div>
            <div style={{fontSize: 46, fontWeight: 300, letterSpacing: '-0.03em', color: t.body}}>{f >= at ? <Typed text={l} at={at} speed={1.3} caret={f < at + l.length / 1.3 + 6} /> : null}</div>
          </div>
        );
      })}
    </Stage>
  );
};

const Stick: React.FC<{kind: 'lunge' | 'stiff'; color: string; joint: string}> = ({kind, color, joint}) => {
  const f = useCurrentFrame();
  const k = kind === 'lunge' ? (Math.sin(f / 6.5) + 1) / 2 : 0;
  const slide = kind === 'stiff' ? Math.sin(f / 9) * 26 : 0;
  const lean = kind === 'stiff' ? 13 : 0;
  const hipY = 150 + k * 46;
  const hipX = 150 + slide;
  const rad = (d: number) => (d * Math.PI) / 180;
  const neck = {x: hipX + Math.sin(rad(lean)) * 78, y: hipY - Math.cos(rad(lean)) * 78};
  const head = {x: neck.x + Math.sin(rad(lean)) * 30, y: neck.y - Math.cos(rad(lean)) * 30};
  const footF = {x: hipX + (kind === 'lunge' ? 62 + k * 12 : 20), y: 262};
  const footB = {x: hipX - (kind === 'lunge' ? 62 + k * 22 : 20), y: 262};
  const knee = (foot: {x: number; y: number}, dir: number) => (kind === 'stiff' ? {x: (hipX + foot.x) / 2, y: (hipY + foot.y) / 2} : {x: (hipX + foot.x) / 2 + dir * (18 + k * 26), y: (hipY + foot.y) / 2 - 6 + k * 12 * (dir < 0 ? 1 : 0)});
  const kF = knee(footF, 1);
  const kB = knee(footB, -1);
  const handF = {x: neck.x + (kind === 'stiff' ? 46 : 38), y: neck.y + (kind === 'stiff' ? 8 : 58)};
  const handB = {x: neck.x - (kind === 'stiff' ? 46 : 38), y: neck.y + (kind === 'stiff' ? 8 : 58)};
  const L = (a: {x: number; y: number}, b: {x: number; y: number}) => <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke={color} strokeWidth={9} strokeLinecap="round" />;
  const hip = {x: hipX, y: hipY};
  return (
    <svg width={330} height={330} viewBox="0 0 300 300">
      <ellipse cx={hipX} cy={278} rx={86} ry={8} fill="rgba(180,76,255,0.35)" />
      {L(hip, kB)}
      {L(kB, footB)}
      {L(hip, kF)}
      {L(kF, footF)}
      {L(hip, neck)}
      {L(neck, handB)}
      {L(neck, handF)}
      <circle cx={head.x} cy={head.y} r={25} fill="none" stroke={color} strokeWidth={9} />
      {[kF, kB, footF, footB, handF, handB].map((p, i) => (
        <circle key={i} cx={p.x} cy={p.y} r={8} fill={joint} />
      ))}
    </svg>
  );
};

/** One bug, shown: the figure (or the cube that should be a curve) and what is wrong with it. */
export const IBug: React.FC<SceneProps & {n: number; lines: string[]; sub: string; kind: 'lunge' | 'stiff' | 'curve'}> = ({dur, mode, cues, n, lines, sub, kind}) => {
  const f = useCurrentFrame();
  const t = useT();
  const morphAt = cue(cues, 0, 50);
  const rr = interpolate(f, [morphAt, morphAt + 26], [6, 70], {...clamp, easing: easeInOut});
  return (
    <Stage dur={dur} mode={mode} align="left">
      <div style={{display: 'flex', alignItems: 'center', gap: 30, width: '100%'}}>
        <div style={{width: 330, height: 330, flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
          {kind === 'curve' ? <div style={{width: 190, height: 190, borderRadius: rr, background: `linear-gradient(140deg, ${C.magenta}, ${C.violet})`, boxShadow: '0 0 80px -6px rgba(190,90,255,0.85)', transform: `rotate(${Math.sin(f / 30) * 6}deg)`}} /> : <Stick kind={kind} color={t.dark ? '#FFFFFF' : C.plum} joint={C.orchid} />}
        </div>
        <div>
          <Kicker color={t.accent} style={{marginBottom: 18}}>
            Bug 0{n}
          </Kicker>
          <Big lines={lines} size={98} at={5} />
          <Txt size={32} style={{marginTop: 18, opacity: 0.62}}>
            {sub}
          </Txt>
        </div>
      </div>
    </Stage>
  );
};

/** Load climbs to 100%, the frame rate falls off a cliff. */
export const ILag: React.FC<SceneProps> = ({dur, mode, cues}) => {
  const f = useCurrentFrame();
  const t = useT();
  const loadAt = cue(cues, 0, 12);
  const dropAt = cue(cues, 1, loadAt + 50);
  const load = interpolate(f, [loadAt, loadAt + 46], [0.34, 1], {...clamp, easing: easeOut});
  const fps = Math.round(interpolate(f, [dropAt, dropAt + 40], [60, 11], {...clamp, easing: easeOut}));
  const stutter = f >= dropAt + 30 ? (Math.floor(f / 7) % 3 === 0 ? 6 : 0) : 0;
  return (
    <Stage dur={dur} mode={mode} align="left">
      <div style={{display: 'flex', alignItems: 'flex-end', width: '100%'}}>
        <div>
          <Kicker>Mobile performance</Kicker>
          <div style={{display: 'flex', alignItems: 'baseline', gap: 18}}>
            <div style={{fontFamily: SANS, fontSize: 330, fontWeight: 200, letterSpacing: '-0.07em', lineHeight: 0.95, fontVariantNumeric: 'tabular-nums', transform: `translateX(${stutter}px)`, backgroundImage: 'linear-gradient(180deg, #FFFFFF 18%, #D9B3FF 70%, #B44CFF 100%)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', paddingRight: 14}}>{fps}</div>
            <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 100, color: t.accent}}>fps</div>
          </div>
        </div>
        <Prop3D name="phone" size={250} bob={stutter ? 0 : 6} tilt={stutter ? 0 : 2} style={{marginLeft: 'auto', transform: `translateX(${stutter * 2}px)`}} />
      </div>
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', width: '100%', marginTop: 8, marginBottom: 12}}>
        <Txt size={40} weight={300} style={{opacity: 0.8}}>
          Game ka load
        </Txt>
        <div style={{fontFamily: SANS, fontSize: 60, fontWeight: 200, color: t.text, fontVariantNumeric: 'tabular-nums'}}>{Math.round(load * 100)}%</div>
      </div>
      <Bar value={load} height={6} style={{width: '100%'}} />
    </Stage>
  );
};

/** Blockout (boxes) wiped into the finished, rounded version. */
export const ICube: React.FC<SceneProps> = ({dur, mode, cues}) => {
  const f = useCurrentFrame();
  const t = useT();
  const at = cue(cues, 0, 50);
  const k = ramp(f, at, at + 30, easeInOut);
  const big = mode === 'off';
  const size = big ? 760 : 420;
  return (
    <Stage dur={dur} mode={mode}>
      <div style={{display: 'flex', flexDirection: big ? 'column' : 'row', alignItems: 'center', gap: big ? 0 : 20, width: '100%'}}>
        <div style={{position: 'relative', width: size, height: size, flexShrink: 0}}>
          <div style={{position: 'absolute', inset: '-8%', borderRadius: '50%', background: 'radial-gradient(closest-side, rgba(190,70,255,0.5) 0%, rgba(0,0,0,0) 100%)'}} />
          <Img src={staticFile('assets3d/blockout.png')} style={{position: 'absolute', inset: 0, width: size, height: size, clipPath: `inset(0 0 0 ${k * 100}%)`}} />
          <Img src={staticFile('assets3d/city.png')} style={{position: 'absolute', inset: 0, width: size, height: size, clipPath: `inset(0 ${(1 - k) * 100}% 0 0)`}} />
          <div style={{position: 'absolute', top: '6%', bottom: '6%', left: k * size - 1, width: 2, background: '#fff', boxShadow: '0 0 30px 6px rgba(200,110,255,0.95)', opacity: k > 0.01 && k < 0.99 ? 1 : 0}} />
        </div>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 24, flexWrap: 'wrap', justifyContent: big ? 'center' : 'flex-start'}}>
          <div style={{fontFamily: SANS, fontSize: big ? 130 : 96, fontWeight: 300, letterSpacing: '-0.045em', color: t.text, opacity: 1 - k * 0.6, textDecoration: k > 0.5 ? 'line-through' : 'none', textDecorationThickness: 3}}>Cube</div>
          <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: big ? 160 : 118, color: t.accent, opacity: 0.3 + 0.7 * k}}>curve</div>
        </div>
      </div>
    </Stage>
  );
};

/** Comment box: the question is typed for the viewer to answer. */
export const IComment: React.FC<SceneProps & {lines: string[]}> = ({dur, mode, cues, lines}) => {
  const f = useCurrentFrame();
  const t = useT();
  let idx = 0;
  lines.forEach((_, i) => {
    if (f >= cue(cues, i, i * 40)) idx = i;
  });
  const at = cue(cues, idx, idx * 40);
  return (
    <Stage dur={dur} mode={mode} align="left">
      <Kicker style={{marginBottom: 24}}>Comment mein batao</Kicker>
      <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 118, lineHeight: 1.02, color: t.text, minHeight: 250, letterSpacing: '-0.015em'}}>
        <Typed key={idx} text={lines[idx]} at={at} speed={1} />
      </div>
      <div style={{display: 'flex', alignItems: 'center', gap: 18, width: '100%', marginTop: 20, padding: '16px 22px', borderRadius: 999, border: `1px solid ${t.panelBorder}`, boxSizing: 'border-box'}}>
        <div style={{width: 54, height: 54, borderRadius: 27, border: `1.5px solid ${t.faint}`, display: 'flex', alignItems: 'center', justifyContent: 'center', color: t.soft}}>
          <User size={30} strokeWidth={1.8} />
        </div>
        <Txt size={34} weight={300} style={{opacity: 0.5}}>
          Apna jawab likho…
        </Txt>
      </div>
    </Stage>
  );
};

/** Leak alerts stacking up. */
export const ILeaks: React.FC<SceneProps> = ({dur, mode, cues}) => {
  const f = useCurrentFrame();
  const t = useT();
  const items = [
    {title: 'Data leak', sub: 'User data bahar aa gaya', at: cue(cues, 0, 10)},
    {title: 'Ek aur leak', sub: 'Wahi galti, phir se', at: cue(cues, 0, 10) + 18},
    {title: 'Hacked', sub: 'Hacker baar-baar aayega', at: cue(cues, 1, 70)},
  ];
  return (
    <Stage dur={dur} mode={mode}>
      <div style={{width: IW, display: 'flex', flexDirection: 'column', gap: 16}}>
        {items.map((it, i) => {
          const p = pop(f, it.at);
          const last = i === items.length - 1;
          return (
            <div key={it.title} style={{display: 'flex', alignItems: 'center', gap: 24, padding: '22px 30px', borderRadius: 26, background: last ? `linear-gradient(120deg, ${C.violet}, ${C.magenta})` : t.panel, border: last ? 'none' : `1px solid ${t.panelBorder}`, transform: `translateY(${(1 - p) * -40}px)`, opacity: Math.min(1, p * 1.5), color: '#fff'}}>
              <Bell size={40} strokeWidth={1.6} />
              <div style={{fontFamily: last ? SERIF : SANS, fontStyle: last ? 'italic' : 'normal', fontSize: last ? 76 : 50, fontWeight: 300, letterSpacing: '-0.03em', lineHeight: 1}}>{it.title}</div>
              <div style={{marginLeft: 'auto', fontSize: 27, opacity: 0.7, textAlign: 'right'}}>{it.sub}</div>
            </div>
          );
        })}
      </div>
    </Stage>
  );
};

/** "Next game" teaser: a slot that is still loading. */
export const INext: React.FC<SceneProps> = ({dur, mode}) => {
  const f = useCurrentFrame();
  const v = interpolate(f, [8, dur], [0.12, 0.64], clamp);
  return (
    <Stage dur={dur} mode={mode} align="left">
      <div style={{display: 'flex', gap: 34, alignItems: 'center', width: '100%'}}>
        <Slot id="next_game" style={{width: 330, height: 330, flexShrink: 0}}>
          <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: SERIF, fontStyle: 'italic', fontSize: 220, color: 'rgba(255,255,255,0.94)'}}>?</div>
        </Slot>
        <div style={{flex: 1}}>
          <Kicker style={{marginBottom: 18}}>Next game</Kicker>
          <Big lines={['Ban raha', '*hai…*']} size={104} at={5} />
          <Bar value={v} height={5} style={{marginTop: 30}} />
        </div>
      </div>
    </Stage>
  );
};

/** Three tiles with a big thin icon each, landing on their cues. */
export const ITiles: React.FC<SceneProps & {kicker?: string; lines: string[]; tiles: {text: string; icon: React.ReactNode}[]}> = ({dur, mode, cues, kicker, lines, tiles}) => {
  const f = useCurrentFrame();
  const t = useT();
  return (
    <Stage dur={dur} mode={mode}>
      {kicker ? <Kicker style={{marginBottom: 30}} color={C.lilac}>{kicker}</Kicker> : null}
      <Big lines={lines} size={160} at={4} align="center" style={{marginBottom: 70}} />
      <div style={{display: 'flex', gap: 18, width: '100%'}}>
        {tiles.map((c, i) => {
          const at = cue(cues, i, 8 + i * 12);
          const p = pop(f, at, 'pop');
          return (
            <div key={c.text} style={{flex: 1, padding: '50px 0 40px', borderRadius: 30, border: `1px solid ${t.panelBorder}`, background: t.panel, textAlign: 'center', transform: `translateY(${(1 - p) * 40}px)`, opacity: Math.min(1, p * 1.5)}}>
              <div style={{color: t.accent, display: 'flex', justifyContent: 'center'}}>{c.icon}</div>
              <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: 66, marginTop: 22, color: t.text}}>{c.text}</div>
            </div>
          );
        })}
      </div>
    </Stage>
  );
};

/** End card. */
export const ICTA: React.FC<SceneProps> = ({dur, mode, cues}) => {
  const f = useCurrentFrame();
  const like = cue(cues, 0, 16);
  const sub = cue(cues, 1, like + 26);
  const liked = f >= like + 4;
  const subbed = f >= sub + 4;
  const press = (at: number) => interpolate(f, [at - 3, at, at + 7], [1, 0.93, 1], clamp);
  const btn = (on: boolean, at: number): React.CSSProperties => ({display: 'flex', alignItems: 'center', gap: 16, padding: '24px 44px', borderRadius: 999, background: on ? `linear-gradient(120deg, ${C.violet}, ${C.magenta})` : 'transparent', border: on ? 'none' : '1.5px solid rgba(255,255,255,0.5)', color: '#fff', fontFamily: SANS, fontSize: 46, fontWeight: 400, letterSpacing: '-0.02em', transform: `scale(${press(at)})`, boxShadow: on ? '0 0 60px -8px rgba(200,90,255,0.9)' : 'none'});
  return (
    <Stage dur={dur} mode={mode} outLen={1} drift={1.6}>
      <Prop3D name="controller" size={620} bob={12} />
      <Big lines={['Agla game,', '*jald.*']} size={170} at={5} align="center" />
      <div style={{display: 'flex', gap: 20, marginTop: 56}}>
        <div style={btn(liked, like)}>
          <Heart size={44} strokeWidth={1.8} fill={liked ? '#fff' : 'none'} /> Like
        </div>
        <div style={btn(subbed, sub)}>
          {subbed ? <Check size={44} strokeWidth={2.4} /> : <Bell size={42} strokeWidth={1.8} />} {subbed ? 'Subscribed' : 'Subscribe'}
        </div>
      </div>
    </Stage>
  );
};
