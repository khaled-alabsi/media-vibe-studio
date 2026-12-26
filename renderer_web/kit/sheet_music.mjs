// The printed music of the sheet look (`sheet_kit.mjs`): a slow waltz made for this program, no song anybody owns, set in the free music font Bravura.
const GAP = 17;                                                              // between two lines of a staff, in the page's measure
export const STAFF_HIGH = 4 * GAP;
const GLYPH = {clef: "\uE050", sharp: "\uE262", three: "\uE083", four: "\uE084", black: "\uE0A4", half: "\uE0A3", dot: "\uE1E7", flagUp: "\uE240", flagDown: "\uE241", restQuarter: "\uE4E5", restHalf: "\uE4E4"};
const HEAD_WIDE = 1.18 * GAP, STEM_HIGH = 3.4 * GAP;
// how much room a note takes beside its neighbours
const ROOM = {e: 1, q: 1.55, qd: 2.1, h: 2.3, hd: 3};

// Each line has four bars of three quarters. A note is [length, step]: step 0 stands on the lowest line, each step is half a gap higher; `null` is a rest.
const TUNE = [
  [[["q", 4], ["q", 5], ["q", 6]], [["hd", 7]], [["q", 6], ["e", 5], ["e", 4], ["q", 3]], [["h", 2], ["q", null]]],
  [[["q", 2], ["q", 3], ["q", 4]], [["qd", 5], ["e", 6], ["q", 4]], [["h", 3], ["q", 1]], [["hd", 2]]],
  [[["e", 4], ["e", 5], ["q", 6], ["q", 8]], [["h", 7], ["q", 6]], [["e", 5], ["e", 4], ["q", 3], ["q", 5]], [["h", 4], ["q", null]]],
  [[["q", null], ["q", 1], ["q", 2]], [["h", 4], ["q", 3]], [["q", 2], ["e", 1], ["e", 2], ["q", 0]], [["hd", 1]]],
  [[["q", 4], ["e", 6], ["e", 5], ["q", 4]], [["qd", 3], ["e", 2], ["q", 1]], [["h", 2], ["q", 4]], [["hd", 3]]],
];

export function drawStaff(pen, {left, right, top, line, isLast, ink}) {
  const bottom = top + STAFF_HIGH, toY = (step) => bottom - step * GAP / 2, em = 4 * GAP;
  Object.assign(pen, {strokeStyle: ink, fillStyle: ink, textAlign: "left", lineCap: "butt", globalAlpha: 1, filter: "none"});
  const drawLine = (x1, y1, x2, y2, wide) => { pen.lineWidth = wide; pen.beginPath(); pen.moveTo(x1, y1); pen.lineTo(x2, y2); pen.stroke(); };
  const drawGlyph = (glyph, x, y) => { pen.font = `${em}px "Sheet Notes"`; pen.fillText(glyph, x, y); };

  // 1. The five lines, and what stands at their head.
  for (let k = 0; k < 5; k += 1) {
    drawLine(left, top + k * GAP, right, top + k * GAP, 2);
  }
  drawGlyph(GLYPH.clef, left + 10, toY(2));
  drawGlyph(GLYPH.sharp, left + 66, toY(8));
  if (line === 0) {
    drawGlyph(GLYPH.three, left + 96, toY(6));
    drawGlyph(GLYPH.four, left + 96, toY(2));
  }

  // 2. The bars, each as wide as its notes need.
  const barList = TUNE[line % TUNE.length], first = left + (line === 0 ? 146 : 104), needList = barList.map((bar) => 0.9 + bar.reduce((sum, [length]) => sum + ROOM[length], 0));
  const one = (right - first) / needList.reduce((sum, need) => sum + need, 0);
  let x = first;
  barList.forEach((bar, k) => {
    const end = x + needList[k] * one;
    let at = x + 0.55 * one;
    const noteList = bar.map(([length, step]) => { const place = {length, step, x: at}; at += ROOM[length] * one; return place; });
    drawNotes(noteList, {drawLine, drawGlyph, toY, pen});
    drawLine(end - 1, top, end - 1, bottom, 2.6);
    if (isLast && k === barList.length - 1) {
      drawLine(end - 14, top, end - 14, bottom, 2.6);
      drawLine(end - 4, top, end - 4, bottom, 8);
    }
    x = end;
  });
}

function drawNotes(noteList, {drawLine, drawGlyph, toY, pen}) {
  for (let k = 0; k < noteList.length; k += 1) {
    const {length, step, x} = noteList[k], next = noteList[k + 1], isBeamed = length === "e" && next?.length === "e";
    if (step === null) {
      drawGlyph(length === "h" ? GLYPH.restHalf : GLYPH.restQuarter, x, toY(4));
      continue;
    }
    drawGlyph(length.startsWith("h") ? GLYPH.half : GLYPH.black, x, toY(step));
    if (length.endsWith("d")) {
      drawGlyph(GLYPH.dot, x + HEAD_WIDE + 7, toY(step + (step % 2 ? 0 : 1)));
    }
    const isUp = (isBeamed ? (step + next.step) / 2 : step) < 4, side = isUp ? HEAD_WIDE - 1.4 : 1.4, way = isUp ? -1 : 1;
    if (!isBeamed) {
      const tip = toY(step) + way * STEM_HIGH;
      drawLine(x + side, toY(step), x + side, tip, 2.4);
      if (length === "e") {
        drawGlyph(isUp ? GLYPH.flagUp : GLYPH.flagDown, x + side - 1.2, tip);
      }
      continue;
    }
    drawGlyph(GLYPH.black, next.x, toY(next.step));
    const [from, to] = isUp ? [Math.min(toY(step), toY(next.step) + 6), Math.min(toY(next.step), toY(step) + 6)] : [Math.max(toY(step), toY(next.step) - 6), Math.max(toY(next.step), toY(step) - 6)];
    const [tip, nextTip] = [from + way * STEM_HIGH, to + way * STEM_HIGH];
    drawLine(x + side, toY(step), x + side, tip, 2.4);
    drawLine(next.x + side, toY(next.step), next.x + side, nextTip, 2.4);
    pen.beginPath();                                                                               // the beam over two eighths
    [[x + side - 1.2, tip], [next.x + side + 1.2, nextTip], [next.x + side + 1.2, nextTip - way * 9], [x + side - 1.2, tip - way * 9]].forEach(([px, py], n) => pen[n ? "lineTo" : "moveTo"](px, py));
    pen.fill();
    k += 1;
  }
}
