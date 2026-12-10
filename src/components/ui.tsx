import React from "react";
import { C, FONT, R } from "../theme";
import { ease, PresenceContext, sp, usePresence, useTime } from "../lib/time";
import { LiquidGlass } from "./LiquidGlass";

/**
 * Scene wrapper. Entrance: spring rise + scale; exit: push forward and fade.
 * Only transforms go on the container; opacity/blur is applied by each glass
 * and text leaf through PresenceContext (keeps backdrop-filter working).
 */
export const Scene: React.FC<{ from: number; to: number; children: React.ReactNode }> = ({
  from,
  to,
  children,
}) => {
  const t = useTime();
  if (t < from - 0.05 || t > to + 0.45) return null;
  const pin = sp(t, from, 20, 120);
  const pout = ease(t, to - 0.05, to + 0.4);
  const presence = Math.max(0, Math.min(1, pin) * (1 - pout));
  const scale = 0.93 + 0.07 * Math.min(pin, 1.02) + 0.08 * pout;
  return (
    <PresenceContext.Provider value={presence}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          transform: `translateY(${(1 - pin) * 50 - pout * 20}px) scale(${scale})`,
        }}
      >
        {children}
      </div>
    </PresenceContext.Provider>
  );
};

/** Element centred on (x, y) that springs in at time `at` (seconds); optional exit at `until`. */
export const Pop: React.FC<{
  at: number;
  until?: number;
  x?: number;
  y?: number;
  from?: "up" | "down" | "left" | "right" | "scale";
  dist?: number;
  style?: React.CSSProperties;
  children: React.ReactNode;
}> = ({ at, until, x = 0, y = 0, from = "up", dist = 40, style, children }) => {
  const t = useTime();
  const parent = usePresence();
  const p = sp(t, at, 14, 160);
  const q = until === undefined ? 0 : ease(t, until, until + 0.3);
  const presence = parent * Math.min(1, p) * (1 - q);
  if (t < at - 0.02) return null;
  let dx = 0;
  let dy = 0;
  let s = 1;
  const r = 1 - p;
  if (from === "up") dy = r * dist;
  if (from === "down") dy = -r * dist;
  if (from === "left") dx = -r * dist * 2;
  if (from === "right") dx = r * dist * 2;
  if (from === "scale") s = 0.6 + 0.4 * p;
  else s = 0.9 + 0.1 * p;
  s *= 1 - q * 0.1;
  return (
    <PresenceContext.Provider value={presence}>
      <div
        style={{
          position: "absolute",
          left: x,
          top: y,
          width: 0,
          height: 0,
          transform: `translate(${dx}px, ${dy}px) scale(${s})`,
          ...style,
        }}
      >
        <div style={{ position: "absolute", left: 0, top: 0, transform: "translate(-50%, -50%)" }}>{children}</div>
      </div>
    </PresenceContext.Provider>
  );
};

/** Text leaf: fades and de-blurs with presence. */
export const Txt: React.FC<{
  size: number;
  weight?: number;
  color?: string;
  serif?: boolean; // accent style: Sora Light (the "special word" font role)
  italic?: boolean;
  display?: boolean; // Cropar display font (falls back to Sora)
  style?: React.CSSProperties;
  children: React.ReactNode;
}> = ({ size, weight = 600, color = C.ink, serif, display, style, children }) => {
  const p = usePresence();
  return (
    <div
      style={{
        fontFamily: display ? FONT.display : FONT.sans,
        fontWeight: serif ? 300 : weight,
        fontSize: serif ? size * 0.8 : size,
        color,
        lineHeight: 1.12,
        letterSpacing: display ? "0.02em" : serif ? "-0.03em" : "-0.03em",
        whiteSpace: "nowrap",
        opacity: p,
        filter: p < 0.98 ? `blur(${(1 - p) * 10}px)` : undefined,
        ...style,
      }}
    >
      {children}
    </div>
  );
};

/** Rough text width so glass pills can be sized before layout. */
export const estW = (text: string, size: number, weight = 600) => {
  let w = 0;
  for (const ch of text) {
    if (/[ा-्ँ-ःॢॣ]/.test(ch)) continue; // combining marks
    if (/[ऀ-ॿ]/.test(ch)) w += 0.56;
    else if (ch === " ") w += 0.28;
    else if (/[A-Z]/.test(ch)) w += 0.68;
    else if (/[il.,'!|]/.test(ch)) w += 0.27;
    else if (/[mw]/.test(ch)) w += 0.85;
    else w += 0.56;
  }
  return w * size * (weight >= 700 ? 1.04 : 1);
};

/** Glass pill with optional icon and label, centred on (x, y) when `center`. */
export const Chip: React.FC<{
  label: string;
  icon?: React.ReactNode;
  size?: number;
  tint?: "light" | "dark" | "clear";
  color?: string;
  height?: number;
  minWidth?: number;
  sheen?: number;
  strike?: number; // 0..1 strike-through progress
  glass?: boolean;
}> = ({ label, icon, size = 40, tint = "light", color, height, minWidth = 0, sheen, strike = 0, glass = false }) => {
  const h = height ?? Math.round(size * 2.1);
  const iconW = icon ? size * 1.15 : 0;
  const w = Math.max(minWidth, estW(label, size) + iconW + h * 0.9);
  const col = color ?? (tint === "dark" ? C.white : C.ink);
  return (
    <LiquidGlass width={w} height={h} radius={R.pill} tint={tint} blur={6} refraction={50} sheen={sheen} solid={!glass}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: size * 0.35,
        }}
      >
        {icon ? <Fade>{icon}</Fade> : null}
        <div style={{ position: "relative" }}>
          <Txt size={size} weight={600} color={col}>
            {label}
          </Txt>
          {strike > 0 ? (
            <div
              style={{
                position: "absolute",
                left: -6,
                top: "52%",
                height: Math.max(3, size * 0.09),
                width: `calc(${strike * 100}% + 12px)`,
                background: C.accent,
                borderRadius: 4,
              }}
            />
          ) : null}
        </div>
      </div>
    </LiquidGlass>
  );
};

