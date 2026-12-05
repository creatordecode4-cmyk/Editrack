import React from 'react';
import {AbsoluteFill, OffthreadVideo, Sequence, staticFile} from 'remotion';
import {a, E, HAND, MONO, SANS, Tone} from '../theme';
import {Asset, Center, Chip, Ghost, Glass, GlowBorder, Icon, IconDot, Pop, Pulse, Words, bob} from '../lib';
import {SP, spread} from './types';
import {Framed, LinesBlock} from './basic';

const RED = '#E5484D';
const GREEN = '#22A06B';
/** Status badge: flat colour, white stroke that draws itself on after the badge lands. */
const Mark: React.FC<{ok: boolean; s: number; d?: number; size?: number}> = ({ok, s, d = 1, size = 64}) => (
  <div style={{width: size, height: size, borderRadius: '50%', background: ok ? '#22A06B' : '#E5484D', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', transform: `scale(${s})`, boxShadow: `0 8px 18px -6px ${ok ? 'rgba(20,110,70,0.55)' : 'rgba(170,30,40,0.5)'}, inset 0 1px 0 rgba(255,255,255,0.35)`, opacity: s > 0.02 ? 1 : 0}}>
    <Icon n={ok ? 'check' : 'x'} size={size * 0.52} w={2.6} draw={d} />
  </div>
);

/* ================= HOOK: PS5 yes / PC no / Mobile no ================= */
export const Devices: React.FC<SP> = ({f, tone, T}) => {
  const tiles = [
    {k: 'PS5', at: T(0), mark: T(0.55), ok: true, asset: 'ps5'},
    {k: 'PC', at: T(1), mark: T(3.45), ok: false, icon: 'pc'},
    {k: 'Mobile', at: T(2), mark: T(3.7), ok: false, icon: 'phone'},
  ];
  const dimPs = a(f, T(3.2), 16, 0, 1);
  return (
    <Center style={{paddingBottom: 110}} gap={46}>
      <Words text="Where can you play *GTA *6?" f={f} at={T(0) - 4} stagger={3} size={70} tone={tone} />
      <div style={{display: 'flex', gap: 50}}>
        {tiles.map((t, k) => {
          const shake = !t.ok ? Math.sin((f - t.mark) * 1.6) * 10 * Math.max(0, 1 - (f - t.mark) / 14) * (f > t.mark ? 1 : 0) : 0;
          const q = !t.ok ? a(f, t.at + 14, 8, 0, 1) * (1 - a(f, t.mark - 4, 6, 0, 1)) : 0;
          return (
            <div key={k} style={{position: 'relative'}}>
              <Ghost f={f} tone={tone} until={t.at} from={10 + k * 5} r={48}>
                {t.icon ? <Icon n={t.icon} size={150} w={1.2} /> : null}
              </Ghost>
            <Pop f={f} at={t.at} y={70} s={0.82} w="heavy">
              <div style={{transform: `translate(${shake}px, ${bob(f, k, 4)}px)`, opacity: t.ok ? 1 - dimPs * 0.5 : 1}}>
                <Glass tone={tone} r={48} pad={18} style={{width: 440}} shine={a(f, t.at + 8, 30, 0, 1)}>
                  <div style={{height: 330, borderRadius: 32, overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center', background: t.asset ? '#fff' : tone.chipFill, position: 'relative'}}>
                    {t.asset ? (
                      <Asset id={t.asset} f={f} r={0} fit="contain" style={{width: '100%', height: '100%', background: '#fff'}} />
                    ) : (
                      <div style={{opacity: 1 - 0.55 * a(f, t.mark, 10, 0, 1)}}>
                        <Icon n={t.icon!} size={190} color={tone.ink} w={1.3} />
                      </div>
                    )}
                    {/* "not available": a thin line strikes through the device once the cross lands */}
                    {!t.ok ? (
                      <svg width={240} height={240} viewBox="0 0 240 240" style={{position: 'absolute', left: '50%', top: '50%', marginLeft: -120, marginTop: -120, overflow: 'visible'}}>
                        <line x1={44} y1={196} x2={196} y2={44} stroke="#E5484D" strokeWidth={7} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - a(f, t.mark + 4, 12, 0, 1, E.inOut)} />
                      </svg>
                    ) : null}
                    <div style={{position: 'absolute', fontFamily: SANS, fontWeight: 700, fontSize: 120, color: tone.sub, opacity: q * 0.8, transform: `scale(${0.7 + q * 0.3})`, right: 40, top: 18}}>?</div>
                    <div style={{position: 'absolute', right: 18, top: 18}}>
                      <Mark ok={t.ok} s={a(f, t.mark, 12, 0, 1, E.back)} d={a(f, t.mark + 4, 10, 0, 1, E.out)} />
                    </div>
                  </div>
                  <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '18px 12px 6px'}}>
                    <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 46, color: tone.ink, letterSpacing: '-0.03em'}}>{t.k}</div>
                    <div style={{fontFamily: MONO, fontSize: 22, fontWeight: 600, color: tone.sub, opacity: a(f, t.mark, 8)}}>{t.ok ? 'YES' : 'NOT YET'}</div>
                  </div>
                </Glass>
              </div>
            </Pop>
            </div>
          );
        })}
      </div>
    </Center>
  );
};

/* ================= Copy meter ================= */
export const CopyMeter: React.FC<SP> = ({f, tone, T}) => {
  const up = a(f, T(0) + 4, T(0.55) - T(0), 0, 100, E.inOut);
  const down = a(f, T(1) - 4, 22, 0, 1, E.inOut);
  const v = up - down * 82;
  return (
    <Center style={{paddingBottom: 110}} gap={40}>
      <Words text="How much will I ^copy?" f={f} at={T(0) - 4} stagger={3} size={78} tone={tone} />
      <Pop f={f} at={T(0)} y={50} w="heavy">
        <Glass tone={tone} r={44} pad="40px 46px" style={{width: 1180}}>
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 22}}>
            <div style={{fontFamily: MONO, fontSize: 26, fontWeight: 600, color: tone.sub, letterSpacing: '0.08em'}}>COPY LEVEL</div>
            <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 96, color: tone.ink, letterSpacing: '-0.04em', fontVariantNumeric: 'tabular-nums'}}>{Math.round(v)}%</div>
          </div>
          <div style={{height: 34, borderRadius: 20, background: tone.faint, overflow: 'hidden'}}>
            <div style={{height: '100%', width: `${v}%`, borderRadius: 20, backgroundImage: tone.accent, boxShadow: `0 0 24px ${tone.accentSolid}`}} />
          </div>
          <div style={{display: 'flex', justifyContent: 'space-between', marginTop: 20, fontFamily: SANS, fontWeight: 600, fontSize: 30}}>
            <div style={{color: tone.ink, opacity: 0.35 + 0.65 * down}}>a little inspiration</div>
            <div style={{color: tone.sub, textDecoration: down > 0.5 ? 'line-through' : 'none'}}>full copy</div>
          </div>
        </Glass>
      </Pop>
    </Center>
  );
};

/* ================= Phone mock (landscape) ================= */
export const Phone: React.FC<{tone: Tone; f: number; id: string; w?: number; jx?: number; children?: React.ReactNode}> = ({tone, f, id, w = 820, jx = 0, children}) => {
  const h = w * 0.47;
  return (
    <div style={{width: w, height: h, borderRadius: h * 0.16, padding: 14, background: tone.dark ? 'linear-gradient(145deg,#3a3350,#0d0a18)' : 'linear-gradient(145deg,#2a2438,#07050d)', boxShadow: '0 50px 100px -20px rgba(0,0,0,0.6), inset 0 2px 0 rgba(255,255,255,0.35), inset 0 -2px 0 rgba(0,0,0,0.6)', boxSizing: 'border-box', position: 'relative'}}>
      <div style={{width: '100%', height: '100%', borderRadius: h * 0.11, overflow: 'hidden', position: 'relative', background: '#000'}}>
        <div style={{position: 'absolute', inset: '-10px -90px', transform: `translateX(${jx}px)`}}>
          <Asset id={id} f={f} r={0} style={{width: '100%', height: '100%'}} />
        </div>
        {children}
      </div>
      <div style={{position: 'absolute', left: 26, top: '50%', width: 12, height: 12, marginTop: -6, borderRadius: 6, background: '#0b0b12', boxShadow: 'inset 0 0 0 2px #1d1d2a'}} />
    </div>
  );
};

