import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import { fileURLToPath } from 'node:url';

const backend = process.env.VITE_API_PROXY ?? 'http://127.0.0.1:8000';
export default defineConfig({
  plugins: [react()],
  server: { host: '127.0.0.1', strictPort: true, fs: {
    strict: true,
    allow: [fileURLToPath(new URL('.', import.meta.url))],
    deny: ['.env', '.env.*', '*.{crt,pem}', '**/.git/**', '**/.home/**', '**/.npm/**', '**/.tmp/**'],
  }, proxy: {
    '/api': { target: backend, changeOrigin: false },
    '/media': { target: backend, changeOrigin: false },
    '/demo-mail': { target: backend, changeOrigin: false },
  } },
  test: { include: ['src/tests/**/*.test.{ts,tsx}'], environment: 'jsdom', restoreMocks: true },
});
