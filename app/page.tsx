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
type Msg = { role: "user" | "ai"; text: string; card?: boolean };
const SUGGESTIONS = ["Make a 30s SaaS promo", "Turn my screenshots into a launch reel", "9:16 Gen-Z ad for my app"];

export default function Home() {
  const [media, setMedia] = useState<Media[]>([]);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [uploading, setUploading] = useState<Record<string, { name: string; pct: number }>>({});
  const [portrait, setPortrait] = useState(false);
  const [sheet, setSheet] = useState<"media" | "timeline" | null>(null);
  const thread = useRef<HTMLDivElement>(null);
  const [phone, setPhone] = useState(false);
  const say = (m: Msg) => setMsgs((x) => [...x, m]);

  useEffect(() => {
    if (process.env.NODE_ENV === "production" && "serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js");
  }, []);

  useEffect(() => {
    thread.current?.scrollTo({ top: thread.current.scrollHeight, behavior: "smooth" });
  }, [msgs, busy]);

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

  async function send(text = prompt.trim()) {
    if (!text || busy) return;
    setPrompt("");
    say({ role: "user", text });
    setBusy("Planning…");
    try {
      const res = await fetch("/api/plan", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ prompt: text, media, plan }) });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error);
      setPlan(data.plan);
      say({ role: "ai", card: true, text: `“${data.plan.title}”: ${data.plan.scenes.length} scenes, ${(planFrames(data.plan) / FPS).toFixed(1)}s, Style ${data.plan.style}.` });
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

  // Phone: chat-first like a chat app; media and timeline are bottom sheets. md+ keeps the 3-column grid.
  const sheetCls = (name: "media" | "timeline") =>
    `glass fixed inset-x-0 bottom-0 z-40 flex max-h-[75dvh] flex-col !rounded-b-none p-4 pb-28 transition-transform duration-500 [transition-timing-function:cubic-bezier(0.34,1.2,0.64,1)] ${sheet === name ? "translate-y-0" : "translate-y-full"} md:static md:z-auto md:max-h-none md:translate-y-0 md:!rounded-b-[24px] md:pb-4`;
  const closeBtn = (
    <button onClick={() => setSheet(null)} aria-label="Close" className="glass spring ml-auto grid h-11 w-11 place-items-center !rounded-full md:hidden">✕</button>
  );
  const btn = "glass spring min-h-11 px-4 text-sm";
  const ratioBtns = (
    <>
      <button className={`${btn} ${!portrait ? "font-semibold" : ""}`} aria-pressed={!portrait} onClick={() => setPortrait(false)}>16:9</button>
      <button className={`${btn} ${portrait ? "font-semibold" : ""}`} aria-pressed={portrait} onClick={() => setPortrait(true)}>9:16</button>
    </>
  );
  const player = plan && (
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
  );
  const lastCard = msgs.findLastIndex((m) => m.card);

  return (
    <main onKeyDown={(e) => e.key === "Escape" && setSheet(null)} className="flex h-dvh flex-col overflow-hidden p-3 pb-24 md:grid md:overflow-visible md:grid-cols-[200px_1fr_260px] lg:grid-cols-[260px_1fr_340px] md:grid-rows-[1fr_auto] md:gap-4 md:p-4">
      <header className="flex items-center gap-2 pb-2 pl-2 md:hidden">
        <span className="h-7 w-7 rounded-lg bg-[linear-gradient(135deg,#6366f1,#ec4899)]" aria-hidden />
        <h1 className="text-lg font-semibold tracking-tight">MotionCut</h1>
        <button className={`${btn} ml-auto !rounded-full`} onClick={() => setSheet("media")}>Media{media.length ? ` · ${media.length}` : ""}</button>
      </header>
      {sheet && <div className="fixed inset-0 z-30 bg-black/30 backdrop-blur-[2px] md:hidden" onClick={() => setSheet(null)} />}

      <aside className={`${sheetCls("media")} gap-3 overflow-y-auto md:col-start-1 md:row-span-2 md:row-start-1`} inert={phone && sheet !== "media"}>
        <div className="flex items-center">
          <h1 className="text-lg font-semibold tracking-tight">{phone ? "Media" : "MotionCut"}</h1>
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

      <section className="glass enter hidden min-h-0 flex-col items-center justify-center gap-3 p-4 md:col-start-2 md:row-start-1 md:flex">
        <div className="flex w-full flex-wrap items-center gap-2">
          {ratioBtns}
          <span className="ml-auto" />
          <button disabled={!plan || !!busy} className={`${btn} disabled:opacity-40`} onClick={() => exportMp4("16:9")}>Export 16:9</button>
          <button disabled={!plan || !!busy} className={`${btn} disabled:opacity-40`} onClick={() => exportMp4("9:16")}>Export 9:16</button>
        </div>
        <div className="flex min-h-0 w-full flex-1 items-center justify-center [container-type:size]">
          {plan ? !phone && player : <p className="px-4 text-center text-[var(--muted)]">Describe your video in the chat, e.g. “make a 30s SaaS promo”.</p>}
        </div>
      </section>

      <aside className="flex min-h-0 flex-1 flex-col md:glass md:col-start-3 md:row-span-2 md:row-start-1 md:p-4 md:pb-24">
        <h2 className="mb-3 hidden font-semibold tracking-tight md:block">Edit chat</h2>
        <div ref={thread} className="flex flex-1 flex-col gap-4 overflow-y-auto px-1 text-[15px] leading-relaxed md:text-sm">
          {msgs.length === 0 && !busy && (
            <div className="m-auto flex flex-col items-center gap-4 text-center">
              <span className="h-12 w-12 rounded-2xl bg-[linear-gradient(135deg,#6366f1,#ec4899)] shadow-lg" aria-hidden />
              <p className="text-2xl font-semibold tracking-tight md:text-lg">What are we making today?</p>
              <div className="flex flex-col gap-2">
                {SUGGESTIONS.map((t) => (
                  <button key={t} className="glass spring min-h-11 px-4 text-sm" onClick={() => send(t)}>{t}</button>
                ))}
              </div>
            </div>
          )}
          {msgs.map((m, i) =>
            m.role === "user" ? (
              <div key={i} className="enter max-w-[85%] self-end rounded-3xl bg-blue-500 px-4 py-2.5 text-white">{m.text}</div>
            ) : (
              <div key={i} className="enter flex w-full gap-2.5 self-start">
                <span className="mt-0.5 h-6 w-6 shrink-0 rounded-lg bg-[linear-gradient(135deg,#6366f1,#ec4899)]" aria-hidden />
                <div className="flex min-w-0 flex-1 flex-col gap-3">
                  <p>{m.text}</p>
                  {phone && i === lastCard && player && (
                    <div className="glass flex flex-col gap-2 p-2">
                      <div className={`flex w-full items-center justify-center [container-type:size] ${portrait ? "h-[55dvh]" : "aspect-video"}`}>{player}</div>
                      <div className="grid grid-cols-4 gap-1.5 [&>button]:px-0">
                        {ratioBtns}
                        <button className={btn} onClick={() => setSheet("timeline")}>Timeline</button>
                        <button disabled={!!busy} className={`${btn} font-semibold disabled:opacity-40`} onClick={() => exportMp4(portrait ? "9:16" : "16:9")}>Export</button>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ),
          )}
          {busy && (
            <div className="enter flex items-center gap-2.5 self-start text-[var(--muted)]">
              <span className="h-6 w-6 animate-pulse rounded-lg bg-[linear-gradient(135deg,#6366f1,#ec4899)]" aria-hidden />
              {busy}
            </div>
          )}
        </div>
      </aside>

      <Timeline tracks={tracks} total={total} className={`${sheetCls("timeline")} md:col-start-2 md:row-start-2`} inert={phone && sheet !== "timeline"} close={closeBtn} />

      <form
        className="glass fixed inset-x-3 bottom-[max(0.75rem,env(safe-area-inset-bottom))] z-50 flex items-center gap-1.5 !rounded-[28px] p-1.5 md:static md:z-10 md:col-start-3 md:row-start-2 md:m-4 md:self-end md:!rounded-full md:pl-5"
        onSubmit={(e) => { e.preventDefault(); send(); }}
      >
        <button type="button" aria-label="Add media" onClick={() => setSheet("media")} className="spring grid h-11 w-11 shrink-0 place-items-center rounded-full bg-black/5 text-xl dark:bg-white/10 md:hidden">+</button>
        <input value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder={phone ? "Message MotionCut" : "Ask for an edit…"} aria-label="Edit request" className="min-h-11 min-w-0 flex-1 bg-transparent px-1 text-base outline-none placeholder:text-[var(--muted)] md:text-sm" />
        <button disabled={!prompt.trim() || !!busy} aria-label="Send" className="spring grid h-11 w-11 shrink-0 place-items-center rounded-full bg-blue-500 text-white disabled:opacity-40">↑</button>
      </form>
    </main>
  );
}

type Track = { name: string; items: { left: number; width: number; label: string }[] };
const clampZoom = (z: number) => Math.min(10, Math.max(1, z));

// Drag (one finger or mouse) pans, pinch or ctrl+wheel (trackpad pinch) zooms.
function Timeline({ tracks, total, className, inert, close }: { tracks: Track[]; total: number; className: string; inert: boolean; close: React.ReactNode }) {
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
    <section className={`gap-2 text-xs md:p-4 ${className}`} inert={inert}>
      <div className="flex items-center gap-2">
        <span className="text-[var(--muted)]">Timeline · pinch or drag</span>
        <button aria-label="Zoom out" className="glass spring ml-auto grid h-11 w-11 place-items-center !rounded-full text-base" onClick={() => setZoom((z) => clampZoom(z / 1.5))}>−</button>
        <button aria-label="Zoom in" className="glass spring grid h-11 w-11 place-items-center !rounded-full text-base" onClick={() => setZoom((z) => clampZoom(z * 1.5))}>+</button>
        {close}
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
