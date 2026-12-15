import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate} from 'remotion';
import {C, F, clamp01, smoother, easeOutCubic, easeOutExpo} from '../theme';
import {Appear, Glass, Pill, Orb, Sparkle, Icon, IconBubble, Typewriter, Strike, Camera, Glow, useIn, progress} from '../components/ui';

export type SP = {len: number; c: (name: string, fb?: number) => number};

/* ---------- S1 HOOK: "Claude ko use karke videos edit karo" ---------- */
export const Hook: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  // pull-back open from the orb
  const open = smoother(clamp01(f / 40));
  const camS = 2.6 - 1.6 * open;
  const tClaude = c('claude1', 12);
  const tEdit = c('edit', 50);
  const tNobody = c('nobody', 90);
  const phase2 = f >= tNobody - 4;
  return (
    <Camera dur={len} to={1.04}>
      <AbsoluteFill style={{transform: `scale(${camS})`, transformOrigin: '50% 40%', filter: open < 0.6 ? `blur(${(0.6 - open) * 14}px)` : undefined}}>
        {/* editor window */}
        <div style={{position: 'absolute', left: 460, top: 120, width: 1000, height: 600, opacity: phase2 ? 1 - clamp01((f - tNobody + 4) / 8) : 1}}>
          <Glass style={{width: '100%', height: '100%'}}>
            <div style={{display: 'flex', gap: 10, padding: '22px 26px'}}>
              {['#F28B82', '#FBC77A', '#9AD4A8'].map((col) => (
                <div key={col} style={{width: 16, height: 16, borderRadius: 8, background: col}} />
              ))}
              <div style={{marginLeft: 20, fontFamily: F.mono, fontSize: 20, color: C.inkMuted}}>ai-editor — video.mp4</div>
            </div>
            {/* preview */}
            <div style={{position: 'absolute', left: 36, top: 76, width: 600, height: 340, borderRadius: 18, background: `linear-gradient(135deg, ${C.blue}, ${C.orange} 60%, ${C.peach})`, overflow: 'hidden'}}>
              <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                <div style={{width: 96, height: 96, borderRadius: 48, background: 'rgba(255,255,255,0.85)', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                  <Icon name="play" size={48} color={C.blue} />
                </div>
              </div>
            </div>
            {/* timeline */}
            <div style={{position: 'absolute', left: 36, right: 36, bottom: 40, height: 120}}>
              {[0, 1, 2].map((row) => (
                <div key={row} style={{position: 'absolute', top: row * 40, left: 0, right: 0, height: 28, borderRadius: 8, background: 'rgba(181,97,94,0.10)'}}>
                  {[0, 1, 2, 3].map((k) => {
                    const w = 120 + ((row * 37 + k * 53) % 90);
                    const x = k * 230 + row * 40;
                    const g = clamp01((f - 20 - row * 6 - k * 5) / 12);
                    return <div key={k} style={{position: 'absolute', left: x, width: w * g, top: 3, height: 22, borderRadius: 6, background: row === 1 ? C.orange : row === 2 ? C.sky : C.blue, opacity: 0.85}} />;
                  })}
                </div>
              ))}
              <div style={{position: 'absolute', left: interpolate(f, [0, len], [80, 860]), top: -8, width: 3, height: 128, background: C.accent, boxShadow: `0 0 12px ${C.accent}`}} />
            </div>
            {/* chat pill on the right */}
            <Appear at={tClaude} from="right" style={{position: 'absolute', right: 30, top: 80, width: 290}}>
              <div style={{display: 'flex', flexDirection: 'column', gap: 14}}>
                <Pill size={24} bg="#fff">
                  <Icon name="sparkle" size={26} color={C.accent} /> Claude
                </Pill>
                <div style={{borderRadius: 18, background: 'rgba(255,255,255,0.85)', padding: '16px 18px', fontFamily: F.sans, fontSize: 21, color: C.ink, lineHeight: 1.35, boxShadow: '0 10px 30px rgba(90,40,35,0.12)'}}>
                  <Typewriter text={'edit my video\nwith captions ✨'} start={tClaude + 6} cpf={0.9} style={{fontFamily: F.sans, fontSize: 21}} />
                </div>
              </div>
            </Appear>
          </Glass>
        </div>
        {/* the orb (signature) */}
        <Orb size={120} pulse={clamp01(1 - Math.abs(f - tEdit) / 10)} style={{left: 1400, top: 620}} />
        <Appear at={tEdit} from="scale" style={{position: 'absolute', left: 360, top: 600}} out={tNobody - 6}>
          <Pill size={30} bg="rgba(255,255,255,0.9)">
            <Icon name="video" size={34} color={C.blue} /> videos edit karo
          </Pill>
        </Appear>
      </AbsoluteFill>
      {/* phase 2: "nobody tells you" */}
      {phase2 && (
        <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', paddingBottom: 260}}>
          <Appear at={tNobody} from="blur">
            <div style={{display: 'flex', alignItems: 'center', gap: 30}}>
              <IconBubble name="lock" size={110} tone="warm" />
              <div>
                <div style={{fontFamily: F.serif, fontStyle: 'italic', fontSize: 120, color: C.ink, lineHeight: 1}}>nobody tells you…</div>
                <div style={{fontFamily: F.sans, fontWeight: 300, fontSize: 38, color: C.inkMuted, marginTop: 14, letterSpacing: '-0.01em'}}>the hidden cost of AI video editing</div>
              </div>
            </div>
          </Appear>
        </AbsoluteFill>
      )}
    </Camera>
  );
};

/* ---------- S2 PROBLEM: Claude Pro subscription + limits ---------- */
export const Problem: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tPro = c('pro', 10);
  const tLimit = c('limits', 80);
  const hits = [0, 1, 2].map((i) => tLimit - 26 + i * 16);
  return (
    <Camera dur={len} to={1.05}>
      {/* left: pricing card */}
      <Appear at={tPro - 8} from="left" style={{position: 'absolute', left: 200, top: 150}}>
        <Glass style={{width: 620, height: 520, padding: 0}}>
          <div style={{padding: '44px 48px'}}>
            <Pill size={22} bg={`linear-gradient(90deg, ${C.accent}, ${C.orange})`} color="#fff" border="none">
              <Icon name="sparkle" size={24} color="#fff" /> REQUIRED PLAN
            </Pill>
            <div style={{marginTop: 30, display: 'flex', alignItems: 'baseline', gap: 18}}>
              <Glow size={88} color={C.ink} glow={0}>Claude</Glow>
              <Glow size={88} glow={clamp01(1 - (f - tPro) / 20) + 0.4}>Pro</Glow>
            </div>
            <div style={{marginTop: 26, display: 'flex', alignItems: 'baseline', gap: 10, fontFamily: F.sans}}>
              <span style={{fontSize: 92, fontWeight: 700, color: C.ink, fontVariantNumeric: 'tabular-nums'}}>${Math.round(20 * easeOutExpo(clamp01((f - tPro) / 24)))}</span>
              <span style={{fontSize: 34, fontWeight: 300, color: C.inkMuted}}>/ month</span>
            </div>
            <div style={{marginTop: 26, display: 'flex', flexDirection: 'column', gap: 14}}>
              {['subscription lena hoga', 'billed every month'].map((t, i) => (
                <Appear key={t} at={tPro + 10 + i * 5} from="right" dist={20}>
                  <div style={{display: 'flex', alignItems: 'center', gap: 14, fontFamily: F.sans, fontSize: 28, color: C.ink}}>
                    <Icon name="check" size={30} color={C.blue} /> {t}
                  </div>
                </Appear>
              ))}
            </div>
          </div>
        </Glass>
      </Appear>
      {/* right: usage meter hitting limits again and again */}
      <Appear at={Math.min(tLimit - 40, tPro + 30)} from="right" style={{position: 'absolute', left: 900, top: 190}}>
        <Glass style={{width: 820, height: 300}}>
          <div style={{padding: '38px 44px'}}>
            <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: F.sans, fontSize: 28, color: C.inkMuted}}>
              <span style={{display: 'flex', gap: 12, alignItems: 'center'}}>
                <Icon name="gauge" size={32} color={C.blue} /> Usage this session
              </span>
              <span style={{fontFamily: F.mono, color: C.ink}}>{Math.min(100, Math.round(100 * fillAt(f, hits)))}%</span>
            </div>
            <div style={{marginTop: 26, height: 34, borderRadius: 17, background: 'rgba(181,97,94,0.12)', overflow: 'hidden'}}>
              <div style={{height: '100%', width: `${100 * fillAt(f, hits)}%`, borderRadius: 17, background: fillAt(f, hits) > 0.97 ? `linear-gradient(90deg, ${C.orange}, ${C.red})` : `linear-gradient(90deg, ${C.sky}, ${C.blue})`, boxShadow: fillAt(f, hits) > 0.97 ? `0 0 24px ${C.red}88` : undefined}} />
            </div>
            <div style={{marginTop: 30, fontFamily: F.sans, fontWeight: 300, fontSize: 26, color: C.inkMuted}}>baar-baar limit hit…</div>
          </div>
        </Glass>
      </Appear>
      {/* limit toasts stacking */}
      {hits.map((h, i) => (
        <Appear key={i} at={h + 10} from="up" dist={30} style={{position: 'absolute', left: 980 + i * 26, top: 520 + i * 62, zIndex: 5}}>
          <Pill size={28} bg="rgba(255,255,255,0.95)" color={C.red}>
            <Icon name="warn" size={30} color={C.red} /> Usage <b style={{color: C.accent}}>limit</b> reached
          </Pill>
        </Appear>
      ))}
    </Camera>
  );
};

