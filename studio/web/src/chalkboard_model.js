// The chalkboard tool's scene data changed by the editor's buttons, and the ids its actions can name. Every function
// takes a scene (or its data) and gives back a new one, never changing what it was given, so the page can save and
// show each version. The chalkboard's contract is renderer_web/templates/chalkboard.contract.json.
import {listMatrixPlaces} from "./chalk_formula.js";
import {changeEventTargets, makeFreeId} from "./project_model.js";

export const CHALK_COLOUR_LIST = ["white", "yellow", "pink", "blue", "green", "orange", "soft"];
export const FRAME_LIST = ["none", "box", "circle"];
export const MAX_PARTS = 4;                // the contract's most parts on one board
export const MAX_STAGE = 4;                // the contract's highest stage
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

export function findCellKind(cell) {
  return CELL_KIND_LIST.find((kind) => cell[kind.key] !== undefined)?.key || "text";
}

// Give me the limits the form counts and stops at, as the chalkboard's contract (its data schema) gives them: the
// longest word, meaning, sentence, word to ring, part name and part heading, and the most cells, arrows and sentences.
export function readBoardLimits(dataSchema) {
  const {cells, arrows, sentences, parts, part_titles: partTitles} = dataSchema.properties;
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
  const places = {title: "Places in a formula's matrix", idList: cellList.flatMap(listCellPlaceIds)};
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
export function sayCellName(cell) {
  const kind = findCellKind(cell);
  const label = CELL_KIND_LIST.find((item) => item.key === kind).label;
  const written = kind === "text" || kind === "math" ? String(cell[kind] || "").trim() : null;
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
  return null;
}

// Give me the words that name an arrow's end: the word or formula written in the cell it points at, else the end as it is written.
function sayArrowEnd(data, end) {
  const cell = (data.cells || []).find((candidate) => candidate.id === String(end));
  const written = cell && (cell.text || cell.math);
  return written ? String(written).trim() : String(end);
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
  return item.kind === "part" ? (data.parts || []).includes(item.id) : item.kind === "board";
}

// The things the row under the board adds, in its order: a cell's kind, a sentence or an arrow.
export const BOARD_ADD_LIST = [
  {key: "text", label: "Word"},
  {key: "math", label: "Formula"},
  {key: "sentence", label: "Sentence"},
  {key: "chart", label: "Ready-made diagram"},
  {key: "plot", label: "Drawn diagram"},
  {key: "arrow", label: "Arrow"},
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

// Give me the animations with the thing just added (`item`, {kind, id}) written by the first animation that has no action
// yet, so the board shows it at once; with no such animation, or for an arrow (which an "arrow" action draws), unchanged.
export function writeAddedThing(animationList, item) {
  const emptyIndex = item.kind === "arrow" ? -1 : animationList.findIndex((animation) => (animation.events || []).length === 0);
  if (emptyIndex < 0) {
    return animationList;
  }
  return animationList.map((animation, index) => (index === emptyIndex ? {...animation, events: [{action: "write", targets: [item.id]}]} : animation));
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
  return {data: {...data, cells: [...cellList, cell]}, item: {kind: "cell", id: cell.id}, undoLabel};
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
  return {thingList: cellList.map((cell) => ({value: cell.id, label: sayCellName(cell)})), placeIdList: cellList.flatMap(listCellPlaceIds)};
}

// Give me what an animation's action chip shows for each thing of the board: [{id, label, title}], the label naming it by
// what it shows ("Word: Haus") and the title holding the id the action writes.
export function listBoardTargetChoices(data) {
  const itemList = [
    ...(data.cells || []).map((cell) => ({kind: "cell", id: cell.id})),
    ...(data.sentences || []).map((sentence) => ({kind: "sentence", id: sentence.id})),
    ...(data.arrows || []).map((arrow) => ({kind: "arrow", id: findArrowId(arrow)})),
    ...(data.parts || []).map((part) => ({kind: "part", id: part})),
  ];
  return itemList.map((item) => ({id: item.id, label: sayBoardItem(data, item), title: item.id}));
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
