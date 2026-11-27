// Builds the studio's page: `npm run build:studio` from the repository root writes studio/web/dist/, which the studio
// server serves at its root. Every address in the built page is relative ("./assets/..."), so the page works under
// any base path a reverse proxy puts in front of it.
import path from "node:path";
import {fileURLToPath} from "node:url";
import {defineConfig} from "vite";
import react from "@vitejs/plugin-react";

const WEB_DIR = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  root: WEB_DIR,
  base: "./",
  plugins: [react()],
  build: {outDir: path.join(WEB_DIR, "dist"), emptyOutDir: true},
});
