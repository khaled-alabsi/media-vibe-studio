// What happens in a scene of `verse_desk` and `verse_book`, and how their lines lie on the page and hang in the air, worked out before anything is drawn.
// It needs no page: `measure(text)` gives a text's width for letters one metre high.

const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value)), share = (time, from, to) => clamp((time - from) / (to - from)), ease = (value) => value * value * (3 - 2 * value);
export const NEVER = 1e6;
export const FLIGHT = {seconds: 1.5, most: 0.42, all: 4.2}, CAMERA_SECONDS = 1.9, CLOSE = {seconds: 1.5}, DARK = {seconds: 2.6}, WRITE = {every: 0.45};
// Where said words hang, seen from the desk: `wide` and `tall` the room they may fill, `foot` how high the lowest line hangs, `away` how far beyond the desk.
export const AIR_DICT = {class: {wide: 0.9, tall: 0.62, foot: 1.5, away: -0.75}, window: {wide: 0.58, tall: 0.5, foot: 1.27, away: -0.1}};
const SHEET_ROWS = {title: 0.044, line: 0.034, first: 0.122, step: 0.04, gap: 0.04, left: -0.112}, PAGE_ROWS = {most: 0.024, wide: 0.17, first: 0.09, step: 1.55};
const QUOTE_ROWS = {most: 0.07, least: 0.046, wide: 0.53, tall: 0.37, step: 1.22};

const refuse = (tool, reason) => { throw new Error(`${tool}: ${reason}`); };

// The lines of a school sheet: the title large, a free row, then the lines. {lineList, ruleList}
export function layOnSheet({title = [], lines = [], isLeft}) {
  const {first, step, gap, left} = SHEET_ROWS, place = isLeft ? {left} : {};
  const lineList = [...title.map((text, k) => ({text, size: SHEET_ROWS.title, y: first - k * step, ...place})),
                    ...lines.map((text, k) => ({text, size: SHEET_ROWS.line, y: first - (title.length + k) * step - (title.length ? gap : 0), ...place}))];
  return {lineList, ruleList: Array.from({length: 8}, (_, k) => first - k * step)};
}

// The lines of a poem on the left page of the book, as large as the longest line lets them be.
export function layOnPage(lines, measure) {
  const size = Math.min(PAGE_ROWS.most, PAGE_ROWS.wide / Math.max(...lines.map(measure)));

  return lines.map((text, k) => ({text, size, y: PAGE_ROWS.first - k * PAGE_ROWS.step * size}));
}

// The person's words on the wide sheet under the photo, in the largest letters that fit: {lineList, ruleList}.
export function layQuote(words, measure, tool) {
  const {most, least, wide, tall, step} = QUOTE_ROWS, wordList = words.split(/\s+/);
  for (let size = most; size >= least; size -= 0.001) {
    const rowList = [""];
    wordList.forEach((word) => {
      const longer = `${rowList.at(-1)} ${word}`.trim();
      if (measure(longer) * size > wide && rowList.at(-1)) {
        rowList.push(word);
      } else {
        rowList[rowList.length - 1] = longer;
      }
    });
    if (rowList.length * size * step <= tall && rowList.every((row) => measure(row) * size <= wide)) {
      const yList = rowList.map((_, k) => ((rowList.length - 1) / 2 - k) * size * step - 0.25 * size);
      return {lineList: rowList.map((text, k) => ({text, size, y: yList[k]})), ruleList: yList.map((y) => y - 0.006)};
    }
  }
  return refuse(tool, "the words are too long for the sheet under the photo: cut them to the strongest sentence");
}

// The same lines as they hang in the air, each as many times larger as the room lets all of them be.
export function hangLines(lineList, measure, place) {
  const {wide, tall, foot, away} = AIR_DICT[place], gap = 1.18;
  const grows = Math.min(wide / Math.max(...lineList.map(({text, size}) => measure(text) * size)), tall / lineList.reduce((sum, {size}) => sum + gap * size, 0));
  let y = lineList.reduce((sum, {size}) => sum + gap * size * grows, 0);

  return {airAt: [0, foot, away], airLineList: lineList.map(({text, size}) => { y -= gap * size * grows; return {text, size: size * grows, y}; })};
}

