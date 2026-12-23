// What the picked thing does in the animation on the screen is chosen at the thing, in the bar over the picture.
// Run: node --test studio/tests/thing_actions.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync, readdirSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {placeBar} from "../web/src/bar_place.js";
import {addBeside, findListLimits} from "../web/src/field_pick.js";
import {isOnlyActionTaken} from "../web/src/project_model.js";
import {findExchangedName, isThereFromStart, listThingActions, sayMoment, sayToggled, toggleThingAction} from "../web/src/thing_actions.js";
import {followRules} from "../web/src/tool_rules.js";
import {findMissingTargets} from "../web/src/target_check.js";

const TEMPLATE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATE_DIR, `${name}.contract.json`), "utf8"));
  return {name, dataSchema: contract.data_schema, ids: contract.ids, actions: contract.actions, example: contract.example};
}

const TOOL_LIST = readdirSync(TEMPLATE_DIR).filter((name) => name.endsWith(".contract.json")).map((name) => name.replace(".contract.json", ""));

// A scene of a tool with its example's content and the events given for each animation.
const makeScene = (entry, eventLists) => ({template: entry.name, data: structuredClone(entry.example.data), animations: eventLists.map((events) => ({words: "", events}))});
const wordsOf = (entry, scene, place, field) => listThingActions(entry, scene, place, field).map(({label, isOn}) => `${label}${isOn ? " (on)" : ""}`);

test("a picked box can be shown and lit in the animation on the screen, and a second press takes it back", () => {
  const entry = readEntry("flowchart");
  const [first, second] = entry.example.data.nodes;
  const scene = makeScene(entry, [[{action: "show", targets: [first.id]}], []]);
  assert.deepEqual(wordsOf(entry, scene, 0, "nodes.0"), ["Show it (on)", "Make it stand out"]);
  assert.deepEqual(wordsOf(entry, scene, 1, "nodes.1"), ["Show it", "Make it stand out"]);
  const shown = toggleThingAction(entry, scene, 0, "nodes.1", "show");
  assert.deepEqual(shown.animations[0].events, [{action: "show", targets: [first.id, second.id]}], "it joins the action that is there");
  const lit = toggleThingAction(entry, shown, 1, "nodes.1", "highlight");
  assert.deepEqual(lit.animations[1].events, [{action: "highlight", targets: [second.id]}], "an animation without the action gets one");
  assert.deepEqual(toggleThingAction(entry, lit, 1, "nodes.1", "highlight").animations[1].events, [], "an action left with nothing goes");
  assert.deepEqual(scene.animations[1].events, [], "the old scene stays as it was");
});

test("the thing a moved one changes places with is named defect", () => {
  // Defect: a phrase moved to another animation brought the phrase that stood there back in exchange, and nothing said so. Fix: the note and the menu name it.
  const entry = readEntry("kinetic_text");
  const scene = makeScene(entry, [[{action: "say", targets: ["a"]}], [{action: "say", targets: ["b"]}], []]);
  scene.data = {phrases: [{id: "a", text: "We bake at night"}, {id: "b", text: "Bread is **ready** at six"}]};
  assert.equal(findExchangedName(entry, scene, "say", 1), "Bread is ready at six");
  assert.equal(findExchangedName(entry, scene, "say", 2), "", "nothing stands in an empty animation");
  // Defect: a stop of the agenda, which an action names by its number, was called "2". Fix: it is called by the name on the picture.
  const agenda = readEntry("agenda");
  const route = makeScene(agenda, [[{action: "show"}, {action: "light", targets: [1]}], [{action: "light", targets: [2]}]]);
  assert.equal(findExchangedName(agenda, route, "light", 1), agenda.example.data.stops[1].label);
  const flow = readEntry("flowchart");
  const [first, second] = flow.example.data.nodes;
  const chart = makeScene(flow, [[{action: "show", targets: [first.id]}], [{action: "show", targets: [second.id]}]]);
  assert.equal(findExchangedName(flow, chart, "show", 1), "", "an action that takes several gives none back");
});

