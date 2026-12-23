// The chalkboard tool's scene data changed by the editor's buttons, and the ids its actions can name. Every function
// takes a scene (or its data) and gives back a new one, never changing what it was given, so the page can save and
// show each version. The chalkboard's contract is renderer_web/templates/chalkboard.contract.json.
import {listMatrixPlaces} from "./chalk_formula.js";
import {changeEventTargets, makeFreeId} from "./project_model.js";

export const CHALK_COLOUR_LIST = ["white", "yellow", "pink", "blue", "green", "orange", "soft"];
export const FRAME_LIST = ["none", "box", "circle"];
export const MAX_PARTS = 4;                // the contract's most parts on one board
export const MAX_STAGE = 8;                // the contract's highest stage: one row for each thing a board holds
export const MAX_DRAWING_POINTS = 40;      // the contract's most points of one chalk drawing
export const CELL_KIND_LIST = [
  {key: "text", label: "Word"},
  {key: "math", label: "Formula"},
  {key: "chart", label: "Ready-made diagram"},
  {key: "plot", label: "Drawn diagram"},
];

// The ready-made diagrams, each with the settings the board reads for it, in the order the form shows them.
export const CHART_FIELD_DICT = {
  bar_chart: ["names", "values", "labels", "colour"],
  histogram: ["values", "from", "width", "curve", "labels", "colour"],
  pie_chart: ["names", "values", "colour"],
  line_chart: ["names", "values", "labels", "colour"],
  scatter_clusters: ["groups", "names", "labels", "x", "y", "colour"],
  regression: ["points", "labels", "x", "y", "colour"],
  classes: ["a", "b", "names", "boundary", "labels", "x", "y", "colour"],
  number_line: ["from", "to", "points", "interval", "open", "colour"],
  unit_circle: ["angle", "name", "colour"],
  venn: ["names", "shared", "colour"],
  network: ["names", "edges", "directed", "at", "colour"],
  triangle: ["at", "names", "angles", "sides", "colour"],
  normal_curve: ["mean", "sd", "shade", "colour"],
  vectors: ["a", "b", "names", "sum", "parallelogram", "x", "y", "labels", "colour"],
  point_3d: ["at", "name", "vector", "labels", "colour"],
};

// What a new ready-made diagram of each kind holds: the numbers the board needs to draw it.
const CHART_START_DICT = {
  bar_chart: {names: ["A", "B", "C"], values: [3, 5, 2]},
  histogram: {values: [2, 5, 8, 4, 1], from: 0, width: 1},
  pie_chart: {names: ["A", "B", "C"], values: [50, 30, 20]},
  line_chart: {names: ["Mon", "Tue", "Wed"], values: [2, 4, 3]},
  scatter_clusters: {groups: [[[1, 1], [2, 1.5]], [[4, 4], [5, 4.5]]], names: ["one", "two"]},
  regression: {points: [[1, 1], [2, 3], [3, 4], [4, 6]]},
  classes: {a: [[1, 1], [2, 2]], b: [[4, 4], [5, 3]], names: ["a", "b"]},
  number_line: {from: -2, to: 6, points: [1, 4]},
  unit_circle: {angle: 45, name: "\\theta"},
  venn: {names: ["A", "B"]},
  network: {names: ["A", "B", "C"], edges: [["A", "B"], ["B", "C"]]},
  triangle: {at: [[0, 0], [4, 0], [0, 3]], names: ["A", "B", "C"]},
  normal_curve: {mean: 0, sd: 1},
  vectors: {a: [3, 1], b: [1, 2], names: ["a", "b"], sum: "a + b"},
  point_3d: {at: [2, 3, 4], name: "P"},
};

// The pieces a drawn diagram is built of, each with the label the form shows for it and the least a new one holds.
export const PLOT_PIECE_LIST = [
  {key: "points", label: "Points", start: {at: [1, 1], name: "A"}},
  {key: "lines", label: "Lines and arrows", start: {through: [[0, 0], [3, 2]]}},
  {key: "curves", label: "Curves", start: {through: [[0, 0], [1, 1], [2, 4]]}},
  {key: "areas", label: "Shaded areas", start: {through: [[0, 0], [2, 0], [2, 2]]}},
  {key: "bars", label: "Bars", start: {at: 1, height: 2}},
  {key: "circles", label: "Circles", start: {centre: [0, 0], radius: 1}},
  {key: "arcs", label: "Arcs", start: {centre: [0, 0], radius: 1, from: 0, to: 90}},
  {key: "angles", label: "Angles", start: {at: [0, 0], from: [2, 0], to: [0, 2]}},
  {key: "texts", label: "Words on the diagram", start: {at: [1, 1], text: "here"}},
  {key: "clusters", label: "Rings round groups of points", start: {group: "g"}},
];

const isPair = (value) => Array.isArray(value) && value.length === 2 && value.every((number) => typeof number === "number");

// Give me where a piece of a drawn diagram stands: its first place (a point's `at`, a line's first point, a circle's
// centre, a bar's `at` as [at, 0]), or null when it has none.
function findFirstPlace(item) {
  if (typeof item.at === "number") {
    return [item.at, 0];
  }
  return [item.at, item.centre, (item.through || [])[0]].find(isPair) || null;
}

// Give me a new piece of the kind `piece` (an entry of PLOT_PIECE_LIST) that starts one unit to the right of the last one
// in `itemList`, so it does not hide under it; a point named by a letter takes the next letter. With no piece before it,
// it starts as `piece.start` says.
export function startPieceNear(piece, itemList) {
  const fresh = JSON.parse(JSON.stringify(piece.start));
  const last = itemList[itemList.length - 1];
  const lastPlace = last ? findFirstPlace(last) : null;
  const startPlace = findFirstPlace(fresh);
  if (!lastPlace || !startPlace) {
    return fresh;
  }
  const [dx, dy] = [lastPlace[0] + 1 - startPlace[0], lastPlace[1] - startPlace[1]];
  const shift = (pair) => [pair[0] + dx, pair[1] + dy];
  for (const key of Object.keys(fresh)) {
    if (key === "at" && typeof fresh.at === "number") {
      fresh.at += dx;
    } else if (isPair(fresh[key])) {
      fresh[key] = shift(fresh[key]);
    } else if (Array.isArray(fresh[key]) && fresh[key].every(isPair)) {
      fresh[key] = fresh[key].map(shift);
    }
  }
  if (typeof fresh.name === "string" && /^[A-Y]$/.test(last.name || "")) {
    fresh.name = String.fromCharCode(last.name.charCodeAt(0) + 1);
  }
  return fresh;
}

export function findCellKind(cell) {
  return CELL_KIND_LIST.find((kind) => cell[kind.key] !== undefined)?.key || "text";
}

// Give me the limits the form counts and stops at, as the chalkboard's contract (its data schema) gives them: the
// longest word, meaning, sentence, word to ring, part name and part heading, and the most cells, arrows and sentences.
export function readBoardLimits(dataSchema) {
  const {cells, arrows, sentences, drawings, parts, part_titles: partTitles} = dataSchema.properties;
  const cellProperties = cells.items.properties;
  const sentenceProperties = sentences.items.properties;
  return {
    wordChars: cellProperties.text.maxLength,
    noteChars: cellProperties.note.maxLength,
    sentenceChars: sentenceProperties.text.maxLength,
    markWordChars: sentenceProperties.mark_word.maxLength,
    partChars: parts.items.maxLength,
    headingChars: partTitles.additionalProperties.maxLength,
    cellCount: cells.maxItems,
    arrowCount: arrows.maxItems,
    sentenceCount: sentences.maxItems,
    drawingCount: drawings.maxItems,
    plotPointCount: cellProperties.plot.properties.points.maxItems,
  };
}

// Give me the least a cell holds for one kind of content.
function buildEmptyContent(kind) {
  switch (kind) {
    case "math":
      return "";
    case "chart":
      return {kind: "bar_chart", ...CHART_START_DICT.bar_chart};
    case "plot":
      return {axes: "2d", x: [-1, 5], y: [-1, 5]};
    default:
      return "";
  }
}