export const PhoneReveal: React.FC<SP> = (sp) => {
  const {f, tone, T, p} = sp;
  const at = T(p.phoneAt ?? 1);
  const pr = a(f, at, 28, 0, 1, E.heavy);
  const q = Math.sin(f / 9) * 0.5 + 0.5;
  return (
    <Center style={{paddingBottom: 110}} gap={40}>
      <LinesBlock {...sp} lines={p.lines} size={84} />
      <div style={{perspective: 1600, height: 400, width: 820, position: 'relative'}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: 820, height: 385}}>
          <Ghost f={f} tone={tone} until={at + 6} from={8} r={62} style={{fontFamily: SANS, fontWeight: 800, fontSize: 170}}>
            <span style={{opacity: 0.55 + 0.45 * q}}>?</span>
          </Ghost>
        </div>
        <div style={{opacity: a(f, at, 8), transform: `rotateX(${24 * (1 - pr)}deg) rotateY(${-14 * (1 - pr) + (-6 + Math.sin(f / 50) * 2) * pr}deg) scale(${0.7 + 0.3 * pr}) translateY(${(1 - pr) * 80}px)`}}>
          <Phone tone={tone} f={f} id={p.asset} />
        </div>
      </div>
    </Center>
  );
};

/* ================= Chaos: floating question chips ================= */
export const Chaos: React.FC<SP> = (sp) => {
  const {f, tone, T, p} = sp;
  const qs: string[] = p.items;
  const pos = [
    [250, 190, -8], [1330, 150, 6], [150, 520, 5], [1480, 470, -6], [520, 700, -4], [1180, 720, 7], [820, 120, 3], [1560, 760, -3],
  ];
  return (
    <AbsoluteFill>
      {qs.map((q, k) => {
        const at = T(0) + k * 5;
        const [x, y, r] = pos[k % pos.length];
        return (
          <Pop key={k} f={f} at={at} s={0.4} y={0} style={{position: 'absolute', left: x + Math.sin(f / 30 + k) * 16, top: y + Math.cos(f / 26 + k * 2) * 14, transform: undefined}}>
            <div style={{transform: `rotate(${r + Math.sin(f / 35 + k) * 3}deg)`, opacity: 0.9}}>
              <Chip tone={tone} size={32}>
                <span style={{color: tone.accentSolid, fontWeight: 800}}>?</span>
                {q}
              </Chip>
            </div>
          </Pop>
        );
      })}
      <Center style={{paddingBottom: 110}}>
        <LinesBlock {...sp} lines={p.lines} size={100} />
      </Center>
    </AbsoluteFill>
  );
};

/* ================= The 5-step structure (recurring hero graphic) ================= */
export const STEPS = [
  {icon: 'book', t: 'Story', d: 'Write the story'},
  {icon: 'user', t: 'Characters', d: 'Make the characters & objects'},
  {icon: 'film', t: 'Animate', d: 'Story into the game. Animate. Playable.'},
  {icon: 'bug', t: 'Bug fix', d: 'Fix every bug'},
  {icon: 'rocket', t: 'Advance', d: 'Make it more advanced'},
];
export const Steps: React.FC<SP> = ({f, tone, T, p}) => {
  const build = p.mode === 'build';
  const at: number[] = build ? p.at : [0, 0, 0, 0, 0].map((_, k) => -30 + k * 3);
  const dAt: number[] = build ? p.dAt : [];
  const allAt = build ? T(p.allAt) : 1e9;
  const doneAt = build ? 1e9 : T(p.doneAt ?? 0.25);
  const focusAt = build ? 1e9 : T(p.focusAt ?? 0.7);
  const tw = 296;
  const gap = 34;
  const total = 5 * tw + 4 * gap;
  let active = -1;
  if (build) at.forEach((c, k) => (f >= T(c) ? (active = k) : 0));
  const firstAt = build ? T(at[0]) : -30;
  const lastAt = build ? T(at[4]) : 0;
  const line = build ? a(f, firstAt, Math.max(lastAt - firstAt, 10), 0, 1, E.inOut) : 1;
  // camera: drifts towards the step being explained, pulls back for the full plan
  const cx = (k: number) => k * (tw + gap) + tw / 2 - total / 2;
  let camX = 0;
  let camZ = 0;
  if (build) {
    at.forEach((c, k) => {
      const pk = a(f, T(c) - 4, 28, 0, 1, E.inOut);
      camX += (cx(k) - camX) * pk;
      camZ = Math.max(camZ, pk);
    });
    const back = a(f, allAt - 8, 30, 0, 1, E.inOut);
    camX *= 1 - back;
    camZ *= 1 - back;
  }
  return (
    <Center style={{paddingBottom: 100, transform: `scale(${1 + 0.04 * camZ}) translateX(${-camX * 0.12}px)`, transformOrigin: '50% 46%'}} gap={44}>
      <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 16}}>
        <Pop f={f} at={build ? T(0) - 3 : 0} w="light">
          <Chip tone={tone} size={24} mono>
            {p.kicker ?? 'THE STRUCTURE'}
          </Chip>
        </Pop>
        <Words text={p.title} f={f} at={build ? T(0) : 2} stagger={3} size={76} tone={tone} />
      </div>
      <div style={{position: 'relative', width: total, height: 330}}>
        <div style={{position: 'absolute', left: tw / 2, width: total - tw, top: 108, height: 5, borderRadius: 4, background: tone.faint, opacity: build ? a(f, 6, 14, 0, 1) : 1}} />
        <div style={{position: 'absolute', left: tw / 2, width: (total - tw) * line, top: 108, height: 5, borderRadius: 4, backgroundImage: tone.accent, opacity: 0.85}} />
        {build
          ? STEPS.map((s, k) => (
              <div key={`g${k}`} style={{position: 'absolute', left: k * (tw + gap), top: 0, width: tw, height: 316}}>
                <Ghost f={f} tone={tone} until={T(at[k])} from={8 + k * 4} r={40} style={{fontSize: 70}}>
                  0{k + 1}
                </Ghost>
              </div>
            ))
          : null}
        {STEPS.map((s, k) => {
          const st = build ? T(at[k]) : at[k];
          const isDone = build ? false : k < p.done - 1 || (k === p.done - 1 && f >= doneAt);
          const focusK = build ? active : f >= focusAt && p.focus !== undefined ? p.focus - 1 : p.done - 1;
          const hot = build ? (f >= allAt ? a(f, allAt + k * 2, 8, 0, 1) : k === active ? a(f, st, 8) * (1 - a(f, k < 4 ? T(at[k + 1]) : allAt, 8, 0, 1)) : 0) : k === focusK ? a(f, p.focus !== undefined && f >= focusAt ? focusAt : 0, 10, 0, 1) : 0;
          const tick = !build && k === p.done - 1 ? a(f, doneAt, 14, 0, 1, E.back) : isDone ? 1 : 0;
          return (
            <Pop key={k} f={f} at={st} y={60} s={0.82} w="heavy" style={{position: 'absolute', left: k * (tw + gap), top: 0, width: tw}}>
              <div style={{position: 'relative', transform: `translateY(${-14 * hot}px) scale(${1 + 0.05 * hot})`}}>
                <GlowBorder f={f} tone={tone} r={40} o={hot} />
                <Glass tone={tone} r={40} pad="30px 20px 26px" shine={build ? (f < allAt ? a(f, st + 8, 30, 0, 1, E.inOut) : a(f, allAt + k * 4, 28, 0, 1, E.inOut)) : undefined} style={{boxShadow: `${tone.cardShadow}, 0 0 ${60 * hot}px -8px ${tone.accentSolid}`}}>
                  <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 18}}>
                    <div style={{position: 'relative'}}>
                      <IconDot n={s.icon} tone={tone} size={150} solid={build ? true : isDone || k === focusK} />
                      <div style={{position: 'absolute', right: -14, bottom: -10}}>
                        {!build && k === p.done - 1 ? <Pulse f={f} at={doneAt + 3} color="#12B76A" size={58} grow={2.6} dur={24} /> : null}
                        <Mark ok s={tick} size={58} />
                      </div>
                    </div>
                    <div style={{fontFamily: MONO, fontSize: 20, fontWeight: 600, color: tone.sub, letterSpacing: '0.1em'}}>STEP 0{k + 1}</div>
                    <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 40, color: tone.ink, letterSpacing: '-0.03em', marginTop: -8}}>{s.t}</div>
                  </div>
                </Glass>
              </div>
            </Pop>
          );
        })}
      </div>
      <div style={{height: 70, position: 'relative', width: 1500}}>
        {build
          ? STEPS.map((s, k) => {
              const s0 = T(dAt[k]);
              const s1 = k < 4 ? T(at[k + 1]) : allAt;
              const o = 1 - a(f, s1 - 4, 6, 0, 1);
              return f >= s0 - 2 && o > 0 ? (
                <div key={k} style={{position: 'absolute', inset: 0, opacity: o, transform: `translateX(${cx(k)}px)`}}>
                  <Words text={s.d} f={f} times={spread(s.d, s0, s0 + 22)} size={50} weight={600} tone={tone} style={{whiteSpace: 'nowrap'}} />
                </div>
              ) : null;
            })
          : null}
        {build && f >= allAt - 2 ? (
          <div style={{position: 'absolute', inset: 0}}>
            <Words text="^5_steps. That's the whole plan." f={f} at={allAt} stagger={3} size={50} weight={600} tone={tone} />
          </div>
        ) : null}
        {!build && p.note ? <Words text={p.note} f={f} at={T(p.noteAt ?? 0.3)} stagger={3} size={50} weight={600} tone={tone} /> : null}
      </div>
    </Center>
  );
};

