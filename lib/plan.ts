// Edit plan shared by the Gemini route, the Remotion composition and the UI.
export const ANIMS = ["maskedRise", "blurIn", "slideRight", "typewriter", "pop"] as const;
export const STYLES = ["A", "B", "C", "D", "E", "F"] as const;
export const FPS = 30;

export type Anim = (typeof ANIMS)[number];
export type Scene = {
  start: number;
  duration: number;
  headline: string;
  sub?: string;
  animation: Anim;
  mediaId?: string;
  bg: [string, string];
  accent: string;
};
export type Plan = { title: string; style: (typeof STYLES)[number]; scenes: Scene[]; audioId?: string };
export type MediaKind = "video" | "image" | "logo" | "audio";
export type Media = { id: string; name: string; kind: MediaKind; url: string };

export const UPLOAD_LIMIT = 500 * 1024 * 1024;
export const ACCEPT: Record<MediaKind, string> = { video: "video/*", image: "image/*", logo: "image/*", audio: "audio/*" };
// Only files in our Vercel Blob store may be loaded by the renderer.
export const isBlobUrl = (u: unknown) => typeof u === "string" && /^https:\/\/[a-z0-9]+\.public\.blob\.vercel-storage\.com\/[^\s]+$/i.test(u);

// JSON schema Gemini must answer with.
export const planSchema = {
  type: "object",
  properties: {
    title: { type: "string" },
    style: { type: "string", enum: STYLES },
    audioId: { type: "string" },
    scenes: {
      type: "array",
      items: {
        type: "object",
        properties: {
          start: { type: "number", description: "seconds from video start" },
          duration: { type: "number", description: "seconds" },
          headline: { type: "string" },
          sub: { type: "string" },
          animation: { type: "string", enum: ANIMS },
          mediaId: { type: "string" },
          bg: { type: "array", items: { type: "string" }, description: "two hex colours" },
          accent: { type: "string", description: "hex colour" },
        },
        required: ["start", "duration", "headline", "animation", "bg", "accent"],
      },
    },
  },
  required: ["title", "style", "scenes"],
};

const hex = (v: unknown, fallback: string) =>
  typeof v === "string" && /^#[0-9a-f]{6}$/i.test(v) ? v : fallback;
const num = (v: unknown, min: number, max: number, fallback: number) =>
  typeof v === "number" && Number.isFinite(v) ? Math.min(max, Math.max(min, v)) : fallback;
const str = (v: unknown, max: number) => (typeof v === "string" ? v.slice(0, max) : "");

// Plans come from Gemini or the browser: never trust them, clamp everything.
export function parsePlan(raw: unknown, mediaIds: Set<string>): Plan {
  const r = (raw ?? {}) as Record<string, unknown>;
  if (!Array.isArray(r.scenes) || r.scenes.length === 0) throw new Error("Plan has no scenes");
  const scenes: Scene[] = r.scenes.slice(0, 40).map((x) => {
    const s = (x ?? {}) as Record<string, unknown>;
    const bg = Array.isArray(s.bg) ? s.bg : [];
    const mediaId = typeof s.mediaId === "string" && mediaIds.has(s.mediaId) ? s.mediaId : undefined;
    return {
      start: num(s.start, 0, 120, 0),
      duration: num(s.duration, 0.5, 30, 3),
      headline: str(s.headline, 80),
      sub: str(s.sub, 120) || undefined,
      animation: ANIMS.includes(s.animation as Anim) ? (s.animation as Anim) : "maskedRise",
      mediaId,
      bg: [hex(bg[0], "#06080E"), hex(bg[1], "#121214")],
      accent: hex(s.accent, "#22C55E"),
    };
  });
  const audioId = typeof r.audioId === "string" && mediaIds.has(r.audioId) ? r.audioId : undefined;
  return {
    title: str(r.title, 80) || "Untitled",
    style: STYLES.includes(r.style as Plan["style"]) ? (r.style as Plan["style"]) : "A",
    scenes,
    audioId,
  };
}

export const planFrames = (p: Plan | null) =>
  Math.max(FPS, Math.ceil(Math.max(0, ...(p?.scenes ?? []).map((s) => s.start + s.duration)) * FPS));
