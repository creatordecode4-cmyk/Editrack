import React from 'react';
import {AbsoluteFill} from 'remotion';
import {a, E, MONO, SANS, SERIF} from '../theme';
import {Asset, Center, Chip, ClaudeMark, Ghost, Glass, GlowBorder, Icon, IconDot, Pop, Pulse, Words, bob} from '../lib';
import {SP, spread} from './types';

type Line = [string, number?, number?]; // text, cue, size

/* ---- Lines of word-by-word text, each line synced to a caption cue ---- */
export const LinesBlock: React.FC<SP & {lines: Line[]; size?: number; align?: 'left' | 'center'; gap?: number; maxW?: number}> = ({f, T, tone, lines, size = 96, align = 'center', gap = 18, maxW = 1500}) => (
  <div style={{display: 'flex', flexDirection: 'column', gap, alignItems: align === 'center' ? 'center' : 'flex-start', maxWidth: maxW}}>
    {lines.map(([t, c = 0, s], k) => {
      const f0 = T(c);
      const f1 = T(c + 0.62);
      return <Words key={k} text={t} f={f} times={spread(t, f0, f1)} size={s ?? size} tone={tone} align={align} weight={s && s < size * 0.6 ? 500 : 700} color={s && s < size * 0.6 ? tone.sub : undefined} />;
    })}
  </div>
);

/* ---- Statement: big kinetic text ---- */
export const Statement: React.FC<SP> = (sp) => {
  const {f, tone, T, p} = sp;
  return (
    <Center gap={34}>
      {p.icon ? (
        <Pop f={f} at={T(p.iconAt ?? 0) - 2} s={0.3} y={0} rot={-35} dur={20}>
          <IconDot n={p.icon} tone={tone} size={112} />
        </Pop>
      ) : null}
      {p.chip ? (
        <Pop f={f} at={T(0) - 2} w="light">
          <Chip tone={tone} size={26} mono>
            {p.chip}
          </Chip>
        </Pop>
      ) : null}
      <LinesBlock {...sp} lines={p.lines} size={p.size ?? 104} />
    </Center>
  );
};

/* ---- Framed image (glass bezel, 3D tilt that eases flat, specular sweep) ---- */
export const Framed: React.FC<{f: number; at: number; tone: SP['tone']; id: string; w: number; h: number; tilt?: number; fit?: 'cover' | 'contain'; white?: boolean; pos?: string; r?: number}> = ({f, at, tone, id, w, h, tilt = 12, fit, white, pos, r = 44}) => {
  const p = a(f, at, 26, 0, 1, E.out);
  const ry = tilt * (1 - p * 0.5) + Math.sin(f / 46) * (tilt === 0 ? 0 : 1.6); // flat images keep a 3D swivel, so they read as objects in space
  const rx = 4 * (1 - p) + Math.cos(f / 52) * 0.6;
  return (
    <div style={{perspective: 1800}}>
      <Pop f={f} at={at} w="heavy" y={56} s={0.86}>
        <div style={{transform: `rotateY(${ry}deg) rotateX(${rx}deg)`, transformStyle: 'preserve-3d'}}>
          <Glass tone={tone} r={r} pad={14} shine={a(f, at + 10, 34, 0, 1, E.inOut)}>
            <Asset id={id} f={f} r={r - 12} fit={fit} pos={pos} style={{width: w, height: h, ...(white ? {background: '#fff'} : {})}} />
          </Glass>
        </div>
      </Pop>
    </div>
  );
};

