// How the content of the tools of things is read and written, so a scene keeps its names and numbers when it takes another look of the same job:
// what a computer holds, recordings, places on earth, bars, amounts that flow, tables, lists, a road with stops and a talk between hosts. Each look is
// {job, read(data, scene), write(entry, content), settings}, as `look_photos.js` says.
import {placeOneByOne, withoutEmpty, writeItems} from "./look_lists.js";
import {stripMoodTags} from "./mood_tags.js";

const NEW_WORDS = "New";
const listLimits = (entry, key) => entry.dataSchema.properties[key];
const showAll = (targets) => [[{action: "show", targets}]];

// ---- what a computer holds: {name, blocks: [{id, label, kind, gb}], items: [{id, label, kind, place: [{block, gb}]}]} ----

const CARD = "card";
const RAM = "ram";
const DISK = "disk";
const USED = "used";                             // what the system itself takes
const DISK_ICON = "💽";                          // the icon of the disk in hardware_stack's own example
const ONE_BAR_GB = 200;                          // a disk past this is one bar, not a cell for each unit

const findBlockKind = (icon) => ({gpu: CARD, ram: RAM})[icon] ?? DISK;
const sumPlaces = (part) => part.place.reduce((total, one) => total + one.gb, 0);
const roundGb = (gb) => Math.round(gb * 10) / 10;

// Give me the parts that still sit in one of the blocks, each with the places that are left.
const keepPlaced = (items, blocks) => items.map((item) => ({...item, place: item.place.filter((one) => blocks.some((block) => block.id === one.block))}))
  .filter((item) => item.place.length > 0);

function readStack(data) {
  const usedList = data.blocks.filter((block) => block.used_gb).map((block) => (
    {id: `used-${block.id}`, label: block.used_label || "System", kind: USED, place: [{block: block.id, gb: block.used_gb}]}));
  const partList = data.parts.map((part) => ({id: part.id, label: part.title, kind: part.kind,
                                              place: part.place.filter((one) => one.gb !== undefined).map((one) => ({block: one.block, gb: one.gb}))}))
    .filter((part) => part.place.length > 0);
  return {name: partList.find((part) => part.kind === "model")?.label,
          blocks: data.blocks.map((block) => ({id: block.id, label: block.title, kind: findBlockKind(block.icon), gb: block.gb})), items: [...partList, ...usedList]};
}

const readPlacedParts = (part) => ({id: part.id, label: part.title, kind: part.kind ?? "model", place: part.place.map((one) => ({block: one.block, gb: one.gb}))});
const readMachine = (data) => ({name: data.model.title, blocks: data.blocks.map((block) => ({id: block.id, label: block.title, kind: block.kind, gb: block.gb})),
                                items: data.parts?.map(readPlacedParts) ?? []});

const fillOneByOne = (parts, items, opening) => placeOneByOne(parts, items, (part) => [{action: "fill", targets: [part.id]}], {opening, isAfterOpening: true});

const COMPUTER = {
  hardware_stack: {
    read: readStack,
    write: (entry, content) => {
      const blockList = content.blocks.filter((block) => block.gb !== undefined);
      const items = keepPlaced(content.items.filter((item) => item.kind !== USED), blockList);
      if (blockList.length < listLimits(entry, "blocks").minItems || items.length === 0) {
        return null;
      }
      const usedOf = (block) => content.items.find((item) => item.kind === USED && item.place[0]?.block === block.id);
      const blocks = blockList.map((block) => withoutEmpty({
        id: block.id, title: block.label, icon: {[CARD]: "gpu", [RAM]: "ram"}[block.kind] ?? DISK_ICON, gb: block.gb,
        bar: block.gb > ONE_BAR_GB || undefined, used_gb: usedOf(block)?.place[0].gb, used_label: usedOf(block)?.label}));
      const parts = writeItems(listLimits(entry, "parts"), items, (item) => ({title: item.label, kind: item.kind, place: item.place}));
      return {data: {blocks, parts}, events: fillOneByOne(parts, items, showAll(blocks.map((block) => block.id)))};
    },
    settings: ["unit_gb"],
  },
  pc_build: {
    read: readMachine,
    write: (entry, content) => {
      const blockList = content.blocks.filter((block) => [CARD, RAM].includes(block.kind) && block.gb !== undefined);
      const items = keepPlaced(content.items, blockList);
      if (blockList.length === 0) {
        return null;
      }
      const parts = writeItems(listLimits(entry, "parts"), items, (item) => ({title: item.label, kind: item.kind, place: item.place}));
      return {data: {model: {id: "the-model", title: content.name || NEW_WORDS}, blocks: blockList.map(({id, label, kind, gb}) => ({id, title: label, kind, gb})), parts},
              events: fillOneByOne(parts, items, [[{action: "show"}]])};
    },
  },
  laptop_xray: {
    read: readMachine,
    write: (entry, content) => {
      const blockList = content.blocks.filter((block) => block.kind !== DISK);
      const items = keepPlaced(content.items.filter((item) => item.kind !== USED), blockList);
      if (blockList.length === 0 || items.length === 0) {
        return null;
      }
      const parts = writeItems(listLimits(entry, "parts"), items, (item) => ({title: item.label, place: item.place}));
      const blocks = blockList.map(({id, label, kind, gb}) => withoutEmpty({id, title: label, kind, gb}));
      return {data: {model: {title: content.name || NEW_WORDS, gb: roundGb(items.reduce((total, item) => total + sumPlaces(item), 0))}, blocks, parts},
              events: fillOneByOne(parts, items, showAll([...blocks.map((block) => block.id), "model"]))};
    },
  },
};

