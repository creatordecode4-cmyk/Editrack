"use client";
import { useState } from "react";
import { Player } from "@remotion/player";
import { MotionCut } from "@/remotion/MotionCut";
import { FPS, planFrames, type Media, type MediaKind, type Plan } from "@/lib/plan";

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
  const [portrait, setPortrait] = useState(false);
  const say = (m: Msg) => setMsgs((x) => [...x, m]);

  async function upload(kind: MediaKind, files: FileList | null) {
    for (const file of Array.from(files ?? [])) {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("kind", kind);
      const res = await fetch("/api/upload", { method: "POST", body: fd });
      const data = await res.json();
      if (res.ok) setMedia((m) => [...m, data]);
      else say({ role: "ai", text: `Upload failed: ${data.error}` });
    }
  }

  async function send() {
    const text = prompt.trim();
    if (!text || busy) return;
    setPrompt("");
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
  const tracks: { name: string; items: { left: number; width: number; label: string }[] }[] = [
    { name: "Video", items: (plan?.scenes ?? []).map((s) => ({ left: s.start, width: s.duration, label: media.find((m) => m.id === s.mediaId)?.name ?? "Scene" })) },
    { name: "Text", items: (plan?.scenes ?? []).map((s) => ({ left: s.start, width: s.duration, label: s.headline })) },
    { name: "Audio", items: audio ? [{ left: 0, width: total, label: audio.name }] : [] },
  ];

  return (
    <main className="grid h-screen grid-cols-[260px_1fr_340px] grid-rows-[1fr_auto] gap-4 p-4">
      <aside className="glass enter row-span-2 flex flex-col gap-3 overflow-y-auto p-4">
        <h1 className="text-lg font-semibold tracking-tight">MotionCut</h1>
        <div className="grid grid-cols-2 gap-2">
          {KINDS.map((k) => (
            <label key={k.kind} className="glass spring cursor-pointer px-3 py-2 text-center text-sm font-medium">
              + {k.label}
              <input type="file" accept={k.accept} multiple className="hidden" onChange={(e) => upload(k.kind, e.target.files)} />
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
          {media.length === 0 && <li className="text-[var(--muted)]">Upload clips, screenshots, a logo or music.</li>}
        </ul>
      </aside>

      <section className="glass enter flex min-h-0 flex-col items-center justify-center gap-3 p-4">
        <div className="flex w-full items-center gap-2 text-sm">
          <button className={`glass spring px-3 py-1 ${!portrait ? "font-semibold" : ""}`} onClick={() => setPortrait(false)}>16:9</button>
          <button className={`glass spring px-3 py-1 ${portrait ? "font-semibold" : ""}`} onClick={() => setPortrait(true)}>9:16</button>
          <span className="ml-auto" />
          <button disabled={!plan || !!busy} className="glass spring px-3 py-1 disabled:opacity-40" onClick={() => exportMp4("16:9")}>Export 16:9</button>
          <button disabled={!plan || !!busy} className="glass spring px-3 py-1 disabled:opacity-40" onClick={() => exportMp4("9:16")}>Export 9:16</button>
        </div>
        <div className="flex min-h-0 w-full flex-1 items-center justify-center">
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
              style={{ width: portrait ? "auto" : "100%", height: portrait ? "100%" : "auto", maxHeight: "100%", aspectRatio: portrait ? "9/16" : "16/9", borderRadius: 24, overflow: "hidden" }}
            />
          ) : (
            <p className="text-[var(--muted)]">Describe your video in the chat, e.g. “make a 30s SaaS promo”.</p>
          )}
        </div>
      </section>

      <aside className="glass enter relative row-span-2 flex min-h-0 flex-col p-4 pb-24">
        <h2 className="mb-3 font-semibold tracking-tight">Edit chat</h2>
        <div className="flex flex-1 flex-col gap-2 overflow-y-auto text-sm">
          {msgs.map((m, i) => (
            <div key={i} className={`enter max-w-[85%] rounded-2xl px-3 py-2 ${m.role === "user" ? "self-end bg-blue-500 text-white" : "glass self-start"}`}>{m.text}</div>
          ))}
          {busy && <div className="glass enter self-start px-3 py-2 text-[var(--muted)]">{busy}</div>}
        </div>
        <form className="glass absolute inset-x-4 bottom-4 flex items-center gap-2 !rounded-full py-2 pl-5 pr-2" onSubmit={(e) => { e.preventDefault(); send(); }}>
          <input value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Ask for an edit…" aria-label="Edit request" className="min-w-0 flex-1 bg-transparent outline-none placeholder:text-[var(--muted)]" />
          <button disabled={!prompt.trim() || !!busy} aria-label="Send" className="spring grid h-9 w-9 place-items-center rounded-full bg-blue-500 text-white disabled:opacity-40">↑</button>
        </form>
      </aside>

      <section className="glass enter flex flex-col gap-2 p-4 text-xs">
        {tracks.map((t) => (
          <div key={t.name} className="flex items-center gap-3">
            <span className="w-12 text-[var(--muted)]">{t.name}</span>
            <div className="relative h-8 flex-1 rounded-xl bg-black/5 dark:bg-white/5">
              {t.items.map((it, i) => (
                <div key={i} title={it.label} className="glass enter absolute inset-y-0.5 truncate !rounded-lg px-2 leading-7" style={{ left: `${(it.left / total) * 100}%`, width: `${(it.width / total) * 100}%` }}>{it.label}</div>
              ))}
            </div>
          </div>
        ))}
      </section>
    </main>
  );
}
