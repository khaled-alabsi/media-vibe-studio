// What a scene says, carried over when its tool is changed to another look of the same job: the names and numbers are read
// out of the old tool's data and written into the new tool's. Tools of different jobs carry nothing.

// the numbered items of a tree, however deep, as {label, note, children}
const readBranches = (node) => (node.children || []).map((child) => ({label: child.label, children: readBranches(child)}));

const readSides = (data) => ({stake: data.stake,
                             items: data.sides.map((side) => ({label: side.name, note: side.note, value: side.score, of: side.score_of}))});

const readTalk = (data) => ({speakers: data.characters, items: data.lines});

// Two score tools hold rows of one value per contender: {text, size}, the size a bar's length is measured by.
const STATE_SIZES = {full: 1, partly: 0.5, broken: 0};

const readDuel = (data) => ({names: [data.left.name, data.right.name], items: data.rows.map((row) => ({
  label: row.label,
  cells: ["left", "right"].map((side) => ({
    text: row[`${side}_text`] ?? String(row[`${side}_value`] ?? row[`${side}_state`] ?? "-"),
    size: row[`${side}_value`] ?? STATE_SIZES[row[`${side}_state`]] ?? 0,
  })),
}))});

const readScoreScreen = (data) => ({names: data.players.map((player) => player.name), items: data.rows.map((row) => ({
  label: row.label,
  cells: row.values.map((value) => ({text: value.text, size: value.fill ?? 0})),
}))});

// A duel's two numbers of a row: those its two words start with, else the bar shares as percentages.
function readNumbers(cells) {
  const written = cells.map((cell) => Number.parseFloat(cell.text));
  return written.every(Number.isFinite) ? written : cells.map((cell) => Math.round(cell.size * 100));
}

function writeDuel(entry, {names, items}) {
  const example = entry.example.data;
  const rows = writeList(entry, "rows", example.rows, items, (item) => {
    const [left, right] = item.cells;
    const [leftValue, rightValue] = readNumbers([left, right]);
    return {label: item.label, left_value: leftValue, right_value: rightValue, left_text: left.text, right_text: right.text};
  });
  const sides = {left: {...example.left, name: names[0]}, right: {...example.right, name: names[1]}};
  return {data: {...sides, rows}, events: [[{action: "show"}, {action: "reveal", targets: rows.map((row) => row.id)}]]};
}

function writeScoreScreen(entry, {names, items}) {
  const players = writeList(entry, "players", entry.example.data.players, names, (name) => ({name}));
  const rows = writeList(entry, "rows", entry.example.data.rows, items, (item) => {
    const cells = item.cells.slice(0, players.length);
    const most = Math.max(...cells.map((cell) => cell.size));
    return {label: item.label,
            values: cells.map((cell) => ({text: cell.text, fill: most > 0 ? Math.round(100 * cell.size / most) / 100 : 0}))};
  });
  return {data: {players, rows}, events: showAll([...players, ...rows].map((one) => one.id))};
}

// A compare tool holds each side once, a score tool rows of one value per side. Between them go the names, the heading
// (a score tool's first row's name) and that row's two values: as scores where both are whole numbers a score takes,
// and always as the sides' notes.
const MOST_SCORE = 30;      // the compare tools' own limit on a score
const ROW_LABEL_CHARS = 22;
const ROW_TEXT_CHARS = 14;

function sidesFromRows({names, items}) {
  const row = items[0];
  const cells = row ? row.cells.slice(0, 2) : [];
  const isScore = cells.length === 2 && cells.every((cell) => Number.isInteger(cell.size) && cell.size >= 0 && cell.size <= MOST_SCORE);
  const outOf = cells.map((cell) => Number(/\d+\s*(?:of|\/)\s*(\d+)/.exec(cell.text)?.[1])).find(Number.isInteger);
  const most = Math.min(MOST_SCORE, Math.max(outOf ?? 0, ...cells.map((cell) => cell.size)));
  return {stake: row?.label, items: names.slice(0, 2).map((name, at) => ({
    label: name,
    note: cells[at] && cells[at].text !== "-" ? cells[at].text : undefined,
    ...(isScore ? {value: cells[at].size, of: most} : {}),
  }))};
}

function rowsFromSides({stake, items}) {
  const sides = items.slice(0, 2);
  const writeText = (side) => {
    const text = side.value === undefined ? side.note ?? "" : side.of ? `${side.value} of ${side.of}` : String(side.value);
    return text.length <= ROW_TEXT_CHARS ? text : "";
  };
  return {names: sides.map((side) => side.label), items: [{
    label: stake && stake.length <= ROW_LABEL_CHARS ? stake : "Score",
    cells: sides.map((side) => ({text: writeText(side), size: side.value ?? 0})),
  }]};
}

const BETWEEN_JOBS = {"scores>compare": sidesFromRows, "compare>scores": rowsFromSides};

