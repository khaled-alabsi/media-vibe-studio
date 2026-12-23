// Features: removing an item of a scene's content takes its id out of the actions (and removes what could not exist without it),
// and a new item is added to the action that shows its siblings, in the same change.
// Run: node --test studio/tests/content_references.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {addBeside} from "../web/src/field_pick.js";
import * as model from "../web/src/project_model.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

// Give me a scene whose animations hold the example's events, one animation each by the event's own number.
function sceneOf(entry, data, events) {
  const count = Math.max(...events.map((event) => event.animation));
  const animations = Array.from({length: count}, (_, index) => ({
    words: "", mood: "calm", events: events.filter((event) => event.animation === index + 1).map(({animation, ...rest}) => rest),
  }));
  return {data, animations};
}

const MAP = readEntry("map");
const MIND = readEntry("mind_map");
const MAP_DATA = {
  places: [{id: "fra", label: "Frankfurt", lon: 8.68, lat: 50.11}, {id: "nyc", label: "New York", lon: -74, lat: 40.71},
           {id: "par", label: "Paris", lon: 2.35, lat: 48.85}],
  routes: [{id: "atlantic", from: "fra", to: "nyc"}, {id: "short", from: "fra", to: "par"}],
};
const MAP_EVENTS = [
  {animation: 1, action: "mark", targets: ["fra", "nyc", "par"]},
  {animation: 2, action: "route", targets: ["atlantic"]},
  {animation: 3, action: "route", targets: ["short"]},
];
const MIND_DATA = MIND.example.data;
const MIND_EVENTS = [
  {animation: 1, action: "show", targets: ["web", "html", "css", "js"]},
  {animation: 2, action: "show", targets: ["tags", "layout", "clicks"]},
  {animation: 2, action: "highlight", targets: ["js"]},
];

test("removing a place takes it out of the actions and removes the routes that started or ended there", () => {
  // Defect: the scene said "Action 1 of animation 1 names nyc, which the content no longer holds". Fix: nyc leaves the targets,
  // the route that ended at nyc goes with its action, and the other route stays.
  const scene = sceneOf(MAP, MAP_DATA, MAP_EVENTS);
  const changed = model.changeSceneContent(MAP, scene, {...MAP_DATA, places: MAP_DATA.places.filter((place) => place.id !== "nyc")});
  assert.deepEqual(changed.data.routes.map((route) => route.id), ["short"]);
  assert.deepEqual(changed.animations.map((animation) => animation.events[0].targets), [["fra", "par"], ["short"]], "the animation that only drew the lost route goes too");
});

test("a route is named by its two places in the buttons of the actions and in the note of a removal defect", () => {
  // Defect: the buttons read "atlantic" and "item2", and a removed place took its routes along without a word of them.
  // Fix: an item that joins two others and has no words of its own is said by the two: "Frankfurt → New York".
  const nameList = model.collectTargetChoices(MAP, MAP_DATA).filter((choice) => choice.idKind === "route").map((choice) => choice.label);
  assert.deepEqual(nameList, ["Frankfurt → New York", "Frankfurt → Paris"]);
  const scene = {...sceneOf(MAP, MAP_DATA, MAP_EVENTS), id: "scene-1", template: "map"};
  const changed = model.changeSceneContent(MAP, scene, {...MAP_DATA, places: MAP_DATA.places.filter((place) => place.id !== "nyc")});
  assert.match(model.sayLostActions({scenes: [scene]}, {scenes: [changed]}, [MAP]), /Gone with it: "Frankfurt → New York"/);
});

test("a country added to a map is coloured in an animation of its own defect", () => {
  // Defect: a country added under "Countries to colour" stayed as it was, since no action named it. Fix: it brings its action, as a route does.
  const scene = sceneOf(MAP, MAP_DATA, MAP_EVENTS);
  const changed = model.changeSceneContent(MAP, scene, {...MAP_DATA, shades: [{country: "France", style: "primary"}]});
  const found = changed.animations.flatMap((animation) => animation.events).filter((event) => event.action === "shade");
  assert.deepEqual(found.map((event) => event.targets), [["France"]]);
});

