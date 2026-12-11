// How well a tool answers what a person typed in the tool search: 2 when its name or its everyday words hold the words, 1
// when its description does, 0 when neither. Spaces do not count ("mindmap" finds the mind map), each typed word may stand
// anywhere ("bar chart" finds "a chart of bars"), and a word counts by its stem ("race" finds "racing", "boxes" finds "box").

// the words a person types for a kind of picture, where the tool's own name does not say them
const SEARCH_WORDS = {
  bars: "bar chart, column chart",
  bar_panels: "bar chart, column chart",
  racing_bars: "bar chart race, ranking over time",
  pie: "pie chart, donut chart, share",
  funnel: "chart of stages, drop off",
  versus: "compare, comparison",
  face_off: "compare, comparison, duel",
  duel_rows: "compare, comparison, duel",
  compare: "comparison, side by side",
  flowchart: "workflow, process, steps",
  process_path: "workflow, process, steps",
  state_machine: "workflow, states",
  cycle: "loop, process",
  chapter: "section, part, heading",
  split_title: "section, part, heading",
  title: "intro, heading",
};

export const searchWordsOf = (toolName) => SEARCH_WORDS[toolName] ?? "";

const squash = (text) => text.toLowerCase().replace(/\s+/g, "");
const stemOf = (word) => (word.length > 3 ? word.replace(/(ing|es|s|e)$/, "") : word);

function holdsWords(text, search) {
  const lower = text.toLowerCase();
  const wordList = search.toLowerCase().split(/\s+/).filter((word) => word !== "");
  return squash(text).includes(squash(search)) || (wordList.length > 0 && wordList.every((word) => lower.includes(stemOf(word))));
}

// a typed word of up to three letters must be a whole word of the description (or its plural): "pie" is not in "pieces"
function describesWords(text, search) {
  const textWords = text.toLowerCase().split(/[^\p{L}\p{N}]+/u);
  const shortWords = search.toLowerCase().split(/\s+/).filter((word) => word !== "" && word.length <= 3);
  return holdsWords(text, search) && shortWords.every((word) => textWords.some((textWord) => textWord === word || stemOf(textWord) === word));
}

export function rankToolMatch({name, description, words = ""}, search) {
  if (search.trim() === "") {
    return 1;
  }
  if (holdsWords(name, search) || (words !== "" && holdsWords(words, search))) {
    return 2;
  }
  return describesWords(`${name} ${description}`, search) ? 1 : 0;
}
