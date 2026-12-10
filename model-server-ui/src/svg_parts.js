// Making a drawing from the server safe to show, and finding its named parts.
import DOMPurify from "dompurify";

export const MAX_PART_COUNT = 300;

// Give me the drawing without anything that runs (scripts, event handlers, outside pages), as the server's SVG text.
export function cleanSvg(svgText, purifier = DOMPurify) {
  return purifier.sanitize(svgText, {USE_PROFILES: {svg: true, svgFilters: true}, FORBID_TAGS: ["script", "foreignObject"]});
}

// Give me the cleaned drawing with each part marked `data-part="<number>"`, and the list of parts: every `<g>` and every
// element that has an id, in the order they stand in the drawing. A part with no id is named by its kind and its number.
export function findSvgParts(svgText, purifier = DOMPurify) {
  const document = new DOMParser().parseFromString(cleanSvg(svgText, purifier), "text/html");
  const root = document.body.querySelector("svg");
  if (!root) {
    return {markup: "", partList: []};
  }
  const partList = [];
  let groupCount = 0;
  for (const element of root.querySelectorAll("g, [id]")) {
    if (partList.length >= MAX_PART_COUNT) {
      break;
    }
    const tag = element.tagName.toLowerCase();
    groupCount += tag === "g" && !element.id ? 1 : 0;
    const label = element.id || `Group ${groupCount}`;
    element.setAttribute("data-part", String(partList.length));
    partList.push({number: partList.length, tag, id: element.id, label});
  }
  root.removeAttribute("width");
  root.removeAttribute("height");
  return {markup: root.outerHTML, partList};
}
