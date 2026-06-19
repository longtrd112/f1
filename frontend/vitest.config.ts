/// <reference types="vitest" />
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Vitest config for the frontend. jsdom gives component tests a DOM; the
// setup file wires in jest-dom matchers (toBeInTheDocument, etc.). Pure-logic
// tests (tyres, client) don't need the DOM but run fine under jsdom too.
export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test-setup.ts"],
  },
});
