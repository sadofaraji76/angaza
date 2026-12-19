import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

/**
 * Dev server proxies the real backend routes (health at root, /api/v1 below)
 * so the api-client works against a local `uvicorn angaza.main:app` without
 * CORS setup. The backend's default CORS allow-list already includes
 * http://localhost:5173 (core/config.py).
 */
export default defineConfig({
  base: "/angaza/",
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/healthz": "http://localhost:8000",
      "/readyz": "http://localhost:8000",
    },
  },
  build: {
    target: "es2022",
  },
  test: {
    environment: "jsdom",
  },
});
