// Features: every look of a family keeps what the scene says. Each tool's own example is taken for a person's content and goes over to every other
// look of its family; the new scene fits the look's boxes, its actions name only things it holds, and the names, numbers and pictures are there.
// Run: node --test studio/tests/look_switch.test.mjs
import {describe, test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {makeToolMemory, switchTool} from "../web/src/look_switch.js";
import {buildSceneFromTemplate} from "../web/src/project_model.js";
import {expandSchemaRefs} from "../web/src/schema_rules.js";
import {TOOL_FAMILIES} from "../web/src/tool_families.js";

const WIDE = [1920, 1080];

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: expandSchemaRefs(contract.data_schema), actions: contract.actions};
}

const buildScene = (name) => buildSceneFromTemplate({...readEntry(name), example: {...readEntry(name).example, starts_with: undefined}}, "scene-1", "Mine", WIDE);
const switchTo = (scene, name, memory = makeToolMemory(), isExample = false) => switchTool(
  {scene, entry: readEntry(name), resolution: WIDE, project: null, isExample, memory});
const sceneOf = (template, data, animations = [{words: "one", mood: "calm", events: []}]) => ({id: "scene-1", title: "Mine", template, data, animations, avatar: {shape: "none"}});

// the texts, numbers and pictures a content holds, wherever they stand
const listValues = (value) => (value !== null && typeof value === "object" ? Object.values(value).flatMap(listValues) : [value]);

// Give me each way the data breaks the look's own boxes: a list too short or long, a text too long, a box missing or unknown.
function listFaults(value, schema, path = "data") {
  if (schema === undefined) {
    return [`${path}: no such box`];
  }
  if (Array.isArray(value)) {
    const isBadLength = value.length < (schema.minItems ?? 0) || value.length > (schema.maxItems ?? Infinity);
    return [...(isBadLength ? [`${path}: ${value.length} items`] : []), ...(schema.items?.anyOf ? [] : value.flatMap((one, at) => listFaults(one, schema.items ?? {}, `${path}.${at}`)))];
  }
  if (value !== null && typeof value === "object") {
    if (!schema.properties) {
      return [];
    }
    const missing = (schema.required || []).filter((key) => value[key] === undefined).map((key) => `${path}.${key}: missing`);
    return [...missing, ...Object.entries(value).flatMap(([key, one]) => listFaults(one, schema.properties[key], `${path}.${key}`))];
  }
  const isWrong = value === undefined || (schema.enum && !schema.enum.includes(value)) || (typeof value === "string" && value.length > (schema.maxLength ?? Infinity))
    || (typeof value === "number" && (value < (schema.minimum ?? -Infinity) || value > (schema.maximum ?? Infinity) || Number.isNaN(value)));
  return isWrong ? [`${path}: ${value}`] : [];
}

describe("every look takes the content of every other look of its family", () => {
  // what the other look's example lacks: pictures without years for a ruler of years, a talk with no words written yet
  const WITHOUT_YEARS = ["sketch_strip", "role_run", "comic_roles", "comic_photo", "jewel_roles", "jewel_photo", "popup_roles", "popup_photo", "train_roles", "train_photo", "poster_fold", "poster_tear", "poster_column", "sound_bars",
                         "sound_rings", "sound_string", "thread_cloth", "book_pages", "card_table", "mirror_table", "gramophone_table", "sea_shore", "sea_steps", "sea_dawn", "highway_roles", "highway_photo"];
  const NEEDS_YEARS = ["year_ruler", "comic_page", "jewel_necklace", "popup_life"];
  const LIFE_TOOLS = TOOL_FAMILIES.find((family) => family.tools.includes("highway_roles")).tools;       // the example's signs hold the tool's own things, no picture
  const NOT_POSSIBLE = new Set(["hosts>retro_dialogue", ...LIFE_TOOLS.map((to) => `highway_roles>${to}`), ...WITHOUT_YEARS.flatMap((from) => NEEDS_YEARS.map((to) => `${from}>${to}`))]);
  for (const family of TOOL_FAMILIES) {
    for (const from of family.tools) {
      for (const to of family.tools.filter((name) => name !== from)) {
        test(`${family.name}: ${from} to ${to}`, () => {
          const {scene, note, label} = switchTo(buildScene(from), to);
          assert.equal(scene.template, to);
          assert.match(label, /^Drawn as /);
          assert.deepEqual(listFaults(scene.data, readEntry(to).dataSchema), []);
          assert.equal(note === "It cannot show your content, so it shows its example", NOT_POSSIBLE.has(`${from}>${to}`), note);
        });
      }
    }
  }
});

