import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Relative base: the same build is served from app:// in Electron and from any path on the web.
export default defineConfig({
  base: "./",
  plugins: [react()],
  worker: { format: "es" },
  build: { target: "es2022", sourcemap: true },
});
