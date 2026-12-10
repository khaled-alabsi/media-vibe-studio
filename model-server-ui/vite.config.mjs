// Builds and serves the model server's web app. `npm run dev` serves on port 8796 and passes /api to the model server
// (MODEL_SERVER_URL, default http://127.0.0.1:8791) with /api cut off, so the page calls the same ./api/v1/... addresses
// it calls behind the container's nginx. Every address in the built page is relative, so any base path works.
import {defineConfig} from "vite";
import react from "@vitejs/plugin-react";

const MODEL_SERVER_URL = process.env.MODEL_SERVER_URL ?? "http://127.0.0.1:8791";
const HALF_HOUR_MS = 1800000;   // an SVG drawing or a presenter clip takes minutes

const proxy = {
  "/api/": {   // with the slash: "/api-config.json" is the page's own file
    target: MODEL_SERVER_URL,
    changeOrigin: true,
    rewrite: (path) => path.replace(/^\/api/, ""),
    timeout: HALF_HOUR_MS,
    proxyTimeout: HALF_HOUR_MS,
  },
};

export default defineConfig({
  base: "./",
  plugins: [react()],
  server: {port: 8796, strictPort: true, host: "127.0.0.1", proxy},
  preview: {port: 8796, strictPort: true, host: "127.0.0.1", proxy},   // `npm run preview` serves the built page the way `npm run dev` does
  build: {outDir: "dist", emptyOutDir: true},
});