/* ================= Chapter title ================= */
export const ChapterTitle: React.FC<SP> = ({f, tone, T, p}) => {
  const pr = a(f, 0, 30, 0, 1, E.out);
  return (
    <Center style={{paddingBottom: 60}}>
      <div
        style={{
          position: 'absolute',
          fontFamily: SANS,
          fontWeight: 800,
          fontSize: 760,
          letterSpacing: '-0.06em',
          lineHeight: 1,
          color: tone.dark ? 'rgba(255,255,255,0.07)' : 'rgba(60,20,120,0.07)',
          transform: `translateX(${(1 - pr) * 160 - f * 0.6}px) scale(${0.9 + 0.1 * pr})`,
          opacity: pr,
        }}
      >
        0{p.n}
      </div>
      <Pop f={f} at={2} w="light">
        <Chip tone={tone} size={28} solid mono>
          STEP {p.n} OF 5
        </Chip>
      </Pop>
      <Words text={p.title} f={f} at={6} stagger={4} size={150} tone={tone} style={{marginTop: 26}} />
      {p.sub ? <Words text={p.sub} f={f} at={T(p.subAt ?? 0.4)} stagger={3} size={46} weight={500} tone={tone} color={tone.sub} style={{marginTop: 18}} /> : null}
    </Center>
  );
};

/* ================= Repo + Ponytail ================= */
export const Repo: React.FC<SP> = ({f, tone, T}) => {
  const files = ['src/', 'assets/', 'README.md', 'package.json'];
  const drop = T(0.75);
  const dp = a(f, drop, 18, 0, 1, E.back);
  const shrink = a(f, T(1.5), 26, 0, 1, E.inOut);
  const noExtra = a(f, T(2.3), 12, 0, 1, E.back);
  const cred = a(f, T(3.3), 30, 0, 1, E.out);
  const Row: React.FC<{name: string; hot?: boolean}> = ({name, hot}) => (
    <div style={{display: 'flex', alignItems: 'center', gap: 16, padding: '13px 18px', borderRadius: 18, ...(hot ? {backgroundImage: tone.accent} : {}), color: hot ? tone.accentInk : tone.ink, fontFamily: MONO, fontSize: 28, fontWeight: hot ? 700 : 500}}>
      <Icon n={hot ? 'spark' : name.endsWith('/') ? 'layers' : 'code'} size={28} />
      {name}
      {hot ? <span style={{marginLeft: 'auto', fontSize: 20, fontWeight: 700}}>ADD FIRST</span> : null}
    </div>
  );
  return (
    <Center style={{paddingBottom: 110}}>
      <div style={{display: 'flex', gap: 60, alignItems: 'center'}}>
        <Pop f={f} at={T(0) - 2} x={-80} y={0} ease={E.out} dur={20}>
          <Glass tone={tone} r={44} pad="30px 30px 26px" style={{width: 660}}>
            <div style={{display: 'flex', alignItems: 'center', gap: 16, marginBottom: 20}}>
              <IconDot n="git" tone={tone} size={64} />
              <div>
                <div style={{fontFamily: MONO, fontSize: 20, color: tone.sub, letterSpacing: '0.06em'}}>REPOSITORY</div>
                <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 38, color: tone.ink, letterSpacing: '-0.02em'}}>my-game</div>
              </div>
            </div>
            <div style={{height: 76 * dp, overflow: 'hidden', opacity: a(f, drop, 6)}}>
              <div style={{transform: `translateY(${(1 - dp) * -60}px) scale(${0.9 + 0.1 * dp})`, boxShadow: `0 0 40px -6px ${tone.accentSolid}`, borderRadius: 18, marginBottom: 10}}>
                <Row name="ponytail" hot />
              </div>
            </div>
            {files.map((n, k) => (
              <div key={k} style={{opacity: a(f, T(0) + 6 + k * 3, 8), transform: `translateX(${a(f, T(0) + 6 + k * 3, 12, 30, 0)}px)`}}>
                <Row name={n} />
              </div>
            ))}
          </Glass>
        </Pop>
        <div style={{display: 'flex', flexDirection: 'column', gap: 24, width: 780}}>
          <Words text="Put *Ponytail in ~first" f={f} at={T(0.5)} stagger={4} size={76} tone={tone} align="left" />
          <Pop f={f} at={T(1.25)} x={70} y={0} ease={E.out}>
            <Glass tone={tone} r={30} pad="22px 28px">
              <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: SANS, fontWeight: 700, fontSize: 34, color: tone.ink, marginBottom: 14}}>
                <span>Code size</span>
                <span style={{fontFamily: MONO, fontSize: 24, color: tone.sub}}>smaller</span>
              </div>
              <div style={{height: 22, borderRadius: 12, background: tone.faint}}>
                <div style={{height: '100%', width: `${100 - shrink * 58}%`, borderRadius: 12, backgroundImage: tone.accent}} />
              </div>
            </Glass>
          </Pop>
          <Pop f={f} at={T(2)} x={70} y={0} ease={E.out}>
            <Glass tone={tone} r={30} pad="22px 28px">
              <div style={{display: 'flex', alignItems: 'center', gap: 20}}>
                <Mark ok={false} s={noExtra} size={56} />
                <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 34, color: tone.ink}}>No useless extra code</div>
              </div>
            </Glass>
          </Pop>
          <Pop f={f} at={T(3)} x={70} y={0} ease={E.out}>
            <Glass tone={tone} r={30} pad="22px 28px">
              <div style={{display: 'flex', alignItems: 'center', gap: 20}}>
                <IconDot n="cash" tone={tone} size={56} />
                <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 34, color: tone.ink, flex: 1}}>Credits saved</div>
                <div style={{display: 'flex', gap: 7}}>
                  {[0, 1, 2, 3, 4, 5, 6, 7].map((k) => (
                    <div key={k} style={{width: 16, height: 34, borderRadius: 6, ...(k < cred * 8 ? {backgroundImage: tone.accent} : {background: tone.faint})}} />
                  ))}
                </div>
              </div>
            </Glass>
          </Pop>
        </div>
      </div>
    </Center>
  );
};

