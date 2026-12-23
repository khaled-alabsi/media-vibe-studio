// Features: the form's rules of round 10 (memory, mind map, motion, physics): a new scene of a Short project stands inside its frame, the numbers
// of a place stay inside the picture, the animations an example names are animations the scene has, an id and its renames inside a list inside a list,
// the ids a new nested item takes, the choice of an object for a move, a pointer that may be cut, and the live view's sentence for a picture
// outside the frame.
// Run: node --test studio/tests/round10_tool_rules.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import * as rules from "../web/src/schema_rules.js";
import * as problem from "../web/src/form_problem.js";
import {findMissingTargets} from "../web/src/target_check.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates");

// Give me a tool as the studio's catalogue gives it, read from the tool's own contract file.
function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

const memory = readEntry("memory");
const mindMap = readEntry("mind_map");
const motion = readEntry("motion");
const physics = readEntry("physics");
const SHORT = [1080, 1920];

test("a new motion scene in a Short project stands inside the frame, and a Long one is as the example defect", () => {
  // Defect: a new motion scene in a Short project copied the example written for the wide frame, so a thing stood at x 1500 in a frame 1080 wide
  // and the live view said the picture was outside the frame. Fix: the places of the example (`frame_range`) are scaled to the project's frame.
  const outsideOf = (data, frame) => {
    const sizeById = Object.fromEntries(data.objects.map((item) => [item.id, [item.width, item.height]]));
    const placeList = [...data.objects.map((item) => [item.id, item.x, item.y]),
                       ...data.moves.filter((move) => move.to).flatMap((move) => [move.object].flat().map((id) => [id, ...move.to]))];
    return placeList.filter(([id, x, y]) => x - sizeById[id][0] / 2 < 0 || x + sizeById[id][0] / 2 > frame[0] || y - sizeById[id][1] / 2 < 0 || y + sizeById[id][1] / 2 > frame[1]).map(([id]) => id);
  };
  assert.deepEqual(outsideOf(model.buildSceneFromTemplate(motion, "s1", "Move", SHORT).data, SHORT), [], "Short");
  assert.deepEqual(model.buildSceneFromTemplate(motion, "s1", "Move", [1920, 1080]).data, motion.example.data, "Long");
  assert.deepEqual(model.buildSceneFromTemplate(motion, "s1", "Move").data, motion.example.data, "no frame given");
  const changed = model.changeSceneTemplate(model.buildSceneFromTemplate(readEntry("kinetic_text"), "s1", "Words", SHORT), motion, SHORT);
  assert.deepEqual(outsideOf(changed.data, SHORT), [], "a scene changed to the tool");
});

test("a place number keeps inside the picture: scaling reaches a pair's places and a list's items, and a number with no `frame_range` stays defect", () => {
  // Defect: the boxes for a place said "40 to 1880" in a frame 1080 wide, so a typed x of 1500 was accepted.
  // Fix: `frame_range` gives the least and greatest from the project's frame; a size is never scaled.
  const objectSchema = motion.dataSchema.properties.objects.items;
  assert.deepEqual(rules.readFrameRange(objectSchema.properties.x, SHORT, {width: 260}), {minimum: 130, maximum: 950});
  assert.deepEqual(rules.readFrameRange(objectSchema.properties.y, SHORT, {height: 300}), {minimum: 150, maximum: 1770});
  assert.equal(rules.readFrameRange(objectSchema.properties.x, undefined, {width: 260}), undefined, "no frame");
  assert.equal(rules.readFrameRange(objectSchema.properties.width, SHORT, {}), undefined, "a size has no frame range");
  assert.equal(rules.readFrameRange(objectSchema.properties.x, SHORT, {}).minimum, 0, "a missing size is half of none");
  const limited = rules.resolveNumberLimits(objectSchema.properties.x, {}, undefined, SHORT, {width: 260});
  assert.deepEqual([limited.minimum, limited.maximum], [130, 950]);
  const toSchema = motion.dataSchema.properties.moves.items.properties.to;
  const limitedTo = rules.resolveNumberLimits(toSchema.prefixItems[0], {}, undefined, SHORT, undefined);
  assert.deepEqual([limitedTo.minimum, limitedTo.maximum], [40, 1040], "a pair's place");
  assert.deepEqual(rules.scaleToFrame(toSchema, [960, 540], SHORT), [540, 960], "a pair is scaled place by place");
  assert.equal(rules.scaleToFrame(objectSchema.properties.width, 260, SHORT), 260, "a size stays");
  assert.deepEqual(rules.scaleToFrame(objectSchema, {id: "a", x: 960, y: 540, width: 260}, SHORT), {id: "a", x: 540, y: 960, width: 260});
  assert.deepEqual(rules.scaleToFrame(objectSchema, {id: "a", x: 960}, [1920, 1080]), {id: "a", x: 960}, "the wide frame is as it was");
});

