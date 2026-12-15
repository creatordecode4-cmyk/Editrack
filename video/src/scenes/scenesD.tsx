import React from 'react';
import {AbsoluteFill, useCurrentFrame, random} from 'remotion';
import {C, F, clamp01, smoother, easeOutCubic, lerp} from '../theme';
import {Appear, Glass, Pill, Orb, Sparkle, Icon, IconBubble, Typewriter, Camera, useIn} from '../components/ui';
import type {SP} from './scenesA';

/* ---------- S15 STYLE SKILL: train Anti-Gravity on your style ---------- */
export const StyleSkill: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tPro = c('professional', 6);
  const tTrain = c('train', 60);
  const tSkill = c('skill', 120);
  const train = clamp01((f - tTrain) / 70);
  return (
    <Camera dur={len} to={1.05}>
      <Appear at={tPro} from="up" style={{position: 'absolute', left: 0, right: 0, top: 110, display: 'flex', justifyContent: 'center', gap: 24}}>
        <Pill size={28}><Icon name="check" size={30} color={C.green} /> professional</Pill>
        <Pill size={28}><Icon name="eye" size={30} color={C.blue} /> visually engaging</Pill>
      </Appear>
      {/* model card being trained */}
      <Appear at={tTrain - 14} from="left" style={{position: 'absolute', left: 260, top: 240}}>
        <Glass style={{width: 620, height: 380}}>
          <div style={{padding: '36px 40px'}}>
            <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
              <IconBubble name="bolt" size={72} tone="warm" />
              <div>
                <div style={{fontFamily: F.sans, fontWeight: 700, fontSize: 44, color: C.accent, letterSpacing: '-0.02em'}}>Anti-Gravity</div>
                <div style={{fontFamily: F.mono, fontSize: 20, color: C.inkMuted}}>training on: your style</div>
              </div>
            </div>
            <div style={{marginTop: 34, display: 'flex', flexDirection: 'column', gap: 18}}>
              {['fonts', 'colours', 'pacing', 'transitions'].map((k, i) => {
                const p = clamp01(train * 4 - i * 0.7);
                return (
                  <div key={k} style={{display: 'flex', alignItems: 'center', gap: 16}}>
                    <span style={{width: 150, fontFamily: F.mono, fontSize: 22, color: C.ink}}>{k}</span>
                    <div style={{flex: 1, height: 12, borderRadius: 6, background: 'rgba(181,97,94,0.12)'}}>
                      <div style={{width: `${p * 100}%`, height: '100%', borderRadius: 6, background: `linear-gradient(90deg, ${C.orange}, ${C.accent})`}} />
                    </div>
                    <span style={{width: 34}}>{p >= 1 && <Icon name="check" size={26} color={C.green} />}</span>
                  </div>
                );
              })}
            </div>
          </div>
        </Glass>
      </Appear>
      {/* skill file */}
      <Appear at={tSkill - 10} from="right" style={{position: 'absolute', left: 1010, top: 260}}>
        <Glass style={{width: 640, height: 330}}>
          <div style={{padding: '34px 38px'}}>
            <Pill size={22} bg={C.ink} color="#fff" border="none"><Icon name="doc" size={24} color={C.peach} /> SKILL</Pill>
            <div style={{marginTop: 24, fontFamily: F.sans, fontWeight: 300, fontSize: 34, color: C.inkMuted}}>we'll use</div>
            <div style={{fontFamily: F.sans, fontWeight: 700, fontSize: 66, color: C.ink, letterSpacing: '-0.035em', lineHeight: 1.05}}>
              build the <span style={{fontFamily: F.serif, fontStyle: 'italic', fontWeight: 400, color: C.accent, textShadow: `0 0 24px ${C.accentGlow}`}}>style</span> skill
            </div>
            <div style={{marginTop: 16, fontFamily: F.mono, fontSize: 22, color: C.blue}}>/build-the-style</div>
          </div>
        </Glass>
        <Sparkle size={50} style={{right: -20, top: -24}} />
      </Appear>
      <Orb size={80} style={{left: 900, top: 560}} pulse={clamp01(1 - Math.abs(f - tSkill) / 12)} />
    </Camera>
  );
};