/* ================= Stickman ================= */
const knee = (hx: number, hy: number, fx: number, fy: number, l1: number, l2: number, dir = 1) => {
  const dx = fx - hx, dy = fy - hy;
  const d = Math.min(Math.hypot(dx, dy), l1 + l2 - 0.01);
  const aa = Math.atan2(dy, dx);
  const c = Math.acos(Math.max(-1, Math.min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))));
  return [hx + Math.cos(aa - c * dir) * l1, hy + Math.sin(aa - c * dir) * l1];
};
export const Stick: React.FC<{x: number; ground: number; u: number; color: string; mode?: 'lunge' | 'stand' | 'broken' | 'walk'; s?: number; w?: number}> = ({x, ground, u, color, mode = 'stand', s = 1, w = 9}) => {
  const L = 62 * s;
  const tri = (v: number) => (v < 0.5 ? 1 - 4 * v : -3 + 4 * v);
  const S = mode === 'lunge' ? 78 * s : mode === 'walk' ? 34 * s : 12 * s;
  const dip = mode === 'lunge' ? 58 * s : mode === 'walk' ? 4 * s : 0;
  const lean = mode === 'broken' ? 0.62 : mode === 'lunge' ? 0.02 : 0.05;
  const moving = mode === 'lunge' || mode === 'walk';
  const uu = moving ? u % 1 : 0.12;
  const hipY = ground - 2 * L + 6 * s + dip * Math.abs(tri(uu)) ** 1.5;
  const hipX = x;
  const feet = [0, 0.5].map((off) => {
    const v = (uu + off) % 1;
    const fx = hipX + S * tri(v);
    const lift = moving && v >= 0.5 ? Math.sin(((v - 0.5) / 0.5) * Math.PI) * 26 * s : 0;
    return [fx, ground - lift];
  });
  const sx = hipX + Math.sin(lean) * 90 * s;
  const sy = hipY - Math.cos(lean) * 90 * s;
  const hx = sx + Math.sin(lean) * 34 * s;
  const hy = sy - Math.cos(lean) * 34 * s;
  const armSwing = mode === 'broken' ? 0 : moving ? tri(uu) * 0.7 : 0.15;
  const arm = (sgn: number) => {
    if (mode === 'broken') return `M${sx} ${sy} L${sx + sgn * 78 * s} ${sy + 6 * s}`;
    const ex = sx + Math.sin(sgn * armSwing) * 44 * s;
    const ey = sy + Math.cos(sgn * armSwing) * 44 * s;
    const hx2 = ex + Math.sin(sgn * armSwing + 0.5) * 40 * s;
    const hy2 = ey + Math.cos(sgn * armSwing + 0.5) * 40 * s;
    return `M${sx} ${sy} L${ex} ${ey} L${hx2} ${hy2}`;
  };
  return (
    <g stroke={color} strokeWidth={w * s} strokeLinecap="round" strokeLinejoin="round" fill="none">
      {feet.map(([fx, fy], k) => {
        const [kx, ky] = knee(hipX, hipY, fx, fy, L, L, 1);
        return <path key={k} d={`M${hipX} ${hipY} L${kx} ${ky} L${fx} ${fy} l${14 * s} 0`} opacity={k ? 0.6 : 1} />;
      })}
      <path d={`M${hipX} ${hipY} L${sx} ${sy}`} />
      <path d={arm(1)} />
      <path d={arm(-1)} opacity={0.6} />
      <circle cx={hx} cy={hy - 6 * s} r={24 * s} fill={color} stroke="none" />
    </g>
  );
};

/* ================= Blockout: stickmen + box houses ================= */
export const Blockout: React.FC<SP> = ({f, tone, T}) => {
  const ink = tone.ink;
  const boxes = [
    [150, 250, 230], [420, 170, 420], [640, 300, 190], [1020, 220, 520], [1290, 330, 250], [1660, 190, 380],
  ];
  const bAt = T(0.72);
  const g = 640;
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: 0, right: 0, top: 112, display: 'flex', justifyContent: 'center'}}>
        <Words text="First, a *puppet version of the game" f={f} at={T(0) - 4} stagger={3} size={66} tone={tone} />
      </div>
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
        <line x1={90} y1={g + 190} x2={90 + 1740 * a(f, T(0), 30, 0, 1, E.inOut)} y2={g + 190} stroke={ink} strokeWidth={5} strokeLinecap="round" opacity={0.55} />
        {boxes.map(([x, w, h], k) => {
          const pp = a(f, bAt + k * 5, 18, 0, 1, E.back);
          return (
            <g key={k} opacity={a(f, bAt + k * 5, 6)}>
              <rect x={x} y={g + 190 - h * pp} width={w} height={h * pp} rx={6} fill={tone.dark ? 'rgba(255,255,255,0.10)' : 'rgba(255,255,255,0.55)'} stroke={ink} strokeWidth={4} strokeOpacity={0.6} />
              {h > 300 ? [0, 1, 2].map((r) => <rect key={r} x={x + 26} y={g + 190 - h * pp + 34 + r * 96} width={w - 52} height={44} rx={4} fill="none" stroke={ink} strokeOpacity={0.22 * pp} strokeWidth={3} />) : <rect x={x + w / 2 - 26} y={g + 190 - 78 * pp} width={52} height={78 * pp} fill="none" stroke={ink} strokeOpacity={0.3} strokeWidth={3} />}
            </g>
          );
        })}
        {[[330, 0], [930, 0.35], [1560, 0.6]].map(([x, o], k) => {
          const at = T(0.35) + k * 7;
          const walk = f / 34 + (o as number);
          return (
            <g key={k} opacity={a(f, at, 8)} transform={`translate(${Math.sin(f / 60 + k) * 30},${a(f, at, 14, 40, 0)})`}>
              <Stick x={x as number} ground={g + 186} u={walk} color={k === 1 ? tone.accentSolid : ink} mode="walk" s={1.15} />
            </g>
          );
        })}
      </svg>
      <Pop f={f} at={T(0.5)} style={{position: 'absolute', left: 240, top: 300}}>
        <Chip tone={tone} size={28}>
          <Icon n="user" size={28} />
          stickman = character
        </Chip>
      </Pop>
      <Pop f={f} at={T(0.95)} style={{position: 'absolute', left: 1130, top: 232}}>
        <Chip tone={tone} size={28}>
          <Icon n="cube" size={28} />
          box = house / building
        </Chip>
      </Pop>
    </AbsoluteFill>
  );
};

