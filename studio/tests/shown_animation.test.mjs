// Which animation the picture goes to when a box of the form gets the cursor or a thing is added.
// Run: node --test studio/tests/shown_animation.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {findFieldMoment, findMarksOfPath, findNewAnimation, findShowingAnimation, isPickHidden} from "../web/src/shown_animation.js";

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

test("the picture goes to the animation a new thing came with (defect)", () => {
  // Defect: Add in a record crate gave the new record an animation of its own, and the picture stayed at the first one, where it is not seen.
  // Fix: the place of the new animation is read from the change itself, so a page that marks nothing is followed too.
  const say = (id) => ({words: "", events: [{action: "say", targets: [id]}]});
  const scene = {template: "kinetic_text", data: {n: 1}, animations: [say("a"), say("b")]};
  assert.equal(findNewAnimation(scene, {...scene, data: {n: 2}, animations: [say("a"), say("new"), say("b")]}), 1);
  assert.equal(findNewAnimation(scene, {...scene, data: {n: 2}, animations: [say("a"), say("b"), say("new")]}), 2);
  assert.equal(findNewAnimation(scene, {...scene, data: {n: 2}}), -1, "a typed text moves nothing");
  assert.equal(findNewAnimation(scene, {...scene, animations: [...scene.animations, say("c")]}), -1, "an animation added by itself has its own place");
});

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

test("a picked phrase that another animation does not show is picked no longer (defect)", () => {
  // Defect: the bar stayed on a phrase after another animation was chosen, over another phrase, and its trash removed the hidden one.
  // Fix: once an animation is chosen that does not show the picked thing, the bar goes.
  const page = makePage({"phrases.0": [0], "phrases.1": [1]});
  page.second = 1;
  assert.equal(isPickHidden(page.markList, "phrases.1", page.isShown), true);
  assert.equal(isPickHidden(page.markList, "phrases.0", page.isShown), false);
  assert.equal(isPickHidden(page.markList, "unmarked.0", page.isShown), false, "a thing the page does not mark stays picked");
});

test("a period that only passes by is shown at the second it passes (defect)", () => {
  // Defect: a race's middle period ran by inside one animation, so the picture never showed the numbers typed for it.
  // Fix: the page names the second each period is there, and the picture stands at it while that period's box is edited.
  const momentList = [{field: "periods.0", animation: 1, time: 2}, {field: "periods.1", animation: 2, time: 3.5},
                      {field: "periods.10", animation: 2, time: 4}, {field: "periods.0", animation: 3, time: 9}];
  assert.deepEqual(findFieldMoment(momentList, "periods.1.values.a", 0), {place: 1, time: 3.5});
  assert.deepEqual(findFieldMoment(momentList, "periods.10.label", 0), {place: 1, time: 4}, "period 10 is not period 1");
  assert.deepEqual(findFieldMoment(momentList, "periods.0.label", 2), {place: 2, time: 9}, "the animation on the screen comes first");
  assert.deepEqual(findFieldMoment(momentList, "periods.0.label", 1), {place: 2, time: 9}, "then the first one after it");
  assert.deepEqual(findFieldMoment(momentList.slice(0, 1), "periods.0.label", 1), {place: 0, time: 2}, "then the first one before it");
  assert.equal(findFieldMoment(momentList, "items.0.name", 0), null);
  assert.equal(findFieldMoment(momentList, "periods", 0), null, "the whole list is at no one second");
});

test("a box belongs to its own text's mark, else to the nearest thing around it", () => {
  const list = [mark("items.1", "items.1.label"), mark("items.1.points.0", "items.1.points.0"), mark("items.10", "items.10.label")];
  assert.deepEqual(findMarksOfPath(list, "items.1.label"), [list[0]]);
  assert.deepEqual(findMarksOfPath(list, "items.1.points.0"), [list[1]]);
  assert.deepEqual(findMarksOfPath(list, "items.1.colour"), [list[0]]);
  assert.deepEqual(findMarksOfPath(list, "items.10.colour"), [list[2]]);
  assert.deepEqual(findMarksOfPath(list, "title"), []);
});