/* ---------- S16 HIRE ANALOGY: editor gets a brief + references ---------- */
export const Hire: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tHire = c('hire', 6);
  const tStraight = c('straight', 50);
  const tExplain = c('samjhate', 110);
  const tRefs = c('references1', 170);
  const tSame = c('same', 230);
  return (
    <Camera dur={len} to={1.05}>
      {/* editor card */}
      <Appear at={tHire} from="left" style={{position: 'absolute', left: 230, top: 170}}>
        <Glass style={{width: 520, height: 420}}>
          <div style={{padding: 38, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
            <div style={{width: 150, height: 150, borderRadius: 75, background: `linear-gradient(135deg, ${C.peach}, ${C.orange})`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 16px 40px rgba(90,40,35,0.2)'}}>
              <Icon name="user" size={84} color="#fff" stroke={2} />
            </div>
            <div style={{marginTop: 24, fontFamily: F.sans, fontWeight: 700, fontSize: 44, color: C.ink, letterSpacing: '-0.02em'}}>Video Editor</div>
            <Appear at={tHire + 10} from="scale">
              <Pill size={24} bg={C.green} color="#fff" border="none" style={{marginTop: 18}}><Icon name="check" size={26} color="#fff" /> hired</Pill>
            </Appear>
          </div>
        </Glass>
      </Appear>
      {/* wrong way: straight up edit */}
      {f < tExplain - 6 && (
        <Appear at={tStraight} from="right" out={tExplain - 12} style={{position: 'absolute', left: 900, top: 290}}>
          <Pill size={34} bg="rgba(255,255,255,0.92)" color={C.red}><Icon name="x" size={36} color={C.red} /> "bas video edit kar do"</Pill>
        </Appear>
      )}
      {/* right way: brief + references */}
      {f >= tExplain - 10 && (
        <>
          <Appear at={tExplain - 8} from="right" style={{position: 'absolute', left: 900, top: 160}}>
            <Glass style={{width: 520, height: 250}}>
              <div style={{padding: '30px 34px'}}>
                <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
                  <IconBubble name="doc" size={56} tone="cool" />
                  <span style={{fontFamily: F.sans, fontWeight: 700, fontSize: 36, color: C.ink}}>Style brief</span>
                </div>
                {['our editing style', 'pacing & tone', 'do / don’t'].map((t, i) => (
                  <Appear key={t} at={tExplain + 6 + i * 6} from="right" dist={16}>
                    <div style={{marginTop: 14, display: 'flex', alignItems: 'center', gap: 12, fontFamily: F.sans, fontSize: 25, color: C.ink}}>
                      <Icon name="check" size={26} color={C.blue} /> {t}
                    </div>
                  </Appear>
                ))}
              </div>
            </Glass>
          </Appear>
          {f >= tRefs - 10 && (
            <div style={{position: 'absolute', left: 900, top: 440, display: 'flex', gap: 18}}>
              {[0, 1, 2, 3].map((i) => (
                <Appear key={i} at={tRefs - 6 + i * 4} from="up">
                  <div style={{width: 118, height: 150, borderRadius: 18, background: `linear-gradient(${140 + i * 30}deg, ${[C.peach, C.sky, C.orange, C.blue][i]}, #fff)`, boxShadow: '0 12px 30px rgba(90,40,35,0.18)', border: '2px solid rgba(255,255,255,0.9)', display: 'flex', alignItems: 'flex-end', padding: 10}}>
                    <Icon name="play" size={26} color="#fff" />
                  </div>
                </Appear>
              ))}
              <Appear at={tRefs + 14} from="right" style={{alignSelf: 'center'}}>
                <Pill size={24}>references</Pill>
              </Appear>
            </div>
          )}
        </>
      )}
      {/* dashed handoff line */}
      {f >= tExplain && (
        <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0}}>
          <path d="M750,380 C820,380 830,285 900,285" fill="none" stroke={C.accent} strokeWidth={3} strokeDasharray="8 10" strokeDashoffset={-f * 1.2} opacity={clamp01((f - tExplain) / 10)} />
        </svg>
      )}
      {f >= tSame - 4 && (
        <Appear at={tSame} from="up" style={{position: 'absolute', left: 0, right: 0, top: 640, display: 'flex', justifyContent: 'center'}}>
          <Pill size={30} bg={C.ink} color="#fff" border="none"><Icon name="sparkle" size={30} color={C.peach} /> exactly same with AI</Pill>
        </Appear>
      )}
    </Camera>
  );
};

/* ---------- S17 STYLE DOC: style, preferences, fonts, colours ---------- */
export const StyleDoc: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tStyle = c('style3', 6);
  const tPref = c('preferences', 40);
  const tFonts = c('fonts', 60);
  const tColors = c('colors', 85);
  const sw = ['#B5615E', '#E7B4A6', '#FCD1BA', '#D9452B', '#2A1517'];
  return (
    <Camera dur={len} to={1.05}>
      <Appear at={0} from="up" style={{position: 'absolute', left: 460, top: 110}}>
        <Glass style={{width: 1000, height: 600}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 14, padding: '26px 34px', borderBottom: '1px solid rgba(181,97,94,0.15)'}}>
            <Icon name="doc" size={30} color={C.blue} />
            <span style={{fontFamily: F.mono, fontSize: 24, color: C.ink}}>STYLE.md</span>
            <span style={{marginLeft: 'auto', fontFamily: F.mono, fontSize: 20, color: C.inkMuted}}>teach the AI</span>
          </div>
          <div style={{padding: '24px 40px', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 26}}>
            <Appear at={tStyle} from="up">
              <Block title="Editing style" icon="film">
                <div style={{fontFamily: F.sans, fontSize: 26, color: C.ink}}>SaaS motion · glass UI · soft gradients</div>
              </Block>
            </Appear>
            <Appear at={tPref} from="up">
              <Block title="Preferences" icon="sparkle">
                <div style={{display: 'flex', gap: 10, flexWrap: 'wrap'}}>
                  {['fast cuts', 'word captions', 'no clutter'].map((t) => (
                    <Pill key={t} size={20}>{t}</Pill>
                  ))}
                </div>
              </Block>
            </Appear>
            <Appear at={tFonts} from="up">
              <Block title="Fonts" icon="type">
                <div style={{display: 'flex', alignItems: 'baseline', gap: 24}}>
                  <span style={{fontFamily: F.sans, fontWeight: 700, fontSize: 64, color: C.ink}}>Aa</span>
                  <span style={{fontFamily: F.serif, fontStyle: 'italic', fontSize: 64, color: C.accent}}>Aa</span>
                  <span style={{fontFamily: F.mono, fontSize: 40, color: C.blue}}>Aa</span>
                </div>
              </Block>
            </Appear>
            <Appear at={tColors} from="up">
              <Block title="Colours" icon="palette">
                <div style={{display: 'flex', gap: 12}}>
                  {sw.map((s, i) => {
                    const p = easeOutCubic(clamp01((f - tColors - 4 - i * 3) / 8));
                    return <div key={s} style={{width: 62, height: 62, borderRadius: 18, background: s, transform: `scale(${p})`, boxShadow: '0 8px 20px rgba(90,40,35,0.2)', border: '2px solid #fff'}} />;
                  })}
                </div>
              </Block>
            </Appear>
          </div>
        </Glass>
      </Appear>
      <Orb size={90} style={{left: 1420, top: 600}} />
    </Camera>
  );
};