const fillAt = (f: number, hits: number[]) => {
  // fills up to 100 % at each hit, resets after
  for (let i = hits.length - 1; i >= 0; i--) {
    if (f >= hits[i] - 14) {
      const p = clamp01((f - (hits[i] - 14)) / 14);
      const hold = f > hits[i] + 8 && i < hits.length - 1 ? 1 - clamp01((f - hits[i] - 8) / 4) : 1;
      return easeOutCubic(p) * hold;
    }
  }
  return 0.15;
};

/* ---------- S3 TOOLS: Higgsfield / ElevenLabs / OpenArt subscriptions ---------- */
export const Tools: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tImg = c('images', 6);
  const tTools = [c('higgsfield', 40), c('elevenlabs', 55), c('openart', 70)];
  const tSub = c('subscription2', 95);
  const cats = [
    {icon: 'image', label: 'Images'},
    {icon: 'video', label: 'Videos'},
    {icon: 'sound', label: 'Sound'},
  ];
  const tools = ['Higgsfield', 'ElevenLabs', 'OpenArt'];
  const total = tTools.reduce((acc, t) => acc + (f > t + 6 ? 1 : 0), 0);
  return (
    <Camera dur={len} to={1.05}>
      {/* top row: what we need to generate */}
      <div style={{position: 'absolute', left: 0, right: 0, top: 130, display: 'flex', justifyContent: 'center', gap: 40}}>
        {cats.map((ct, i) => (
          <Appear key={ct.label} at={tImg + i * 5} from="up">
            <Pill size={32} bg="rgba(255,255,255,0.8)">
              <Icon name={ct.icon} size={36} color={C.blue} /> {ct.label}
            </Pill>
          </Appear>
        ))}
      </div>
      {/* tool cards with subscription tags */}
      <div style={{position: 'absolute', left: 0, right: 0, top: 290, display: 'flex', justifyContent: 'center', gap: 46}}>
        {tools.map((t, i) => (
          <Appear key={t} at={tTools[i] - 4} from="scale">
            <Glass style={{width: 420, height: 300}}>
              <div style={{padding: '34px 36px'}}>
                <IconBubble name={['image', 'sound', 'sparkle'][i]} size={78} tone={i === 1 ? 'cool' : 'warm'} />
                <div style={{marginTop: 22, fontFamily: F.sans, fontWeight: 700, fontSize: 46, color: C.ink, letterSpacing: '-0.02em'}}>{t}</div>
                <div style={{fontFamily: F.sans, fontWeight: 300, fontSize: 24, color: C.inkMuted, marginTop: 4}}>AI tool</div>
                <Appear at={tTools[i] + 10} from="right" dist={14} style={{position: 'absolute', right: 30, top: 40}}>
                  <Pill size={22} bg={C.ink} color="#fff" border="none">
                    + subscription
                  </Pill>
                </Appear>
              </div>
            </Glass>
          </Appear>
        ))}
      </div>
      {/* bill counter */}
      <Appear at={tTools[0] + 8} from="up" style={{position: 'absolute', left: 0, right: 0, top: 640, display: 'flex', justifyContent: 'center'}}>
        <Pill size={30} bg="rgba(255,255,255,0.92)">
          <Icon name="rupee" size={32} color={C.accent} /> Monthly bill:
          <span style={{fontFamily: F.mono, color: C.accent, fontWeight: 500}}>{total + 1} subscriptions</span>
          {f > tSub && <span style={{color: C.red}}>↑</span>}
        </Pill>
      </Appear>
    </Camera>
  );
};

