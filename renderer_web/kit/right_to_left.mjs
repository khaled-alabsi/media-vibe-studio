// Arabic words on a canvas (`book_kit`, `gramophone_sleeve`, `sheet_kit`, `thread_kit`): a tool that places words one by one must place the first word at the right,
// and its pen must run right to left so a mark at a word's end stands at its left. `studio_project_service.RIGHT_TO_LEFT_TOOLS` names the
// tools that do this; the build refuses Arabic words in any other tool that draws them one by one.
const RIGHT_TO_LEFT_LETTER = /[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFC]/;

export const isRightToLeft = (text) => RIGHT_TO_LEFT_LETTER.test(text);

// Turns one row of placed words [{text, x, width}], written left to right, so its first word stands at the right.
export function mirrorRow(wordList) {
  const left = wordList[0].x, right = wordList.at(-1).x + wordList.at(-1).width;
  wordList.forEach((word) => { word.x = left + right - word.x - word.width; });
}

// The words of a quotation between its marks: « » for Arabic words, which a right-to-left pen turns the right way.
export const inGuillemets = (words) => `«${String(words).trim().replace(/["“”«»]/g, "")}»`;

// The pen of a canvas set for these words; `x` keeps meaning the left edge of what is written.
export function setPenDirection(pen, text) {
  Object.assign(pen, {direction: isRightToLeft(text) ? "rtl" : "ltr", textAlign: "left"});
}