// Give me a new cell of one kind, with an id no cell of the board uses. It takes the order after the highest one in use (up
// to the board's last), so it stands after what is on the board and adding it moves none of them.
export function buildEmptyCell(kind, cellList) {
  const base = {text: "word", math: "formula", chart: "chart", plot: "diagram"}[kind];
  const highestStage = Math.max(0, ...cellList.map((cell) => cell.stage ?? 1));
  return {id: makeFreeId(cellList.map((cell) => cell.id), base), [kind]: buildEmptyContent(kind), stage: Math.min(MAX_STAGE, highestStage + 1)};
}

// Give me the cell holding another kind of content: the id, frame, colours, stage and part stay, the old content goes.
export function switchCellKind(cell, kind) {
  const kept = {...cell};
  for (const old of CELL_KIND_LIST) {
    delete kept[old.key];
  }
  return {...kept, [kind]: buildEmptyContent(kind)};
}

// Give me the chart's settings for another kind: the kind's own numbers, the colour and the axes' names kept.
export function switchChartKind(chart, kind) {
  const kept = {};
  for (const key of ["colour", "labels"]) {
    if (chart[key] !== undefined && CHART_FIELD_DICT[kind].includes(key)) {
      kept[key] = chart[key];
    }
  }
  return {kind, ...CHART_START_DICT[kind], ...kept};
}

export function moveItem(itemList, index, direction) {
  const target = index + direction;
  if (target < 0 || target >= itemList.length) {
    return itemList;
  }
  const moved = [...itemList];
  [moved[index], moved[target]] = [moved[target], moved[index]];
  return moved;
}

// Give me the cell list with a copy of the cell at `index` right after it, under an id of its own.
export function duplicateCell(cellList, index) {
  const copy = {...JSON.parse(JSON.stringify(cellList[index])), id: makeFreeId(cellList.map((cell) => cell.id), cellList[index].id)};
  return [...cellList.slice(0, index + 1), copy, ...cellList.slice(index + 1)];
}

// Is this target the id, or a step or a place of it (`id:2`, `id:row 1`)?
function isTargetOf(target, id) {
  const text = String(target);
  return text === id || text.startsWith(`${id}:`);
}

// Give me the arrow end renamed: `old` or `old:row 1` becomes `new` or `new:row 1`.
function renameEnd(end, oldId, newId) {
  const text = String(end);
  return isTargetOf(text, oldId) ? `${newId}${text.slice(oldId.length)}` : end;
}

// Give me the scene with the cell or the sentence `oldId` called `newId` everywhere it is named: the arrows' ends and
// the animations' actions.
export function renameItemId(scene, kind, oldId, newId) {
  const listKey = kind === "cell" ? "cells" : "sentences";
  const data = {...scene.data};
  data[listKey] = (data[listKey] || []).map((item) => (item.id === oldId ? {...item, id: newId} : item));
  if (kind === "cell") {
    data.arrows = (data.arrows || []).map((arrow) => ({...arrow, from: renameEnd(arrow.from, oldId, newId), to: renameEnd(arrow.to, oldId, newId)}));
  }
  return changeEventTargets({...scene, data}, (target) => {
    const text = String(target);
    if (text.includes("->")) {                 // an arrow, named by its two ends
      const [from, to] = text.split("->");
      return `${renameEnd(from, oldId, newId)}->${renameEnd(to, oldId, newId)}`;
    }
    return renameEnd(text, oldId, newId);
  });
}

// Give me the scene without the cell or sentence `id`: its arrows go with it, and so does every action's target on it.
export function removeItem(scene, kind, id) {
  const listKey = kind === "cell" ? "cells" : "sentences";
  const data = {...scene.data, [listKey]: (scene.data[listKey] || []).filter((item) => item.id !== id)};
  if (kind === "cell") {
    data.arrows = (scene.data.arrows || []).filter((arrow) => !isTargetOf(arrow.from, id) && !isTargetOf(arrow.to, id));
  }
  const arrowIdSet = new Set((scene.data.arrows || []).filter((arrow) => isTargetOf(arrow.from, id) || isTargetOf(arrow.to, id))
    .map((arrow) => `${arrow.from}->${arrow.to}`));
  return changeEventTargets({...scene, data}, (target) => (typeof target === "string"
    && (isTargetOf(target, id) || arrowIdSet.has(target)) ? undefined : target));
}

// Give me the scene's arrow ids as the actions name them: `from->to`.
export function findArrowId(arrow) {
  return `${arrow.from}->${arrow.to}`;
}

// Give me the scene without the arrow at `index`: an action naming it loses that target.
export function removeArrow(scene, index) {
  const arrow = scene.data.arrows[index];
  const data = {...scene.data, arrows: scene.data.arrows.filter((_, place) => place !== index)};
  return changeEventTargets({...scene, data}, (target) => (target === findArrowId(arrow) ? undefined : target));
}

// Give me the scene with the arrow at `index` replaced: an action naming the old arrow now names the new one.
export function replaceArrow(scene, index, arrow) {
  const old = scene.data.arrows[index];
  const arrows = scene.data.arrows.map((entry, place) => (place === index ? arrow : entry));
  return changeEventTargets({...scene, data: {...scene.data, arrows}},
                            (target) => (target === findArrowId(old) ? findArrowId(arrow) : target));
}

// Give me the scene with the part `oldName` called `newName`: the parts, each cell's and sentence's part, the heading,
// the part the camera starts on, and the `go` actions.
export function renamePart(scene, oldName, newName) {
  const data = {...scene.data};
  data.parts = (data.parts || []).map((name) => (name === oldName ? newName : name));
  const rename = (item) => (item.part === oldName ? {...item, part: newName} : item);
  data.cells = (data.cells || []).map(rename);
  data.sentences = (data.sentences || []).map(rename);
  if (data.part_titles && oldName in data.part_titles) {
    const {[oldName]: title, ...rest} = data.part_titles;
    data.part_titles = {...rest, [newName]: title};
  }
  if (data.starts_on === oldName) {
    data.starts_on = newName;
  }
  return changeEventTargets({...scene, data}, (target) => (target === oldName ? newName : target),
                            (event) => event.action === "go");
}

// Give me the scene without the part `name`: what stood on it goes back to the first part.
export function removePart(scene, name) {
  const data = {...scene.data};
  data.parts = (data.parts || []).filter((part) => part !== name);
  const unset = (item) => {
    if (item.part !== name) {
      return item;
    }
    const {part, ...rest} = item;
    return rest;
  };
  data.cells = (data.cells || []).map(unset);
  data.sentences = (data.sentences || []).map(unset);
  if (data.part_titles) {
    const {[name]: gone, ...rest} = data.part_titles;
    if (Object.keys(rest).length) {
      data.part_titles = rest;
    } else {
      delete data.part_titles;
    }
  }
  if (data.starts_on === name) {
    delete data.starts_on;
  }
  if (data.parts.length === 0) {
    delete data.parts;
    delete data.starts_on;
  }
  return changeEventTargets({...scene, data}, (target) => (target === name ? undefined : target),
                            (event) => event.action === "go");
}

// Give me how many steps a ready-made or drawn diagram is drawn in: the cell's own id writes step 1, `<id>:2` the next.
export function countDiagramSteps(cell) {
  if (cell.chart) {
    const chart = cell.chart;
    const valueCount = (chart.values || []).length;
    switch (chart.kind) {
      case "bar_chart":
      case "pie_chart":
        return 1 + valueCount;
      case "histogram":
        return chart.curve === false ? 2 : 3;
      case "line_chart":
      case "regression":
      case "number_line":
      case "unit_circle":
      case "triangle":
        return 3;
      case "scatter_clusters":
        return 2 + (chart.groups || []).length;
      case "classes":
        return 5;
      case "venn":
        return 1 + (chart.names || []).length;
      case "network":
        return 1 + (chart.edges || []).length;
      case "normal_curve":
        return 4;
      case "vectors":
        return chart.parallelogram === false ? 4 : 5;
      case "point_3d":
        return chart.vector === false ? 2 : 3;
      default:
        return 1;
    }
  }
  if (cell.plot) {
    let last = 1;
    for (const piece of PLOT_PIECE_LIST) {
      for (const entry of cell.plot[piece.key] || []) {
        const step = Number(entry.step);
        if (Number.isFinite(step) && step > last) {
          last = Math.floor(step);
        }
      }
    }
    return last;
  }
  return 1;
}