/* ---- Hero: image on one half, text on the other ---- */
export const Hero: React.FC<SP> = (sp) => {
  const {f, tone, T, p} = sp;
  const left = p.side !== 'r';
  const img = (
    <div style={{flex: 'none', position: 'relative'}}>
      <Framed f={f} at={T(p.imgAt ?? 0) - 3} tone={tone} id={p.asset} w={p.w ?? 760} h={p.h ?? 470} tilt={left ? 13 : -13} fit={p.fit} white={p.white} pos={p.pos} />
      {p.badge ? (
        <Pop f={f} at={T(p.badge.at ?? 0.5)} s={0.5} y={10} style={{position: 'absolute', right: left ? -36 : undefined, left: left ? undefined : -36, bottom: -30}}>
          <Chip tone={tone} size={30} solid>
            {p.badge.icon ? <Icon n={p.badge.icon} size={30} w={2.4} /> : null}
            {p.badge.t}
          </Chip>
        </Pop>
      ) : null}
    </div>
  );
  const txt = (
    <div style={{display: 'flex', flexDirection: 'column', gap: 26, width: p.tw ?? 720}}>
      {p.kicker ? (
        <Pop f={f} at={T(0)} x={left ? 30 : -30} y={0} w="light">
          <Chip tone={tone} size={24} mono>
            {p.kicker}
          </Chip>
        </Pop>
      ) : null}
      <LinesBlock {...sp} lines={p.lines} size={p.size ?? 84} align="left" maxW={p.tw ?? 720} />
    </div>
  );
  return (
    <AbsoluteFill style={{flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 96, paddingBottom: 110}}>
      {left ? img : txt}
      {left ? txt : img}
    </AbsoluteFill>
  );
};

/* ---- Big rolling number ---- */
export const BigNumber: React.FC<SP> = ({f, tone, T, p}) => {
  const at = T(p.at ?? 0);
  const t0 = Math.min(at, T(0) + 4);
  const land = p.text ? at : at + (p.roll ?? 34) * 0.35;
  const v = Math.round(a(f, t0, Math.max(land - t0, 12), p.from ?? 0, p.to, E.inOut));
  const ring = a(f, t0, 40, 0, 1, E.out);
  const hit = p.text ? 0 : a(f, land - 2, 5, 0, 1, E.out) * (1 - a(f, land + 3, 14, 0, 1, E.out));
  return (
    <Center style={{paddingBottom: 100}}>
      <div style={{position: 'absolute', width: 760, height: 760, borderRadius: '50%', border: `2px solid ${tone.faint}`, transform: `scale(${0.6 + ring * 0.4 + hit * 0.04})`, opacity: ring * 0.9}} />
      <div style={{position: 'absolute', width: 1040, height: 1040, borderRadius: '50%', border: `1.5px dashed ${tone.faint}`, transform: `scale(${0.5 + ring * 0.5}) rotate(${f / 6}deg)`, opacity: ring * 0.7}} />
      {p.kicker ? (
        <Pop f={f} at={t0 - 4} w="light">
          <Chip tone={tone} size={26} mono>
            {p.kicker}
          </Chip>
        </Pop>
      ) : null}
      <Pop f={f} at={p.text ? at : t0} s={0.7} y={20} dur={18} style={{position: 'relative'}}>
        <Pulse f={f} at={land - 1} color={tone.accentSolid} size={420} grow={2.1} dur={30} />
        <Pulse f={f} at={land + 5} color={tone.accentSolid} size={420} grow={1.6} dur={30} w={2} />
        <div
          style={{
            fontFamily: SANS,
            fontWeight: 800,
            fontSize: p.size ?? 330,
            lineHeight: 1,
            letterSpacing: '-0.05em',
            fontVariantNumeric: 'tabular-nums',
            backgroundImage: tone.accent,
            WebkitBackgroundClip: 'text',
            backgroundClip: 'text',
            color: 'transparent',
            padding: '10px 24px 0',
            transform: `scale(${1 + hit * 0.07})`,
            filter: tone.dark ? 'drop-shadow(0 20px 60px rgba(255,90,160,0.35))' : 'drop-shadow(0 20px 40px rgba(120,40,220,0.25))',
          }}
        >
          {p.prefix ?? ''}
          {p.text ?? v}
          {p.suffix ?? ''}
        </div>
      </Pop>
      <Words text={p.label} f={f} at={(p.text ? at : land) + 8} stagger={3} size={p.lsize ?? 64} tone={tone} weight={700} />
      {p.sub ? <Words text={p.sub} f={f} at={T(p.subAt ?? 0.6)} stagger={2} size={36} weight={500} tone={tone} color={tone.sub} style={{marginTop: 18}} /> : null}
    </Center>
  );
};