test("an object's size may be as big as a tall frame, and keeps its wide limits in a wide frame defect", () => {
  // Defect: the height box of a motion object turned red above 900 in a Short project, though a photo of a person should fill most of 1920.
  // Fix: `tall_frame_maximum` makes the greatest the frame's own width or height in a tall frame.
  const objectSchema = motion.dataSchema.properties.objects.items;
  const tallHeight = rules.resolveNumberLimits(objectSchema.properties.height, {}, undefined, SHORT, {});
  const tallWidth = rules.resolveNumberLimits(objectSchema.properties.width, {}, undefined, SHORT, {});
  assert.deepEqual([tallWidth.maximum, tallHeight.maximum], [1080, 1920], "a tall frame");
  assert.equal(rules.isNumberOutside(tallHeight, 1343), false, "a person 1343 high");
  assert.equal(rules.isNumberOutside(tallHeight, 1921), true, "one over the frame");
  const wideHeight = rules.resolveNumberLimits(objectSchema.properties.height, {}, undefined, [1920, 1080], {});
  const wideWidth = rules.resolveNumberLimits(objectSchema.properties.width, {}, undefined, [1920, 1080], {});
  assert.deepEqual([wideWidth.maximum, wideHeight.maximum], [1600, 900], "a wide frame");
  assert.equal(rules.resolveNumberLimits(objectSchema.properties.height, {}, undefined, undefined, {}), objectSchema.properties.height, "no frame");
  assert.equal(rules.resolveNumberLimits(objectSchema.properties.height, {}, undefined, [1280, 720], {}).maximum, 720, "a wide frame smaller than the limit");
});

test("the example names only animations its scene has: an animation of a move counts, and the box takes the scene's animations only defect", () => {
  // Defect: the motion example had 3 animations of moves but 2 of actions, so a new scene had 2 animations and the third animation's move never showed;
  // an animation box accepted 9. Fix: the animations of the data's `animation_number` boxes count when a scene is made, and the box stops at the last animation.
  const animationList = rules.collectAnimationNumbers(motion.dataSchema, motion.example.data);
  assert.ok(animationList.length > 0 && Math.max(...animationList) <= 3, `animations named: ${animationList}`);
  const scene = model.buildSceneFromTemplate(motion, "s1", "Move");
  assert.ok(scene.animations.length >= Math.max(...animationList), "the scene has every animation the data names");
  const animationBox = motion.dataSchema.properties.moves.items.properties.animation;
  assert.equal(rules.resolveNumberLimits(animationBox, {}, scene.animations.length).maximum, scene.animations.length);
  assert.deepEqual(rules.collectAnimationNumbers({type: "object", properties: {animation: {type: "integer"}}}, {animation: 4}), [], "a plain number is no animation");
  assert.deepEqual(rules.collectAnimationNumbers(undefined, {animation: 4}), [], "no schema");
});

test("a rename of an idea of a mind map or a variable of a memory scene is followed into the actions, at any depth defect", () => {
  // Defect: renaming the idea `tags` left the action naming `tags`, so the scene stopped; only a list's own `id` was followed.
  // Fix: an id inside a list inside a list, or below a part, is followed the way a top list's is.
  const scene = model.buildSceneFromTemplate(mindMap, "s1", "Mind map");
  const children = scene.data.centre.children;
  const renamed = {...scene.data, centre: {...scene.data.centre, children: [{...children[0], children: [{...children[0].children[0], id: "markup"}]}, ...children.slice(1)]}};
  const next = model.changeSceneContent(mindMap, scene, renamed);
  const targetList = next.animations.flatMap((animation) => animation.events.flatMap((event) => event.targets));
  assert.ok(targetList.includes("markup") && !targetList.includes("tags"), `targets: ${targetList}`);
  const memoryScene = model.buildSceneFromTemplate(memory, "s2", "Memory");
  const frame = memoryScene.data.frames[0];
  const renamedMemory = {...memoryScene.data, frames: [{...frame, slots: [{...frame.slots[0], id: "total"}, ...frame.slots.slice(1)]}, ...memoryScene.data.frames.slice(1)]};
  const moved = model.changeSceneContent(memory, memoryScene, renamedMemory);
  assert.ok(!JSON.stringify(moved.animations).includes('"count"') || !JSON.stringify(memoryScene.animations).includes('"count"'), "a name the actions did not use stays out");
  const pointScene = {...memoryScene, animations: [{events: [{action: "point", targets: ["user", "u1"]}]}]};
  const pointed = model.changeSceneContent(memory, pointScene, {...memoryScene.data, objects: [{id: "box1", text: "User(\"Ana\")"}], frames: memoryScene.data.frames.map((item) => ({...item, slots: item.slots.map((slot) => (slot.points_to === "u1" ? {...slot, points_to: "box1"} : slot))}))});
  assert.deepEqual(pointed.animations[0].events[0].targets, ["user", "box1"], "an object renamed is followed in a pointer's place");
});

