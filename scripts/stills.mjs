// Render stills at given seconds from one bundle and save PNGs.
// Usage: node scripts/stills.mjs <outDir> <sec> [sec...]
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import path from "node:path";
import fs from "node:fs";

const [outDir, ...secs] = process.argv.slice(2);
fs.mkdirSync(outDir, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const browserExecutable = process.env.BROWSER || null;
const comp = await selectComposition({ serveUrl, id: "MotionDesignEp01", browserExecutable });
for (const s of secs) {
  const frame = Math.round(parseFloat(s) * 30);
  const output = path.join(outDir, `t${String(s).padStart(5, "0")}.png`);
  await renderStill({ serveUrl, composition: comp, frame, output, browserExecutable, scale: 0.5 });
  console.log("still", s);
}
