// Folds the "single" build into one HTML file: dist-single/river-yard.html
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
const D = 'dist-single/';
const file = (ext) => readFileSync(D + 'assets/' + readdirSync(D + 'assets').find((f) => f.endsWith(ext)), 'utf8');
const html = readFileSync(D + 'index.html', 'utf8')
  .replace(/\s*<script type="module"[^>]*><\/script>/, '')
  .replace(/<link rel="stylesheet"[^>]*>/, () => `<style>${file('.css')}</style>`)
  .replace('</body>', () => `<script type="module">${file('.js').replaceAll('</script', '<\\/script')}</script>\n</body>`);
writeFileSync(D + 'river-yard.html', html);
console.log(`river-yard.html ${(html.length / 1e6).toFixed(2)} MB`);