/* ---- List of glass rows ---- */
export const List: React.FC<SP> = ({f, tone, T, p}) => {
  const items: any[] = p.items;
  return (
    <Center style={{paddingBottom: 110}} gap={30}>
      {p.title ? <Words text={p.title} f={f} at={T(0)} stagger={3} size={p.tsize ?? 72} tone={tone} /> : null}
      <div style={{display: 'grid', gridTemplateColumns: p.cols === 2 ? '1fr 1fr' : '1fr', gap: 22, width: p.w ?? (p.cols === 2 ? 1500 : 1060)}}>
        {items.map((it, k) => {
          const at = T(it.at ?? k * 0.3);
          const hot = it.hot !== undefined ? a(f, T(it.hot), 10, 0, 1) : 0;
          return (
            <div key={k} style={{position: 'relative'}}>
              <Ghost f={f} tone={tone} until={at} from={6 + k * 4} r={32} />
            <Pop f={f} at={at} x={90} y={0} s={0.96} w="heavy">
              <Glass tone={tone} r={32} pad="22px 30px" style={{boxShadow: `${tone.cardShadow}${hot ? `, 0 0 0 ${3 * hot}px ${tone.accentSolid}` : ''}`}}>
                <div style={{display: 'flex', alignItems: 'center', gap: 26}}>
                  <IconDot n={it.icon} tone={tone} size={78} solid={!it.dim} color={it.bad ? '#E5484D' : undefined} />
                  <div style={{flex: 1}}>
                    <div style={{fontFamily: SANS, fontWeight: 700, fontSize: p.isize ?? 46, color: tone.ink, letterSpacing: '-0.025em', lineHeight: 1.12}}>{it.t}</div>
                    {it.sub ? <div style={{fontFamily: SANS, fontWeight: 500, fontSize: 28, color: tone.sub, marginTop: 6}}>{it.sub}</div> : null}
                  </div>
                  {it.tag ? (
                    <Chip tone={tone} size={22} mono>
                      {it.tag}
                    </Chip>
                  ) : null}
                </div>
              </Glass>
            </Pop>
            </div>
          );
        })}
      </div>
    </Center>
  );
};

/* ---- Flow: pipeline of tiles joined by a drawn line ---- */
export const Flow: React.FC<SP> = ({f, tone, T, p}) => {
  const nodes: any[] = p.nodes;
  const n = nodes.length;
  const tw = p.tw ?? Math.min(n <= 3 ? 410 : 330, (1640 - (n - 1) * 70) / n);
  const gap = (1640 - n * tw) / (n - 1);
  const lastAt = T(nodes[n - 1].at ?? n - 1);
  return (
    <Center style={{paddingBottom: 110}} gap={56}>
      {p.title ? <Words text={p.title} f={f} at={T(0)} stagger={3} size={p.tsize ?? 68} tone={tone} /> : null}
      <div style={{position: 'relative', width: 1640, height: p.h ?? 380}}>
        {/* connector */}
        <div style={{position: 'absolute', left: tw / 2, right: tw / 2, top: (p.h ?? 380) / 2 - 2, height: 4, borderRadius: 4, background: tone.faint}} />
        <div
          style={{
            position: 'absolute',
            left: tw / 2,
            top: (p.h ?? 380) / 2 - 2,
            height: 4,
            borderRadius: 4,
            backgroundImage: tone.accent,
            width: (1640 - tw) * a(f, T(nodes[0].at ?? 0), Math.max(lastAt - T(nodes[0].at ?? 0), 20), 0, 1, E.inOut),
            boxShadow: `0 0 18px ${tone.accentSolid}`,
          }}
        />
        {nodes.map((nd, k) => (
          <div key={`g${k}`} style={{position: 'absolute', left: k * (tw + gap), top: 0, width: tw, height: p.h ?? 380}}>
            <Ghost f={f} tone={tone} until={T(nd.at ?? k)} from={6 + k * 4} r={36} style={{fontSize: 64}}>
              {nd.k ?? `0${k + 1}`}
            </Ghost>
          </div>
        ))}
        {nodes.map((nd, k) => {
          const at = T(nd.at ?? k);
          const next = k < n - 1 ? T(nodes[k + 1].at ?? k + 1) : 1e9;
          const active = f >= at && f < next;
          const glow = a(f, at, 10, 0, 1) * (active ? 1 : Math.max(0, 1 - a(f, next, 10, 0, 1)));
          return (
            <Pop key={k} f={f} at={at} y={46} s={0.84} w="heavy" style={{position: 'absolute', left: k * (tw + gap), top: 0, width: tw, height: p.h ?? 380}}>
              <div style={{position: 'relative', height: '100%', transform: `translateY(${bob(f, k, 3)}px)`}}>
              <GlowBorder f={f} tone={tone} r={36} o={glow} />
              <Glass tone={tone} r={36} pad={nd.asset ? 12 : 26} shine={a(f, at + 8, 30, 0, 1, E.inOut)} style={{height: '100%', boxSizing: 'border-box', boxShadow: `${tone.cardShadow}, 0 0 ${50 * glow}px -6px ${tone.accentSolid}`}}>
                <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 18, height: (p.h ?? 380) - (nd.asset ? 28 : 56), textAlign: 'center'}}>
                  {nd.asset ? <Asset id={nd.asset} f={f} r={26} style={{width: '100%', flex: 1}} /> : <IconDot n={nd.icon} tone={tone} size={n <= 3 ? 124 : 104} />}
                  <div>
                    <div style={{fontFamily: MONO, fontSize: 19, fontWeight: 600, color: tone.sub, letterSpacing: '0.08em', marginBottom: 6}}>{nd.k ?? `0${k + 1}`}</div>
                    <div style={{fontFamily: SANS, fontWeight: 700, fontSize: p.lsize ?? (n <= 3 ? 42 : 36), color: tone.ink, letterSpacing: '-0.025em', lineHeight: 1.1}}>{nd.label}</div>
                    {nd.sub ? <div style={{fontFamily: SANS, fontWeight: 500, fontSize: 24, color: tone.sub, marginTop: 6}}>{nd.sub}</div> : null}
                  </div>
                </div>
              </Glass>
              </div>
            </Pop>
          );
        })}
      </div>
    </Center>
  );
};

