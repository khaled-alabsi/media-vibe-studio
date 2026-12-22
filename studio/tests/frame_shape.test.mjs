// Features: a tool drawn for one frame, tall or wide, can be chosen only in a project of that frame; its card says so in the other one and
// shows its example in its own frame; an agent that asks for it there is told the same.
// Run: node --test studio/tests/frame_shape.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {findExampleFrame, isMadeForFrame, sayFrameNote} from "../web/src/frame_shape.js";
import {buildTools} from "../web/src/webmcp_tools.js";

const TALL_FRAME = [1080, 1920];
const WIDE_FRAME = [1920, 1080];
const BOTH = {name: "pie", madeFor: ""};
const TALL_TOOL = {name: "set_take", madeFor: "tall"};
const WIDE_TOOL = {name: "retro_dialogue", madeFor: "wide"};

test("a tool for one frame is offered in that frame only, one for both in each", () => {
  assert.deepEqual([BOTH, TALL_TOOL, WIDE_TOOL].map((entry) => [isMadeForFrame(entry, TALL_FRAME), isMadeForFrame(entry, WIDE_FRAME)]),
                   [[true, true], [true, false], [false, true]]);
});

test("the card of a tool for the other frame says which video it is for, and shows its example in its own frame", () => {
  assert.equal(sayFrameNote(TALL_TOOL, WIDE_FRAME), "Only for a tall video. This video is wide.");
  assert.equal(sayFrameNote(WIDE_TOOL, TALL_FRAME), "Only for a wide video. This video is tall.");
  assert.equal(sayFrameNote(BOTH, TALL_FRAME), "");
  assert.deepEqual(findExampleFrame(TALL_TOOL, WIDE_FRAME), TALL_FRAME);
  assert.deepEqual(findExampleFrame(BOTH, WIDE_FRAME), WIDE_FRAME);
});

test("an agent that adds a scene with a tool for the other frame is told which video it is for", async () => {
  const project = {folder: "p", kind: "long", resolution: WIDE_FRAME, scenes: [{id: "scene-1", template: "pie", title: "A", data: {}, animations: []}]};
  const host = {getApp: () => ({me: {user: "a"}, catalogue: {templates: [BOTH, TALL_TOOL]}}),
                getEditor: () => ({project, selectedIndex: 0, animationIndex: 0, change: () => assert.fail("the project is not changed")})};
  const tool = buildTools({host, api: {}, guideText: ""}).find((one) => one.name === "add_scene");
  const answer = JSON.stringify(await Promise.resolve().then(() => tool.execute({tool: "set_take"})).catch((error) => error.message));
  assert.match(answer, /Only for a tall video\. This video is wide\./);
});
