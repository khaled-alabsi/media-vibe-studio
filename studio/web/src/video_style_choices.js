// The choices of "Draft for me" for the kind of video (a video style) and its taste (a variant of the style with its own colours, voice,
// music or scene designs), from the catalogue's `videoStyles`: [{name, fits, tastes: [{name, changes}]}].

// Give me a style's or a taste's name in words: "hardware-speed-research" is "Hardware speed research".
export const sayStyleName = (name) => {
  const words = name.replaceAll("-", " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
};

const findTasteList = (styleList, styleName) => styleList.find((entry) => entry.name === styleName)?.tastes || [];

// Give me the choices of the "Taste" menu for the chosen kind of video: the style as it is first, then each of its tastes; none when the
// kind of video has no taste, so the menu is not shown.
export function buildTasteOptions(styleList, styleName) {
  const tasteList = findTasteList(styleList, styleName);
  if (tasteList.length === 0) {
    return [];
  }
  return [{value: "", label: "The style as it is"}, ...tasteList.map((taste) => ({value: taste.name, label: sayStyleName(taste.name)}))];
}

// Give me the line under the "Taste" menu: what the chosen taste changes, or that the style is used as it is written.
export function sayTasteHelp(styleList, styleName, tasteName) {
  const changes = findTasteList(styleList, styleName).find((taste) => taste.name === tasteName)?.changes || "";
  return changes ? `Changes ${changes}` : "The model plans in the style as it is written, with none of a taste's changes.";
}
