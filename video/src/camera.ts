import {a, E} from './theme';

/* Scene-aware camera. Every move has a reason (it follows where the eye should go next), and all of it is small:
   at most ~4 % push and ~30 px pan, eased, never constant drift for its own sake.
   - every scene: a gentle 2 % ease-in-out push (just enough life, replaces the old linear push)
   - Statement: a small push "beat" when the punch line lands
   - Hero: drifts towards the image
   - Compare / Flow / Gallery / Devices: pans from the first item to the next as each appears
   - List: tilts down the list as items appear
   - BigNumber / Days: a small punch-in when the number lands
   - Chat / Prompt: tilts down to the reply when it arrives
   - ChapterTitle: a slightly longer push; Steps / Security: a beat on the focus moment
   - Face: a slow 3 % push towards his face (stays full-frame) */

export type Cam = {tx: number; ty: number; s: number; origin: string};
type T = (x: number) => number;

const seg = (f: number, f0: number, f1: number) => a(f, f0, Math.max(1, f1 - f0), 0, 1, E.inOut);
const beat = (f: number, at: number, amt: number) => amt * a(f, at, 14, 0, 1, E.out);
/** position along a row of items: +amp before the first appears, -amp once the last has appeared */
const follow = (f: number, ats: number[], amp: number) => {
  if (ats.length < 2) return 0;
  const k = ats.length - 1;
  let v = amp;
  for (let i = 0; i < k; i++) v -= ((2 * amp) / k) * seg(f, ats[i], ats[i + 1] + 10);
  return v;
};

export const camera = (type: string, p: any, f: number, dur: number, T: T): Cam => {
  let tx = 0,
    ty = 0,
    s = 1 + 0.02 * seg(f, 0, dur);
  let origin = '50% 50%';
  switch (type) {
    case 'Face':
      s = 1 + 0.03 * seg(f, 0, dur);
      origin = '50% 40%';
      break;
    case 'Statement': {
      const lines = (p.lines ?? []) as [string, number, number][];
      if (lines.length > 1) s += beat(f, T(lines[lines.length - 1][1]), 0.015);
      break;
    }
    case 'Hero':
      tx = (p.side === 'r' ? -18 : 18) * seg(f, 0, dur);
      break;
    case 'Compare': {
      const l = T(p.l?.at ?? 0);
      const r = T(p.r?.at ?? 1);
      tx = follow(f, [l, r], 20);
      break;
    }
    case 'Flow':
      tx = follow(f, (p.nodes ?? []).map((n: any) => T(n.at)), 26);
      break;
    case 'Gallery':
      tx = follow(f, (p.at ?? [0, 0.25, 0.5]).map((x: number) => T(x)), 20);
      break;
    case 'List': {
      const ats = (p.items ?? []).map((n: any) => T(n.at));
      if (p.cols === 2) tx = follow(f, ats, 16);
      else ty = follow(f, ats, 14);
      break;
    }
    case 'Devices':
      // PS5, then PC, then Mobile appear left to right; once the verdicts land the camera recentres on all three
      tx = follow(f, [T(0), T(1), T(2)], 26) * (1 - seg(f, T(3.2), T(3.2) + 24));
      break;
    case 'BigNumber':
      s += beat(f, T(p.at ?? 0) + (p.roll ?? 0), 0.025);
      break;
    case 'Days':
      s += beat(f, T(p.at ?? 0) + (p.total ?? 0) * (p.step ?? 0), 0.02);
      break;
    case 'Chat': {
      const msgs = p.msgs ?? [];
      if (msgs.length) ty = -16 * seg(f, T(msgs[msgs.length - 1].at), T(msgs[msgs.length - 1].at) + 18);
      break;
    }
    case 'Prompt':
      if (p.resAt != null) ty = -16 * seg(f, T(p.resAt), T(p.resAt) + 18);
      break;
    case 'ChapterTitle':
      s = 1 + 0.04 * seg(f, 0, dur);
      break;
    case 'Steps':
      if (p.focusAt != null) s += beat(f, T(p.focusAt), 0.015);
      else if (p.doneAt != null) s += beat(f, T(p.doneAt), 0.015);
      break;
    case 'Security':
      if (p.shieldAt != null) s += beat(f, T(p.shieldAt), 0.015);
      break;
  }
  return {tx, ty, s, origin};
};
