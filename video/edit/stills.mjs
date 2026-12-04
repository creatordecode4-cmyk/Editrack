// Render QA stills:  node edit/stills.mjs <outDir> <frame> [frame...]   (or  --every <sec> [from] [to])
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition, openBrowser} from '@remotion/renderer';
import path from 'path';
import fs from 'fs';
const [outDir, ...rest] = process.argv.slice(2);
fs.mkdirSync(outDir, {recursive: true});
const exe = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const BD = process.env.BUNDLE_DIR ?? 'build';
const serveUrl = fs.existsSync(BD + '/index.html') && !process.env.REBUNDLE ? path.resolve(BD) : await bundle({entryPoint: path.resolve('src/index.ts'), outDir: path.resolve(BD)});
const chromiumOptions = {gl: 'swangle'};
const browser = await openBrowser('chrome', {browserExecutable: exe, chromiumOptions});
const comp = await selectComposition({serveUrl, id: 'Main', puppeteerInstance: browser, browserExecutable: exe, chromiumOptions});
let frames = [];
if (rest[0] === '--every') {
  const step = Number(rest[1]) * 30, from = Number(rest[2] ?? 0) * 30, to = rest[3] ? Number(rest[3]) * 30 : comp.durationInFrames - 1;
  for (let f = from; f <= to; f += step) frames.push(Math.round(f));
} else frames = rest.map(Number);
const scale = Number(process.env.SCALE ?? 0.5);
const t0 = Date.now();
for (const f of frames) {
  await renderStill({composition: comp, serveUrl, frame: f, output: path.join(outDir, `f${String(f).padStart(5, '0')}.jpg`), imageFormat: 'jpeg', jpegQuality: 85, scale, puppeteerInstance: browser, browserExecutable: exe, chromiumOptions});
}
console.log(`${frames.length} stills in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
await browser.close({silent: true});
