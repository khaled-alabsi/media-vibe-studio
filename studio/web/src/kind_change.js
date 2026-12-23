// A scene whose content changes its kind (a countdown to a clock, a dial to bars, a plane to space) keeps what the new kind can show:
// each tool here says how its values and the targets of its actions read in the other kind. A tool that is not here has kinds that
// read the same content, or starts each kind afresh (`starts_by_kind` of its contract).

const FIRST_SECONDS = 30;           // the countdown a clock becomes: the tool's own example
const FIRST_HOUR = 9;               // the clock a countdown becomes runs over the working day the contract's hint starts at 09:00
const LAST_HOUR = 17;
const MAX_CAPTION_CHARS = 24;       // the gauge's contract: the most letters of a caption and of a bar's name

// Give me the animations with every event put through `change`, which gives the event for the new kind or null for none.
function changeEvents(animationList, change) {
  return animationList.map((animation) => ({...animation, events: (animation.events || []).map(change).filter((event) => event !== null)}));
}

// ---- the clock: a time of day, or seconds that go down or up ----

function writeTime(share) {
  const minutes = Math.round((FIRST_HOUR + (LAST_HOUR - FIRST_HOUR) * share) * 60 / 5) * 5;
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
}

const listRuns = (scene) => scene.animations.flatMap((animation) => animation.events || []).filter((event) => event.action === "run");

// the times each kind of clock had in a scene, kept beside its content and never saved with it: {kind: {start, runList}}
const heldTimesDict = new WeakMap();

// Keep the times the scene had as a clock of its old kind beside its changed content, so that kind gets them back.
export function keepHeldTimes(entry, oldScene, scene) {
  if (entry.name !== "clock" || !oldScene.data || !scene.data || oldScene.data === scene.data) {
    return;
  }
  const own = {start: oldScene.data.start, runList: listRuns(oldScene).map((event) => event.targets?.[0])};
  heldTimesDict.set(scene.data, {...heldTimesDict.get(oldScene.data), ...(oldScene.data.mode === scene.data.mode ? {} : {[oldScene.data.mode]: own})});
}

function carryClock(scene, data, oldKind, newKind) {
  const runList = listRuns(scene);
  const held = heldTimesDict.get(scene.data)?.[newKind];
  const hasOwnStart = data.start !== scene.data.start;        // a start given in the same change is the person's
  let start;
  let readRun;                                                // the value of a run in the new kind, from the run and its place among the runs
  if (newKind === "clock") {
    start = writeTime(0);
    readRun = (_, place) => writeTime((place + 1) / runList.length);
  } else if (oldKind === "clock") {
    start = newKind === "countdown" ? FIRST_SECONDS : 0;
    readRun = (_, place) => {
      const passed = Math.round(FIRST_SECONDS * (place + 1) / runList.length);
      return newKind === "countdown" ? FIRST_SECONDS - passed : passed;
    };
  } else {                                                    // the same seconds counted the other way
    const secondsList = [scene.data.start, ...runList.map((event) => event.targets?.[0])].filter((value) => typeof value === "number");
    const total = Math.max(0, ...secondsList) || FIRST_SECONDS;
    const turn = (value) => (typeof value === "number" ? total - value : 0);
    start = turn(scene.data.start);
    readRun = (event) => turn(event.targets?.[0]);
  }
  const giveRun = (event, place) => held?.runList[place] ?? readRun(event, place);
  const animations = changeEvents(scene.animations, (event) => (event.action === "run" ? {...event, targets: [giveRun(event, runList.indexOf(event))]} : event));
  return {data: {...data, start: hasOwnStart ? data.start : held?.start ?? start}, animations};
}

// ---- the gauge: one dial, or bars with a name each ----

function carryGauge(scene, data, oldKind, newKind) {
  if (newKind === "bars") {
    const hasBars = Array.isArray(data.bars) && data.bars.length > 0;
    const bars = hasBars ? data.bars : [{id: "bar1", label: String(data.caption || "Bar 1").slice(0, MAX_CAPTION_CHARS)}];
    const animations = changeEvents(scene.animations, (event) => (event.action === "set" ? {...event, targets: [bars[0].id, ...(event.targets || [])]} : event));
    return {data: {...data, bars}, animations};
  }
  const first = (scene.data.bars || [])[0];
  let isShown = false;
  const animations = changeEvents(scene.animations, (event) => {
    if (event.action === "set") {                             // a dial has one needle: it follows the first bar
      return first && event.targets?.[0] === first.id ? {...event, targets: event.targets.slice(1)} : null;
    }
    if (event.action === "show") {                            // the bars came one by one, the dial comes once
      const {targets, ...rest} = event;
      const kept = isShown ? null : rest;
      isShown = true;
      return kept;
    }
    return event;
  });
  return {data: first?.label && !data.caption ? {...data, caption: first.label} : data, animations};
}

