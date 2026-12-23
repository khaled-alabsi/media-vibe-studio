// What a content says that cannot be: a part larger than the memory it sits in, a box that gives more than it gets, dots past the end of their
// axis. The picture would draw it with no word, so the form says it in red at the box, and the line under the picture says it too.

import {findLineRemedy, sayLine} from "./line_things.js";
import {EXAMPLE_PLACE, isExamplePicture} from "./place_names.js";

const SIZE_SLACK = 0.05;           // sizes are measured with one decimal, so parts may pass a block by the rounding of one

const isNumber = (value) => typeof value === "number" && Number.isFinite(value);
const writeNumber = (value) => (Math.round(value * 100) / 100).toLocaleString("en-US");
const sumOf = (numberList) => numberList.filter(isNumber).reduce((sum, number) => sum + number, 0);

// ---- memory: hardware_stack, pc_build, laptop_xray ----

function sayFullBlocks(data) {
  const placeList = (data.parts || []).flatMap((part, at) => (part?.place || []).map((place, spot) => ({...place, path: `parts.${at}.place.${spot}.gb`})));
  const faults = {};
  for (const block of data.blocks || []) {
    const held = placeList.filter((place) => place.block === block.id && isNumber(place.gb));
    const total = sumOf([block.used_gb, ...held.map((place) => place.gb)]);
    if (isNumber(block.gb) && held.length > 0 && total > block.gb + SIZE_SLACK) {
      const largest = held.reduce((most, place) => (place.gb >= most.gb ? place : most));      // the box to look at first: the share that takes the most
      faults[largest.path] =`${block.title || block.id} holds ${writeNumber(block.gb)} GB, and this makes ${writeNumber(total)} GB`;
    }
  }
  return faults;
}

function sayLaptop(data) {
  const faults = sayFullBlocks(data);
  const total = sumOf((data.parts || []).flatMap((part) => (part?.place || []).map((place) => place.gb)));
  if (isNumber(data.model?.gb) && total > data.model.gb + SIZE_SLACK) {
    faults["model.gb"] = `The parts add up to ${writeNumber(total)} GB, more than the file`;
  }
  (data.spills || []).forEach((spill, at) => {
    const part = (data.parts || []).find((one) => one.id === spill.part);
    const onCard = sumOf((part?.place || []).filter((place) => place.block === spill.from).map((place) => place.gb));
    if (part && isNumber(spill.gb) && spill.gb > onCard + SIZE_SLACK) {
      faults[`spills.${at}.gb`] = `Only ${writeNumber(onCard)} GB of ${part.title || part.id} are there to fall`;
    }
  });
  return faults;
}

// ---- flows and levels ----

function sayFlow(data) {
  const unit = data.unit ? ` ${data.unit}` : "";
  return Object.fromEntries((data.nodes || []).flatMap((node, at) => {
    const [given, got] = ["from", "to"].map((end) => sumOf((data.links || []).filter((link) => link[end] === node.id).map((link) => link.value)));
    return got > 0 && given > got + 1e-9 ? [[`nodes.${at}.name`, `${node.name} gives ${writeNumber(given)}${unit} and gets only ${writeNumber(got)}`]] : [];
  }));
}

function sayFunnel(data) {
  if (data.shape !== "funnel") {
    return {};
  }
  return Object.fromEntries((data.levels || []).flatMap((level, at) => {
    const above = data.levels[at - 1];
    return isNumber(above?.value) && isNumber(level.value) && level.value > above.value
      ? [[`levels.${at}.value`, `${level.name} is more than ${above.name} above it (${writeNumber(above.value)}), so the funnel gets wider there`]] : [];
  }));
}

// ---- a dial and axes ----

const AXIS_NAMES = {x_range: "horizontal", y_range: "vertical"};

// The value furthest past an end of the dial that an action sends the needle to, with the place of its animation; undefined when all are on it.
function findPastNeedle(data, animationList) {
  const sentList = animationList.flatMap((animation, place) => (animation.events || []).filter((event) => event.action === "set" && isNumber(event.targets?.[0]))
    .map((event) => ({place, value: event.targets[0], past: Math.max(event.targets[0] - data.max, data.min - event.targets[0])})));
  return sentList.filter(({past}) => past > 0).sort((one, other) => other.past - one.past)[0];
}

// ---- groups of counted dots ----

const MOST_COUNTED = 200;           // the most dots a chart draws

const sumGroups = (data) => sumOf((data.groups || []).map((group) => group?.count));

function sayCounted(data) {
  const sum = sumGroups(data);
  if (!isNumber(data.total) || sum <= data.total) {
    return {};
  }
  const firstTooMany = data.groups.findIndex((_, at) => sumOf(data.groups.slice(0, at + 1).map((group) => group?.count)) > data.total);
  return {[`groups.${firstTooMany}.count`]: `The groups count ${writeNumber(sum)}, and there are only ${writeNumber(data.total)} in all`};
}

