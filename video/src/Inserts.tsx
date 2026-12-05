import React from 'react';
import {AbsoluteFill, Freeze, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {a, E, HAND, MONO, SANS, TONES} from './theme';
import {Chip} from './lib';

/* Two short cut-ins in the hook, each cut into the master in a silent gap (see edit/splice_inserts.py).
   Like the creator montage, each one starts and ends on a still of the master frame it replaces,
   so the cuts are invisible: the frame softens and sinks back, the insert plays, the frame returns. */

const tone = TONES.blue;
const OUT = 16;

/** the master frame under the insert: blurred and pushed back while the insert plays */
const Base: React.FC<{f: number; total: number; src: string; IN?: number}> = ({f, total, src, IN = 10}) => {
  const back = a(f, 0, IN, 0, 1, E.inOut) * (1 - a(f, total - OUT, OUT - 1, 0, 1, E.inOut));
  return (
    <>
      <AbsoluteFill style={{transform: `scale(${1 - 0.07 * back})`, filter: `blur(${16 * back}px)`}}>
        <Img src={staticFile(src)} style={{width: '100%', height: '100%'}} />
      </AbsoluteFill>
      <AbsoluteFill style={{background: `rgba(232,230,250,${0.42 * back})`}} />
    </>
  );
};

/* ---------------- PC players, still waiting (after "And people who have a PC…?") ---------------- */
// cards: behind first, front last. x/y = centre, r = resting tilt
const PC = [
  {src: 'pc/pc3.png', x: 590, y: 520, r: -7, s: 0.84, at: 8},
  {src: 'pc/pc2.png', x: 1330, y: 520, r: 6, s: 0.84, at: 15},
  {src: 'pc/pc1.png', x: 960, y: 585, r: -1.5, s: 1, at: 22},
];
const CW = 700, CH = 585; // card size (images are 910x760)
export const SNORE_AT = 46; // the Zzz start, with a snore (used by the audio mix)
export const TROMBONE_AT = 24; // sad trombone starts as the front card lands (used by the audio mix)
export const PC_FRAMES = 160;

/** three Z's drift up from his head (card coords: head near 100,120), one after another, looping */
const Zzz: React.FC<{f: number; fade: number}> = ({f, fade}) => {
  if (f < 0) return null;
  return (
    <>
      {[0, 1, 2].map((k) => {
        const life = (f - k * 9) % 54;
        if (f - k * 9 < 0) return null;
        const p = life / 54;
        const op = Math.min(1, p * 5) * Math.min(1, (1 - p) * 3) * fade;
        return (
          <div key={k} style={{position: 'absolute', left: 120 + k * 34 + p * 50 + Math.sin(p * 6 + k) * 10, top: 70 - k * 38 - p * 90, fontFamily: HAND, fontWeight: 700,
            fontSize: 66 + k * 24, color: '#fff', opacity: op, textShadow: `0 3px 10px rgba(${tone.sh},0.55)`, transform: `rotate(${-12 + k * 6}deg)`}}>
            z
          </div>
        );
      })}
    </>
  );
};

export const PcSad: React.FC = () => {
  const f = useCurrentFrame();
  const out = a(f, PC_FRAMES - OUT - 4, OUT, 0, 1, E.in);
  const sad = a(f, 30, 90, 0, 1, E.inOut) * (1 - out); // the mood drains: cards lose colour, edges darken
  const head = a(f, 6, 12, 0, 1, E.out) * (1 - out);
  // camera: slow pan right-to-left with a push-in and a gentle sway
  const cam = a(f, 0, PC_FRAMES, 0, 1, E.inOut);
  const panX = 50 - 100 * cam, sway = Math.sin(f / 21) * 4, push = 1 + 0.07 * cam, camR = Math.sin(f / 33) * 0.4;
  return (
    <AbsoluteFill style={{background: '#e8e6f8', overflow: 'hidden'}}>
      <Base f={f} total={PC_FRAMES} src="inserts/base_255.png" />
      <div style={{position: 'absolute', top: 70, left: 0, right: 0, display: 'flex', justifyContent: 'center', opacity: head, transform: `translateY(${(1 - head) * -16}px)`}}>
        <Chip tone={tone} size={26} mono style={{letterSpacing: '0.12em', fontWeight: 700, fontFamily: MONO}}>
          PC PLAYERS RIGHT NOW
        </Chip>
      </div>
      {PC.map((c, i) => {
        const pin = a(f, c.at, 14, 0, 1, E.heavy);
        const lift = a(f, PC_FRAMES - OUT - 6 + (2 - i) * 2, OUT - 4, 0, 1, E.in);
        const drift = i === 2 ? a(f, c.at, 130, 0, 1) * 0.04 : 0; // slow push-in on the front card
        const rot = c.r + (1 - pin) * (i % 2 ? 9 : -9);
        const y = c.y + (1 - pin) * 760 - lift * 70;
        const sc = c.s * (0.9 + 0.1 * pin) * (1 + drift);
        return (
          <div key={i} style={{position: 'absolute', left: c.x - CW / 2 + panX * (i === 2 ? 1 : 0.55) + (c.x - 960) * (push - 1), top: y - CH / 2 + sway * (i === 2 ? 1 : 0.6) + (c.y - 540) * (push - 1), width: CW, height: CH, transform: `rotate(${rot + camR}deg) scale(${sc * push})`, opacity: Math.min(1, pin * 2) * (1 - lift), zIndex: i}}>
            <div style={{position: 'absolute', inset: 0, borderRadius: 18, overflow: 'hidden', border: '5px solid rgba(255,255,255,0.96)', background: '#222',
              boxShadow: `0 2px 4px rgba(${tone.sh},0.12), 0 24px 50px -16px rgba(${tone.sh},0.5), 0 60px 110px -40px rgba(${tone.sh},0.5)`}}>
              <Img src={staticFile(c.src)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: `saturate(${1 - 0.55 * sad}) brightness(${1 - 0.08 * sad})`}} />
              <div style={{position: 'absolute', inset: 0, background: `radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 45%, rgba(10,14,40,${0.45 * sad}) 100%)`}} />
            </div>
            {i === 2 ? <Zzz f={f - SNORE_AT} fade={1 - out} /> : null}
          </div>
        );
      })}
      {/* the punchline, hand-written under the front card */}
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 34, display: 'flex', justifyContent: 'center', zIndex: 5}}>
        <div style={{fontFamily: HAND, fontSize: 84, fontWeight: 700, color: tone.ink, opacity: a(f, 44, 10) * (1 - out), transform: `translateY(${(1 - a(f, 44, 14, 0, 1, E.out)) * 20}px) rotate(-2deg)`}}>
          Still waiting… <span style={{color: '#E5484D'}}>13 years</span>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- Mobile players: "GTA 6 mod APK download" (his own phone clip) ---------------- */
