// The programs a browser test of the studio starts on this machine, found the same way on Windows, macOS and Linux: the
// repository's Python and the build of the studio's page.
import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import path from "node:path";
import {fileURLToPath} from "node:url";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const IS_WINDOWS = process.platform === "win32";

// The Python of the repository's one environment: `Scripts/python.exe` on Windows, `bin/python` elsewhere.
export const REPO_PYTHON = path.join(REPO_ROOT, ".venv", IS_WINDOWS ? "Scripts/python.exe" : "bin/python");

// Build the studio's page, unless MVS_KEEP_BUILT_PAGE or MVS_PAGE_DIR says to serve a page already built. npm is started
// through the shell, since on Windows it is `npm.cmd`, which a program started without a shell cannot be.
export function buildStudioPage() {
  if (process.env.MVS_KEEP_BUILT_PAGE || process.env.MVS_PAGE_DIR) {
    return;
  }
  const build = spawnSync("npm run build:studio", {cwd: REPO_ROOT, encoding: "utf8", shell: true});
  assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
}