// Give me the ids an action writes a diagram's later steps by: `chart:2`, `chart:3` ...
export function listStepIds(cell) {
  const idList = [];
  for (let step = 2; step <= countDiagramSteps(cell); step += 1) {
    idList.push(`${cell.id}:${step}`);
  }
  return idList;
}

// Give me every place in a formula's matrices as an arrow's end or the laser dot names it: `A:row 1`.
export function listCellPlaceIds(cell) {
  return cell.math ? listMatrixPlaces(cell.math).map((place) => `${cell.id}:${place}`) : [];
}

// Give me the ends an arrow can start or stop at: every cell, and every place in a formula's matrices.
export function listArrowEnds(data) {
  const cellList = data.cells || [];
  return {
    cellIdList: cellList.map((cell) => cell.id),
    placeIdList: cellList.flatMap(listCellPlaceIds),
  };
}

// Give me the ids an action of the chalkboard can name, in groups: [{title, idList}]. A group with nothing in it is left out.
export function groupActionTargets(actionName, data) {
  const cellList = data.cells || [];
  const cells = {title: "Words, formulas and diagrams", idList: cellList.map((cell) => cell.id)};
  const steps = {title: "Later steps of a diagram", idList: cellList.flatMap(listStepIds)};
  const sentences = {title: "Sentences", idList: (data.sentences || []).map((sentence) => sentence.id)};
  const arrows = {title: "Arrows", idList: (data.arrows || []).map(findArrowId)};
  const places = {title: "Rows, columns and entries of a matrix", idList: cellList.flatMap(listCellPlaceIds)};
  const parts = {title: "Parts of the board", idList: data.parts || []};
  const byAction = {
    write: [cells, steps, sentences],
    arrow: [arrows],
    erase: [arrows],
    point: [cells, places, sentences],
    mark: [cells, sentences],
    go: [parts],
  };
  return (byAction[actionName] || [cells, steps, sentences, arrows, places, parts]).filter((group) => group.idList.length > 0);
}

const NAME_CHARS = 30;                   // a card's title shows this much of a long formula

// Give me the name a person reads for a cell: what it holds and, for a word or a formula, what is written ("Word: Hallo").
// Each ready-made diagram's kind in a teacher's words, in the contract's order; the page names a diagram by it.
export const CHART_KIND_NAMES = {
  bar_chart: "Bar chart", histogram: "Histogram", pie_chart: "Pie chart", line_chart: "Line chart",
  scatter_clusters: "Groups of points", regression: "Points and a best-fit line", classes: "Two classes split by a line",
  number_line: "Number line", unit_circle: "Unit circle", venn: "Venn diagram", network: "Network of dots and lines",
  triangle: "Triangle", normal_curve: "Bell curve", vectors: "Arrows from the origin", point_3d: "A point in 3D",
};

const LATEX_SYMBOLS = {
  alpha: "α", beta: "β", gamma: "γ", delta: "δ", epsilon: "ε", theta: "θ", lambda: "λ", mu: "μ", pi: "π", sigma: "σ",
  phi: "φ", omega: "ω", Delta: "Δ", Sigma: "Σ", Omega: "Ω", cdot: "·", times: "×", div: "÷", pm: "±", leq: "≤",
  geq: "≥", neq: "≠", approx: "≈", infty: "∞", to: "→", rightarrow: "→", sum: "Σ", int: "∫", prod: "∏", lim: "lim",
  circ: "°", cdots: "⋯", ldots: "…", vec: "",
};
const SUPERSCRIPTS = {"0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹",
                      "n": "ⁿ", "+": "⁺", "-": "⁻"};
const SUBSCRIPTS = {"0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄", "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉",
                    "n": "ₙ", "i": "ᵢ", "+": "₊", "-": "₋"};

// Give me a formula's LaTeX as a person reads it on one line: `\frac{1}{2}` as `1/2`, `x^{2}` as `x²`, `\sqrt{x}` as
// `√x`, a matrix as `(matrix)`, a Greek letter as its sign; the page names a formula by it, never by its LaTeX.
export function sayFormula(latex) {
  let text = String(latex || "");
  // a matrix by its numbers, a row's entries apart and the rows after a semicolon, so two matrices read apart
  text = text.replace(/\\begin\{[pbv]?matrix\}([\s\S]*?)\\end\{[pbv]?matrix\}/g, (_, inside) => `(${inside.split("\\\\")
    .map((row) => row.split("&").map((entry) => entry.trim()).join(" ")).filter((row) => row !== "").join("; ")})`);
  for (let round = 0; round < 4; round += 1) {   // pieces inside pieces: a fraction in a root
    text = text.replace(/\\frac\{([^{}]*)\}\{([^{}]*)\}/g, (_, top, bottom) => `${top.length > 1 ? `(${top})` : top}/${bottom.length > 1 ? `(${bottom})` : bottom}`)
               .replace(/\\sqrt\[([^\]]*)\]\{([^{}]*)\}/g, (_, index, inside) => `${index === "3" ? "∛" : `${index}√`}${inside.length > 1 ? `(${inside})` : inside}`)
               .replace(/\\sqrt\{([^{}]*)\}/g, (_, inside) => `√${inside.length > 1 ? `(${inside})` : inside}`)
               .replace(/\\(?:mathrm|text|mathbf|vec|overline|hat)\{([^{}]*)\}/g, "$1");
  }
  const lift = (inside, table, mark) => ([...inside].every((sign) => table[sign]) ? [...inside].map((sign) => table[sign]).join("") : `${mark}(${inside})`);
  text = text.replace(/\^\{([^{}]*)\}/g, (_, inside) => lift(inside, SUPERSCRIPTS, "^"))
             .replace(/\^([0-9a-z+-])/g, (_, inside) => lift(inside, SUPERSCRIPTS, "^"))
             .replace(/_\{([^{}]*)\}/g, (_, inside) => lift(inside, SUBSCRIPTS, "_"))
             .replace(/_([0-9a-z])/g, (_, inside) => lift(inside, SUBSCRIPTS, "_"));
  text = text.replace(/\\left|\\right|\\,|\\;|\\!/g, "").replace(/\\([A-Za-z]+)/g, (whole, name) => (name in LATEX_SYMBOLS ? LATEX_SYMBOLS[name] : name));
  return text.replace(/[{}]/g, "").replace(/\s+/g, " ").trim();
}

export function sayCellName(cell) {
  const kind = findCellKind(cell);
  const label = kind === "chart" && cell.chart && CHART_KIND_NAMES[cell.chart.kind] ? CHART_KIND_NAMES[cell.chart.kind]
    : CELL_KIND_LIST.find((item) => item.key === kind).label;
  const written = kind === "text" ? String(cell.text || "").trim() : kind === "math" ? sayFormula(cell.math) : null;
  if (written === null) {
    return label;
  }
  if (written === "") {
    return `${label} (still empty)`;
  }
  return `${label}: ${written.length > NAME_CHARS ? `${written.slice(0, NAME_CHARS - 1)}…` : written}`;
}

// Give me the name of a cell's boxes, by what it holds and its place among the cells that hold the same ("Word 2", "Formula 1"): it
// stays the same while the person types, so a screen reader and a test find the box by it.
export function sayCellPlace(cellList, index) {
  const kind = findCellKind(cellList[index]);
  const label = CELL_KIND_LIST.find((item) => item.key === kind).label;
  return `${label} ${cellList.slice(0, index + 1).filter((cell) => findCellKind(cell) === kind).length}`;
}

