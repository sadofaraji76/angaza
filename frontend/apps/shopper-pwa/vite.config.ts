import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  base: '/angaza/',
  plugins: [react()],
  resolve: {
    alias: {
      '@angaza/shared': path.resolve(__dirname, '../../packages/shared/src'),
    },
  },
  server: {
    fs: {
      allow: ['../..'],
    },
  },
});
