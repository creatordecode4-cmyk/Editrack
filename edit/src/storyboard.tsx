import {AppWindow, Gamepad2, Globe} from 'lucide-react';
import React from 'react';
import edit from './data/edit.json';
import {IBars, IChat, IDevices, IFlow, IList, IProp, ISlots, IStat, IStep, ISteps, IType, OType, SceneProps} from './scenes/core';
import {IBug, IChapters, IComment, ICopy, ICredits, ICTA, ICube, IHook, ILag, ILeaks, ILoop, INext, INote, INotebook, IRepo, IStore, ITiles, IVersions} from './scenes/extra';
import {FPS, SpeakerMode} from './theme';

export type Beat = {
  at: string;
  speaker: SpeakerMode;
  /** light lavender canvas (UI inserts); default is the dark purple canvas */
  light?: boolean;
  cues?: string[];
  /** header label: string = set, null = hide. Carries forward when omitted. */
  sec?: string | null;
  step?: number;
  render?: (p: SceneProps) => React.ReactNode;
};

const marks = edit.marks as Record<string, number>;
const words = edit.words as {t: string; s: number; e: number}[];

/**
 * Time reference on the edited timeline:
 *   "name"        marker
 *   "name+1.2"    marker plus/minus seconds
 *   "name>word"   the first spoken word starting with `word` at/after the marker (so type lands on the word)
 */
export const T = (ref: string): number => {
  const w = /^(\w+?)>(.+)$/.exec(ref);
  if (w) {
    if (marks[w[1]] === undefined) throw new Error(`Unknown marker ${ref}`);
    const want = w[2].toLowerCase();
    const hit = words.find((x) => x.s >= marks[w[1]] - 0.02 && x.t.toLowerCase().replace(/[^a-z0-9-]/g, '').startsWith(want));
    if (!hit || hit.s - marks[w[1]] > 20) throw new Error(`No word "${w[2]}" after ${w[1]}`);
    return hit.s;
  }
  const m = /^(\w+?)([+-]\d+(\.\d+)?)?$/.exec(ref);
  if (!m || marks[m[1]] === undefined) throw new Error(`Unknown marker ${ref}`);
  return marks[m[1]] + (m[2] ? Number(m[2]) : 0);
};

