import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';

// Relative base, so the same build works at any GitHub Pages sub-path.
// "single" mode puts the model inside the script, for a one-file phone preview.
export default defineConfig(({ mode }) => ({
  base: './',
  // the preview viewer may block WebAssembly, which the mesh decoder needs, so it gets the plain model
  plugins: mode === 'single' ? [{
    name: 'plain-model',
    enforce: 'pre',
    resolveId: (id) => (id.endsWith('assets/map.glb?url') ? fileURLToPath(new URL('build/map-plain.glb', import.meta.url)) + '?url' : null),
  }] : [],
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 3000,
    ...(mode === 'single' && { outDir: 'dist-single', assetsInlineLimit: 1e8 }),
  },
}));
