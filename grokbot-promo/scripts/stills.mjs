// Render review stills in one bundle. Usage:
//   node scripts/stills.mjs <outDir> <composition> '<json list of {name, frame, props}>' [scale]
import { bundle } from '@remotion/bundler';
import { renderStill, selectComposition } from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';

const [, , outDir, compId, listJson, scaleArg] = process.argv;
const list = JSON.parse(listJson);
const scale = Number(scaleArg ?? 0.5);
const browserExecutable = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
fs.mkdirSync(outDir, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.resolve('src/index.ts'), publicDir: path.resolve('public') });
for (const item of list) {
  const inputProps = item.props ?? {};
  const composition = await selectComposition({ serveUrl, id: compId, inputProps, browserExecutable });
  const output = path.join(outDir, `${item.name}.png`);
  const t = Date.now();
  await renderStill({ serveUrl, composition, output, frame: item.frame, inputProps, scale, browserExecutable, timeoutInMilliseconds: 120000 });
  console.log(`still ${item.name} f${item.frame} ${((Date.now() - t) / 1000).toFixed(1)}s -> ${output}`);
}
