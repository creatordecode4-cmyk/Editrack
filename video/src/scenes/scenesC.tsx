import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate, random} from 'remotion';
import {C, F, clamp01, smoother, easeOutCubic, easeInOutCubic, easeOutExpo, lerp} from '../theme';
import {Appear, Glass, Pill, Orb, Sparkle, Icon, IconBubble, Typewriter, Strike, Camera, Glow, useIn} from '../components/ui';
import {CodeWindow} from './scenesB';
import type {SP} from './scenesA';

/* ---------- S10 EXPORT: code → animations → MP4 ---------- */
export const Export: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tAnim = c('animations', 20);
  const tMp4 = c('mp4', 80);
  const prog = clamp01((f - tMp4) / 40);
  return (
    <Camera dur={len} to={1.05}>
      <Appear at={0} from="left" style={{position: 'absolute', left: 130, top: 150, transform: 'scale(0.85)', transformOrigin: 'left top'}}>
        <CodeWindow start={-40} w={760} title="Video.tsx" />
      </Appear>
      {/* arrow */}
      <svg width={300} height={120} style={{position: 'absolute', left: 810, top: 330}}>
        <path d="M10,60 C100,10 180,110 270,60" fill="none" stroke={C.blue} strokeWidth={4} strokeLinecap="round" strokeDasharray="300" strokeDashoffset={300 * (1 - smoother(clamp01((f - tAnim) / 18)))} />
        <path d="M250,45 L272,60 L252,78" fill="none" stroke={C.blue} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" opacity={clamp01((f - tAnim - 14) / 4)} />
      </svg>
      {/* animated preview card */}
      <Appear at={tAnim} from="scale" style={{position: 'absolute', left: 1120, top: 150}}>
        <Glass style={{width: 660, height: 420}}>
          <div style={{position: 'absolute', inset: 20, borderRadius: 18, background: `linear-gradient(135deg, ${C.peach}, ${C.orange} 60%, ${C.blue})`, overflow: 'hidden'}}>
            {[0, 1, 2].map((k) => {
              const p = (f / 40 + k / 3) % 1;
              return <div key={k} style={{position: 'absolute', left: `${10 + k * 30}%`, top: `${80 - 70 * p}%`, width: 70, height: 70, borderRadius: 20, background: 'rgba(255,255,255,0.55)', transform: `rotate(${p * 180}deg)`, opacity: Math.sin(Math.PI * p)}} />;
            })}
            <div style={{position: 'absolute', left: 30, bottom: 30, fontFamily: F.sans, fontWeight: 700, fontSize: 48, color: '#fff', letterSpacing: '-0.03em'}}>
              code → <span style={{fontFamily: F.serif, fontStyle: 'italic', fontWeight: 400}}>animation</span>
            </div>
          </div>
        </Glass>
      </Appear>
      {/* export to MP4 */}
      <Appear at={tMp4 - 4} from="up" style={{position: 'absolute', left: 1120, top: 610}}>
        <Glass style={{width: 660, height: 110}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 20, padding: '0 26px', height: 110}}>
            <IconBubble name="film" size={64} tone="warm" />
            <div style={{flex: 1}}>
              <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: F.mono, fontSize: 24, color: C.ink}}>
                <span>export → final.MP4</span>
                <span style={{color: prog >= 1 ? C.green : C.accent}}>{prog >= 1 ? '✓ done' : `${Math.round(prog * 100)}%`}</span>
              </div>
              <div style={{marginTop: 12, height: 14, borderRadius: 7, background: 'rgba(181,97,94,0.12)'}}>
                <div style={{height: '100%', width: `${prog * 100}%`, borderRadius: 7, background: `linear-gradient(90deg, ${C.orange}, ${C.accent})`}} />
              </div>
            </div>
          </div>
        </Glass>
      </Appear>
    </Camera>
  );
};