/* ================= Bug demo: lunge walk / broken posture ================= */
export const BugDemo: React.FC<SP> = ({f, tone, T, p}) => {
  const ink = tone.ink;
  const lunge = p.kind === 'lunge';
  const at = T(p.demoAt ?? 0.4);
  const u = Math.max(0, f - at) / (lunge ? 40 : 30);
  const x0 = 330;
  const x = lunge ? x0 + u * 4 * 78 * 1.25 * 0.5 : x0 + Math.max(0, f - at) * 3.2 + Math.sin(f * 1.9) * 5;
  const W = 1180;
  return (
    <Center style={{paddingBottom: 110}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 70}}>
        <div style={{width: 520, display: 'flex', flexDirection: 'column', gap: 22}}>
          <Pop f={f} at={T(0) - 2} x={-40} y={0}>
            <Chip tone={tone} size={26} mono style={{background: RED, color: '#fff', border: 'none'}}>
              <Icon n="bug" size={26} />
              BUG 0{p.n}
            </Chip>
          </Pop>
          <Words text={p.title} f={f} at={T(0) + 2} stagger={4} size={86} tone={tone} align="left" />
          {(p.notes as [string, number][]).map(([t, c], k) => (
            <Words key={k} text={t} f={f} times={spread(t, T(c), T(c) + 26)} size={40} weight={500} tone={tone} color={tone.sub} align="left" />
          ))}
        </div>
        <Pop f={f} at={T(0)} x={80} y={0} ease={E.out} dur={22}>
          <Glass tone={tone} r={44} pad={14}>
            <div style={{width: W - 380, height: 520, borderRadius: 30, overflow: 'hidden', position: 'relative', background: tone.dark ? 'rgba(0,0,0,0.35)' : 'linear-gradient(180deg,#eef 0%,#dcd6f5 100%)'}}>
              <svg width={W - 380} height={520} style={{position: 'absolute', inset: 0}}>
                {[0, 1, 2, 3, 4, 5, 6, 7, 8].map((k) => {
                  const gx = ((k * 140 - (f * 3) % 140) + 1400) % 1260 - 140;
                  return <line key={k} x1={gx} y1={430} x2={gx - 60} y2={520} stroke={ink} strokeOpacity={0.13} strokeWidth={3} />;
                })}
                <line x1={0} y1={430} x2={W} y2={430} stroke={ink} strokeOpacity={0.4} strokeWidth={4} />
                <rect x={560 - ((f * 1.5) % 900)} y={250} width={150} height={180} rx={6} fill="none" stroke={ink} strokeOpacity={0.16} strokeWidth={3} />
                <rect x={1000 - ((f * 1.5) % 900)} y={160} width={130} height={270} rx={6} fill="none" stroke={ink} strokeOpacity={0.16} strokeWidth={3} />
                <Stick x={((x - 200) % 620) + 130} ground={426} u={u} color={ink} mode={lunge ? 'lunge' : 'broken'} s={1.5} />
              </svg>
              <div style={{position: 'absolute', left: 18, top: 16, fontFamily: MONO, fontSize: 20, fontWeight: 600, color: tone.sub, letterSpacing: '0.06em'}}>GAME VIEW · recreated</div>
            </div>
          </Glass>
        </Pop>
      </div>
    </Center>
  );
};

/* ================= Cube -> curve ================= */
export const CubeCurve: React.FC<SP> = ({f, tone, T, p}) => {
  const m = a(f, T(p.morphAt ?? 0.5), 34, 0, 1, E.inOut);
  const shapes = [
    {w: 250, h: 250, r: 125},
    {w: 380, h: 170, r: 85},
    {w: 190, h: 330, r: 95},
  ];
  return (
    <Center style={{paddingBottom: 110}} gap={46}>
      <Words text={p.title} f={f} at={T(0) - 4} stagger={3} size={76} tone={tone} />
      <div style={{display: 'flex', alignItems: 'flex-end', gap: 80, height: 350}}>
        {shapes.map((s, k) => {
          const mk = a(f, T(p.morphAt ?? 0.5) + k * 6, 30, 0, 1, E.inOut);
          return (
            <Pop key={k} f={f} at={T(0) + k * 4} y={60}>
              <div
                style={{
                  width: s.w,
                  height: s.h,
                  borderRadius: 4 + (s.r * 0.62 - 4) * mk,
                  backgroundImage: tone.accent,
                  boxShadow: `inset 0 ${3 + 10 * mk}px ${6 + 30 * mk}px rgba(255,255,255,${0.25 + 0.4 * mk}), inset 0 -${20 * mk}px ${40 * mk}px rgba(60,0,90,0.35), 0 30px 60px -18px ${tone.accentSolid}`,
                  transform: `rotate(${(1 - mk) * 0}deg) translateY(${Math.sin(f / 22 + k) * 6 * mk}px)`,
                }}
              />
            </Pop>
          );
        })}
      </div>
      <div style={{display: 'flex', gap: 26, alignItems: 'center'}}>
        <div style={{opacity: 1 - 0.6 * m}}>
          <Chip tone={tone} size={30} mono>
            <span style={{textDecoration: m > 0.5 ? 'line-through' : 'none'}}>CUBE OBJECTS</span>
          </Chip>
        </div>
        <Icon n="arrow" size={44} color={tone.ink} />
        <div style={{transform: `scale(${0.9 + 0.1 * m})`, opacity: 0.4 + 0.6 * m}}>
          <Chip tone={tone} size={30} mono solid>
            CURVED OBJECTS
          </Chip>
        </div>
        {p.warn ? (
          <Pop f={f} at={T(p.warn)} s={0.5} y={0}>
            <Chip tone={tone} size={30} mono style={{background: RED, color: '#fff', border: 'none'}}>
              <Icon n="warn" size={30} />
              NEW PROBLEMS
            </Chip>
          </Pop>
        ) : null}
      </div>
    </Center>
  );
};

/* ================= Chapters: all at once vs one at a time ================= */
export const Chapters: React.FC<SP> = ({f, tone, T}) => {
  const tA = T(0.55), tBug = T(1.1), tB = T(2), tOne = T(3);
  const span = Math.max(T(3.85) - tOne, 30);
  const phaseB = a(f, tB - 6, 12, 0, 1);
  const shake = f > tBug && f < tB ? Math.sin(f * 2.1) * 7 * (1 - phaseB) : 0;
  const red = a(f, tBug, 10, 0, 1) * (1 - phaseB);
  const tw = 132, gap = 16, total = 10 * tw + 9 * gap;
  return (
    <Center style={{paddingBottom: 110}}>
      <div style={{position: 'relative', width: total, height: 640}}>
        <div style={{position: 'absolute', left: 0, right: 0, top: 0, display: 'flex', justifyContent: 'center'}}>
          <div style={{position: 'absolute', opacity: 1 - phaseB}}>
            <Words text="All chapters at once = ^bugs" f={f} at={T(0) - 2} stagger={3} size={64} tone={tone} />
          </div>
          <div style={{position: 'absolute', opacity: phaseB}}>
            <Words text="^10_chapters. One at a time." f={f} at={tB} stagger={3} size={64} tone={tone} />
          </div>
        </div>
        {Array.from({length: 10}, (_, k) => {
          const fly = a(f, tA + k * 1.5, 22, 0, 1, E.inOut) * (1 - a(f, tB - 6, 14, 0, 1, E.inOut));
          const x0 = k * (tw + gap), y0 = 130;
          const x1 = total / 2 - tw / 2 + (k - 4.5) * 9, y1 = 400;
          const ok = a(f, tOne + (k * span) / 10, 10, 0, 1, E.back);
          return (
            <div key={k} style={{position: 'absolute', left: x0 + (x1 - x0) * fly, top: y0 + (y1 - y0) * fly, width: tw, transform: `scale(${1 - 0.45 * fly}) rotate(${fly * (k - 4.5) * 5}deg)`, opacity: a(f, T(0) + k * 2, 8) * (1 - fly * 0.35), zIndex: 2}}>
              <Glass tone={tone} r={24} pad="16px 8px" style={{boxShadow: `${tone.cardShadow}, 0 0 0 ${3 * ok}px #2ED48A`}}>
                <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6}}>
                  <div style={{fontFamily: MONO, fontSize: 16, fontWeight: 600, color: tone.sub, letterSpacing: '0.06em'}}>CHAPTER</div>
                  <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 54, color: tone.ink, letterSpacing: '-0.04em', lineHeight: 1}}>{k + 1}</div>
                  <div style={{height: 34}}>
                    <Mark ok s={ok} size={34} />
                  </div>
                </div>
              </Glass>
            </div>
          );
        })}
        <div style={{position: 'absolute', left: total / 2 - 230, top: 400, width: 460, transform: `translateX(${shake}px)`}}>
          <Pop f={f} at={T(0) + 4} y={60}>
            <Glass tone={tone} r={40} pad="26px 30px" style={{boxShadow: `${tone.cardShadow}, 0 0 0 ${4 * red}px #FF3B5C, 0 0 ${70 * red}px -6px #FF3B5C`}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 20}}>
                <IconDot n="spark" tone={tone} size={84} />
                <div>
                  <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 44, color: tone.ink, letterSpacing: '-0.03em'}}>Claude</div>
                  <div style={{fontFamily: MONO, fontSize: 22, fontWeight: 600, color: red > 0.5 ? '#FF3B5C' : tone.sub}}>{red > 0.5 ? "can't read it all" : phaseB > 0.5 ? 'one chapter at a time' : 'reading…'}</div>
                </div>
              </div>
            </Glass>
          </Pop>
        </div>
        {[[-300, 30], [300, 0], [-380, 150], [370, 140], [-170, 190], [180, 200], [0, 230]].map(([dx, dy], k) => {
          const bp = a(f, tBug + k * 3, 12, 0, 1, E.back) * (1 - phaseB);
          return (
            <div key={k} style={{position: 'absolute', left: total / 2 + dx - 36, top: 400 + dy + Math.sin(f / 5 + k) * 5, transform: `scale(${bp}) rotate(${Math.sin(f / 7 + k) * 14}deg)`, zIndex: 3}}>
              <IconDot n="bug" tone={tone} size={72} color={RED} />
            </div>
          );
        })}
      </div>
    </Center>
  );
};

