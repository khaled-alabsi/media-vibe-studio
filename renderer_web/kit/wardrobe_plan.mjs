// Where each garment of the clothes rail hangs at each moment (`wardrobe_rail`), and how a person's words stand on their label (`wardrobe_quote`).
// No drawing here: all of it is read by the pages and checked by their tests.
const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value)), ease = (value) => value * value * (3 - 2 * value), mix = (a, b, part) => a + (b - a) * part;

export const COMES_IN = 1.1, GOES_IN = 1.1, NEXT_AFTER = 0.34, TURNS_IN = 0.7, PIN_IN = 0.22, PIN_AFTER = 0.3, PINS = 3, LOOK_IN = 1.5;
const SIDE_TURN = 0.95, FRONT_TURN = 0.1, OUTSIDE = 1.75;
// How much of the rail a garment takes: seen from its side among others, and turned to the viewer.
const WIDE_DICT = {coat: [0.16, 0.44], gown: [0.25, 0.54], cloth: [0.56, 0.56]};
export const findKind = (kind) => (kind === "cloth" ? "cloth" : /^(coat|school)_/.test(kind) ? "coat" : "gown");

const refuse = (tool, words) => { throw new Error(`${tool}: ${words}`); };

// clothes: [{id, kind, there}] in the order they hang, left to right. events: [{action: "hang" | "take" | "pin" | "look", targets, start}] in time order.
export function planRail({clothes, events}, tool = "wardrobe_rail") {
  const stayDict = Object.fromEntries(clothes.map(({id, there}) => [id, {from: there ? -10 : Infinity, to: Infinity}])), pinList = [], frontList = [], lookList = [];
  if (new Set(clothes.map(({id}) => id)).size !== clothes.length) { refuse(tool, "two garments have the same id: give each its own"); }
  if (clothes.filter(({kind}) => kind === "cloth").length > 1) { refuse(tool, "only one length of cloth fits over the rail: keep one garment of the kind \"cloth\""); }
  events.forEach(({action, targets, start}) => {
    targets.forEach((id, k) => {
      const stay = stayDict[id] ?? refuse(tool, `"${id}" is no garment of this scene: name one of ${clothes.map((one) => one.id).join(", ")}`), isThere = stay.from < Infinity && stay.to === Infinity;
      if (action === "hang") {
        if (stay.from < Infinity) { refuse(tool, `"${id}" is hung a second time: it hangs there already, or it was taken away; give a new garment its own id`); }
        stay.from = start + k * NEXT_AFTER;
      } else if (!isThere) {
        refuse(tool, `"${action}" names "${id}" while it does not hang on the rail: hang it first, or leave this event out`);
      } else if (action === "take") {
        if (start < stay.from + COMES_IN) { refuse(tool, `"${id}" is taken away before it hangs still: leave ${COMES_IN} s between "hang" and "take"`); }
        stay.to = start + k * 0.16;
      } else if (action === "pin") {
        if (start < stay.from + COMES_IN * 0.8) { refuse(tool, `a pin goes into "${id}" before it hangs still: leave ${COMES_IN} s between "hang" and "pin"`); }
        pinList.push({id, start});
      }
    });
    if (action === "hang") { frontList.push({id: targets.length === 1 ? targets[0] : null, start}); }
    if (action === "look") { lookList.push({id: targets[0], start}); }
  });
  const first = clothes.filter(({there}) => there);
  frontList.unshift({id: first.length === 1 ? first[0].id : null, start: -10});
  const lastTime = Math.max(0, ...events.map(({start}) => start));
  if (!clothes.some(({id}) => stayDict[id].from < Infinity && stayDict[id].to === Infinity)) { refuse(tool, "nothing hangs on the rail at the end: leave one garment there"); }

  // How far a garment is on the rail (0 to 1), and how far it is off it again.
  const comeOf = (id, time) => clamp((time - stayDict[id].from) / COMES_IN), goOf = (id, time) => clamp((time - stayDict[id].to) / GOES_IN);
  // The garment that came last faces the viewer, until the next one comes.
  function frontOf(id, time) {
    let front = 0;
    frontList.forEach((one) => { const part = ease(clamp((time - one.start) / (one.start < 0 ? 0.01 : TURNS_IN + 0.3))); front = mix(front, one.id === id ? 1 : 0, part); });
    return front;
  }
  const swing = (id, time) => {
    const {from, to} = stayDict[id], came = time - from - COMES_IN * 0.72, going = clamp((time - to) / 0.35);
    return (came > 0 && came < 6 ? 0.11 * Math.sin(5.2 * came) * Math.exp(-1.5 * came) : 0) + (came <= 0 ? 0.09 * clamp((time - from) / 0.3) * clamp(-came / 0.2) : 0) + (time > to ? 0.1 * going : 0);
  };

  function findRail(time) {
    let along = 0;
    const slotList = clothes.map(({id, kind}) => {
      const come = ease(comeOf(id, time)), go = ease(goOf(id, time)), front = frontOf(id, time), [side, face] = WIDE_DICT[findKind(kind)], wide = mix(side, face, front) * come * (1 - go), slot = along + wide / 2;
      along += wide;
      return {id, kind, come, go, front, slot};
    });
    const itemDict = Object.fromEntries(slotList.map(({id, kind, come, go, front, slot}) => {
      const home = slot - along / 2, isSeen = come > 0 && go < 1;
      return [id, isSeen ? {x: mix(mix(OUTSIDE, home, come), -OUTSIDE, go), turn: kind === "cloth" ? 0 : mix(SIDE_TURN, FRONT_TURN, front), front, sway: swing(id, time)} : null];
    }));
    const look = lookList.reduce((last, one) => {
      const nextFront = events.find(({action, start}) => action !== "look" && start > one.start)?.start ?? Infinity, part = ease(clamp((time - one.start) / LOOK_IN)) * (1 - ease(clamp((time - nextFront) / LOOK_IN)));
      return part > last.part ? {id: one.id, part, x: itemDict[one.id]?.x ?? 0} : last;
    }, {id: null, part: 0, x: 0});
    const isLong = slotList.reduce((most, {kind, come, go}) => Math.max(most, findKind(kind) === "coat" ? 0 : come * (1 - go)), 0);

    return {itemDict, span: Math.max(along + 0.3, mix(0.92, 1.12, isLong)), look,
            pinList: pinList.flatMap(({id, start}, group) => Array.from({length: PINS}, (_, k) => ({id, group, k, part: clamp((time - start - k * PIN_AFTER) / PIN_IN)})))};
  }

  return {findRail, lastTime};
}

const ROWS = {most: 0.072, least: 0.036, wide: 0.7, tall: 0.27, step: 1.24};
// The largest letters with which the words fit on the label; measure(text) gives a text's width at size 1.
export function layLabel(words, measure, tool = "wardrobe_quote") {
  const {most, least, wide, tall, step} = ROWS, wordList = words.split(/\s+/);
  for (let size = most; size >= least; size -= 0.001) {
    const rowList = [""];
    wordList.forEach((word) => {
      const longer = `${rowList.at(-1)} ${word}`.trim();
      if (measure(longer) * size > wide && rowList.at(-1)) { rowList.push(word); } else { rowList[rowList.length - 1] = longer; }
    });
    if (rowList.length * size * step <= tall && rowList.every((row) => measure(row) * size <= wide)) {
      return rowList.map((text, k) => ({text, size, y: ((rowList.length - 1) / 2 - k) * size * step - 0.3 * size}));
    }
  }
  return refuse(tool, "the words are too long for the label under the photo: cut them to the strongest sentence");
}