test("removing a route takes its action out and leaves the places", () => {
  const scene = sceneOf(MAP, MAP_DATA, MAP_EVENTS);
  const changed = model.changeSceneContent(MAP, scene, {...MAP_DATA, routes: [MAP_DATA.routes[1]]});
  assert.deepEqual(changed.animations.map((animation) => animation.events[0].targets), [["fra", "nyc", "par"], ["short"]], "the animation that only drew the lost route goes too");
});

test("removing a branch of the mind map takes it and its smaller branches out of every action", () => {
  const scene = sceneOf(MIND, MIND_DATA, MIND_EVENTS);
  const centre = {...MIND_DATA.centre, children: MIND_DATA.centre.children.filter((child) => child.id !== "html")};
  const changed = model.changeSceneContent(MIND, scene, {centre});
  assert.deepEqual(changed.animations[0].events[0].targets, ["web", "css", "js"]);
  assert.deepEqual(changed.animations[1].events.map((event) => event.targets), [["layout", "clicks"], ["js"]]);
});

test("one removal that leaves an action with no target removes that action", () => {
  const scene = sceneOf(MIND, MIND_DATA, [{animation: 1, action: "show", targets: ["web", "html"]}, {animation: 1, action: "highlight", targets: ["tags"]}]);
  const centre = {...MIND_DATA.centre, children: MIND_DATA.centre.children.map((child) => (child.id === "html" ? {id: "html", label: "HTML"} : child))};
  const changed = model.changeSceneContent(MIND, scene, {centre});
  assert.deepEqual(changed.animations[0].events, [{action: "show", targets: ["web", "html"]}]);
});

test("a new place is added to the action that shows the other places", () => {
  // Defect: a place added with "+ Add" was never drawn, because no action named it.
  const scene = sceneOf(MAP, MAP_DATA, MAP_EVENTS);
  const places = [...MAP_DATA.places, {id: "rom", label: "Rome", lon: 12.5, lat: 41.9}];
  const changed = model.changeSceneContent(MAP, scene, {...MAP_DATA, places});
  assert.deepEqual(changed.animations[0].events[0].targets, ["fra", "nyc", "par", "rom"]);
  assert.deepEqual(changed.animations[1].events[0].targets, ["atlantic"]);
});

test("a new route is not added to a route action that takes one route only", () => {
  const scene = sceneOf(MAP, MAP_DATA, MAP_EVENTS);
  const routes = [...MAP_DATA.routes, {id: "third", from: "nyc", to: "par"}];
  const changed = model.changeSceneContent(MAP, scene, {...MAP_DATA, routes});
  assert.deepEqual(changed.animations[1].events[0].targets, ["atlantic"]);
  assert.deepEqual(changed.animations[2].events[0].targets, ["short"]);
});

test("a new smaller branch is added where its siblings are shown, under the same parent", () => {
  const scene = sceneOf(MIND, MIND_DATA, MIND_EVENTS);
  const children = MIND_DATA.centre.children.map((child) => (child.id === "html"
    ? {...child, children: [...child.children, {id: "forms", label: "forms"}]} : child));
  const changed = model.changeSceneContent(MIND, scene, {centre: {...MIND_DATA.centre, children}});
  assert.deepEqual(changed.animations[1].events[0].targets, ["tags", "layout", "clicks", "forms"]);
  assert.deepEqual(changed.animations[0].events[0].targets, ["web", "html", "css", "js"]);
});

test("a new main branch is added to the action that shows the other main branches", () => {
  const scene = sceneOf(MIND, MIND_DATA, MIND_EVENTS);
  const children = [...MIND_DATA.centre.children, {id: "media", label: "Media"}];
  const changed = model.changeSceneContent(MIND, scene, {centre: {...MIND_DATA.centre, children}});
  assert.deepEqual(changed.animations[0].events[0].targets, ["web", "html", "css", "js", "media"]);
});

test("a new item whose siblings no action names together, and no show names, changes no action", () => {
  const scene = sceneOf(MIND, MIND_DATA, [{animation: 1, action: "highlight", targets: ["web", "html"]}]);
  const children = [...MIND_DATA.centre.children, {id: "media", label: "Media"}];
  const changed = model.changeSceneContent(MIND, scene, {centre: {...MIND_DATA.centre, children}});
  assert.deepEqual(changed.animations[0].events[0].targets, ["web", "html"]);
});