test("a light taken over from another stop is said so defect", () => {
  // Defect: "Light a stop" pressed for one stop took the light from the stop that had it, and the note said only "added".
  // Fix: the note names the stop that lost it.
  const agenda = readEntry("agenda");
  const [first, second] = agenda.example.data.stops.map((stop) => stop.label);
  const route = makeScene(agenda, [[{action: "show"}, {action: "light", targets: [1]}], []]);
  assert.equal(sayToggled(agenda, route, 0, "stops.1", "light", second), `${second}: "Light a stop" in animation 1, in place of ${first}`);
  assert.equal(sayToggled(agenda, route, 1, "stops.1", "light", second), `${second}: "Light a stop" added to animation 2`);
  assert.equal(sayToggled(agenda, route, 0, "stops.0", "light", first), `${first}: "Light a stop" taken out of animation 1`);
});

test("an arrow is named by its two ends, and one thing taken out of an action for all leaves the others", () => {
  const entry = readEntry("flowchart");
  const {nodes, edges} = entry.example.data;
  const scene = makeScene(entry, [[{action: "show", targets: []}]]);
  assert.equal(wordsOf(entry, scene, 0, "edges.0").includes("Show it (on)"), true, "show with nothing chosen shows all");
  const arrow = `${edges[0].from}->${edges[0].to}`;
  const left = toggleThingAction(entry, scene, 0, "edges.0", "show").animations[0].events[0].targets;
  assert.equal(left.includes(arrow), false);
  assert.equal(left.length, nodes.length + edges.length - 1);
});

test("an action that takes one thing changes over to the picked one, and a stop is named by its number", () => {
  const versus = readEntry("versus");
  const [left, right] = versus.example.data.sides;
  const scene = makeScene(versus, [[{action: "highlight", targets: [left.id]}]]);
  assert.deepEqual(toggleThingAction(versus, scene, 0, "sides.1", "highlight").animations[0].events, [{action: "highlight", targets: [right.id]}]);
  const agenda = readEntry("agenda");
  const route = makeScene(agenda, [[]]);
  assert.deepEqual(toggleThingAction(agenda, route, 0, "stops.2", "light").animations[0].events, [{action: "light", targets: [3]}]);
});

test("a thing no action names has no choice, and neither has an action of typed values or of two different things", () => {
  const board = readEntry("board_mock");
  const labelList = wordsOf(board, makeScene(board, [[]]), 0, "columns.0");
  assert.equal(labelList.some((words) => /Drag/.test(words)), false, "a drag needs a card and a column");
  const idea = readEntry("breakdown");
  assert.deepEqual(wordsOf(idea, makeScene(idea, [[]]), 0, "whole"), ["Show it"], "a thing that stands alone is named by its own id");
  const stack = readEntry("hardware_stack");
  assert.deepEqual(wordsOf(stack, makeScene(stack, [[]]), 0, "parts.0"), ["Fill with a part"], "only a block is shown, ringed or given a note");
  assert.deepEqual(listThingActions(board, makeScene(board, [[]]), 0, "title"), []);
  assert.deepEqual(listThingActions(board, makeScene(board, [[]]), 0, "animations.0.events.0"), []);
});

test("a thing that stands on its shelf from the start has its turn in an animation, or none yet defect", () => {
  // Defect: a box no animation tips out read "In animation 1", and a can seen from the start "Here since animation 2".
  // Fix: the button says in which animation the thing has its turn, and that it has none.
  const shelf = readEntry("video_shelf");
  assert.equal(isThereFromStart(shelf, "boxes.1"), true);
  assert.equal(isThereFromStart(readEntry("flowchart"), "nodes.1"), false);
  const say = (here) => sayMoment({number: 2, comesIn: null, doesSomething: false, isThereFromStart: true, ...here});
  assert.equal(say({}), "No turn yet");
  assert.equal(say({comesIn: 1}), "Its turn: animation 1");
  assert.equal(say({comesIn: 2, doesSomething: true}), "In animation 2");
  const sayOther = (here) => say({isThereFromStart: false, ...here});
  assert.deepEqual([sayOther({}), sayOther({comesIn: 1}), sayOther({comesIn: 3})], ["In animation 2", "Here since animation 1", "Comes in animation 3"]);
});

