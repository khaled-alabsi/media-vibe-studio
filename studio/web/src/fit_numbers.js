// Numbers that belong together fit each other after a change: a file's parts add up to the file, a dial's zones end where the dial ends, an axis
// reaches round its dots. Only what fitted before the change is fitted again; numbers a person set apart stay as they are.

const SIZE_SLACK = 0.05;            // sizes are written with one decimal
const LEAST_GB = 0.1;               // the contract's smallest part

const isNumber = (value) => typeof value === "number" && Number.isFinite(value);
const isSame = (one, other) => JSON.stringify(one) === JSON.stringify(other);
const round = (value, digits) => Math.round(value * 10 ** digits) / 10 ** digits;

// ---- a file split between a card and the main memory (laptop_xray) ----

function fitShares(before, data) {
  const listPlaces = (content) => (content.parts || []).flatMap((part, at) => (part.place || []).map((place, spot) => ({...place, at, spot})));
  const [oldPlaces, places] = [listPlaces(before), listPlaces(data)];
  const isRam = (place) => data.blocks?.find((block) => block.id === place.block)?.kind === "ram";
  const ramPlace = places.find(isRam);
  if (!ramPlace || places.length !== oldPlaces.length || !isNumber(before.model?.gb) || !isNumber(data.model?.gb) || !places.every((place) => isNumber(place.gb))) {
    return data;
  }
  const sum = (list) => list.reduce((total, place) => total + place.gb, 0);
  const restOf = (list) => sum(list.filter((place) => !isRam(place)));
  // a size half typed ("1" of "15") is smaller than the card's part alone: that says nothing against the parts
  const isFitting = Math.abs(sum(oldPlaces) - before.model.gb) <= SIZE_SLACK || before.model.gb < restOf(oldPlaces) + LEAST_GB;
  const isAsked = data.model.gb !== before.model.gb || !isSame(places.filter((place) => !isRam(place)), oldPlaces.filter((place) => !isRam(place)));
  const left = round(data.model.gb - sum(places) + ramPlace.gb, 2);
  if (!isFitting || !isAsked || left < LEAST_GB) {
    return data;
  }
  return {...data, parts: data.parts.map((part, at) => (at === ramPlace.at
    ? {...part, place: part.place.map((place, spot) => (spot === ramPlace.spot ? {...place, gb: left} : place))} : part))};
}

// ---- the zones of a dial ----

function fitZones(before, data) {
  const lastEnd = Math.max(...(data.zones || []).map((zone) => zone.to));
  const isChanged = data.max !== before.max || data.min !== before.min;
  const isFitting = lastEnd === before.max || before.max <= before.min;
  if (!isChanged || !isNumber(lastEnd) || !isFitting || !isSame(data.zones, before.zones) || !(data.max > data.min) || !(lastEnd > before.min)) {
    return data;
  }
  const scale = (data.max - data.min) / (lastEnd - before.min);
  return {...data, zones: data.zones.map((zone) => ({...zone, to: round(data.min + (zone.to - before.min) * scale, 3)}))};
}

// ---- the axes of a plot of dots ----

const NICE_ENDS = [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];     // an axis ends on one of these, times 1, 10, 100 ...

function findNiceEnd(value) {
  if (value <= 0) {
    return value;
  }
  const power = 10 ** Math.floor(Math.log10(value));
  return round(NICE_ENDS.find((end) => end * power >= value - 1e-9) * power, 6);
}

function fitAxis(range, oldRange, oldValues, values) {
  const isInside = (value) => value >= range[0] && value <= range[1];
  const isUsable = Array.isArray(range) && range.every(isNumber) && range[0] < range[1];
  if (!isUsable || !isSame(range, oldRange) || !oldValues.every(isInside) || !values.every(isNumber) || values.every(isInside)) {
    return range;
  }
  return [Math.min(range[0], ...values), Math.max(...values) > range[1] ? findNiceEnd(Math.max(...values)) : range[1]];
}