/* ---- Compare: two cards in opposite halves ---- */
export const Compare: React.FC<SP> = ({f, tone, T, p}) => {
  const card = (c: any, k: number) => {
    const at = T(c.at ?? k * 0.5);
    const mark = a(f, T(c.markAt ?? (c.at ?? k * 0.5) + 0.35), 12, 0, 1, E.back);
    return (
      <div style={{position: 'relative'}}>
        <Ghost f={f} tone={tone} until={at} from={6 + k * 5} r={44} />
      <Pop f={f} at={at} x={k === 0 ? -80 : 80} y={0} s={0.92} w="heavy">
        <Glass tone={tone} r={44} pad={16} shine={a(f, at + 10, 32, 0, 1, E.inOut)} style={{width: p.cw ?? 700, transform: `perspective(1900px) translateY(${bob(f, k, 4)}px) rotateY(${(k === 0 ? 1 : -1) * (5 + 9 * (1 - a(f, at, 30, 0, 1, E.out))) + Math.sin(f / 50 + k) * 1.2}deg)`, opacity: c.dim !== undefined ? 1 - 0.45 * a(f, T(c.dim), 14, 0, 1) : 1}}>
          <div style={{position: 'relative'}}>
            {c.asset ? (
              <Asset id={c.asset} f={f} r={30} style={{width: '100%', height: p.ih ?? 400}} />
            ) : (
              <div style={{height: p.ih ?? 400, borderRadius: 30, background: tone.chipFill, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                {c.big ? (
                  <div style={{fontFamily: SANS, fontWeight: 800, fontSize: c.bigSize ?? 210, letterSpacing: '-0.05em', lineHeight: 1, backgroundImage: tone.accent, WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', padding: '0 16px'}}>{c.big}</div>
                ) : (
                  <Icon n={c.icon ?? 'spark'} size={(p.ih ?? 400) * 0.52} color={tone.ink} w={1.3} />
                )}
              </div>
            )}
            {c.ok !== undefined ? (
              <div
                style={{
                  position: 'absolute',
                  right: 18,
                  top: 18,
                  width: 84,
                  height: 84,
                  borderRadius: 28,
                  background: c.ok ? '#22A06B' : '#E5484D',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: '#fff',
                  transform: `scale(${mark})`,
                  boxShadow: '0 14px 30px rgba(0,0,0,0.3), inset 0 1.5px 0 rgba(255,255,255,0.5)',
                }}
              >
                <Icon n={c.ok ? 'check' : 'x'} size={50} w={3} />
              </div>
            ) : null}
          </div>
          <div style={{padding: '20px 14px 10px'}}>
            <div style={{fontFamily: MONO, fontSize: 20, fontWeight: 600, color: tone.sub, letterSpacing: '0.08em'}}>{c.k}</div>
            <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 44, color: tone.ink, letterSpacing: '-0.025em', marginTop: 4}}>{c.t}</div>
          </div>
        </Glass>
      </Pop>
      </div>
    );
  };
  return (
    <Center style={{paddingBottom: 110}} gap={40}>
      {p.title ? <Words text={p.title} f={f} at={T(0)} stagger={3} size={64} tone={tone} /> : null}
      <div style={{display: 'flex', gap: 70, alignItems: 'center'}}>
        {card(p.l, 0)}
        {p.mid ? (
          <Pop f={f} at={T(p.midAt ?? 0.5)} s={0.4} y={0}>
            <IconDot n={p.mid} tone={tone} size={96} />
          </Pop>
        ) : null}
        {card(p.r, 1)}
      </div>
    </Center>
  );
};

/* ---- Gallery: fan of framed images ---- */
export const Gallery: React.FC<SP> = ({f, tone, T, p}) => {
  const ids: string[] = p.assets;
  const n = ids.length;
  const w = p.w ?? 430;
  const h = p.h ?? 540;
  return (
    <Center style={{paddingBottom: 110}} gap={40}>
      {p.title ? <Words text={p.title} f={f} at={T(0)} stagger={3} size={64} tone={tone} /> : null}
      <div style={{position: 'relative', width: 1600, height: h + 60, perspective: 2000}}>
        {ids.map((id, k) => {
          const off = k - (n - 1) / 2;
          return (
            <div key={`g${k}`} style={{position: 'absolute', left: 800 - w / 2 - 14 + off * (w + 60), top: 20 + Math.abs(off) * 22, width: w + 27, height: h + 24, transform: `rotate(${off * 4}deg)`}}>
              <Ghost f={f} tone={tone} until={T(p.at?.[k] ?? k * 0.25) + 6} from={6 + k * 4} r={40} />
            </div>
          );
        })}
        {ids.map((id, k) => {
          const at = T(p.at?.[k] ?? k * 0.25);
          const pp = a(f, at, 24, 0, 1, E.out);
          const off = k - (n - 1) / 2;
          const x = 800 - w / 2 - 14 + off * (w + 60) * pp;
          const rot = off * 4 * pp + Math.sin(f / 40 + k) * 0.6;
          return (
            <div key={k} style={{position: 'absolute', left: x, top: 20 + Math.abs(off) * 22 * pp, opacity: a(f, at, 8), transform: `rotate(${rot}deg) rotateY(${-off * 9 * pp + Math.sin(f / 48 + k) * 1.2}deg) scale(${0.7 + 0.3 * pp})`, zIndex: 10 - Math.abs(Math.round(off * 2))}}>
              <Glass tone={tone} r={40} pad={12} shine={a(f, at + 8, 30, 0, 1, E.inOut)}>
                <Asset id={id} f={f} r={28} style={{width: w, height: h - (p.labels ? 66 : 0)}} />
                {p.labels ? <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 32, color: tone.ink, padding: '14px 10px 6px', letterSpacing: '-0.02em'}}>{p.labels[k]}</div> : null}
                {p.x ? (
                  <div style={{position: 'absolute', right: 6, top: 6, width: 76, height: 76, borderRadius: 26, background: '#E5484D', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', transform: `scale(${a(f, T(p.x[k]), 12, 0, 1, E.back)})`, boxShadow: '0 12px 26px rgba(0,0,0,0.3)'}}>
                    <Icon n="x" size={46} w={3} />
                  </div>
                ) : null}
              </Glass>
            </div>
          );
        })}
      </div>
    </Center>
  );
};

/* ---- Prompt: glass prompt pill, typed, then a result card ---- */
export const Typed: React.FC<{text: string; f: number; at: number; cps?: number; size?: number; color: string; caret: string}> = ({text, f, at, cps = 2, size = 34, color, caret}) => {
  const n = Math.max(0, Math.min(text.length, Math.floor((f - at) * (1 / cps) * 1.6)));
  const done = n >= text.length;
  return (
    <span style={{fontFamily: MONO, fontSize: size, color, fontWeight: 500, letterSpacing: '-0.01em', lineHeight: 1.35}}>
      {text.slice(0, n)}
      <span style={{display: 'inline-block', width: size * 0.09, height: size * 1.05, marginLeft: 3, verticalAlign: 'text-bottom', background: caret, opacity: f < at ? 0 : done ? (Math.floor(f / 8) % 2 ? 0 : 1) : 1}} />
    </span>
  );
};

export const Prompt: React.FC<SP> = ({f, tone, T, p}) => {
  const at = T(p.at ?? 0);
  const rAt = T(p.resAt ?? 1);
  const up = a(f, rAt - 6, 22, 0, 1, E.inOut);
  const hasRes = p.resAsset || p.resLines;
  return (
    <Center style={{paddingBottom: 110}}>
      <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 34, transform: `translateY(${hasRes ? (1 - up) * 150 : 0}px)`}}>
        {p.title ? <Words text={p.title} f={f} at={Math.min(at - 6, T(0) + 2)} stagger={3} size={p.tsize ?? 62} tone={tone} /> : null}
        <Pop f={f} at={Math.min(at - 8, T(0) + 4)} y={60} s={0.9} w="heavy" style={{position: 'relative'}}>
          <GlowBorder f={f} tone={tone} r={48} o={a(f, at + 2, 10, 0, 1) * (1 - a(f, rAt - 6, 12, 0, 1))} />
          <Glass tone={tone} r={48} pad="24px 30px" style={{width: p.w ?? 1180}} shine={a(f, at, 30, 0, 1)}>
            <div style={{display: 'flex', alignItems: 'center', gap: 22}}>
              <Chip tone={tone} size={24} solid>
                {p.app === 'Claude' ? <ClaudeMark size={30} style={{margin: '-4px 0 -4px -10px'}} /> : <Icon n="spark" size={24} w={2.2} />}
                {p.app}
              </Chip>
              <div style={{flex: 1, minHeight: 52, display: 'flex', alignItems: 'center', position: 'relative'}}>
                <div style={{position: 'absolute', left: 0, fontFamily: MONO, fontSize: p.psize ?? 32, color: tone.sub, opacity: 0.7 * (1 - a(f, at + 3, 5, 0, 1))}}>Type your prompt…</div>
                <Typed text={p.prompt} f={f} at={at + 6} cps={p.cps ?? 2} size={p.psize ?? 32} color={tone.ink} caret={tone.accentSolid} />
              </div>
              <div style={{width: 62, height: 62, borderRadius: 31, backgroundImage: tone.accent, display: 'flex', alignItems: 'center', justifyContent: 'center', color: tone.accentInk, transform: `scale(${1 - 0.1 * a(f, rAt - 10, 4, 0, 1) + 0.1 * a(f, rAt - 6, 6, 0, 1)}) rotate(-90deg)`, flex: 'none'}}>
                <Icon n="arrow" size={32} w={2.6} />
              </div>
            </div>
          </Glass>
        </Pop>
        {hasRes ? (
          <Pop f={f} at={rAt} y={-40} s={0.74} w="heavy">
            <Glass tone={tone} r={40} pad={p.resAsset ? 12 : 30} style={{width: p.rw ?? (p.resAsset ? 620 : 980)}} shine={a(f, rAt + 6, 30, 0, 1)}>
              {p.resAsset ? (
                <div style={{position: 'relative'}}>
                  <Asset id={p.resAsset} f={f} r={28} style={{width: '100%', height: p.rh ?? 360}} />
                  {p.verdict ? (
                    <div style={{position: 'absolute', right: 16, top: 16, transform: `scale(${a(f, T(p.verdictAt ?? 1.5), 12, 0, 1, E.back)})`}}>
                      <Chip tone={tone} size={26} style={{background: p.verdict === 'bad' ? '#E5484D' : '#22A06B', color: '#fff', border: 'none'}}>
                        <Icon n={p.verdict === 'bad' ? 'x' : 'check'} size={26} w={3} />
                        {p.verdictText}
                      </Chip>
                    </div>
                  ) : null}
                </div>
              ) : (
                <div style={{display: 'flex', flexDirection: 'column', gap: 16}}>
                  {(p.resLines as string[]).map((l, k) => {
                    const la = rAt + 8 + k * 5;
                    return (
                      <div key={k} style={{display: 'flex', alignItems: 'center', gap: 18, opacity: a(f, la, 8), transform: `translateX(${a(f, la, 14, 30, 0)}px)`}}>
                        <div style={{width: 12, height: 12, borderRadius: 4, backgroundImage: tone.accent, flex: 'none'}} />
                        <div style={{fontFamily: SANS, fontSize: 32, fontWeight: 500, color: tone.ink, letterSpacing: '-0.015em'}}>{l}</div>
                      </div>
                    );
                  })}
                </div>
              )}
            </Glass>
          </Pop>
        ) : null}
      </div>
    </Center>
  );
};