// tool -> its job and how its words are read
const READERS = {
  dialogue: ["talk", readTalk],
  retro_dialogue: ["talk", readTalk],
  duel_rows: ["scores", readDuel],
  score_screen: ["scores", readScoreScreen],
  pie: ["chart", (data) => ({items: data.slices.map((slice) => ({label: slice.label, value: slice.value}))})],
  funnel: ["chart", (data) => ({items: data.levels.map((level) => ({label: level.name, value: level.value}))})],
  flowchart: ["steps", (data) => ({items: data.nodes.map((node) => ({label: node.label}))})],
  state_machine: ["steps", (data) => ({items: data.states.map((state) => ({label: state.label}))})],
  process_path: ["steps", (data) => ({items: data.steps.map((step) => ({label: step.title, note: step.note}))})],
  board_path: ["steps", (data) => ({items: data.stops.map((stop) => ({label: stop.label, note: stop.note}))})],
  cycle: ["steps", (data) => ({items: data.stages.map((stage) => ({label: stage.name}))})],
  versus: ["compare", readSides],
  face_off: ["compare", readSides],
  lineup: ["compare", readSides],
  tree: ["tree", (data) => ({heading: data.root.label, items: readBranches(data.root)})],
  mind_map: ["tree", (data) => ({heading: data.centre.label, items: readBranches(data.centre)})],
  breakdown: ["tree", (data) => ({heading: data.whole.title, items: data.parts.map((part) => ({
    label: part.title, note: part.note, children: (part.points || []).map((point) => ({label: point, children: []})),
  }))})],
  chapter: ["section", (data) => ({kicker: data.label, heading: data.title, sub: data.subtitle, items: []})],
  split_title: ["section", (data) => ({kicker: data.part, heading: data.title, sub: data.line, items: []})],
};

const withoutEmpty = (record) => Object.fromEntries(Object.entries(record).filter(([, value]) => value !== undefined && value !== ""));

// Give me the new tool's list: one entry per item, as many as the tool takes, the example's ids kept at their places so
// that its actions still name them. A tool that takes at least more items than were written is filled from its example.
function writeList(entry, key, exampleList, items, makeFields) {
  const limits = entry.dataSchema?.properties?.[key] || {};
  const written = items.slice(0, limits.maxItems ?? items.length)
    .map((item, at) => withoutEmpty({id: exampleList[at]?.id ?? `item-${at + 1}`, ...makeFields(item, exampleList[at] || exampleList[0])}));
  return [...written, ...exampleList.slice(written.length, limits.minItems ?? written.length)];
}

// Give me the example's actions fitted to the new list: nothing names an entry that is gone, and an added entry comes in with
// the last one of the example.
function fitEvents(eventsByAnimation, exampleList, list, droppedList) {
  const keptSet = new Set(list.map((one) => one.id));
  const goneSet = new Set([...exampleList, ...droppedList].map((one) => one.id).filter((id) => !keptSet.has(id)));
  const lastId = exampleList[exampleList.length - 1]?.id;
  const addedList = list.slice(exampleList.length).map((one) => one.id);
  return eventsByAnimation.map((events) => events.flatMap((event) => {
    if (!Array.isArray(event.targets) || event.targets.length === 0) {
      return [event];
    }
    const targets = event.targets.filter((target) => !goneSet.has(target));
    if (event.action === "show" && targets.includes(lastId)) {
      targets.push(...addedList);
    }
    return targets.length > 0 ? [{...event, targets}] : [];
  }));
}

const showAll = (targets) => [[{action: "show", targets}]];

// Boxes joined one after another: the nodes, their joins and the one action that shows them all.
function writeChain(entry, key, items, makeFields, joinKey, join) {
  const list = writeList(entry, key, entry.example.data[key], items, makeFields);
  const joinList = list.slice(1).map((one, at) => ({from: list[at].id, to: one.id, ...join}));
  const targets = list.flatMap((one, at) => (at === 0 ? [one.id] : [`${list[at - 1].id}->${one.id}`, one.id]));
  return {data: {[key]: list, [joinKey]: joinList}, events: showAll(targets)};
}

// A tree's branches with an id each, and every id in the order they are drawn.
function writeBranches(items, prefix, idList) {
  return items.map((item, at) => {
    const id = `${prefix}-${at + 1}`;
    idList.push(id);
    const children = item.children?.length ? writeBranches(item.children, id, idList) : [];
    return {id, label: item.label, ...(children.length ? {children} : {})};
  });
}

function writeRooted(key, {heading, items}) {
  const idList = ["top"];
  const root = {id: "top", label: heading, children: writeBranches(items, "part", idList)};
  return {data: {[key]: root}, events: showAll(idList)};
}