// ---- recordings: {heading, items: [{id, label, src, clip_start, speed}]} ----

const readClip = ({src, clip_start: start, speed}) => ({src, clip_start: start, speed});
const nameScene = (scene) => (scene.titleIsDefault ? undefined : scene.title);
const isRecording = (item) => /\.(mp4|mov|webm|m4v)$/i.test(item.src ?? "") || !item.src;      // screen_recording takes a picture too

const RECORDING = {
  screen_recording: {
    read: (data, scene) => ({heading: nameScene(scene), items: [{id: "recording", label: nameScene(scene), ...readClip(data)}]}),
    write: (entry, {items}) => ({data: withoutEmpty(readClip(items[0])), events: [[{action: "play"}]]}),
    settings: ["layout", "text_size"],
  },
  arcade_machine: {
    read: (data) => ({heading: data.marquee, items: data.games.map((game) => ({id: game.id, label: game.name, ...readClip(game)}))}),
    write: (entry, {heading, items}) => {
      const clipList = items.filter(isRecording);
      if (clipList.length === 0) {
        return null;
      }
      const games = writeItems(listLimits(entry, "games"), clipList, (item) => ({name: item.label || NEW_WORDS, ...readClip(item)}));
      return {data: {marquee: heading || NEW_WORDS, games},
              events: placeOneByOne(games, clipList, (game, at) => [...(at > 0 ? [{action: "back"}] : []), {action: "select", targets: [game.id]}],
                                    {opening: [[{action: "show"}]], isAfterOpening: true})};
    },
    settings: ["colour", "camera", "text_size"],
  },
  game_cabinet: {
    read: (data) => ({heading: data.name, items: [{id: "desktop", label: data.name, ...readClip(data.desktop)},
                                                  ...(data.phone ? [{id: "phone", label: `${data.name} on a phone`, ...readClip(data.phone)}] : [])]}),
    write: (entry, {items}) => {
      const clip = items.find(isRecording);
      return clip ? {data: {name: clip.label || NEW_WORDS, desktop: withoutEmpty(readClip(clip))},
                     events: [[{action: "show", targets: ["cabinet"]}, {action: "play", targets: ["desktop"]}]]} : null;
    },
    settings: ["look", "colour", "text_size"],
  },
};

// ---- places on earth: {items: [{id, label, lon, lat}], ways: [{id, from, to}]} ----

const FIRST_GROUND_KM = 100;                     // how much ground a picture from space shows until the person says it: about a city and its land

const readPlaces = (wayKey) => (data) => ({items: data.places.map(({id, label, lon, lat}) => ({id, label, lon, lat})),
                                           ways: (data[wayKey] || []).map(({id, from, to}) => ({id, from, to}))});

function writePlaces(wayKey, wayAction, more = () => ({})) {
  return (entry, {items, ways}) => {
    const places = writeItems(listLimits(entry, "places"), items, ({label, lon, lat}) => ({label, lon, lat}));
    const isKept = (id) => places.some((place) => place.id === id);
    const wayList = ways.filter((way) => isKept(way.from) && isKept(way.to)).slice(0, listLimits(entry, wayKey).maxItems);
    const events = [[{action: "mark", targets: places.map((place) => place.id)}], ...(wayList.length ? [[{action: wayAction, targets: wayList.map((way) => way.id)}]] : [])];
    return {data: {places, ...(wayList.length ? {[wayKey]: wayList} : {}), ...more(places[0])}, events};
  };
}

