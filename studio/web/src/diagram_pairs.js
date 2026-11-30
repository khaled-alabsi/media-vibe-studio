// A ready-made diagram that lists names and numbers together (a pie chart's shares, a bar chart's bars, a line chart's points)
// saves them as two lists of the same length. The card shows one row for each share, and these functions change the two lists
// together, so a name and its number always stay at the same place. Every function takes the two lists and gives back two new ones
// of the same length, a place a list lacked filled with an empty name or a zero; none changes what it was given.

// What each kind calls one row and all its rows, in a teacher's words.
export const PAIR_WORD_DICT = {
  pie_chart: {one: "share", many: "Shares"},
  bar_chart: {one: "bar", many: "Bars"},
  line_chart: {one: "point", many: "Points"},
};

// Give me whether this kind of ready-made diagram lists names and numbers together.
export function isPairedKind(kind) {
  return Object.hasOwn(PAIR_WORD_DICT, kind);
}

function countRows(nameList, valueList) {
  return Math.max(nameList.length, valueList.length);
}

// Give me the two lists made equally long: a missing name is empty, a missing number is zero.
function padPair(nameList, valueList) {
  const rowCount = countRows(nameList, valueList);
  return {
    names: Array.from({length: rowCount}, (_, place) => (nameList[place] === undefined ? "" : nameList[place])),
    values: Array.from({length: rowCount}, (_, place) => (valueList[place] === undefined ? 0 : valueList[place])),
  };
}

// Give me one `{name, number}` for each row the two lists hold.
export function listShareRows(nameList, valueList) {
  const {names, values} = padPair(nameList, valueList);
  return names.map((name, place) => ({name: String(name), number: values[place]}));
}

export function changeShareName(nameList, valueList, index, name) {
  const padded = padPair(nameList, valueList);
  return {names: padded.names.map((old, place) => (place === index ? name : old)), values: padded.values};
}

export function changeShareNumber(nameList, valueList, index, number) {
  const padded = padPair(nameList, valueList);
  return {names: padded.names, values: padded.values.map((old, place) => (place === index ? number : old))};
}

// Give me the name a new row starts with: the next letter after a last name that is one capital letter ("C" gives "D"), else the
// kind's word and the row's number ("Share 4").
export function makeNewShareName(lastName, rowNumber, word) {
  if (/^[A-Y]$/.test(lastName)) {
    return String.fromCharCode(lastName.charCodeAt(0) + 1);
  }
  return `${word.charAt(0).toUpperCase()}${word.slice(1)} ${rowNumber}`;
}

// Give me the two lists with one more row at the end: its name and the number 0.
export function addShare(nameList, valueList, word) {
  const padded = padPair(nameList, valueList);
  const lastName = padded.names.length > 0 ? String(padded.names[padded.names.length - 1]) : "";
  return {names: [...padded.names, makeNewShareName(lastName, padded.names.length + 1, word)], values: [...padded.values, 0]};
}

export function removeShare(nameList, valueList, index) {
  const padded = padPair(nameList, valueList);
  return {names: padded.names.filter((_, place) => place !== index), values: padded.values.filter((_, place) => place !== index)};
}

// Give me the two lists with the row at `index` swapped with the one `direction` (-1 up, 1 down) away; unchanged at an end.
export function moveShare(nameList, valueList, index, direction) {
  const padded = padPair(nameList, valueList);
  const target = index + direction;
  if (target < 0 || target >= padded.names.length) {
    return padded;
  }
  const swap = (list) => list.map((old, place) => (place === index ? list[target] : place === target ? list[index] : old));
  return {names: swap(padded.names), values: swap(padded.values)};
}
