// A fault in one part of the page stops that part alone. A small page holds one part inside the real boundary, and the part is
// made to throw while it draws.
// Run: node --test --test-timeout=300000 studio/tests/part_boundary.e2e.test.mjs
import {after, before, test} from "node:test";
import "./no_local_settings.mjs";
import assert from "node:assert/strict";
import {mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {build} from "vite";
import {chromium} from "playwright";

const SEEN_LIMIT_MS = 15000;
const WEB_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../web");

let browser;
let script;
let buildDir;

before(async () => {
  buildDir = mkdtempSync(path.join(tmpdir(), "mvs-part-"));
  const entry = `${WEB_ROOT}/src/part_page.jsx`;      // no file: the plugin below gives its source
  const source = `
    import React from "react";
    import {createRoot} from "react-dom/client";
    import {MantineProvider} from "@mantine/core";
    import {PartBoundary} from "${WEB_ROOT}/src/PartBoundary.jsx";
    const Part = ({change}) => { if (change.isBroken) { throw new Error("no words here"); } return <p>The part draws {change.words}</p>; };
    const Page = () => {
      const [change, setChange] = React.useState({words: "one"});
      return <MantineProvider>
        <PartBoundary name="The details" change={change}><Part change={change} /></PartBoundary>
        <p>The rest stays</p>
        <button onClick={() => setChange({isBroken: true})}>Break</button>
        <button onClick={() => setChange({words: "two"})}>Undo</button>
      </MantineProvider>;
    };
    createRoot(document.getElementById("root")).render(<Page />);`;
  const made = await build({
    root: WEB_ROOT, configFile: false, logLevel: "error",
    plugins: [{name: "part-page", enforce: "pre", resolveId: (id) => (id === entry ? entry : null),
               load: (id) => (id === entry ? source : null)}],
    build: {write: false, outDir: buildDir, lib: {entry, formats: ["iife"], name: "partPage"}},
    define: {"process.env.NODE_ENV": '"production"'},
  });
  script = [made].flat()[0].output.find((file) => file.type === "chunk").code;
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  rmSync(buildDir, {recursive: true, force: true});
});

test("a part that fails says so and leaves the rest, and the next change brings it back defect", async () => {
  // Defect: a formula the form could not draw left the whole page white, with no way back but a reload.
  // Fix: a boundary round each part of the page holds the fault.
  const page = await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.addScriptTag({content: script});
  await page.getByText("The part draws one").waitFor({timeout: SEEN_LIMIT_MS});
  await page.getByRole("button", {name: "Break"}).click();
  const alert = page.getByRole("alert");
  await alert.waitFor({timeout: SEEN_LIMIT_MS});
  assert.match(await alert.innerText(), /^The details stopped because of a fault\./);
  assert.equal(await page.getByText("The rest stays").isVisible(), true);
  await page.getByRole("button", {name: "Reload this part"}).click();
  assert.equal(await alert.isVisible(), true, "a fault that is still there is still said");
  await page.getByRole("button", {name: "Undo"}).click();
  await page.getByText("The part draws two").waitFor({timeout: SEEN_LIMIT_MS});
  assert.equal(await alert.count(), 0);
});