function fitAxes(before, data) {
  const listValues = (content, place) => (content.groups || []).flatMap((group) => (group.points || []).map((point) => point?.[place]));
  return {...data, ...Object.fromEntries(["x_range", "y_range"].flatMap((key, place) => (data[key] === undefined ? []
    : [[key, fitAxis(data[key], before[key], listValues(before, place), listValues(data, place))]])))};
}

// ---- a curve's vertical axis: the page fits it when the content gives none ----

function fitCurves(before, data, entry) {
  const readFormulas = (content) => (content.curves || []).map((curve) => [curve.formula, curve.pieces, curve.bell, curve.domain]);
  const exampleList = [entry.example?.data, ...(entry.example?.other_cards || []).map((card) => card.data)];
  const isOfExample = exampleList.some((example) => example?.y_range && isSame(example.y_range, data.y_range));
  if (isSame(readFormulas(before), readFormulas(data)) || !isOfExample || !isSame(before.y_range, data.y_range)) {
    return data;
  }
  const {y_range, ...rest} = data;
  return rest;
}

// ---- measures of one unit are drawn on one scale (bar_panels) ----

const MOST_SCALE_CHARS = 20;        // the contract's longest name of a scale

function fitScales(before, data) {
  const oldUnits = new Map((before.series || []).map((measure) => [measure.id, measure.unit]));
  const isNewUnit = (measure) => measure.unit !== oldUnits.get(measure.id);
  if (!(data.series || []).some(isNewUnit)) {
    return data;
  }
  const nameOf = (unit) => String(unit).slice(0, MOST_SCALE_CHARS);
  // a scale named by the unit was set here, so it goes with that unit; one with another name is the person's
  const series = data.series.map((measure) => {
    const {scale, ...rest} = measure;
    return isNewUnit(measure) && scale !== undefined && oldUnits.get(measure.id) && scale === nameOf(oldUnits.get(measure.id)) ? rest : measure;
  });
  const isPaired = (measure) => measure.unit && series.some((other) => other !== measure && other.unit === measure.unit && (isNewUnit(measure) || isNewUnit(other)));
  const paired = series.map((measure) => (isPaired(measure) && measure.scale === undefined ? {...measure, scale: nameOf(measure.unit)} : measure));
  // a scale nobody shares any more is its own
  return {...data, series: paired.map((measure) => {
    const {scale, ...rest} = measure;
    return scale !== undefined && scale === nameOf(measure.unit) && !paired.some((other) => other !== measure && other.scale === scale) ? rest : measure;
  })};
}

// ---- the line under the model's name says how large it is (pc_build) ----

const SIZE_WORDS = /\d+(?:\.\d+)?(?=\s*GB\b)/i;

// The model's size follows its shares for as long as it was their sum; a size a person wrote for something else stays.
function fitModelSize(before, data) {
  const sumModel = (content) => (content.parts || []).filter((part) => part?.kind === "model")
    .flatMap((part) => part.place || []).reduce((sum, place) => sum + (isNumber(place?.gb) ? place.gb : 0), 0);
  const [oldSum, sum] = [sumModel(before), sumModel(data)].map((gb) => Math.round(gb * 10) / 10);
  const note = data.model?.note;
  const written = SIZE_WORDS.exec(note || "")?.[0];
  return sum > 0 && sum !== oldSum && note === before.model?.note && Number(written) === oldSum
    ? {...data, model: {...data.model, note: note.replace(SIZE_WORDS, String(sum))}} : data;
}

const FITTERS = {pc_build: fitModelSize, bar_panels: fitScales, laptop_xray: fitShares, gauge: fitZones, scatter: fitAxes, function_plot: fitCurves};

// Give me the changed scene with the numbers that belong together fitted to each other; `oldScene` is the scene before the change.
export function fitNumbers(entry, oldScene, scene) {
  const fit = FITTERS[entry.name];
  return fit && oldScene.data && scene.data ? {...scene, data: fit(oldScene.data, scene.data, entry)} : scene;
}
