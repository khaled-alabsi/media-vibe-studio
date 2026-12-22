// Which animation the picture goes to when a box of the form gets the cursor or a thing is added.
// Run: node --test studio/tests/shown_animation.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {findMarksOfPath, findShowingAnimation} from "../web/src/shown_animation.js";

const mark = (field, textField = "") => ({getAttribute: (name) => (name === "data-field" ? field : textField)});

// a page whose marked things are each shown in the animations named for them; an animation ends at its place plus 1
function makePage(shownInByField) {
  const markList = Object.keys(shownInByField).map((field) => mark(field, `${field}.label`));
  const page = {second: 0, seekList: []};
  page.markList = markList;
  page.seek = (second) => { page.second = second; page.seekList.push(second); };
  page.isShown = (element) => shownInByField[element.getAttribute("data-field")].includes(page.second - 1);
  return page;
}

const ask = (page, path, animationIndex) => {
  page.second = animationIndex + 1;
  return findShowingAnimation({markList: findMarksOfPath(page.markList, path), secondList: [1, 2, 3], animationIndex,
                               seek: page.seek, isShown: page.isShown});
};

test("the picture stays at its animation when the edited thing is shown there (defect)", async () => {
  // Defect: the cursor in any box moved the picture to the last animation, so what was typed next landed in another thing.
  // Fix: the picture moves only when the edited thing is not on it.
  const page = makePage({"items.0": [0, 1], "items.1": [2]});
  assert.equal(await ask(page, "items.0.label", 0), 0);
  assert.deepEqual(page.seekList, [], "nothing is looked for in another animation");
});

test("the picture goes to the first animation that shows the thing, and is put back while it looks", async () => {
  const page = makePage({"items.0": [0], "items.1": [1, 2]});
  assert.equal(await ask(page, "items.1.label", 0), 1);
  assert.equal(page.second, 1, "the page stands at the animation on the screen again");
});

test("a thing shown only earlier is found, and one never shown leaves the picture where it is", async () => {
  assert.equal(await ask(makePage({"items.0": [0]}), "items.0.note", 2), 0);
  assert.equal(await ask(makePage({"items.0": []}), "items.0.note", 1), 1);
});

test("a box belongs to its own text's mark, else to the nearest thing around it", () => {
  const list = [mark("items.1", "items.1.label"), mark("items.1.points.0", "items.1.points.0"), mark("items.10", "items.10.label")];
  assert.deepEqual(findMarksOfPath(list, "items.1.label"), [list[0]]);
  assert.deepEqual(findMarksOfPath(list, "items.1.points.0"), [list[1]]);
  assert.deepEqual(findMarksOfPath(list, "items.1.colour"), [list[0]]);
  assert.deepEqual(findMarksOfPath(list, "items.10.colour"), [list[2]]);
  assert.deepEqual(findMarksOfPath(list, "title"), []);
});