// The board page names each piece it draws by what it is and whose it is (`cell:hallo`, `frame:hallo`, `line:s1`,
// `arrow:a->b`, `heading:plural`, `title`); a piece of a cell can carry a step after its id (`cell:bars:bar 2`).
const CELL_PIECE_LIST = ["cell", "frame", "note"];
const SENTENCE_PIECE_LIST = ["sentence", "line"];
const PART_PIECE_LIST = ["heading", "heading-line"];

// Give me the thing of the scene a piece the board drew belongs to, as {kind, id} with kind `cell`, `sentence`,
// `arrow`, `part` or `board` (the title); null when the scene holds no such thing.
export function findBoardItemOfPiece(data, pieceId) {
  if (pieceId === "title" || pieceId === "title-line") {
    return {kind: "board", id: "title"};
  }
  const cut = pieceId.indexOf(":");
  if (cut < 0) {
    return null;
  }
  const [prefix, rest] = [pieceId.slice(0, cut), pieceId.slice(cut + 1)];
  const cellId = (data.cells || []).map((cell) => cell.id).filter((id) => rest === id || rest.startsWith(`${id}:`))
    .sort((first, second) => second.length - first.length)[0];
  const isSentence = (data.sentences || []).some((sentence) => sentence.id === rest);
  if (CELL_PIECE_LIST.includes(prefix) || (prefix === "mark" && !isSentence)) {
    return cellId === undefined ? null : {kind: "cell", id: cellId};
  }
  if (SENTENCE_PIECE_LIST.includes(prefix) || prefix === "mark") {
    return isSentence ? {kind: "sentence", id: rest} : null;
  }
  if (prefix === "arrow") {
    return (data.arrows || []).some((arrow) => findArrowId(arrow) === rest) ? {kind: "arrow", id: rest} : null;
  }
  if (PART_PIECE_LIST.includes(prefix)) {
    return (data.parts || []).includes(rest) ? {kind: "part", id: rest} : null;
  }
  if (prefix === "drawing") {
    return (data.drawings || []).some((drawing) => drawing.id === rest) ? {kind: "drawing", id: rest} : null;
  }
  return null;
}

// Give me the words that name an arrow's end: the word or formula written in the cell it points at, else the end as it is written.
// A place in a matrix (`A:row 1`, `A:entry 1 2`) or a diagram's step (`A:2`) is said with its cell's name: "x², row 1",
// "x², row 1 column 2", "Pie chart, step 2".
export function sayArrowEnd(data, end) {
  const text = String(end);
  const cellList = data.cells || [];
  const sayCell = (cell) => (cell.text ? String(cell.text).trim() : cell.math ? sayFormula(cell.math) : sayCellName(cell));
  const cell = cellList.find((candidate) => candidate.id === text);
  if (cell) {
    return sayCell(cell) || text;
  }
  const owner = cellList.find((candidate) => text.startsWith(`${candidate.id}:`));
  if (!owner) {
    return text;
  }
  const place = text.slice(owner.id.length + 1);
  const entry = place.match(/^entry (\d+) (\d+)$/);
  const placeWords = entry ? `row ${entry[1]} column ${entry[2]}` : /^\d+$/.test(place) ? `step ${place}` : place;
  return `${sayCell(owner)}, ${placeWords}`;
}

// Give me the name a person reads for a thing picked on the board ({kind, id} from findBoardItemOfPiece): "Word: ich",
// "Sentence: ich + du = wir", "Arrow: ich to du", "Part: Plural", "The board's title".
export function sayBoardItem(data, item) {
  if (item.kind === "cell") {
    const cell = (data.cells || []).find((candidate) => candidate.id === item.id);
    return cell ? sayCellName(cell) : item.id;
  }
  if (item.kind === "sentence") {
    const sentence = (data.sentences || []).find((candidate) => candidate.id === item.id);
    return `Sentence: ${sentence ? String(sentence.text || "").trim() || "(still empty)" : item.id}`;
  }
  if (item.kind === "arrow") {
    const arrow = (data.arrows || []).find((candidate) => findArrowId(candidate) === item.id);
    return arrow ? `Arrow: ${sayArrowEnd(data, arrow.from)} to ${sayArrowEnd(data, arrow.to)}` : "Arrow";
  }
  if (item.kind === "part") {
    return `Part: ${(data.part_titles || {})[item.id] || item.id}`;
  }
  if (item.kind === "drawing") {
    return sayDrawing(data, item.id);
  }
  return "The board's title";
}

// Does the scene still hold the thing `item` ({kind, id}): a thing picked on the board and then removed or renamed is no longer picked.
export function hasBoardItem(data, item) {
  if (item.kind === "cell" || item.kind === "sentence") {
    return (data[`${item.kind}s`] || []).some((thing) => thing.id === item.id);
  }
  if (item.kind === "arrow") {
    return (data.arrows || []).some((arrow) => findArrowId(arrow) === item.id);
  }
  if (item.kind === "drawing") {
    return (data.drawings || []).some((drawing) => drawing.id === item.id);
  }
  return item.kind === "part" ? (data.parts || []).includes(item.id) : item.kind === "board";
}

// The things the row under the board adds, in its order: a cell's kind, a sentence or an arrow.
// Each add of the row under the board, with the line its button's tooltip says about what it adds.
export const BOARD_ADD_LIST = [
  {key: "text", label: "Word", about: "A short word in big chalk; it can sit in a box or a circle, with its meaning written small under it."},
  {key: "math", label: "Formula", about: "A formula written by hand: fractions, powers, roots, matrices, from the maths keys."},
  {key: "sentence", label: "Sentence", about: "A line of chalk words; it can be underlined, or one of its words ringed."},
  {key: "chart", label: "Ready-made diagram", about: "A bar chart, a pie, a number line and 12 other diagrams, from their numbers."},
  {key: "plot", label: "Drawn diagram", about: "Axes with your own points, lines, curves and shapes."},
  {key: "arrow", label: "Arrow", about: "Drag from one word, formula or diagram to another to draw an arrow between them."},
];
const ARROW_WAITS_HINT = "An arrow joins two things on the board: add a second one first.";

// Give me the adds the row under the board offers for `data`: each {key, label, isBlocked, hint}. A kind the board already
// holds as many of as it may (`limits` from readBoardLimits) stays in the row, blocked, so the row keeps its size; an arrow is
// also blocked until two things stand on the board.
export function listBoardAddChoices(data, limits) {
  const countOf = {cell: (data.cells || []).length, sentence: (data.sentences || []).length, arrow: (data.arrows || []).length};
  const roomOf = {cell: limits.cellCount, sentence: limits.sentenceCount, arrow: limits.arrowCount};
  const fullHintOf = {cell: `The board holds ${limits.cellCount} words, formulas and diagrams: remove one first.`,
                      sentence: `The board holds ${limits.sentenceCount} sentences: remove one first.`,
                      arrow: `The board holds ${limits.arrowCount} arrows: remove one first.`};
  const listOf = (key) => (key === "sentence" || key === "arrow" ? key : "cell");
  return BOARD_ADD_LIST.map((choice) => {
    const list = listOf(choice.key);
    if (countOf[list] >= roomOf[list]) {
      return {...choice, isBlocked: true, hint: fullHintOf[list]};
    }
    const isBlocked = choice.key === "arrow" && countOf.cell < 2;
    return {...choice, isBlocked, hint: isBlocked ? ARROW_WAITS_HINT : undefined};
  });
}

// Give me the place (from 0) of the first animation whose `write` names the thing `id`, or a step or a place of it
// (`id:2`, `id:row 1`), or -1 when no animation writes it: then it is on the board from the first frame.
export function findWritingAnimation(animationList, id) {
  return animationList.findIndex((animation) => (animation.events || []).some(
    (event) => event.action === "write" && (event.targets || []).some((target) => isTargetOf(target, String(id)))));
}

// Give me the place (from 0) of the first animation that brings the thing `item` ({kind, id}) onto the board: the one
// that draws an arrow by its `arrow` action, the one that writes anything else; -1 when none does.
export function findShowingAnimation(animationList, item) {
  if (item.kind !== "arrow") {
    return findWritingAnimation(animationList, item.id);
  }
  return animationList.findIndex((animation) => (animation.events || []).some(
    (event) => event.action === "arrow" && (event.targets || []).map(String).includes(String(item.id))));
}