test("a new place of a screen recording is pointed at in an animation of its own", () => {
  // Defect: a place added to a recording that points at each of its places in turn got a point of its own right after the
  // last one, and that point took the arrow away while the words were still about it. Its own animation leaves the other's words alone.
  const recording = readEntry("screen_recording");
  const scene = sceneOf(recording, recording.example.data, recording.example.events);
  const marks = [...recording.example.data.marks, {id: "form", x: 0.1, y: 0.1, width: 0.3, height: 0.3}];
  const changed = model.changeSceneContent(recording, scene, {...recording.example.data, marks});
  const own = changed.animations.filter((animation) => animation.events.some((event) => event.targets?.includes("form")));
  assert.deepEqual(own.map((animation) => animation.events.map((event) => event.action)), [["point"]]);
  assert.deepEqual(changed.animations.filter((animation) => animation !== own[0]), scene.animations, "the other animations stay as they were");
});

test("a rename that makes two ids equal removes no id from the actions", () => {
  const scene = sceneOf(MAP, MAP_DATA, MAP_EVENTS);
  const places = MAP_DATA.places.map((place) => (place.id === "nyc" ? {...place, id: "fra"} : place));
  const changed = model.changeSceneContent(MAP, scene, {...MAP_DATA, places});
  assert.deepEqual(changed.animations[0].events[0].targets, ["fra", "nyc", "par"]);
  assert.equal(changed.data.routes.length, 2);
});

test("a rename is still followed in the actions", () => {
  const scene = sceneOf(MAP, MAP_DATA, MAP_EVENTS);
  const places = MAP_DATA.places.map((place) => (place.id === "nyc" ? {...place, id: "ny"} : place));
  const changed = model.changeSceneContent(MAP, scene, {...MAP_DATA, places});
  assert.deepEqual(changed.animations[0].events[0].targets, ["fra", "ny", "par"]);
  assert.equal(changed.data.routes[0].to, "ny");
});

const FLOW = readEntry("flowchart");
const FLOW_SCENE = () => sceneOf(FLOW, FLOW.example.data, FLOW.example.events);
const STATE = readEntry("state_machine");

test("changing where an arrow ends renames the arrow in every action that names it", () => {
  // Defect: the scene said "Action 1 of animation 4 names check->node" after the arrow's end box was changed.
  const data = FLOW.example.data;
  const edges = data.edges.map((edge) => (edge.to === "retry" && edge.from === "check" ? {...edge, to: "start"} : edge));
  const changed = model.changeSceneContent(FLOW, FLOW_SCENE(), {...data, edges});
  assert.deepEqual(changed.animations[1].events[0].targets, ["check->session", "session", "check->start", "retry", "retry->start"]);
  assert.deepEqual(changed.animations[2].events[0].targets, ["start->check", "check->session"]);
});

test("changing where a move of a state machine starts renames the move in every action", () => {
  const data = STATE.example.data;
  const transitions = data.transitions.map((move) => (move.event === "pay" ? {...move, from: "paid", to: "new"} : move));
  const changed = model.changeSceneContent(STATE, sceneOf(STATE, data, STATE.example.events), {...data, transitions});
  assert.deepEqual(changed.animations[0].events[0].targets, ["new", "paid->new", "paid", "paid->shipped", "shipped"]);
  assert.deepEqual(changed.animations[1].events[0].targets, ["paid->new"]);
});

test("a new flowchart box joins the last show that names one of the other boxes", () => {
  // Defect: no action held every box together, so the new box was never drawn.
  const data = FLOW.example.data;
  const changed = model.changeSceneContent(FLOW, FLOW_SCENE(), {...data, nodes: [...data.nodes, {id: "done", label: "Done"}]});
  assert.deepEqual(changed.animations[1].events[0].targets, ["check->session", "session", "check->retry", "retry", "retry->start", "done", "retry->done"]);   // with the arrow that joins it
  assert.deepEqual(changed.animations[0].events[0].targets, ["start", "start->check", "check"]);
});