const PLACES = {
  map: {read: readPlaces("routes"), write: writePlaces("routes", "route")},
  globe: {read: readPlaces("arcs"), write: writePlaces("arcs", "arc", (place) => ({start_lon: place.lon, start_lat: place.lat}))},
  place_dive: {
    read: (data) => ({items: [{id: "place", label: data.name, lon: data.lon, lat: data.lat}], ways: []}),
    write: (entry, {items: [place]}) => ({data: {name: place.label, lat: place.lat, lon: place.lon, pictures: [{id: "from-space", src: "", width_km: FIRST_GROUND_KM}]},
                                          events: [[{action: "country", targets: []}], [{action: "zoom", targets: ["from-space"]}, {action: "name", targets: []}]]}),
  },
};

// ---- bars: {items: [{id, label, values}], groups: [{label, unit}]}: a bar has one value in each group (a measure, or a period of time) ----

const readBiggest = (value) => (Array.isArray(value) ? value[value.length - 1] : value);

// Give me `count` places spread over a list of `length`, the first and the last among them.
const spreadPlaces = (length, count) => (length <= count ? [...Array(length).keys()] : [...Array(count).keys()].map((at) => Math.round(at * (length - 1) / (count - 1))));

const BARS = {
  bar_panels: {
    read: (data) => ({groups: data.series.map((one) => ({label: one.title, unit: one.unit})),
                      items: data.cases.map((one) => ({id: one.id, label: one.title, values: one.values.map(readBiggest)}))}),
    write: (entry, {groups, items}) => {
      const placeList = spreadPlaces(groups.length, listLimits(entry, "series").maxItems);
      const colourList = entry.example.data.series.map((one) => one.colour);
      const lastGroup = groups.length - 1;
      const fullList = items.filter((item) => placeList.every((place) => item.values[place] >= 0));
      const limits = listLimits(entry, "cases");
      if (fullList.length < limits.minItems) {
        return null;
      }
      const largestList = fullList.length > limits.maxItems ? [...fullList].sort((one, other) => other.values[lastGroup] - one.values[lastGroup]).slice(0, limits.maxItems) : fullList;
      const cases = writeItems(limits, largestList, (item) => ({title: item.label, values: placeList.map((place) => item.values[place])}));
      const series = placeList.map((place, at) => withoutEmpty({id: `measure-${at + 1}`, title: groups[place].label, unit: groups[place].unit,
                                                                scale: groups[place].isPeriod ? "same" : undefined, colour: colourList[at % colourList.length]}));
      return {data: {series, cases}, events: showAll(cases.map((one) => one.id))};
    },
  },
  racing_bars: {
    read: (data) => ({groups: data.periods.map((period) => ({label: String(period.label), unit: data.unit?.trim(), isPeriod: true})),
                      items: data.items.map((item) => ({id: item.id, label: item.name, values: data.periods.map((period) => period.values[item.id])}))}),
    write: (entry, {groups, items}) => {
      const list = writeItems(listLimits(entry, "items"), items, (item) => ({name: item.label}));
      const unitList = [...new Set(groups.map((group) => group.unit || ""))];
      const isOneShortUnit = unitList.length === 1 && unitList[0] !== "" && unitList[0].length < listLimits(entry, "unit").maxLength;
      const periods = groups.map((group, place) => ({label: group.label, values: Object.fromEntries(list.map((one, at) => [one.id, items[at].values[place]])
        .filter(([, value]) => value !== undefined))}));
      return {data: {items: list, periods, ...(isOneShortUnit ? {unit: ` ${unitList[0]}`} : {})}, events: [[{action: "show"}], [{action: "play"}]]};
    },
    settings: ["text_size"],
  },
};

// ---- amounts that flow: the chart's items {label, value}, read off the main way through the flow; `isShare` items are parts of one whole ----

const DROPPED_ID = "dropped";      // the box a funnel's flow gets for what does not go on to the next step