export const BEATS: Beat[] = [
  // ───────── HOOK
  {at: 'h0', speaker: 'off', sec: null, render: (p) => <IHook {...p} />},
  {at: 'h1', speaker: 'off', cues: ['h1+0.1'], render: (p) => <IStat {...p} to={13} label="*saal* ka wait" />},
  {at: 'h2', speaker: 'off', cues: ['h2>ps5', 'h3>pc', 'h4>mobile'], render: (p) => <IDevices {...p} />},
  {at: 'h5', speaker: 'hero', cues: ['h5>gta', 'h5>na', 'h5>mobile'], render: (p) => <OType {...p} lines={[{t: 'GTA 6', size: 150, cue: 0}, {t: 'na PC,', size: 150, cue: 1}, {t: '*na mobile.*', size: 170, cue: 2}]} />},
  {at: 'h6', speaker: 'top', render: (p) => <IType {...p} kicker="Idea" lines={['Unke liye', '*ek game?*']} size={150} />},
  {at: 'h7', speaker: 'off', light: true, cues: ['h7>play', 'h7b'], render: (p) => <IStore {...p} />},
  {at: 'h8', speaker: 'top', cues: ['h8>decide', 'h8>jaisa'], render: (p) => <IType {...p} kicker="Decision" lines={['GTA 6 jaisa', '*ek game.*']} size={150} />},
  {at: 'h9', speaker: 'top', cues: ['h10'], render: (p) => <ICopy {...p} />},
  {at: 'h11', speaker: 'hero', cues: ['h11>kisme'], render: (p) => <OType {...p} lines={[{t: 'Kisme', size: 170, cue: 0}, {t: '*banaun?*', size: 200, cue: 0}]} />},
  {at: 'h12', speaker: 'off', cues: ['h12>phone'], render: (p) => <IProp {...p} prop="phone" kicker="Sirf" lines={['Phone', '*mein.*']} size={190} propSize={640} />},
  {at: 'h13', speaker: 'hero', cues: ['h13>kuch', 'h13>pagal'], render: (p) => <OType {...p} lines={[{t: 'Log bolenge', size: 124, cue: 0}, {t: '*pagal* hai.', size: 190, cue: 1}]} />},
  {at: 'h14', speaker: 'hero', cues: ['h14>gta', 'h14>mobile'], render: (p) => <OType {...p} lines={[{t: 'GTA 6 jaisa game,', size: 110, cue: 0}, {t: '*mobile* mein?', size: 170, cue: 1}]} />},
  {
    at: 'h15',
    speaker: 'off',
    cues: ['h15+0.5', 'h15>terah'],
    render: (p) => (
      <IBars
        {...p}
        kicker="Banne mein kitna time"
        rows={[
          {label: 'GTA 6', value: 1, text: '13 saal'},
          {label: 'Mera game', value: 0.04, text: '?', hot: true},
        ]}
      />
    ),
  },
  {at: 'h16', speaker: 'hero', cues: ['h16>high', 'h16>nahi'], render: (p) => <OType {...p} lines={[{t: 'Wahi quality?', size: 130, cue: 0}, {t: '*Nahi.*', size: 220, cue: 1}]} />},
  {at: 'h16a-0.7', speaker: 'top', cues: ['h16a', 'h16b', 'h16c'], render: (p) => <IList {...p} kicker="Mera goal" items={[{text: '*Mobile* pe chale'}, {text: '*PC* pe chale'}, {text: 'Acchi *quality*'}]} />},
  {at: 'h17', speaker: 'hero', cues: ['h18', 'h18b'], render: (p) => <OType {...p} lines={[{t: 'Negativity', size: 180, cue: 0}]} strike={1} />},
  {at: 'h19', speaker: 'hero', cues: ['h20', 'h20>try'], render: (p) => <OType {...p} lines={[{t: 'Ek baar', size: 150, cue: 0}, {t: '*try* karte hain.', size: 150, cue: 1}]} />},
  {at: 'h21', speaker: 'off', cues: ['h21+0.2'], render: (p) => <IType {...p} prop="city" kicker="Is video mein" lines={['AI se', '*game* banana.']} size={170} sub="Poora process, step by step" />},

  // ───────── STRUCTURE
  {at: 's0', speaker: 'top', sec: 'Plan', step: 0, cues: ['s0b'], render: (p) => <INote {...p} />},
  {at: 's1', speaker: 'hero', cues: ['s1>structure', 's1>nahi'], render: (p) => <OType {...p} lines={[{t: 'Structure?', size: 160, cue: 0}, {t: '*Zero.*', size: 230, cue: 1}]} />},
  {at: 's1b', speaker: 'hero', cues: ['s1b>exam', 's1b>haal'], render: (p) => <OType {...p} lines={[{t: 'Exam wala', size: 160, cue: 0}, {t: '*haal.*', size: 230, cue: 1}]} />},
  {at: 's2', speaker: 'top', cues: ['s2b'], render: (p) => <IStat {...p} kicker="Pehle planning" text="1–2" label="*ghante*" sub="sirf structure pe" />},
  {at: 's3', speaker: 'top', cues: ['s4', 's5', 's6', 's7', 's8'], render: (p) => <ISteps {...p} reveal />},
  {at: 's10', speaker: 'hero', cues: ['s10>kami', 's10>comment'], render: (p) => <OType {...p} lines={[{t: 'Kami lage?', size: 150, cue: 0}, {t: '*Comment* karo.', size: 160, cue: 1}]} />},

  // ───────── STEP 1
  {at: 'a0', speaker: 'off', sec: 'Story', step: 1, render: (p) => <IStep {...p} n={1} lines={['*Story*']} prop="phone" />},
  {at: 'a1', speaker: 'off', light: true, cues: ['a1+0.2'], render: (p) => <IChat {...p} app="Claude" speed={2.4} prompt="Open-world game ki story likho" reply={['Chapter 1: sheher mein pehla din', '~92', '~76']} />},
  {at: 'a2', speaker: 'hero', cues: ['a2>ai', 'a2>nahi'], render: (p) => <OType {...p} lines={[{t: 'AI se story?', size: 140, cue: 0}, {t: '*Sahi nahi.*', size: 190, cue: 1}]} />},
  {
    at: 'a3',
    speaker: 'top',
    cues: ['a3+0.3', 'a3+0.9', 'a4'],
    render: (p) => (
      <IBars
        {...p}
        kicker="Time kam tha"
        rows={[
          {label: 'Main, aaram se', value: 0.34, text: 'baad mein', hot: true},
          {label: 'Koi aur', value: 0.22, text: 'pehle', grow: 2},
        ]}
      />
    ),
  },
  {at: 'a5', speaker: 'top', light: true, cues: ['a6b', 'a6c+1.1'], render: (p) => <IVersions {...p} name="Story" />},
  {at: 'a7', speaker: 'top', cues: ['a7b'], render: (p) => <ISteps {...p} tick={1} kicker="Progress" />},

  // ───────── STEP 2
  {at: 'b0', speaker: 'hero', cues: ['b0>toh', 'b0>second'], render: (p) => <OType {...p} lines={[{t: 'Ab', size: 150, cue: 0}, {t: '*step 2.*', size: 220, cue: 1}]} />},
  {at: 'b1', speaker: 'off', sec: 'Characters', step: 2, render: (p) => <IStep {...p} n={2} lines={['*Characters*']} prop="clay" />},
  {at: 'b2', speaker: 'top', cues: ['b2+0.2', 'b3', 'b4'], render: (p) => <IFlow {...p} kicker="Character kaise bana" nodes={[{label: 'Story', sub: 'Claude ko kahani di'}, {label: '*Prompt*', sub: 'Claude ne likha'}, {label: 'Gemini', sub: 'Image banayi'}]} />},
  {at: 'b5', speaker: 'off', light: true, render: (p) => <ISlots {...p} title={['Pehli baar mein', '*perfect?*']} slots={[{id: 'char_final', label: 'Character image'}]} h={560} />},
  {
    at: 'b6',
    speaker: 'off',
    light: true,
    cues: ['b6+0.2', 'b7', 'b7b', 'b6>bekar', 'b7>edit', 'b7c'],
    render: (p) => (
      <ISlots
        {...p}
        title={['Jo *asal* mein mila']}
        slots={[
          {id: 'char_try1', label: 'Try 1', cap: 'Bekar', ok: false},
          {id: 'char_try2', label: 'Try 2', cap: 'Edit kiya', ok: false},
          {id: 'char_try3', label: 'Try 3', cap: 'Phir nahi', ok: false},
        ]}
        h={420}
      />
    ),
  },
  {at: 'b8', speaker: 'top', light: true, cues: ['b8+0.5'], render: (p) => <IChat {...p} app="Claude" speed={1.5} note="Better brief" prompt="Character aisa chahiye, detail mein…" reply={['Naya prompt ready', '~88']} />},
  {at: 'b9', speaker: 'off', light: true, cues: ['b9-0.2', 'b9+0.4'], render: (p) => <ISlots {...p} title={['Ab *acche* results.']} slots={[{id: 'char_final', label: 'Character image', ok: true}]} h={600} />},
  {
    at: 'b10',
    speaker: 'off',
    light: true,
    render: (p) => (
      <ISlots
        {...p}
        title={['Sabka *banaya.*']}
        cols={2}
        slots={[
          {id: 'asset_char', label: 'Character'},
          {id: 'asset_car', label: 'Car'},
          {id: 'asset_building', label: 'Building'},
          {id: 'asset_props', label: 'Props'},
        ]}
        h={330}
      />
    ),
  },
  {at: 'b11', speaker: 'off', light: true, cues: ['b11+0.2', 'b11>clay'], render: (p) => <ISlots {...p} title={['Phir *clay* version.']} arrows slots={[{id: 'char_final', label: 'Image', cap: 'Image'}, {id: 'clay', label: '', cap: 'Clay', prop: 'clay'}]} h={480} />},
  {at: 'b12', speaker: 'hero', cues: ['b12>claude', 'b12b'], render: (p) => <OType {...p} lines={[{t: 'Claude +', size: 150, cue: 0}, {t: '*Blender*', size: 230, cue: 1}]} />},
  {at: 'b13', speaker: 'top', cues: ['b13+0.9', 'b14', 'b15', 'b15+1.5'], render: (p) => <IFlow {...p} kicker="Mera trick" nodes={[{label: 'Image'}, {label: '*Clay* version'}, {label: 'Claude ko do'}, {label: '*3D* model'}]} />},
  {at: 'b16', speaker: 'off', light: true, render: (p) => <ISlots {...p} title={['*Examples*']} slots={[{id: 'example1', label: 'Example 1', cap: 'Clay'}, {id: 'example2', label: 'Example 2', cap: '3D model'}]} h={560} />},
  {at: 'b17', speaker: 'off', light: true, cues: ['b17+0.2', 'b17>models'], render: (p) => <ISlots {...p} title={['Characters ke', '*3D models.*']} slots={[{id: 'char_model', label: '3D character model', ok: true}]} h={540} />},
  {at: 'b18', speaker: 'top', cues: ['b18b'], render: (p) => <ISteps {...p} done={1} tick={2} kicker="Progress" />},

  // ───────── STEP 3
  {at: 'c0', speaker: 'off', sec: 'Game build', step: 3, render: (p) => <IStep {...p} n={3} lines={['Story +', '*animation*']} prop="blockout" />},
  {at: 'c1', speaker: 'hero', cues: ['c1+0.4', 'c1b'], render: (p) => <OType {...p} lines={[{t: 'Pehle', size: 140, cue: 0}, {t: '*repository.*', size: 190, cue: 1}]} />},
  {at: 'c2', speaker: 'off', light: true, cues: ['c2b'], render: (p) => <IRepo {...p} file="ponytail" />},
  {at: 'c3', speaker: 'top', cues: ['c4'], render: (p) => <ICredits {...p} />},
  {at: 'c5', speaker: 'top', cues: ['c5+0.5', 'c6', 'c7'], render: (p) => <IList {...p} kind="num" kicker="Setup" items={[{text: '*GitHub* pe repository'}, {text: 'Claude mein aao'}, {text: '*Ponytail* ka code'}]} />},
  {at: 'c8', speaker: 'top', light: true, cues: ['c9', 'c9b'], render: (p) => <IChat {...p} app="Claude" note="Wahi purani chat" prompt="Chapter-wise prompt banao" attach={['Story', 'Models']} reply={['Chapter 1 ka prompt', '~90']} />},
  {at: 'c10', speaker: 'off', cues: ['c10+0.2', 'c11b'], render: (p) => <ISlots {...p} kicker="Pehla result" title={['Ekdum', '*bekar.*']} slots={[{id: 'first_build', label: 'First build', ok: false}]} h={520} />},
  {at: 'c12', speaker: 'hero', cues: ['c12>pehle', 'c13'], render: (p) => <OType {...p} lines={[{t: 'Pehle', size: 140, cue: 0}, {t: '*kathputli.*', size: 200, cue: 1}]} />},
  {at: 'c13b-0.4', speaker: 'off', render: (p) => <IProp {...p} prop="stickman" kicker="Pehle" lines={['*Stickman*']} size={190} propSize={640} sub="Characters aur places ka dhancha" />},
  {at: 'c14', speaker: 'off', cues: ['c14b', 'c14>buildings'], render: (p) => <IProp {...p} prop="blockout" kicker="Blockout" lines={['Boxes =', '*buildings*']} size={160} propSize={680} />},
  {at: 'c15', speaker: 'top', light: true, cues: ['c15b'], render: (p) => <IChat {...p} app="Claude" speed={1.5} note="Chapter-wise" prompt="Chapter 1 ki kahani ye hai…" reply={['Chapter 1 build ho raha hai', '~86']} />},
  {at: 'c16', speaker: 'top', cues: ['c17-1.3'], render: (p) => <IChapters {...p} kind="all" />},
  {at: 'c18', speaker: 'off', cues: ['c18b-0.5'], render: (p) => <IStat {...p} kicker="Mera game" to={10} label="*chapters*" />},
  {at: 'c19', speaker: 'top', render: (p) => <IChapters {...p} kind="one" />},
  {at: 'c20', speaker: 'top', cues: ['c20b'], render: (p) => <IStat {...p} kicker="Time laga" text="3–4" label="*din*" />},
  {at: 'c21', speaker: 'top', cues: ['c21b'], render: (p) => <ISteps {...p} done={2} tick={3} kicker="Progress" />},
  {at: 'c22', speaker: 'hero', cues: ['c22b', 'c22>kharab'], render: (p) => <OType {...p} lines={[{t: 'Dimaag', size: 180, cue: 0}, {t: '*kharab.*', size: 240, cue: 1}]} />},
  {at: 'c23', speaker: 'off', cues: ['c23b', 'c23b+0.6'], render: (p) => <IProp {...p} prop="bug" kicker="Build ke time" lines={['Bugs.', '*Bahut saare.*']} size={160} propSize={640} />},
  {at: 'c24', speaker: 'off', cues: ['c25'], render: (p) => <ICube {...p} />},
  {at: 'c26', speaker: 'top', cues: ['c26>quality', 'c27', 'c28'], render: (p) => <IList {...p} kicker="Jo jaldi notice hota hai" items={[{text: 'Quality', ok: false}, {text: 'Character ka *bolna*', ok: false}, {text: '*Chhoti-chhoti* cheezein', ok: false}]} />},
  {at: 'c29', speaker: 'top', cues: ['c29b', 'c29c', 'c29d'], render: (p) => <ILoop {...p} />},
  {
    at: 'c30',
    speaker: 'top',
    cues: ['c30+0.4', 'c30b-0.3'],
    render: (p) => (
      <IBars
        {...p}
        kicker="Isi cheez mein"
        rows={[
          {label: 'Laga', value: 1, text: '3–4 din', hot: true},
          {label: 'Ho sakta tha', value: 0.64, text: '2–3 din'},
        ]}
      />
    ),
  },

  // ───────── STEP 4
  {at: 'd0', speaker: 'off', sec: 'Bug fixing', step: 4, render: (p) => <IStep {...p} n={4} lines={['*Bug* fixing']} prop="bug" />},
  {at: 'd1', speaker: 'hero', cues: ['d1>aur', 'd1>detail'], render: (p) => <OType {...p} lines={[{t: 'Aur zyada', size: 150, cue: 0}, {t: '*detail* mein.', size: 180, cue: 1}]} />},
  {at: 'd2', speaker: 'top', cues: ['d2b'], render: (p) => <INotebook {...p} />},
  {at: 'd4', speaker: 'hero', cues: ['d4>do-teen', 'd4>bugs'], render: (p) => <OType {...p} lines={[{t: 'Top 3', size: 190, cue: 0}, {t: '*bugs.*', size: 250, cue: 1}]} />},
  {at: 'd5', speaker: 'top', render: (p) => <IBug {...p} n={1} lines={['Walking', '*style*']} sub="Chalta nahi, lunge maarta hai" kind="lunge" />},
  {at: 'd6', speaker: 'top', render: (p) => <IBug {...p} n={2} lines={['Body', '*posture*']} sub="Movement ekdum bekar" kind="stiff" />},
  {at: 'd7', speaker: 'top', cues: ['d7b'], render: (p) => <IBug {...p} n={3} lines={['Cube →', '*curve*']} sub="Saare objects + detailing" kind="curve" />},
  {at: 'd8', speaker: 'hero', cues: ['d8>dikkatein', 'd8>aati'], render: (p) => <OType {...p} lines={[{t: 'Dikkatein', size: 160, cue: 0}, {t: '*aati rahi.*', size: 190, cue: 1}]} />},
  {at: 'd9', speaker: 'top', cues: ['d9b', 'd9c'], render: (p) => <ILag {...p} />},
  {at: 'd11', speaker: 'off', light: true, cues: ['d11b'], render: (p) => <ISlots {...p} title={['Game', '*recording.*']} slots={[{id: 'gameplay', label: 'Gameplay', cap: 'Claude ne record kiya'}]} h={527} />},
  {
    at: 'd12',
    speaker: 'off',
    cues: ['d12+0.4', 'd12b-0.3'],
    render: (p) => (
      <IBars
        {...p}
        kicker="Total time"
        rows={[
          {label: 'GTA 6', value: 1, text: '13 saal'},
          {label: 'Mera game', value: 0.06, text: '7–8 din', hot: true},
        ]}
      />
    ),
  },

  // ───────── OUTRO
  {at: 'e0', speaker: 'top', sec: null, cues: ['e0+0.1', 'e0b', 'e0c'], render: (p) => <IComment {...p} lines={['Agla kya banaun?', 'Kaunsa app clone karun?', 'Kaunsa game clone karun?']} />},
  {at: 'e1', speaker: 'hero', cues: ['e1>ai', 'e1>trends'], render: (p) => <OType {...p} lines={[{t: 'AI ke', size: 170, cue: 0}, {t: '*trends.*', size: 240, cue: 1}]} />},
  {at: 'e2', speaker: 'off', cues: ['e2a', 'e2b', 'e2c'], render: (p) => <ITiles {...p} kicker="Bonus point" lines={['Kuch bhi', '*banao.*']} tiles={[{text: 'App', icon: <AppWindow size={110} strokeWidth={1.2} />}, {text: 'Website', icon: <Globe size={110} strokeWidth={1.2} />}, {text: 'Game', icon: <Gamepad2 size={116} strokeWidth={1.2} />}]} />},
  {at: 'e3-0.3', speaker: 'off', cues: ['e3', 'e3>privacy'], render: (p) => <IProp {...p} prop="shield" lines={['Security +', '*privacy.*']} size={160} propSize={640} sub="Zaroor rakhna" />},
  {at: 'e4', speaker: 'hero', cues: ['e4>tumhare', 'e4>fayde'], render: (p) => <OType {...p} lines={[{t: 'Tumhare', size: 150, cue: 0}, {t: '*fayde* ke liye.', size: 160, cue: 1}]} />},
  {at: 'e5', speaker: 'top', cues: ['e5b', 'e5c'], render: (p) => <ILeaks {...p} />},
  {at: 'e6', speaker: 'top', cues: ['e6>daal', 'e7'], render: (p) => <IStore {...p} hacked />},
  {at: 'e8', speaker: 'top', cues: ['e8a', 'e8b', 'e8c'], render: (p) => <IList {...p} kicker="Security pe dhyan do" items={[{text: 'Game *hack* nahi hoga'}, {text: 'Tum *safe*'}, {text: 'Tumhare log *safe*'}]} />},
  {at: 'e9', speaker: 'hero', cues: ['e9>haar', 'e9>nahi'], render: (p) => <OType {...p} lines={[{t: 'Haar', size: 190, cue: 0}, {t: '*nahi* manunga.', size: 170, cue: 1}]} />},
  {at: 'e10', speaker: 'top', render: (p) => <INext {...p} />},
  {at: 'e11', speaker: 'off', light: true, render: (p) => <ISlots {...p} title={['Ye raha', '*game.*']} slots={[{id: 'gameplay', label: 'Gameplay', cap: 'Phone se bana'}]} h={527} />},
  {at: 'e12', speaker: 'off', cues: ['e12>like', 'e12>subscribe'], render: (p) => <ICTA {...p} />},
];

export const TAIL = 45; // hold on the end card after the last word
export const TOTAL = edit.frames + TAIL;
const LEAD = 3; // graphics land a hair before the word

export type Resolved = Beat & {from: number; dur: number; cueFrames: number[]; label: string | null; stepN: number};

export const RESOLVED: Resolved[] = (() => {
  let label: string | null = null;
  let stepN = 0;
  const starts = BEATS.map((b, i) => (i === 0 ? 0 : Math.max(0, Math.round(T(b.at) * FPS) - LEAD)));
  return BEATS.map((b, i) => {
    if (b.sec !== undefined) label = b.sec;
    if (b.step !== undefined) stepN = b.step;
    const from = starts[i];
    const to = i + 1 < BEATS.length ? starts[i + 1] : TOTAL;
    if (to <= from) throw new Error(`Beat ${b.at} has no duration`);
    return {...b, from, dur: to - from, cueFrames: (b.cues ?? []).map((c) => Math.round(T(c) * FPS) - from - 2), label, stepN};
  });
})();
