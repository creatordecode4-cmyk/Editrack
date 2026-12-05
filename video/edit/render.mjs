// Render a frame range to a silent H.264 chunk:  node edit/render.mjs <from> <to> <out.mp4>   (COMP=Intro for the montage)
import {bundle} from '@remotion/bundler';
import {renderMedia, selectComposition} from '@remotion/renderer';
import path from 'path';
import fs from 'fs';
const [from, to, out] = process.argv.slice(2);
const exe = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const serveUrl = fs.existsSync('build/index.html') && !process.env.REBUNDLE ? path.resolve('build') : await bundle({entryPoint: path.resolve('src/index.ts'), outDir: path.resolve('build')});
const chromiumOptions = {gl: 'swangle'};
const composition = await selectComposition({serveUrl, id: process.env.COMP ?? 'Main', browserExecutable: exe, chromiumOptions});
const t0 = Date.now();
let last = 0;
await renderMedia({
  composition, serveUrl, codec: 'h264', outputLocation: out,
  frameRange: [Number(from), Math.min(Number(to), composition.durationInFrames - 1)],
  imageFormat: 'jpeg', jpegQuality: 95, crf: Number(process.env.CRF ?? 17), pixelFormat: 'yuv420p', x264Preset: 'medium', colorSpace: 'bt709',
  muted: true, concurrency: Number(process.env.CONC ?? 4), browserExecutable: exe, chromiumOptions,
  onProgress: ({renderedFrames, encodedFrames}) => {
    if (Date.now() - last > 30000) { last = Date.now(); console.log(`rendered ${renderedFrames} encoded ${encodedFrames} ${((Date.now() - t0) / 1000).toFixed(0)}s`); }
  },
});
console.log(`DONE ${out} in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
