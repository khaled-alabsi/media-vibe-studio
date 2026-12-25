// The concert-poster look of a singer's video (`poster_print`, `poster_fold`, `poster_tear`, `poster_column`, `poster_wall`,
// `poster_quote`): photos printed in two inks or in their own colours, held so that every face stays whole, the grain of the paper, and
// words printed as on a screen print. `definePhotoRun` is the whole page of a tool that shows one photo after the other and differs from
// the next one only in how a photo gives way.
(function () {
  const INK = {cream: [255, 244, 224], navy: [24, 38, 92], coral: [240, 76, 62], yellow: [255, 208, 64], blue: [0, 150, 200]};
  // the two inks of a tint: the dark parts of the photo and the paper; "natural" keeps the photo's own colours
  const TINTS = {
    sun: {dark: INK.navy, light: [255, 226, 150]},
    rose: {dark: [120, 26, 48], light: [255, 214, 196]},
    lagoon: {dark: INK.navy, light: [184, 232, 226]},
    sea: {dark: [16, 84, 96], light: [255, 236, 190]},
    peach: {dark: INK.navy, light: [255, 176, 150]},
    plum: {dark: [96, 28, 84], light: [255, 224, 160]},
    natural: null,
  };
  // the lettering of each kind of music
  const LETTERING = {rock: "Bebas Neue", pop: "Bebas Neue", metal: "Metal Mania", soul: "Limelight", country: "Rye", hiphop: "Bungee"};
  const SAFE = {side: 120, top: 250, bottom: 1500};   // a Short's safe frame, constitution rule 8
  const PUSH_SHARE = 0.06;                 // a photo is this much larger at its end than at its start
  const PRINT_SECONDS = 0.45;              // a line of words is printed in this long
  const LABEL_SECONDS = 3;                 // a place or a year leaves again after this long
  const LEAVE_SECONDS = 0.3;               // and is gone in this long
  const LABEL_PX = {place: 118, year: 100, yearAlone: 230};
  const ROW_OF_BOX = 0.88;                 // rows of words stand this share of the font's own box apart; the scene check allows boxes 15% in common
  const LABEL_GAP_PX = 36;                // between a place and a year on one line
  const CHIN_ROOM_PX = 40;                // the room kept free under a large face's chin
  const SMALLEST_LABEL_SHARE = 0.59;      // a place or a year shrinks to this much of its size at most, to stand clear of a face
  const HAIR_SHARE = 0.4;               // the hair over a face, as a share of the face's height: words above a face stand clear of it where they can

  const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
  const ease = (value) => {
    const share = clamp(value);

    return share * share * (3 - 2 * share);
  };
  const mix = (from, to, share) => from + (to - from) * share;
  const toCss = (ink, alpha = 1) => `rgba(${ink.join(", ")}, ${alpha})`;
  const makeCanvas = (width, height) => Object.assign(document.createElement("canvas"), {width: Math.round(width), height: Math.round(height)});
  // the same row of numbers from 0 to 1 at every call, so a page draws the same at every seek
  const makeRandom = (seed) => {
    let state = seed;

    return () => {
      state = (state * 16807) % 2147483647;

      return state / 2147483647;
    };
  };
  const loadImage = async (source) => {
    const image = new Image();
    image.src = source.startsWith("/") && location.protocol === "file:" ? `file://${source}` : source;
    await image.decode();

    return image;
  };

  // A picture printed in the two inks of `tint`, on the canvas it is given; a natural one stays as it is.
  function printTint(canvas, tint) {
    const inks = TINTS[tint];
    if (!inks) {
      return canvas;
    }
    const context = canvas.getContext("2d");
    const picture = context.getImageData(0, 0, canvas.width, canvas.height);
    const data = picture.data;
    for (let at = 0; at < data.length; at += 4) {
      const share = ease(((0.3 * data[at] + 0.59 * data[at + 1] + 0.11 * data[at + 2]) / 255 - 0.04) / 0.92);
      for (let part = 0; part < 3; part += 1) {
        data[at + part] = mix(inks.dark[part], inks.light[part], share);
      }
    }
    context.putImageData(picture, 0, 0);

    return canvas;
  }

  const listFaces = (data, source) => (data.photo_faces || []).find((entry) => entry.src === source)?.faces || [];

  // A photo that fills an area, its faces whole from the first moment to the last: {canvas, draw(context, share), listFaceBoxes(share)}, where
  // `share` is how far its slow push in has come. `aim` is the point of the photo ({x, y}, shares) wanted in the middle. `printPhoto(canvas)` gives
  // the photo its inks; left out: the two of `tint`.
  async function makePhoto({kit, data, src, tint = "natural", aim = null, width, height, push = PUSH_SHARE, printPhoto = (canvas) => printTint(canvas, tint)}) {
    const image = await loadImage(src);
    const scale = kit.findCoverScale(image.naturalWidth, image.naturalHeight, width, height, src);
    const faceList = listFaces(data, src);
    const shown = {x: width / (image.naturalWidth * scale * (1 + push)), y: height / (image.naturalHeight * scale * (1 + push))};
    const middle = PhotoCameraKit.aimAtFaces({faceList, aim: aim || {x: faceList[0] ? faceList[0].x + faceList[0].w / 2 : 0.5, y: 0.45}, shown});
    const canvas = makeCanvas(image.naturalWidth * scale * (1 + push), image.naturalHeight * scale * (1 + push));
    canvas.getContext("2d", {willReadFrequently: tint !== "natural"}).drawImage(image, 0, 0, canvas.width, canvas.height);
    printPhoto(canvas);
    const placeAt = (share) => PhotoCameraKit.placePhoto({photoWidth: image.naturalWidth, photoHeight: image.naturalHeight, scale: scale * (1 + push * clamp(share)),
                                                          middleX: middle.x, middleY: middle.y, areaWidth: width, areaHeight: height});

    return {
      canvas, image, faceList, placeAt,
      draw: (context, share) => {
        const place = placeAt(share);
        context.drawImage(canvas, place.left, place.top, place.width, place.height);
      },
      listFaceBoxes: (share) => faceList.map((face) => {
        const place = placeAt(share);

        return {left: place.left + face.x * place.width, top: place.top + (face.y - 0.3 * face.h) * place.height,
                right: place.left + (face.x + face.w) * place.width,
                bottom: place.top + (face.y + face.h) * place.height + Math.min(CHIN_ROOM_PX, 0.12 * face.h * place.height)};
      }),
    };
  }

  // The fine grain of printed paper over the whole frame.
  function makeGrain(width, height) {
    const canvas = makeCanvas(width, height);
    const context = canvas.getContext("2d");
    const picture = context.createImageData(canvas.width, canvas.height);
    const random = makeRandom(7);
    for (let at = 0; at < picture.data.length; at += 4) {
      picture.data[at] = picture.data[at + 1] = picture.data[at + 2] = random() < 0.5 ? 0 : 255;
      picture.data[at + 3] = random() * 26;
    }
    context.putImageData(picture, 0, 0);

    return canvas;
  }

  async function loadLettering(genre) {
    const font = LETTERING[genre || "pop"];
    if (!font) {
      throw new Error(`no lettering for the kind of music "${genre}"; the kinds are ${Object.keys(LETTERING).join(", ")}`);
    }
    await document.fonts.ready;
    await document.fonts.load(`40px "${font}"`);

    return font;
  }

  // The height of a font's own box, as a share of its size: the scene check measures words by that box, not by their letters.
  const readFontBox = (font) => {
    const context = makeCanvas(1, 1).getContext("2d");
    context.font = `100px "${font}"`;
    const {fontBoundingBoxAscent, fontBoundingBoxDescent} = context.measureText("Ag");

    return (fontBoundingBoxAscent + fontBoundingBoxDescent) / 100;
  };
  const readRowShare = (font) => ROW_OF_BOX * readFontBox(font);

  // The room between a line and a smaller one beside it, so that their boxes share less of the smaller one than the scene check allows.
  const findLineGap = (font, size, otherSize) => Math.ceil(Math.max(0, readFontBox(font) * (((1 - ROW_OF_BOX) / 2) * (size + otherSize) - 0.12 * Math.min(size, otherSize))));

  // A line of words in `parent`, as large as `size` and never wider than `width`: {element, size, setShown(share)}. It is printed from its left to
  // its right; until its first moment it is hidden, so no check counts it as shown.
  function makeLine({parent, text, font, size, width, className = ""}) {
    const element = document.createElement("div");
    element.className = `poster-line ${className}`.trim();
    element.textContent = text;
    Object.assign(element.style, {fontFamily: `"${font}", "Inter", sans-serif`, textTransform: font === "Bebas Neue" ? "uppercase" : "none", fontSize: `${size}px`,
                                  lineHeight: String(readRowShare(font))});
    parent.append(element);
    const fitted = Math.min(size, Math.floor((size * width) / Math.max(1, element.offsetWidth)));
    element.style.fontSize = `${fitted}px`;

    return {element, size: fitted, height: element.offsetHeight, width: element.offsetWidth, setShown: (share) => {
      element.style.visibility = share > 0 ? "visible" : "hidden";
      element.style.clipPath = share >= 1 ? "none" : `inset(-10% ${100 * (1 - ease(share))}% -10% -5%)`;
    }};
  }

  // The words broken into the number of lines (at most `mostLines`) that lets them stand largest in `width` and `height`:
  // {lineList, size}. `font` is loaded already.
  function breakLargest({text, font, width, height, mostLines, mostSize}) {
    const context = makeCanvas(1, 1).getContext("2d");
    context.font = `100px "${font}"`;
    const wordList = (font === "Bebas Neue" ? text.toUpperCase() : text).split(" ");
    const measure = (words) => context.measureText(words.join(" ")).width / 100;
    let best = null;
    for (let count = 1; count <= Math.min(mostLines, wordList.length); count += 1) {
      // the narrowest column that still takes the words in `count` lines
      const breakAt = (column) => wordList.reduce((lines, word) => {
        const last = lines[lines.length - 1];
        if (last.length > 0 && measure([...last, word]) > column) {
          return [...lines, [word]];
        }

        return [...lines.slice(0, -1), [...last, word]];
      }, [[]]);
      let column = measure(wordList);
      while (column > 0.2 && breakAt(column * 0.98).length <= count) {
        column *= 0.98;
      }
      const lines = breakAt(column);
      const size = Math.min(mostSize, width / Math.max(...lines.map(measure)), height / (lines.length * readRowShare(font)));
      if (!best || size > best.size * 1.02) {
        best = {lines, size};
      }
    }
    const given = text.split(" ");
    let taken = 0;

    return {size: Math.floor(best.size), lineList: best.lines.map((words) => {
      taken += words.length;

      return given.slice(taken - words.length, taken).join(" ");
    })};
  }

  // What a photo run looks like in the concert-poster look; another look (sound_kit.js) names its own values.
  const POSTER_LOOK = {
    // the words of a photo, each printed at the event of its own name; `alonePx`: its size with no other word on the photo
    labelList: [{key: "place", px: LABEL_PX.place}, {key: "year", px: LABEL_PX.year, alonePx: LABEL_PX.yearAlone, className: "is-yellow"}],
    labelSeconds: LABEL_SECONDS,
    firstShare: 0.45,                      // how far the change to the first photo has come as the scene starts; 1: the photo stands there
    isCentred: false,                      // true: the words stand in the frame's middle, else at the safe frame's left edge
    isAlwaysDrawn: false,                  // true: `drawChange` draws a standing photo too, with a share of 1
    loadFont: (data) => loadLettering(data.genre),
    printPhoto: (canvas, photo) => printTint(canvas, photo.tint),
    makeLine,
    makeGrain,
  };

  // The page of a tool that shows one photo after the other. data: {genre, photos: [{id, src, tint, aim, place, year}]}; events: show, and one for each
  // word of the look's `labelList` (each names one photo). `drawChange({context, width, height, drawBelow, drawTop, share, number, time, faceBoxes})` draws
  // the moment one photo gives way to the next (`photo` is the one that comes, `photoBefore` the one that was there): `drawTop` draws the photo that was there (the bare paper before the first one), `drawBelow` the one that
  // comes, `share` runs from 0 to 1, `faceBoxes` ({top, below}) are the faces on both.
  function definePhotoRun({toolName, changeSeconds, drawChange, look = POSTER_LOOK, prepare = () => {}}) {
    D2V.defineTemplate(async ({timeline, kit}) => {
      kit.keepWholeFrame();
      const {width, height} = kit.frame();
      const data = timeline.data;
      const sceneEnd = timeline.duration || Math.max(...timeline.animations.map((one) => one.end));
      const font = await look.loadFont(data);
      const room = document.getElementById("room");
      const canvas = Object.assign(document.getElementById("picture"), {width, height});
      const context = canvas.getContext("2d");
      const grain = look.makeGrain?.(width, height);
      prepare({timeline, width, height, kit});

      // 1. The photos in the order they are shown: the first one from the scene's start, each other one from its `show`.
      const eventList = timeline.events.map((event) => ({event, start: kit.findEventStart(timeline, event)}));
      const findStart = (action, id) => eventList.find((entry) => entry.event.action === action && entry.event.targets[0] === id)?.start;
      const runList = [];
      for (const [index, photo] of data.photos.entries()) {
        const start = index === 0 ? -changeSeconds * look.firstShare : findStart("show", photo.id);
        if (start === undefined) {
          kit.sayNote(`The photo "${photo.id}" is never shown: give it a "show" on the word it belongs to.`);
          continue;
        }
        runList.push({...photo, index, start, picture: await makePhoto({kit, data, src: photo.src, tint: photo.tint, aim: photo.aim, width, height,
                                                                                printPhoto: (photoCanvas) => look.printPhoto(photoCanvas, photo)})});
      }
      runList.sort((one, other) => one.start - other.start);
      runList.forEach((run, number) => { run.end = number + 1 < runList.length ? runList[number + 1].start + changeSeconds : sceneEnd; });
      const readPush = (run, time) => (time - run.start) / (run.end - run.start);

      // 2. The words of a photo (its place and its year): under the faces, or above them when a face stands low.
      const labelList = [];
      for (const run of runList) {
        const saidList = look.labelList.map((label) => ({...label, start: run[label.key] ? findStart(label.key, run.id) : undefined})).filter((label) => label.start !== undefined)
          .sort((one, other) => one.start - other.start);      // the word said last stands lowest, so letters that jump up into their row cross no word that stands
        const lineList = saidList.map(({key, px, alonePx, className = "", start}) => {
          const line = look.makeLine({parent: room, text: String(run[key]), font, size: saidList.length === 1 ? alonePx ?? px : px, width: width - 2 * SAFE.side, className});
          kit.registerText(`${run.id}:${key}`, line.element);
          kit.markField(line.element, `photos.${run.index}.${key}`, `photos.${run.index}.${key}`);

          return {...line, key, start};
        });
        if (lineList.length === 0) {
          continue;
        }
        const boxList = [0, 0.5, 1].flatMap((share) => run.picture.listFaceBoxes(share));
        // the words stand as large as the room beside the faces lets them
        const findLeft = (blockWidth) => (look.isCentred ? Math.round((width - blockWidth) / 2) : SAFE.side);
        const findTop = (blockWidth, blockHeight, hairShare) => [SAFE.bottom - blockHeight, SAFE.top].find((top) => boxList.every(
          (box) => box.bottom < top || box.top - hairShare * (box.bottom - box.top) > top + blockHeight || box.left > findLeft(blockWidth) + blockWidth || box.right < findLeft(blockWidth)));
        const heightList = () => lineList.map((line) => line.height);
        const widthList = () => lineList.map((line) => line.width);
        const sum = (list) => list.reduce((total, one) => total + one, 0);
        // one under the other, or, with less room, side by side on one line
        const findPlace = (hairShare) => {
          const stackedTop = findTop(Math.max(...widthList()), sum(heightList()), hairShare);
          if (stackedTop !== undefined) {
            return {top: stackedTop, isRow: false};
          }
          const rowWidth = sum(widthList()) + LABEL_GAP_PX * (lineList.length - 1);
          const rowTop = rowWidth > width - 2 * SAFE.side ? undefined : findTop(rowWidth, Math.max(...heightList()), hairShare);

          return rowTop === undefined ? null : {top: rowTop, isRow: true};
        };
        const fullSizeList = lineList.map((line) => line.size);
        let place = null;
        // first clear of the hair at every size, then, where no size fits so, clear of the faces alone
        for (const hairShare of [HAIR_SHARE, 0]) {
          for (let share = 1; !place && share >= SMALLEST_LABEL_SHARE; share -= 0.1) {
            lineList.forEach((line, number) => {
              line.element.style.fontSize = `${Math.floor(fullSizeList[number] * share)}px`;
              Object.assign(line, {height: line.element.offsetHeight, width: line.element.offsetWidth});
            });
            place = findPlace(hairShare);
          }
        }
        if (!place) {
          throw new Error(`${toolName}: the photo "${run.id}" leaves no place for its words beside the face. Choose a photo with the face higher up, or leave its place and year out.`);
        }
        // the words stand until the next photo has begun to come, never cut short before it
        const isLast = run === runList[runList.length - 1];
        const leaveAt = Math.min(isLast ? Infinity : run.end - changeSeconds + 0.15,Math.max(...lineList.map((line) => line.start)) + look.labelSeconds);
        let {top} = place;
        let left = findLeft(sum(widthList()) + LABEL_GAP_PX * (lineList.length - 1));
        const rowHeight = Math.max(...heightList());
        for (const line of lineList) {
          left = place.isRow ? left : findLeft(line.width);
          const lineTop = place.isRow ? place.top + rowHeight - line.height : top;
          Object.assign(line.element.style, {left: `${left}px`, top: `${lineTop}px`});
          labelList.push({...line, runId: run.id, leaveAt, top: lineTop, left});
          top += place.isRow ? 0 : line.height;
          left += place.isRow ? line.width + LABEL_GAP_PX : 0;
        }
      }

      // 3. Drawing one moment. The picture depends only on the time, so a seek to any second draws the same.
      const drawPaper = () => {
        context.fillStyle = toCss(INK.cream);
        context.fillRect(0, 0, width, height);
      };
      const drawMoment = (time) => {
        const number = Math.max(0, runList.findLastIndex((run) => time >= run.start));
        const run = runList[number];
        const before = runList[number - 1];
        const share = clamp((time - run.start) / changeSeconds);
        const drawRun = () => run.picture.draw(context, readPush(run, time));
        context.setTransform(1, 0, 0, 1, 0, 0);
        if (share >= 1 && !look.isAlwaysDrawn) {
          drawRun();
        } else {
          drawChange({context, width, height, share, number, time, photo: run, photoBefore: before, drawBelow: drawRun, drawTop: () => (before ? before.picture.draw(context, readPush(before, time)) : drawPaper()),
                      faceBoxes: {below: run.picture.listFaceBoxes(readPush(run, time)), top: before ? before.picture.listFaceBoxes(readPush(before, time)) : []}});
        }
        if (grain) {
          context.drawImage(grain, 0, 0);
        }
        kit.markField(canvas, `photos.${run.index}`, `photos.${run.index}.src`);
        labelList.forEach((line) => {
          const staying = (line.leaveAt - time) / LEAVE_SECONDS;
          line.setShown(Math.min((time - line.start) / PRINT_SECONDS, staying), staying);
        });
        window.posterState = {time, shown: run.id, share, faceBoxes: run.picture.listFaceBoxes(readPush(run, time)), frame: {width, height},
                              labels: labelList.map(({runId, key, top, left, height: lineHeight, width: lineWidth}) => ({runId, key, top, bottom: top + lineHeight, left, right: left + lineWidth}))};
      };
      kit.onSeek(drawMoment);
      drawMoment(0);

      // 4. The layout report looks at each photo once it stands, and at each word once it is printed.
      for (const {event, start} of eventList) {
        const animation = timeline.animations.find((one) => one.index === event.animation);
        kit.addLayoutMoment(event.animation, Math.min(sceneEnd - 0.1, animation.end - 0.05, start + (event.action === "show" ? changeSeconds : PRINT_SECONDS) + 0.1));
      }
    });
  }

  window.PosterKit = {INK, TINTS, POSTER_LOOK, SAFE, PRINT_SECONDS, clamp, ease, mix, toCss, makeCanvas, makeRandom, loadImage, printTint, makePhoto, makeGrain, loadLettering,
                      makeLine, breakLargest, findLineGap, readRowShare, definePhotoRun};
})();
