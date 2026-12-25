// One scene of the highway look, for its five tools (`highway_roles`, `highway_photo`, `highway_life`, `highway_quote`, `highway_farewell`): reads the
// photos and their faces, plans the ride by the scene's events, builds the road and keeps the unseen words at the place of the drawn letters.
import { LETTERS, PAPER, PLATE, SCREEN_PHOTO, SHIELD } from "./boards.mjs";
import { BOARD, FOCAL_PX, SIGNS, clamp, findFramePlace, mix, planRests, planRide } from "./ride.mjs";
import { openRoad } from "./road_film.mjs";

const REST_MIDDLE = { x: 0.5, y: 0.42 };          // the point of a photo in the print's middle, moved only to keep a face whole
const LATEST_ARRIVAL = 2.2;                       // the ride may reach a board at most this long after the word that names it
const FACE_ROOM_PX = 20;                          // kept between a plate or a shield and a face
const SETTLE_SECONDS = { caption: 0.6, year: 0.9, plate: 0.6 };      // after this a part stands and can be read
const QUOTE = { side: 150, top: 0.53, bottom: 0.885, largest: 120, least: 56, step: 4, line: 1.24 };     // the words' room on the drive-in's screen, in its pixels and shares of its height
const LEAST_REMEMBER_REST = 3.2;                  // the name and the years stand at least this long before the farewell's ride goes on

export const isQuickView = (timeline) => timeline.isLiveView === true || timeline.layoutOnly === true;
export const findSceneEnd = (timeline) => timeline.duration || Math.max(...timeline.animations.map((one) => one.end));

async function loadImage(source) {
  const image = new Image();
  image.src = source.startsWith("/") && location.protocol === "file:" ? `file://${source}` : source;
  await image.decode();
  return image;
}
function hasClearCorner(image) {
  const canvas = Object.assign(document.createElement("canvas"), { width: 1, height: 1 }), pen = canvas.getContext("2d");
  pen.drawImage(image, 0, 0, 8, 8, 0, 0, 1, 1);
  return pen.getImageData(0, 0, 1, 1).data[3] < 40;
}
function hashText(text) { let sum = 7; for (const letter of text) sum = (sum * 31 + letter.codePointAt(0)) % 100003; return sum; }

// A photo's place on its print for any height of the photo's part: it covers that part, with its faces whole.
function makePlaceFinder({ kit, toolName, name, image, src, faceList, isScreen }) {
  const zoom = FOCAL_PX / BOARD.stop;    // screen pixels of a metre on the board, while the ride rests
  kit.findCoverScale(image.naturalWidth, image.naturalHeight, BOARD.width * zoom, BOARD.height * zoom, src);     // refuses a photo that would turn soft
  const holdAt = (height) => {
    const scale = Math.max(PAPER.width / image.naturalWidth, height / image.naturalHeight);
    const shown = { x: Math.min(1, PAPER.width / (image.naturalWidth * scale)), y: Math.min(1, height / (image.naturalHeight * scale)) };
    return PhotoCameraKit.holdFacesWhole({ toolName, photoName: name, move: { from: REST_MIDDLE, to: REST_MIDDLE }, faceList, wideShown: shown, closeShown: shown }).to;
  };
  const whole = holdAt(PAPER.height), small = isScreen ? holdAt(PAPER.height * SCREEN_PHOTO) : whole;
  return (height) => {
    const share = isScreen ? clamp((1 - height / PAPER.height) / (1 - SCREEN_PHOTO), 0, 1) : 0;
    const scale = Math.max(PAPER.width / image.naturalWidth, height / image.naturalHeight);
    return PhotoCameraKit.placePhoto({ photoWidth: image.naturalWidth, photoHeight: image.naturalHeight, scale, middleX: mix(whole.x, small.x, share), middleY: mix(whole.y, small.y, share), areaWidth: PAPER.width, areaHeight: height });
  };
}

