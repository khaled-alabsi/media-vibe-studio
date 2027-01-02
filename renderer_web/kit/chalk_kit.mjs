// Chalk drawings on a blackboard (`chalk_drawing`): each drawing is a few strokes the chalk draws one after the other, each word is written from
// its own side, and a piece can be moved, ringed or wiped away. Every frame is worked out from the time alone.
import {isRightToLeft} from "./right_to_left.mjs";

const NS = "http://www.w3.org/2000/svg", XLINK = "http://www.w3.org/1999/xlink";
const CHALK = {white: "#f5f3ea", yellow: "#ffe08a", pink: "#ffb3c9", blue: "#a9d6ff", green: "#b6e8b0", orange: "#ffc08a"};      // the chalkboard's own colours
const FONT_DIR = "../../assets/downloaded/fonts/", WORD_FONT = "Chalk Word", ARABIC_FONT = "Chalk Arabic";
// What a phone's player leaves free of a tall frame: 120 px at each side, 240 at the top, and the line over the subtitles (constitution rule 8).
const TALL_PART = {left: 120, top: 240, right: 120, bottom: 420}, WIDE_PART = {left: 120, top: 80, right: 120, bottom: 200};
const HAND_SHARE = 7 / 9;                     // what the hand holds and how thick it draws follows this part of the frame's short side: 840 px, a tall board's width
const LINE_WIDTH = 0.0095;                    // a chalk line's width as a share of it: about 8 px
const LARGE_SIZE = 40, THICKEST = 1.5;         // a drawing of this size (hundredths) and larger gets a line this much thicker
const DRAW_SECONDS = {one: 1.2, more: 0.28, most: 4}, ERASE_SECONDS = 1, MOVE_SECONDS = 1.2, RING_SECONDS = 0.8;
const HATCH_STEP = 7, HATCH_SHARE = 0.35;      // the gap between two hatching lines in the box of 100, and their share of the drawing's time
const SMEAR_SHARE = 0.17, GHOST = 0.03;        // how clearly the smear and the wiped chalk stay to be seen
const RING_ROOM = 0.035;                       // a ring stands this far outside what it rings, as a share of the same 840 px
const USUAL_GAP = 1.15;                        // from the middle of one copy to the middle of the next, in sizes of the drawing
const WORD_ROOM = 6;                          // a word stays this many pixels inside the board's part: the chalk's powder spreads past its letters
const HAND_FADE = 0.18;                      // the chalk or the eraser comes and goes in this many seconds

const make = (tag, attributes, parent) => {
  const element = document.createElementNS(NS, tag);
  Object.entries(attributes).forEach(([name, value]) => element.setAttribute(name, value));
  parent?.appendChild(element);

  return element;
};
const clamp = (value) => Math.min(1, Math.max(0, value));
const ease = (share) => { const part = clamp(share); return part * part * (3 - 2 * part); };

// The part of the frame the drawings stand in, in pixels.
export function findBoardPart(width, height) {
  const room = width < height ? TALL_PART : WIDE_PART;

  return {left: room.left, top: room.top, width: width - room.left - room.right, height: height - room.top - room.bottom};
}

// The middle of a word moved inwards until the word stands whole in the board's part; one wider than that part stands in its middle.
function holdInside(middle, half, boardPart) {
  const left = boardPart.left + half + WORD_ROOM, right = boardPart.left + boardPart.width - half - WORD_ROOM;

  return left > right ? boardPart.left + boardPart.width / 2 : Math.min(right, Math.max(left, middle));
}

function addChalkFilter(ink) {
  make("defs", {}, ink).innerHTML = `
    <filter id="chalk" filterUnits="userSpaceOnUse" x="0" y="0" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves="2" seed="4" result="noise"/>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="4" result="moved"/>
      <feTurbulence type="fractalNoise" baseFrequency="0.45 1.3" numOctaves="3" seed="11" result="grain"/>
      <feColorMatrix in="grain" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -3.0 2.15" result="mask"/>
      <feComposite in="moved" in2="mask" operator="in" result="core"/>
      <feGaussianBlur in="moved" stdDeviation="3" result="soft"/>
      <feComponentTransfer in="soft" result="powder"><feFuncA type="linear" slope=".22"/></feComponentTransfer>
      <feMerge><feMergeNode in="powder"/><feMergeNode in="core"/></feMerge>
    </filter>`;
}

