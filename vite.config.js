import { defineConfig } from 'vite';

// Relative base, so the same build works at any GitHub Pages sub-path.
// "single" mode puts the model inside the script, for a one-file phone preview.
export default defineConfig(({ mode }) => ({
  base: './',
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 3000,
    ...(mode === 'single' && { outDir: 'dist-single', assetsInlineLimit: 1e8 }),
  },
}));