test("a list inside a list gives its new item the word of its list, and an id the whole content has never repeats defect", () => {
  // Defect: "+ Add" on the slots of a frame or on the pendulums gave an item with no id, and the scene stopped.
  // Fix: the id word of a nested list comes from the contract's id kinds, or from the list's own name; the id is free in the whole content.
  assert.equal(model.sayIdWordOfKey("pendulums"), "pendulum");
  assert.equal(model.sayIdWordOfKey("children"), "child");
  assert.equal(model.sayIdWordOfKey("entries"), "entry");
  assert.equal(model.sayIdWordOfKey("glass"), "glass", "a word ending in ss stays");
  assert.deepEqual(model.listIdWordByList(memory), {frames: "frame", slots: "slot", objects: "object"});
  assert.equal(model.listIdWordByList(mindMap).children, "node", "every list below the centre is named by its kind");
  const taken = new Set();
  model.collectIdFields(memory.example.data, taken);
  assert.deepEqual([...taken].sort(), ["count", "greet", "main", "u1", "user", "who"]);
  assert.equal(model.makeFreeId([...taken], "slot"), "slot");
  assert.equal(model.makeFreeId(["slot", "slot2"], "slot"), "slot3");
});

test("a button of a mind map or a memory action is named by the idea's or the variable's text, not its id defect", () => {
  // Defect: the target buttons showed `html`, `css`, `u1`: the ids, not the words the writer sees in the picture.
  // Fix: `shown_text` names the field of each list that holds the item's words, at any depth.
  const mindChoice = model.collectTargetChoices(mindMap, mindMap.example.data);
  assert.deepEqual(mindChoice.filter((choice) => ["web", "tags"].includes(choice.id)).map((choice) => choice.label), ["A web page", "tags"]);
  const memoryChoice = model.collectTargetChoices(memory, memory.example.data);
  assert.equal(memoryChoice.find((choice) => choice.id === "count").label, "count");
  assert.equal(memoryChoice.find((choice) => choice.id === "u1").label, "User(\"Ana\")");
  assert.equal(memoryChoice.find((choice) => choice.id === "count").idKind, "slot");
});

test("push and free of a memory scene take one id of their own kind, and a pointer may be cut defect", () => {
  // Defect: push, free and point offered every id as a button beside a typed box, so a click order broke the scene, and a pointer could not be cut.
  // Fix: one id of the action's kind; the pointer's second place is a choice of objects with "No object" for a cut arrow.
  const slotList = model.listTargetSlots(memory, "point");
  assert.deepEqual(slotList.map((slot) => [slot.title, model.readSlotKind(slot)]), [["Variable", "ids"], ["Points to", "ids"]]);
  const choiceList = model.collectTargetChoices(memory, memory.example.data);
  assert.equal(model.isSlotValueHeld(slotList[1], null, choiceList), true, "null cuts the arrow");
  assert.equal(model.isSlotValueHeld(slotList[0], null, choiceList), false, "a variable is needed");
  assert.equal(model.isSlotValueHeld(slotList[1], "main", choiceList), false, "a frame is no object");
  assert.deepEqual(model.changeSlotTarget(slotList, choiceList, ["user", "u1"], 1, ""), ["user", null], "choosing 'No object' saves null");
  assert.deepEqual(model.arrangeTargetsInSlots(slotList, choiceList, ["user", null], {previousSlotList: slotList}), ["user", null], "a cut arrow stays cut");
  const scene = (action, targets) => ({data: memory.example.data, animations: [{events: [{action, targets}]}]});
  assert.deepEqual(findMissingTargets(memory, scene("push", ["greet"])), []);
  assert.deepEqual(findMissingTargets(memory, scene("push", ["u1"])).map((missing) => missing.id), ["u1"], "an object is no frame");
  assert.deepEqual(findMissingTargets(memory, scene("free", ["u1"])), []);
  assert.deepEqual(findMissingTargets(memory, scene("free", ["main"])).map((missing) => missing.id), ["main"], "a frame is no object");
  assert.deepEqual(findMissingTargets(memory, scene("point", ["user", null])), [], "a cut arrow is held");
});