// Where each copy of a drawing stands round its middle, in sizes of the drawing: [{dx, dy}], row by row.
export function placeCopies({count = 1, columns = 1, gap = USUAL_GAP} = {}) {
  const rows = Math.ceil(count / columns);

  return Array.from({length: count}, (_, k) => {
    const row = Math.floor(k / columns), inRow = Math.min(columns, count - row * columns);
    return {dx: (k % columns - (inRow - 1) / 2) * gap, dy: (row - (rows - 1) / 2) * gap};
  });
}

// The longest lines at 45 degrees through a box of 100: the clip leaves only what lies inside the shape.
const HATCH_LIST = Array.from({length: Math.floor(200 / HATCH_STEP)}, (_, k) => (k + 1) * HATCH_STEP)
  .map((sum) => `M ${Math.max(0, sum - 100)} ${Math.min(100, sum)} L ${Math.min(100, sum)} ${Math.max(0, sum - 100)}`);

// Every thing on the board as a piece that is drawn, moved and wiped by itself: one for each copy of a drawing and one for each word.
export async function buildPieces({stage, data, boardPart, width, height, kit}) {
  const fontList = [new FontFace(WORD_FONT, `url(${FONT_DIR}CaveatBrush-Regular.ttf)`), new FontFace(ARABIC_FONT, `url(${FONT_DIR}Amiri-Bold.ttf)`)];
  (await Promise.all(fontList.map((font) => font.load()))).forEach((font) => document.fonts.add(font));
  const smearLayer = document.createElement("div");
  stage.appendChild(smearLayer);
  const ink = make("svg", {id: "ink", width, height, viewBox: `0 0 ${width} ${height}`}, stage), unit = boardPart.width / 100;
  addChalkFilter(ink);
  const clipStore = ink.querySelector("defs"), chalkLayer = make("g", {filter: "url(#chalk)"}, ink), pieceList = [];
  const toPixel = ({x, y}) => ({x: boardPart.left + x * unit, y: boardPart.top + y / 100 * boardPart.height});
  const handSize = Math.min(width, height) * HAND_SHARE;
  const findLineWidth = (side) => handSize * LINE_WIDTH * Math.min(THICKEST, 0.75 + (THICKEST - 0.75) * side / handSize * 100 / LARGE_SIZE);

  // One stroke that can be drawn a part at a time: it knows its own length in pixels.
  const addStroke = (group, d, {colour, lineWidth, scale = 1, share = 1}) => {
    const path = make("path", {d, fill: "none", stroke: colour, "stroke-width": lineWidth / scale, "stroke-linecap": "round", "stroke-linejoin": "round"}, group);
    const length = path.getTotalLength();
    path.setAttribute("stroke-dasharray", `${length + 1} ${length + 1}`);

    return {path, length, room: length * scale * share};
  };

  (data.drawings || []).forEach((drawing, index) => {
    const {id, strokes, size, colour = "white", shaded = false, copies} = drawing, middle = toPixel(drawing), side = size * unit;
    placeCopies(copies).forEach(({dx, dy}, copy) => {
      const outer = make("g", {"data-piece": id}, chalkLayer), group = make("g", {}, outer);
      const place = {x: middle.x + dx * side, y: middle.y + dy * side}, paint = {colour: CHALK[colour], lineWidth: findLineWidth(side), scale: side / 100};
      const strokeList = strokes.map((d) => addStroke(group, d, paint));
      if (shaded) {
        const clipId = `inside-${index}-${copy}`, hatching = make("g", {"clip-path": `url(#${clipId})`, opacity: 0.75}, group);
        make("path", {d: strokes[0]}, make("clipPath", {id: clipId}, clipStore));
        const outline = strokeList.reduce((sum, stroke) => sum + stroke.room, 0), hatchList = HATCH_LIST.map((d) => addStroke(hatching, d, paint)), total = hatchList.reduce((sum, stroke) => sum + stroke.room, 0);
        hatchList.forEach((stroke) => { stroke.room *= outline * HATCH_SHARE / (1 - HATCH_SHARE) / total; });
        strokeList.push(...hatchList);
      }
      pieceList.push({id, number: copy + 1, outer, group, place, start: {...place}, scale: side / 100, offset: 50, half: {x: side / 2, y: side / 2}, gapRoom: side * ((copies?.gap ?? USUAL_GAP) - 1) / 2, strokeList});
      kit.markField?.(outer, `drawings.${index}`, `drawings.${index}.id`);
    });
  });

  (data.words || []).forEach((word, index) => {
    const {id, text, size = 10, colour = "white"} = word, isFromRight = isRightToLeft(text), place = toPixel(word);
    const outer = make("g", {"data-piece": id}, chalkLayer), group = make("g", {}, outer), clipId = `word-${index}`;
    const written = make("text", {"text-anchor": "middle", "dominant-baseline": "central", fill: CHALK[colour], "font-family": isFromRight ? `"${ARABIC_FONT}"` : `"${WORD_FONT}"`,
                                  "font-size": size * unit * 1.25, direction: isFromRight ? "rtl" : "ltr", "clip-path": `url(#${clipId})`}, group);
    written.textContent = text;
    const box = written.getBBox();
    place.x = holdInside(place.x, box.width / 2, boardPart);
    const curtain = make("rect", {x: box.x, y: box.y - box.height * 0.2, width: box.width, height: box.height * 1.4}, make("clipPath", {id: clipId}, clipStore));
    pieceList.push({id, number: 1, outer, group, place, start: {...place}, scale: 1, offset: 0, half: {x: box.width / 2, y: box.height / 2}, strokeList: [], word: {box, curtain, isFromRight, written}});
    kit.registerText(`words.${index}.text`, written);
    kit.markField?.(outer, `words.${index}`, `words.${index}.text`);
  });

  const hand = make("svg", {id: "hand", width, height, viewBox: `0 0 ${width} ${height}`}, stage);
  const chalk = make("g", {opacity: 0}, hand), eraser = make("g", {opacity: 0}, hand);
  buildChalk(chalk, handSize);
  buildEraser(eraser, handSize);

  const board = {ink, chalkLayer, smearLayer, boardPart, pieceList, handSize, toPixel, addStroke, ringWidth: handSize * LINE_WIDTH * THICKEST, chalk, eraser, moveList: [],
    // The pieces an event names, in its order: every copy of a drawing, or those of its `numbers` alone.
    findPieces({targets, numbers}) {
      const foundList = targets.flatMap((target) => pieceList.filter((piece) => piece.id === target && (!numbers || numbers.includes(piece.number))));
      if (!foundList.length) {
        throw new Error(`chalk_drawing: no drawing or word ${targets.join(", ")}${numbers ? ` with the numbers ${numbers.join(", ")}` : ""} stands on the board`);
      }
      return foundList;
    },
    readSeconds(event) {
      const count = event.action === "ring" ? 1 : board.findPieces(event).length;
      const usual = {draw: Math.min(DRAW_SECONDS.most, DRAW_SECONDS.one + (count - 1) * DRAW_SECONDS.more), erase: ERASE_SECONDS, move: MOVE_SECONDS, ring: RING_SECONDS}[event.action];
      return event.seconds ?? usual;
    },
    showHand(time) {
      const move = board.moveList.findLast(({from}) => from <= time), isHere = move && time <= move.to;
      const shown = isHere ? Math.min(1, move.isJoined?.before ? 1 : (time - move.from) / HAND_FADE, move.isJoined?.after ? 1 : (move.to - time) / HAND_FADE) : 0;
      [chalk, eraser].forEach((tool) => tool.setAttribute("opacity", 0));
      if (shown > 0) {
        const {x, y, turn = 0} = move.findPlace(clamp((time - move.from) / (move.to - move.from))), tool = move.isEraser ? eraser : chalk;
        tool.setAttribute("opacity", shown);
        tool.setAttribute("transform", `translate(${x} ${y}) rotate(${turn})`);
      }
    },
    // What a viewer sees at a second: {pieceList: [{id, number, drawn, shown, x, y, left, top, right, bottom}], ringCount}.
    readState() {
      return {ringCount: board.ringList.filter(({progress}) => progress > 0.99).length, pieceList: pieceList.map((piece) => ({
        id: piece.id, number: piece.number, drawn: piece.drawn ?? 1, shown: Number(piece.outer.getAttribute("opacity") ?? 1), x: piece.place.x, y: piece.place.y,
        left: piece.place.x - piece.half.x, top: piece.place.y - piece.half.y, right: piece.place.x + piece.half.x, bottom: piece.place.y + piece.half.y}))};
    },
    ringList: [],
  };
  pieceList.forEach((piece) => setDrawn(piece, 1));
  pieceList.forEach(setPlace);

  return board;
}

