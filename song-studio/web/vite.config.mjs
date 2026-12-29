// Builds Song Studio's page: `npm run build:song-studio` from the repository root writes song-studio/web/dist/, which its server serves.
// Every address in the built page is relative, so it works under any base path a reverse proxy puts in front of it.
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