/* ---- Chat bubbles ---- */
export const Chat: React.FC<SP> = ({f, tone, T, p}) => (
  <Center style={{paddingBottom: 110}} gap={30}>
    {p.title ? <Words text={p.title} f={f} at={T(0)} stagger={3} size={60} tone={tone} /> : null}
    <Glass tone={tone} r={48} pad="34px 40px" style={{width: p.w ?? 1120}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 14, marginBottom: 26}}>
        <Chip tone={tone} size={22} solid>
          {(p.app ?? 'Claude') === 'Claude' ? <ClaudeMark size={28} style={{margin: '-4px 0 -4px -9px'}} /> : <Icon n="spark" size={22} w={2.2} />}
          {p.app ?? 'Claude'}
        </Chip>
        <div style={{fontFamily: MONO, fontSize: 20, color: tone.sub}}>{p.chatName ?? 'chat'}</div>
      </div>
      <div style={{display: 'flex', flexDirection: 'column', gap: 18, minHeight: p.minH ?? 300}}>
        {(p.msgs as any[]).map((m, k) => {
          const at = T(m.at);
          const me = m.who === 'me';
          return (
            <div key={k} style={{alignSelf: me ? 'flex-end' : 'flex-start', maxWidth: '82%', position: 'relative'}}>
              {m.typed ? <div style={{height: 0, overflow: 'hidden', visibility: 'hidden', padding: '0 30px', fontFamily: MONO, fontSize: m.size ?? 32, fontWeight: 500, letterSpacing: '-0.01em', whiteSpace: 'nowrap'}}>{m.t}</div> : null}
              {k === 0 ? <Ghost f={f} tone={tone} until={at} from={8} r={30} /> : null}
            <Pop f={f} at={at} y={30} s={0.9} dur={16}>
              <div
                style={{
                  padding: '18px 26px',
                  borderRadius: 30,
                  borderBottomRightRadius: me ? 8 : 30,
                  borderBottomLeftRadius: me ? 30 : 8,
                  ...(me ? {backgroundImage: tone.accent} : {background: tone.chipFill}),
                  border: me ? 'none' : `1.5px solid ${tone.cardBorder}`,
                  color: me ? tone.accentInk : tone.ink,
                  fontFamily: m.mono ? MONO : SANS,
                  fontWeight: 600,
                  fontSize: m.size ?? 34,
                  letterSpacing: '-0.015em',
                  lineHeight: 1.25,
                }}
              >
                {m.typed ? <Typed text={m.t} f={f} at={at + 4} size={m.size ?? 32} color={me ? tone.accentInk : tone.ink} caret={me ? tone.accentInk : tone.accentSolid} /> : m.t}
              </div>
            </Pop>
            </div>
          );
        })}
      </div>
    </Glass>
  </Center>
);

export {SERIF};
