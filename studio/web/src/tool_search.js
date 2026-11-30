// How well a tool answers what a person typed in the tool search: 2 when its name holds the words, 1 when its description
// does, 0 when neither. Spaces do not count ("mindmap" finds the mind map), each typed word may stand anywhere ("bar
// chart" finds "a chart of bars"), and a word counts by its stem ("race" finds "racing", "boxes" finds "box").

const squash = (text) => text.toLowerCase().replace(/\s+/g, "");
const stemOf = (word) => (word.length > 3 ? word.replace(/(ing|es|s|e)$/, "") : word);

function holdsWords(text, search) {
  const lower = text.toLowerCase();
  const wordList = search.toLowerCase().split(/\s+/).filter((word) => word !== "");
  return squash(text).includes(squash(search)) || (wordList.length > 0 && wordList.every((word) => lower.includes(stemOf(word))));
}

export function rankToolMatch({name, description}, search) {
  if (search.trim() === "") {
    return 1;
  }
  if (holdsWords(name, search)) {
    return 2;
  }
  return holdsWords(`${name} ${description}`, search) ? 1 : 0;
}
