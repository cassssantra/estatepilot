/// <reference types="vitest" />
import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const target = env.VITE_PROXY_TARGET || 'http://localhost:8000';
  return {
    plugins: [react()],
    server: {
      port: 5174,
      // Dev-only proxy so the browser can call /api/v1 without CORS setup.
      proxy: { '/api': { target, changeOrigin: true } },
    },
    test: { environment: 'node', include: ['src/**/*.test.ts'] },
  };
});
