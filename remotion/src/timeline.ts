// One row per scene. start/end in frames of the 60 s master (30 fps).
// Blender clips carry HANDLE extra frames on both sides for the transitions.
export const HANDLE = 6;
export type SceneRow = {id: number; start: number; end: number; folder: string | null};
export const SCENES: SceneRow[] = [
  {id: 1, start: 0, end: 150, folder: 'renders/scene01'},
  {id: 2, start: 150, end: 360, folder: 'renders/scene02'},
  {id: 3, start: 360, end: 600, folder: 'renders/scene03'},
  {id: 4, start: 600, end: 840, folder: 'renders/scene04'},
  {id: 5, start: 840, end: 1080, folder: 'renders/scene05'},
  {id: 6, start: 1080, end: 1380, folder: 'renders/scene06'},
  {id: 7, start: 1380, end: 1590, folder: 'renders/scene07'},
  {id: 8, start: 1590, end: 1800, folder: null}, // end card, built in Remotion
];
export type TransitionKind =
  | 'flyThroughCrack' | 'glowMorph' | 'pushWindow' | 'whipPan' | 'tiltOrbit' | 'whipSpin' | 'carryThrough';
// Transition i sits on the boundary between scene i+1 and i+2, centred on it.
export const TRANSITIONS: {at: number; len: number; kind: TransitionKind}[] = [
  {at: 150, len: 12, kind: 'flyThroughCrack'},
  {at: 360, len: 12, kind: 'glowMorph'},
  {at: 600, len: 12, kind: 'pushWindow'},
  {at: 840, len: 10, kind: 'whipPan'},
  {at: 1080, len: 12, kind: 'tiltOrbit'},
  {at: 1380, len: 10, kind: 'whipSpin'},
  {at: 1590, len: 12, kind: 'carryThrough'},
];
// On-screen lines: max 4 words, no claims. x = horizontal centre (0..1) in the free half.
export const LINES = [
  {text: 'Born from aloe.', from: 400, to: 560, x: 0.3, y: 0.66},
  {text: 'Glow from within.', from: 660, to: 800, x: 0.24, y: 0.62},
  {text: 'A cool ritual.', from: 880, to: 1040, x: 0.7, y: 0.66},
  {text: 'Your daily calm.', from: 1410, to: 1560, x: 0.82, y: 0.44},
];
// Voice-over slot (empty). See docs/VO_NOTES.md for timing per beat.
export const VO_SRC: string | null = null;
