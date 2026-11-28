import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import type { MediaKind } from "@/lib/plan";

const MIME: Record<MediaKind, string> = { video: "video/", image: "image/", logo: "image/", audio: "audio/" };
const MAX = 500 * 1024 * 1024;

// shortcut: saves to ./uploads on local disk, move to Vercel Blob before deploying (Vercel's disk is read-only).
export async function POST(req: Request) {
  const form = await req.formData();
  const file = form.get("file");
  const kind = form.get("kind") as MediaKind;
  if (!(file instanceof File) || !MIME[kind]) return Response.json({ error: "Bad upload" }, { status: 400 });
  if (!file.type.startsWith(MIME[kind])) return Response.json({ error: `Expected a ${kind} file` }, { status: 400 });
  if (file.size > MAX) return Response.json({ error: "File over 500 MB" }, { status: 413 });

  const id = crypto.randomUUID().slice(0, 8);
  const name = `${id}-${file.name.replace(/[^\w.-]/g, "_").slice(-80)}`;
  const dir = join(process.cwd(), "uploads");
  await mkdir(dir, { recursive: true });
  await writeFile(join(dir, name), Buffer.from(await file.arrayBuffer()));
  return Response.json({ id, name: file.name, kind, url: `/uploads/${name}` });
}
