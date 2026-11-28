"use client";
import { useEffect, useRef, useState } from "react";
import { Player } from "@remotion/player";
import { upload as blobUpload } from "@vercel/blob/client";
import { MotionCut } from "@/remotion/MotionCut";
import { FPS, UPLOAD_LIMIT, planFrames, type Media, type MediaKind, type Plan } from "@/lib/plan";

const KINDS: { kind: MediaKind; label: string; accept: string }[] = [
  { kind: "video", label: "Video", accept: "video/*" },
  { kind: "image", label: "Images", accept: "image/*" },
  { kind: "logo", label: "Logo", accept: "image/*" },
  { kind: "audio", label: "Audio", accept: "audio/*" },
];
type Msg = { role: "user" | "ai"; text: string };

export default function Home() {
  const [media, setMedia] = useState<Media[]>([]);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [uploading, setUploading] = useState<Record<string, { name: string; pct: number }>>({});
  const [portrait, setPortrait] = useState(false);
  const [sheet, setSheet] = useState<"media" | "chat" | null>(null);
  const [phone, setPhone] = useState(false);
  const say = (m: Msg) => setMsgs((x) => [...x, m]);

  useEffect(() => {
    if (process.env.NODE_ENV === "production" && "serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js");
  }, []);

  useEffect(() => {
    const mq = matchMedia("(max-width: 767px)");
    const on = () => setPhone(mq.matches);
    on();
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, []);

  async function upload(kind: MediaKind, files: FileList | null) {
    for (const file of Array.from(files ?? [])) {
      if (file.size > UPLOAD_LIMIT) {
        say({ role: "ai", text: `${file.name} is over ${UPLOAD_LIMIT / 1024 / 1024} MB.` });
        continue;
      }
      const id = crypto.randomUUID().slice(0, 8);
      const track = (pct: number) => setUploading((u) => ({ ...u, [id]: { name: file.name, pct } }));
      track(0);
      try {
        const blob = await blobUpload(`${kind}/${file.name.replace(/[^\w.-]/g, "_")}`, file, {
          access: "public",
          handleUploadUrl: "/api/upload",
          clientPayload: kind,
          multipart: file.size > 50 * 1024 * 1024,
          onUploadProgress: ({ percentage }) => track(percentage),
        });
        setMedia((m) => [...m, { id, name: file.name, kind, url: blob.url }]);
      } catch (e) {
        say({ role: "ai", text: `Upload of ${file.name} failed: ${(e as Error).message}` });
      } finally {
        setUploading(({ [id]: _, ...rest }) => rest);
      }
    }
  }

  async function send() {
    const text = prompt.trim();
    if (!text || busy) return;
    setPrompt("");
    setSheet("chat");
    say({ role: "user", text });
    setBusy("Planning…");
    try {
      const res = await fetch("/api/plan", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ prompt: text, media, plan }) });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error);
      setPlan(data.plan);
      say({ role: "ai", text: `“${data.plan.title}”: ${data.plan.scenes.length} scenes, ${(planFrames(data.plan) / FPS).toFixed(1)}s, Style ${data.plan.style}.` });
    } catch (e) {
      say({ role: "ai", text: (e as Error).message });
    } finally {
      setBusy(null);
    }
  }

  async function exportMp4(format: "16:9" | "9:16") {
    if (!plan || busy) return;
    setBusy(`Rendering ${format}…`);
    try {
      const res = await fetch("/api/render", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ plan, media, format }) });
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).error ?? "Render failed");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(await res.blob());
      a.download = `motioncut-${format.replace(":", "x")}.mp4`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    } catch (e) {
      say({ role: "ai", text: (e as Error).message });
    } finally {
      setBusy(null);
    }
  }

  const total = planFrames(plan) / FPS;
  const audio = media.find((m) => m.id === plan?.audioId);
  const tracks: Track[] = [
    { name: "Video", items: (plan?.scenes ?? []).map((s) => ({ left: s.start, width: s.duration, label: media.find((m) => m.id === s.mediaId)?.name ?? "Scene" })) },
    { name: "Text", items: (plan?.scenes ?? []).map((s) => ({ left: s.start, width: s.duration, label: s.headline })) },
    { name: "Audio", items: audio ? [{ left: 0, width: total, label: audio.name }] : [] },
  ];

  // Phone: media and chat are bottom sheets; md+ keeps the 3-column grid.
  const sheetCls = (name: "media" | "chat") =>
    `glass fixed inset-x-0 bottom-0 z-40 flex max-h-[75dvh] flex-col !rounded-b-none p-4 pb-28 transition-transform duration-500 [transition-timing-function:cubic-bezier(0.34,1.2,0.64,1)] ${sheet === name ? "translate-y-0" : "translate-y-full"} md:static md:z-auto md:max-h-none md:translate-y-0 md:!rounded-b-[24px] md:row-span-2 md:row-start-1`;
  const closeBtn = (
    <button onClick={() => setSheet(null)} aria-label="Close" className="glass spring ml-auto grid h-11 w-11 place-items-center !rounded-full md:hidden">✕</button>
  );
  const btn = "glass spring min-h-11 px-4 text-sm";

  return (
    <main onKeyDown={(e) => e.key === "Escape" && setSheet(null)} className="flex h-dvh flex-col gap-3 overflow-y-auto p-3 pb-24 md:grid md:overflow-visible md:grid-cols-[200px_1fr_260px] lg:grid-cols-[260px_1fr_340px] md:grid-rows-[1fr_auto] md:gap-4 md:p-4">
      <header className="glass enter flex items-center gap-2 p-2 pl-4 md:hidden">
        <h1 className="font-semibold tracking-tight">MotionCut</h1>
        <button className={`${btn} ml-auto`} onClick={() => setSheet("media")}>Media</button>
        <button className={btn} onClick={() => setSheet("chat")}>Chat</button>
      </header>
      {sheet && <div className="fixed inset-0 z-30 bg-black/30 backdrop-blur-[2px] md:hidden" onClick={() => setSheet(null)} />}

      <aside className={`${sheetCls("media")} gap-3 overflow-y-auto md:col-start-1`} inert={phone && sheet !== "media"}>
        <div className="flex items-center">
          <h1 className="text-lg font-semibold tracking-tight">MotionCut</h1>
          {closeBtn}
        </div>
        <div className="grid grid-cols-2 gap-2">
          {KINDS.map((k) => (
            <label key={k.kind} className="glass spring grid min-h-11 cursor-pointer place-items-center whitespace-nowrap px-1 text-sm font-medium focus-within:ring-2 focus-within:ring-blue-500">
              + {k.label}
              <input type="file" accept={k.accept} multiple className="sr-only" onChange={(e) => upload(k.kind, e.target.files)} />
            </label>
          ))}
        </div>
        <ul className="flex flex-col gap-2 text-sm">
          {media.map((m) => (
            <li key={m.id} className="glass enter flex items-center gap-2 overflow-hidden p-2">
              {m.kind === "image" || m.kind === "logo" ? <img src={m.url} alt="" className="h-9 w-9 rounded-lg object-cover" /> : <span className="grid h-9 w-9 place-items-center rounded-lg bg-black/10 text-xs">{m.kind === "video" ? "▶" : "♪"}</span>}
              <span className="min-w-0 truncate">{m.name}</span>
              <span className="ml-auto text-xs text-[var(--muted)]">{m.kind}</span>
            </li>
          ))}
          {Object.entries(uploading).map(([id, u]) => (
            <li key={id} className="glass enter flex flex-col gap-1.5 p-2">
              <span className="truncate">{u.name}</span>
              <span role="progressbar" aria-label={`Uploading ${u.name}`} aria-valuenow={Math.round(u.pct)} className="h-1.5 overflow-hidden rounded-full bg-black/10 dark:bg-white/10">
                <span className="block h-full rounded-full bg-blue-500 transition-[width]" style={{ width: `${u.pct}%` }} />
              </span>
            </li>
          ))}
          {media.length === 0 && !Object.keys(uploading).length && <li className="text-[var(--muted)]">Upload clips, screenshots, a logo or music.</li>}
        </ul>
      </aside>

      <section className="glass enter flex flex-none flex-col items-center justify-center gap-3 p-3 md:col-start-2 md:min-h-0 md:row-start-1 md:p-4">
        <div className="flex w-full flex-wrap items-center gap-2">
          <button className={`${btn} ${!portrait ? "font-semibold" : ""}`} aria-pressed={!portrait} onClick={() => setPortrait(false)}>16:9</button>
          <button className={`${btn} ${portrait ? "font-semibold" : ""}`} aria-pressed={portrait} onClick={() => setPortrait(true)}>9:16</button>
          <span className="ml-auto" />
          <button disabled={!plan || !!busy} className={`${btn} disabled:opacity-40`} onClick={() => exportMp4("16:9")}>Export 16:9</button>
          <button disabled={!plan || !!busy} className={`${btn} disabled:opacity-40`} onClick={() => exportMp4("9:16")}>Export 9:16</button>
        </div>
        <div className={`flex w-full items-center justify-center [container-type:size] ${portrait ? "h-[60dvh]" : "aspect-video"} md:aspect-auto md:h-auto md:min-h-0 md:flex-1`}>
          {plan ? (
            <Player
              component={MotionCut}
              inputProps={{ plan, media, portrait }}
              durationInFrames={planFrames(plan)}
              fps={FPS}
              compositionWidth={portrait ? 1080 : 1920}
              compositionHeight={portrait ? 1920 : 1080}
              controls
              loop
              style={{ width: portrait ? "min(100cqw, 100cqh * 9 / 16)" : "min(100cqw, 100cqh * 16 / 9)", aspectRatio: portrait ? "9/16" : "16/9", borderRadius: 24, overflow: "hidden" }}
              className="player-hit"
            />
          ) : (
            <p className="px-4 text-center text-[var(--muted)]">Describe your video in the chat, e.g. “make a 30s SaaS promo”.</p>
          )}
        </div>
      </section>

      <aside className={`${sheetCls("chat")} md:col-start-3 md:pb-24`} inert={phone && sheet !== "chat"}>
        <div className="mb-3 flex items-center">
          <h2 className="font-semibold tracking-tight">Edit chat</h2>
          {closeBtn}
        </div>
        <div className="flex min-h-24 flex-1 flex-col gap-2 overflow-y-auto text-sm">
          {msgs.map((m, i) => (
            <div key={i} className={`enter max-w-[85%] rounded-2xl px-3 py-2 ${m.role === "user" ? "self-end bg-blue-500 text-white" : "glass self-start"}`}>{m.text}</div>
          ))}
          {msgs.length === 0 && !busy && <p className="text-[var(--muted)]">Your edit requests and replies show up here.</p>}
          {busy && <div className="glass enter self-start px-3 py-2 text-[var(--muted)]">{busy}</div>}
        </div>
      </aside>

      <Timeline tracks={tracks} total={total} />

      <form
        className="glass fixed inset-x-3 bottom-[max(0.75rem,env(safe-area-inset-bottom))] z-50 flex items-center gap-2 !rounded-full py-1.5 pl-5 pr-1.5 md:static md:z-10 md:col-start-3 md:row-start-2 md:m-4 md:self-end"
        onSubmit={(e) => { e.preventDefault(); send(); }}
      >
        <input value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Ask for an edit…" aria-label="Edit request" className="min-h-11 min-w-0 flex-1 bg-transparent text-base outline-none placeholder:text-[var(--muted)] md:text-sm" />
        <button disabled={!prompt.trim() || !!busy} aria-label="Send" className="spring grid h-11 w-11 shrink-0 place-items-center rounded-full bg-blue-500 text-white disabled:opacity-40">↑</button>
      </form>
    </main>
  );
}