test("a thing added beside one with a photo has a name of its own and no photo or year of its neighbour defect", () => {
  // Defect: Add beside a film can copied its photo and its year, and Add after the year was typed copied the name too.
  // Fix: the new thing is "New", its photo and its year are chosen next.
  for (const [tool, listKey, nameKey, photoKey] of [["film_cans", "cans", "role", "src"], ["video_shelf", "boxes", "title", "src"], ["lobby_wall", "frames", "role", "src"],
                                                    ["film_archive", "cans", "name", "photo"], ["record_crate", "records", "title", ""], ["gold_disc_wall", "records", "title", ""]]) {
    const {dataSchema, example} = readEntry(tool);
    for (const textKey of [nameKey, "year"]) {
      const made = addBeside(example.data, `${listKey}.0`, textKey, dataSchema);
      const item = made.data[listKey][1];
      assert.deepEqual([item[nameKey], item.year, made.textKey], ["New", undefined, nameKey], `${tool} after ${textKey}`);
      assert.ok(!item[photoKey], tool);
    }
  }
});

test("the numbers of a lobby wall follow the frames' places until a person types one defect", () => {
  // Defect: after a move the frames read 2, 3, 1, 4, and an added one had no number. Fix: frames numbered in order stay numbered in order.
  const wall = readEntry("lobby_wall");
  const scene = {template: "lobby_wall", data: wall.example.data, animations: [{events: []}]};
  const numbersAfter = (frames, before = scene) => followRules(wall, before, {...before, data: {...before.data, frames}}).data.frames.map((frame) => frame.number);
  const [first, second, third, fourth] = scene.data.frames;
  assert.deepEqual(numbersAfter([second, third, first, fourth]), [1, 2, 3, 4]);
  assert.deepEqual(numbersAfter([first, third, fourth]), [1, 2, 3]);
  const three = {...scene, data: {frames: [first, second, third]}};
  assert.deepEqual(numbersAfter([first, second, third, {id: "new", role: "New", src: ""}], three), [1, 2, 3, 4]);
  assert.deepEqual(numbersAfter([{...first, number: 7}, second, third, fourth]), [7, 2, 3, 4], "a typed number stays");
  const own = {...scene, data: {frames: [{...first, number: 7}, second, third]}};
  assert.deepEqual(numbersAfter([second, {...first, number: 7}, third], own), [2, 7, 3], "and moves with its frame");
});

test("a tool whose only action names nothing offers no second one defect", () => {
  // Defect: "+ Action" gave a memorial a second "remember", which does what the first did. Fix: the button goes once the action is there.
  const memorial = readEntry("memorial_fade");
  const {data} = memorial.example;
  assert.equal(isOnlyActionTaken(memorial, data, [{events: []}]), false);
  assert.equal(isOnlyActionTaken(memorial, data, [{events: [{action: "remember"}]}, {events: []}]), true);
  const wall = readEntry("gold_disc_wall");
  assert.equal(isOnlyActionTaken(wall, wall.example.data, [{events: [{action: "award", targets: ["a"]}]}]), false, "another record can be lit");
});

test("the bar stands under the title, and right under a picked thing that stands at the top defect", () => {
  // Defect: the bar jumped to the picture's foot for a thing at the top, far from it and often over another thing.
  // Fix: it stands right under the picked thing while there is room, and at the foot only for a thing that fills the picture.
  const frame = {titleBottom: 120, barHeight: 160, frameHeight: 1080};
  assert.deepEqual(placeBar({...frame, itemTop: 500, itemBottom: 700}), {top: 120});
  assert.deepEqual(placeBar({...frame, itemTop: 200, itemBottom: 400}), {top: 400});
  assert.deepEqual(placeBar({...frame, itemTop: 0, itemBottom: 1080}), {});
  assert.deepEqual(placeBar(frame), {top: 120}, "a thing the page does not draw now");
  // the bar of a photo that fills the frame lay on the years written at its foot
  assert.deepEqual(placeBar({...frame, itemTop: 0, itemBottom: 1080, drawnList: [{top: 900, bottom: 1000}]}), {top: 120}, "beside the words on the photo");
});

