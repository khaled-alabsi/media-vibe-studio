// The things that stand on a number line: where a new one finds a free place, which ones a line with other ends no longer holds, and where those go
// when they are moved onto it. A list says by `on_line` what its things are: "point", "jump" (from a number by a size) or "span" (from one number to another).

const TARGET_TICKS = 10;            // about so many ticks a line has when nobody says how far apart they stand
const MOST_TICKS = 60;              // the most the tool draws
const SLACK = 1e-9;

const isNumber = (value) => typeof value === "number" && Number.isFinite(value);
const tidy = (value) => Math.round(value * 1e9) / 1e9;
const write = (value) => tidy(value).toLocaleString("en-US", {maximumFractionDigits: 6}).replace("-", "−");

// Give me the distance between two ticks of a line nobody set it for: 1, 2 or 5 times a power of ten, as the tool's page chooses it.
function findNiceStep(from, to) {
  const rawStep = (to - from) / TARGET_TICKS;
  const power = 10 ** Math.floor(Math.log10(rawStep));
  return tidy([1, 2, 5, 10].map((factor) => factor * power).find((step) => step >= rawStep - SLACK));
}

// Give me the line a thing stands on, the first one or an opened part of it, as {from, to, step}; null when its ends are no line.
function findLine(data, lineId) {
  const zoom = (data?.zooms || []).find((one) => one?.id === lineId);
  const [from, to] = zoom ? [zoom.from, zoom.to] : data?.range ?? [];
  if (!isNumber(from) || !isNumber(to) || from >= to) {
    return null;
  }
  const {step, denominator} = zoom ?? data;
  return {from, to, step: denominator > 0 ? 1 / denominator : step > 0 ? step : findNiceStep(from, to)};
}

// Give me where every jump starts and lands, in the order of the list: one with no start of its own goes on from where the last one on its line landed.
function listJumpEnds(data) {
  const lastEndByLine = new Map();
  return (data?.jumps || []).map((jump) => {
    const from = jump?.from ?? lastEndByLine.get(jump?.on);
    const to = jump?.to ?? from + jump?.by;
    lastEndByLine.set(jump?.on, to);
    return {from, to};
  });
}

const isOn = (line, value) => value >= line.from - SLACK && value <= line.to + SLACK;

// Give me the two numbers moved onto the line with their distance kept, or the whole line where it is shorter than that.
function moveOnto(line, from, to) {
  const [low, high] = [Math.min(from, to), Math.max(from, to)];
  if (high - low > line.to - line.from) {
    return from < to ? [line.from, line.to] : [line.to, line.from];
  }
  const shift = low < line.from ? line.from - low : high > line.to ? line.to - high : 0;
  return [tidy(from + shift), tidy(to + shift)];
}

// ---- a new thing ----

function placePoint(line, made, beside, itemList) {
  const isFree = (value) => isOn(line, value) && itemList.every((item) => item?.on !== made.on || Math.abs(item.at - value) > line.step / 2);
  for (let count = 1; count <= MOST_TICKS; count += 1) {
    const found = [beside.at + count * line.step, beside.at - count * line.step].map(tidy).find(isFree);
    if (found !== undefined) {
      return {...made, at: found};
    }
  }
  return made;
}

// A jump goes on from where the one beside it landed, by the same size; back again where that would leave the line. Its words are its size.
function placeJump(line, made, besideIndex, data) {
  const {from: start, to: from} = listJumpEnds(data)[besideIndex];
  const size = from - start;
  if (!isNumber(size) || !isOn(line, from)) {
    return made;
  }
  const by = [size, -size, line.step, -line.step].map(tidy).find((each) => isOn(line, from + each)) ?? size;
  const {label, to, ...rest} = made;
  return {...rest, from: tidy(from), by};
}

function placeSpan(line, made, beside) {
  if (!isNumber(beside.from) || !isNumber(beside.to)) {
    return made;
  }
  const width = beside.to - beside.from;
  const [from, to] = beside.to + width <= line.to + SLACK || line.to - beside.to >= beside.from - line.from
    ? [beside.to, Math.min(beside.to + width, line.to)] : [Math.max(beside.from - width, line.from), beside.from];
  return to - from < line.step / 2 ? made : {...made, from: tidy(from), to: tidy(to)};      // no room on either side: it lies on the old one, and is pulled
}