// A stick of chalk whose tip is at 0, 0, held from the lower right.
function buildChalk(group, handSize) {
  const long = handSize * 0.12, thick = handSize * 0.026, stick = make("g", {transform: "rotate(38)"}, group);
  make("rect", {x: 0, y: -thick / 2, width: long, height: thick, rx: thick * 0.28, fill: "#efece0"}, stick);
  make("rect", {x: thick * 0.2, y: -thick * 0.42, width: long - thick * 0.5, height: thick * 0.3, rx: thick * 0.15, fill: "#ffffff", opacity: 0.8}, stick);
  make("rect", {x: thick * 0.1, y: thick * 0.16, width: long - thick * 0.3, height: thick * 0.3, rx: thick * 0.15, fill: "#b9b5a4", opacity: 0.7}, stick);
}

// A felt eraser with a wooden back, its middle at 0, 0.
function buildEraser(group, handSize) {
  const wide = handSize * 0.15, high = handSize * 0.085;
  make("rect", {x: -wide / 2, y: -high / 2, width: wide, height: high, rx: high * 0.12, fill: "#8a5a34"}, group);
  make("rect", {x: -wide / 2 + high * 0.07, y: -high / 2 + high * 0.07, width: wide - high * 0.14, height: high * 0.34, rx: high * 0.1, fill: "#b57b49"}, group);
  [0.2, 0.44].forEach((down) => make("path", {d: `M ${-wide * 0.44} ${high * (down - 0.3)} C ${-wide * 0.1} ${high * (down - 0.36)}, ${wide * 0.15} ${high * (down - 0.22)}, ${wide * 0.44} ${high * (down - 0.3)}`, fill: "none", stroke: "#6e4526", "stroke-width": high * 0.025, opacity: 0.6}, group));
  make("rect", {x: -wide / 2, y: high * 0.26, width: wide, height: high * 0.34, rx: high * 0.08, fill: "#3b3f3c"}, group);
  make("rect", {x: -wide / 2, y: high * 0.47, width: wide, height: high * 0.13, rx: high * 0.06, fill: "#c9c8be", opacity: 0.75}, group);
}

