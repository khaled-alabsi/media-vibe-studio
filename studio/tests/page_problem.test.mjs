// Features: what a tool's page could not draw is said in whole sentences a person can act on, with the names the person gave; the page's
// own text is kept for More. Run: node --test studio/tests/page_problem.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {sayPageProblem} from "../web/src/page_problem.js";

const START = "This scene cannot be drawn";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name: contract.template, dataSchema: contract.data_schema, ids: contract.ids, actions: contract.actions, example: contract.example};
}

test("a page's sentence is kept whole to its end, which says what to do defect", () => {
  // Defect: the sentence was cut at 80 letters ("...the chin stands at row 384..."), before what was wrong and what to do.
  // Fix: it is never cut.
  const long = "/api/projects/tools/media/picture-1eeac3dd06e424c7.jpg is 800 x 1000, too small to fill the 1920 x 1080 frame and stay sharp: it would be "
    + "enlarged 2.40 times, at most 2. Choose a photo of at least 960 x 540, or show it in a frame of a film_reel.";
  assert.equal(sayPageProblem(long).detail, `${START}: Your picture is 800 x 1000, too small to fill the 1920 x 1080 frame and stay sharp: it would be `
    + "enlarged 2.40 times, at most 2. Choose a photo of at least 960 x 540, or show it in a frame of a film_reel.");
  assert.equal(sayPageProblem(long).raw, long, "the page's own text is kept");
  assert.equal(sayPageProblem("one\ntwo `three`").detail, `${START}: One.`, "the first line, as a sentence");
  assert.equal(sayPageProblem("a `b` c").raw, "a b c");
  assert.equal(sayPageProblem("").detail, START);
  assert.equal(sayPageProblem(undefined).raw, "");
});

test("a picture is named as the person knows it, never by a folder path defect", () => {
  // Defect: a message opened with "/media-vibe-studio/assets/samples/example-photo.jpg". Fix: "the example picture", "your picture".
  assert.equal(sayPageProblem("/media-vibe-studio/assets/samples/example-photo.jpg: the face stands too low.").detail, `${START}: The example picture: the face stands too low.`);
  assert.equal(sayPageProblem("the photo /api/projects/a/media/harbour.jpg did not load").detail, `${START}: The photo harbour.jpg did not load.`);
  assert.equal(sayPageProblem("The source image cannot be decoded.").detail,
               `${START}. A picture of it cannot be read. Choose the picture again, as a .jpg or .png file.`);
});

test("a thing is said by the name the person gave it, not by its inner id defect", () => {
  // Defect: "the photo of later is too small" named the event by an id the person never sees. Fix: the name its list shows.
  const entry = readEntry("gantt");
  const data = structuredClone(entry.example.data);
  data.tasks[0] = {...data.tasks[0], id: "t1", name: "Paint the hall"};
  assert.equal(sayPageProblem("gantt: event names t1, which is late", entry, data).detail, `${START}: An action names “Paint the hall”, which is late.`);
  assert.equal(sayPageProblem("t1 stands alone", entry, data).detail, `${START}: T1 stands alone.`, "an id with no naming word before it is left");
});

test("an error of the program itself is one plain sentence, and an action that names nothing says so defect", () => {
  // Defect: the picture showed "org.eclipse.elk.graph.json.JsonImportException: Referenced shape..." and "event names undefined, which is
  // neither a node nor an edge". Fix: a sentence that says what to do; the error stays under More.
  const thrown = "org.eclipse.elk.graph.json.JsonImportException: Referenced shape does not exist: nobody";
  assert.deepEqual(sayPageProblem(thrown), {raw: thrown, detail: `${START}. Its tool stopped on something in the content. Undo the last change, or look at the box you changed last.`});
  assert.match(sayPageProblem("Cannot read properties of undefined (reading 'length')").detail, /Its tool stopped/);
  assert.equal(sayPageProblem("event names undefined, which is neither a node nor an edge").detail,
               `${START}. An action names nothing yet. Choose what it is about in the Tool part, under Actions on each animation.`);
});