/* ================= Days ================= */
export const Days: React.FC<SP> = ({f, tone, T, p}) => {
  const at = T(p.at ?? 0);
  const n: number = p.total;
  const t0 = Math.min(at, T(0) + 4);
  const lead = at - t0 > 24; // room to count up before the number is spoken
  const fa = (k: number) => (lead ? t0 + 10 + (k * (at - 4 - (t0 + 10))) / n : at + 10 + k * (p.step ?? 6));
  let shown = 0;
  for (let k = 0; k < p.filled; k++) if (f >= fa(k)) shown = k + 1;
  const hit = a(f, at - 1, 5, 0, 1, E.out) * (1 - a(f, at + 4, 14, 0, 1, E.out));
  const big = f >= at || !lead ? p.big : String(Math.max(shown, 1));
  return (
    <Center style={{paddingBottom: 110}} gap={30}>
      {p.kicker ? (
        <Pop f={f} at={t0 - 4} w="light">
          <Chip tone={tone} size={26} mono>
            {p.kicker}
          </Chip>
        </Pop>
      ) : null}
      <Pop f={f} at={lead ? t0 + 8 : at} s={0.7} dur={18} style={{position: 'relative'}}>
        <Pulse f={f} at={at} color={tone.accentSolid} size={360} grow={2.2} dur={30} />
        <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 280, lineHeight: 1, letterSpacing: '-0.05em', fontVariantNumeric: 'tabular-nums', backgroundImage: tone.accent, WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', padding: '0 20px', opacity: f >= at || !lead ? 1 : 0.42, transform: `scale(${1 + hit * 0.08})`}}>{big}</div>
      </Pop>
      <Words text={p.label} f={f} at={at + 8} stagger={3} size={66} tone={tone} />
      <div style={{display: 'flex', gap: 16, marginTop: 14}}>
        {Array.from({length: n}, (_, k) => {
          const fill = a(f, fa(k), 10, 0, 1, E.back);
          const on = k < p.filled;
          return (
            <div key={k} style={{width: 108, height: 84, borderRadius: 26, background: tone.chipFill, border: `1.5px solid ${tone.cardBorder}`, position: 'relative', overflow: 'hidden', opacity: a(f, t0 + k * 2, 8)}}>
              {on ? <div style={{position: 'absolute', inset: 0, backgroundImage: tone.accent, transform: `scale(${fill})`, borderRadius: 24, opacity: k === p.filled - 1 && p.half ? 0.55 : 1}} /> : null}
              <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: MONO, fontWeight: 700, fontSize: 22, color: on && fill > 0.5 ? tone.accentInk : tone.sub}}>DAY {k + 1}</div>
            </div>
          );
        })}
      </div>
    </Center>
  );
};

/* ================= Bug swarm over the build ================= */
export const BugSwarm: React.FC<SP> = ({f, tone, T, p}) => {
  const pts = [[-470, -180], [430, -210], [-520, 90], [500, 60], [-260, 250], [280, 260], [-60, -205], [-110, 30], [170, -60], [-330, -40], [360, 190], [60, 180]];
  const at = T(p.at ?? 1);
  return (
    <Center style={{paddingBottom: 110}} gap={34}>
      <Words text={p.title} f={f} at={T(0) - 3} stagger={3} size={70} tone={tone} />
      <div style={{position: 'relative'}}>
        <Framed f={f} at={T(0)} tone={tone} id={p.asset} w={820} h={440} tilt={0} />
        {pts.map(([dx, dy], k) => {
          const bp = a(f, at + k * 3.2, 12, 0, 1, E.back);
          return (
            <div key={k} style={{position: 'absolute', left: 424 + dx - 38 + Math.sin(f / 9 + k * 2) * 12, top: 234 + dy - 38 + Math.cos(f / 8 + k) * 10, transform: `scale(${bp * (0.8 + (k % 3) * 0.18)}) rotate(${Math.sin(f / 6 + k) * 16}deg)`}}>
              <IconDot n="bug" tone={tone} size={76} color={RED} />
            </div>
          );
        })}
      </div>
    </Center>
  );
};

/* ================= Loop: research -> fix -> new mistake ================= */
export const Loop: React.FC<SP> = ({f, tone, T, p}) => {
  const nodes: [string, string][] = p.nodes;
  const R = 250;
  const turn = Math.max(0, f - T(0.3)) / (p.period ?? 70);
  const cur = Math.floor(turn * 3) % 3;
  const ang = turn * 360;
  return (
    <Center style={{paddingBottom: 110}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 110}}>
        <div style={{position: 'relative', width: 2 * R + 220, height: 2 * R + 160}}>
          <svg width={2 * R + 220} height={2 * R + 160} style={{position: 'absolute', inset: 0}}>
            <circle cx={R + 110} cy={R + 80} r={R} fill="none" stroke={tone.faint} strokeWidth={5} strokeDasharray="4 16" strokeLinecap="round" />
            <circle cx={R + 110} cy={R + 80} r={R} fill="none" stroke={tone.accentSolid} strokeWidth={7} strokeLinecap="round" strokeDasharray={`${R * 1.3} ${R * 2 * Math.PI}`} transform={`rotate(${ang - 90} ${R + 110} ${R + 80})`} opacity={a(f, T(0.3), 10)} />
          </svg>
          {nodes.map(([ic, t], k) => {
            const th = (-90 + k * 120) * (Math.PI / 180);
            const hot = cur === k && f > T(0.3) ? 1 : 0;
            return (
              <Pop key={k} f={f} at={T(0) + k * 6} s={0.5} y={0} style={{position: 'absolute', left: R + 110 + Math.cos(th) * R - 130, top: R + 80 + Math.sin(th) * R - 62, width: 260}}>
                <Glass tone={tone} r={30} pad="16px 18px" style={{boxShadow: `${tone.cardShadow}, 0 0 0 ${3 * hot}px ${tone.accentSolid}`, transform: `scale(${1 + 0.07 * hot})`}}>
                  <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
                    <IconDot n={ic} tone={tone} size={60} solid={!!hot} color={ic === 'warn' ? RED : undefined} />
                    <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 30, color: tone.ink, letterSpacing: '-0.02em', lineHeight: 1.1}}>{t}</div>
                  </div>
                </Glass>
              </Pop>
            );
          })}
        </div>
        <div style={{width: 640}}>
          <LinesBlock f={f} dur={0} tone={tone} T={T} p={{}} lines={p.lines} size={80} align="left" maxW={640} />
        </div>
      </div>
    </Center>
  );
};