function setPlace(piece) {
  const {outer, group, place, scale, offset} = piece;
  outer.setAttribute("transform", `translate(${place.x} ${place.y})`);
  group.setAttribute("transform", `scale(${scale}) translate(${-offset} ${-offset})`);
}

// Shows the first `share` of a piece's strokes, in the order the hand draws them.
function setDrawn(piece, share) {
  piece.drawn = share;
  if (piece.word) {
    const {box, curtain, isFromRight, written} = piece.word, open = box.width * share;
    written.setAttribute("visibility", share > 0 ? "visible" : "hidden");          // the layout check reads what is on the screen
    curtain.setAttribute("width", open);
    curtain.setAttribute("x", isFromRight ? box.x + box.width - open : box.x);
    return;
  }
  let left = piece.strokeList.reduce((sum, {room}) => sum + room, 0) * share;
  for (const {path, length, room} of piece.strokeList) {
    const part = clamp(left / room);
    path.setAttribute("stroke-dashoffset", (length + 1) * (1 - part));
    path.setAttribute("visibility", part > 0 ? "visible" : "hidden");
    left -= room;
  }
}

// Where the chalk's tip is once `share` of a piece is drawn, in the frame's pixels.
function findTip(piece, share) {
  const {place, scale, offset} = piece;
  if (piece.word) {
    const {box, isFromRight} = piece.word, along = isFromRight ? 1 - share : share;
    return {x: place.x + box.x + box.width * along, y: place.y + box.height * 0.22 * Math.sin(share * 40)};
  }
  let left = piece.strokeList.reduce((sum, {room}) => sum + room, 0) * share;
  const stroke = piece.strokeList.find(({room}) => { if (left <= room) return true; left -= room; return false; }) || piece.strokeList.at(-1);
  const point = stroke.path.getPointAtLength(stroke.length * clamp(left / stroke.room));

  return {x: place.x + (point.x - offset) * scale, y: place.y + (point.y - offset) * scale};
}

