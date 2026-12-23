import { defineConfig } from 'vite';
export default defineConfig({ base: './', build: { outDir: '../site', emptyOutDir: true, chunkSizeWarningLimit: 2000, target: 'es2022' }, server: { host: '127.0.0.1', port: 5273, strictPort: true } });
