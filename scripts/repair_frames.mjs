// Re-render chosen frames of a JPEG sequence one at a time (fixes Chrome's
// occasional tiled frames). Usage:
//   node scripts/repair_frames.mjs out/seq $(python3 scripts/find_tiled_frames.py out/seq)
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import path from "node:path";

const [dir, ...frames] = process.argv.slice(2);
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const browserExecutable = process.env.BROWSER || null;
const comp = await selectComposition({ serveUrl, id: "MotionDesignEp01", browserExecutable });
for (const f of frames) {
  const frame = parseInt(f, 10);
  const output = path.join(dir, `element-${String(frame).padStart(4, "0")}.jpeg`);
  await renderStill({ serveUrl, composition: comp, frame, output, browserExecutable, imageFormat: "jpeg", jpegQuality: 95, overwrite: true });
  console.log("repaired", frame);
}