// Give me the new thing of a list (`kind`: its `on_line`) at a free place of the line the thing beside it stands on.
export function placeOnLine(kind, made, itemList, besideIndex, data) {
  const beside = itemList[besideIndex];
  const line = findLine(data, beside?.on);
  if (!line) {
    return made;
  }
  const own = beside.on === undefined ? made : {...made, on: beside.on};
  return kind === "point" ? placePoint(line, own, beside, itemList) : kind === "jump" ? placeJump(line, own, besideIndex, data) : placeSpan(line, own, beside);
}

// ---- a line with other ends ----

// Give me every thing of the content that does not stand on its line, as {words, values}: what it is and where, and the boxes that move it onto the line.
function listStrayThings(data) {
  const strayList = [];
  const look = (list, sayThing, moveThing) => (list || []).forEach((item, at) => {
    const line = item && findLine(data, item.on);
    const values = line && moveThing(item, line, at);
    if (values) {
      strayList.push({words: sayThing(item, at), values});
    }
  });
  const sayEnds = (from, to) => `from ${write(from)} to ${write(to)}`;
  const isWhole = (line, from, to) => isOn(line, from) && isOn(line, to);
  look(data.points, (point) => `point ${point.label || point.id} at ${write(point.at)}`, (point, line, at) => (
    !isNumber(point.at) || isOn(line, point.at) ? null : {[`points.${at}.at`]: Math.min(Math.max(point.at, line.from), line.to)}));
  const endList = listJumpEnds(data);
  look(data.jumps, (jump, at) => `the jump ${sayEnds(endList[at].from, endList[at].to)}`, (jump, line, at) => {
    const {from, to} = endList[at];
    if (!isNumber(from) || !isNumber(to) || isWhole(line, from, to)) {
      return null;
    }
    const [newFrom, newTo] = moveOnto(line, from, to);
    return {[`jumps.${at}.from`]: newFrom, ...(jump.to !== undefined ? {[`jumps.${at}.to`]: newTo} : {}),
            ...(jump.by !== undefined && tidy(newTo - newFrom) !== jump.by ? {[`jumps.${at}.by`]: tidy(newTo - newFrom)} : {})};
  });
  for (const [listKey, name] of [["intervals", "the shaded part"], ["splits", "the unit split"]]) {
    look(data[listKey], ({from, to}) => (isNumber(from) && isNumber(to) ? `${name} ${sayEnds(from, to)}` : `${name} at ${write(isNumber(from) ? from : to)}`), (part, line, at) => {
      const [hasFrom, hasTo] = [isNumber(part.from), isNumber(part.to)];
      if ((!hasFrom || isOn(line, part.from)) && (!hasTo || isOn(line, part.to))) {
        return null;
      }
      const [from, to] = hasFrom && hasTo ? moveOnto(line, part.from, part.to)
        : [Math.min(Math.max(part.from, line.from), line.to - line.step), Math.max(Math.min(part.to, line.to), line.from + line.step)];      // one end alone: the rest runs on
      return {...(hasFrom ? {[`${listKey}.${at}.from`]: from} : {}), ...(hasTo ? {[`${listKey}.${at}.to`]: to} : {})};
    });
  }
  return strayList;
}

// Give me the distance between ticks that makes more of them than a line takes, as {count}; null for any other line.
function findCrowding(data) {
  const line = findLine(data);
  const count = line ? Math.round((line.to - line.from) / line.step) : 0;
  return line && count > MOST_TICKS ? {count, key: data.denominator > 0 ? "denominator" : "step", nice: findNiceStep(line.from, line.to)} : null;
}

// Give me what the line cannot draw, by the path of its box: all that stands off it in one sentence.
export function sayLine(data) {
  const [from, to] = data.range ?? [];
  if (isNumber(from) && isNumber(to) && from >= to) {
    return {range: "The line needs its smaller number first"};
  }
  const strayList = listStrayThings(data);
  if (strayList.length > 0) {
    return {range: `Not on the line from ${write(from)} to ${write(to)}: ${strayList.map(({words}) => words).join(", ")}`};
  }
  const crowding = findCrowding(data);
  return crowding ? {[crowding.key]: `This makes ${crowding.count} ticks, and a line takes ${MOST_TICKS}`} : {};
}

// Give me the one press that makes the line right, as {label, values}, or null where nothing is wrong or the person has to choose.
export function findLineRemedy(data) {
  const strayList = findLine(data) ? listStrayThings(data) : [];
  if (strayList.length > 0) {
    return {label: `Move ${strayList.length === 1 ? "it" : "them"} onto the line`, values: Object.assign({}, ...strayList.map(({values}) => values))};
  }
  const crowding = findCrowding(data);
  return crowding?.key === "step" ? {label: `Put a tick every ${write(crowding.nice)}`, values: {step: crowding.nice}} : null;
}
