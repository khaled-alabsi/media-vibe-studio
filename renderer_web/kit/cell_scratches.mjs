// Words and counted days scratched into a painted wall with a nail (`cell_wall`, `cell_quote`, `cell_farewell`, `cell_night`): every letter is a few straight
// strokes, and no two of them are quite alike.
import {mix, noise} from "./daylight_room.mjs";

// Strokes in a box 1 wide and 1 high, y down.
const STROKE_DICT = {
  A: "0,1 .5,0 1,1|.2,.62 .8,.62", B: "0,0 0,1 .7,.98 .95,.76 .7,.5 0,.48|0,0 .65,.03 .85,.25 .65,.47", C: ".95,.16 .55,0 .1,.25 .04,.65 .4,1 .95,.88",
  D: "0,0 0,1 .6,.95 .97,.6 .9,.25 .5,.02 0,0", E: ".9,0 0,0 0,1 .92,1|0,.5 .7,.48", F: ".92,0 0,0 0,1|0,.48 .7,.47", G: ".95,.15 .5,0 .08,.3 .05,.7 .45,1 .95,.85 .95,.55 .6,.55",
  H: "0,0 0,1|1,0 1,1|0,.5 1,.48", I: ".5,0 .5,1", J: ".75,0 .75,.75 .45,1 .05,.8", K: "0,0 0,1|.95,0 .04,.56|.3,.42 1,1", L: "0,0 0,1 .9,1", M: "0,1 .06,0 .5,.6 .94,0 1,1",
  N: "0,1 0,0 1,1 1,0", O: ".5,0 .08,.25 .05,.7 .45,1 .9,.8 .97,.3 .5,0", P: "0,1 0,0 .75,.04 .93,.28 .7,.52 0,.54", Q: ".5,0 .08,.25 .05,.7 .45,1 .9,.8 .97,.3 .5,0|.6,.7 1,1.06",
  R: "0,1 0,0 .75,.04 .92,.26 .7,.5 0,.52|.35,.52 .98,1", S: ".92,.12 .5,0 .1,.2 .25,.44 .75,.56 .95,.78 .5,1 .04,.86", T: "0,0 1,0|.5,0 .5,1", U: "0,0 .03,.75 .45,1 .92,.78 1,0",
  V: "0,0 .5,1 1,0", W: "0,0 .22,1 .5,.4 .78,1 1,0", X: "0,0 1,1|1,0 0,1", Y: "0,0 .5,.5 1,0|.5,.5 .5,1", Z: "0,0 1,0 0,1 1,1",
  0: ".5,0 .08,.25 .05,.7 .45,1 .9,.8 .97,.3 .5,0", 1: ".2,.2 .55,0 .55,1", 2: ".05,.2 .5,0 .92,.2 .8,.5 .02,1 .98,1", 3: ".05,.05 .9,0 .45,.42 .92,.62 .75,.95 .05,.95", 4: ".75,1 .75,0 0,.68 1,.68",
  5: ".9,0 .12,0 .06,.45 .7,.42 .95,.7 .65,1 .04,.94", 6: ".85,.02 .3,.3 .05,.7 .4,1 .9,.82 .75,.52 .1,.62", 7: "0,0 1,0 .35,1", 8: ".5,.46 .12,.24 .5,0 .88,.24 .5,.46 .05,.75 .5,1 .95,.75 .5,.46", 9: ".9,.4 .4,.5 .1,.25 .5,0 .92,.2 .8,.7 .35,1",
  ".": ".1,.95 .16,1", ",": ".2,.9 .05,1.15", "'": ".2,0 .1,.2", "-": ".1,.5 .8,.5", "!": ".5,0 .5,.68|.5,.92 .5,1", "?": ".05,.2 .5,0 .92,.22 .5,.5 .5,.68|.5,.92 .5,1", "&": "1,1 .2,.28 .45,0 .7,.22 .08,.72 .4,1 .95,.6",
  "Ä": "0,1 .5,.08 1,1|.2,.65 .8,.65|.25,-.12 .28,-.06|.72,-.12 .75,-.06", "Ö": ".5,.06 .08,.3 .05,.72 .45,1 .9,.8 .97,.32 .5,.06|.25,-.12 .28,-.06|.72,-.12 .75,-.06", "Ü": "0,.06 .03,.75 .45,1 .92,.78 1,.06|.25,-.12 .28,-.06|.72,-.12 .75,-.06",
};
const WIDTH_DICT = {I: 0.28, ".": 0.22, ",": 0.24, "'": 0.22, "!": 0.28, "-": 0.5, 1: 0.45, M: 0.8, W: 0.86};
const WIDE = 0.62, GAP = 0.2, SPACE = 0.5;