// The words of a quote in rows as large as their room on the screen allows.
function layQuote({ text, toolName }) {
  const pen = document.createElement("canvas").getContext("2d"), wide = PAPER.width - 2 * QUOTE.side, high = PAPER.height * (QUOTE.bottom - QUOTE.top), wordList = `“${text.trim()}”`.split(/\s+/);
  for (let size = QUOTE.largest; size >= QUOTE.least; size -= QUOTE.step) {
    pen.font = `${size}px Rye`;
    const rowList = [""];
    for (const word of wordList) {
      const longer = `${rowList.at(-1)} ${word}`.trim();
      if (pen.measureText(longer).width <= wide || rowList.at(-1) === "") rowList[rowList.length - 1] = longer;
      else rowList.push(word);
    }
    const line = size * QUOTE.line, tall = rowList.length * line;
    if (tall > high || rowList.some((row) => pen.measureText(row).width > wide)) continue;
    const top = PAPER.height * QUOTE.top + (high - tall) / 2;
    return { size, rowList: rowList.map((row, number) => ({ text: row, y: top + (number + 0.5) * line, width: pen.measureText(row).width })) };
  }
  throw new Error(`${toolName}: the quote is too long for the screen: ${text.length} letters; give at most about 25 words`);
}

// `photoList`: one entry a billboard, {id, src, field, word (the second its event starts), kind, caption, year, plate, quote}; a caption, a year and a plate
// are {text, at, field}, a quote {text, at, seconds, field}. `signList`: {src or thing, field}. `light`: the hours the scene goes from and to.
export async function openHighway({ timeline, kit, toolName, photoList = [], signList = [], light, isRollingIn = false, runSeconds, rememberAt = null }) {
  kit.keepWholeFrame();
  await Promise.all(["20px Rye", "20px Bebas"].map((font) => document.fonts.load(font)));
  const { width, height } = kit.frame();
  const canvas = Object.assign(document.getElementById("picture"), { width, height }), texts = document.getElementById("texts"), duration = findSceneEnd(timeline);

  // 1. The billboards: photos, faces, and the times the ride rests before each.
  const restList = photoList.length ? planRests({ wordList: photoList.map((photo) => photo.word), duration, isRollingIn }) : [];
  const boardList = [];
  for (const [number, photo] of photoList.entries()) {
    const rest = restList[number], image = await loadImage(photo.src), name = `the photo ${photo.id ?? photo.src}`;
    if (number > 0 && rest.at - photo.word > LATEST_ARRIVAL) {
      throw new Error(`${toolName}: ${name} is named too soon after the one before: the ride needs about 3 seconds from one billboard to the next; put its \`show\` later, or leave a photo out`);
    }
    const faceList = (timeline.data.photo_faces || []).find((one) => one.src === photo.src)?.faces || [];
    const board = { ...photo, ...rest, image, faceList, kind: photo.kind ?? "print", findPlace: makePlaceFinder({ kit, toolName, name, image, src: photo.src, faceList, isScreen: photo.kind === "screen" }) };
    if (board.year) board.year = { ...board.year, text: String(board.year.text), at: Math.max(board.year.at, number > 0 || isRollingIn ? rest.at - 0.1 : 0.1) };
    if (board.caption) board.caption = { ...board.caption, shown: board.caption.text, text: board.caption.text.toUpperCase(), at: Math.max(board.caption.at, rest.at) };
    if (board.quote) board.words = { ...board.quote, ...layQuote({ text: board.quote.text, toolName }) };
    boardList.push(board);
  }
  const signs = await Promise.all(signList.map(async (sign) => {
    const image = sign.src ? await loadImage(sign.src) : null;
    return { ...sign, image, isClear: image !== null && hasClearCorner(image) };
  }));
  const isLeaving = rememberAt !== null && duration - 2.6 >= Math.max(rememberAt + LEAST_REMEMBER_REST, boardList.at(-1).at + 1.5);
  planRide({ boardList, signList: signs, duration, light, isRollingIn, isLeaving, runSeconds, startSeed: hashText(photoList.map((photo) => photo.src.split("/").at(-1)).join()) });

  // 2. The shield and the plate stand where no face is.
  const findFaceBoxes = (board, time) => {
    const shown = board.words ? PAPER.height * mix(1, SCREEN_PHOTO, clamp((time - board.words.at) / 0.7, 0, 1)) : PAPER.height, place = board.findPlace(shown);
    const toFrame = (x, y) => findFramePlace(board, time, (x / PAPER.width - 0.5) * BOARD.width, BOARD.foot + BOARD.height * (1 - y / PAPER.height));
    return board.faceList.map((face) => {
      const first = toFrame(place.left + face.x * place.width, place.top + face.y * place.height), last = toFrame(place.left + (face.x + face.w) * place.width, place.top + (face.y + face.h) * place.height);
      return { left: first.x, top: first.y, right: last.x, bottom: last.y };
    });
  };
  const findBox = (board, time, { right, up, before = 0, wide, tall }) => {
    const { x, y, zoom } = findFramePlace(board, time, right, up, before);
    return { left: x - wide * zoom / 2, top: y - tall * zoom / 2, right: x + wide * zoom / 2, bottom: y + tall * zoom / 2 };
  };
  const isOnFace = (board, box) => findFaceBoxes(board, board.until).some((face) => face.left < box.right + FACE_ROOM_PX && face.right > box.left - FACE_ROOM_PX && face.top < box.bottom + FACE_ROOM_PX && face.bottom > box.top - FACE_ROOM_PX);
  const findShieldBox = (board, time, { side, isOnTop }) => findBox(board, time, { right: isOnTop ? 0 : SHIELD.right * side, up: isOnTop ? SHIELD.top : SHIELD.up, before: isOnTop ? 0.1 : SHIELD.before, wide: 2 * SHIELD.reach, tall: 1.94 });
  const findPlateBox = (board, time, { side }) => findBox(board, time, { right: PLATE.right * side, up: PLATE.up, before: PLATE.before, wide: PLATE.width, tall: PLATE.height });
  for (const board of boardList) {
    const name = `the photo ${board.id ?? board.src}`;
    if (board.year) {
      const place = [{ side: -1 }, { side: 1 }, ...(board.caption ? [] : [{ side: 0, isOnTop: true }])].find((one) => one.isOnTop || !isOnFace(board, findShieldBox(board, board.until, one)));
      if (!place) throw new Error(`${toolName}: the year ${board.year.text} would lie on a face on both sides of ${name}; leave its caption out, so the year stands over the billboard, or cut the photo wider round the person`);
      Object.assign(board.year, place);
    }
    if (board.plate) {
      const place = [{ side: 1 }, { side: -1 }].find((one) => !isOnFace(board, findPlateBox(board, board.until, one)));
      if (!place) throw new Error(`${toolName}: the plate with the years would lie on a face of ${name}; choose a photo with the face in its upper two thirds`);
      Object.assign(board.plate, place);
    }
  }

  // 3. The road, and the unseen words over it.
  const road = await openRoad({ canvas, isQuick: isQuickView(timeline) });
  const wordList = [], addWords = (id, text, part, findPlaceAt, className = "") => {
    const element = Object.assign(document.createElement("div"), { className: `highway-words ${className}`, textContent: text });
    element.style.fontSize = "100px";
    texts.append(element);
    const natural = element.offsetWidth / 100;
    kit.registerText(id, element);
    kit.markField(element, part.markedAs ?? part.field, part.field);
    wordList.push({ element, natural, ...part, findPlaceAt });
  };
  for (const [number, board] of boardList.entries()) {
    const id = board.id ?? String(number);
    if (board.caption) {
      const { size } = board.caption, up = BOARD.foot + BOARD.height + LETTERS.gap + size.tall / 2;
      addWords(`caption-${id}`, board.caption.shown, { from: board.caption.at + SETTLE_SECONDS.caption, until: board.until, field: board.caption.field, markedAs: board.field }, (time) => findBox(board, time, { right: 0, up, wide: size.wide, tall: size.tall }));
    }
    if (board.year) {
      addWords(`year-${id}`, board.year.text, { from: board.year.at + SETTLE_SECONDS.year, until: board.until, field: board.year.field, markedAs: board.field }, (time) => {
        const { left, top, right, bottom } = findShieldBox(board, time, board.year), wide = right - left;     // the figures fill the shield's middle
        return { left: left + wide * 0.17, right: right - wide * 0.17, top: top + wide * 0.36, bottom: bottom - wide * 0.27 };
      }, "year");
    }
    if (board.plate) {
      addWords(`plate-${id}`, board.plate.text, { from: board.plate.at + SETTLE_SECONDS.plate, until: board.until, field: board.plate.field }, (time) => {
        const { left, top, right, bottom } = findPlateBox(board, time, board.plate), wide = right - left;
        return { left: left + wide * 0.1, right: right - wide * 0.1, top: top + wide * 0.06, bottom: bottom - wide * 0.06 };
      });
    }
    board.words?.rowList.forEach((row, place) => {
      const from = board.words.at + 1 + place * board.words.seconds / board.words.rowList.length;
      addWords(`quote-${place}`, row.text, { from, until: board.until, field: board.words.field }, (time) => {
        const up = BOARD.foot + BOARD.height * (1 - row.y / PAPER.height), metres = BOARD.width / PAPER.width;
        return findBox(board, time, { right: 0, up, wide: row.width * metres, tall: board.words.size * metres });
      });
    });
    board.print = Object.assign(document.createElement("div"), { className: "highway-print" });
    texts.prepend(board.print);
  }
  kit.setFaceBoxProvider(() => window.highwayState.faceList.map((face) => ({ box: [face.left, face.top, face.right, face.bottom] })));

  // 4. One moment.
  const drawMoment = (time) => {
    road.seek(time);
    const at = boardList.find((board) => time >= board.at - 0.05 && time <= board.until) ?? null;
    for (const board of boardList) {
      const box = findBox(board, time, { right: 0, up: BOARD.foot + BOARD.height / 2, wide: BOARD.width, tall: BOARD.height });
      board.print.style.display = board === at ? "block" : "none";
      if (board === at) Object.assign(board.print.style, { left: `${box.left}px`, top: `${box.top}px`, width: `${box.right - box.left}px`, height: `${box.bottom - box.top}px` });
      kit.markField(board.print, board === at ? board.field : null, board.srcField ?? `${board.field}.src`);
    }
    if (signs.length) {     // a click opens the sign the ride comes up to
      const next = SIGNS.find((one) => time <= one.seenAt) ?? SIGNS.at(-1);
      kit.markField(canvas, next.field, `${next.field}.${next.src ? "src" : "thing"}`);
    }
    const shownList = [];
    for (const words of wordList) {
      const isShown = time >= words.from && time <= words.until;
      words.element.style.visibility = isShown ? "visible" : "hidden";
      if (!isShown) continue;
      const box = words.findPlaceAt(time), size = (box.right - box.left) / words.natural;
      Object.assign(words.element.style, { left: `${box.left}px`, top: `${(box.top + box.bottom - size) / 2}px`, fontSize: `${size}px` });
      shownList.push({ id: words.element.textContent, ...box });
    }
    // what a test or a reviewer reads off the page
    window.highwayState = { time, photoId: at ? at.id ?? at.src : null, wordList: shownList, faceList: at ? findFaceBoxes(at, time) : [], restList: boardList.map(({ id, at: from, until }) => ({ id, from, until })), isLeaving };
  };
  kit.onSeek(drawMoment);
  drawMoment(0);

  // 5. The layout report looks once each part of an event stands.
  const lastSeconds = duration - (isLeaving ? 2.7 : 0.1);
  for (const event of timeline.events) {
    const start = kit.findEventStart(timeline, event), board = boardList.find((one) => one.id !== undefined && one.id === event.targets[0]) ?? boardList[0];
    const ready = event.action === "caption" ? board.caption.at + 0.7 : event.action === "show" && board?.words ? board.words.at + board.words.seconds + 1.1 : Math.max(start + 1.4, (board?.at ?? 0) + 1);
    kit.addLayoutMoment(event.animation, Math.min(lastSeconds, ready));
  }
  if (timeline.events.length === 0) kit.addLayoutMoment(timeline.animations[0].index, Math.min(lastSeconds, 1.5));
}