test("the bar stands beside the picture while the stage has room there defect", () => {
  // Defect: the bar lay over the lines under the picked thing, so they could not be clicked before "Done".
  // Fix: with room between the picture and the stage's edge the bar stands there.
  const frame = {titleBottom: 120, barHeight: 160, frameHeight: 1080, itemTop: 500, itemBottom: 700};
  assert.deepEqual(placeBar({...frame, roomBelow: 170}), {top: 1080});
  assert.deepEqual(placeBar({...frame, roomBelow: 100}), {top: 120});
});

test("the bar goes to a place where no other drawn thing stands defect", () => {
  // Defect: over a duel, whose two names stand at the top, the bar of a picked row covered both names.
  // Fix: of the places for the bar, the first that covers neither the picked thing nor another one is taken.
  const frame = {titleBottom: 0, barHeight: 160, frameHeight: 1080, itemTop: 250, itemBottom: 380};
  const names = {top: 40, bottom: 120};
  assert.deepEqual(placeBar({...frame, drawnList: [names]}), {top: 380});
  assert.deepEqual(placeBar({...frame, drawnList: [names, {top: 520, bottom: 640}]}), {}, "the next row stands under the picked one");
  assert.deepEqual(placeBar({...frame, drawnList: [{top: 520, bottom: 640}]}), {top: 0});
  assert.deepEqual(placeBar({...frame, drawnList: [names, {top: 420, bottom: 1060}]}), {top: 0}, "each place covers one thing: the first");
  const scores = {top: 400, bottom: 500};
  assert.deepEqual(placeBar({...frame, itemTop: 100, drawnList: [scores, scores, scores, {top: 900, bottom: 1000}]}), {}, "with no free place it covers the fewest things");
});

test("an action on a recording is offered only for a side that has one defect", () => {
  // Defect: a side drawn as a card offered "Play the recording" and "Stop the recording". Fix: `needs_box` names the box a thing must have filled.
  const versus = readEntry("versus");
  const scene = makeScene(versus, [[]]);
  const actionsOf = (place) => listThingActions(versus, scene, 0, `sides.${place}`).map(({action}) => action);
  assert.deepEqual(actionsOf(0), ["show", "highlight", "result"]);
  assert.deepEqual(actionsOf(1), ["show", "play", "pause", "highlight", "result"]);
});

test("two things that always stand together are swapped, never added to defect", () => {
  // Defect: the bar of a side offered "Add (list full)" and a trash can that no scene can ever use. Fix: such a list is told as a pair.
  const versus = readEntry("versus");
  assert.equal(findListLimits(versus.dataSchema, versus.example.data, "sides.0").isPair, true);
  const agenda = readEntry("agenda");
  assert.equal(findListLimits(agenda.dataSchema, agenda.example.data, "stops.0").isPair, false);
});

test("in every tool each offered choice can be switched on and off again and names things the content holds", () => {
  let offeredCount = 0;
  for (const name of TOOL_LIST.filter((each) => each !== "chalkboard")) {
    const entry = readEntry(name);
    const scene = makeScene(entry, [[]]);
    for (const [key, list] of Object.entries(scene.data)) {
      for (const place of Array.isArray(list) ? list.keys() : []) {
        for (const {action, label} of listThingActions(entry, scene, 0, `${key}.${place}`)) {
          offeredCount += 1;
          const on = toggleThingAction(entry, scene, 0, `${key}.${place}`, action);
          const where = `${name} ${key}.${place} ${label}`;
          assert.equal(on.animations[0].events.length, 1, where);
          assert.deepEqual(findMissingTargets(entry, on), [], where);
          if (entry.actions[action].on_picked?.adds) {      // a new node: chosen again it brings another one, and the bin of the node takes it away
            continue;
          }
          assert.equal(listThingActions(entry, on, 0, `${key}.${place}`).find((each) => each.action === action).isOn, true, where);
          assert.deepEqual(toggleThingAction(entry, on, 0, `${key}.${place}`, action).animations[0].events, [], where);
        }
      }
    }
  }
  assert.ok(offeredCount > 200, `only ${offeredCount} choices were offered`);
});
