import { readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { bundle } from "@remotion/bundler";
import { renderMedia, selectComposition } from "@remotion/renderer";
import { parsePlan, type Media } from "@/lib/plan";

let bundled: Promise<string> | null = null;

// shortcut: renders on this server with headless Chrome, which works locally but not in Vercel functions; switch to @remotion/lambda to export on Vercel.
export async function POST(req: Request) {
  const body = await req.json().catch(() => null);
  const origin = new URL(req.url).origin;
  // Only our own uploads may be loaded by the renderer.
  const media: Media[] = (Array.isArray(body?.media) ? body.media : [])
    .filter((m: Media) => typeof m.url === "string" && /^\/uploads\/[\w.-]+$/.test(m.url))
    .map((m: Media) => ({ id: String(m.id), name: String(m.name), kind: m.kind, url: origin + m.url }));
  let plan;
  try {
    plan = parsePlan(body?.plan, new Set(media.map((m) => m.id)));
  } catch (e) {
    return Response.json({ error: (e as Error).message }, { status: 400 });
  }
  const portrait = body?.format === "9:16";
  const inputProps = { plan, media, portrait };

  bundled ??= bundle({ entryPoint: join(process.cwd(), "remotion/index.tsx") }).catch((e) => ((bundled = null), Promise.reject(e)));
  const serveUrl = await bundled;
  const browserExecutable = process.env.REMOTION_BROWSER || null;
  const composition = await selectComposition({ serveUrl, id: "MotionCut", inputProps, browserExecutable });
  const out = join(tmpdir(), `motioncut-${crypto.randomUUID()}.mp4`);
  try {
    await renderMedia({ composition, serveUrl, codec: "h264", crf: 18, audioBitrate: "256k", inputProps, outputLocation: out, browserExecutable });
    return new Response(await readFile(out), {
      headers: { "Content-Type": "video/mp4", "Content-Disposition": `attachment; filename="motioncut-${portrait ? "9x16" : "16x9"}.mp4"` },
    });
  } finally {
    await rm(out, { force: true });
  }
}