// Give me the place of the first animation that writes the arrow end `end` (`M:row 1` is written with `M`), or -1.
function findEndWriting(animationList, end) {
  return animationList.findIndex((animation) => (animation.events || []).some(
    (event) => event.action === "write" && (event.targets || []).some((target) => isTargetOf(end, String(target)))));
}

// Give me the animations with the new arrow `id` (`from->to`) drawn by the animation that writes the later of its two
// ends (the first animation when both stand on the board from the start), by its `arrow` action or a new one.
function drawAddedArrow(animationList, id) {
  if (animationList.length === 0) {
    return animationList;
  }
  const [from, to] = id.split("->");
  const drawIndex = Math.max(0, findEndWriting(animationList, from), findEndWriting(animationList, to));
  return animationList.map((animation, index) => {
    if (index !== drawIndex) {
      return animation;
    }
    const eventList = animation.events || [];
    const arrowIndex = eventList.findIndex((event) => event.action === "arrow");
    return {...animation, events: arrowIndex < 0 ? [...eventList, {action: "arrow", targets: [id]}]
      : eventList.map((event, at) => (at === arrowIndex ? {...event, targets: [...(event.targets || []), id]} : event))};
  });
}

// Give me the animations with the thing just added (`item`, {kind, id}) written by the first animation that has no action
// yet, or by a new animation at the end when every one has an action, so it never stands on the board before the first
// word; a new arrow is drawn once both its ends are written. A diagram's later steps (`stepIds`, `chart:2` ...) are written
// with it, so its labels never stand on the board before the diagram.
export function writeAddedThing(animationList, item, stepIds = []) {
  if (item.kind === "arrow") {
    return drawAddedArrow(animationList, item.id);
  }
  const write = {action: "write", targets: [item.id, ...stepIds]};
  const emptyIndex = animationList.findIndex((animation) => (animation.events || []).length === 0);
  if (emptyIndex < 0) {
    return [...animationList, {words: "", mood: "calm", events: [write]}];
  }
  return animationList.map((animation, index) => (index === emptyIndex ? {...animation, events: [write]} : animation));
}

// Give me the animations with the new drawing `item` written right after the thing `nearId` it was drawn at (a line under
// a sentence), in the animation that writes that thing; drawn near nothing, or near a thing no animation writes, it is
// written as any added thing (`writeAddedThing`).
export function writeAddedDrawing(animationList, item, nearId) {
  const nearIndex = nearId ? findWritingAnimation(animationList, nearId) : -1;
  if (nearIndex < 0) {
    return writeAddedThing(animationList, item);
  }
  return animationList.map((animation, index) => {
    if (index !== nearIndex) {
      return animation;
    }
    const writeIndex = (animation.events || []).findIndex((event) => event.action === "write"
      && (event.targets || []).some((target) => isTargetOf(target, String(nearId))));
    return {...animation, events: animation.events.map((event, at) => {
      if (at !== writeIndex) {
        return event;
      }
      const targetList = event.targets || [];
      const after = targetList.reduce((found, target, at) => (isTargetOf(target, String(nearId)) ? at : found), -1) + 1;
      return {...event, targets: [...targetList.slice(0, after), item.id, ...targetList.slice(after)]};
    })};
  });
}

// Give me the animations with the targets of action `eventIndex` of the animation at `index` set to `targetList`: a thing
// a `write` takes is taken out of every other write, since the board writes a thing once; another write left with no
// target by this is removed. The action being set stays even with no target, while the person chooses its next one.
export function setChalkTargets(animationList, index, eventIndex, targetList) {
  const event = animationList[index].events[eventIndex];
  const isWrite = event.action === "write";
  const oldSet = new Set((event.targets || []).map(String));
  const addedSet = new Set(targetList.map(String).filter((id) => !oldSet.has(id)));
  return animationList.map((animation, place) => {
    const eventList = (animation.events || []).map((other, at) => {
      if (place === index && at === eventIndex) {
        return {...other, targets: targetList};
      }
      if (!isWrite || other.action !== "write" || !(other.targets || []).some((target) => addedSet.has(String(target)))) {
        return other;
      }
      return {...other, targets: other.targets.filter((target) => !addedSet.has(String(target)))};
    });
    const kept = eventList.filter((other, at) => (other.targets || []).length > 0 || (animation.events || []).includes(other)
                                                || (place === index && at === eventIndex));
    return kept.length === eventList.length && eventList.every((other, at) => other === (animation.events || [])[at]) ? animation : {...animation, events: kept};
  });
}

// Where the thing `item` ({kind, id}) stands on a board of several parts, as {part, title, index}: its part's name, the
// heading the board writes for it, and the first animation whose camera shows that part (the one that writes the thing,
// since the camera follows the hand, else the first whose `go` names the part; -1 when none). Null on a board of one part.
export function findPartOfItem(scene, item) {
  const data = scene.data || {};
  const partList = data.parts || [];
  if (partList.length < 2 || !WRITTEN_KIND_LIST.includes(item.kind)) {
    return null;
  }
  const thing = (data[`${item.kind}s`] || []).find((each) => String(each.id) === String(item.id));
  const part = thing && thing.part ? thing.part : partList[0];
  const animationList = scene.animations || [];
  const writeIndex = findWritingAnimation(animationList, item.id);
  const goIndex = animationList.findIndex((animation) => (animation.events || []).some(
    (event) => event.action === "go" && (event.targets || []).map(String).includes(part)));
  return {part, title: (data.part_titles || {})[part] || part, index: writeIndex >= 0 ? writeIndex : goIndex};
}

// The kinds of things a `write` brings onto the board, each kept in the data's list of its name plus "s".
export const WRITTEN_KIND_LIST = ["cell", "sentence", "drawing"];

// The actions that bring a thing onto the board: a `write` writes a word, a formula, a sentence or a drawing, an `arrow`
// draws an arrow. What none of them names stands on the board from the first frame.
const APPEARING_ACTIONS = new Set(["write", "arrow"]);

// Give me the place (from 0) of the first animation whose `action` (`write` or `arrow`) brings in the thing `id`, or -1.
export function findAppearingAnimation(animationList, id, action) {
  return action === "write" ? findWritingAnimation(animationList, id) : animationList.findIndex((animation) => (animation.events || []).some(
    (event) => event.action === action && (event.targets || []).map(String).includes(String(id))));
}

// Give me the animations with `target` taken out of every `action` event (an event left with no target goes), then
// added to the animation at `index`: at the end of its first such event (`isFirst` puts it at the start), or as a new
// event when it has none. An `index` of -1 leaves it out: the board then shows it from the first frame.
function placeAppearance(animationList, target, action, index, isFirst = false) {
  const text = String(target);
  return animationList.map((animation, place) => {
    const takenList = (animation.events || []).map((event) => (event.action === action && (event.targets || []).map(String).includes(text)
      ? {...event, targets: event.targets.filter((each) => String(each) !== text)} : event))
      .filter((event) => (event.targets || []).length > 0 || (animation.events || []).includes(event));
    if (place !== index) {
      return takenList.length === (animation.events || []).length && takenList.every((event, at) => event === animation.events[at])
        ? animation : {...animation, events: takenList};
    }
    const eventIndex = takenList.findIndex((event) => event.action === action);
    if (eventIndex < 0) {
      return {...animation, events: isFirst ? [{action, targets: [target]}, ...takenList] : [...takenList, {action, targets: [target]}]};
    }
    return {...animation, events: takenList.map((event, at) => (at !== eventIndex ? event
      : {...event, targets: isFirst ? [target, ...event.targets] : [...event.targets, target]}))};
  });
}

// Give me the animations with the thing `id` brought in by the animation at `index` (-1: on the board from the start)
// and by no other: the Picked card's "Written in" choice. `action` is `write`, or `arrow` for an arrow.
export function moveWritingTo(animationList, id, index, action = "write") {
  return placeAppearance(animationList, id, action, index);
}