/* ================= Notebook + phone ================= */
export const Notebook: React.FC<SP> = ({f, tone, T, p}) => {
  const n: number = p.count ?? 5;
  const at = T(p.at ?? 0.5);
  const per = p.per ?? 14;
  return (
    <Center style={{paddingBottom: 110}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 70}}>
        <Pop f={f} at={T(0) - 2} x={-80} y={0} rot={-6} ease={E.out} dur={22}>
          <div style={{width: 560, height: 640, borderRadius: 26, background: 'linear-gradient(180deg,#FFFDF6,#F4EEDD)', boxShadow: '0 50px 90px -24px rgba(0,0,0,0.5), inset 0 2px 0 #fff', transform: 'rotate(-3deg)', padding: '34px 40px 30px 70px', boxSizing: 'border-box', position: 'relative'}}>
            <div style={{position: 'absolute', left: 46, top: 0, bottom: 0, width: 3, background: 'rgba(255,90,120,0.45)'}} />
            {[0, 1, 2, 3, 4, 5, 6, 7].map((k) => (
              <div key={k} style={{position: 'absolute', left: 16, top: 50 + k * 74, width: 18, height: 18, borderRadius: 9, background: '#d9d2bf'}} />
            ))}
            <div style={{fontFamily: HAND, fontSize: 60, fontWeight: 700, color: '#2a1b4a', lineHeight: 1}}>Bug list</div>
            <svg width={450} height={500} style={{marginTop: 8}}>
              {Array.from({length: n}, (_, k) => {
                const d = a(f, at + k * per, per + 6, 0, 1, E.inOut);
                const y = 44 + k * (430 / Math.max(n, 6));
                const wv = 240 + ((k * 73) % 150);
                return (
                  <g key={k}>
                    <text x={0} y={y + 8} fontFamily={HAND} fontSize={38} fontWeight={700} fill="#E0355A" opacity={a(f, at + k * per, 4)}>
                      {k + 1}.
                    </text>
                    <path d={`M46 ${y} q 18 -16 36 0 t 36 0 t 36 0 t 36 0 t 36 0 t 36 0 t 36 0 t 36 0 t 36 0 t 36 0`} fill="none" stroke="#2a1b4a" strokeWidth={4} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - d * (wv / 400)} />
                    {[...Array(9)].map((_, j) => (
                      <line key={j} x1={0} x2={450} y1={y + 16} y2={y + 16} stroke="rgba(60,90,200,0.14)" strokeWidth={2} />
                    ))}
                  </g>
                );
              })}
            </svg>
          </div>
        </Pop>
        <div style={{display: 'flex', flexDirection: 'column', gap: 34, width: 860}}>
          <LinesBlock f={f} dur={0} tone={tone} T={T} p={{}} lines={p.lines} size={78} align="left" maxW={860} />
          {p.phone ? (
            <Pop f={f} at={T(p.phone)} y={60} dur={22}>
              <Phone tone={tone} f={f} id="A01" w={700} />
            </Pop>
          ) : null}
        </div>
      </div>
    </Center>
  );
};

/* ================= Phone lag ================= */
export const PhoneLag: React.FC<SP> = ({f, tone, T}) => {
  const load = a(f, T(0.15), T(0.95) - T(0.15), 18, 97, E.inOut);
  const fpsT = a(f, T(0.9), T(2.2) - T(0.9), 60, 9, E.inOut);
  const fps = Math.round(Math.round(fpsT / 3) * 3 + (f % 9 < 3 ? 1 : 0));
  const lagOn = f > T(1);
  const step = lagOn ? Math.floor(f / 7) * 7 : f; // stepped time = stutter
  const jx = Math.sin(step / 11) * 60;
  const hot = load > 80 ? (load - 80) / 17 : 0;
  return (
    <Center style={{paddingBottom: 110}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 70}}>
        <Pop f={f} at={T(0) - 2} x={-70} y={0} ease={E.out} dur={22}>
          <Phone tone={tone} f={step} id="A01" w={900} jx={jx}>
            <div style={{position: 'absolute', inset: 0, background: `rgba(255,30,60,${0.22 * hot * (lagOn && f % 14 < 7 ? 1 : 0.5)})`}} />
            <div style={{position: 'absolute', left: 30, top: 18, padding: '6px 16px', borderRadius: 14, background: 'rgba(8,4,20,0.78)', fontFamily: MONO, fontWeight: 700, fontSize: 30, color: fps < 25 ? '#FF6B84' : '#7CFFB2'}}>{fps} FPS</div>
            {lagOn ? (
              <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: a(f, T(2), 8)}}>
                <div style={{width: 92, height: 92, borderRadius: 46, border: '8px solid rgba(255,255,255,0.25)', borderTopColor: '#fff', transform: `rotate(${step * 14}deg)`}} />
              </div>
            ) : null}
          </Phone>
        </Pop>
        <div style={{display: 'flex', flexDirection: 'column', gap: 24, width: 640}}>
          <Words text="Too *heavy for mobile" f={f} at={T(0)} stagger={4} size={76} tone={tone} align="left" />
          <Pop f={f} at={T(0) + 8} x={60} y={0} ease={E.out}>
            <Glass tone={tone} r={32} pad="24px 28px">
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 14}}>
                <div style={{fontFamily: MONO, fontSize: 24, fontWeight: 600, color: tone.sub, letterSpacing: '0.08em'}}>GAME LOAD</div>
                <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 60, color: hot > 0.3 ? '#FF4D6A' : tone.ink, fontVariantNumeric: 'tabular-nums', letterSpacing: '-0.03em'}}>{Math.round(load)}%</div>
              </div>
              <div style={{height: 26, borderRadius: 14, background: tone.faint, overflow: 'hidden'}}>
                <div style={{height: '100%', width: `${load}%`, borderRadius: 14, background: hot > 0.3 ? RED : tone.accent}} />
              </div>
            </Glass>
          </Pop>
          <div style={{display: 'flex', gap: 18}}>
            <Pop f={f} at={T(1) + 2} s={0.5} y={0}>
              <Chip tone={tone} size={30} mono style={{background: RED, color: '#fff', border: 'none'}}>
                <Icon n="x" size={30} w={3} />
                CAN'T RUN SMOOTH
              </Chip>
            </Pop>
            <Pop f={f} at={T(2) + 2} s={0.5} y={0}>
              <Chip tone={tone} size={30} mono>
                <Icon n="clock" size={30} />
                LAG
              </Chip>
            </Pop>
          </div>
        </div>
      </div>
    </Center>
  );
};

/* ================= Security shield ================= */
export const Security: React.FC<SP> = ({f, tone, T, p}) => {
  const d = a(f, T(p.shieldAt ?? 0.55), 34, 0, 1, E.inOut);
  const lock = a(f, T(p.shieldAt ?? 0.55) + 22, 14, 0, 1, E.back);
  const items: [string, string, number][] = p.items;
  return (
    <Center style={{paddingBottom: 110}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 90}}>
        <div style={{display: 'flex', flexDirection: 'column', gap: 22, width: 800}}>
          <Pop f={f} at={T(0) - 2} x={-40} y={0}>
            <Chip tone={tone} size={26} mono solid>
              <Icon n="spark" size={26} />
              {p.kicker}
            </Chip>
          </Pop>
          <LinesBlock f={f} dur={0} tone={tone} T={T} p={{}} lines={p.lines} size={82} align="left" maxW={800} />
          <div style={{display: 'flex', gap: 16, marginTop: 8}}>
            {items.map(([ic, t, c], k) => (
              <Pop key={k} f={f} at={T(c)} s={0.6} y={20}>
                <Chip tone={tone} size={30}>
                  <Icon n={ic} size={30} />
                  {t}
                </Chip>
              </Pop>
            ))}
          </div>
        </div>
        <div style={{position: 'relative', width: 460, height: 520}}>
          <div style={{position: 'absolute', inset: -40, borderRadius: '50%', background: `radial-gradient(circle, ${tone.accentSolid}55 0%, transparent 65%)`, opacity: lock, transform: `scale(${0.8 + 0.2 * lock + Math.sin(f / 14) * 0.03})`}} />
          <svg width={460} height={520} viewBox="0 0 24 27" style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
            <defs>
              <linearGradient id="shg" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0" stopColor="#FF5FA8" />
                <stop offset="1" stopColor="#FFC14D" />
              </linearGradient>
            </defs>
            <path d="M12 2l9 3.4v7.2c0 5.4-3.7 9.6-9 11.2-5.300-1.600-9-5.800-9-11.200V5.400L12 2z" fill={tone.dark ? 'rgba(255,255,255,0.08)' : 'rgba(255,255,255,0.6)'} fillOpacity={d} stroke="url(#shg)" strokeWidth={0.7} strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - d} />
            <g transform={`translate(12 13.200) scale(${lock}) translate(-12 -13.200)`}>
              <rect x={8} y={12} width={8} height={6.400} rx={1.400} fill="url(#shg)" />
              <path d="M9.600 12v-2a2.400 2.400 0 014.800 0v2" fill="none" stroke="url(#shg)" strokeWidth={1.100} strokeLinecap="round" />
            </g>
          </svg>
        </div>
      </div>
    </Center>
  );
};