/** Fades any leaf with presence. */
export const Fade: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({ children, style }) => {
  const p = usePresence();
  return <div style={{ opacity: p, display: "flex", ...style }}>{children}</div>;
};

/** Centre helper: positions a child so its centre sits at (x, y). */
export const At: React.FC<{ x: number; y: number; children: React.ReactNode; style?: React.CSSProperties }> = ({
  x,
  y,
  children,
  style,
}) => (
  <div style={{ position: "absolute", left: x, top: y, transform: "translate(-50%, -50%)", ...style }}>
    {children}
  </div>
);

// ---------- line icons (rounded caps, one stroke weight) ----------
type IconProps = { size?: number; color?: string; stroke?: number };
const svg = (size: number, color: string, stroke: number, body: React.ReactNode) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    stroke={color}
    strokeWidth={stroke}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    {body}
  </svg>
);

export const Icon = {
  search: ({ size = 40, color = C.ink, stroke = 2 }: IconProps) =>
    svg(size, color, stroke, (
      <>
        <circle cx="11" cy="11" r="7" />
        <path d="M20 20l-4-4" />
      </>
    )),
  play: ({ size = 40, color = C.ink, stroke = 2 }: IconProps) =>
    svg(size, color, stroke, <path d="M8 5.5v13l10.5-6.5z" fill={color} />),
  notes: ({ size = 40, color = C.ink, stroke = 2 }: IconProps) =>
    svg(size, color, stroke, (
      <>
        <rect x="5" y="3" width="14" height="18" rx="3" />
        <path d="M9 8h6M9 12h6M9 16h3" />
      </>
    )),
  sparkle: ({ size = 40, color = C.ink, stroke = 2 }: IconProps) =>
    svg(size, color, stroke, <path d="M12 3c.6 4.6 2.4 6.4 7 7-4.6.6-6.4 2.4-7 7-.6-4.6-2.4-6.4-7-7 4.6-.6 6.4-2.4 7-7z" fill={color} />),
  share: ({ size = 40, color = C.ink, stroke = 2 }: IconProps) =>
    svg(size, color, stroke, (
      <>
        <circle cx="18" cy="5" r="2.6" />
        <circle cx="6" cy="12" r="2.6" />
        <circle cx="18" cy="19" r="2.6" />
        <path d="M8.4 10.8l7.2-4.4M8.4 13.2l7.2 4.4" />
      </>
    )),
  bulb: ({ size = 40, color = C.ink, stroke = 2 }: IconProps) =>
    svg(size, color, stroke, (
      <>
        <path d="M9 18h6M10 21h4" />
        <path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z" />
      </>
    )),
  frame: ({ size = 40, color = C.ink, stroke = 2 }: IconProps) =>
    svg(size, color, stroke, (
      <>
        <rect x="3" y="5" width="18" height="14" rx="3" />
        <path d="M9 5v14M3 12h6" />
      </>
    )),
  check: ({ size = 40, color = C.ink, stroke = 2.4 }: IconProps) =>
    svg(size, color, stroke, <path d="M5 12.5l4.5 4.5L19 7.5" />),
  cross: ({ size = 40, color = C.ink, stroke = 2.4 }: IconProps) =>
    svg(size, color, stroke, <path d="M6 6l12 12M18 6L6 18" />),
  book: ({ size = 40, color = C.ink, stroke = 2 }: IconProps) =>
    svg(size, color, stroke, (
      <>
        <path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5z" />
        <path d="M4 21.5V5.5" />
      </>
    )),
  arrow: ({ size = 40, color = C.ink, stroke = 2.2 }: IconProps) =>
    svg(size, color, stroke, <path d="M4 12h15M13 6l6 6-6 6" />),
  puzzle: ({ size = 40, color = C.ink, stroke = 2 }: IconProps) =>
    svg(size, color, stroke, (
      <path d="M10 3.5a2 2 0 0 1 4 0V6h4v4h-1.5a2 2 0 0 0 0 4H18v4h-4v-1.5a2 2 0 0 0-4 0V18H6v-4h1.5a2 2 0 0 0 0-4H6V6h4z" />
    )),
  reel: ({ size = 40, color = C.ink, stroke = 2 }: IconProps) =>
    svg(size, color, stroke, (
      <>
        <rect x="3" y="3" width="18" height="18" rx="5" />
        <path d="M3 8h18M8 3l3 5M14 3l3 5" />
        <path d="M10.5 11.5v5l4-2.5z" fill={color} />
      </>
    )),
};

/** In-flow version of Pop: keeps layout, springs in at `at`. */
export const Appear: React.FC<{ at: number; until?: number; children: React.ReactNode; style?: React.CSSProperties }> = ({
  at,
  until,
  children,
  style,
}) => {
  const t = useTime();
  const parent = usePresence();
  const p = sp(t, at, 14, 170);
  const q = until === undefined ? 0 : ease(t, until, until + 0.3);
  const presence = parent * Math.min(1, p) * (1 - q);
  return (
    <PresenceContext.Provider value={t < at - 0.02 ? 0 : presence}>
      <div style={{ transform: `translateY(${(1 - Math.min(p, 1)) * 20}px) scale(${0.85 + 0.15 * p})`, ...style }}>{children}</div>
    </PresenceContext.Provider>
  );
};
