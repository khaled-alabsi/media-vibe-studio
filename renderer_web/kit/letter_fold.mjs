// How a written sheet of paper becomes a paper aeroplane (`letter_plane`): the sheet's panels between its creases, and where each corner of them lies at each
// moment of the folding. No drawing here: the kit reads it and its tests check it. The sheet lies in the plane y 0, its head points to z minus, its middle is
// x 0. All lengths are in widths of the sheet.
export const SHEET = {wide: 1, tall: 1.38}, KEEL = 0.1;
const NOSE = -SHEET.tall / 2, CORNER = Math.PI / 4, EDGE = Math.PI / 8, LAYER = 0.0022, TAKEN_IN = 0.0002;
const clamp = (value) => Math.min(1, Math.max(0, value)), ease = (value) => value * value * (3 - 2 * value);

// Turns a point about a crease that starts at the nose and runs down the sheet at `angle` from its middle line: what lies outside the crease swings under the sheet.
function foldUnder({x, y, z}, angle, part) {
  const along = {x: Math.sin(angle), z: Math.cos(angle)}, dz = z - NOSE, run = x * along.x + dz * along.z, out = x * along.z - dz * along.x;
  if (out <= 0) { return {x, y, z, isOutside: false}; }
  const turn = Math.PI * part, side = out * Math.cos(turn);
  return {x: run * along.x + side * along.z, y: y - out * Math.sin(turn), z: NOSE + run * along.z - side * along.x, isOutside: true};
}

// part: 0 a flat sheet, 1 the finished aeroplane. at: {x, z} on the flat sheet. Gives {x, y, z} of that point now.
export function foldPoint(at, part) {
  const side = at.x < 0 ? -1 : 1, share = (k) => ease(clamp(part * 3 - k));
  let point = {x: Math.abs(at.x), y: 0, z: at.z}, layers = 0;
  for (const [k, angle] of [[0, CORNER], [1, EDGE]]) {
    const turned = foldUnder(point, angle, share(k));
    if (turned.isOutside) { layers += share(k); }
    point = turned;
  }
  const bend = share(2) * Math.PI * 0.495, lift = 0.16 * share(2), isKeel = point.x < KEEL;
  const x = isKeel ? point.x * Math.cos(bend) : KEEL * Math.cos(bend) + (point.x - KEEL) * Math.cos(lift);
  const y = isKeel ? -(KEEL - point.x) * Math.sin(bend) : (point.x - KEEL) * Math.sin(lift);
  return {x: side * (x + 0.002 * share(2) * (isKeel ? 1 + layers : 0)), y: y + point.y - LAYER * layers, z: point.z};
}

// Cuts a polygon along the line where `measure` is 0: [the part where it is below, the part where it is above].
function cutPolygon(corners, measure) {
  const [low, high] = [[], []];
  corners.forEach((one, k) => {
    const next = corners[(k + 1) % corners.length], here = measure(one), there = measure(next);
    if (here <= 0) { low.push(one); }
    if (here >= 0) { high.push(one); }
    if (here * there < 0) {
      const part = here / (here - there), between = {x: one.x + (next.x - one.x) * part, z: one.z + (next.z - one.z) * part};
      low.push(between);
      high.push(between);
    }
  });
  return [low, high].filter((list) => list.length > 2);
}

// The panels of the sheet between its creases, each a list of corners on the flat sheet: what lies in one panel stays flat through the whole folding.
export function listPanels() {
  const edge = SHEET.wide / 2, foot = SHEET.tall / 2, panels = [];
  for (const side of [1, -1]) {
    let list = [[{x: 0, z: NOSE}, {x: edge, z: NOSE}, {x: edge, z: foot}, {x: 0, z: foot}]];
    for (const angle of [EDGE, CORNER, CORNER * 2 - EDGE]) { list = list.flatMap((one) => cutPolygon(one, (at) => at.x * Math.cos(angle) - (at.z - NOSE) * Math.sin(angle))); }
    list = list.flatMap((one) => {
      const middle = findMiddle(one), flat = (at) => foldPoint(takeIn(at, middle), 2 / 3).x - KEEL;
      return cutPolygon(one, flat);
    });
    panels.push(...list.map((one) => one.map(({x, z}) => ({x: x * side, z}))));
  }
  return panels;
}
const findMiddle = (corners) => ({x: corners.reduce((sum, one) => sum + one.x, 0) / corners.length, z: corners.reduce((sum, one) => sum + one.z, 0) / corners.length});
const takeIn = (at, middle) => ({x: at.x + (middle.x - at.x) * TAKEN_IN, z: at.z + (middle.z - at.z) * TAKEN_IN});

// A point of a panel in the room: it is asked for a hair inside its own panel, so a point on a crease goes with its own side of it. Paper that lies free curls up
// a little at its corners, until the first fold takes hold of it.
export function placeInPanel(at, middle, part) {
  const {x, y, z} = foldPoint(takeIn(at, middle), part), free = 1 - ease(clamp(part * 4)), far = Math.abs(at.z) / -NOSE;
  const curl = 0.05 * (2 * at.x) ** 2 * far ** 3 + 0.012 * (1 + Math.sin(at.x * 5.1 + at.z * 3.7 + 0.6)) * far;
  return {x, y: y + curl * free, z};
}
export const placePanel = (corners, part) => { const middle = findMiddle(corners); return corners.map((one) => placeInPanel(one, middle, part)); };
export {findMiddle};