test("a new flowchart arrow joins the last show that names an arrow, not the send", () => {
  const data = FLOW.example.data;
  const edges = [...data.edges, {from: "session", to: "start"}];
  const changed = model.changeSceneContent(FLOW, FLOW_SCENE(), {...data, edges});
  assert.deepEqual(changed.animations[1].events[0].targets, ["check->session", "session", "check->retry", "retry", "retry->start", "session->start"]);
  assert.deepEqual(changed.animations[2].events[0].targets, ["start->check", "check->session"]);
});

test("a new line of a dialogue is said right after the last line, in an animation of its own", () => {
  // Defect: a say names one line, so no action could take a new line, and it was drawn nowhere until wired by hand.
  const talk = readEntry("dialogue");
  const data = talk.example.data;
  const scene = sceneOf(talk, data, talk.example.events);
  const changed = model.changeSceneContent(talk, scene, {...data, lines: [...data.lines, {id: "b", by: "mia", text: "Then add a server."}]});
  assert.deepEqual(changed.animations.slice(2, 4).map((animation) => animation.events.map((event) => [event.action, event.targets])), [[["say", ["a"]]], [["say", ["b"]]]]);
  assert.equal(changed.animations.length, scene.animations.length + 1);
  assert.deepEqual(changed.animations[0].events, scene.animations[0].events, "the enter is left alone");
});

test("a new thing comes in right after the thing it stands beside, with every action its tool brings things in by defect", () => {
  // Defect: Add between two photos of a film reel, two requests or two stops gave a thing no action showed, or one that came in with its neighbour.
  // Fix: `comes_with` in the contract names the actions of the new thing's own animation ("roll, caption"), or of its animations ("send; reply").
  const reel = readEntry("film_reel");
  const reelScene = sceneOf(reel, reel.example.data, reel.example.events);
  const [young, star] = reel.example.data.frames;
  const between = model.changeSceneContent(reel, reelScene, {...reel.example.data, frames: [young, {...young, id: "middle"}, star]});
  assert.deepEqual(between.animations.map((animation) => animation.events.map((event) => [event.action, ...(event.targets || [])].join(" "))),
                   [["roll young", "caption young"], ["roll middle", "caption middle"], ["roll star", "caption star"], ["marquee"]]);

  const agenda = readEntry("agenda");
  const agendaScene = sceneOf(agenda, agenda.example.data, agenda.example.events);
  const lightsOf = (scene) => scene.animations.flatMap((animation) => animation.events.filter((event) => event.action === "light").map((event) => event.targets[0]));
  const [first, ...otherStops] = agenda.example.data.stops;
  const moreStops = model.changeSceneContent(agenda, agendaScene, {...agenda.example.data, stops: [first, {...first, title: "New"}, ...otherStops]});
  const oldLights = lightsOf(agendaScene);
  assert.deepEqual(lightsOf(moreStops), [...oldLights.filter((stop) => stop <= 1), 2, ...oldLights.filter((stop) => stop > 1).map((stop) => stop + 1)],
                   "each older stop is still lit by its own animation");
});

test("a new part of a drawing joins no movement before the person names it defect", () => {
  // Defect: the new part was added to the movement of the tail, under a word the drawing has no part for, and the picture went.
  // Fix: `comes_with` is empty for the parts, so a new one is in no action.
  const drawing = readEntry("svg_drawing");
  const scene = sceneOf(drawing, drawing.example.data, drawing.example.events);
  const changed = model.changeSceneContent(drawing, scene, {...drawing.example.data, parts: [...drawing.example.data.parts, {id: "new", name: "New"}]});
  assert.deepEqual(changed.animations, scene.animations);
});

test("a new zone of a dial takes the second half of the zone it stands behind defect", () => {
  // Defect: a new zone ended where the zone before it ends, so it had no width and Add showed nothing.
  // Fix: `splits_beside` in the contract names the end and the scale's start; the zone before a new one ends half way.
  const gauge = readEntry("gauge");
  const scene = sceneOf(gauge, gauge.example.data, gauge.example.events);
  const [green, orange, red] = gauge.example.data.zones;
  const endsAfter = (zones) => model.changeSceneContent(gauge, scene, {...gauge.example.data, zones}).data.zones.map((zone) => zone.to);
  assert.deepEqual(endsAfter([green, orange, red, {...red}]), [60, 85, 92.5, 100], "behind the last one");
  assert.deepEqual(endsAfter([green, {...green}, orange, red]), [30, 60, 85, 100], "behind the first one, which starts at the lowest value");
  assert.deepEqual(endsAfter([green, orange, {...red, to: 85}]), [60, 85, 85], "an end the person types is left as it is");
  const added = model.changeSceneContent(gauge, scene, {...gauge.example.data, zones: [green, orange, red, {...red}]}).data.zones;
  assert.deepEqual(added.map((zone) => zone.style), ["success", "warning", "danger", "primary"], "the new one is seen beside its neighbour: a colour no other zone has");
});

