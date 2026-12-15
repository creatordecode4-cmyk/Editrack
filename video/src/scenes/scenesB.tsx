import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate} from 'remotion';
import {C, F, clamp01, smoother, easeOutCubic, easeInOutCubic, lerp} from '../theme';
import {Appear, Glass, Pill, Orb, Sparkle, Icon, IconBubble, Typewriter, Strike, Camera, Glow} from '../components/ui';
import type {SP} from './scenesA';

/* ---------- S5 MYTH: laptop + manual Premiere/DaVinci → "completely wrong" ---------- */
export const Myth: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tCA = c('claude3', 6);
  const tAG = c('antigravity1', 14);
  const tLaptop = c('laptop', 60);
  const tPrem = c('premiere', 90);
  const tDav = c('davinci', 110);
  const tWrong = c('wrong', 170);
  const tNoSoft = c('download', 230);
  const wrongP = clamp01((f - tWrong) / 12);
  const phase3 = f >= tNoSoft - 30;
  // cursor wandering on the timeline (manual editing)
  const cx = 700 + Math.sin(f / 9) * 220;
  const cy = 520 + Math.cos(f / 13) * 40;
  return (
    <Camera dur={len} to={1.05}>
      {/* who: Claude + Anti-Gravity pills */}
      <div style={{position: 'absolute', left: 0, right: 0, top: 110, display: 'flex', justifyContent: 'center', gap: 30, opacity: phase3 ? 1 - clamp01((f - tNoSoft + 30) / 8) : 1}}>
        <Appear at={tCA} from="up">
          <Pill size={30}><Icon name="sparkle" size={32} color={C.accent} /> Claude</Pill>
        </Appear>
        <Appear at={tAG} from="up">
          <Pill size={30}><Icon name="bolt" size={32} color={C.accent} /> Anti-Gravity</Pill>
        </Appear>
        <Appear at={tAG + 8} from="up">
          <Pill size={30} bg={C.ink} color="#fff" border="none">= AI editing?</Pill>
        </Appear>
      </div>
      {/* laptop with manual NLE */}
      {!phase3 && (
        <Appear at={Math.min(tLaptop, tCA + 40)} from="up" style={{position: 'absolute', left: 430, top: 220}}>
          <div style={{position: 'relative', width: 1060, height: 520}}>
            <Glass style={{position: 'absolute', left: 60, top: 0, width: 940, height: 470, borderRadius: 26}} alpha={0.7}>
              <div style={{position: 'absolute', inset: 18, borderRadius: 16, background: 'linear-gradient(160deg, #3A1D20, #241012)', overflow: 'hidden'}}>
                <div style={{position: 'absolute', left: 20, top: 16, fontFamily: F.mono, fontSize: 18, color: '#E7B4A6'}}>manual editing software</div>
                <div style={{position: 'absolute', left: 20, top: 52, width: 420, height: 220, borderRadius: 10, background: `linear-gradient(135deg, ${C.blue}, ${C.orange})`}} />
                <div style={{position: 'absolute', right: 20, top: 52, width: 410, height: 220, borderRadius: 10, background: 'rgba(255,255,255,0.06)'}}>
                  {[0, 1, 2, 3, 4].map((k) => (
                    <div key={k} style={{margin: '16px 18px', height: 16, borderRadius: 6, width: `${50 + ((k * 23) % 40)}%`, background: 'rgba(255,255,255,0.12)'}} />
                  ))}
                </div>
                {[0, 1, 2, 3].map((row) => (
                  <div key={row} style={{position: 'absolute', left: 20, right: 20, top: 296 + row * 30, height: 22, borderRadius: 5, background: 'rgba(255,255,255,0.05)'}}>
                    {[0, 1, 2, 3, 4].map((k) => (
                      <div key={k} style={{position: 'absolute', left: k * 175 + row * 25, width: 120 + ((row * 31 + k * 17) % 60), top: 2, height: 18, borderRadius: 4, background: [C.orange, C.sky, C.blue, '#9AD4A8'][row], opacity: 0.8}} />
                    ))}
                  </div>
                ))}
                {/* manual cursor */}
                <svg width={34} height={34} viewBox="0 0 24 24" style={{position: 'absolute', left: cx - 430 - 60, top: cy - 240}}>
                  <path d="M4 3l14 7-6 2-2 6z" fill="#fff" stroke={C.ink} strokeWidth={1.5} />
                </svg>
              </div>
            </Glass>
            <div style={{position: 'absolute', left: 0, top: 470, width: 1060, height: 30, borderRadius: '0 0 30px 30px', background: 'linear-gradient(180deg, #F2D5CB, #D9AFA3)', boxShadow: '0 20px 40px rgba(90,40,35,0.2)'}} />
            {/* software labels */}
            <Appear at={tPrem} from="left" style={{position: 'absolute', left: -150, top: 120}}>
              <Pill size={26}><Icon name="film" size={28} color={C.blue} /> Premiere Pro</Pill>
            </Appear>
            <Appear at={tDav} from="right" style={{position: 'absolute', right: -170, top: 250}}>
              <Pill size={26}><Icon name="layers" size={28} color={C.blue} /> DaVinci Resolve</Pill>
            </Appear>
            {/* WRONG */}
            {f >= tWrong && (
              <>
                <div style={{position: 'absolute', left: 60, top: 0, width: 940, height: 470, borderRadius: 26, background: `rgba(255,246,240,${0.45 * wrongP})`}} />
                <Strike p={wrongP} thickness={16} angle={-14} />
                <Appear at={tWrong + 4} from="scale" style={{position: 'absolute', left: 0, right: 0, top: 160, textAlign: 'center'}}>
                  <span style={{fontFamily: F.serif, fontStyle: 'italic', fontSize: 130, color: C.red, textShadow: '0 6px 30px rgba(255,255,255,0.9)'}}>completely wrong</span>
                </Appear>
              </>
            )}
          </div>
        </Appear>
      )}
      {/* phase 3: no software download needed */}
      {phase3 && (
        <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', paddingBottom: 260}}>
          <Appear at={tNoSoft - 26} from="scale">
            <div style={{display: 'flex', alignItems: 'center', gap: 60}}>
              <div style={{position: 'relative'}}>
                <Glass style={{width: 360, height: 360, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                  <div style={{display: 'flex', height: 360, alignItems: 'center', justifyContent: 'center'}}>
                    <div style={{transform: `translateY(${Math.sin(f / 8) * 8}px)`}}>
                      <Icon name="download" size={170} color={C.blue} stroke={1.8} />
                    </div>
                  </div>
                </Glass>
                <div style={{position: 'absolute', inset: 0}}>
                  <Strike p={clamp01((f - tNoSoft) / 12)} thickness={14} angle={-40} />
                </div>
              </div>
              <div>
                <div style={{fontFamily: F.sans, fontWeight: 300, fontSize: 46, color: C.inkMuted}}>editing software</div>
                <div style={{fontFamily: F.sans, fontWeight: 700, fontSize: 110, color: C.ink, letterSpacing: '-0.035em', lineHeight: 1.05}}>
                  download <br />
                  <span style={{color: C.accent, textShadow: `0 0 26px ${C.accentGlow}`}}>not needed.</span>
                </div>
              </div>
            </div>
          </Appear>
        </AbsoluteFill>
      )}
    </Camera>
  );
};

/* ---------- S7 REVEAL: Claude/Anti-Gravity → Hyperframes/Remotion → code ---------- */
const CODE = [
  ['import', ' {Sequence} ', 'from', " 'remotion';"],
  ['', '', '', ''],
  ['export const', ' Edit = () => (', '', ''],
  ['  <', 'Sequence', ' from={0}', ' durationInFrames={90}>'],
  ['    <', 'Title', ' text=', '"AI editing"'],
  ['      glow', ' accent=', '"#D9452B"', ' />'],
  ['  </', 'Sequence', '>', ''],
  [');', '', '', ''],
];
export const CodeWindow: React.FC<{start: number; w?: number; title?: string; cpf?: number}> = ({start, w = 760, title = 'Edit.tsx', cpf = 1.3}) => {
  const f = useCurrentFrame();
  const colors = [C.accent, C.ink, C.blue, '#A0522D'];
  let budget = Math.max(0, (f - start) * cpf);
  return (
    <Glass style={{width: w, height: 470}} alpha={0.72}>
      <div style={{display: 'flex', alignItems: 'center', gap: 10, padding: '20px 24px', borderBottom: '1px solid rgba(181,97,94,0.15)'}}>
        {['#F28B82', '#FBC77A', '#9AD4A8'].map((col) => (
          <div key={col} style={{width: 14, height: 14, borderRadius: 7, background: col}} />
        ))}
        <span style={{marginLeft: 14, fontFamily: F.mono, fontSize: 20, color: C.inkMuted}}>{title}</span>
      </div>
      <div style={{padding: '20px 30px', fontFamily: F.mono, fontSize: 25, lineHeight: 1.6}}>
        {CODE.map((line, li) => {
          const full = line.join('');
          const n = Math.min(full.length, Math.floor(budget));
          budget -= full.length + 2;
          let rest = n;
          return (
            <div key={li} style={{display: 'flex', minHeight: 40}}>
              <span style={{width: 40, color: 'rgba(122,85,80,0.45)'}}>{li + 1}</span>
              <span style={{whiteSpace: 'pre'}}>
                {line.map((seg, si) => {
                  const take = Math.max(0, Math.min(seg.length, rest));
                  rest -= seg.length;
                  return (
                    <span key={si} style={{color: colors[si]}}>
                      {seg.slice(0, take)}
                    </span>
                  );
                })}
                {n > 0 && n < full.length && <span style={{display: 'inline-block', width: 12, height: 28, background: C.accent, verticalAlign: -5, boxShadow: `0 0 10px ${C.accent}`}} />}
              </span>
            </div>
          );
        })}
      </div>
    </Glass>
  );
};

export const Reveal: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tA = c('claude4', 4);
  const tB = c('antigravity2', 12);
  const tH = c('hyperframes1', 40);
  const tR = c('remotion1', 55);
  const tCode = c('coding1', 90);
  const tQ = c('q2', 170);
  const toCode = smoother(clamp01((f - tCode + 6) / 20));
  const nodes = [
    {x: 200, y: 230, label: 'Claude', icon: 'sparkle', t: tA},
    {x: 200, y: 470, label: 'Anti-Gravity', icon: 'bolt', t: tB},
  ];
  const fw = [
    {x: 820, y: 230, label: 'Hyperframes', t: tH},
    {x: 820, y: 470, label: 'Remotion', t: tR},
  ];
  return (
    <Camera dur={len} to={1.04}>
      <AbsoluteFill style={{transform: `translateX(${-260 * toCode}px) scale(${1 - 0.12 * toCode})`, transformOrigin: '30% 40%'}}>
        <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0}}>
          {nodes.map((n, i) =>
            fw.map((w, j) => {
              const p = clamp01((f - Math.max(n.t, w.t) - 4) / 14);
              const x1 = n.x + 390, y1 = n.y + 50, x2 = w.x, y2 = w.y + 50;
              const len2 = Math.hypot(x2 - x1, y2 - y1) + 80;
              return (
                <path key={`${i}${j}`} d={`M${x1},${y1} C${x1 + 120},${y1} ${x2 - 120},${y2} ${x2},${y2}`} fill="none" stroke={C.blue} strokeWidth={3} strokeDasharray="10 10" strokeDashoffset={len2 * (1 - p)} opacity={p * 0.8} strokeLinecap="round" />
              );
            })
          )}
        </svg>
        {nodes.map((n) => (
          <Appear key={n.label} at={n.t} from="left" style={{position: 'absolute', left: n.x, top: n.y}}>
            <Glass style={{width: 390, height: 100, display: 'flex'}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 18, padding: '0 22px', height: 100}}>
                <IconBubble name={n.icon} size={60} tone="warm" />
                <span style={{fontFamily: F.sans, fontWeight: 700, fontSize: 36, color: C.accent, letterSpacing: '-0.02em', whiteSpace: 'nowrap'}}>{n.label}</span>
              </div>
            </Glass>
          </Appear>
        ))}
        {fw.map((n) => (
          <Appear key={n.label} at={n.t} from="right" style={{position: 'absolute', left: n.x, top: n.y}}>
            <Glass style={{width: 400, height: 100}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 18, padding: '0 22px', height: 100}}>
                <IconBubble name={n.label === 'Remotion' ? 'play' : 'layers'} size={60} tone="cool" />
                <div>
                  <div style={{fontFamily: F.sans, fontWeight: 700, fontSize: 36, color: C.accent, letterSpacing: '-0.02em', lineHeight: 1.1}}>{n.label}</div>
                  <div style={{fontFamily: F.sans, fontWeight: 300, fontSize: 20, color: C.inkMuted}}>video framework</div>
                </div>
              </div>
            </Glass>
          </Appear>
        ))}
      </AbsoluteFill>
      {/* code window slides in on "coding" */}
      {f >= tCode - 10 && (
        <Appear at={tCode - 8} from="right" style={{position: 'absolute', left: 1020, top: 140}}>
          <CodeWindow start={tCode} w={780} />
        </Appear>
      )}
      {f >= tQ - 2 && (
        <Appear at={tQ} from="up" style={{position: 'absolute', left: 1020, top: 640}}>
          <Pill size={28} bg={C.ink} color="#fff" border="none">
            <Icon name="code" size={30} color={C.peach} /> code → edits… kaise?
          </Pill>
        </Appear>
      )}
    </Camera>
  );
};

