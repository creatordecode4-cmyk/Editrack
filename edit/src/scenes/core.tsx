import {ArrowRight, Mic, Plus, Send, Sparkles} from 'lucide-react';
import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {clamp, easeInOut, easeOut, pop, ramp} from '../anim';
import {Bar, Mark, Num, Panel, Pop, Prop3D, Stage, Tag, Typed} from '../components/Bits';
import {Slot} from '../components/Slot';
import {Big, Kicker, Txt} from '../components/Type';
import {C, SANS, SERIF, SpeakerMode, W, useT} from '../theme';

export type SceneProps = {dur: number; mode: SpeakerMode; cues: number[]};
export const cue = (cues: number[], i: number, fallback: number) => (cues[i] !== undefined ? cues[i] : fallback);

/**
 * Editorial type laid over the lower part of the talking head (hero layout).
 * Each line lands on its cue; `strike` crosses the last line out (cue index).
 */
export const OType: React.FC<SceneProps & {lines: {t: string; size?: number; cue?: number}[]; align?: 'left' | 'right' | 'center'; strike?: number; bottom?: number}> = ({dur, cues, lines, align = 'left', strike, bottom = 1262}) => {
  const f = useCurrentFrame();
  const want = lines.reduce((n, l) => n + (l.size ?? 150) * (l.t.includes('*') ? 1.1 : 0.98), 0);
  const fit = Math.min(1, 390 / want);
  const out = ramp(f, dur - 7, dur);
  const strikeAt = strike !== undefined ? cue(cues, strike, 60) : -1;
  const sk = strikeAt >= 0 ? ramp(f, strikeAt, strikeAt + 9, easeInOut) : 0;
  return (
    <AbsoluteFill style={{opacity: 1 - out}}>
      <div style={{position: 'absolute', left: 64, right: 64, bottom: 1920 - bottom, display: 'flex', flexDirection: 'column', alignItems: align === 'left' ? 'flex-start' : align === 'right' ? 'flex-end' : 'center', transform: `translateY(${-f * 0.12}px)`}}>
        {lines.map((l, i) => {
          const at = l.cue !== undefined ? cue(cues, l.cue, 6 + i * 10) : 6 + i * 9;
          const last = i === lines.length - 1;
          return (
            <div key={i} style={{position: 'relative', opacity: last && sk > 0 ? 1 - sk * 0.55 : 1}}>
              <Big lines={[l.t]} size={(l.size ?? 150) * fit} at={at} color="#fff" accent={C.lilac} maxWidth={930} style={{textShadow: '0 4px 44px rgba(10,3,24,0.7)'}} />
              {last && strikeAt >= 0 ? <div style={{position: 'absolute', left: -8, top: '54%', height: 6, borderRadius: 3, width: `calc(${sk * 100}% + ${sk * 16}px)`, background: `linear-gradient(90deg, ${C.orchid}, ${C.magenta})`}} /> : null}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/** Pure type statement (insert or under the speaker band), with an optional kicker and 3D prop. */
export const IType: React.FC<SceneProps & {kicker?: string; lines: string[]; size?: number; prop?: string; propSize?: number; align?: 'left' | 'center'; sub?: string}> = ({dur, mode, cues, kicker, lines, size, prop, propSize, align, sub}) => {
  const big = mode === 'off';
  const al = align ?? (big ? 'center' : 'left');
  return (
    <Stage dur={dur} mode={mode} align={al}>
      {prop ? <Prop3D name={prop} size={propSize ?? (big ? 640 : 260)} style={{marginBottom: big ? 10 : 0}} /> : null}
      {kicker ? <Kicker style={{marginBottom: big ? 30 : 22}}>{kicker}</Kicker> : null}
      <Big lines={lines} size={size ?? (big ? 150 : 124)} at={cue(cues, 0, 5)} cues={cues.length > 1 ? cues : undefined} align={al} maxWidth={930} />
      {sub ? (
        <Pop at={cue(cues, 0, 5) + 16}>
          <Txt size={big ? 40 : 34} color={undefined} style={{marginTop: big ? 30 : 22, opacity: 0.66, textAlign: al}}>
            {sub}
          </Txt>
        </Pop>
      ) : null}
    </Stage>
  );
};

/** Giant thin numeral with a serif-italic label. */
export const IStat: React.FC<SceneProps & {kicker?: string; to?: number; from?: number; text?: string; label: string; sub?: string}> = ({dur, mode, cues, kicker, to, from = 0, text, label, sub}) => {
  const t = useT();
  const big = mode === 'off';
  const size = big ? (text ? 380 : 520) : text ? 250 : 300;
  return (
    <Stage dur={dur} mode={mode} align={big ? 'center' : 'left'}>
      {kicker ? <Kicker style={{marginBottom: big ? 10 : 0}}>{kicker}</Kicker> : null}
      <div style={{display: 'flex', alignItems: 'baseline', gap: big ? 0 : 34, flexDirection: big ? 'column' : 'row', width: '100%', justifyContent: 'flex-start'}}>
        <div style={{fontFamily: SANS, fontSize: size, fontWeight: 200, letterSpacing: '-0.07em', lineHeight: 0.92, alignSelf: big ? 'center' : undefined, backgroundImage: t.dark ? 'linear-gradient(180deg, #FFFFFF 18%, #D9B3FF 62%, #B44CFF 100%)' : `linear-gradient(180deg, ${C.orchid} 0%, ${C.purple} 70%)`, WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', paddingRight: size * 0.05, paddingBottom: size * 0.04}}>{text ?? <Num to={to ?? 0} from={from} at={cue(cues, 0, 5)} len={34} />}</div>
        <div style={{alignSelf: big ? 'center' : undefined}}>
          <Big lines={[label]} size={big ? 150 : 118} at={cue(cues, 0, 5) + 8} align={big ? 'center' : 'left'} />
          {sub ? <Txt size={big ? 38 : 32} style={{marginTop: 18, opacity: 0.62, textAlign: big ? 'center' : 'left'}}>{sub}</Txt> : null}
        </div>
      </div>
    </Stage>
  );
};

/** Chapter card: huge outlined numeral, the step name, a 3D prop. */
export const IStep: React.FC<SceneProps & {n: number; lines: string[]; prop?: string}> = ({dur, mode, n, lines, prop}) => {
  const f = useCurrentFrame();
  const p = pop(f, 0, 'slow');
  return (
    <Stage dur={dur} mode={mode} drift={1.5}>
      <div style={{position: 'relative', width: W - 144, height: 1000}}>
        <div style={{position: 'absolute', left: -40, top: -70, fontFamily: SANS, fontSize: 760, fontWeight: 200, letterSpacing: '-0.08em', lineHeight: 1, color: 'transparent', WebkitTextStroke: '2px rgba(217,179,255,0.38)', transform: `translateX(${(1 - p) * -60 - f * 0.25}px)`}}>0{n}</div>
        {prop ? <Prop3D name={prop} size={520} at={3} style={{position: 'absolute', right: -30, top: 150}} /> : null}
        <div style={{position: 'absolute', left: 0, bottom: 40}}>
          <Kicker style={{marginBottom: 26}} color={C.lilac}>
            Step {n} of 5
          </Kicker>
          <Big lines={lines} size={lines.some((l) => l.length > 13) ? 132 : 170} at={8} />
          <div style={{display: 'flex', gap: 10, marginTop: 40}}>
            {[1, 2, 3, 4, 5].map((k) => (
              <div key={k} style={{width: k === n ? 150 : 56, height: 4, borderRadius: 2, background: k <= n ? `linear-gradient(90deg, ${C.orchid}, ${C.magenta})` : 'rgba(255,255,255,0.2)', opacity: ramp(f, 14 + k * 2, 22 + k * 2)}} />
            ))}
          </div>
        </div>
      </div>
    </Stage>
  );
};

/** 3D prop with type under it. */
export const IProp: React.FC<SceneProps & {prop: string; kicker?: string; lines: string[]; size?: number; propSize?: number; sub?: string}> = ({dur, mode, cues, prop, kicker, lines, size, propSize, sub}) => {
  const big = mode === 'off';
  return (
    <Stage dur={dur} mode={mode}>
      <div style={{display: 'flex', flexDirection: big ? 'column' : 'row', alignItems: 'center', gap: big ? 0 : 24, width: '100%'}}>
        <Prop3D name={prop} size={propSize ?? (big ? 700 : 400)} style={{flexShrink: 0, marginLeft: big ? 0 : -40}} />
        <div style={{textAlign: big ? 'center' : 'left'}}>
          {kicker ? <Kicker style={{marginBottom: 22}}>{kicker}</Kicker> : null}
          <Big lines={lines} size={size ?? (big ? 150 : 104)} at={cue(cues, 0, 8)} cues={cues.length > 1 ? cues : undefined} align={big ? 'center' : 'left'} />
          {sub ? <Txt size={big ? 40 : 32} style={{marginTop: 22, opacity: 0.64}}>{sub}</Txt> : null}
        </div>
      </div>
    </Stage>
  );
};

/** Console ✓ · PC ✕ · Mobile ✕ — each verdict lands on its spoken word. */
export const IDevices: React.FC<SceneProps> = ({dur, mode, cues}) => {
  const f = useCurrentFrame();
  const t = useT();
  const items = [
    {prop: 'console', name: 'Console', ok: true, at: cue(cues, 0, 20)},
    {prop: 'monitor', name: 'PC', ok: false, at: cue(cues, 1, 60)},
    {prop: 'phone', name: 'Mobile', ok: false, at: cue(cues, 2, 110)},
  ];
  return (
    <Stage dur={dur} mode={mode}>
      <Big lines={['Sirf *console* par.']} size={128} at={4} align="center" style={{marginBottom: 50}} />
      <div style={{display: 'flex', gap: 10, width: '100%', justifyContent: 'space-between'}}>
        {items.map((it, i) => {
          const dim = !it.ok && f >= it.at + 5;
          return (
            <div key={it.name} style={{width: 300, textAlign: 'center', position: 'relative'}}>
              <div style={{opacity: dim ? 0.34 : 1, filter: dim ? 'grayscale(0.7)' : undefined}}>
                <Prop3D name={it.prop} size={300} at={4 + i * 5} bob={7} glow={it.ok} />
              </div>
              <div style={{height: 1, background: t.hair, margin: '6px 20px 22px'}} />
              <div style={{display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 16}}>
                <Mark ok={it.ok} at={it.at} size={50} />
                <div style={{fontFamily: it.ok ? SERIF : SANS, fontStyle: it.ok ? 'italic' : 'normal', fontSize: it.ok ? 62 : 52, fontWeight: it.ok ? 400 : 300, letterSpacing: '-0.03em', color: dim ? t.faint : t.text, textDecoration: dim ? 'line-through' : 'none', textDecorationThickness: 2}}>{it.name}</div>
              </div>
            </div>
          );
        })}
      </div>
    </Stage>
  );
};

/** Rows with hairline bars and big figures, to compare durations. */
export const IBars: React.FC<SceneProps & {kicker?: string; rows: {label: string; value: number; text: string; hot?: boolean; grow?: number}[]}> = ({dur, mode, cues, kicker, rows}) => {
  const f = useCurrentFrame();
  const t = useT();
  const big = mode === 'off';
  return (
    <Stage dur={dur} mode={mode} align="left">
      {kicker ? <Kicker style={{marginBottom: big ? 50 : 30}}>{kicker}</Kicker> : null}
      {rows.map((r, i) => {
        const at = cue(cues, i, 8 + i * 18);
        const growTo = r.grow !== undefined ? cue(cues, r.grow, at + 40) : -1;
        let v = interpolate(f, [at, at + 30], [0, r.value], {...clamp, easing: easeOut});
        if (growTo >= 0) v = f < growTo ? v : interpolate(f, [growTo, growTo + 30], [r.value, 1], {...clamp, easing: easeOut});
        return (
          <div key={r.label} style={{width: '100%', marginTop: i ? (big ? 70 : 34) : 0, opacity: ramp(f, at - 2, at + 6)}}>
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: big ? 22 : 12}}>
              <Txt size={big ? 50 : 40} weight={300} style={{opacity: 0.8}}>
                {r.label}
              </Txt>
              <div style={{fontFamily: r.hot ? SERIF : SANS, fontStyle: r.hot ? 'italic' : 'normal', fontSize: big ? (r.hot ? 150 : 124) : r.hot ? 100 : 84, fontWeight: r.hot ? 400 : 200, letterSpacing: '-0.04em', lineHeight: 1, color: r.hot ? t.accent : t.text}}>{r.text}</div>
            </div>
            <Bar value={v} height={big ? 8 : 6} color={r.hot ? undefined : t.dark ? 'rgba(255,255,255,0.55)' : 'rgba(27,11,51,0.4)'} />
          </div>
        );
      })}
    </Stage>
  );
};

/** Editorial list: thin numerals or ✓/✕ marks, hairlines between rows. */
export const IList: React.FC<SceneProps & {kicker?: string; items: {text: string; ok?: boolean}[]; kind?: 'check' | 'num'; size?: number}> = ({dur, mode, cues, kicker, items, kind = 'check', size}) => {
  const f = useCurrentFrame();
  const t = useT();
  const big = mode === 'off';
  const fs = size ?? (big ? 76 : 60);
  return (
    <Stage dur={dur} mode={mode} align="left">
      {kicker ? <Kicker style={{marginBottom: big ? 36 : 20}}>{kicker}</Kicker> : null}
      {items.map((it, i) => {
        const at = cue(cues, i, 10 + i * 12);
        return (
          <div key={i} style={{width: '100%', display: 'flex', alignItems: 'center', gap: 30, padding: `${big ? 30 : 17}px 0`, borderTop: `1px solid ${t.hair}`, borderBottom: i === items.length - 1 ? `1px solid ${t.hair}` : 'none', opacity: interpolate(f, [at - 6, at], [0.22, 1], clamp)}}>
            {kind === 'check' ? <Mark ok={it.ok !== false} at={at} size={big ? 62 : 50} /> : <div style={{fontFamily: SANS, fontSize: fs * 0.5, fontWeight: 300, color: t.accent, width: 70, letterSpacing: '0.02em'}}>0{i + 1}</div>}
            <Big lines={[it.text]} size={fs} at={at - 2} color={it.ok === false ? t.soft : undefined} />
          </div>
        );
      })}
    </Stage>
  );
};

export const STEPS = ['*Story*', 'Characters & *objects*', 'Story ko *game* mein', '*Bug* fixing', 'Aur *advance*'];

/** The creator's five steps as an editorial index. Done rows are ticked; row `tick` is ticked on cue 0. */
export const ISteps: React.FC<SceneProps & {done?: number; tick?: number; reveal?: boolean; kicker?: string}> = ({dur, mode, cues, done = 0, tick, reveal, kicker = 'Mera structure'}) => {
  const f = useCurrentFrame();
  const t = useT();
  const big = mode === 'off';
  const fs = big ? 86 : 62;
  return (
    <Stage dur={dur} mode={mode} align="left">
      <Kicker style={{marginBottom: big ? 30 : 16}}>{kicker}</Kicker>
      {STEPS.map((s, i) => {
        const at = reveal ? cue(cues, i, 10 + i * 14) : 4 + i * 3;
        const tickAt = tick === i + 1 ? cue(cues, 0, 14) : -100;
        const isDone = i + 1 <= done || (tick === i + 1 && f >= tickAt);
        const hot = tick === i + 1;
        const quiet = !reveal && !isDone && !hot && tick !== undefined;
        return (
          <div key={s} style={{width: '100%', display: 'flex', alignItems: 'center', gap: 26, padding: `${big ? 22 : 9}px 0`, borderTop: `1px solid ${t.hair}`, opacity: interpolate(f, [at - 6, at], [reveal ? 0.2 : 0, 1], clamp) * (quiet ? 0.42 : 1)}}>
            <div style={{fontFamily: SANS, fontSize: fs * 0.44, fontWeight: 300, color: t.accent, width: 66}}>0{i + 1}</div>
            <div style={{flex: 1}}>
              <Big lines={[s]} size={fs} at={at - 2} />
            </div>
            {isDone ? <Mark ok at={hot ? tickAt : -30} size={big ? 58 : 46} /> : null}
          </div>
        );
      })}
    </Stage>
  );
};

/** Vertical pipeline: a hairline draws down and each node lights up on its cue. */
export const IFlow: React.FC<SceneProps & {kicker?: string; nodes: {label: string; sub?: string}[]}> = ({dur, mode, cues, kicker, nodes}) => {
  const f = useCurrentFrame();
  const t = useT();
  const big = mode === 'off';
  const rowH = big ? 190 : nodes.length > 3 ? 112 : 130;
  return (
    <Stage dur={dur} mode={mode} align="left">
      {kicker ? <Kicker style={{marginBottom: big ? 40 : 18}}>{kicker}</Kicker> : null}
      <div style={{position: 'relative', width: '100%'}}>
        {nodes.map((n, i) => {
          const at = cue(cues, i, 8 + i * 16);
          const on = f >= at;
          const dot = pop(f, at, 'pop');
          const line = i < nodes.length - 1 ? ramp(f, at + 3, cue(cues, i + 1, at + 16)) : 0;
          return (
            <div key={n.label} style={{position: 'relative', height: rowH, display: 'flex', alignItems: 'flex-start', gap: 36}}>
              {i < nodes.length - 1 ? (
                <div style={{position: 'absolute', left: 17, top: 44, width: 2, height: rowH - 26, background: t.hair}}>
                  <div style={{width: '100%', height: `${line * 100}%`, background: `linear-gradient(180deg, ${C.orchid}, ${C.magenta})`}} />
                </div>
              ) : null}
              <div style={{width: 36, height: 36, borderRadius: 18, marginTop: big ? 26 : 14, background: on ? `linear-gradient(140deg, ${C.orchid}, ${C.violet})` : 'transparent', border: on ? 'none' : `2px solid ${t.faint}`, boxSizing: 'border-box', transform: `scale(${on ? 0.7 + 0.3 * dot : 1})`, boxShadow: on ? '0 0 30px 2px rgba(180,76,255,0.7)' : 'none', flexShrink: 0}} />
              <div style={{opacity: on ? 1 : 0.34}}>
                <Big lines={[n.label]} size={big ? 92 : 64} at={at - 2} />
                {n.sub ? <Txt size={big ? 34 : 28} style={{opacity: 0.6, marginTop: 4}}>{n.sub}</Txt> : null}
              </div>
            </div>
          );
        })}
      </div>
    </Stage>
  );
};

/** AI chat: the prompt types into the bar, is sent, the reply writes itself. Flat UI, no chrome. */
export const IChat: React.FC<SceneProps & {app: string; prompt: string; reply?: string[]; note?: string; attach?: string[]; speed?: number}> = ({dur, mode, cues, app, prompt, reply = [], note, attach = [], speed = 0.9}) => {
  const f = useCurrentFrame();
  const t = useT();
  const big = mode === 'off';
  const typeAt = cue(cues, 0, 8);
  const typeLen = Math.ceil(prompt.length / speed);
  const sendAt = typeAt + typeLen + 5;
  const sent = f >= sendAt;
  const bub = pop(f, sendAt, 'pop');
  return (
    <Stage dur={dur} mode={mode}>
      <Panel style={{width: W - 144}} pad={big ? '40px 40px 36px' : '28px 32px 28px'}>
        <div style={{display: 'flex', alignItems: 'center', gap: 16, marginBottom: big ? 30 : 18}}>
          <div style={{width: 54, height: 54, borderRadius: 27, background: `linear-gradient(140deg, ${C.orchid}, ${C.violet})`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <Sparkles size={28} color="#fff" strokeWidth={2} />
          </div>
          <Txt size={38} weight={500}>
            {app}
          </Txt>
          {note ? <Tag style={{marginLeft: 'auto'}} size={22}>{note}</Tag> : null}
        </div>
        <div style={{minHeight: big ? (reply.length ? 380 : 180) : reply.length ? 196 : 96, display: 'flex', flexDirection: 'column', gap: 16, justifyContent: 'flex-end', marginBottom: 20}}>
          {sent ? <div style={{alignSelf: 'flex-end', maxWidth: 700, padding: big ? '24px 32px' : '16px 26px', borderRadius: '30px 30px 8px 30px', background: `linear-gradient(120deg, ${C.violet}, ${C.orchid})`, color: '#fff', fontSize: big ? 40 : 32, fontWeight: 400, lineHeight: 1.22, letterSpacing: '-0.015em', transform: `scale(${0.92 + 0.08 * bub})`, transformOrigin: '100% 100%', opacity: Math.min(1, bub * 1.5)}}>{prompt}</div> : null}
          {sent && reply.length ? (
            <div style={{alignSelf: 'flex-start', width: big ? 660 : 600, opacity: ramp(f, sendAt + 8, sendAt + 16)}}>
              {reply.map((line, i) => {
                const at = sendAt + 12 + i * 8;
                const w = ramp(f, at, at + 12);
                return line.startsWith('~') ? (
                  <div key={i} style={{height: big ? 14 : 10, borderRadius: 7, margin: big ? '16px 0' : '11px 0', width: `${Number(line.slice(1)) * w}%`, background: t.dark ? 'rgba(255,255,255,0.2)' : 'rgba(27,11,51,0.13)'}} />
                ) : (
                  <div key={i} style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: big ? 52 : 42, color: t.dark ? '#fff' : C.purple, letterSpacing: '-0.01em', opacity: w, transform: `translateY(${(1 - w) * 10}px)`, marginBottom: 4}}>
                    {line}
                  </div>
                );
              })}
            </div>
          ) : null}
        </div>
        {attach.length ? (
          <div style={{display: 'flex', gap: 10, marginBottom: 14}}>
            {attach.map((a, i) => (
              <Pop key={a} at={cue(cues, 1, typeAt + 10) + i * 4} from="scale">
                <Tag size={22}>{a}</Tag>
              </Pop>
            ))}
          </div>
        ) : null}
        <div style={{display: 'flex', alignItems: 'center', gap: 14, padding: '14px 14px 14px 24px', borderRadius: 999, border: `1px solid ${t.panelBorder}`, background: t.dark ? 'rgba(255,255,255,0.05)' : 'rgba(122,34,201,0.04)'}}>
          <Plus size={28} color={t.soft} strokeWidth={2} />
          <div style={{flex: 1, fontSize: big ? 36 : 31, fontWeight: 400, letterSpacing: '-0.015em', color: sent ? t.faint : t.body, whiteSpace: 'nowrap', overflow: 'hidden'}}>{sent ? 'Message' : <Typed text={prompt} at={typeAt} speed={speed} />}</div>
          <Mic size={26} color={t.soft} strokeWidth={2} />
          <div style={{width: 56, height: 56, borderRadius: 28, background: `linear-gradient(140deg, ${C.orchid}, ${C.violet})`, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${interpolate(f, [sendAt - 3, sendAt, sendAt + 5], [1, 0.88, 1], clamp)})`}}>
            <Send size={24} color="#fff" strokeWidth={2.2} />
          </div>
        </div>
      </Panel>
    </Stage>
  );
};

/** Image slots (purple gradient placeholders until the PNGs arrive) with captions and optional verdicts. */
export const ISlots: React.FC<SceneProps & {kicker?: string; slots: {id: string; label: string; cap?: string; ok?: boolean; prop?: string}[]; cols?: number; h?: number; arrows?: boolean; title?: string[]}> = ({dur, mode, cues, kicker, slots, cols, h, arrows, title}) => {
  const f = useCurrentFrame();
  const t = useT();
  const big = mode === 'off';
  const n = cols ?? slots.length;
  const gap = 22;
  const inner = W - 144;
  const w = Math.floor((inner - gap * (n - 1)) / n);
  const sh = h ?? (big ? (n === 1 ? 620 : n === 2 ? 520 : 360) : n === 1 ? 380 : 300);
  return (
    <Stage dur={dur} mode={mode} align="left">
      {kicker ? <Kicker style={{marginBottom: 22}}>{kicker}</Kicker> : null}
      {title ? <Big lines={title} size={big ? 118 : 84} at={3} maxWidth={930} style={{marginBottom: big ? 34 : 18}} /> : null}
      <div style={{display: 'flex', flexWrap: 'wrap', gap, width: inner}}>
        {slots.map((s, i) => {
          const at = cue(cues, i, 6 + i * 9);
          const p = pop(f, at);
          const markAt = cues[slots.length + i] !== undefined ? cues[slots.length + i] : at + 8;
          return (
            <div key={s.id + i} style={{width: w, opacity: interpolate(f, [at, at + 6], [0, 1], clamp), transform: `translateY(${(1 - p) * 26}px)`, position: 'relative'}}>
              {s.prop ? (
                <div style={{height: sh, borderRadius: 26, border: `1px solid ${t.panelBorder}`, background: t.panel, display: 'flex', alignItems: 'center', justifyContent: 'center', boxSizing: 'border-box'}}>
                  <Prop3D name={s.prop} size={Math.min(w, sh) * 0.94} at={at} bob={6} />
                </div>
              ) : (
                <Slot id={s.id} label={s.label} style={{height: sh}} hue={i * 34} />
              )}
              {s.ok !== undefined ? <Mark ok={s.ok} at={markAt} size={60} style={{position: 'absolute', top: 16, right: 16, background: s.ok ? undefined : 'rgba(12,5,26,0.72)', borderColor: s.ok ? undefined : 'rgba(255,255,255,0.7)'}} /> : null}
              {s.cap ? <div style={{fontFamily: SERIF, fontStyle: 'italic', fontSize: n > 2 ? 40 : 48, color: t.text, marginTop: 12, letterSpacing: '-0.01em', opacity: s.ok === false && f >= markAt ? 0.6 : 1}}>{s.cap}</div> : null}
              {arrows && i < slots.length - 1 ? (
                <div style={{position: 'absolute', right: -gap / 2 - 26, top: sh / 2 - 26, width: 52, height: 52, borderRadius: 26, background: `linear-gradient(140deg, ${C.orchid}, ${C.violet})`, display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 2, transform: `scale(${pop(f, cue(cues, i + 1, at + 9) - 3, 'pop')})`}}>
                  <ArrowRight size={28} color="#fff" strokeWidth={2.4} />
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
    </Stage>
  );
};