test("a zone of a dial moved to another place keeps its width, and the ends still rise defect", () => {
  // Defect: "Move later" on a zone left its end where it was, so the arcs ran backwards across each other.
  // Fix: the zones run one after another in the new order, each as wide as before.
  const gauge = readEntry("gauge");
  const scene = sceneOf(gauge, gauge.example.data, gauge.example.events);
  const [green, orange, red] = gauge.example.data.zones;
  const after = model.changeSceneContent(gauge, scene, {...gauge.example.data, zones: [orange, green, red]}).data.zones;
  assert.deepEqual(after.map((zone) => [zone.style, zone.to]), [["warning", 25], ["success", 85], ["danger", 100]]);
});

test("a new bar of a gauge comes with its neighbour's value defect", () => {
  // Defect: a second bar stayed at 0, and neither a pull nor a typed number could change it, since no action gave it a value.
  // Fix: `valued_by` in the contract names that action; the neighbour's is copied for the new bar.
  const gauge = readEntry("gauge");
  const [gpu, cpu] = [{id: "gpu", label: "GPU"}, {id: "cpu", label: "CPU"}];
  const data = {kind: "bars", min: 0, max: 100, bars: [gpu]};
  const eventsAfter = (eventList) => model.changeSceneContent(gauge, sceneOf(gauge, data, eventList), {...data, bars: [gpu, cpu]}).animations.map((animation) => animation.events);
  const filled = eventsAfter([{animation: 1, action: "show", targets: ["gpu"]}, {animation: 2, action: "set", targets: ["gpu", 40]}]);
  assert.deepEqual(filled[1], [{action: "set", targets: ["gpu", 40]}, {action: "set", targets: ["cpu", 40]}]);
  assert.deepEqual(filled[0][0].targets, ["gpu", "cpu"]);
  const empty = eventsAfter([{animation: 1, action: "show", targets: ["gpu"]}]);
  assert.deepEqual(empty[0].filter((event) => event.action === "set").map((event) => event.targets[0]), ["cpu"], "with no value beside it, the new bar gets an action of its own");
});

test("a new thing to mark on a photo gets a place of its own and a brush line of its own defect", () => {
  // Defect: the new thing lay on the box of the one beside it and no animation marked it, so Add showed nothing.
  // Fix: `distinct` finds it a free place inside the photo, and `comes_with` gives it an animation that underlines it.
  const brush = readEntry("brush_photo");
  const scene = sceneOf(brush, brush.example.data, brush.example.events);
  const {data} = addBeside(brush.example.data, "spots.1", "id", brush.dataSchema);
  const [beside, added] = [data.spots[1], data.spots[2]];
  assert.ok(added.x !== beside.x || added.y !== beside.y, "a place of its own");
  assert.ok(added.x + added.w <= 1 && added.y + added.h <= 1, "inside the photo");
  const changed = model.changeSceneContent(brush, scene, data);
  assert.equal(changed.animations.length, scene.animations.length + 1);
  assert.deepEqual(changed.animations.flatMap((animation) => animation.events).filter((event) => event.targets?.[0] === added.id).map((event) => event.action), ["underline"]);
});

test("a new effect that shows no words gets no words to type defect", () => {
  // Defect: Add beside a glitch wipe gave the new wipe the words "New", which no box of the form shows and the picture never draws.
  // Fix: a new thing takes words only in a box its kind shows.
  const effects = readEntry("pixel_fx");
  const place = effects.example.data.effects.findIndex((effect) => effect.effect === "glitch_wipe");
  const added = addBeside(effects.example.data, `effects.${place}`, "text", effects.dataSchema);
  assert.equal(added.textKey, null);
  assert.equal(added.data.effects[place + 1].text, undefined);
});

