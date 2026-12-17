// Render selected frames of AloeAd to PNG (one bundle, one browser): node stills.mjs outdir f1 f2 ...
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import path from 'node:path';
const [outDir, ...frames] = process.argv.slice(2);
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts')});
const opts = {serveUrl, id: 'AloeAd', browserExecutable: '/opt/pw-browsers/chromium'};
const composition = await selectComposition(opts);
for (const f of frames.map(Number)) {
  await renderStill({...opts, composition, frame: f, output: path.join(outDir, `f${String(f).padStart(4, '0')}.png`)});
  console.log('still', f);
}
