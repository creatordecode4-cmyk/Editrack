// Takes the review screenshots from the built game. Usage: npm run build && npm run shots
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { preview } from 'vite';
const { chromium } = createRequire(import.meta.url)('playwright');

const OUT = 'docs/stage2';
mkdirSync(OUT, { recursive: true });
const SHOTS = {
  '01-aerial-reference-angle': [[118, -136, 78], [-6, -4, 0], 46],
  '02-aerial-north-east': [[112, 128, 72], [0, 4, 0], 50],
  '03-central-yard': [[20.5, 9, 1.65], [-12, -14, 2.4], 75],
  '04-warehouse-a-inside': [[-58, -25, 2.85], [-20, -24, 2.6], 78],
  '05-warehouse-b-mezzanine': [[-42.5, 24, 6.05], [-14, 31, 1.6], 78],
  '06-office-ground': [[63.5, -13.2, 1.8], [47, -10.5, 1.5], 80],
  '07-office-outside': [[78, -31, 1.65], [58, -13, 3.6], 70],
  '08-bridge-deck': [[-93, -40, 8.65], [-80, 20, 3], 78],
  '09-drain': [[23.7, -58, -0.55], [23.7, 0, -0.9], 75],
  '10-quay': [[-39, -71, 1.65], [0, -73, 0.6], 78],
  '11-north-lane': [[-62, 53, 1.65], [0, 58, 1.8], 75],
  '12-dock-close': [[6, -36, 1.9], [-15, -25, 3.4], 70],
  '13-containers-close': [[60.5, 27.5, 1.65], [70, 22.6, 2.0], 70],
  '14-pipe-bridge': [[-47, 5, 1.65], [-36, 4, 4.2], 82],
  '15-under-bridge': [[-80, -22, 1.65], [-93, -52, 3.6], 75],
  '16-sheet-piles-from-river': [[16, -98, 2.5], [-14, -78, -0.6], 60],
  '18-office-close': [[41.5, -28.5, 1.8], [52, -20, 3.4], 72],
  '19-warehouse-b-front': [[18, 23, 1.65], [2, 29, 4], 75],
  '17-roof-steel': [[-30, -26, 2.85], [-16, -20, 8.2], 80],
};
const only = process.argv[2];
const server = await preview({ preview: { port: 4199 }, logLevel: 'error' });
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
let bad = 0;
async function open(size) {
  const page = await browser.newPage({ viewport: size, deviceScaleFactor: 2 });
  page.on('console', (m) => { if (m.type() === 'error') { bad++; console.log('console error:', m.text()); } });
  page.on('pageerror', (e) => { bad++; console.log('page error:', e.message); });
  await page.goto('http://localhost:4199/?test');
  await page.waitForFunction(() => window.ready, null, { timeout: 60000 });
  return page;
}
const jobs = Object.entries(SHOTS).filter(([n]) => !only || n.includes(only));
// three pages side by side, each takes every third shot
await Promise.all([0, 1, 2].map(async (w) => {
  const page = await open({ width: 1280, height: 640 });
  for (const [name, s] of jobs.filter((_, i) => i % 3 === w)) {
    const info = await page.evaluate((v) => window.shot(...v), s);
    await page.screenshot({ path: `${OUT}/${name}.jpg`, quality: 86 });
    console.log(name, `${info.calls} draw calls, ${info.triangles} triangles`);
  }
  await page.close();
}));
if (!only || 'plan'.includes(only)) {
  const page = await open({ width: 1000, height: 1000 });
  await page.evaluate(() => window.planShot());
  await page.screenshot({ path: `${OUT}/00-plan.jpg`, quality: 90 });
}
await browser.close();
await server.close();
process.exit(bad ? 1 : 0);
