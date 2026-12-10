import {readFileSync, readdirSync} from "node:fs";
import {test} from "node:test";
import assert from "node:assert/strict";
import path from "node:path";
import {fileURLToPath} from "node:url";

const TESTS_DIR = path.dirname(fileURLToPath(import.meta.url));
// `page_checks.mjs` imports the helper itself, so a test that imports it hides the file too.
const HIDING_IMPORT = /from "\.\/page_checks\.mjs"|import "\.\/no_local_settings\.mjs"/;

test("every browser test hides this machine's settings file defect", async () => {
  // Defect: a browser test started the Studio with the machine's `playbook.local.json`, which names real speech and
  // transcription servers, so a test run could call real models. Fix: every browser test imports `no_local_settings.mjs`.
  const open = readdirSync(TESTS_DIR).filter((name) => name.endsWith(".e2e.test.mjs"))
    .filter((name) => !HIDING_IMPORT.test(readFileSync(path.join(TESTS_DIR, name), "utf8")));
  assert.deepEqual(open, []);
  assert.match(readFileSync(path.join(TESTS_DIR, "page_checks.mjs"), "utf8"), /import "\.\/no_local_settings\.mjs"/);
  await import("./no_local_settings.mjs");
  assert.match(process.env.MVS_LOCAL_SETTINGS_FILE, /no-local-settings/);
});