// Two who talk: each keeps the id its lines name and takes the new tool's own way of standing or looking from the example's
// speaker at its place. Every line comes with an animation of its own, after the one that brings the speakers in.
function writeTalk(entry, {speakers, items}) {
  const example = entry.example.data;
  const limits = entry.dataSchema?.properties || {};
  const written = speakers.slice(0, limits.characters?.maxItems ?? speakers.length).map((speaker, at) => {
    const {id, name, ...ownWay} = example.characters[at] || example.characters[0];
    return {...ownWay, id: speaker.id, name: speaker.name};
  });
  const characters = [...written, ...example.characters.slice(written.length, limits.characters?.minItems ?? written.length)];
  const lines = items.filter((line) => written.some((one) => one.id === line.by))
    .slice(0, limits.lines?.maxItems ?? items.length).map((line) => ({id: line.id, by: line.by, text: line.text}));
  const events = [[{action: "enter", targets: characters.map((one) => one.id)}],
                  ...lines.map((line) => [{action: "say", targets: [line.id]}])];
  return {data: {characters, lines}, events};
}

// a list tool: the words go into `key`, the example's actions are fitted to them
const listWriter = (key, makeFields, more = () => ({})) => (entry, content, eventsByAnimation) => {
  const list = writeList(entry, key, entry.example.data[key], content.items, makeFields);
  const events = fitEvents(eventsByAnimation, entry.example.data[key], list, entry.example.data.branches || []);   // no side paths are written
  return {data: {[key]: list, ...withoutEmpty(more(content))}, events};
};

const sideWriter = (makeFields) => listWriter("sides", makeFields, ({stake}) => ({stake}));

const makeScoredSide = (item, example) => ({name: item.label, note: item.note, score: item.value,
                                            score_of: item.value === undefined ? undefined
                                              : item.of ?? Math.max(example.score_of ?? 0, item.value)});

const WRITERS = {
  dialogue: writeTalk,
  retro_dialogue: writeTalk,
  duel_rows: writeDuel,
  score_screen: writeScoreScreen,
  pie: listWriter("slices", (item, example) => ({label: item.label, value: item.value ?? example.value})),
  funnel: listWriter("levels", (item, example) => ({name: item.label, value: item.value ?? example.value})),
  process_path: listWriter("steps", (item) => ({title: item.label, note: item.note})),
  board_path: listWriter("stops", (item) => ({label: item.label, note: item.note}), () => ({})),
  cycle: listWriter("stages", (item) => ({name: item.label})),
  versus: sideWriter((item) => ({name: item.label, note: item.note})),
  face_off: sideWriter(makeScoredSide),
  lineup: sideWriter(makeScoredSide),
  flowchart: (entry, {items}) => writeChain(entry, "nodes", items, (item) => ({label: item.label}), "edges", {}),
  state_machine: (entry, {items}) => writeChain(entry, "states", items, (item) => ({label: item.label}), "transitions", {event: "next"}),
  tree: (entry, content) => writeRooted("root", content),
  mind_map: (entry, content) => writeRooted("centre", content),
  breakdown: (entry, {heading, items}) => {
    const parts = writeList(entry, "parts", entry.example.data.parts, items,
                            (item) => ({title: item.label, note: item.note, points: item.children?.map((child) => child.label).slice(0, 3)}));
    return {data: {whole: {id: entry.example.data.whole.id, title: heading}, parts},
            events: showAll([entry.example.data.whole.id, ...parts.map((part) => part.id)])};
  },
  chapter: (entry, {kicker, heading, sub}, events) => ({data: withoutEmpty({label: kicker, title: heading, subtitle: sub}), events}),
  split_title: (entry, {kicker, heading, sub}, events) => ({data: withoutEmpty({part: kicker, title: heading, line: sub}), events}),
};

// the example's content, which the person never wrote: not kept beside the carried words. What is not named here is a
// setting of the look (or board_path's pieces, which its actions move) and is kept.
const EXAMPLE_CONTENT = new Set(["slices", "levels", "nodes", "edges", "states", "transitions", "steps", "branches", "stops", "stages",
                                 "sides", "root", "centre", "whole", "parts", "label", "title", "subtitle", "part", "line", "stake",
                                 "banner", "value_suffix", "characters", "lines", "badges", "players", "rows", "left", "right"]);

// Give me {data, eventsByAnimation} of the scene drawn with `entry`, holding the scene's own names and numbers, or null when
// the two tools do not do the same job, nor jobs that pass their words over (BETWEEN_JOBS). `exampleData` and `eventsByAnimation` are the new tool's own, whose settings are kept.
export function carryContent(scene, entry, exampleData, eventsByAnimation) {
  const from = READERS[scene.template];
  const to = READERS[entry.name];
  const bridge = from && to && from[0] !== to[0] ? BETWEEN_JOBS[`${from[0]}>${to[0]}`] : undefined;
  if (!from || !to || (from[0] !== to[0] && !bridge) || scene.template === entry.name) {
    return null;
  }
  const content = from[1](scene.data);
  const written = WRITERS[entry.name](entry, bridge ? bridge(content) : content, eventsByAnimation);
  const settings = Object.fromEntries(Object.entries(exampleData).filter(([key]) => !EXAMPLE_CONTENT.has(key)));
  return {data: {...settings, ...written.data}, eventsByAnimation: written.events};
}