// The things each animation brings onto the board, in the order the chalk writes them: one entry per animation,
// {index, list: [{action, target}]}, `target` as the action names it (`M:2` for a diagram's second step).
export function listAppearances(animationList) {
  return animationList.map((animation, index) => ({index, list: (animation.events || []).filter((event) => APPEARING_ACTIONS.has(event.action))
    .flatMap((event) => (event.targets || []).map((target) => ({action: event.action, target: String(target)})))}));
}

// Give me the animations with `target` of an `action` event of the animation at `index` moved one place earlier (`step`
// -1) or later (1): past its neighbour in the same action, or, from the first or last place, into the animation before
// (at its end) or after (at its start). Unchanged at the first place of the first animation and the last of the last.
export function moveAppearance(animationList, index, action, target, step) {
  const eventList = animationList[index].events || [];
  const eventIndex = eventList.findIndex((event) => event.action === action && (event.targets || []).map(String).includes(String(target)));
  if (eventIndex < 0) {
    return animationList;
  }
  const targetList = eventList[eventIndex].targets;
  const at = targetList.map(String).indexOf(String(target));
  const next = at + step;
  if (next >= 0 && next < targetList.length) {
    const swapped = [...targetList];
    [swapped[at], swapped[next]] = [swapped[next], swapped[at]];
    return animationList.map((animation, place) => (place !== index ? animation
      : {...animation, events: eventList.map((event, each) => (each === eventIndex ? {...event, targets: swapped} : event))}));
  }
  const otherIndex = index + step;
  if (otherIndex < 0 || otherIndex >= animationList.length) {
    return animationList;
  }
  return placeAppearance(animationList, targetList[at], action, otherIndex, step > 0);
}

// Give me the cells with the cell `id` set `step` orders earlier (-1) or later (1) on the board, kept from 1 to MAX_STAGE.
export function shiftCellOrder(cellList, id, step) {
  return cellList.map((cell) => (cell.id === id ? {...cell, stage: Math.min(MAX_STAGE, Math.max(1, (cell.stage ?? 1) + step))} : cell));
}

// Give me the board with one new thing of kind `key` (a BOARD_ADD_LIST key) added, as {data, item, undoLabel}: `item` is the
// new thing as the board picks it ({kind, id}), `undoLabel` the words of the Undo notice. A new arrow starts at the picked
// thing when it is a word, a formula or a diagram (`picked`, {kind, id} or null), else at the first one, and ends at another.
export function addBoardThing(data, key, picked) {
  const label = BOARD_ADD_LIST.find((choice) => choice.key === key).label;
  const undoLabel = `${label} added`;
  if (key === "sentence") {
    const sentenceList = data.sentences || [];
    const id = makeFreeId(sentenceList.map((sentence) => sentence.id), "sentence");
    return {data: {...data, sentences: [...sentenceList, {id, text: ""}]}, item: {kind: "sentence", id}, undoLabel};
  }
  const cellList = data.cells || [];
  if (key === "arrow") {
    const idList = cellList.map((cell) => cell.id);
    const from = picked && picked.kind === "cell" && idList.includes(picked.id) ? picked.id : idList[0];
    const arrow = {from, to: idList.find((id) => id !== from)};
    return {data: {...data, arrows: [...(data.arrows || []), arrow]}, item: {kind: "arrow", id: findArrowId(arrow)}, undoLabel};
  }
  const cell = buildEmptyCell(key, cellList);
  // a word goes beside the picked word, or beside the last row's words, while that row holds fewer than
  // WORDS_PER_ADDED_ROW words: three words added one after another stand in a row, as a teacher writes them
  if (key === "text") {
    const pickedCell = picked && picked.kind === "cell" ? cellList.find((each) => each.id === picked.id) : null;
    const row = pickedCell ? pickedCell.stage ?? 1 : Math.max(0, ...cellList.map((each) => each.stage ?? 1));
    const rowCount = cellList.filter((each) => (each.stage ?? 1) === row).length;
    if (row > 0 && rowCount > 0 && rowCount < WORDS_PER_ADDED_ROW) {
      cell.stage = row;
    }
  }
  return {data: {...data, cells: [...cellList, cell]}, item: {kind: "cell", id: cell.id}, undoLabel};
}
const WORDS_PER_ADDED_ROW = 3;   // a tall board holds three short words side by side

// Give me the board with an arrow from the cell `from` to the cell `to`, the two ends a drag on the board chose, as
// {data, item, undoLabel}; or {problem} in words when no arrow can be drawn: the two are one thing, the arrow is there
// already, or the board holds as many arrows as `limits` (readBoardLimits) allow.
export function joinCells(data, from, to, limits) {
  const arrowList = data.arrows || [];
  if (from === to) {
    return {problem: "An arrow joins two different things: let go on another one."};
  }
  if (arrowList.some((arrow) => arrow.from === from && arrow.to === to)) {
    return {problem: `An arrow from ${sayArrowEnd(data, from)} to ${sayArrowEnd(data, to)} is already on the board.`};
  }
  if (arrowList.length >= limits.arrowCount) {
    return {problem: `The board holds ${limits.arrowCount} arrows: remove one first.`};
  }
  const arrow = {from, to};
  return {data: {...data, arrows: [...arrowList, arrow]}, item: {kind: "arrow", id: findArrowId(arrow)}, undoLabel: "Arrow added"};
}

const DRAWING_POINT_DIGITS = 1000;   // a drawing's points keep three decimals of the frame: under 2 pixels on a 1920 px frame
const SHORTEST_DRAWING = 0.01;       // a drag shorter than this, as a fraction of the frame, draws nothing: it was a tap

// Give me at most `most` of the points `pointList` ([x, y] each), evenly spread along it, the first and the last kept.
export function thinPoints(pointList, most) {
  if (pointList.length <= most) {
    return pointList.map((point) => [...point]);
  }
  return Array.from({length: most}, (_, index) => [...pointList[Math.round(index * (pointList.length - 1) / (most - 1))]]);
}

// Give me the name a person reads for the drawing `id` of the board: "Line 2" for a straight line, "Drawing 1" for a pen's
// stroke, numbered by its place in the list.
function sayDrawing(data, id) {
  const drawingList = data.drawings || [];
  const index = drawingList.findIndex((drawing) => drawing.id === id);
  if (index < 0) {
    return "Drawing";
  }
  return `${(drawingList[index].points || []).length === 2 ? "Line" : "Drawing"} ${index + 1}`;
}

// Give me whether the board holds as many drawings as it can (`isDrawingFull`), and the words that say so (`drawingHint`).
export function sayDrawingRoom(data, limits) {
  const isDrawingFull = (data.drawings || []).length >= limits.drawingCount;
  return {isDrawingFull, drawingHint: isDrawingFull ? `The board holds ${limits.drawingCount} drawings: remove one first.` : undefined};
}

// Give me the name of the part of the board the thing `item` ({kind, id}) stands on, or undefined for the first part: an
// arrow stands where its start does, a part's heading on that part.
export function findBoardItemPart(data, item) {
  const listOf = {cell: data.cells, sentence: data.sentences, drawing: data.drawings};
  if (item.kind === "part") {
    return item.id;
  }
  if (item.kind === "arrow") {
    const arrow = (data.arrows || []).find((each) => findArrowId(each) === item.id);
    return arrow ? findBoardItemPart(data, {kind: "cell", id: String(arrow.from).split(":")[0]}) : undefined;
  }
  const found = (listOf[item.kind] || []).find((each) => each.id === item.id);
  return found ? found.part : undefined;
}

