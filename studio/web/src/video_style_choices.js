// The choices of "Draft for me" for the kind of video (a video style) and its type (a variant of the style with its own colours, voice,
// music or scene designs), from the catalogue's `videoStyles`: [{name, fits, types: [{name, changes}], defaultType}].

// Give me a style's or a type's name in words: "hardware-speed-research" is "Hardware speed research".
export const sayStyleName = (name) => {
  const words = name.replaceAll("-", " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
};

const findTypeList = (styleList, styleName) => styleList.find((entry) => entry.name === styleName)?.types || [];

// Give me the type the chosen kind of video starts on: its default type, or "" for the style as it is.
export const findDefaultType = (styleList, styleName) => styleList.find((entry) => entry.name === styleName)?.defaultType || "";

// Give me the choices of the "Type" menu for the chosen kind of video: the style as it is first, then each of its types, the default
// one named so; none when the kind of video has no type, so the menu is not shown.
export function buildTypeOptions(styleList, styleName) {
  const typeList = findTypeList(styleList, styleName);
  if (typeList.length === 0) {
    return [];
  }
  const defaultType = findDefaultType(styleList, styleName);
  const sayTypeChoice = (name) => (name === defaultType ? `${sayStyleName(name)} (the default)` : sayStyleName(name));
  return [{value: "", label: "The style as it is"}, ...typeList.map((type) => ({value: type.name, label: sayTypeChoice(type.name)}))];
}

// Give me the line under the "Type" menu: what the chosen type changes, or that the style is used as it is written.
export function sayTypeHelp(styleList, styleName, typeName) {
  const changes = findTypeList(styleList, styleName).find((type) => type.name === typeName)?.changes || "";
  return changes ? `Changes ${changes}` : "The model plans in the style as it is written, with none of a type's changes.";
}