// Give me the way from the largest start to an end, along the largest link of each thing. What drops out on the way is no step of it.
function readMainWay({nodes, links, unit}) {
  const data = {nodes: nodes.filter((node) => node.id !== DROPPED_ID), links: links.filter((link) => link.to !== DROPPED_ID)};
  const sumOf = (id, side) => links.filter((link) => link[side] === id).reduce((total, link) => total + link.value, 0);
  const startList = data.nodes.filter((node) => sumOf(node.id, "to") === 0).sort((one, other) => sumOf(other.id, "from") - sumOf(one.id, "from"));
  const way = [];
  let node = startList[0] ?? data.nodes[0];
  let value = sumOf(node.id, "from");
  while (node && !way.some((one) => one.id === node.id)) {
    way.push({id: node.id, label: node.name, value});
    const next = data.links.filter((link) => link.from === way[way.length - 1].id).sort((one, other) => other.value - one.value)[0];
    node = next && data.nodes.find((one) => one.id === next.to);
    value = next?.value;
  }
  return {items: way, unit, skippedNames: data.nodes.filter((node) => !way.some((one) => one.id === node.id)).map((node) => node.name)};
}

function writeFlow(entry, content) {
  const items = content.items.filter((item) => item.value > 0);
  if (items.length < 2) {
    return null;
  }
  const isShrinking = items.every((item, at) => at === 0 || item.value <= items[at - 1].value);
  const isOneWhole = content.isShare || !isShrinking;
  const limits = {...listLimits(entry, "nodes"), maxItems: listLimits(entry, "nodes").maxItems - 1};
  const list = writeItems(limits, items, (item) => ({name: item.label}));
  // what does not go on to the next step flows into a box of its own, so each step is as large as its number
  const dropList = isOneWhole ? [] : list.slice(1).map((_, at) => ({from: list[at].id, to: DROPPED_ID, value: items[at].value - items[at + 1].value})).filter((link) => link.value > 0);
  const nodes = isOneWhole ? [{id: "whole", name: "All"}, ...list] : dropList.length > 0 ? [...list, {id: DROPPED_ID, name: "Dropped out", style: "muted"}] : list;
  const links = isOneWhole ? list.map((node, at) => ({from: "whole", to: node.id, value: items[at].value}))
    : [...list.slice(1).map((node, at) => ({from: list[at].id, to: node.id, value: items[at + 1].value})), ...dropList];
  const unit = content.unit?.trim();
  const isUnitShort = Boolean(unit) && unit.length <= listLimits(entry, "unit").maxLength;
  return {data: {nodes, links, ...(isUnitShort ? {unit} : {})}, events: [[{action: "show"}], [{action: "flow"}]]};
}

const FLOWS = {sankey: {read: readMainWay, write: writeFlow, settings: ["flow_colour", "flow_strength", "text_size"]}};

// ---- a table: {corner, columns, items: [{id, label, cells}]} ----

const readNumber = (text) => {
  const found = /^\s*[^\d-]{0,2}(-?\d[\d,]*(?:\.\d+)?)/.exec(String(text));      // "13", "36.2 t/s", "€ 1,200"
  return found ? Number(found[1].replaceAll(",", "")) : NaN;
};

const TABLES = {
  results_table: {
    read: (data) => ({corner: data.columns[0], columns: data.columns.slice(1), items: data.rows.map((row) => ({id: row.id, label: row.cells[0], cells: row.cells.slice(1)}))}),
    write: (entry, content) => {
      const columnLimit = listLimits(entry, "columns").maxItems - 1;
      const rows = writeItems(listLimits(entry, "rows"), content.items, (item) => ({cells: [item.label, ...item.cells.slice(0, columnLimit).map(String)]}));
      return {data: {columns: [content.corner || "Name", ...content.columns.slice(0, columnLimit)], rows}, events: [[{action: "show"}]],
              skippedCount: Math.max(0, content.columns.length - columnLimit)};
    },
    settings: ["text_size"],
  },
  heat_map: {
    read: (data) => ({columns: data.columns, items: data.rows.map((label, at) => ({id: `row-${at + 1}`, label, cells: data.values[at].map((value) => `${value}${data.unit ?? ""}`)}))}),
    write: (entry, content) => {
      const values = content.items.map((item) => content.columns.map((_, at) => readNumber(item.cells[at] ?? "")));
      return values.flat().some(Number.isNaN) ? null      // words have no colour on a scale
        : {data: {rows: content.items.map((item) => item.label), columns: content.columns, values}, events: [[{action: "show"}]]};
    },
    settings: ["show_values", "text_size"],
  },
};

// ---- a list of values ----

const readValues = (data) => ({items: data.values.map((value) => ({value}))});
const writeValues = (entry, {items}) => (items.length === 0 ? null
  : {data: {values: items.slice(0, listLimits(entry, "values").maxItems).map((item) => item.value)}, events: [[{action: "show"}]]});