/* ---------- S9 WEBSITE: scroll animations are code too ---------- */
export const Website: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tWeb = c('website', 4);
  const tScroll = c('scroll', 40);
  const tCode = c('coding2', 120);
  const scroll = interpolate(f, [tScroll, tScroll + 90], [0, 520], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: (x) => easeInOutCubic(x)});
  const split = smoother(clamp01((f - tCode + 10) / 20));
  return (
    <Camera dur={len} to={1.05}>
      <Appear at={tWeb - 2} from="up" style={{position: 'absolute', left: 560 - 300 * split, top: 120}}>
        <Glass style={{width: 800, height: 600}} alpha={0.75}>
          <div style={{display: 'flex', alignItems: 'center', gap: 10, padding: '18px 22px'}}>
            {['#F28B82', '#FBC77A', '#9AD4A8'].map((col) => (
              <div key={col} style={{width: 14, height: 14, borderRadius: 7, background: col}} />
            ))}
            <div style={{marginLeft: 16, flex: 1, height: 34, borderRadius: 17, background: 'rgba(181,97,94,0.08)', fontFamily: F.mono, fontSize: 18, color: C.inkMuted, display: 'flex', alignItems: 'center', paddingLeft: 16}}>
              <Icon name="globe" size={20} color={C.inkMuted} />&nbsp; any-website.com
            </div>
          </div>
          <div style={{position: 'absolute', left: 22, right: 22, top: 80, bottom: 22, borderRadius: 16, overflow: 'hidden', background: 'rgba(255,255,255,0.55)'}}>
            <div style={{transform: `translateY(${-scroll}px)`}}>
              {/* hero */}
              <div style={{height: 300, margin: 20, borderRadius: 14, background: `linear-gradient(120deg, ${C.blue}, ${C.orange} 55%, ${C.peach})`, position: 'relative', overflow: 'hidden'}}>
                <div style={{position: 'absolute', left: 40, top: 60, fontFamily: F.sans, fontWeight: 700, fontSize: 52, color: '#fff', letterSpacing: '-0.03em'}}>Scroll to explore</div>
                <div style={{position: 'absolute', right: 40 + Math.sin(f / 12) * 10, top: 50, width: 160, height: 160, borderRadius: 80, background: 'rgba(255,255,255,0.35)'}} />
              </div>
              {/* sections that animate in as we scroll */}
              {[0, 1, 2].map((k) => {
                const reveal = clamp01((scroll - 60 - k * 150) / 120);
                return (
                  <div key={k} style={{display: 'flex', gap: 20, margin: '20px 20px', opacity: reveal, transform: `translateX(${(1 - reveal) * (k % 2 ? 80 : -80)}px) scale(${0.9 + 0.1 * reveal})`}}>
                    <div style={{width: 210, height: 130, borderRadius: 12, background: [C.sky, C.peach, C.orange][k]}} />
                    <div style={{flex: 1}}>
                      <div style={{height: 22, width: '70%', borderRadius: 6, background: 'rgba(42,21,23,0.75)', marginTop: 14}} />
                      <div style={{height: 14, width: '90%', borderRadius: 6, background: 'rgba(42,21,23,0.18)', marginTop: 16}} />
                      <div style={{height: 14, width: '60%', borderRadius: 6, background: 'rgba(42,21,23,0.18)', marginTop: 10}} />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </Glass>
      </Appear>
      {/* scroll indicator orb */}
      <Orb size={70} style={{left: 1385 - 300 * split, top: 200 + scroll * 0.6}} />
      {f >= tCode - 12 && (
        <Appear at={tCode - 10} from="right" style={{position: 'absolute', left: 1010, top: 150}}>
          <Glass style={{width: 700, height: 420}}>
            <div style={{padding: '32px 36px', fontFamily: F.mono, fontSize: 26, lineHeight: 1.7, color: C.ink}}>
              <Typewriter
                start={tCode}
                cpf={1.6}
                caret
                text={".hero {\n  animation: float 3s;\n}\nonScroll(() => {\n  section.reveal();\n});"}
                style={{fontSize: 26, color: C.ink}}
              />
            </div>
          </Glass>
          <div style={{position: 'absolute', right: -20, top: -30}}>
            <Pill size={24} bg={`linear-gradient(90deg, ${C.accent}, ${C.orange})`} color="#fff" border="none">
              visuals = code
            </Pill>
          </div>
        </Appear>
      )}
    </Camera>
  );
};
