import { AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type { Media, Plan, Scene } from "../lib/plan";

export type Props = { plan: Plan; media: Media[]; portrait: boolean };

const FONT = '-apple-system, BlinkMacSystemFont, "SF Pro Display", Inter, system-ui, sans-serif';
const EASE_OUT = (t: number) => 1 - Math.pow(1 - t, 3);

function Headline({ scene }: { scene: Scene }) {
  const f = useCurrentFrame();
  const { fps, height } = useVideoConfig();
  const sp = spring({ frame: f, fps, config: { damping: 14, stiffness: 120 } });
  const t = EASE_OUT(Math.min(1, f / 18));
  const a = scene.animation;
  const text = a === "typewriter" ? scene.headline.slice(0, Math.floor(f / 2)) : scene.headline;
  const style: React.CSSProperties = {
    fontSize: height * 0.055,
    fontWeight: 800,
    letterSpacing: "-0.025em",
    color: "#fff",
    transform:
      a === "maskedRise" ? `translateY(${(1 - sp) * 100}%)` :
      a === "slideRight" ? `translateX(${(1 - t) * 60}px)` :
      a === "pop" ? `scale(${0.85 + sp * 0.15})` : undefined,
    filter: a === "blurIn" || a === "slideRight" ? `blur(${(1 - t) * 12}px)` : undefined,
    opacity: a === "maskedRise" || a === "typewriter" ? 1 : t,
  };
  return (
    <div style={{ overflow: a === "maskedRise" ? "hidden" : "visible", textAlign: "center" }}>
      <div style={style}>
        {text}
        {a === "typewriter" && <span style={{ color: scene.accent, opacity: Math.floor(f / 15) % 2 ? 0 : 1 }}>|</span>}
      </div>
    </div>
  );
}

function SceneView({ scene, media }: { scene: Scene; media?: Media }) {
  const f = useCurrentFrame();
  const { fps, durationInFrames, height } = useVideoConfig();
  const exit = interpolate(f, [durationInFrames - 8, durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const drift = interpolate(f, [0, durationInFrames], [1, 1.04]); // never fully static
  const subIn = EASE_OUT(Math.min(1, Math.max(0, f - 8) / (fps * 0.5)));
  return (
    <AbsoluteFill style={{ background: `linear-gradient(135deg, ${scene.bg[0]}, ${scene.bg[1]})`, opacity: exit, fontFamily: FONT }}>
      <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 35%, ${scene.accent}55, transparent 55%)`, filter: "blur(60px)" }} />
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", gap: height * 0.04, padding: "6%" }}>
        {media && (
          <div style={{ transform: `scale(${drift})`, borderRadius: 24, overflow: "hidden", border: "1px solid rgba(255,255,255,0.12)", boxShadow: "0 20px 40px rgba(0,0,0,0.5)", maxWidth: "80%", maxHeight: "55%", display: "flex" }}>
            {media.kind === "video" ? (
              <OffthreadVideo src={media.url} muted style={{ maxWidth: "100%", maxHeight: height * 0.55 }} />
            ) : (
              <Img src={media.url} style={{ maxWidth: "100%", maxHeight: height * 0.55, objectFit: "contain" }} />
            )}
          </div>
        )}
        <Headline scene={scene} />
        {scene.sub && (
          <div style={{ fontSize: height * 0.025, color: "rgba(255,255,255,0.7)", opacity: subIn, textAlign: "center" }}>{scene.sub}</div>
        )}
      </AbsoluteFill>
    </AbsoluteFill>
  );
}

export const MotionCut: React.FC<Props> = ({ plan, media }) => {
  const { fps } = useVideoConfig();
  const byId = new Map(media.map((m) => [m.id, m]));
  const audio = plan.audioId ? byId.get(plan.audioId) : undefined;
  return (
    <AbsoluteFill style={{ background: "#06080E" }}>
      {plan.scenes.map((s, i) => (
        <Sequence key={i} from={Math.round(s.start * fps)} durationInFrames={Math.max(1, Math.round(s.duration * fps))}>
          <SceneView scene={s} media={s.mediaId && byId.get(s.mediaId)?.kind !== "audio" ? byId.get(s.mediaId) : undefined} />
        </Sequence>
      ))}
      {audio?.kind === "audio" && <Audio src={audio.url} />}
    </AbsoluteFill>
  );
};