const LISTS = {
  data_structure: {read: readValues, write: (entry, content) => ({data: {kind: "array", ...writeValues(entry, content).data}, events: [[{action: "show"}]]}), settings: ["show_indexes", "text_size"]},
  linked_list: {read: readValues, write: writeValues, settings: ["show_null", "text_size"]},
};

// ---- a road with stops: the steps {label, note} of the flowchart and its kind ----

const ROADS = {
  agenda: {
    read: (data) => ({items: data.stops.map((stop, at) => ({id: at + 1, label: stop.label}))}),      // the actions name a stop by its number
    write: (entry, {items}) => {
      const {minItems, maxItems} = listLimits(entry, "stops");
      const stops = items.slice(0, maxItems).map((item) => ({label: item.label}));
      return stops.length < minItems ? null
        : {data: {stops}, events: placeOneByOne(stops, items, (_, at) => [...(at === 0 ? [{action: "show"}] : []), {action: "light", targets: [at + 1]}])};
    },
    settings: ["look"],
  },
  board_path: {
    read: (data) => ({items: data.stops.map((stop) => ({id: stop.id, label: stop.label, note: stop.note}))}),
    write: (entry, {items}) => {
      const limits = listLimits(entry, "stops");
      if (items.length < limits.minItems) {
        return null;
      }
      const stops = writeItems(limits, items, (item) => ({label: item.label, note: item.note}));
      return {data: {stops, pieces: [{id: "marker", name: "Here"}]},
              events: placeOneByOne(stops, items, (stop, at) => [at === 0 ? {action: "show"} : {action: "move", targets: ["marker", stop.id]}])};
    },
    settings: ["text_size"],
  },
};

// ---- a talk between the studio's hosts ----

const HOST_NAMES = {ada: "Ada", milo: "Milo", bit: "Bit", byte: "Byte", vex: "Vex", nova: "Nova", pixel: "Pixel"};

const TALK = {
  hosts: {
    read: (data, scene) => ({
      speakers: data.cast.map((id) => ({id, name: HOST_NAMES[id]})),
      items: scene.animations.map((animation, at) => ({id: `line-${at + 1}`, by: (data.steps || []).find((step) => step.animation === at + 1)?.who ?? data.cast[at % data.cast.length],
                                                       text: stripMoodTags(animation.words).trim()})).filter((line) => line.text !== ""),
    }),
    write: (entry, {speakers, items}) => {
      const hostList = Object.keys(HOST_NAMES);
      const nameList = speakers.slice(0, listLimits(entry, "cast").maxItems).map((speaker) => speaker.name.toLowerCase());
      const isOwnCast = nameList.every((name) => hostList.includes(name)) && new Set(nameList).size === nameList.length;
      const cast = isOwnCast ? nameList : hostList.slice(0, nameList.length);
      const hostOf = (line) => cast[speakers.findIndex((speaker) => speaker.id === line.by)];
      const lineList = items.filter(hostOf);
      const steps = lineList.map((line, at) => ({animation: at + 1, who: hostOf(line), move: "talk", look: "camera"}));
      return {data: {cast, steps}, events: [[{action: "show"}], ...lineList.slice(1).map(() => [])]};
    },
    settings: ["studio_look"],
  },
};

// ---- a title card of phrases ----

const TITLES = {
  kinetic_text: {
    read: (data) => {
      const [heading, sub] = data.phrases.map((phrase) => phrase.text.replaceAll("*", ""));      // the stars mark a word's weight
      return {heading, sub, items: []};
    },
    write: (entry, {kicker, heading, sub}) => {
      const phrases = [kicker, heading, sub].filter(Boolean).map((text, at) => ({id: `p${at + 1}`, text}));
      return {data: {phrases}, events: phrases.map((phrase) => [{action: "say", targets: [phrase.id]}])};
    },
  },
};

const withJob = (job, lookDict) => Object.fromEntries(Object.entries(lookDict).map(([name, look]) => [name, {job, settings: [], ...look}]));

export const THING_LOOKS = {
  ...withJob("computer", COMPUTER),
  ...withJob("recording", RECORDING),
  ...withJob("places", PLACES),
  ...withJob("bars", BARS),
  ...withJob("chart", FLOWS),
  ...withJob("table", TABLES),
  ...withJob("list", LISTS),
  ...withJob("steps", ROADS),
  ...withJob("talk", TALK),
  ...withJob("section", TITLES),
};