describe("what goes over", () => {
  test("a reel's photos, years and captions become a year ruler, each at the words it was shown with", () => {
    const frame = (id, year, caption) => ({id, src: `resource:${id}.jpg`, year, caption});
    const animations = [{words: "born", mood: "calm", events: [{action: "roll", targets: ["a"]}]}, {words: "and then", mood: "calm", events: []},
                        {words: "last", mood: "calm", events: [{action: "roll", targets: ["b"]}]}];
    const {scene} = switchTo(sceneOf("film_reel", {frames: [frame("a", "1956", "Lisbon"), frame("b", "about 1966", "Rome")]}, animations), "year_ruler");
    assert.deepEqual(scene.data.frames, [{id: "a", src: "resource:a.jpg", year: 1956, caption: "Lisbon"}, {id: "b", src: "resource:b.jpg", year: 1966, caption: "Rome"}]);
    assert.deepEqual(scene.animations.map((animation) => [animation.words, animation.events.map((event) => event.action)]),
                     [["born", ["caption"]], ["and then", []], ["last", ["show", "caption"]]]);
  });

  test("the spots of a photo stay where they are when the light becomes the brush, and one circle is painted at most", () => {
    const spot = (id, person) => ({id, x: 0.1, y: 0.2, w: 0.3, h: 0.1, person, note: "age 38"});
    const {scene} = switchTo(sceneOf("spotlight_photo", {src: "resource:me.jpg", spots: [spot("ann", true), spot("ben", true)]}), "brush_photo");
    assert.equal(scene.data.src, "resource:me.jpg");
    assert.deepEqual(scene.data.spots, [spot("ann", true), spot("ben", true)]);
    assert.equal(scene.animations.flatMap((animation) => animation.events).filter((event) => event.action === "circle").length, 1);
  });

  test("the memory of a computer keeps each part in its block, and the disk is left out where there is no place for it", () => {
    const {scene} = switchTo(buildScene("hardware_stack"), "pc_build");
    assert.deepEqual(scene.data.blocks.map((block) => [block.title, block.kind, block.gb]), [["Graphics card", "card", 15.9], ["Main memory", "ram", 48]]);
    assert.deepEqual(scene.data.parts.find((part) => part.title === "Model").place, [{block: "gpu", gb: 10.4}, {block: "ram", gb: 28.3}]);
  });

  test("a table's numbers become a heat map, and a table with words says that it cannot", () => {
    const table = (cells) => sceneOf("results_table", {columns: ["City", "Jan", "Jul"], rows: [{id: "north", cells}]});
    const {scene} = switchTo(table(["North", "2 °C", "1,018.5"]), "heat_map");
    assert.deepEqual([scene.data.rows, scene.data.columns, scene.data.values], [["North"], ["Jan", "Jul"], [[2, 1018.5]]]);
    assert.equal(switchTo(table(["North", "cold", "18"]), "heat_map").note, "It cannot show your content, so it shows its example");
  });

  test("a pie becomes one amount that splits, a funnel an amount that shrinks from step to step", () => {
    const pie = switchTo(sceneOf("pie", {slices: [{id: "a", label: "Rent", value: 60}, {id: "b", label: "Food", value: 40}]}), "sankey").scene;
    assert.deepEqual(pie.data.links.map((link) => [link.from, link.value]), [["whole", 60], ["whole", 40]]);
    const funnel = switchTo(buildScene("funnel"), "sankey").scene;
    assert.deepEqual(funnel.data.links.map((link) => [link.from, link.to, link.value]), [["visit", "cart", 300], ["cart", "paid", 90], ["visit", "dropped", 700], ["cart", "dropped", 210]]);
  });

  test("a funnel drawn as a flow keeps every number and its unit, and comes back as it was defect", () => {
    // Defect: 5,000 visitors became 420, since only what went on was drawn, and the unit was gone. Fix: what does not go on flows into a box of its own.
    const {scene} = switchTo(buildScene("funnel"), "sankey");
    const outOf = (id) => scene.data.links.filter((link) => link.from === id).reduce((total, link) => total + link.value, 0);
    assert.deepEqual([outOf("visit"), outOf("cart"), scene.data.unit], [1000, 300, "people"]);
    const back = switchTo(scene, "funnel").scene.data;
    assert.deepEqual([back.levels.map((level) => [level.name, level.value]), back.value_suffix], [[["Visited", 1000], ["Added to cart", 300], ["Paid", 90]], " people"]);
  });

  test("a road sign with a drawing goes over, and one with the tool's own thing is named as left out", () => {
    const signs = [{id: "nurse", src: "resource:nurse.png"}, {id: "driver", thing: "bus"}, {id: "pilot", src: "resource:pilot.png"}];
    const {scene, note} = switchTo(sceneOf("highway_roles", {frames: signs}), "tour_photos");
    assert.deepEqual(scene.data.stops.map((stop) => stop.src), ["resource:nurse.png", "resource:pilot.png"]);
    assert.equal(note, "“driver” is left out");
  });

  test("the note names what a new look leaves out defect", () => {
    // Defect: a flow drawn as a funnel lost its boxes and the note only counted them. Fix: up to three are named.
    assert.equal(switchTo(buildScene("sankey"), "funnel").note, "“Food” and “Savings” are left out");
  });

  test("a quotation that becomes a clipping takes the example's paper, and a photo without a face gets a face frame there defect", () => {
    // Defect: the clipping's head line read "New". Fix: it holds the example's name, which the form lists as still from the example.
    const clipping = switchTo(sceneOf("transcript_quote", {src: "resource:me.jpg", words: "I never wanted to be famous."}), "clipping_photo").scene.data;
    assert.equal(clipping.paper, readEntry("clipping_photo").example.data.paper);
    assert.deepEqual(listFaults(clipping, readEntry("clipping_photo").dataSchema), [], "the quote's card can do without a face, the clipping cannot");
  });

  test("nothing of the new look's example stays beside the content", () => {
    assert.deepEqual(switchTo(buildScene("place_dive"), "globe").scene.data, {places: [{id: "place", label: "Santorini", lon: 25.43, lat: 36.4}], start_lon: 25.43, start_lat: 36.4});
    assert.deepEqual(Object.keys(switchTo(buildScene("pc_build"), "laptop_xray").scene.data).sort(), ["blocks", "model", "parts"]);
  });

  test("every action names a thing the new look holds", () => {
    for (const [from, to] of [["film_reel", "tour_photos"], ["lobby_wall", "film_cans"], ["map", "globe"], ["globe", "map"], ["racing_bars", "bar_panels"], ["arcade_machine", "game_cabinet"],
                              ["pc_build", "hardware_stack"], ["cycle", "board_path"], ["dialogue", "retro_dialogue"], ["chapter", "kinetic_text"]]) {
      const {scene} = switchTo(buildScene(from), to);
      const known = new Set([...listValues(scene.data), "cabinet", "desktop", "model"].map(String));
      const targets = scene.animations.flatMap((animation) => animation.events).flatMap((event) => event.targets || []).filter((target) => typeof target === "string");
      assert.deepEqual(targets.filter((target) => !known.has(target)), [], `${from} to ${to}`);
    }
  });

  test("the note says how many items have no room and how many texts are shortened", () => {
    const stops = [1, 2, 3, 4, 5, 6].map((at) => ({id: `s${at}`, label: `Stop number ${at}`}));
    assert.equal(switchTo(sceneOf("board_path", {stops, pieces: []}), "agenda").note, "1 item is left out");
    const {scene, note} = switchTo(sceneOf("agenda", {look: "metro", stops: [{label: "Why it matters today"}, {label: "How"}]}), "board_path");
    assert.equal(note, "A text was too long and is now “Why it matters”");
    assert.equal(scene.data.stops[0].label, "Why it matters");
  });
});

