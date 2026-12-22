// Worst draw calls and triangles over the whole map, in both quality modes. Usage: npm run build && npm run test:budget
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { preview } from 'vite';
const { chromium } = createRequire(import.meta.url)('playwright');

const server = await preview({ preview: { port: 0 } });
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 160, height: 90 } });
await page.goto(server.resolvedUrls.local[0] + '?test');
await page.waitForFunction('window.ready');
const eyes = [];
for (let x = -75; x <= 90; x += 15) for (let y = -72; y <= 70; y += 14) eyes.push([x, y, 1.65]);
for (let y = -80; y <= 70; y += 25) eyes.push([-92, y, 8.65]);
eyes.push([-58, -25, 2.85], [-20, -20, 2.85], [-42, 24, 6.05], [-4, 30, 2.85], [50, -12, 5.3], [62, -19, 5.3], [23.7, -50, -0.55]);
let failed = false;
for (const mode of ['High', 'Low']) {
  const r = await page.evaluate(([eyes, low]) => {
    window.setHigh(!low);
    const out = [];
    for (const e of eyes) for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      out.push({ ...window.shot(e, [e[0] + Math.cos(a) * 10, e[1] + Math.sin(a) * 10, e[2]], 75), e });
    }
    return out;
  }, [eyes, mode === 'Low']);
  const top = (k) => r.reduce((m, v) => (v[k] > m[k] ? v : m));
  const c = top('calls'), t = top('triangles');
  const ok = c.calls < 150 && t.triangles < 300000;
  failed ||= !ok;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${mode}: ${r.length} views, worst ${c.calls} draw calls at [${c.e}], worst ${t.triangles} triangles at [${t.e}]`);
}
await browser.close();
await server.close();
process.exit(failed ? 1 : 0);