// ---- the transformation plane: two axes, or three ----

const LINE_DEGREES = {x: 0, y: 90, diagonal: 45, anti: -45};       // the lines a flip and a projection of the plane name
const LINE_WORDS = {diagonal: "the line y = x", anti: "the line y = −x"};
const PLANE_OF_LINE = {x: "xz", y: "yz"};                          // the plane of space that stands on that line, the third axis left as it is
const SOLID_KINDS = {polygon: "cube", circle: "sphere", fan: "sphere"};
const FLAT_KINDS = {cube: "polygon", sphere: "circle"};

// [a, b, c, d] in space, the third axis left as it is: [a, b, 0, c, d, 0, 0, 0, 1].
const liftNumbers = ([a, b, c, d]) => [a, b, 0, c, d, 0, 0, 0, 1];
const flattenNumbers = (numbers) => [numbers[0], numbers[1], numbers[3], numbers[4]];

function buildLineMatrix(action, degrees) {
  const round = (value) => Math.round(value * 1000) / 1000 + 0;    // + 0 turns a -0 into 0
  const angle = degrees * Math.PI / 180;
  const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
  return (action === "flip" ? [Math.cos(2 * angle), Math.sin(2 * angle), Math.sin(2 * angle), -Math.cos(2 * angle)]
    : [cos * cos, cos * sin, cos * sin, sin * sin]).map(round);
}

function liftLineStep(event) {
  const line = event.targets?.[0];
  if (PLANE_OF_LINE[line]) {
    return {...event, targets: [PLANE_OF_LINE[line]]};
  }
  const degrees = LINE_DEGREES[line] ?? Number(line);
  if (!Number.isFinite(degrees)) {
    return event;
  }
  const words = `${event.action === "flip" ? "Flip over" : "Project onto"} ${LINE_WORDS[line] ?? `the line at ${degrees}°`}`;
  return {...event, action: "matrix", targets: liftNumbers(buildLineMatrix(event.action, degrees)), text: event.text ?? words};
}

function liftStep(event) {
  const [first, ...rest] = event.targets || [];
  switch (event.action) {
    case "stretch":
    case "squeeze":
      return first === "both" ? {...event, targets: ["all", ...rest]} : event;
    case "shear":
      return {...event, targets: [{x: "xy", y: "yx"}[first] ?? first, ...rest]};
    case "rotate":
      return {...event, targets: ["z", first]};
    case "flip":
    case "project":
      return liftLineStep(event);
    case "matrix":
      return rest.length === 3 ? {...event, targets: liftNumbers(event.targets)} : event;
    default:
      return event;
  }
}

// Give me the step of space as the plane sees it, or null for a step that leaves the plane as it is or has no place in it.
function flattenStep(event) {
  const [first, ...rest] = event.targets || [];
  const withFirst = (value) => (value === undefined ? null : {...event, targets: [value, ...rest]});
  switch (event.action) {
    case "stretch":
    case "squeeze":
      return withFirst({x: "x", y: "y", all: "both"}[first]);
    case "shear":
      return withFirst({xy: "x", yx: "y"}[first]);
    case "rotate":
      return first === "z" ? {...event, targets: rest} : null;
    case "flip":
      return withFirst({xz: "x", yz: "y"}[first]);
    case "project":
      return withFirst({x: "x", xz: "x", y: "y", yz: "y"}[first]);
    case "matrix":
      return event.targets?.length === 9 ? {...event, targets: flattenNumbers(event.targets)} : event;
    default:
      return event;
  }
}

const STEP_ACTIONS = new Set(["stretch", "squeeze", "shear", "rotate", "flip", "project", "matrix"]);

// Give me the steps of space on the plane. An undo takes back the step before it, so it goes with a step that has no place there.
function flattenSteps(animationList) {
  const isKeptList = [];                                       // for each step standing at that moment: is it still there on the plane?
  return changeEvents(animationList, (event) => {
    if (event.action === "undo") {
      const undoneList = (event.targets || [])[0] === "all" ? isKeptList.splice(0) : isKeptList.splice(-1);
      return undoneList.some(Boolean) ? event : null;
    }
    const flat = flattenStep(event);
    if (STEP_ACTIONS.has(event.action)) {
      isKeptList.push(flat !== null);
    }
    return flat;
  });
}