export const MOB_CLIP = 138; // frames of public/inserts/mobile.mp4 that play (4.6 s)
const MIN = 10; // in: base sinks back, card flies in
export const MOB_FRAMES = MIN + MOB_CLIP + OUT;
const QUERY = 'GTA 6 mod APK download';
// word start times (clip seconds) while he says it, measured from the clip's speech (0.2 s - 2.8 s)
const WORDS_AT = [0.25, 0.7, 1.2, 1.7, 2.2];
export const STUCK_AT = 104; // the download bar freezes at 99% here, with a falling cartoon whistle (used by the audio mix)
const PUNCH_AT = 2.2; // clip second of "download": the camera punches in on his hand and phone
const VW = 1380, VH = VW * 9 / 16;

export const MobileClip: React.FC = () => {
  const f = useCurrentFrame();
  const t = (f - MIN) / 30; // clip time
  const pin = a(f, 0, 14, 0, 1, E.heavy);
  const out = a(f, MOB_FRAMES - OUT, OUT - 1, 0, 1, E.in);
  const words = QUERY.split(' ');
  const shown = words.slice(0, WORDS_AT.filter((w) => t >= w).length).join(' ');
  const typing = Math.floor(f / 8) % 2 === 0 && shown.length < QUERY.length;
  // camera: slow push-in with a little handheld drift, then a punch-in on "download"
  const push = a(f, 0, MOB_FRAMES, 0, 1, E.inOut);
  const camX = Math.sin(f / 23) * 7 + Math.sin(f / 9.7) * 2;
  const camY = Math.cos(f / 19) * 5 + Math.sin(f / 8.3) * 1.5;
  const camR = Math.sin(f / 31) * 0.35;
  const punch = a(f, MIN + PUNCH_AT * 30, 7, 0, 1, E.out);
  const dl = a(f, 80, 10, 0, 1, E.back); // download chip pops up after "download"
  const pct = Math.round(a(f, 84, STUCK_AT - 84, 0, 99, E.out));
  const stuck = f >= STUCK_AT;
  const shake = stuck ? Math.sin((f - STUCK_AT) * 1.9) * 7 * Math.max(0, 1 - (f - STUCK_AT) / 12) : 0;
  const vid = <OffthreadVideo src={staticFile('inserts/mobile.mp4')} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />;
  return (
    <AbsoluteFill style={{background: '#e8e6f8', overflow: 'hidden'}}>
      <Base f={f} total={MOB_FRAMES} src="inserts/base_348.png" />
      <AbsoluteFill style={{transform: `translate(${camX}px, ${camY}px) scale(${1 + 0.06 * push}) rotate(${camR}deg)`}}>
      <div style={{position: 'absolute', left: 960 - VW / 2, top: 600 - VH / 2, width: VW, height: VH, transform: `translateY(${(1 - pin) * 700 - out * 60}px) scale(${(0.92 + 0.08 * pin) * (1 + 0.06 * out)}) rotate(${(1 - pin) * -4}deg)`, opacity: Math.min(1, pin * 2) * (1 - out)}}>
        <div style={{position: 'absolute', inset: 0, borderRadius: 22, overflow: 'hidden', border: '5px solid rgba(255,255,255,0.96)', background: '#1b1530',
          boxShadow: `0 2px 4px rgba(${tone.sh},0.1), 0 24px 50px -16px rgba(${tone.sh},0.45), 0 60px 110px -40px rgba(${tone.sh},0.45)`}}>
          <AbsoluteFill style={{transformOrigin: '50% 80%', transform: `scale(${1 + 0.22 * punch})`}}>
          {f < MIN ? (
            <Freeze frame={0}>{vid}</Freeze>
          ) : f >= MIN + MOB_CLIP ? (
            <Freeze frame={MOB_CLIP - 1}>{vid}</Freeze>
          ) : (
            <Sequence from={MIN} layout="none">{vid}</Sequence>
          )}
          </AbsoluteFill>
        </div>
        {/* search bar riding on the card's top edge, typed word by word as he says it */}
        <div style={{position: 'absolute', left: '50%', top: -58, transform: 'translateX(-50%)', display: 'flex', alignItems: 'center', gap: 18, padding: '20px 34px', minWidth: 760,
          background: '#fff', borderRadius: 60, boxShadow: `0 16px 40px -12px rgba(${tone.sh},0.5)`, fontFamily: SANS, fontSize: 46, fontWeight: 600, color: '#1d1a2e', letterSpacing: '-0.02em'}}>
          <svg width={42} height={42} viewBox="0 0 24 24" fill="none" stroke="#6b6790" strokeWidth={2.4} strokeLinecap="round"><circle cx={10.5} cy={10.5} r={6.5} /><path d="M15.5 15.5L21 21" /></svg>
          <span>{shown}<span style={{opacity: typing ? 1 : 0, color: tone.accentSolid}}>|</span></span>
        </div>
        {/* the joke: the "mod APK" download races to 99%… and stays there */}
        <div style={{position: 'absolute', left: '50%', bottom: 44, width: 640, marginLeft: -320, transform: `translate(${shake}px, ${(1 - dl) * 40}px) scale(${0.9 + 0.1 * dl})`, opacity: Math.min(1, dl * 2),
          background: 'rgba(255,255,255,0.97)', borderRadius: 28, padding: '22px 30px 24px', boxShadow: `0 18px 40px -12px rgba(${tone.sh},0.55)`, fontFamily: SANS}}>
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', fontSize: 34, fontWeight: 700, color: '#1d1a2e', letterSpacing: '-0.02em'}}>
            <span>GTA6_mod.apk</span>
            <span style={{fontFamily: MONO, fontSize: 32, color: tone.accentSolid, opacity: stuck && Math.floor((f - STUCK_AT) / 9) % 2 ? 0.35 : 1}}>{pct}%</span>
          </div>
          <div style={{marginTop: 14, height: 16, borderRadius: 8, background: '#e9e6f6', overflow: 'hidden'}}>
            <div style={{width: `${pct}%`, height: '100%', borderRadius: 8, background: tone.accent}} />
          </div>
          <div style={{marginTop: 10, fontFamily: HAND, fontSize: 38, fontWeight: 700, color: '#6b6790', opacity: a(f, STUCK_AT + 10, 8), transform: `rotate(-1.5deg)`}}>
            stuck at 99%… forever
          </div>
        </div>
      </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
