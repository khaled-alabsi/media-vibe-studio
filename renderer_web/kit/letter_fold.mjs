// How a written sheet of paper becomes a paper aeroplane (`letter_plane`): where each point of the sheet lies at each moment of the folding. No drawing here:
// the kit reads it and its tests check it. The sheet lies in the plane y 0, its head points to z minus, its middle is x 0. All sizes are in sheet widths.
export const SHEET = {wide: 1, tall: 1.38}, KEEL = 0.1, FOLD_ORDER = ["corners", "edges", "body"];
const NOSE = -SHEET.tall / 2, CORNER = Math.PI / 4, EDGE = Math.PI / 8, LAYER = 0.0016;
const clamp = (value) => Math.min(1, Math.max(0, value)), ease = (value) => value * value * (3 - 2 * value);

// Turns a point about a crease that starts at the nose and runs down the sheet at `angle` from its middle line: what lies outside the crease swings under the sheet.
function foldUnder({x, y, z}, angle, part) {
  const along = {x: Math.sin(angle), z: Math.cos(angle)}, dx = x, dz = z - NOSE, run = dx * along.x + dz * along.z, out = dx * along.z - dz * along.x;
  if (out <= 0 || part <= 0) { return {x, y, z, isFolded: false}; }
  const turn = Math.PI * part, side = out * Math.cos(turn), down = -out * Math.sin(turn);
  return {x: run * along.x + side * along.z, y: y + down, z: NOSE + run * along.z - side * along.x, isFolded: true};
}

// part: 0 a flat sheet, 1 the finished aeroplane. at: {x, z} on the flat sheet. Gives {x, y, z} of that point now.
export function foldPoint(at, part) {
  const side = at.x < 0 ? -1 : 1, share = (k) => ease(clamp(part * 3 - k));
  let point = {x: Math.abs(at.x), y: 0, z: at.z}, layers = 0;
  for (const [k, angle] of [[0, CORNER], [1, EDGE]]) {
    const turned = foldUnder(point, angle, share(k));
    if (turned.isFolded) { layers += 1; }
    point = {x: turned.x, y: turned.y - (turned.isFolded ? LAYER * share(k) : 0), z: turned.z};
  }
  const bend = share(2) * Math.PI * 0.47, lift = 0.16 * share(2);
  const x = point.x < KEEL ? point.x * Math.cos(bend) : KEEL * Math.cos(bend) + (point.x - KEEL) * Math.cos(lift);
  const y = point.y + (point.x < KEEL ? -(KEEL - point.x) * Math.sin(bend) : (point.x - KEEL) * Math.sin(lift));
  return {x: side * Math.max(x, 0.0004 * (1 + layers)), y, z: point.z};
}