// Give me the one press that makes such a content right, as {label, values: {path: value}}, or null where the person has to choose.
export function findRemedy(toolName, data, animationList = []) {
  if (toolName === "number_line" && data) {
    return findLineRemedy(data);
  }
  if (toolName === "unit_chart" && data && Object.keys(sayCounted(data)).length > 0) {
    const sum = sumGroups(data);
    return sum <= MOST_COUNTED ? {label: `Raise the number in all to ${writeNumber(sum)}`, values: {total: sum}} : null;
  }
  if (toolName !== "gauge" || data?.kind === "bars" || !isNumber(data?.max) || !isNumber(data?.min) || data.max <= data.min) {
    return null;
  }
  const {value} = findPastNeedle(data, animationList) ?? {};
  if (value === undefined) {
    return null;
  }
  return value > data.max ? {label: `Raise the highest value to ${writeNumber(value)}`, values: {max: value}}
    : {label: `Lower the lowest value to ${writeNumber(value)}`, values: {min: value}};
}

function sayGauge(data, animationList) {
  if (data.kind === "bars" || !isNumber(data.max) || !isNumber(data.min)) {
    return {};
  }
  if (data.max <= data.min) {
    return {max: `The highest value has to be more than the lowest, ${writeNumber(data.min)}`};
  }
  const faults = Object.fromEntries((data.zones || []).flatMap((zone, at) => (isNumber(zone.to) && zone.to > data.max
    ? [[`zones.${at}.to`, `Zone ${at + 1} ends at ${writeNumber(zone.to)}, past the end of the dial at ${writeNumber(data.max)}`]] : [])));
  const {place, value} = findPastNeedle(data, animationList) ?? {};
  if (value > data.max) {
    return {...faults, max: `The needle is sent to ${writeNumber(value)} in animation ${place + 1}, past the highest value, ${writeNumber(data.max)}`};
  }
  if (value < data.min) {
    return {...faults, min: `The needle is sent to ${writeNumber(value)} in animation ${place + 1}, below the lowest value, ${writeNumber(data.min)}`};
  }
  return faults;
}

const MOST_NAMED = 3;               // numbers named in one line; the rest is a count

function sayAxis(data, key, valueList) {
  const range = data[key];
  if (!Array.isArray(range) || !range.every(isNumber)) {
    return undefined;
  }
  if (range[0] >= range[1]) {
    return `The ${AXIS_NAMES[key]} axis needs its smaller number first`;
  }
  const outside = valueList.filter((value) => isNumber(value) && (value < range[0] || value > range[1]));
  const named = outside.slice(0, MOST_NAMED).map(writeNumber).join(", ");
  return outside.length === 0 ? undefined : `${outside.length} ${outside.length === 1 ? "point lies" : "points lie"} outside the ${AXIS_NAMES[key]} axis: ${named}${outside.length > MOST_NAMED ? " …" : ""}`;
}

const dropEmpty = (faults) => Object.fromEntries(Object.entries(faults).filter(([, words]) => words !== undefined));

function sayScatter(data) {
  const pointList = (data.groups || []).flatMap((group) => group?.points || []);
  return dropEmpty({x_range: sayAxis(data, "x_range", pointList.map((point) => point?.[0])), y_range: sayAxis(data, "y_range", pointList.map((point) => point?.[1]))});
}

const sayPlot = (data) => dropEmpty({x_range: sayAxis(data, "x_range", []), y_range: sayAxis(data, "y_range", [])});

// ---- a fall from space onto another place than its pictures show ----

function sayDive(data, animationList) {
  const pictureList = data.pictures || [];
  if (pictureList.length === 0) {
    const isRising = animationList.some((animation) => (animation.events || []).some((event) => event.action === "rise"));
    return isRising ? {pictures: "The camera rises out of a picture from space, and there is none: add one"} : {};
  }
  const place = pictureList.findIndex(isExamplePicture);
  return place >= 0 && data.name && data.name !== EXAMPLE_PLACE
    ? {[`pictures.${place}.src`]: `The pictures from space still show ${EXAMPLE_PLACE}: put in pictures of ${data.name}`} : {};
}

// ---- a card between two parts ----

const sayChapter = (data) => (String(data.title ?? "").trim() === "" ? {title: "The card has no title yet"} : {});

const SAYERS = {chapter: sayChapter, place_dive: sayDive, hardware_stack: sayFullBlocks, pc_build: sayFullBlocks, laptop_xray: sayLaptop, sankey: sayFlow, funnel: sayFunnel, gauge: sayGauge, scatter: sayScatter,
                function_plot: sayPlot, unit_chart: sayCounted, number_line: sayLine};

// Give me what the content of a scene says that cannot be, by the path of its box: {"parts.0.place.0.gb": "RTX 3060 holds 12 GB, and this makes 30 GB"}.
export function listImpossible(toolName, data, animationList = []) {
  return SAYERS[toolName] && data ? SAYERS[toolName](data, animationList) : {};
}
