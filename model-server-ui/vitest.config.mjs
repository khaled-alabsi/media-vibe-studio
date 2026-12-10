// The unit and component tests: Vitest with jsdom, files under tests/unit/.
import {defineConfig} from "vitest/config";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    include: ["tests/unit/**/*.test.{js,jsx}"],
    setupFiles: ["tests/unit/setup.js"],
    css: false,
    restoreMocks: true,
  },
});
