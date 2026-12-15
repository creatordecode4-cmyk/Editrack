import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {C, F, clamp01, smoother, easeOutCubic, easeOutExpo} from '../theme';
import {Appear, Glass, Pill, Orb, Sparkle, Icon, IconBubble, Typewriter, Strike, Camera, Glow, useIn} from '../components/ui';
import type {SP} from './scenesA';

/* ---------- TEASER: "what if I tell you" — Google Anti-Gravity, Claude-Code level, no paid sub ---------- */
export const Teaser: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tWhat = c('whatif', 2);
  const tAG = c('antigravity0', 30);
  const tCode = c('claudecode', 75);
  const tPaid = c('paid', 140);
  const tHonest = c('honestly0', 240);
  const tFive = c('five', 330);
  const phase2 = f >= tHonest - 8;
  return (
    <Camera dur={len} to={1.05}>
      {!phase2 && (
        <>
          <Appear at={tWhat} from="up" style={{position: 'absolute', left: 0, right: 0, top: 110, textAlign: 'center'}}>
            <span style={{fontFamily: F.serif, fontStyle: 'italic', fontSize: 74, color: C.ink}}>but what if I tell you…</span>
          </Appear>
          <Appear at={tAG - 4} from="scale" style={{position: 'absolute', left: 0, right: 0, top: 250, display: 'flex', justifyContent: 'center'}}>
            <Glass style={{width: 920, height: 300}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 34, padding: '0 50px', height: 300}}>
                <IconBubble name="bolt" size={150} tone="warm" />
                <div>
                  <div style={{fontFamily: F.sans, fontWeight: 300, fontSize: 40, color: C.inkMuted}}>Google</div>
                  <Glow size={104} glow={0.4 + clamp01(1 - (f - tAG) / 16)}>Anti-Gravity</Glow>
                  <div style={{marginTop: 18, display: 'flex', gap: 14}}>
                    <Appear at={tCode} from="right" dist={16}>
                      <Pill size={24}><Icon name="code" size={26} color={C.blue} /> Claude Code level editing</Pill>
                    </Appear>
                  </div>
                </div>
              </div>
            </Glass>
          </Appear>
          {f >= tPaid - 6 && (
            <Appear at={tPaid - 4} from="up" style={{position: 'absolute', left: 0, right: 0, top: 600, display: 'flex', justifyContent: 'center'}}>
              <div style={{position: 'relative'}}>
                <Pill size={34} bg="rgba(255,255,255,0.92)"><Icon name="rupee" size={36} color={C.inkMuted} /> paid subscription</Pill>
                <Strike p={clamp01((f - tPaid - 6) / 10)} thickness={8} angle={-6} />
              </div>
            </Appear>
          )}
        </>
      )}
      {phase2 && (
        <>
          <Appear at={tHonest - 6} from="up" style={{position: 'absolute', left: 0, right: 0, top: 110, textAlign: 'center'}}>
            <span style={{fontFamily: F.sans, fontWeight: 700, fontSize: 70, color: C.ink, letterSpacing: '-0.03em'}}>
              AI editing is now <span style={{fontFamily: F.serif, fontStyle: 'italic', fontWeight: 400, color: C.accent}}>that good</span>
            </span>
          </Appear>
          <div style={{position: 'absolute', left: 0, right: 0, top: 260, display: 'flex', justifyContent: 'center', gap: 26}}>
            {[0, 1, 2, 3, 4].map((i) => (
              <Appear key={i} at={tFive - 10 + i * 4} from="up">
                <div style={{position: 'relative', width: 250, height: 330, borderRadius: 24, background: `linear-gradient(${150 + i * 20}deg, ${[C.peach, C.sky, C.orange, '#F2C8B7', C.blue][i]}, #fff)`, border: '2px solid rgba(255,255,255,0.9)', boxShadow: '0 16px 36px rgba(90,40,35,0.18)'}}>
                  <div style={{position: 'absolute', left: 18, top: 16, fontFamily: F.mono, fontSize: 20, color: '#fff', textShadow: '0 1px 4px rgba(0,0,0,0.3)'}}>video_0{i + 1}</div>
                  <div style={{position: 'absolute', left: '50%', top: '50%', transform: 'translate(-50%,-50%)', width: 74, height: 74, borderRadius: 37, background: 'rgba(255,255,255,0.85)', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                    <Icon name="play" size={36} color={C.accent} />
                  </div>
                  <Appear at={tFive + 10 + i * 4} from="scale" style={{position: 'absolute', left: 16, bottom: 16}}>
                    <Pill size={18} bg={C.ink} color="#fff" border="none"><Icon name="sparkle" size={18} color={C.peach} /> edited by AI</Pill>
                  </Appear>
                </div>
              </Appear>
            ))}
          </div>
        </>
      )}
      <Orb size={84} style={{left: 1620, top: 150}} />
    </Camera>
  );
};

