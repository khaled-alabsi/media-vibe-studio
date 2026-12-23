// Things that are a count at a place (the electrons of an atom's shells: `counts` on the list, {"place": "Shell", "unit": "electron", "box": "Electrons on
// shell", "start": 1}) and a text that is a row of digits (the bits: `digits` on the box, {"unit": "bit", "add": "0"}): their names, one more and one less,
// and a number typed for the digits it makes.

const NUMBER_PREFIX = {"0x": 16, "0o": 8};

// Give me the place in its list of the counted thing at the path ("shells.1"), as {place, rule, box}, or null for any other thing.
function findCounted(schema, path) {
  const [, listKey, place] = /^(\w+)\.(\d+)$/.exec(String(path)) ?? [];
  const listSchema = schema?.properties?.[listKey];
  return listSchema?.counts ? {place: Number(place), listKey, rule: listSchema.counts, box: listSchema.items || {}} : null;
}

// Give me the words for so many of a unit: "1 electron", "8 electrons".
const sayAmount = (count, unit) => `${count} ${unit}${count === 1 ? "" : "s"}`;

// Give me the name of a counted thing by its place and what it holds ("Shell 2: 8 electrons").
export const sayCount = (rule, count, place) => `${rule.place} ${place + 1}: ${sayAmount(count, rule.unit)}`;

// Give me the name of the counted thing at the path, or "" for any other.
export function sayCountedName(schema, data, path) {
  const found = findCounted(schema, path);
  const count = found && data?.[found.listKey]?.[found.place];
  return typeof count === "number" ? sayCount(found.rule, count, found.place) : "";
}

// Give me the title of the box of the counted thing at the path ("Electrons on shell 2"), or "" for any other box.
export function sayCountedBox(schema, path) {
  const found = findCounted(schema, path);
  return found ? `${found.rule.box} ${found.place + 1}` : "";
}

// Give me the number of the first animation with an action that names the digit at `position`, counted from the right, or 0 when none does.
function findUseOfDigit(entry, scene, key, position) {
  const isNamed = (event) => {
    const action = entry.actions?.[event.action] || {};
    return (event.targets || []).some((target, place) => {
      const rule = action.target_slots ? action.target_slots[place]?.positions : action.target_numbers;
      return rule?.chars_of === key && target === position + (rule.from ?? 0);
    });
  };
  return scene.animations.findIndex((animation) => (animation.events || []).some(isNamed)) + 1;
}

// Give me one less and one more of the picked thing for the bar, as {less, more}, each {words, values, label, whyNot}: `values` is what to write, `whyNot`
// says why it cannot be. A row of digits grows and shrinks at its left end, so every other digit keeps its place. null for any other thing.
export function listCountSteps(entry, scene, path) {
  const schema = entry.dataSchema;
  const counted = findCounted(schema, path);
  if (counted) {
    const count = scene.data[counted.listKey]?.[counted.place];
    const {minimum = 0, maximum = Infinity} = counted.box;
    const step = (by, words) => ({words: `One ${counted.rule.unit} ${words}`, values: {[path]: count + by}, label: sayCount(counted.rule, count + by, counted.place),
                                  whyNot: count + by < minimum ? `The least is ${minimum}` : count + by > maximum ? `The most is ${maximum}` : ""});
    return typeof count === "number" ? {less: step(-1, "less"), more: step(1, "more")} : null;
  }
  const box = schema?.properties?.[path];
  if (!box?.digits || typeof scene.data[path] !== "string") {
    return null;
  }
  const held = scene.data[path];
  const {unit, add} = box.digits;
  const usedIn = findUseOfDigit(entry, scene, path, held.length - 1);
  const most = readMostDigits(box);
  return {less: {words: `One ${unit} less`, values: {[path]: held.slice(1)}, label: sayAmount(held.length - 1, unit),
                 whyNot: held.length <= 1 ? "The least is 1" : usedIn > 0 ? `Animation ${usedIn} uses the left ${unit}` : ""},
          more: {words: `One ${unit} more`, values: {[path]: `${add}${held}`}, label: sayAmount(held.length + 1, unit),
                 whyNot: held.length >= most ? `The most is ${most}` : ""}};
}

// Give me how many digits the box takes, from its pattern ("^[01]{1,12}$").
export const readMostDigits = (box) => Number(/\{\d+,(\d+)\}/.exec(box?.pattern ?? "")?.[1] ?? Infinity);

// Give me the text as a box of digits keeps it: the room between them, by which a person reads a byte, goes. Any other box keeps every letter.
export const cleanDigits = (box, text) => (box?.digits ? String(text).replace(/[\s_]/g, "") : text);

// Give me the digits a typed number makes, as {digits}: as many as `held` has, more when the number needs them, `most` at most; or {note} that says why it
// makes none. `base` is how the picture writes the number: "signed" takes one below 0. "0x2D" and "0o55" are read as they are written.
export function writeNumberAsDigits(text, held, {base = "decimal", most}) {
  const typed = String(text).trim().replace(/^=\s*/, "").replace(/^[−-]\s*/, "-").replace(/(\d)[,\s](?=\d{3}\b)/g, "$1");
  const prefix = typed.slice(0, 2).toLowerCase();
  const isPrefixed = prefix in NUMBER_PREFIX;
  const number = isPrefixed ? parseInt(typed.slice(2), NUMBER_PREFIX[prefix]) : Number(typed);
  const isWhole = isPrefixed ? new RegExp(prefix === "0x" ? "^0x[0-9a-f]+$" : "^0o[0-7]+$", "i").test(typed) : /^-?\d+$/.test(typed);
  if (!isWhole) {
    return {note: typed === "" || typed === "-" ? "Type the number the bits make." : `“${typed}” is no number the bits can make.`};
  }
  if (number < 0 && base !== "signed") {
    return {note: "A number below 0 needs “Signed decimal” in “How the number is written”."};
  }
  const [least, greatest] = base === "signed" ? [(count) => -(2 ** (count - 1)), (count) => 2 ** (count - 1) - 1] : [() => 0, (count) => 2 ** count - 1];
  const count = Array.from({length: most}, (_, at) => at + 1).find((each) => each >= held.length && number >= least(each) && number <= greatest(each));
  if (count === undefined) {
    return {note: `${most} bits make ${number < 0 ? `no less than ${least(most)}` : `${greatest(most).toLocaleString("en-US")} at most`}.`};
  }
  return {digits: (number < 0 ? number + 2 ** count : number).toString(2).padStart(count, "0")};
}
