// The curves of a plot (function_plot): a new curve is seen beside the one it was added from, the words written for a formula go when the formula
// does, and a shading under a bell curve keeps its place on the bell.

const isNumber = (value) => typeof value === "number" && Number.isFinite(value);
const isSame = (one, other) => JSON.stringify(one) === JSON.stringify(other);
const tidy = (value) => Number(value.toPrecision(10));

// ---- a new curve ----

const RAISED_SHARE = 1 / 5;          // a new curve stands this share of the plot's height over the old one

// Give me the number of one digit nearest to the value: 1.6 is 2, 0.83 is 0.8.
const roundToOneDigit = (value) => Number(value.toPrecision(1));

// Give me the formula of a curve that stands `step` higher. "x^2 + 2" goes on to "x^2 + 4", and gets no second sum.
function raiseFormula(formula, step) {
  const [, before, number] = /^(.*\S)\s*\+\s*(\d+(?:\.\d+)?)\s*$/.exec(formula) ?? [];
  const isWhole = before !== undefined && before.split("(").length === before.split(")").length;      // not the end of "sin(x + 2"
  return isWhole ? `${before} + ${tidy(Number(number) + step)}` : `${formula} + ${step}`;
}

// Give me the new curve moved off the one it was made like: a bell by its own width along the axis, any other one up.
export function placeOnPlot(made, data) {
  const {formula_text: _words, ...curve} = made;
  const [from, to] = data?.x_range ?? [];
  if (curve.bell) {
    const {middle, width} = curve.bell;
    return {...curve, bell: {...curve.bell, middle: tidy(!isNumber(to) || middle + width <= to ? middle + width : middle - width)}};
  }
  const [low, high] = data?.y_range ?? [from, to];
  const step = isNumber(low) && isNumber(high) && high > low ? roundToOneDigit((high - low) * RAISED_SHARE) : 1;
  return {...curve, ...(typeof curve.formula === "string" && curve.formula.trim() !== "" ? {formula: raiseFormula(curve.formula, step)} : {}),
          ...(Array.isArray(curve.pieces) ? {pieces: curve.pieces.map((piece) => ({...piece, formula: raiseFormula(piece.formula, step)}))} : {})};
}

// ---- a changed curve ----

const readRule = ({formula, pieces, bell}) => [formula, pieces, bell];
const findOld = (before, curve) => (before.data?.curves || []).find(({id}) => id === curve.id);

// Is the curve another one now, with the words written for the old one still beside it?
const isWordedForOld = (old, curve) => old?.formula_text !== undefined && old.formula_text === curve.formula_text && !isSame(readRule(old), readRule(curve));

// Give me the scene in which the written formula and the shadings follow a changed curve.
export function followCurves(before, scene) {
  if (!Array.isArray(scene.data.curves) || isSame(before.data?.curves, scene.data.curves)) {
    return scene;
  }
  const curves = scene.data.curves.map((curve) => {
    const {formula_text: _words, ...rest} = curve;
    return isWordedForOld(findOld(before, curve), curve) ? rest : curve;
  });
  // an edge one width right of the middle stays one width right of it
  const moveEdge = (curveId, x) => {
    const curve = curves.find(({id}) => id === curveId);
    const [old, bell] = [curve && findOld(before, curve)?.bell, curve?.bell];
    const isMoved = old && bell && [old.middle, old.width, bell.middle, bell.width, x].every(isNumber) && old.width > 0 && !isSame(old, bell);
    return isMoved ? tidy(bell.middle + (x - old.middle) / old.width * bell.width) : x;
  };
  const animations = scene.animations.map((animation) => (animation.events === undefined ? animation : {...animation, events: animation.events.map((event) => (
    event.action === "area" && event.targets?.length === 3 ? {...event, targets: [event.targets[0], ...event.targets.slice(1).map((x) => moveEdge(event.targets[0], x))]} : event))}));
  return {...scene, data: {...scene.data, curves}, animations};
}

// Give me the words for a written formula that went with the old one, or "".
export function sayCurveChange(before, scene) {
  const isGone = (scene.data?.curves || []).some((curve) => {
    const old = findOld(before, curve);
    return old?.formula_text !== undefined && curve.formula_text === undefined && !isSame(readRule(old), readRule(curve));
  });
  return isGone ? "The written formula follows the new one." : "";
}