function carryShape(shape, isSpace) {
  const {preset, points, count, scale, size, radius, at, to, ...kept} = shape;
  const kind = (isSpace ? SOLID_KINDS : FLAT_KINDS)[shape.kind] ?? shape.kind;
  const place = (numbers) => (isSpace ? [...numbers.slice(0, 2), 0] : numbers.slice(0, 2));
  const edge = scale ?? size;
  return {...kept, kind,
          ...(edge !== undefined && (kind === "cube" || kind === "polygon") ? {[kind === "cube" ? "size" : "scale"]: edge} : {}),
          ...(radius !== undefined && (kind === "sphere" || kind === "circle") ? {radius} : {}),
          ...(Array.isArray(at) ? {at: place(at)} : {}),
          ...(Array.isArray(to) ? {to: place(to)} : {})};
}

function carryPlane(scene, data, oldKind, newKind) {
  const isSpace = newKind === "3d";
  // 1. The shapes become their solids; one still named after what it was (a "fan") takes the name of what it is.
  const shapeList = Array.isArray(data.shapes) ? data.shapes : [];
  const usedSet = new Set(shapeList.map((shape) => shape.id));
  const renameMap = new Map();
  const shapes = shapeList.map((shape) => {
    const carried = carryShape(shape, isSpace);
    if (shape.id !== shape.kind || carried.kind === shape.kind || usedSet.has(carried.kind)) {
      return carried;
    }
    usedSet.add(carried.kind);
    renameMap.set(shape.id, carried.kind);
    return {...carried, id: carried.kind};
  });
  // 2. The matrix the scene starts with has the size of its kind.
  const rows = data.start_matrix;
  const isOldSize = Array.isArray(rows) && rows.length === (isSpace ? 2 : 3);
  const startMatrix = isSpace ? isOldSize && [[...rows[0], 0], [...rows[1], 0], [0, 0, 1]] : isOldSize && rows.slice(0, 2).map((row) => row.slice(0, 2));
  // 3. The steps, and the names of the shapes in the actions that show and hide them.
  const steps = isSpace ? changeEvents(scene.animations, liftStep) : flattenSteps(scene.animations);
  const animations = changeEvents(steps, (event) => (Array.isArray(event.targets) && ["show", "hide"].includes(event.action)
    ? {...event, targets: event.targets.map((target) => renameMap.get(target) ?? target)} : event));
  return {data: {...data, ...(data.shapes === undefined ? {} : {shapes}), ...(isOldSize ? {start_matrix: startMatrix} : {})}, animations};
}

// tool -> the box that holds its kind, the kind it is while the box is empty, and how its content reads in another kind
const KIND_CARRIERS = {
  clock: {kindKey: "mode", carry: carryClock},
  gauge: {kindKey: "kind", carry: carryGauge},
  transform_plane: {kindKey: "dimension", unsetKind: "2d", carry: carryPlane},
};

// Give me the scene with its content in the kind `data` asks for, or null when the tool has no such change or the kind stays.
export function carryKind(entry, scene, data) {
  const carrier = KIND_CARRIERS[entry.name];
  if (!carrier || !scene.data || !data) {
    return null;
  }
  const [oldKind, newKind] = [scene.data, data].map((content) => content[carrier.kindKey] ?? carrier.unsetKind);
  if (oldKind === undefined || newKind === undefined || oldKind === newKind) {
    return null;
  }
  return {...scene, ...carrier.carry(scene, data, oldKind, newKind)};
}

// ---- a content that is filled in one of two ways: a client with its server, or several parties and their messages ----

const MOST_EXCHANGES = 2;           // the request_response contract: a client and a server have at most two requests

function writeParties({client, server, exchanges}) {
  return {parties: [{id: "client", label: client.label}, {id: "server", label: server.label}],
          messages: exchanges.map((exchange) => ({...exchange, from: "client", to: "server"}))};
}

function writeClientAndServer({parties, messages}) {
  const [client, server] = parties;
  const exchanges = messages.filter((message) => message.from === client.id && message.to === server.id).slice(0, MOST_EXCHANGES)
    .map(({from, to, ...message}) => ({...message, response: message.response ?? {status: 200, text: "OK"}}));
  return exchanges.length === 0 ? null : {client: {label: client.label}, server: {label: server.label}, exchanges};
}

const KEY_GROUP_CARRIERS = {"parties,messages": {needs: ["client", "server", "exchanges"], write: writeParties},
                            "client,server,exchanges": {needs: ["parties", "messages"], write: writeClientAndServer}};

// Give me the boxes `keyList` of a content filled from the boxes of its other way, or null when there is nothing to carry over.
export function carryKeyGroup(record, keyList) {
  const carrier = KEY_GROUP_CARRIERS[keyList.join(",")];
  const isWhole = carrier && carrier.needs.every((key) => record[key] !== undefined);
  return isWhole ? carrier.write(record) : null;
}
