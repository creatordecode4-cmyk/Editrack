import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

type Props = {
  title: string;
  subtitle: string;
};

export const HelloMotion: React.FC<Props> = ({ title, subtitle }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const titleScale = spring({ frame, fps, config: { damping: 200 } });
  const titleOpacity = interpolate(frame, [0, 20], [0, 1], {
    extrapolateRight: "clamp",
  });
  const subtitleOpacity = interpolate(frame, [30, 55], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const barWidth = interpolate(frame, [0, 60], [0, 100], {
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(135deg, #0f172a, #1e293b)",
        justifyContent: "center",
        alignItems: "center",
        fontFamily: "system-ui, sans-serif",
        color: "white",
      }}
    >
      <h1
        style={{
          fontSize: 140,
          fontWeight: 800,
          margin: 0,
          opacity: titleOpacity,
          transform: `scale(${0.8 + 0.2 * titleScale})`,
        }}
      >
        {title}
      </h1>
      <p style={{ fontSize: 48, opacity: subtitleOpacity, marginTop: 24 }}>
        {subtitle}
      </p>
      <div
        style={{
          marginTop: 60,
          height: 10,
          width: 800,
          background: "#334155",
          borderRadius: 5,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            height: "100%",
            width: `${barWidth}%`,
            background: "#38bdf8",
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
