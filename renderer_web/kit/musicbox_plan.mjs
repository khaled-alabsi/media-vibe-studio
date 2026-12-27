// What happens to the music box at each moment (`musicbox_works`), which tone two paper rolls play (`musicbox_rolls`), and how a person's words stand on
// their paper strip (`musicbox_quote`). No drawing here: all of it is read by the pages and checked by their tests.
const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value)), ease = (value) => value * value * (3 - 2 * value);
const refuse = (tool, words) => { throw new Error(`${tool}: ${words}`); };

export const PARTS = ["fan", "comb", "small", "wheel", "barrel", "cylinder"], LIFT = {opens: 1.1, every: 0.24, seconds: 0.95, back: 0.17};
const NEVER = Infinity;

// events: [{action: "open" | "apart" | "together" | "close", start}] in time order. isOpen: the box stands open as the scene begins.
export function planWorks({events, isOpen = false}, tool = "musicbox_works") {
  const state = {isOpen, isApart: false}, opens = isOpen ? [-10] : [], closes = [], apart = [], together = [];
  events.forEach(({action, start}) => {
    if (action === "open") {
      if (state.isOpen) { refuse(tool, "the box is opened while it stands open: take one `open` out"); }
      state.isOpen = true;
      opens.push(start);
    } else if (action === "apart") {
      if (!state.isOpen) { refuse(tool, "the works are taken out of a shut box: give the scene an `open` before `apart`"); }
      if (state.isApart) { refuse(tool, "the works are taken out twice: put them back with `together` first"); }
      if (start < opens.at(-1) + LIFT.opens * 0.7) { refuse(tool, "the works leave the box before its lid is up: put `apart` about a second after `open`"); }
      state.isApart = true;
      apart.push(start);
    } else if (action === "together") {
      if (!state.isApart) { refuse(tool, "the works are put back, and none is out: give the scene an `apart` before `together`"); }
      if (start < apart.at(-1) + allOut) { refuse(tool, `the works go back before all of them lie on the table: leave ${allOut.toFixed(1)} s between \`apart\` and \`together\``); }
      state.isApart = false;
      together.push(start);
    } else if (action === "close") {
      if (!state.isOpen || state.isApart) { refuse(tool, "the lid is shut while the works lie on the table or it is shut already: put `together` before `close`"); }
      state.isOpen = false;
      closes.push(start);
    }
  });
  const goes = (time, start, seconds) => ease(clamp((time - start) / seconds)), last = (list, time) => list.filter((start) => start <= time).at(-1) ?? -NEVER;

  function find(time) {
    const opened = last(opens, time), closed = last(closes, time), out = last(apart, time), back = last(together, time);
    const lid = closed > opened ? 1 - goes(time, closed, LIFT.opens) : opened === -NEVER ? 0 : goes(time, opened, LIFT.opens);
    const outDict = Object.fromEntries(PARTS.map((id, k) => {
      if (out === -NEVER) { return [id, 0]; }
      const away = goes(time, out + k * LIFT.every, LIFT.seconds);
      return [id, back > out ? away * (1 - goes(time, back + (PARTS.length - 1 - k) * LIFT.back, LIFT.seconds)) : away];
    }));
    const isWhole = Object.values(outDict).every((part) => part === 0);
    return {lid, outDict, isPlaying: isWhole && lid > 0.95, wide: Math.max(...Object.values(outDict))};
  }

  return {find};
}
const allOut = LIFT.every * (PARTS.length - 1) + LIFT.seconds;

export const TRACKS = 7, ROLL = {speed: 0.62, hole: 0.3, gap: 0.12};
// The holes of a roll, one after another down the paper, never two in a row on one track: [{track, at}], `at` in decimetres of paper.
export const HOLES = [3, 0, 5, 2, 6, 1, 4, 0, 3, 6, 2, 5, 1, 4].map((track, k) => ({track, at: k * (ROLL.hole + ROLL.gap)}));
export const ROLL_LONG = HOLES.length * (ROLL.hole + ROLL.gap);

// events: [{action: "start" | "left" | "right" | "block", start}]: the rolls run from `start` on; the names come at their words; `block` shuts one track.
export function planRolls({events}, tool = "musicbox_rolls") {
  const first = (action) => events.find((one) => one.action === action)?.start ?? NEVER, start = first("start"), block = first("block");
  if (block < NEVER && block < start + 1) { refuse(tool, "a track is shut before the rolls run: put `block` at least a second after `start`"); }
  return {find: (time) => {
    const run = Math.max(0, time - start), slow = 0.5, far = ROLL.speed * (run < slow ? run * run / 2 / slow : run - slow / 2);
    const tone = HOLES.find(({at}) => { const from = ((far - at) % ROLL_LONG + ROLL_LONG) % ROLL_LONG; return from < ROLL.hole; });
    return {far, track: time < start || !tone ? null : tone.track, shut: ease(clamp((time - block) / 0.5)), names: {left: clamp((time - first("left")) / 0.35), right: clamp((time - first("right")) / 0.35)}};
  }};
}

export const SHUT_TRACK = 3;
const ROWS = {most: 0.32, least: 0.17, wide: 2.72, tall: 1.72, step: 1.24};
// The largest letters with which the words fit on the paper strip; measure(text) gives a text's width at size 1.
export function layStrip(words, measure, tool = "musicbox_quote") {
  const {most, least, wide, tall, step} = ROWS, wordList = words.split(/\s+/);
  for (let size = most; size >= least; size -= 0.004) {
    const rowList = [""];
    wordList.forEach((word) => {
      const longer = `${rowList.at(-1)} ${word}`.trim();
      if (measure(longer) * size > wide && rowList.at(-1)) { rowList.push(word); } else { rowList[rowList.length - 1] = longer; }
    });
    if (rowList.length * size * step <= tall && rowList.every((row) => measure(row) * size <= wide)) {
      return rowList.map((text, k) => ({text, size, y: ((rowList.length - 1) / 2 - k) * size * step - 0.3 * size}));
    }
  }
  return refuse(tool, "the words are too long for the paper strip: cut them to the strongest sentence");
}