/* ---------- S11 FRAMES: individual frames generated → merged into final video ---------- */
export const Frames: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tFrames = c('frames1', 30);
  const tMerge = c('merge', 110);
  const tFinal = c('final', 140);
  const N = 9;
  const merge = smoother(clamp01((f - tMerge) / 26));
  const final = useIn(tFinal - 4, 12);
  return (
    <Camera dur={len} to={1.04}>
      <div style={{position: 'absolute', left: 0, right: 0, top: 110, textAlign: 'center', fontFamily: F.mono, fontSize: 26, color: C.inkMuted, opacity: 1 - merge}}>
        behind the scenes · generating frames {String(Math.min(N, Math.max(0, Math.floor((f - tFrames) / 5) + 1))).padStart(3, '0')}/{String(N).padStart(3, '0')}
      </div>
      {Array.from({length: N}).map((_, i) => {
        const col = i % 3, row = Math.floor(i / 3);
        const gx = 470 + col * 340, gy = 175 + row * 175;
        const born = tFrames + i * 5;
        const p = easeOutCubic(clamp01((f - born) / 10));
        if (f < born) return null;
        const x = lerp(gx, 790, merge), y = lerp(gy, 290, merge);
        const rot = lerp((random(i) - 0.5) * 10, 0, merge);
        return (
          <div key={i} style={{position: 'absolute', left: x, top: y, width: 320, height: 160, opacity: p * (1 - clamp01((merge - 0.85) / 0.15)), transform: `scale(${0.8 + 0.2 * p}) rotate(${rot}deg)`, filter: p < 1 ? `blur(${(1 - p) * 8}px)` : undefined}}>
            <Glass style={{width: '100%', height: '100%', borderRadius: 18}} alpha={0.7}>
              <div style={{position: 'absolute', inset: 10, borderRadius: 12, background: `linear-gradient(${120 + i * 8}deg, ${C.peach}, ${C.orange} ${40 + i * 4}%, ${C.blue})`}}>
                <div style={{position: 'absolute', left: `${8 + i * 9}%`, top: '30%', width: 50, height: 50, borderRadius: 25, background: 'rgba(255,255,255,0.75)'}} />
              </div>
              <div style={{position: 'absolute', left: 18, top: 14, fontFamily: F.mono, fontSize: 18, color: '#fff', textShadow: '0 1px 4px rgba(0,0,0,0.35)'}}>frame_{String(i + 1).padStart(3, '0')}</div>
            </Glass>
          </div>
        );
      })}
      {/* merge flash */}
      {merge > 0.6 && merge < 1 && <div style={{position: 'absolute', left: 870, top: 300, width: 180, height: 180, borderRadius: 90, background: `radial-gradient(circle, rgba(255,255,255,${Math.sin(Math.PI * (merge - 0.6) / 0.4)}) 0%, transparent 70%)`, transform: 'scale(4)'}} />}
      {/* final video card */}
      {f >= tFinal - 6 && (
        <div style={{position: 'absolute', left: 560, top: 150, width: 800, height: 450, opacity: clamp01(final * 1.5), transform: `scale(${0.85 + 0.15 * Math.min(1, final)})`}}>
          <Glass style={{width: '100%', height: '100%'}}>
            <div style={{position: 'absolute', inset: 18, borderRadius: 18, background: `linear-gradient(135deg, ${C.blue}, ${C.orange} 55%, ${C.peach})`, overflow: 'hidden'}}>
              <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                <div style={{width: 110, height: 110, borderRadius: 55, background: 'rgba(255,255,255,0.9)', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 10px 40px rgba(0,0,0,0.2)'}}>
                  <Icon name="play" size={54} color={C.accent} />
                </div>
              </div>
              <div style={{position: 'absolute', left: 24, bottom: 20, right: 24, height: 8, borderRadius: 4, background: 'rgba(255,255,255,0.35)'}}>
                <div style={{width: `${clamp01((f - tFinal) / 60) * 100}%`, height: '100%', borderRadius: 4, background: '#fff'}} />
              </div>
            </div>
          </Glass>
          <div style={{position: 'absolute', left: -60, top: -40}}>
            <Pill size={26} bg={C.ink} color="#fff" border="none">
              <Icon name="check" size={28} color={C.peach} /> final.mp4
            </Pill>
          </div>
          <Orb size={90} style={{right: -50, bottom: -40}} pulse={clamp01(1 - (f - tFinal) / 12)} />
        </div>
      )}
    </Camera>
  );
};

/* ---------- S12 FREE ---------- */
export const Free: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tBest = c('best', 2);
  const tItems = [c('remotion3', 30), c('hyperframes3', 40), c('antigravity3', 55)];
  const tFree = c('free1', 75);
  const tFree2 = c('free2', 140);
  const pop = useIn(tFree - 2, 9, 0.7);
  const pop2 = clamp01(1 - Math.abs(f - tFree2) / 10);
  const items = ['Remotion', 'Hyperframes', 'Google Anti-Gravity'];
  return (
    <Camera dur={len} to={1.06}>
      <Appear at={tBest} from="up" style={{position: 'absolute', left: 0, right: 0, top: 110, textAlign: 'center'}}>
        <span style={{fontFamily: F.serif, fontStyle: 'italic', fontSize: 70, color: C.ink}}>and the best part…</span>
      </Appear>
      <div style={{position: 'absolute', left: 0, right: 0, top: 230, display: 'flex', justifyContent: 'center', gap: 30}}>
        {items.map((t, i) => (
          <Appear key={t} at={tItems[i]} from="up">
            <Pill size={32}>
              <Icon name={['play', 'layers', 'bolt'][i]} size={34} color={C.accent} /> {t}
              {f > tFree + 6 && (
                <span style={{marginLeft: 8, fontFamily: F.mono, fontSize: 24, color: '#fff', background: C.green, borderRadius: 999, padding: '4px 14px', transform: `scale(${0.6 + 0.4 * easeOutCubic(clamp01((f - tFree - 6 - i * 4) / 8))})`, display: 'inline-block'}}>₹0</span>
              )}
            </Pill>
          </Appear>
        ))}
      </div>
      {f >= tFree - 3 && (
        <div style={{position: 'absolute', left: 0, right: 0, top: 360, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 30}}>
          <div style={{transform: `scale(${(0.4 + 0.6 * pop) * (1 + 0.06 * pop2)}) translateY(${(1 - Math.min(1, pop)) * -80}px)`, opacity: clamp01(pop * 2)}}>
            <span
              style={{
                fontFamily: F.sans, fontWeight: 700, fontSize: 290, letterSpacing: '-0.05em', lineHeight: 1,
                background: `linear-gradient(100deg, ${C.blue}, ${C.accent} 45%, ${C.orange} 70%, ${C.peach})`, WebkitBackgroundClip: 'text', color: 'transparent',
                filter: `drop-shadow(0 0 ${20 + 30 * pop2}px rgba(255,157,126,0.8))`,
              }}
            >
              FREE
            </span>
          </div>
        </div>
      )}
      <Sparkle size={70} style={{left: 1470, top: 400, opacity: clamp01((f - tFree) / 6)}} />
      <Sparkle size={44} color={C.blue} style={{left: 420, top: 640, opacity: clamp01((f - tFree - 6) / 6)}} />
      <Orb size={110} style={{left: 300, top: 380}} pulse={pop2} />
    </Camera>
  );
};

