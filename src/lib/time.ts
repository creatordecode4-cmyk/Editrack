import { createContext, useContext } from "react";
import { Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import wordsJson from "../data/words.json";

export type Word = { text: string; start: number; end: number; seg: number };
export const words = wordsJson as Word[];

/** Start time (s) of word i in the transcript. */
export const W = (i: number) => words[Math.max(0, Math.min(words.length - 1, i))].start;
export const WE = (i: number) => words[Math.max(0, Math.min(words.length - 1, i))].end;

export const useTime = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return frame / fps;
};

/** Spring 0 -> 1 starting at time `at` (seconds). Slight overshoot by default. */
export const sp = (t: number, at: number, damping = 15, stiffness = 150) =>
  spring({
    frame: Math.round((t - at) * 30),
    fps: 30,
    config: { damping, stiffness, mass: 0.8 },
  });

/** Smooth ease-in-out 0 -> 1 between a and b seconds. */
export const ease = (t: number, a: number, b: number) =>
  interpolate(t, [a, b], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.65, 0, 0.35, 1),
  });

/** Fast ease-out 0 -> 1 (for reveals). */
export const out = (t: number, a: number, b: number) =>
  interpolate(t, [a, b], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;

/** Scene presence (0 = gone, 1 = fully in). Glass + text read it to fade themselves. */
export const PresenceContext = createContext(1);
export const usePresence = () => useContext(PresenceContext);
