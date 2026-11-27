// The live view shows the pictures a scene names, in a real browser: a picture of the program's library (an object) in a
// motion scene must be drawn, not left as a broken image.
// Run: node --test --test-timeout=600000 studio/tests/live_view_pictures.e2e.test.mjs
import {after, before, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium} from "playwright";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const READY_LIMIT_MS = 180000;
const VIEW_READY_LIMIT_MS = 60000;

let browser;
let serverProcess;
let projectsDir;
let serverUrl;

before(async () => {
  const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
  assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-live-pictures-"));
  serverUrl = await new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
    const limit = setTimeout(() => reject(new Error("the studio printed no ready line")), READY_LIMIT_MS);
    serverProcess.on("exit", (code) => reject(new Error(`the studio ended with ${code}`)));
    serverProcess.stdout.on("data", (chunk) => {
      const match = String(chunk).match(/Media Vibe Studio on (http:\/\/[^/]+)\//);
      if (match) {
        clearTimeout(limit);
        resolve(match[1]);
      }
    });
  });
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  rmSync(projectsDir, {recursive: true, force: true});
});

test("a library picture in a motion scene is drawn in the live view, not left as a broken image defect", async () => {
  // Defect: in the live view a motion scene's pictures never showed: the page turned every picture path into a
  // file:// address, which a page opened over the network may not load.
  // Fix: the page keeps the path as it is when it is opened over the network, so the studio's server serves the picture.
  const page = await browser.newPage({viewport: {width: 1440, height: 900}});
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").fill("Live pictures");
  await page.getByRole("radio", {name: /^Long/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  await page.getByRole("button", {name: "Change tool"}).click();
  await page.getByRole("button", {name: "Tool motion"}).click();
  await page.getByRole("button", {name: "Edit as JSON"}).click();
  const example = JSON.parse(await page.getByRole("textbox", {name: "Content as JSON"}).inputValue());
  delete example.sceneries;                                          // the tool's example names photos the library may lack
  example.objects.forEach((item) => { item.src = "object:umbrella"; });
  await page.getByRole("textbox", {name: "Content as JSON"}).fill(JSON.stringify(example));
  await page.getByRole("textbox", {name: "Content as JSON"}).blur();
  const readImages = () => {
    const pageDocument = document.querySelector("iframe[title='Scene page']")?.contentDocument;
    return pageDocument ? [...pageDocument.querySelectorAll("img")] : [];
  };
  try {
    await page.waitForFunction((read) => { const images = new Function(`return (${read})()`)(); return images.length > 0 && images.every((image) => image.complete); },
                               readImages.toString(), {timeout: VIEW_READY_LIMIT_MS});
  } catch (error) {
    const seen = await page.evaluate(() => ({frame: document.querySelector("iframe[title='Scene page']")?.src,
                                             words: document.body.innerText.slice(0, 600)}));
    throw new Error(`no picture was drawn: ${JSON.stringify(seen)}`, {cause: error});
  }
  const drawn = await page.evaluate((read) => new Function(`return (${read})()`)().map((image) => image.naturalWidth > 0),
                                    readImages.toString());
  assert.ok(drawn.length >= 1 && drawn.every(Boolean), `every umbrella is drawn: ${drawn}`);
  await page.close();
});

test("a flowchart's boxes are drawn in the live view, not an error about reading '0' defect", async () => {
  // Defect: the live view of every flowchart, state machine and graph walk scene showed "Cannot read properties of
  // undefined (reading '0')" and no drawing: the page handed the scene to the template page as lists of its own
  // window, and the layout code in that page laid nothing out for them.
  // Fix: the graph kit copies the lists into its own window before it lays the graph out.
  const page = await browser.newPage({viewport: {width: 1440, height: 900}});
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").fill("Live flowchart");
  await page.getByRole("radio", {name: /^Long/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  await page.getByRole("button", {name: "Change tool"}).click();
  await page.getByRole("button", {name: "Tool flowchart"}).click();
  const labels = page.frameLocator("iframe[title='Scene page']").locator(".graph-label");
  await labels.first().waitFor({timeout: VIEW_READY_LIMIT_MS});
  assert.equal(await labels.count(), 4, "the example flowchart's four boxes are drawn");
  assert.equal(await page.getByText(/Cannot read properties/).count(), 0, "the view shows no error");
  await page.close();
});
