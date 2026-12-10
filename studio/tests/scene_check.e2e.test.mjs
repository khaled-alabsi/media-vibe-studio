// The Problems list in the studio page shows what d2v refuses only once it draws a scene, as the owner edits: a hash table
// step naming a key the table does not hold yet, a 3D `sit` given a `to`, and moving pictures placed outside a Short frame.
// Run: node --test --test-timeout=900000 studio/tests/scene_check.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const PROBLEM_LIMIT_MS = 240000;        // d2v draws the scene once in a browser of its own before it answers
const SIZE_LIST = [["phone", devices["iPhone 13"], 390], ["desktop", {viewport: {width: 1440, height: 900}}, 1440]];
const contractOf = (name) => JSON.parse(readFileSync(path.join(REPO_ROOT, "renderer_web/templates", `${name}.contract.json`), "utf8"));

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
  assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-check-e2e-"));
  const usersFile = path.join(projectsDir, "users.json");
  writeFileSync(usersFile, JSON.stringify({admin: "admin"}));
  serverUrl = await new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir,
                           "--users-file", usersFile], {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
    const limit = setTimeout(() => reject(new Error("the studio server printed no ready line")), SERVER_READY_LIMIT_MS);
    let errorText = "";
    serverProcess.stderr.on("data", (chunk) => { errorText += chunk; });
    serverProcess.on("exit", (code) => reject(new Error(`the studio server ended with ${code}: ${errorText}`)));
    serverProcess.stdout.on("data", (chunk) => {
      const match = String(chunk).match(/Media Vibe Studio on http:\/\/[^:]+:(\d+)\//);
      if (match) {
        clearTimeout(limit);
        resolve(`http://127.0.0.1:${match[1]}`);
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

async function openNewProject(page, name) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("radio", {name: /^Short/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
}

async function showSettings(page, isPhone, partName) {
  if (isPhone) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).tap();
  }
  await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: partName}).click();
}

async function pickTool(page, toolName) {
  await page.getByRole("button", {name: "Change tool"}).click();
  await page.getByLabel("Search tools").fill(toolName.replace(/_/g, " "));   // the picker searches the names as they read
  await page.getByRole("button", {name: `Tool ${toolName}`, exact: true}).click();
}

for (const [kindName, options, width] of SIZE_LIST) {
  describe(`the Problems list at ${width} px (${kindName})`, () => {
    const isPhone = kindName === "phone";
    const problemsAfter = async (toolName, content, animations) => {
      const context = await browser.newContext({...options, viewport: {width, height: 900}});
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openNewProject(page, `Check ${toolName} ${width}`);
        await showSettings(page, isPhone, "Tool");
        await pickTool(page, toolName);
        if (content) {
          await page.getByRole("button", {name: "Edit as JSON"}).click();
          await page.getByLabel("Content as JSON").fill(JSON.stringify(content));
        }
        if (animations) {      // actions a new scene does not start with, written to the saved project
          const folder = decodeURIComponent(page.url().split("#/project/")[1]);
          const address = new URL(`/api/projects/${folder}`, page.url()).href;
          await page.waitForTimeout(2000);      // the typed content is saved a moment after the last key
          const project = await (await page.request.get(address)).json();
          project.scenes[0].animations = animations;
          assert.equal((await page.request.put(address, {data: project})).status(), 200);
          await page.reload();
        }
        await showSettings(page, isPhone, "Scene");
        const problems = page.getByRole("list", {name: "Problems"});
        await problems.waitFor({timeout: PROBLEM_LIMIT_MS});
        await expectNoSidewaysOverflow(page, `${toolName} problems at ${width} px`);
        return {problems, page, context};
      } catch (error) {
        await context.close();
        throw error;
      }
    };

    test("a hash table step naming a key the table does not hold yet is listed with d2v's reason", async () => {
      const content = {...contractOf("hash_table").example.data, entries: [["cat", 3]]};   // animation 2 looks up "dog", which the table lacks
      const exampleEvents = contractOf("hash_table").example.events;      // its put and its look-up of "dog", with their fields
      const lookup = ["put", "get"].map((action) => {
        const {animation, ...event} = exampleEvents.find((each) => each.action === action);
        return {words: "", mood: "calm", events: [event]};
      });
      const {problems, context} = await problemsAfter("hash_table", content, lookup);
      try {
        // the page's error stands as its first words in a sentence and, under More, whole: two places hold d2v's reason
        await problems.getByText(/get dog, which is not in the table/).first().waitFor({timeout: PROBLEM_LIMIT_MS});
      } finally {
        await context.close();
      }
    });

    test("a 3D sit given a to is listed with d2v's reason", async () => {
      const example = contractOf("scene_3d").example.data;
      const content = {...example, moves: [...example.moves, {who: "lena", animation: 1, do: "sit", to: [1, 1]}]};
      const {problems, context} = await problemsAfter("scene_3d", content);
      try {
        await problems.getByText(/`sit` of lena has a `to`/).waitFor({timeout: PROBLEM_LIMIT_MS});
      } finally {
        await context.close();
      }
    });

    test("moving pictures placed outside a Short frame are listed with d2v's reason", async () => {
      const {problems, context} = await problemsAfter("motion", contractOf("motion").example.data);   // a new motion scene of a Short project is scaled to the frame (round 10), so the wide example is typed in
      try {
        await problems.getByText(/`guest` starts at 1450,700/).waitFor({timeout: PROBLEM_LIMIT_MS});
      } finally {
        await context.close();
      }
    });
  });
}