describe("going back to a look", () => {
  const tree = () => sceneOf("tree", {root: {id: "r", label: "Shop", children: [{id: "a", label: "Front"}, {id: "b", label: "Store"}]}});

  test("brings the scene back as it was when nothing was changed in between", () => {
    const memory = makeToolMemory();
    const first = tree();
    const there = switchTo(first, "mind_map", memory).scene;
    const back = switchTo(there, "tree", memory).scene;
    assert.deepEqual(back.data, first.data);
    assert.equal(back.animations[0].words, "one");
  });

  test("keeps what was changed in the other look defect", () => {
    // Defect: going back brought the old content of that tool, so a name typed in the other look was lost without a word. Fix: a changed content
    // goes back with the scene, also over a third look.
    const memory = makeToolMemory();
    const map = switchTo(tree(), "mind_map", memory).scene;
    map.data.centre.children[0].label = "Window";
    const parts = switchTo(map, "breakdown", memory).scene;
    const back = switchTo(parts, "tree", memory).scene;
    assert.deepEqual(back.data.root.children.map((child) => child.label), ["Window", "Store"]);
  });

  test("what one look leaves out is there again in the next one, also after a look that cannot show the content", () => {
    const memory = makeToolMemory();
    const frames = [["a", "1956"], ["b", undefined], ["c", "1970"]].map(([id, year]) => ({id, src: `resource:${id}.jpg`, ...(year ? {year} : {})}));
    const ruler = switchTo(sceneOf("film_reel", {frames}), "year_ruler", memory);
    assert.equal(ruler.note, "1 item is left out");
    assert.equal(ruler.scene.data.frames.length, 2);
    assert.deepEqual(switchTo(ruler.scene, "tour_photos", memory).scene.data.stops.map((stop) => stop.src), frames.map((frame) => frame.src));

    const undated = switchTo(sceneOf("role_run", {frames: frames.map(({id, src}) => ({id, src}))}), "year_ruler", memory);
    assert.equal(undated.note, "It cannot show your content, so it shows its example");
    assert.deepEqual(switchTo(undated.scene, "film_reel", memory, true).scene.data.frames.map((frame) => frame.src), frames.map((frame) => frame.src));
  });

  test("keeps the words written in the other look", () => {
    const memory = makeToolMemory();
    const map = switchTo(tree(), "mind_map", memory).scene;
    map.animations[0] = {...map.animations[0], words: "two"};
    assert.equal(switchTo(map, "tree", memory).scene.animations[0].words, "two");
  });

  test("a tool of another job shows its example, and the way back brings the content", () => {
    const memory = makeToolMemory();
    const pie = switchTo(tree(), "pie", memory);
    assert.equal(pie.label, "Tool changed");
    assert.deepEqual(pie.scene.data, readEntry("pie").example.data);
    pie.scene.data.slices[0].value = 99;
    assert.deepEqual(switchTo(pie.scene, "tree", memory).scene.data, tree().data);
  });
});