/* ---------- PROOF: 1/3 time, better quality, + promise "completely free" ---------- */
export const Proof: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tTime = c('third', 10);
  const tQual = c('quality', 70);
  const tTeach = c('teach', 140);
  const tFree = c('free0', 200);
  const bar = (start: number, to: number) => to * easeOutExpo(clamp01((f - start) / 24));
  const phase2 = f >= tTeach - 8;
  return (
    <Camera dur={len} to={1.05}>
      {!phase2 && (
        <div style={{position: 'absolute', left: 0, right: 0, top: 150, display: 'flex', justifyContent: 'center', gap: 50}}>
          <Appear at={tTime - 10} from="left">
            <Glass style={{width: 720, height: 460}}>
              <div style={{padding: '40px 46px'}}>
                <div style={{display: 'flex', alignItems: 'center', gap: 14, fontFamily: F.sans, fontWeight: 600, fontSize: 30, color: C.inkMuted}}>
                  <Icon name="clock" size={34} color={C.blue} /> Editing time
                </div>
                {[
                  {label: 'manual', v: 1, col: 'rgba(122,85,80,0.35)', at: tTime - 4},
                  {label: 'with AI', v: 0.333, col: `linear-gradient(90deg, ${C.orange}, ${C.accent})`, at: tTime + 6},
                ].map((r) => (
                  <div key={r.label} style={{marginTop: 36}}>
                    <div style={{fontFamily: F.mono, fontSize: 24, color: C.ink, marginBottom: 10}}>{r.label}</div>
                    <div style={{height: 46, borderRadius: 14, background: 'rgba(181,97,94,0.08)'}}>
                      <div style={{height: '100%', width: `${bar(r.at, r.v) * 100}%`, borderRadius: 14, background: r.col}} />
                    </div>
                  </div>
                ))}
                <div style={{marginTop: 30, display: 'flex', alignItems: 'baseline', gap: 14}}>
                  <Glow size={92} glow={0.5}>⅓</Glow>
                  <span style={{fontFamily: F.sans, fontWeight: 300, fontSize: 34, color: C.inkMuted}}>time only</span>
                </div>
              </div>
            </Glass>
          </Appear>
          <Appear at={tQual - 6} from="right">
            <Glass style={{width: 520, height: 460}}>
              <div style={{padding: '40px 46px'}}>
                <div style={{display: 'flex', alignItems: 'center', gap: 14, fontFamily: F.sans, fontWeight: 600, fontSize: 30, color: C.inkMuted}}>
                  <Icon name="sparkle" size={34} color={C.accent} /> Quality
                </div>
                <svg width={430} height={240} style={{marginTop: 30}}>
                  <path d="M10,220 C120,200 180,150 250,110 S380,30 420,20" fill="none" stroke={C.accent} strokeWidth={6} strokeLinecap="round" strokeDasharray={520} strokeDashoffset={520 * (1 - smoother(clamp01((f - tQual) / 24)))} />
                  <circle cx={420} cy={20} r={12} fill={C.accent} opacity={clamp01((f - tQual - 20) / 6)} />
                </svg>
                <div style={{fontFamily: F.sans, fontWeight: 700, fontSize: 44, color: C.ink, letterSpacing: '-0.02em'}}>improved ↑</div>
              </div>
            </Glass>
          </Appear>
        </div>
      )}
      {phase2 && (
        <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', paddingBottom: 280}}>
          <Appear at={tTeach - 6} from="blur">
            <div style={{textAlign: 'center'}}>
              <div style={{fontFamily: F.sans, fontWeight: 300, fontSize: 48, color: C.inkMuted}}>in this video, I'll teach you</div>
              <div style={{fontFamily: F.sans, fontWeight: 700, fontSize: 96, color: C.ink, letterSpacing: '-0.035em', marginTop: 8}}>
                AI editing with <span style={{color: C.accent, textShadow: `0 0 26px ${C.accentGlow}`}}>Anti-Gravity</span>
              </div>
              {f >= tFree - 4 && (
                <Appear at={tFree - 2} from="scale" style={{marginTop: 26, display: 'inline-block'}}>
                  <Pill size={40} bg={`linear-gradient(90deg, ${C.accent}, ${C.orange})`} color="#fff" border="none">
                    <Icon name="sparkle" size={40} color="#fff" /> completely FREE
                  </Pill>
                </Appear>
              )}
            </div>
          </Appear>
        </AbsoluteFill>
      )}
    </Camera>
  );
};

