import React, { useEffect, useState } from "react";
import { continueRender, delayRender } from "remotion";
import { C, FONT, R } from "../theme";
import { ease, lerp, PresenceContext, sp, useTime, words, Word } from "../lib/time";
import { estW } from "./ui";

/**
 * Word-by-word captions in a liquid-glass pill at the bottom.
 * Each word appears on its own spoken timestamp; the word being spoken is the
 * accent colour with a glow that cools to ink. The pill morphs its width from
 * one phrase to the next.
 */

const SIZE = 48;
const PILL_H = 100;
const MAX_WORDS = 6;
const MAX_CHARS = 32;

type Chunk = { words: Word[]; start: number; end: number; width: number };

const clean = (s: string) => s.replace(/[,।.]+$/, "");

const buildChunks = (): Chunk[] => {
  const chunks: Chunk[] = [];
  let cur: Word[] = [];
  const flush = () => {
    if (!cur.length) return;
    const text = cur.map((w) => clean(w.text)).join(" ");
    chunks.push({
      words: cur,
      start: cur[0].start,
      end: cur[cur.length - 1].end,
      width: estW(text, SIZE) + SIZE * 0.3 * cur.length + 110,
    });
    cur = [];
  };
  words.forEach((w, i) => {
    const prev = words[i - 1];
    const chars = cur.map((x) => x.text).join(" ").length + w.text.length;
    if (
      cur.length &&
      (cur.length >= MAX_WORDS || chars > MAX_CHARS || (prev && w.start - prev.end > 0.4) || (prev && prev.seg !== w.seg && w.start - prev.end > 0.2))
    ) {
      flush();
    }
    cur.push(w);
    if (/[,.।]$/.test(w.text) && cur.length >= 2) flush();
  });
  flush();
  return chunks;
};

const CHUNKS = buildChunks();

// Real text widths, measured with the loaded Sora font.
let ctx: CanvasRenderingContext2D | null = null;
const widthCache = new Map<string, number>();
const measure = (text: string) => {
  const hit = widthCache.get(text);
  if (hit !== undefined) return hit;
  if (!ctx) ctx = document.createElement("canvas").getContext("2d");
  if (!ctx) return estW(text, SIZE);
  ctx.font = `700 ${SIZE}px Sora`;
  const w = ctx.measureText(text).width - SIZE * 0.01 * text.length;
  widthCache.set(text, w);
  return w;
};

const useFontsReady = () => {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender("caption fonts"));
  useEffect(() => {
    Promise.all([
      document.fonts.load(`700 ${SIZE}px Sora`, "a"),
      document.fonts.load(`300 ${SIZE}px Sora`, "a"),
    ])
      .then(() => document.fonts.ready)
      .then(() => {
        widthCache.clear();
        setReady(true);
        continueRender(handle);
      });
  }, [handle]);
  return ready;
};

const GAP = SIZE * 0.3;
const PAD = 52;

/** x offsets (centred on 0) for the first n words of a chunk. */
const layout = (chunk: Chunk, n: number) => {
  const ws = chunk.words.slice(0, n).map((w) => measure(clean(w.text)));
  const total = ws.reduce((a, b) => a + b, 0) + GAP * Math.max(0, n - 1);
  const xs: number[] = [];
  let x = -total / 2;
  ws.forEach((w) => {
    xs.push(x);
    x += w + GAP;
  });
  return { xs, total };
};

export const Captions: React.FC = () => {
  const ready = useFontsReady();
  const t = useTime();
  if (!ready) return null;
  let ci = -1;
  CHUNKS.forEach((c, i) => {
    if (t >= c.start - 0.04) ci = i;
  });
  if (ci < 0) return null;
  const chunk = CHUNKS[ci];
  const next = CHUNKS[ci + 1];
  const hideAt = Math.min(next ? next.start : Infinity, chunk.end + 0.8);
  const gone = ease(t, hideAt - 0.05, hideAt + 0.25) * (next && next.start - chunk.end < 0.9 ? 0 : 1);
  const appear =
    ci === 0 || chunk.start - CHUNKS[ci - 1].end >= 1 ? Math.min(1, sp(t, chunk.start - 0.04, 18, 160)) : 1;
  const presence = appear * (1 - gone);
  if (presence <= 0.001) return null;

  // how many words are visible, and spring between the previous and current layout
  let n = 0;
  chunk.words.forEach((w, i) => {
    if (t >= w.start - 0.04) n = i + 1;
  });
  n = Math.max(1, n);
  const morph = Math.min(1.03, sp(t, chunk.words[n - 1].start - 0.03, 17, 200));
  const cur = layout(chunk, n);
  let prevTotal: number;
  if (n > 1) {
    prevTotal = layout(chunk, n - 1).total;
  } else {
    const prevChunk = ci > 0 && chunk.start - CHUNKS[ci - 1].end < 1 ? CHUNKS[ci - 1] : null;
    prevTotal = prevChunk ? layout(prevChunk, prevChunk.words.length).total : cur.total * 0.6;
  }
  const lineW = lerp(prevTotal, cur.total, morph);
  const w = lineW + PAD * 2;
  // words keep fixed spacing; the whole line stays centred on the animated width
  const shift = (cur.total - lineW) / 2;

  return (
    <PresenceContext.Provider value={presence}>
      <div
        style={{
          position: "absolute",
          left: 960 - w / 2,
          top: 1080 - 64 - PILL_H,
          transform: `translateY(${(1 - presence) * 30}px)`,
        }}
      >
        <div style={{ position: "relative", width: w, height: PILL_H }}>
          <div style={{ position: "absolute", left: w / 2, top: 0, bottom: 0, opacity: presence }}>
            {chunk.words.slice(0, n).map((wd, i) => {
              return <CaptionWord key={i} word={wd} t={t} x={cur.xs[i] + shift} />;
            })}
          </div>
        </div>
      </div>
    </PresenceContext.Provider>
  );
};

const CaptionWord: React.FC<{ word: Word; t: number; x: number }> = ({ word, t, x }) => {
  const p = sp(t, word.start - 0.04, 14, 220);
  const speaking = t < word.end;
  // heat: 1 while spoken, cools to 0 over 0.25 s after
  const heat = speaking ? 1 : Math.max(0, 1 - (t - word.end) / 0.25);
  const color = heat > 0.01 ? mix(C.ink, C.accent, heat) : C.ink;
  return (
    <span
      style={{
        position: "absolute",
        left: x,
        top: "50%",
        fontFamily: FONT.sans,
        fontWeight: 700,
        fontSize: SIZE,
        letterSpacing: "-0.01em",
        lineHeight: 1,
        color,
        opacity: Math.min(1, p),
        transform: `translateY(calc(-50% + ${(1 - Math.min(p, 1)) * 18 + 2}px)) scale(${0.88 + 0.12 * Math.min(p, 1.04)})`,
        transformOrigin: "50% 60%",
        filter: p < 0.95 ? `blur(${(1 - p) * 6}px)` : undefined,
        // no pill behind the words: a soft cream halo keeps them readable on any background
        textShadow: [
          "0 0 16px rgba(255,246,240,0.95)",
          "0 0 4px rgba(255,246,240,0.9)",
          heat > 0.01 ? `0 0 ${18 * heat}px ${C.accentGlow}` : "",
        ]
          .filter(Boolean)
          .join(", "),
        whiteSpace: "nowrap",
      }}
    >
      {clean(word.text)}
    </span>
  );
};

const hex = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const mix = (a: string, b: string, p: number) => {
  const A = hex(a);
  const B = hex(b);
  return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * p)).join(",")})`;
};
