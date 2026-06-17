import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The dev server runs on :5173 (the origin the API's CORS allows).
// `proxy` forwards /api/* to the FastAPI process on :8000, so the browser
// makes same-origin calls in dev and we avoid CORS entirely for proxied paths.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
