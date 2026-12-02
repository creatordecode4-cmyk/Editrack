// Render sparse stills (one bundle, many frames) for layout checks.
// usage: node scripts/stills.mjs <outDir> <scale> <frame,frame,...|beats>
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition, openBrowser} from '@remotion/renderer';
import fs from 'node:fs';
import path from 'node:path';

const [outDir, scaleArg, framesArg] = process.argv.slice(2);
const scale = Number(scaleArg || 0.25);
fs.mkdirSync(outDir, {recursive: true});
const browserExecutable = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts'), onProgress: () => {}});
const browser = await openBrowser('chrome', {browserExecutable, chromeMode: 'headless-shell'});
const composition = await selectComposition({serveUrl, id: 'Main', puppeteerInstance: browser, chromeMode: 'headless-shell'});
const frames = framesArg.split(',').map(Number);
let n = 0;
for (const frame of frames) {
  const output = path.join(outDir, `f${String(n).padStart(3, '0')}_${frame}.jpg`);
  await renderStill({composition, serveUrl, output, frame: Math.min(frame, composition.durationInFrames - 1), scale, imageFormat: 'jpeg', jpegQuality: 88, puppeteerInstance: browser, chromeMode: 'headless-shell'});
  n++;
  if (n % 10 === 0) console.log('rendered', n, '/', frames.length);
}
await browser.close({silent: true});
console.log('done', n);