test("the first photo of several is the scene's own photo, and the last one left goes back to it defect", () => {
  // Defect: Add under "Photos, one after another" made a list of one empty photo beside the scene's photo, and the scene was refused.
  // Fix: `takes_over` names the boxes the list stands in place of; each photo added comes in with an animation of its own at the end.
  const brush = readEntry("brush_photo");
  const scene = sceneOf(brush, brush.example.data, brush.example.events);
  const {src, keep, ...others} = brush.example.data;
  const count = scene.animations.length;
  const two = model.changeSceneContent(brush, scene, {...brush.example.data, photos: [{src: "", from_animation: 1}]});
  assert.deepEqual(two.data, {...others, photos: [{src, keep, from_animation: 1}, {src: "", from_animation: count + 1}]});
  assert.equal(two.animations.length, count + 1);
  const three = model.changeSceneContent(brush, two, {...two.data, photos: [...two.data.photos, {src: "", from_animation: 1}]});
  assert.deepEqual(three.data.photos.map((photo) => photo.from_animation), [1, count + 1, count + 2]);
  const one = model.changeSceneContent(brush, two, {...two.data, photos: [two.data.photos[0]]});
  assert.deepEqual(one.data, {...others, src, keep});
});

test("a removed photo takes the empty animation it came in with along defect", () => {
  // Defect: a photo added and removed again left an animation with no words that showed nothing, and with the first of three photos removed
  // the next one still started later, so the scene was refused.
  // Fix: the animation a photo came in with goes when nobody wrote in it, the later photos keep their moment, and the first one starts the scene.
  const brush = readEntry("brush_photo");
  const scene = sceneOf(brush, brush.example.data, brush.example.events);
  const count = scene.animations.length;
  const addPhoto = (current, photos) => model.changeSceneContent(brush, current, {...current.data, photos});
  const two = addPhoto(scene, [{src: "", from_animation: 1}]);
  const [first, second] = two.data.photos;
  const three = addPhoto(two, [first, {...second, src: "photo:second"}, {src: "photo:third", from_animation: 1}]);
  const startsOf = (current) => (current.data.photos || []).map((photo) => [photo.src, photo.from_animation]);

  assert.deepEqual(addPhoto(two, [first]).animations, scene.animations, "added and removed: the scene is as it was");
  assert.deepEqual(addPhoto(two, [second]).animations.length, count, "the first of two removed: the one left needs no moment to come in at");

  const withoutSecond = addPhoto(three, [three.data.photos[0], three.data.photos[2]]);
  assert.deepEqual(startsOf(withoutSecond), [[first.src, 1], ["photo:third", count + 1]]);
  assert.equal(withoutSecond.animations.length, count + 1);

  const withoutFirst = addPhoto(three, three.data.photos.slice(1));
  assert.deepEqual(startsOf(withoutFirst), [["photo:second", 1], ["photo:third", count + 1]]);
  assert.equal(withoutFirst.animations.length, count + 1);

  const spoken = {...three, animations: three.animations.map((animation, at) => (at === count ? {...animation, words: "Then came the storm."} : animation))};
  const withoutSpoken = addPhoto(spoken, [spoken.data.photos[0], spoken.data.photos[2]]);
  assert.deepEqual(withoutSpoken.animations.map((animation) => animation.words).filter(Boolean), ["Then came the storm."], "words the person wrote stay");
  assert.deepEqual(startsOf(withoutSpoken), [[first.src, 1], ["photo:third", count + 2]]);
});

test("a room grows with the things in it defect", () => {
  // Defect: a fifth thing in a room of four pushed another one out, and the picture was refused.
  // Fix: `makes_room` names the number the things must fit in, and an added thing raises it.
  const room = readEntry("unit_chart");
  const scene = sceneOf(room, room.example.data, room.example.events);
  const changed = model.changeSceneContent(room, scene, {...room.example.data, items: [...room.example.data.items, {id: "new", src: "object:book"}]});
  assert.equal(changed.data.total, 5);
});