// How far apart the words of a poem leave the page: together they take no more than `FLIGHT.all`, and not longer than the scene lasts.
const findStep = (wordCount, room) => Math.min(FLIGHT.most, FLIGHT.all / wordCount, Math.max(0.05, (room - FLIGHT.seconds - 0.4) / wordCount));

const findOne = (tool, eventList, action) => {
  const found = eventList.filter((event) => event.action === action);
  if (found.length > 1) {
    refuse(tool, `"${action}" happens once in a scene`);
  }
  return found[0]?.start ?? null;
};

// verse_desk. eventList: [{action, start}]. Gives {find(moment), saidFrom, saidBy}: `find` gives the state `verse_kit.mjs` draws.
export function planDesk({eventList, wordCount, place, sceneEnd}) {
  const tool = "verse_desk", write = findOne(tool, eventList, "write"), say = findOne(tool, eventList, "say");
  if (write !== null && say !== null && say < write + wordCount * WRITE.every) {
    refuse(tool, `the words are said ${(write + wordCount * WRITE.every - say).toFixed(1)} s before they are written: put the "say" on a later word`);
  }
  if (say !== null && sceneEnd - say < FLIGHT.seconds + 1) {
    refuse(tool, `the words need ${FLIGHT.seconds + 1} s to rise from the paper, and the scene ends ${(sceneEnd - say).toFixed(1)} s after the "say": put it on an earlier word`);
  }
  const every = say === null ? 0 : findStep(wordCount, sceneEnd - say), far = place === "class" ? "room" : "air";
  const stepList = eventList.flatMap(({action, start}) => ({look: [{view: "sheet", start}], back: [{view: "desk", start}], face: [{view: far, start}], say: [{view: far, start}]})[action] ?? [])
    .filter(({view}, k, list) => view !== (k ? list[k - 1].view : "desk"));

  return {
    saidBy: say === null ? null : say + (wordCount - 1) * every + FLIGHT.seconds,
    writtenBy: write === null ? 0 : write + wordCount * WRITE.every,
    find: (moment) => ({
      way: findWay("desk", stepList, moment), drift: moment / sceneEnd,
      written: write === null ? 1 : share(moment, write, write + wordCount * WRITE.every),
      lift: say === null ? () => 0 : (k) => share(moment, say + k * every, say + k * every + FLIGHT.seconds),
    }),
  };
}

// verse_book. With no `rise` the words hang there from the start, and the book is closed.
export function planBook({eventList, wordCount, sceneEnd}) {
  const tool = "verse_book", rise = findOne(tool, eventList, "rise"), close = findOne(tool, eventList, "close"), dark = findOne(tool, eventList, "dark");
  if (rise === null && close !== null) {
    refuse(tool, "the book is closed already when no \"rise\" lifts the words from it: leave the \"close\" out");
  }
  const every = rise === null ? 0 : findStep(wordCount, (close ?? sceneEnd) - rise), risen = rise === null ? -NEVER : rise + (wordCount - 1) * every + FLIGHT.seconds;
  if (rise !== null && (close ?? sceneEnd) - rise < FLIGHT.seconds + 1) {
    refuse(tool, `the words need ${FLIGHT.seconds + 1} s to rise from the page: put the "rise" on an earlier word or the "close" on a later one`);
  }
  const stepList = rise === null ? [] : [{view: "air", start: rise + 0.3, seconds: 2.4}];

  return {
    saidBy: rise === null ? 0 : risen,
    find: (moment) => ({
      way: findWay(rise === null ? "air" : "desk", stepList, moment), drift: moment / sceneEnd,
      lift: rise === null ? () => 1 : (k) => share(moment, rise + k * every, rise + k * every + FLIGHT.seconds),
      closed: rise === null ? 1 : close === null ? 0 : share(moment, close, close + CLOSE.seconds),
      night: dark === null ? 0 : ease(share(moment, dark, dark + DARK.seconds)),
    }),
  };
}

// The camera's way through the views at one moment, from its steps [{view, start, seconds?}] in time order; it stands at `first` before the first of them.
export function findWay(first, stepList, moment) {
  const reached = stepList.filter(({start}) => start <= moment), step = reached.at(-1);

  return step ? [reached.at(-2)?.view ?? first, step.view, ease(share(moment, step.start, step.start + (step.seconds ?? CAMERA_SECONDS)))] : [first, first, 0];
}