// The eraser's way over a piece: three strokes across it, from its top to its foot.
function findEraserPlace({place, half}, share) {
  const swings = 3, along = share * swings, swing = Math.min(swings - 1, Math.floor(along)), part = ease(along - swing);

  return {x: place.x + half.x * 0.8 * (swing % 2 ? 1 - 2 * part : 2 * part - 1), y: place.y + half.y * 1.3 * (share - 0.5), turn: -12 + 10 * Math.sin(share * 9)};
}

function addSmear(board, {place, half}, number) {
  const smear = document.createElement("img"), wide = half.x * 2.7, high = Math.max(half.y * 2.6, wide * 0.5);
  smear.className = "smear";
  smear.src = `../../assets/boards/patches/smudge-${1 + number % 6}.jpg`;
  Object.assign(smear.style, {left: `${place.x - wide / 2}px`, top: `${place.y - high / 2}px`, width: `${wide}px`, height: `${high}px`});
  board.smearLayer.appendChild(smear);

  return smear;
}

// Turns the events into tweens of the master timeline, and into the ways of the hand: the chalk or the eraser.
export function planHand({eventList, board, masterTimeline}) {
  const drive = (from, seconds, show) => {
    const state = {share: 0};
    masterTimeline.to(state, {share: 1, duration: seconds, ease: "none", onUpdate: () => show(state.share)}, from);
  };
  const hasStarted = new Set(), isWiped = new Set();          // the pieces an event so far drew or wiped, and those that are wiped off now
  const placeDict = new Map(board.pieceList.map((piece) => [piece, {...piece.place}]));          // where each piece stands once the events so far are done

  for (const event of eventList) {
    const seconds = board.readSeconds(event), pieceList = board.findPieces(event), {start} = event;
    if (event.action === "draw") {
      const each = seconds / pieceList.length;
      pieceList.forEach((piece, k) => {
        if (!hasStarted.has(piece)) {
          hasStarted.add(piece);
          setDrawn(piece, 0);
        }
        // a thing that was wiped off is drawn anew: until the chalk comes its ghost stays, whole, as the eraser left it
        const isAnew = isWiped.delete(piece);
        drive(start + k * each, each, (share) => {
          setDrawn(piece, isAnew && share === 0 ? 1 : share);
          if (isAnew) {
            piece.outer.setAttribute("opacity", share === 0 ? GHOST : 1);
          }
        });
        board.moveList.push({from: start + k * each, to: start + (k + 1) * each, findPlace: (share) => findTip(piece, share)});
      });
      joinMoves(board.moveList, pieceList.length);
    } else if (event.action === "erase") {
      const each = seconds / pieceList.length;
      pieceList.forEach((piece, k) => {
        hasStarted.add(piece);
        isWiped.add(piece);
        const smear = addSmear(board, {place: placeDict.get(piece), half: piece.half}, board.smearLayer.childElementCount);
        drive(start + k * each, each, (share) => {
          piece.outer.setAttribute("opacity", 1 - (1 - GHOST) * ease(share));
          smear.style.opacity = SMEAR_SHARE * ease(share);
        });
        board.moveList.push({from: start + k * each, to: start + (k + 1) * each, isEraser: true, findPlace: (share) => findEraserPlace(piece, share)});
      });
      joinMoves(board.moveList, pieceList.length);
    } else if (event.action === "move") {
      if (![event.x, event.y].every(Number.isFinite)) {
        throw new Error(`chalk_drawing: the move of ${event.targets.join(", ")} names no place: give it both x and y, from 0 to 100`);
      }
      const fromList = pieceList.map((piece) => ({...placeDict.get(piece)})), target = board.toPixel(event);
      const middle = {x: (Math.min(...fromList.map(({x}) => x)) + Math.max(...fromList.map(({x}) => x))) / 2, y: (Math.min(...fromList.map(({y}) => y)) + Math.max(...fromList.map(({y}) => y))) / 2};
      if (pieceList.length === 1 && pieceList[0].word) {
        target.x = holdInside(target.x, pieceList[0].half.x, board.boardPart);
      }
      pieceList.forEach((piece, k) => placeDict.set(piece, {x: fromList[k].x + target.x - middle.x, y: fromList[k].y + target.y - middle.y}));
      drive(start, seconds, (share) => pieceList.forEach((piece, k) => {
        const part = ease(share);
        piece.place = {x: fromList[k].x + (target.x - middle.x) * part, y: fromList[k].y + (target.y - middle.y) * part};
        setPlace(piece);
      }));
    } else if (event.action === "ring") {
      const hasNeighbour = board.pieceList.some((piece) => event.targets.includes(piece.id) && !pieceList.includes(piece) && !isWiped.has(piece));
      addRing(board, event, {pieceList, placeDict, seconds, drive, hasNeighbour});
    } else {
      throw new Error(`chalk_drawing has no action ${event.action}; it knows draw, erase, move and ring`);
    }
  }
}