// Give me the board with one more chalk drawing through the points a drag on the board went through (`pointList`, [x, y]
// fractions of the frame), as {data, item, undoLabel}; or {problem} in words. `isLine` keeps only the first and the last
// point (the Line tool), else the stroke is thinned to the most the board draws (the Pen tool); `partName` is the part of
// the board it stands on, none for the first. `limits` holds `drawingCount`, the most drawings a board holds.
export function addDrawing(data, pointList, {isLine, partName}, limits) {
  const drawingList = data.drawings || [];
  if (drawingList.length >= limits.drawingCount) {
    return {problem: `The board holds ${limits.drawingCount} drawings: remove one first.`};
  }
  const fraction = (value) => Math.round(Math.min(1, Math.max(0, value)) * DRAWING_POINT_DIGITS) / DRAWING_POINT_DIGITS;
  const kept = (isLine ? [pointList[0], pointList[pointList.length - 1]] : thinPoints(pointList, MAX_DRAWING_POINTS))
    .map(([x, y]) => [fraction(x), fraction(y)]);
  const length = kept.slice(1).reduce((sum, point, index) => sum + Math.hypot(point[0] - kept[index][0], point[1] - kept[index][1]), 0);
  if (kept.length < 2 || length < SHORTEST_DRAWING) {
    return {problem: "Drag across the board to draw: the line was too short."};
  }
  const id = makeFreeId(drawingList.map((drawing) => drawing.id), "drawing");
  const drawing = partName ? {id, points: kept, part: partName} : {id, points: kept};
  return {data: {...data, drawings: [...drawingList, drawing]}, item: {kind: "drawing", id}, undoLabel: isLine ? "Line drawn" : "Drawing added"};
}

const UNDERLINE_CHALK = "yellow";   // the chalk "Underline it" draws with; the card's "Line under it" menu chooses another

// Is the word, formula or sentence `item` ({kind, id}) underlined?
export function isUnderlined(data, item) {
  const listKey = item.kind === "sentence" ? "sentences" : "cells";
  return Boolean(((data[listKey] || []).find((each) => each.id === item.id) || {}).underline);
}

// Give me the board with the word, formula or sentence `item` underlined in yellow chalk, or with its line taken away when
// it has one.
export function toggleUnderline(data, item) {
  const listKey = item.kind === "sentence" ? "sentences" : "cells";
  const isLined = isUnderlined(data, item);
  return {...data, [listKey]: (data[listKey] || []).map((each) => {
    if (each.id !== item.id) {
      return each;
    }
    if (isLined) {
      const {underline, ...rest} = each;
      return rest;
    }
    return {...each, underline: UNDERLINE_CHALK};
  })};
}

// Give me the words of a sentence a ring can take, as the sentence writes them (`du` and `mit` in `Kommst du mit?`), each
// once and in their order, none longer than `maxChars`.
export function listRingWords(text, maxChars) {
  const wordList = String(text || "").split(/\s+/).map((word) => word.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, ""))
    .filter((word) => word !== "" && word.length <= maxChars);
  return [...new Set(wordList)];
}

// Give me the animation a ring of the thing `id` goes into while the stage shows the animation at `index`: that one, or
// the one that writes the thing (`action`, `write` or `arrow`) when it comes later, so the chalk never rings a thing
// before it is on the board.
export function findRingAnimation(animationList, index, id, action) {
  return Math.max(index, findAppearingAnimation(animationList, id, action));
}

// Does the animation at `index` ring the thing `id` (a `mark` action naming it)?
export function isRingedAt(animationList, index, id) {
  return ((animationList[index] || {}).events || []).some((event) => event.action === "mark" && (event.targets || []).map(String).includes(String(id)));
}

// Give me the animations with the thing `id` ringed by the animation at `index` (its first `mark` action names it, or a new
// one does), or, when that animation rings it already, no longer ringed (a `mark` left with no target goes).
export function toggleRingAt(animationList, index, id) {
  const isRinged = isRingedAt(animationList, index, id);
  return animationList.map((animation, place) => {
    if (place !== index) {
      return animation;
    }
    const eventList = animation.events || [];
    if (isRinged) {
      const kept = eventList.map((event) => (event.action === "mark" ? {...event, targets: event.targets.filter((target) => String(target) !== String(id))} : event));
      return {...animation, events: kept.filter((event) => event.action !== "mark" || event.targets.length > 0)};
    }
    const markIndex = eventList.findIndex((event) => event.action === "mark");
    return {...animation, events: markIndex < 0 ? [...eventList, {action: "mark", targets: [id]}]
      : eventList.map((event, at) => (at === markIndex ? {...event, targets: [...event.targets, id]} : event))};
  });
}

// Give me the animations with the laser pointing at the thing `id` in the animation at `index` (its first `point` action
// names it after the things it names already, or a new one does), or, when that animation points at it already, no longer
// pointing at it (a `point` left with no target goes).
export function toggleLaserAt(animationList, index, id) {
  const isNamed = (event) => event.action === "point" && (event.targets || []).map(String).includes(String(id));
  return animationList.map((animation, place) => {
    if (place !== index) {
      return animation;
    }
    const eventList = animation.events || [];
    if (eventList.some(isNamed)) {
      const kept = eventList.map((event) => (event.action === "point" ? {...event, targets: event.targets.filter((target) => String(target) !== String(id))} : event));
      return {...animation, events: kept.filter((event) => event.action !== "point" || event.targets.length > 0)};
    }
    const pointIndex = eventList.findIndex((event) => event.action === "point");
    return {...animation, events: pointIndex < 0 ? [...eventList, {action: "point", targets: [id]}]
      : eventList.map((event, at) => (at === pointIndex ? {...event, targets: [...event.targets, id]} : event))};
  });
}

// Give me the board with a point added to the drawn diagram of the cell `id` where a tap at `x`, `y` (the diagram's own
// numbers) lands, each rounded to the nearest half. `axes` ({x: [from, to], y: [from, to]}) are the ranges the page drew;
// the first point writes them into the diagram, so the axes stay where they are as points are added. A diagram that
// holds the most points the contract allows (`maxPoints`) is given back unchanged.
export function addPlotPoint(data, id, x, y, axes, maxPoints) {
  const half = (value) => Math.round(value * 2) / 2;
  const target = (data.cells || []).find((cell) => cell.id === id);
  if (!target || !target.plot || (target.plot.points || []).length >= maxPoints) {
    return data;
  }
  return {...data, cells: data.cells.map((cell) => {
    const plot = cell.plot;
    if (cell !== target) {
      return cell;
    }
    return {...cell, plot: {...plot, x: plot.x || axes.x, y: plot.y || axes.y, points: [...(plot.points || []), {at: [half(x), half(y)]}]}};
  })};
}

// Give me the board with the drawing `id` shifted by `dx`, `dy` (fractions of the frame's width and height): every point
// moves the same way, so the line keeps its shape, and the shift stops where a point would leave the frame.
export function moveDrawing(data, id, dx, dy) {
  const round = (value) => Math.round(value * 1000) / 1000;
  return {...data, drawings: (data.drawings || []).map((drawing) => {
    if (drawing.id !== id) {
      return drawing;
    }
    const cut = (shift, valueList) => Math.min(Math.max(shift, -Math.min(...valueList)), 1 - Math.max(...valueList));
    const across = cut(dx, drawing.points.map((point) => point[0]));
    const down = cut(dy, drawing.points.map((point) => point[1]));
    return {...drawing, points: drawing.points.map(([x, y]) => [round(x + across), round(y + down)])};
  })};
}

// The list of the board's data that holds things of the kind `kind`, and how one of them is found by its id.
const CHALK_LIST_KEY = {cell: "cells", sentence: "sentences", drawing: "drawings", arrow: "arrows"};
const isItemOf = (kind, id) => (each) => (kind === "arrow" ? findArrowId(each) : each.id) === id;

// Give me the chalk of the thing `item` ({kind, id}): "" for the board's own white, undefined for a thing with no chalk
// of its own (a part, the title).
export function readItemChalk(data, item) {
  const listKey = CHALK_LIST_KEY[item.kind];
  const thing = listKey ? (data[listKey] || []).find(isItemOf(item.kind, item.id)) : undefined;
  return thing ? thing.colour || "" : undefined;
}