test("a new venn circle never joins a highlight of the other circles", () => {
  // Defect: the only action naming both circles was the highlight, so a new circle was lit but never shown.
  const venn = readEntry("venn");
  const data = venn.example.data;
  const scene = sceneOf(venn, data, venn.example.events);
  const changed = model.changeSceneContent(venn, scene, {...data, sets: [...data.sets, {id: "birds", name: "Birds"}]});
  assert.deepEqual(changed.animations[2].events[0].targets, ["cats", "dogs"]);
});

test("a new geometry part joins the last draw that names another part", () => {
  // Defect: only a show took a new item, so a new part of a geometry scene, drawn by `draw`, was shown nowhere.
  const geometry = readEntry("geometry");
  const data = geometry.example.data;
  const scene = sceneOf(geometry, data, geometry.example.events);
  const changed = model.changeSceneContent(geometry, scene, {...data, parts: [...data.parts, {id: "side", kind: "segment", points: ["A", "B"]}]});
  const drawList = changed.animations.flatMap((animation) => animation.events).filter((event) => event.action === "draw");
  assert.ok(drawList.some((event) => event.targets.includes("side")), JSON.stringify(drawList));
});

test("a compare left with one point by a removal goes too", () => {
  // Defect: removing one of two compared points left a compare of one, and the scene went blank.
  const line = readEntry("number_line");
  const entry = {...line, actions: {...line.actions, compare: {...line.actions.compare, min_targets: 2}}};
  const data = line.example.data;
  const scene = sceneOf(entry, data, line.example.events);
  const changed = model.changeSceneContent(entry, scene, {...data, points: data.points.filter((point) => point.id !== "b")});
  const actionList = changed.animations.flatMap((animation) => animation.events.map((event) => event.action));
  assert.equal(actionList.includes("compare"), false, actionList.join(", "));
  assert.equal(actionList.includes("show"), true, "an action with no targets of its own stays");
});

test("a new venn item starts inside the first circle", () => {
  // Defect: a new item started in no circle, and the page's error replaced the picture until one was ticked.
  const venn = readEntry("venn");
  const data = venn.example.data;
  const itemSchema = venn.dataSchema.properties.items.items;
  const added = model.chooseNewItemIds({id: "", text: "New", in: []}, itemSchema, venn.dataSchema, data, data.items);
  assert.deepEqual(added.in, ["cats"]);
  assert.deepEqual(model.chooseNewItemIds({id: "", text: "New", in: ["dogs"]}, itemSchema, venn.dataSchema, data, data.items).in, ["dogs"], "a chosen circle stays");
});

test("the example's boxes named in its actions go when the content is replaced by a longer list of other boxes", () => {
  const flow = readEntry("flowchart");
  const scene = sceneOf(flow, flow.example.data, flow.example.events);
  const nodes = ["ask", "small", "auto", "lead", "finance", "director"].map((id) => ({id, label: id}));
  const edges = [{from: "ask", to: "small"}, {from: "small", to: "auto"}];
  const changed = model.changeSceneContent(flow, scene, {direction: "down", nodes, edges});
  const targetList = changed.animations.flatMap((animation) => animation.events || []).flatMap((event) => event.targets || []);
  assert.deepEqual(targetList.filter((target) => ["start", "check", "session", "retry"].includes(target)), [],
                   "no action still names a box of the example");
});

test("a table's example rows named in its actions go when six rows of its own replace three", () => {
  const table = readEntry("results_table");
  const scene = sceneOf(table, table.example.data, table.example.events);
  const rows = ["board", "form", "request", "tasks", "budgets", "settings"].map((id) => ({id, cells: [id, "x"]}));
  const changed = model.changeSceneContent(table, scene, {columns: ["Page", "What"], rows});
  assert.deepEqual(changed.animations.flatMap((animation) => animation.events || []).flatMap((event) => event.targets || []), []);
});

test("a new cycle stage is not given a start of its own, which names only one stage", () => {
  const cycle = readEntry("cycle");
  const data = cycle.example.data;
  const scene = sceneOf(cycle, data, [{animation: 1, action: "start", targets: ["plan"]}]);
  const changed = model.changeSceneContent(cycle, scene, {...data, stages: [...data.stages, {id: "learn", name: "Learn"}]});
  assert.deepEqual(changed.animations, scene.animations);
});
