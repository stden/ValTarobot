import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [svelte()],
  build: {
    outDir: '../static/mini-app',
    emptyOutDir: true
  },
  server: {
    port: 5173,
    hmr: {
      protocol: 'ws'
    }
  }
});