test("a new physics body, ramp or pendulum starts in a free place, and a push with only a body gets no NaN defect", () => {
  // Defect: a new body sat on the last one, a ramp and a pendulum at 0,0, and a push with only a body drew NaN.
  // Fix: `distinct` with a step finds a free place; a pendulum's pivot starts as its place's default; a push's speeds start at 0.
  const bodyList = physics.dataSchema.properties.bodies;
  assert.deepEqual(bodyList.distinct.keys, ["x", "y"]);
  const placed = rules.findFreePlace(physics.example.data.bodies, bodyList.items, bodyList.distinct);
  assert.ok(!physics.example.data.bodies.some((body) => body.x === placed.x && body.y === placed.y), "not on another body");
  const pivot = physics.dataSchema.properties.pendulums.items.properties.pivot;
  assert.deepEqual(pivot.prefixItems.map((place) => place.default), [960, 140]);
  const html = readFileSync(path.join(TEMPLATES_DIR, "physics.html"), "utf8");
  assert.ok(html.includes("x: vx ?? 0, y: vy ?? 0"), "the page defaults a missing speed to 0");
  const slotList = model.listTargetSlots(physics, "push");
  assert.deepEqual(slotList.map((slot) => model.readSlotKind(slot)), ["ids", "number", "number"]);
  assert.deepEqual(slotList.slice(1).map((slot) => slot.default), [0, 0]);
});

test("a move's picture, object and kind each have their own control: a choice of objects, a start kind, boxes only for the kinds that use them defect", () => {
  // Defect: a move's object was typed from memory, a new move started "(none)" with 17 boxes, "to" was named "1" and "2", and the picture was typed with a code prefix.
  // Fix: `choose_from`, a `default` kind, `shown_for` per kind, titled places and `prefix_choices`.
  const moveSchema = motion.dataSchema.properties.moves.items;
  assert.equal(moveSchema.properties.object.choose_from ?? moveSchema.properties.object.items?.choose_from, "objects[].id");
  assert.equal(moveSchema.properties.kind.default, "move");
  assert.deepEqual(moveSchema.properties.to.prefixItems.map((place) => place.title), ["Place from the left", "Place from the top"]);
  const shownKeyList = (kind) => Object.entries(moveSchema.properties).filter(([, child]) => rules.isShownForRecord(child, moveSchema, {kind})).map(([key]) => key);
  assert.ok(shownKeyList("move").includes("to") && !shownKeyList("say").includes("to"));
  assert.ok(shownKeyList("say").includes("text") && !shownKeyList("spin").includes("text"));
  assert.ok(shownKeyList("move").length < Object.keys(moveSchema.properties).length, "not every box for a move");
  assert.deepEqual(rules.isShownForRecord(moveSchema.properties.to, moveSchema, {}), true, "a move with no kind is a move");
  assert.deepEqual(moveSchema.properties.src.prefix_choices.map((kind) => kind.value), ["object:", "photo:", "make:", "resource:"]);
  assert.deepEqual(motion.dataSchema.properties.sceneries.items.properties.src.prefix_choices.map((kind) => kind.value), ["scenery:", "resource:"]);
});

test("the live view says a picture outside the frame without the tool's name and the code marks defect", () => {
  // Defect: the live view showed "motion: `backpack` starts at 1400,900, 260 by 260: part of its picture is outside the frame" with code marks.
  // Fix: the sentence starts at the object's name, with no backticks; another finding stays as the checker wrote it.
  const finding = {code: "OBJECT_OUTSIDE_FRAME", detail: "motion: `backpack` starts at 1400,900, 260 by 260: part of its picture is outside the frame"};
  assert.equal(problem.sayCheckerSentence(motion, finding), "backpack starts at 1400,900, 260 by 260: part of its picture is outside the frame");
  const other = {code: "SPEC_SCHEMA", detail: "motion: the data: `x` is wrong"};
  assert.equal(problem.sayCheckerSentence(motion, other), other.detail);
});