// A letter with an accent this alphabet does not know is scratched without it ("É" as "E"); a sign nobody can scratch is refused by name.
const findStrokes = (letter, text) => {
  const strokes = STROKE_DICT[letter] ?? STROKE_DICT[letter.normalize("NFD")[0]];
  if (!strokes) {
    throw new Error(`the sign "${letter}" in "${text}" cannot be scratched into the wall: write it with letters, numbers and . , ' - ! ? &`);
  }

  return strokes;
};

// The strokes of one line of words with its middle at `middle` and its foot at `y`: {strokeList, left, right, high}. A line wider than `room` is written smaller.
export function layWords({text, middle, y, high, room}) {
  const letterList = [...text.toUpperCase().replace(/[’‘]/g, "'").replace(/[–—]/g, "-")];
  const lay = (size) => {
    const strokeList = [];
    let at = 0;
    letterList.forEach((letter, k) => {
      if (letter === " ") {
        at += SPACE * size;
        return;
      }
      const wide = (WIDTH_DICT[letter] ?? WIDE) * size * mix(0.94, 1.08, noise(k * 3.7 + text.length)), lean = 0.05 * (noise(k + 9.1) - 0.5), up = 0.06 * size * (noise(k * 1.9) - 0.5);
      findStrokes(letter, text).split("|").forEach((stroke, s) => {
        strokeList.push(stroke.split(" ").map((pair, p) => {
          const [u, v] = pair.split(",").map(Number), seed = k * 31 + s * 7 + p;
          return [at + u * wide + (0.5 - v) * lean * size + 0.03 * size * (noise(seed) - 0.5), y - size + v * size + up + 0.03 * size * (noise(seed + 0.5) - 0.5)];
        }));
      });
      at += wide + GAP * size;
    });

    return {strokeList, wide: at - GAP * size};
  };
  const first = lay(high), size = high * Math.min(1, room / first.wide), {strokeList, wide} = size < high ? lay(size) : first, left = middle - wide / 2;
  strokeList.forEach((list) => list.forEach((point) => { point[0] += left; }));

  return {strokeList, left, right: left + wide, high: size};
}

// Counted days: four strokes, and the fifth across them.
export function layDays({count, x, y, high, perRow}) {
  const strokeList = [];
  for (let day = 0; day < count; day += 1) {
    const group = Math.floor(day / 5), one = day % 5, wobble = (k) => 0.11 * high * (noise(day * 5.3 + k) - 0.5);
    const left = x + (group % perRow) * high * 1.25 + 0.16 * high * (noise(group * 2.7) - 0.5), top = y + Math.floor(group / perRow) * high * 1.55 + 0.14 * high * (noise(group * 4.1) - 0.5);
    strokeList.push(one < 4 ? [[left + one * high * 0.22 + wobble(1), top + wobble(2)], [left + one * high * 0.22 + wobble(3), top + high * mix(0.86, 1.06, noise(day)) + wobble(4)]]
      : [[left - high * 0.14, top + high * 0.75 + wobble(1)], [left + high * 0.82, top + high * 0.22 + wobble(2)]]);
  }

  return strokeList;
}

// Scratches the first `part` (0 to 1) of the strokes: the dark groove, and on its lower side the bright edge of the plaster.
export function scratch({pen, strokeList, part = 1, thick}) {
  const lengthList = strokeList.map((list) => list.slice(1).reduce((sum, [x, y], k) => sum + Math.hypot(x - list[k][0], y - list[k][1]), 0));
  let left = lengthList.reduce((sum, one) => sum + one, 0) * part;
  strokeList.forEach((list, s) => {
    if (left <= 0) {
      return;
    }
    const drawn = [list[0]];
    for (let k = 1; k < list.length && left > 0; k += 1) {
      const [ax, ay] = list[k - 1], [bx, by] = list[k], long = Math.max(0.001, Math.hypot(bx - ax, by - ay)), much = Math.min(1, left / long), stepCount = Math.max(1, Math.round(long / (thick * 1.6)));
      for (let step = 1; step <= stepCount; step += 1) {
        const u = Math.min(step / stepCount, much), seed = s * 13 + k * 5 + step;
        drawn.push([mix(ax, bx, u) + thick * 0.5 * (noise(seed) - 0.5), mix(ay, by, u) + thick * 0.5 * (noise(seed + 0.3) - 0.5)]);
      }
      left -= long;
    }
    const line = (move, width, style) => {
      Object.assign(pen, {lineWidth: width, strokeStyle: style, lineCap: "round", lineJoin: "round"});
      pen.beginPath();
      drawn.forEach(([x, y], k) => (k === 0 ? pen.moveTo(x + move, y + move) : pen.lineTo(x + move, y + move)));
      pen.stroke();
    };
    line(0, thick * 1.9, "rgba(70,58,46,0.30)");
    line(0, thick, "rgba(66,52,40,0.90)");
    line(thick * 0.38, thick * 0.4, "rgba(252,247,236,0.8)");
  });
}