/* ---------- S13-14 WARNING (dark): not as easy + bad prompt result ---------- */
export const Warning: React.FC<SP> = ({len, c}) => {
  const f = useCurrentFrame();
  const tEasy = c('easy', 4);
  const tUpload = c('upload', 60);
  const tType = c('type', 100);
  const tBad = c('bekaar', 190);
  const phase2 = f >= tUpload - 16;
  return (
    <Camera dur={len} to={1.04}>
      {!phase2 && (
        <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', paddingBottom: 280}}>
          <Appear at={0} from="scale">
            <div style={{display: 'flex', alignItems: 'center', gap: 40}}>
              <IconBubble name="warn" size={130} tone="warm" />
              <div>
                <div style={{fontFamily: F.sans, fontWeight: 300, fontSize: 50, color: '#F2C8B7'}}>but honestly…</div>
                <div style={{fontFamily: F.sans, fontWeight: 700, fontSize: 112, color: '#FFF3EC', letterSpacing: '-0.035em', lineHeight: 1.05}}>
                  it's <span style={{fontFamily: F.serif, fontStyle: 'italic', fontWeight: 400, color: C.accentGlow}}>not</span> as easy
                </div>
                <div style={{fontFamily: F.sans, fontWeight: 600, fontSize: 60, color: '#F2C8B7', letterSpacing: '-0.02em'}}>as it sounds.</div>
              </div>
            </div>
          </Appear>
        </AbsoluteFill>
      )}
      {phase2 && (
        <>
          {/* upload card */}
          <Appear at={tUpload - 14} from="left" style={{position: 'absolute', left: 200, top: 160}}>
            <Glass dark style={{width: 520, height: 300}}>
              <div style={{padding: 34}}>
                <div style={{fontFamily: F.mono, fontSize: 22, color: '#E7B4A6'}}>upload</div>
                <div style={{marginTop: 18, height: 150, borderRadius: 18, border: '2px dashed rgba(255,214,200,0.45)', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 18}}>
                  <Icon name="video" size={56} color="#FFD3B8" />
                  <span style={{fontFamily: F.sans, fontSize: 30, color: '#FFF3EC'}}>raw_video.mp4</span>
                </div>
                <div style={{marginTop: 18, height: 10, borderRadius: 5, background: 'rgba(255,255,255,0.1)'}}>
                  <div style={{height: '100%', width: `${clamp01((f - tUpload) / 30) * 100}%`, borderRadius: 5, background: C.orange}} />
                </div>
              </div>
            </Glass>
          </Appear>
          {/* prompt pill */}
          <Appear at={tType - 10} from="up" style={{position: 'absolute', left: 200, top: 500}}>
            <Glass dark style={{width: 820, height: 96, borderRadius: 48}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 18, padding: '0 30px', height: 96}}>
                <Icon name="chat" size={36} color="#FFD3B8" />
                <Typewriter text="please edit this video for me" start={tType} cpf={1.1} style={{fontSize: 32, color: '#FFF3EC'}} />
                <div style={{marginLeft: 'auto', width: 56, height: 56, borderRadius: 28, background: C.accent, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                  <Icon name="send" size={28} color="#fff" />
                </div>
              </div>
            </Glass>
          </Appear>
          {/* bad result */}
          <Appear at={tBad - 30} from="right" style={{position: 'absolute', left: 1120, top: 160}}>
            <Glass dark style={{width: 600, height: 440}}>
              <div style={{position: 'absolute', inset: 20, borderRadius: 18, overflow: 'hidden', background: '#5A2E2E'}}>
                {/* pixelated mush */}
                {Array.from({length: 8 * 6}).map((_, i) => (
                  <div key={i} style={{position: 'absolute', left: `${(i % 8) * 12.5}%`, top: `${Math.floor(i / 8) * 16.66}%`, width: '12.6%', height: '16.8%', background: `hsl(${10 + random(i) * 25}, ${25 + random(i + 9) * 25}%, ${30 + random(i + 3) * 30}%)`}} />
                ))}
                <div style={{position: 'absolute', left: 20, top: 16, fontFamily: F.mono, fontSize: 20, color: '#FFD3B8'}}>output.mp4 · 240p</div>
              </div>
              {f >= tBad - 4 && (
                <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                  <Appear at={tBad - 2} from="scale">
                    <Pill size={34} bg={C.red} color="#fff" border="none">
                      <Icon name="x" size={36} color="#fff" /> bekaar quality
                    </Pill>
                  </Appear>
                </div>
              )}
            </Glass>
          </Appear>
        </>
      )}
    </Camera>
  );
};