const Block: React.FC<{title: string; icon: string; children: React.ReactNode}> = ({title, icon, children}) => (
  <div style={{borderRadius: 20, background: 'rgba(255,255,255,0.55)', border: '1px solid rgba(255,255,255,0.9)', padding: '20px 24px', height: 180, boxSizing: 'border-box'}}>
    <div style={{display: 'flex', alignItems: 'center', gap: 12, fontFamily: F.sans, fontWeight: 600, fontSize: 24, color: C.inkMuted, marginBottom: 18}}>
      <Icon name={icon} size={26} color={C.blue} /> {title}
    </div>
    {children}
  </div>
);

/* ---------- S18 REFERENCES: watch YouTube & Instagram, identify ---------- */
export const References: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tYT = c('youtube', 20);
  const tIdentify = c('identify', 120);
  const cols = 6, rows = 3;
  const picks = [2, 7, 15];
  const scanX = ((f / 3) % (cols + 2)) - 1;
  return (
    <Camera dur={len} to={1.06}>
      <Appear at={tYT - 4} from="up" style={{position: 'absolute', left: 0, right: 0, top: 100, display: 'flex', justifyContent: 'center', gap: 24}}>
        <Pill size={28}><Icon name="youtube" size={32} color={C.red} /> YouTube</Pill>
        <Pill size={28}><Icon name="insta" size={32} color={C.accent} /> Instagram</Pill>
      </Appear>
      <div style={{position: 'absolute', left: 300, top: 210, width: 1320, display: 'grid', gridTemplateColumns: `repeat(${cols}, 1fr)`, gap: 20}}>
        {Array.from({length: cols * rows}).map((_, i) => {
          const born = tYT + i * 2;
          const p = easeOutCubic(clamp01((f - born) / 10));
          const picked = picks.includes(i) && f >= tIdentify + picks.indexOf(i) * 6;
          const dim = f >= tIdentify && !picks.includes(i);
          return (
            <div key={i} style={{height: 150, borderRadius: 18, position: 'relative', opacity: p * (dim ? 0.4 : 1), transform: `scale(${(0.85 + 0.15 * p) * (picked ? 1.08 : 1)})`, background: `linear-gradient(${120 + random(i) * 90}deg, ${[C.peach, C.sky, C.orange, '#F2C8B7'][i % 4]}, #fff)`, border: picked ? `4px solid ${C.accent}` : '2px solid rgba(255,255,255,0.9)', boxShadow: picked ? `0 0 30px ${C.accentGlow}` : '0 10px 24px rgba(90,40,35,0.14)', filter: dim ? 'blur(2px)' : undefined}}>
              <div style={{position: 'absolute', left: 12, bottom: 10}}>
                <Icon name={i % 2 ? 'insta' : 'youtube'} size={26} color="#fff" />
              </div>
              {picked && (
                <div style={{position: 'absolute', right: -10, top: -10, width: 40, height: 40, borderRadius: 20, background: C.accent, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                  <Icon name="check" size={24} color="#fff" />
                </div>
              )}
            </div>
          );
        })}
      </div>
      {/* scanning orb */}
      {f < tIdentify + 20 && <Orb size={70} style={{left: 300 + scanX * 223, top: 380 + Math.sin(f / 10) * 120}} />}
      {f >= tIdentify && (
        <Appear at={tIdentify + 10} from="up" style={{position: 'absolute', left: 0, right: 0, top: 730, textAlign: 'center'}}>
          <span style={{fontFamily: F.serif, fontStyle: 'italic', fontSize: 60, color: C.ink}}>identify your style ✦</span>
        </Appear>
      )}
    </Camera>
  );
};