// The hand goes from one piece to the next without leaving the board: only the first and the last of an event fade.
function joinMoves(moveList, count) {
  moveList.slice(-count).forEach((move, k, ownList) => {
    move.isJoined = {before: k > 0, after: k < ownList.length - 1};
  });
}

function addRing(board, event, {pieceList, placeDict, seconds, drive, hasNeighbour}) {
  const gapList = hasNeighbour ? pieceList.map(({gapRoom}) => gapRoom) : [];            // round some copies the ring runs halfway to the ones that still stand beside them
  const room = Math.min(board.handSize * RING_ROOM, ...gapList), boxList = pieceList.map((piece) => ({...placeDict.get(piece), half: piece.half}));
  const left = Math.min(...boxList.map(({x, half}) => x - half.x)) - room, right = Math.max(...boxList.map(({x, half}) => x + half.x)) + room;
  const top = Math.min(...boxList.map(({y, half}) => y - half.y)) - room, foot = Math.max(...boxList.map(({y, half}) => y + half.y)) + room;
  // round one thing the ring is a circle; round many it runs along their sides, so no corner of it crosses a thing. It closes a little beside where it began
  const corner = pieceList.length > 1 ? room * 1.6 : Math.min(right - left, foot - top) / 2, slip = room * 0.3, across = (left + right) / 2;
  const d = `M ${across} ${top} L ${right - corner} ${top} Q ${right} ${top}, ${right} ${top + corner} L ${right} ${foot - corner} Q ${right} ${foot}, ${right - corner} ${foot} `
    + `L ${left + corner} ${foot} Q ${left} ${foot}, ${left} ${foot - corner} L ${left} ${top + corner} Q ${left} ${top}, ${left + corner} ${top - slip / 2} L ${across + Math.min(corner, room)} ${top - slip}`;
  const ring = {progress: 0}, stroke = board.addStroke(make("g", {}, board.chalkLayer), d, {colour: CHALK[event.colour || "yellow"], lineWidth: board.ringWidth});
  const show = (share) => {
    ring.progress = share;
    stroke.path.setAttribute("stroke-dashoffset", (stroke.length + 1) * (1 - ease(share)));
    stroke.path.setAttribute("visibility", share > 0 ? "visible" : "hidden");
  };
  show(0);
  board.ringList.push(ring);
  drive(event.start, seconds, show);
  board.moveList.push({from: event.start, to: event.start + seconds, findPlace: (share) => stroke.path.getPointAtLength(stroke.length * ease(share))});
}