/* ---------- S4 QUESTION: "AI exactly video editing karta kaise hai?" ---------- */
export const Question: React.FC<SP & {line1: string; line2: string; icon?: string}> = ({len, c, line1, line2, icon = 'sparkle'}) => {
  const f = useCurrentFrame();
  const t0 = Math.min(c('q', 2), c('q1_scene', 0) + 6);
  return (
    <Camera dur={len} to={1.08}>
      <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', paddingBottom: 300}}>
        <Appear at={t0} from="blur">
          <div style={{textAlign: 'center'}}>
            <div style={{fontFamily: F.sans, fontWeight: 300, fontSize: 56, color: C.inkMuted, letterSpacing: '-0.02em'}}>{line1}</div>
            <div style={{marginTop: 10, fontFamily: F.sans, fontWeight: 700, fontSize: 118, color: C.ink, letterSpacing: '-0.035em'}}>
              {line2.split(' ').map((w, i) => (
                <Appear key={i} at={t0 + 6 + i * 4} from="up" dist={30} style={{display: 'inline-block', marginRight: 26}}>
                  <span style={w.endsWith('?') ? {color: C.accent, textShadow: `0 0 26px ${C.accentGlow}`} : undefined}>{w}</span>
                </Appear>
              ))}
            </div>
          </div>
        </Appear>
      </AbsoluteFill>
      <Orb size={90} style={{left: 1560 + Math.sin(f / 20) * 20, top: 170 + Math.cos(f / 25) * 16}} />
      <Sparkle size={40} color={C.blue} style={{left: 330, top: 560}} />
      <div style={{position: 'absolute', left: 300, top: 160, opacity: 0.5}}>
        <IconBubble name={icon} size={70} tone="cool" />
      </div>
    </Camera>
  );
};
