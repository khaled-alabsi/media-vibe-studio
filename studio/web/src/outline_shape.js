// What the outline round a picked thing looks like: the thing's box, or its own shape where the box would run through other things.

const LINE_LIGHT_PX = 14;          // how much wider than a picked line the light round it is, in frame pixels
const MOST_SHAPE_LETTERS = 6000;   // a longer path (a country's coast) keeps its box: the outline is read again at every frame

// Give me what is drawn round one part of the picked thing: the part's box, or for a line (a route, an arrow's shaft), a filled shape (a pie's
// slice) and a slanted thing marked on a canvas (a link of an isometric scene) its own shape, since their box runs through other things.
export function describeOutline(marked) {
  const element = marked.tagName === "g" && marked.children.length === 1 ? marked.children[0] : marked;
  const style = element.ownerDocument.defaultView.getComputedStyle(element);
  const {left, top, width, height} = element.getBoundingClientRect();
  const drawnPath = element.tagName === "path" ? element.getAttribute("d") : null;
  const isLine = style.fill === "none";
  if (drawnPath && (isLine || drawnPath.length <= MOST_SHAPE_LETTERS)) {
    const {a, b, c, d, e, f} = element.getScreenCTM();
    const drawn = {shape: drawnPath, transform: `matrix(${[a, b, c, d, e, f].join(" ")})`};
    return isLine ? {...drawn, lightWidth: parseFloat(style.strokeWidth) + LINE_LIGHT_PX, lineWidth: parseFloat(style.strokeWidth)}
      : {...drawn, lightWidth: 0, drawnScale: Math.sqrt(Math.abs(a * d - b * c)) || 1};
  }
  const corners = [...(element.style.clipPath || "").matchAll(/(-?[\d.]+)px (-?[\d.]+)px/g)].map((pair) => [left + Number(pair[1]), top + Number(pair[2])]);
  if (corners.length > 2) {
    return {shape: `M${corners.map((point) => point.join(",")).join("L")}Z`, transform: "", lightWidth: 0};
  }
  return {left, top, width, height};
}