/* ================= Full-face talking head (used rarely, full frame) ================= */
export const Face: React.FC<SP> = ({f, dur, p}) => {
  const sc = 1.02 + 0.045 * (f / Math.max(dur, 1));
  const pieces: {from: number; dur: number; raw: number}[] = p.pieces;
  return (
    <AbsoluteFill style={{background: '#000', overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: `scale(${sc})`}}>
        {pieces.map((pc, k) => (
          <Sequence key={k} from={pc.from} durationInFrames={pc.dur} layout="none">
            <OffthreadVideo src={staticFile('raw_graded.mp4')} trimBefore={pc.raw} muted style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'}} />
          </Sequence>
        ))}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/* ================= Race: me (slow) vs someone else ================= */
export const Race: React.FC<SP> = ({f, tone, T}) => {
  const me = a(f, T(0.3), T(0.95) - T(0.3), 0.08, 0.36, E.lin);
  const other = a(f, T(0.54), T(0.8) - T(0.54), 0.05, 1, E.inOut);
  const miss = a(f, T(0.84), 12, 0, 1, E.back);
  const Lane: React.FC<{k: string; t: string; v: number; hot?: boolean; at: number; icon: string}> = ({k, t, v, hot, at, icon}) => (
    <div style={{position: 'relative'}}>
      <Ghost f={f} tone={tone} until={at} from={8} r={36} />
    <Pop f={f} at={at} x={-70} y={0} w="heavy">
      <Glass tone={tone} r={36} pad="24px 30px" style={{width: 1240}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 24}}>
          <IconDot n={icon} tone={tone} size={78} solid={!!hot} />
          <div style={{width: 300}}>
            <div style={{fontFamily: MONO, fontSize: 20, fontWeight: 600, color: tone.sub, letterSpacing: '0.08em'}}>{k}</div>
            <div style={{fontFamily: SANS, fontWeight: 700, fontSize: 40, color: tone.ink, letterSpacing: '-0.025em'}}>{t}</div>
          </div>
          <div style={{flex: 1, height: 30, borderRadius: 16, background: tone.faint, position: 'relative'}}>
            <div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: `${v * 100}%`, borderRadius: 16, ...(hot ? {backgroundImage: tone.accent} : {background: tone.sub})}} />
            <div style={{position: 'absolute', right: -6, top: -22, color: tone.ink, opacity: 0.8}}>
              <Icon n="rocket" size={0} />
              <div style={{width: 5, height: 74, borderRadius: 3, background: tone.ink, opacity: 0.5}} />
            </div>
          </div>
        </div>
      </Glass>
    </Pop>
    </div>
  );
  return (
    <Center style={{paddingBottom: 110}} gap={30}>
      <Words text="Very little ^time" f={f} at={T(0) - 2} stagger={4} size={84} tone={tone} />
      <Lane k="ME" t="Going slowly" v={me} at={T(0.28)} icon="clock" />
      <Lane k="SOMEONE ELSE" t="Ships the game" v={other} hot at={T(0.5)} icon="rocket" />
      <div style={{height: 70, transform: `scale(${miss})`, opacity: miss}}>
        <Chip tone={tone} size={32} mono style={{background: RED, color: '#fff', border: 'none'}}>
          <Icon n="warn" size={32} />
          OPPORTUNITY MISSED
        </Chip>
      </div>
    </Center>
  );
};

/* ================= Phone about to blow up ================= */
export const PhoneHot: React.FC<SP> = (sp) => {
  const {f, tone, T, p} = sp;
  const heat = a(f, T(p.heatAt ?? 0.6), T(p.boomAt ?? 0.9) - T(p.heatAt ?? 0.6), 0, 1, E.inOut);
  const sx = Math.sin(f * 2.3) * 9 * heat;
  const sy = Math.cos(f * 2.9) * 5 * heat;
  return (
    <Center style={{paddingBottom: 110}} gap={44}>
      <LinesBlock {...sp} lines={p.lines} size={96} />
      <Pop f={f} at={T(p.at ?? 0)} y={60} dur={20}>
        <div style={{transform: `translate(${sx}px, ${sy}px) rotate(${sx * 0.12}deg)`, position: 'relative'}}>
          <div style={{position: 'absolute', inset: -50, borderRadius: 80, background: `radial-gradient(ellipse, rgba(255,60,70,${0.75 * heat}) 0%, transparent 68%)`}} />
          <Phone tone={tone} f={f} id="A02" w={640}>
            <div style={{position: 'absolute', inset: 0, background: `rgba(255,40,50,${0.5 * heat})`}} />
            <div style={{position: 'absolute', right: 20, top: 14, fontFamily: MONO, fontWeight: 700, fontSize: 30, color: '#fff', textShadow: '0 2px 8px rgba(0,0,0,0.6)'}}>{Math.round(36 + heat * 63)}°C</div>
          </Phone>
        </div>
      </Pop>
    </Center>
  );
};

/* ================= End card ================= */
export const EndCard: React.FC<SP> = ({f, tone, T}) => {
  const sh = a(f, T(2) - 6, 26, 0, 1, E.inOut);
  const w = 1180 - 420 * sh;
  const Btn: React.FC<{ic: string; t: string; at: number; solid?: boolean}> = ({ic, t, at, solid}) => {
    const click = a(f, at + 22, 5, 0, 1) - a(f, at + 27, 8, 0, 1);
    return (
      <Pop f={f} at={at} x={80} y={0} s={0.8}>
        <div style={{transform: `scale(${1 - 0.06 * click})`}}>
          <Glass tone={tone} r={40} pad="26px 34px" style={{width: 520, background: solid ? tone.accent : tone.cardFill}}>
            <div style={{display: 'flex', alignItems: 'center', gap: 22, color: solid ? tone.accentInk : tone.ink}}>
              <Icon n={ic} size={58} w={2.2} fill={click > 0.3 || f > at + 27 ? 'currentColor' : 'none'} />
              <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 56, letterSpacing: '-0.03em'}}>{t}</div>
            </div>
          </Glass>
        </div>
      </Pop>
    );
  };
  return (
    <Center style={{paddingBottom: 110}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 70 * sh}}>
        <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 28}}>
          <Words text="The game I made. Like *GTA *6." f={f} at={T(0)} stagger={4} size={64} tone={tone} />
          <Framed f={f} at={T(0) + 4} tone={tone} id="A01" w={w} h={w * 0.5} tilt={0} />
        </div>
        <div style={{width: 540 * sh, overflow: 'visible', display: 'flex', flexDirection: 'column', gap: 26, opacity: sh}}>
          <Btn ic="heart" t="Like" at={T(2)} />
          <Btn ic="bell" t="Subscribe" at={T(2) + 8} solid />
        </div>
      </div>
    </Center>
  );
};