type Track = { name: string; items: { left: number; width: number; label: string }[] };
const clampZoom = (z: number) => Math.min(10, Math.max(1, z));

// Drag (one finger or mouse) pans, pinch or ctrl+wheel (trackpad pinch) zooms.
function Timeline({ tracks, total }: { tracks: Track[]; total: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [zoom, setZoom] = useState(1);
  const pts = useRef(new Map<number, { x: number; y: number }>());
  const pinch = useRef<{ d: number; z: number } | null>(null);
  const dist = () => {
    const [a, b] = [...pts.current.values()];
    return Math.hypot(a.x - b.x, a.y - b.y) || 1;
  };

  useEffect(() => {
    const el = ref.current!;
    const onWheel = (e: WheelEvent) => {
      if (!e.ctrlKey) return;
      e.preventDefault();
      setZoom((z) => clampZoom(z * Math.exp(-e.deltaY / 100)));
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, []);

  const up = (e: React.PointerEvent) => {
    pts.current.delete(e.pointerId);
    if (pts.current.size < 2) pinch.current = null;
  };

  return (
    <section className="glass enter flex flex-col gap-2 p-3 text-xs md:col-start-2 md:row-start-2 md:p-4">
      <div className="flex items-center gap-2">
        <span className="text-[var(--muted)]">Timeline · pinch or drag</span>
        <button aria-label="Zoom out" className="glass spring ml-auto grid h-11 w-11 place-items-center !rounded-full text-base" onClick={() => setZoom((z) => clampZoom(z / 1.5))}>−</button>
        <button aria-label="Zoom in" className="glass spring grid h-11 w-11 place-items-center !rounded-full text-base" onClick={() => setZoom((z) => clampZoom(z * 1.5))}>+</button>
      </div>
      <div className="flex gap-3">
        <div className="flex flex-col gap-2">
          {tracks.map((t) => <span key={t.name} className="w-12 leading-8 text-[var(--muted)]">{t.name}</span>)}
        </div>
        <div
          ref={ref}
          tabIndex={0}
          aria-label="Timeline, scroll to pan"
          className="min-w-0 flex-1 cursor-grab touch-none select-none overflow-x-auto active:cursor-grabbing"
          onPointerDown={(e) => {
            e.currentTarget.setPointerCapture(e.pointerId);
            pts.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
            if (pts.current.size === 2) pinch.current = { d: dist(), z: zoom };
          }}
          onPointerMove={(e) => {
            const prev = pts.current.get(e.pointerId);
            if (!prev) return;
            pts.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
            if (pinch.current) setZoom(clampZoom((pinch.current.z * dist()) / pinch.current.d));
            else ref.current!.scrollLeft -= e.clientX - prev.x;
          }}
          onPointerUp={up}
          onPointerCancel={up}
        >
          <div className="flex flex-col gap-2" style={{ width: `${zoom * 100}%` }}>
            {tracks.map((t) => (
              <div key={t.name} className="relative h-8 rounded-xl bg-black/5 dark:bg-white/5">
                {t.items.map((it, i) => (
                  <div key={i} title={it.label} className="glass absolute inset-y-0.5 truncate !rounded-lg px-2 leading-7" style={{ left: `${(it.left / total) * 100}%`, width: `${(it.width / total) * 100}%` }}>{it.label}</div>
                ))}
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