/* ---------- GIVEAWAY: 3 lucky subscribers, Google AI Pro, comment ---------- */
export const Giveaway: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tLucky = c('lucky', 6);
  const tPro = c('aipro', 50);
  const tComment = c('comment1', 150);
  const tNow = c('comment2', 300);
  const gift = useIn(tPro - 4, 11);
  return (
    <Camera dur={len} to={1.05}>
      {/* 3 lucky subscribers */}
      <div style={{position: 'absolute', left: 180, top: 150, display: 'flex', flexDirection: 'column', gap: 24}}>
        <Appear at={tLucky - 4} from="up">
          <Pill size={28} bg={C.ink} color="#fff" border="none"><Icon name="sparkle" size={30} color={C.peach} /> GIVEAWAY</Pill>
        </Appear>
        <Appear at={tLucky} from="left">
          <div style={{fontFamily: F.sans, fontWeight: 700, fontSize: 84, color: C.ink, letterSpacing: '-0.035em', lineHeight: 1.05}}>
            <span style={{color: C.accent, textShadow: `0 0 24px ${C.accentGlow}`}}>3</span> lucky
            <br />
            subscribers
          </div>
        </Appear>
        <div style={{display: 'flex', gap: 16}}>
          {[0, 1, 2].map((i) => (
            <Appear key={i} at={tLucky + 10 + i * 5} from="scale">
              <div style={{width: 96, height: 96, borderRadius: 48, background: `linear-gradient(135deg, ${[C.peach, C.sky, C.orange][i]}, ${C.blue})`, display: 'flex', alignItems: 'center', justifyContent: 'center', border: '3px solid #fff', boxShadow: '0 10px 24px rgba(90,40,35,0.2)'}}>
                <Icon name="user" size={50} color="#fff" />
              </div>
            </Appear>
          ))}
        </div>
      </div>
      {/* gift card */}
      {f >= tPro - 6 && (
        <div style={{position: 'absolute', left: 1000, top: 140, opacity: clamp01(gift * 1.5), transform: `perspective(1200px) rotateY(${(1 - Math.min(1, gift)) * -30}deg) rotateZ(${-3 + Math.sin(f / 30) * 1.5}deg) scale(${0.8 + 0.2 * Math.min(1, gift)})`}}>
          <div style={{width: 640, height: 380, borderRadius: 32, background: `linear-gradient(135deg, ${C.blue}, ${C.accent} 50%, ${C.orange} 80%, ${C.peach})`, boxShadow: '0 30px 60px rgba(90,40,35,0.3)', padding: '40px 46px', boxSizing: 'border-box', position: 'relative', overflow: 'hidden'}}>
            <div style={{position: 'absolute', right: -60, top: -60, width: 260, height: 260, borderRadius: 130, background: 'rgba(255,255,255,0.18)'}} />
            <div style={{fontFamily: F.mono, fontSize: 22, color: 'rgba(255,255,255,0.85)'}}>FREE · 1 MONTH</div>
            <div style={{marginTop: 30, fontFamily: F.sans, fontWeight: 300, fontSize: 40, color: '#fff'}}>Google</div>
            <div style={{fontFamily: F.sans, fontWeight: 700, fontSize: 96, color: '#fff', letterSpacing: '-0.04em', lineHeight: 1}}>AI Pro</div>
            <div style={{position: 'absolute', left: 46, bottom: 36, fontFamily: F.sans, fontSize: 24, color: 'rgba(255,255,255,0.9)'}}>subscription · on us</div>
          </div>
          <Sparkle size={56} color="#fff" style={{right: 20, bottom: 40}} />
        </div>
      )}
      {/* comment box */}
      {f >= tComment - 8 && (
        <Appear at={tComment - 6} from="up" style={{position: 'absolute', left: 1000, top: 560}}>
          <Glass style={{width: 640, height: 130}}>
            <div style={{display: 'flex', alignItems: 'center', gap: 18, padding: '0 26px', height: 130}}>
              <div style={{width: 64, height: 64, borderRadius: 32, background: `linear-gradient(135deg, ${C.peach}, ${C.orange})`, flexShrink: 0}} />
              <div style={{fontFamily: F.sans, fontSize: 26, color: C.ink, lineHeight: 1.35}}>
                <Typewriter text={'I am a creator…\nwant to learn AI editing!'} start={tComment} cpf={0.9} style={{fontFamily: F.sans, fontSize: 26}} />
              </div>
            </div>
          </Glass>
          {f >= tNow - 4 && (
            <Appear at={tNow} from="scale" style={{position: 'absolute', right: -24, top: -28}}>
              <Pill size={24} bg={C.accent} color="#fff" border="none"><Icon name="chat" size={26} color="#fff" /> comment now</Pill>
            </Appear>
          )}
        </Appear>
      )}
    </Camera>
  );
};