// Give me the board with the thing `item` written in chalk `colour` ("" takes the board's own white back).
export function setItemChalk(data, item, colour) {
  const listKey = CHALK_LIST_KEY[item.kind];
  if (!listKey) {
    return data;
  }
  return {...data, [listKey]: (data[listKey] || []).map((each) => {
    if (!isItemOf(item.kind, item.id)(each)) {
      return each;
    }
    const {colour: _old, ...rest} = each;
    return colour ? {...rest, colour} : rest;
  })};
}

// Can the thing picked on the board (`item`, {kind}) be removed from it: a word, formula, diagram, sentence or arrow.
export function canRemoveBoardItem(item) {
  return ["cell", "sentence", "arrow", "drawing"].includes(item.kind);
}

// Give me the scene without the thing picked on the board (`item`, {kind, id}): a word's arrows and every action's target
// on it go too. A part or the title stays, and the scene comes back unchanged.
export function removeBoardItem(scene, item) {
  if (item.kind === "arrow") {
    const index = (scene.data.arrows || []).findIndex((arrow) => findArrowId(arrow) === item.id);
    return index < 0 ? scene : removeArrow(scene, index);
  }
  if (item.kind === "drawing") {
    const data = {...scene.data, drawings: (scene.data.drawings || []).filter((drawing) => drawing.id !== item.id)};
    return changeEventTargets({...scene, data}, (target) => (target === item.id ? undefined : target));
  }
  return item.kind === "cell" || item.kind === "sentence" ? removeItem(scene, item.kind, item.id) : scene;
}

// Give me the board's parts with one more, named "Part 1", "Part 2" by their place (a name already taken counts on): the first
// add makes two, since a board with a single part has none.
export function addPart(partList) {
  const addOne = (list) => {
    let number = list.length + 1;
    while (list.includes(`Part ${number}`)) {
      number += 1;
    }
    return [...list, `Part ${number}`];
  };
  const nextList = addOne(partList);
  return nextList.length === 1 ? addOne(nextList) : nextList;
}

// Give me the ends an arrow's menus offer: {thingList: [{value, label}], placeIdList}, each word, formula or diagram named by
// what it shows ("Word: Haus"), and the places in a formula's matrices by their own names.
export function listArrowEndChoices(data) {
  const cellList = data.cells || [];
  const placeIdList = cellList.flatMap(listCellPlaceIds);
  return {thingList: cellList.map((cell) => ({value: cell.id, label: sayCellName(cell)})), placeIdList,
          placeList: placeIdList.map((id) => ({value: id, label: sayArrowEnd(data, id)}))};
}

// Give me what an animation's action chip shows for each thing of the board: [{id, label, title}], the label naming it by
// what it shows ("Word: Haus") and the title holding the id the action writes.
export function listBoardTargetChoices(data) {
  const itemList = [
    ...(data.cells || []).map((cell) => ({kind: "cell", id: cell.id})),
    ...(data.sentences || []).map((sentence) => ({kind: "sentence", id: sentence.id})),
    ...(data.arrows || []).map((arrow) => ({kind: "arrow", id: findArrowId(arrow)})),
    ...(data.parts || []).map((part) => ({kind: "part", id: part})),
    ...(data.drawings || []).map((drawing) => ({kind: "drawing", id: drawing.id})),
  ];
  // a diagram's later steps and a matrix's places are said with their cell's name: "Pie chart, step 2", "x², row 1"
  const placeList = (data.cells || []).flatMap((cell) => [...listStepIds(cell), ...listCellPlaceIds(cell)])
    .map((id) => ({id, label: sayArrowEnd(data, id), title: id}));
  return [...itemList.map((item) => ({id: item.id, label: sayBoardItem(data, item), title: item.id})), ...placeList];
}

// Give me the words of a picked word, formula or sentence (`item`, {kind, id}); null for a thing written with no words of its own.
export function readBoardItemText(data, item) {
  if (item.kind === "sentence") {
    const sentence = (data.sentences || []).find((candidate) => candidate.id === item.id);
    return sentence ? sentence.text ?? "" : null;
  }
  const cell = item.kind === "cell" ? (data.cells || []).find((candidate) => candidate.id === item.id) : undefined;
  const kind = cell ? findCellKind(cell) : null;
  return kind === "text" || kind === "math" ? cell[kind] ?? "" : null;
}

// Give me the most letters the box over the board takes for `item`, from `limits` (readBoardLimits); a formula has none.
export function findBoardTextLimit(item, isFormula, limits) {
  if (item.kind === "sentence") {
    return limits.sentenceChars;
  }
  return isFormula ? undefined : limits.wordChars;
}

// Give me the board with the words of the word, formula or sentence `item` changed to `text`.
export function setBoardItemText(data, item, text) {
  if (item.kind === "sentence") {
    return {...data, sentences: (data.sentences || []).map((sentence) => (sentence.id === item.id ? {...sentence, text} : sentence))};
  }
  return {...data, cells: (data.cells || []).map((cell) => (cell.id === item.id ? {...cell, [findCellKind(cell)]: text} : cell))};
}

// Give me a record as text with its keys in order, so two records holding the same are the same text.
function writeSorted(record) {
  return JSON.stringify(record, (_, value) => (value && typeof value === "object" && !Array.isArray(value)
    ? Object.fromEntries(Object.entries(value).sort(([first], [second]) => first.localeCompare(second))) : value));
}

// Give me the things of the tool's example (`exampleData`) that still stand on the board unchanged, as [{kind, id}]: the
// words, formulas and diagrams, then the arrows, then the sentences. A thing the person changed is theirs.
export function listExampleThingsLeft(data, exampleData) {
  const isLeft = (exampleList, thing) => (exampleList || []).some((example) => writeSorted(example) === writeSorted(thing));
  return [
    ...(data.cells || []).filter((cell) => isLeft(exampleData.cells, cell)).map((cell) => ({kind: "cell", id: cell.id})),
    ...(data.arrows || []).filter((arrow) => isLeft(exampleData.arrows, arrow)).map((arrow) => ({kind: "arrow", id: findArrowId(arrow)})),
    ...(data.sentences || []).filter((sentence) => isLeft(exampleData.sentences, sentence)).map((sentence) => ({kind: "sentence", id: sentence.id})),
  ];
}

// Does this board hold anything to see: a word, formula, diagram, sentence or a line drawn by hand? An emptied board shows the "add a word" line on the stage.
export function canDrawBoard(data) {
  return ["cells", "sentences", "drawings"].some((key) => (data[key] || []).length > 0);
}

// Give me the scene without the example's things left on its board (listExampleThingsLeft): the actions naming them lose those targets.
export function removeExampleThings(scene, exampleData) {
  let next = scene;
  for (const item of listExampleThingsLeft(scene.data, exampleData)) {
    if (item.kind === "arrow") {
      const index = (next.data.arrows || []).findIndex((arrow) => findArrowId(arrow) === item.id);
      next = index < 0 ? next : removeArrow(next, index);      // an arrow on a removed word went with it
    } else {
      next = removeItem(next, item.kind, item.id);
    }
  }
  return next;
}

// Give me the pieces of `pieceList` (the names the board page drew) that belong to the thing `item`, in their order.
export function listPiecesOfItem(data, pieceList, item) {
  return pieceList.filter((pieceId) => {
    const owner = findBoardItemOfPiece(data, pieceId);
    return owner !== null && owner.kind === item.kind && owner.id === item.id;
  });
}

// The ways the laser's dot marks what a `point` event names: going along a line under it or round it. With no `trace`
// the board chooses from the target: a line of text is underlined, anything else (a matrix, a formula, a drawing) is
// circled. The dot never rests on a target.
export const LASER_TRACES = [["", "Automatic (underline a line of text, circle the rest)"], ["underline", "Underlines it"], ["circle", "Circles it"]];

// Give me the `point` event with the way its laser marks its targets set (`underline` or `circle`); with an empty
// way, the event holds no `trace` and the board chooses from its target.
export function setLaserTrace(event, trace) {
  const {trace: oldTrace, ...rest} = event;
  return LASER_TRACES.some(([value]) => value !== "" && value === trace) ? {...rest, trace} : rest;
}
