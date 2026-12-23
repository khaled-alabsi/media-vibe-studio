// Words a tool draws large or small. In the content they stand between stars ("Every record is **copied** to *three* brokers"); a person never
// has to know that: the box over the picture shows the words alone, and buttons give the chosen ones their size. The contract names what each
// kind of star does (`word_sizes: {"**": "Large", "*": "Small"}`).

const STARRED = /\*\*(?=\S)(.+?)\*\*|\*(?=\S)(.+?)\*/g;
const STARRED_WORDS = /(^|[\s([{"'“„«])(\*\*?)(?=[^\s*])(.+?)\2(?=$|[\s.,;:!?)\]}"'”»…])/g;     // stars round whole words, never the ones of "2*3*4"
const EDGE_MARKS = /^([([{"'“„«]*)([\s\S]*?)([.,;:!?)\]}"'”»…]*)$/;

// Give me the words without the stars round them, for a name or a note.
export function dropStars(text) {
  return String(text ?? "").replace(STARRED_WORDS, "$1$3");
}

const MOST_NAME_CHARS = 18;                 // so much of the chosen words stands before the buttons that set their size

// Give me what stands before the buttons for a word's size: whose size they set, or what to do first.
export function saySizedWords(name) {
  if (!name) {
    return "Put the cursor in a word to change its size";
  }
  return `Size of “${name.length > MOST_NAME_CHARS ? `${name.slice(0, MOST_NAME_CHARS)}…` : name}”`;
}

const splitWords = (plain) => plain.split(/(\s+)/);           // the words at the even places, the room between them at the odd ones

// Give me the words a person sees of a starred text, and the stars of each word in order ("" for a plain one): {plain, starList}.
export function readStarred(text) {
  const rangeList = [];
  let plain = "";
  let from = 0;
  for (const found of text.matchAll(STARRED)) {
    plain += text.slice(from, found.index);
    const words = found[1] ?? found[2];
    rangeList.push({start: plain.length, end: plain.length + words.length, stars: found[1] === undefined ? "*" : "**"});
    plain += words;
    from = found.index + found[0].length;
  }
  plain += text.slice(from);
  let at = 0;
  const starList = [];
  splitWords(plain).forEach((piece, place) => {
    if (place % 2 === 0) {
      starList.push(rangeList.find(({start, end}) => start < at + piece.length && end > at)?.stars ?? "");
    }
    at += piece.length;
  });
  return {plain, starList};
}

// Give me the starred text of these words: neighbours of one size share their stars, and a comma or a bracket at the edge stays outside them.
export function writeStarred(plain, starList) {
  const pieceList = splitWords(plain);
  let text = "";
  for (let place = 0; place < pieceList.length; place += 2) {
    const stars = pieceList[place] === "" ? "" : starList[place / 2] ?? "";
    let last = place;
    while (stars !== "" && last + 2 < pieceList.length && pieceList[last + 2] !== "" && starList[(last + 2) / 2] === stars) {
      last += 2;
    }
    const [, before, words, after] = EDGE_MARKS.exec(pieceList.slice(place, last + 1).join(""));
    text += (stars === "" || words === "" ? before + words + after : `${before}${stars}${words}${stars}${after}`) + (pieceList[last + 1] ?? "");
    place = last;
  }
  return text;
}

const isSame = (one, other) => one === other;

// How much two lists (or texts) share at their start and, after that, at their end: {start, end}.
function findShared(before, after) {
  const shortest = Math.min(before.length, after.length);
  let start = 0;
  while (start < shortest && isSame(before[start], after[start])) {
    start += 1;
  }
  let end = 0;
  while (end < shortest - start && isSame(before[before.length - 1 - end], after[after.length - 1 - end])) {
    end += 1;
  }
  return {start, end};
}

// Give me the stars of each word after the words were changed by typing: the words that stayed keep theirs, a word being rewritten keeps its own, and
// a new one is plain.
export function followTypedWords(oldPlain, starList, newPlain) {
  const [oldWords, newWords] = [oldPlain, newPlain].map((plain) => splitWords(plain).filter((_, place) => place % 2 === 0));
  const {start, end} = findShared(oldWords, newWords);
  const [oldMiddle, newMiddle] = [oldWords.length - start - end, newWords.length - start - end];
  const middle = Array.from({length: newMiddle}, (_, at) => (at < oldMiddle ? starList[start + at] ?? "" : ""));
  return [...starList.slice(0, start), ...middle, ...starList.slice(starList.length - end, starList.length)];
}

// Give me the places of the words the cursor or the chosen letters (from `start` to `end`) touch.
export function listChosenWords(plain, start, end) {
  const chosen = [];
  let at = 0;
  splitWords(plain).forEach((piece, place) => {
    if (place % 2 === 0 && piece !== "" && (start === end ? at <= start && at + piece.length >= start : at < end && at + piece.length > start)) {
      chosen.push(place / 2);
    }
    at += piece.length;
  });
  return start === end ? chosen.slice(0, 1) : chosen;
}

// Give me what was typed as far as it fits `maxLength` letters, as {text, isCut}. Letters typed or pasted in the middle are left out there, so
// the end of the text stays.
export function fitTyped(before, typed, maxLength) {
  if (!(maxLength > 0) || typed.length <= maxLength) {
    return {text: typed, isCut: false};
  }
  const {start, end} = findShared(before, typed);
  const added = typed.slice(start, typed.length - end);
  const allRoom = Math.max(0, maxLength - start - end);
  const gap = end > 0 && allRoom > 1 && /\S\s$/.test(added) ? " " : "";      // words put in before others keep the space between them
  const room = allRoom - gap.length;
  const isInsideWord = /\S/.test(added[room] ?? "");
  const lastSpace = added.slice(0, room).search(/\s\S*$/);      // a text put in at once ends with its last whole word
  const kept = isInsideWord && lastSpace > 0 ? added.slice(0, lastSpace) : added.slice(0, room);
  return {text: (typed.slice(0, start) + kept + gap + typed.slice(typed.length - end)).slice(0, maxLength), isCut: true};
}

export const sayCut = (maxLength) => `Only ${maxLength} letters fit here. The rest was left out.`;
