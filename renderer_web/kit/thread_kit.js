// Cloth and thread of the red-thread look (`thread_quote`, `thread_cloth`): photos printed on linen, twisted yarn along a path, stitched
// letters, a needle, a thread that tears. Every function draws the same picture for the same input, so a video of it is the same on every render.

const ThreadKit = (() => {
  const STEP = 4;                                   // the distance between two points of a sampled path, in pixels
  const FONT_URL = "../../assets/fonts/EMSAllure.svg";   // the one-line script the thread writes in
  const PHOTO_WEAVE = 0.55;                         // how strongly the linen shows through a printed photo
  const CLOSER_SHARE = 0.045;                       // the camera comes this much closer to a photo while it stands
  const CAMERA_MIDDLE_Y = 0.42;                     // the point of the frame's height it comes closer to
  const NEEDLE_PX = 190;
  const SCRIPT_NEEDLE_PX = 140;                   // a shorter one for the turns of letters
  const TIGHTEN_SECONDS = 0.7;                      // a thread that will tear is pulled across in this long
  const FRAY_SECONDS = 0.5;                         // its fibres open in this long before it tears
  const RED = {dark: "#6d0a18", body: "#c5162e", light: "#f0566a"};
  const NAVY = {dark: "#10182b", body: "#26355a", light: "#5a6d9c"};
  const CREAM = {dark: "#8f8267", body: "#f1e8d4", light: "#ffffff"};

  const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
  const mix = (from, to, share) => from + (to - from) * share;
  const easeInOut = (share) => { const s = clamp(share); return s < 0.5 ? 4 * s * s * s : 1 - Math.pow(-2 * s + 2, 3) / 2; };
  const easeOut = (share) => 1 - Math.pow(1 - clamp(share), 3);
  const share = (time, start, end) => clamp((time - start) / Math.max(0.0001, end - start));

  // the same number between 0 and 1 for the same index
  const noise = (index) => { const value = Math.sin(index * 127.1 + 311.7) * 43758.5453; return value - Math.floor(value); };

  // Points at an even distance along straight lines between the given points.
  function resample(points, step = STEP) {
    const result = [points[0].slice()];
    let left = step;
    for (let i = 1; i < points.length; i += 1) {
      let [x0, y0] = points[i - 1];
      const [x1, y1] = points[i];
      let length = Math.hypot(x1 - x0, y1 - y0);
      while (length >= left) {
        const part = left / length;
        x0 += (x1 - x0) * part;
        y0 += (y1 - y0) * part;
        result.push([x0, y0]);
        length = Math.hypot(x1 - x0, y1 - y0);
        left = step;
      }
      left -= length;
    }
    return result;
  }

  // A soft curve through the given points, sampled at an even distance.
  function curve(points, step = STEP) {
    if (points.length < 3) {
      return resample(points, step);
    }
    const dense = [];
    for (let i = 0; i < points.length - 1; i += 1) {
      const a = points[Math.max(0, i - 1)], b = points[i], c = points[i + 1], d = points[Math.min(points.length - 1, i + 2)];
      const pieces = Math.max(6, Math.ceil(Math.hypot(c[0] - b[0], c[1] - b[1]) / 5));
      for (let k = 0; k < pieces; k += 1) {
        const t = k / pieces, t2 = t * t, t3 = t2 * t;
        dense.push([0, 1].map((axis) => 0.5 * (2 * b[axis] + (c[axis] - a[axis]) * t + (2 * a[axis] - 5 * b[axis] + 4 * c[axis] - d[axis]) * t2
                                               + (3 * b[axis] - a[axis] - 3 * c[axis] + d[axis]) * t3)));
      }
    }
    dense.push(points[points.length - 1]);
    return resample(dense, step);
  }

  const circle = (x, y, radius, from = -90, turn = 360) => Array.from({length: 25}, (_, k) => {
    const angle = (from + turn * k / 24) * Math.PI / 180;
    return [x + radius * Math.cos(angle), y + radius * Math.sin(angle)];
  });

  // The strokes of a text in a one-line font: a list of sampled paths, in the order a hand writes them.
  function writeText(font, text, x, y, size) {
    const scale = size / 1000;
    const strokes = [];
    let pen = x;
    for (const letter of text) {
      const glyph = font[letter];
      if (!glyph) {
        throw new Error(`the thread cannot write the letter "${letter}" of "${text}": take the letters "stitched" for it`);
      }
      for (const part of glyph.d.split("M").filter((piece) => piece.trim())) {
        const numbers = part.replace(/L/g, " ").trim().split(/[\s,]+/).map(Number);
        const points = [];
        for (let k = 0; k + 1 < numbers.length; k += 2) {
          points.push([pen + numbers[k] * scale, y - numbers[k + 1] * scale]);
        }
        if (points.length > 1) {
          strokes.push(resample(points, 3));
        }
      }
      pen += glyph.advance * scale;
    }
    return {strokes, endX: pen};
  }

  function trace(context, points, dx = 0, dy = 0) {
    context.beginPath();
    context.moveTo(points[0][0] + dx, points[0][1] + dy);
    for (let i = 1; i < points.length; i += 1) {
      context.lineTo(points[i][0] + dx, points[i][1] + dy);
    }
  }

  // One yarn of two twisted plies along the sampled points, with its shadow on the cloth.
  function drawYarn(context, points, {width = 13, colour = RED, lift = 1, fuzz = true} = {}) {
    if (!points || points.length < 2) {
      return;
    }
    context.save();
    context.lineCap = "round";
    context.lineJoin = "round";

    // 1. the shadow, softer and further away for a thread that lies higher over the cloth
    trace(context, points, 3 + 3 * lift, 4 + 5 * lift);
    context.strokeStyle = "rgba(18,8,6,0.16)";
    context.lineWidth = width * (1.5 + 0.4 * lift);
    context.stroke();
    trace(context, points, 2 + 2 * lift, 3 + 3 * lift);
    context.strokeStyle = "rgba(18,8,6,0.34)";
    context.lineWidth = width * 1.05;
    context.stroke();

    // 2. the body
    trace(context, points);
    context.strokeStyle = colour.dark;
    context.lineWidth = width;
    context.stroke();
    context.strokeStyle = colour.body;
    context.lineWidth = width * 0.78;
    context.stroke();

    // 3. the twist: slanted strands across the yarn, a light one beside a dark one
    const gap = Math.max(1, Math.round(width * 0.62 / STEP));
    const lightPath = new Path2D(), darkPath = new Path2D(), hairPath = new Path2D();
    for (let i = 1; i < points.length - 1; i += gap) {
      const [x, y] = points[i];
      const tx = points[i + 1][0] - points[i - 1][0], ty = points[i + 1][1] - points[i - 1][1];
      const size = Math.hypot(tx, ty) || 1;
      const ux = tx / size, uy = ty / size, half = width * 0.4, slant = width * 0.42;
      const from = [x + uy * half - ux * slant, y - ux * half - uy * slant];
      const to = [x - uy * half + ux * slant, y + ux * half + uy * slant];
      lightPath.moveTo(from[0], from[1]);
      lightPath.quadraticCurveTo(x - ux * width * 0.12, y - uy * width * 0.12, to[0], to[1]);
      const shift = width * 0.27;
      darkPath.moveTo(from[0] + ux * shift, from[1] + uy * shift);
      darkPath.lineTo(to[0] + ux * shift, to[1] + uy * shift);
      if (fuzz && noise(i) > 0.55) {
        const side = noise(i + 7) > 0.5 ? 1 : -1, reach = width * (0.6 + 0.5 * noise(i + 3));
        hairPath.moveTo(x + uy * half * side, y - ux * half * side);
        hairPath.quadraticCurveTo(x + uy * reach * side + ux * 5, y - ux * reach * side + uy * 5, x + uy * reach * side + ux * 13, y - ux * reach * side + uy * 13);
      }
    }
    context.strokeStyle = colour.dark;
    context.globalAlpha = 0.6;
    context.lineWidth = width * 0.13;
    context.stroke(darkPath);
    context.strokeStyle = colour.light;
    context.globalAlpha = 0.75;
    context.lineWidth = width * 0.17;
    context.stroke(lightPath);
    context.strokeStyle = colour.body;
    context.globalAlpha = 0.6;
    context.lineWidth = 1.1;
    context.stroke(hairPath);

    // 4. the light from the top left along the yarn
    context.globalAlpha = 0.28;
    trace(context, points, -width * 0.16, -width * 0.2);
    context.strokeStyle = "#ffffff";
    context.lineWidth = width * 0.2;
    context.stroke();
    context.restore();
  }

  // Several strokes sewn one after the other: `done` is the share of their whole length that is on the cloth. Gives the head's place and direction.
  function drawStrokes(context, strokes, done, style = {}) {
    const total = strokes.reduce((sum, points) => sum + points.length, 0);
    let left = total * clamp(done);
    let head = null;
    for (const points of strokes) {
      if (left < 2) {
        break;
      }
      const shown = points.slice(0, Math.max(2, Math.min(points.length, Math.ceil(left))));
      drawYarn(context, shown, style);
      const last = shown[shown.length - 1], before = shown[Math.max(0, shown.length - 6)];
      head = {x: last[0], y: last[1], angle: Math.atan2(last[1] - before[1], last[0] - before[0])};
      left -= points.length;
    }
    return head;
  }

  // The torn end of a yarn: its fibres spread.
  function drawFray(context, x, y, angle, {width = 13, colour = RED, open = 1} = {}) {
    context.save();
    context.lineCap = "round";
    for (let k = 0; k < 9; k += 1) {
      const turn = angle + (k - 4) * 0.17 * open + (noise(k + 40) - 0.5) * 0.15;
      const reach = width * (1.6 + 1.7 * noise(k + 60)) * (0.4 + 0.6 * open);
      const startX = x + Math.cos(angle + Math.PI / 2) * (k - 4) * width * 0.09, startY = y + Math.sin(angle + Math.PI / 2) * (k - 4) * width * 0.09;
      context.beginPath();
      context.moveTo(startX, startY);
      context.quadraticCurveTo(startX + Math.cos(angle) * reach * 0.6, startY + Math.sin(angle) * reach * 0.6, startX + Math.cos(turn) * reach, startY + Math.sin(turn) * reach);
      context.strokeStyle = [colour.dark, colour.body, colour.light][k % 3];
      context.lineWidth = width * 0.17;
      context.stroke();
    }
    context.restore();
  }

  // The type the stitched letters have. Georgia has no Arabic letters: they come from "Inter", which takes them from Amiri (`page_kit.css`).
  const LETTERS = 'Georgia, "Inter", serif';
  let setPenDirection = null;                // of `right_to_left.mjs`, once Arabic letters are asked for
  // Make ready to stitch these Arabic words: a word is measured in the type it is drawn in, and the mark at its end stands at its left.
  async function loadLetters(text) {
    ({setPenDirection} = await import("./right_to_left.mjs"));
    await document.fonts.load(`700 100px "Inter"`, text);
  }

  // One word in satin stitch: many threads lying side by side, on its own small canvas. Returns {canvas, pad, width, ascent}.
  function stitchWord(text, font, colour = NAVY, seed = 1) {
    const pad = 26;
    const measure = document.createElement("canvas").getContext("2d");
    measure.font = font;
    const box = measure.measureText(text);
    const width = Math.ceil(box.width), ascent = Math.ceil(box.actualBoundingBoxAscent), descent = Math.ceil(box.actualBoundingBoxDescent);
    const make = () => {
      const canvas = document.createElement("canvas");
      canvas.width = width + 2 * pad;
      canvas.height = ascent + descent + 2 * pad;
      const context = canvas.getContext("2d");
      context.font = font;
      setPenDirection?.(context, text);
      return [canvas, context];
    };

    // 1. the threads, cut to the letters' shape
    const [threads, pen] = make();
    pen.fillStyle = colour.body;
    pen.lineJoin = "round";
    pen.fillText(text, pad, pad + ascent);
    pen.lineWidth = 3;
    pen.strokeStyle = colour.body;
    pen.strokeText(text, pad, pad + ascent);
    // every thread ends at its own point, so the letters' edges are a little rough
    const [rough, roughPen] = make();
    for (let row = 0; row < threads.height; row += 3) {
      roughPen.drawImage(threads, 0, row, threads.width, 3, (noise(row * 5.3 + seed * 11) - 0.5) * 3.4, row, threads.width, 3);
    }
    pen.clearRect(0, 0, threads.width, threads.height);
    pen.drawImage(rough, 0, 0);
    pen.globalCompositeOperation = "source-atop";
    const slope = -0.24;
    for (let row = -threads.width; row < threads.height + threads.width; row += 4.2) {
      const tone = noise(row * 3.1 + seed * 17);
      const lay = (shift, wide, paint, alpha) => {
        pen.beginPath();
        pen.moveTo(0, row + shift);
        pen.lineTo(threads.width, row + shift + slope * threads.width);
        pen.lineWidth = wide;
        pen.strokeStyle = paint;
        pen.globalAlpha = alpha;
        pen.stroke();
      };
      lay(0, 1.3, colour.dark, 0.85);
      lay(2, 1.5, colour.light, 0.35 + 0.5 * tone);
    }
    pen.globalAlpha = 1;

    // 2. the raised look: a light edge at the top left, a dark one at the bottom right
    const edge = (dx, dy, tone, alpha) => {
      const [mask, maskPen] = make();
      maskPen.fillStyle = tone;
      maskPen.fillText(text, pad, pad + ascent);
      maskPen.globalCompositeOperation = "destination-out";
      maskPen.fillText(text, pad + dx, pad + ascent + dy);
      pen.globalAlpha = alpha;
      pen.drawImage(mask, 0, 0);
      pen.globalAlpha = 1;
    };
    edge(3, 3, "#ffffff", 0.13);
    edge(-4, -4, "#000000", 0.34);

    // 3. the shadow on the cloth
    const [canvas, context] = make();
    context.shadowColor = "rgba(30,15,8,0.55)";
    context.shadowBlur = 5;
    context.shadowOffsetX = 3;
    context.shadowOffsetY = 4;
    context.drawImage(threads, 0, 0);

    return {canvas, pad, width, ascent, descent};
  }

  // The weave of linen as a pattern: light and dark threads over and under each other, with a few thicker ones.
  function buildWeave(context, {strength = 1, size = 256} = {}) {
    const canvas = document.createElement("canvas");
    canvas.width = size;
    canvas.height = size;
    const pen = canvas.getContext("2d");
    pen.fillStyle = "#ffffff";
    pen.fillRect(0, 0, size, size);
    const pitch = 4;
    for (let row = 0; row < size; row += pitch) {
      for (let column = 0; column < size; column += pitch) {
        const isOver = ((row + column) / pitch) % 2 === 0;
        const slub = noise((isOver ? row : column) * 1.7 + (isOver ? 5 : 900));
        const depth = (0.05 + 0.13 * slub + 0.06 * noise(row * 31 + column)) * strength;
        pen.fillStyle = `rgba(60,44,28,${depth})`;
        if (isOver) {
          pen.fillRect(column, row + pitch - 1.4, pitch, 1.4);
        } else {
          pen.fillRect(column + pitch - 1.4, row, 1.4, pitch);
        }
        pen.fillStyle = `rgba(60,44,28,${depth * 0.45})`;
        pen.fillRect(column, row, pitch, pitch);
      }
    }
    return context.createPattern(canvas, "repeat");
  }

  // The letters of the one-line script: letter -> {d, advance}.
  async function loadScript() {
    const response = await fetch(FONT_URL);
    if (!response.ok) {
      throw new Error(`the thread's script font did not load (${response.status})`);
    }
    const page = new DOMParser().parseFromString(await response.text(), "image/svg+xml");

    return Object.fromEntries([...page.querySelectorAll("glyph")].filter((glyph) => [...(glyph.getAttribute("unicode") || "")].length === 1)
      .map((glyph) => [glyph.getAttribute("unicode"), {d: glyph.getAttribute("d") || "", advance: Number(glyph.getAttribute("horiz-adv-x")) || 378}]));
  }

  // A photo printed on linen that fills the frame, its faces whole: {canvas, faceBoxList}, the boxes in the frame's pixels. `aim` is the point
  // of the photo wanted in the middle; with `lowestChinY` the largest face is moved up until its chin stands there, as far as the photo reaches.
  async function printPhoto({kit, data, src, aim = null, lowestChinY = null, width, height}) {
    const image = new Image();
    image.src = src.startsWith("/") && location.protocol === "file:" ? `file://${src}` : src;
    await image.decode();
    const photoWidth = image.naturalWidth, photoHeight = image.naturalHeight;
    const scale = kit.findCoverScale(photoWidth, photoHeight, width, height, src);
    const faceList = (data.photo_faces || []).find((entry) => entry.src === src)?.faces || [];
    const shown = {x: width / (photoWidth * scale * (1 + CLOSER_SHARE)), y: height / (photoHeight * scale * (1 + CLOSER_SHARE))};
    const wanted = aim || (faceList[0] ? {x: faceList[0].x + faceList[0].w / 2, y: 0.45} : {x: 0.5, y: 0.5});
    const middle = PhotoCameraKit.aimAtFaces({faceList, aim: wanted, shown});
    const area = {photoWidth, photoHeight, areaWidth: width, areaHeight: height};
    const place = lowestChinY !== null && faceList[0]
      ? PhotoCameraKit.placeWithChinAbove({...area, face: faceList[0], lowestChinY,
                                           scale: PhotoCameraKit.findScaleForChin({...area, scale, mostScale: Math.max(scale, 2), face: faceList[0], lowestChinY})})
      : PhotoCameraKit.placePhoto({...area, scale, middleX: middle.x, middleY: middle.y});
    const canvas = Object.assign(document.createElement("canvas"), {width, height});
    const pen = canvas.getContext("2d");
    pen.imageSmoothingQuality = "high";
    pen.drawImage(image, place.left, place.top, place.width, place.height);
    pen.globalCompositeOperation = "multiply";
    pen.fillStyle = buildWeave(pen, {strength: PHOTO_WEAVE});
    pen.fillRect(0, 0, width, height);

    return {canvas, faceBoxList: kit.placeFaceBoxes(faceList, place).map(({box: [left, top, right, bottom]}) => ({left, top, right, bottom}))};
  }

  const isInBox = (x, y, box, room = 0) => x > box.left - room && x < box.right + room && y > box.top - room && y < box.bottom + room;
  const touchesFace = (points, faceBoxList, room = 0) => points.some(([x, y]) => faceBoxList.some((box) => isInBox(x, y, box, room)));

  // ---------- sewing by hand: the running stitch ----------
  // A seam is the way of the needle over all strokes, measured in pixels from the first one's start: the needle goes along it, its tip under the
  // cloth and up again, and the thread follows its eye. What lies over the cloth is a stitch, what lies between two stitches is under it.
  // {partList: [{start, end, points, step, stitchList: [[from, to]]}], length}; from one stroke to the next the needle goes under the cloth.
  const LINE_STITCH = {over: 42, under: 17};
  const SCRIPT_STITCH = {over: 30, under: 11};      // letters keep their shape with shorter stitches
  const LONGEST_HOP_PX = 90;                        // the way between two strokes counts at most this much
  const findStep = (points) => Math.hypot(points[1][0] - points[0][0], points[1][1] - points[0][1]) || STEP;

  function planSeam(strokeList, {over, under}) {
    const partList = [];
    for (const points of strokeList.filter((stroke) => stroke.length > 1)) {
      const step = findStep(points), length = (points.length - 1) * step;
      const before = partList[partList.length - 1];
      const hop = before ? Math.min(LONGEST_HOP_PX, Math.hypot(points[0][0] - before.points[before.points.length - 1][0], points[0][1] - before.points[before.points.length - 1][1])) : 0;
      const start = before ? before.end + hop : 0;
      // whole stitches from end to end: a little longer or shorter than wanted
      const count = Math.max(1, Math.round((length + under) / (over + under)));
      const pitch = (length + under) / count;
      partList.push({start, end: start + length, points, step, stitchList: Array.from({length: count}, (_, k) => [start + k * pitch, start + k * pitch + pitch - under])});
    }

    return {partList, length: partList[partList.length - 1].end};
  }

  // The points of a part from one place of the seam to another.
  function cutPart({start, points, step}, from, to) {
    const at = (place) => {
      const exact = clamp((place - start) / step, 0, points.length - 1), low = Math.min(points.length - 2, Math.floor(exact)), rest = exact - low;
      return [mix(points[low][0], points[low + 1][0], rest), mix(points[low][1], points[low + 1][1], rest)];
    };
    const first = Math.ceil((from - start) / step + 0.01), last = Math.floor((to - start) / step - 0.01);

    return [at(from), ...points.slice(Math.max(0, first), Math.max(0, last + 1)), at(to)];
  }
  // One stitch lying on the cloth, its two ends pulled down into their holes.
  function drawStitch(context, points, style) {
    const width = style.width || 13;
    context.save();
    context.fillStyle = "rgba(20,10,6,0.55)";
    [points[0], points[points.length - 1]].forEach(([x, y]) => {
      context.beginPath();
      context.ellipse(x, y, width * 0.5, width * 0.42, 0, 0, Math.PI * 2);
      context.fill();
    });
    context.restore();
    drawYarn(context, points, {...style, lift: 0.5});
  }

  // One pull of the needle: it comes up through the cloth at one hole, its tip first, goes over with the thread behind its eye, and dives into the
  // next hole. Then the hand pulls: the thread's loop gets shorter until it lies tight, as stitches, up to that hole.
  const NEEDLE_WIDTH_PX = 15;
  const NEEDLE_FACE_ROOM_PX = 60;                    // the found face ends at the cheek: ear and hair stand beside it
  const PULL_SECONDS = 0.5;                          // one pull takes about this long: fast sewing the eye can still follow
  const RISE_END = 0.34, DIVE_START = 0.64;          // of a pull: up through the cloth, over, down into it
  const NEEDLE_ANGLES = {up: -1.12, over: -0.72, down: 0.98, under: 0.78};   // which way the tip looks at the four moments, in radians
  const LOOP_PX = {back: 16, up: 84};                // how far the loose loop stands off the straight way between its two holes

  // Where the needle is at `u` (0 to 1) of its way from hole `a` to hole `b`: its eye, its direction and which part of it is over the cloth, from its eye on.
  // `over` is the side of the seam it stands on: 1 above it, -1 below it.
  function findNeedlePose([ax, ay], [bx, by], u, needlePx, over = 1) {
    const side = bx - ax < -20 ? -1 : 1;
    const look = (angle) => [side * Math.cos(angle), over * Math.sin(angle)];
    if (u < RISE_END) {
      const out = easeOut(u / RISE_END), [ux, uy] = look(mix(NEEDLE_ANGLES.up, NEEDLE_ANGLES.over, out)), hidden = needlePx * (1 - out);
      return {phase: "rise", side, eye: [ax - ux * hidden, ay - uy * hidden], ux, uy, from: hidden, to: needlePx};
    }
    if (u < DIVE_START) {
      const along = share(u, RISE_END, DIVE_START), [ux, uy] = look(mix(NEEDLE_ANGLES.over, NEEDLE_ANGLES.down, along)), [endX, endY] = look(NEEDLE_ANGLES.down);
      return {phase: "over", side, eye: [mix(ax, bx - endX * needlePx, along), mix(ay, by - endY * needlePx, along) - over * 26 * Math.sin(Math.PI * along)], ux, uy, from: 0, to: needlePx};
    }
    const down = Math.pow(share(u, DIVE_START, 1), 1.4), [ux, uy] = look(mix(NEEDLE_ANGLES.down, NEEDLE_ANGLES.under, down)), left = needlePx * (1 - down);

    return {phase: "dive", side, eye: [bx - ux * left, by - uy * left], ux, uy, from: 0, to: left};
  }

  // The loose thread from one place to another; `slack` goes from 1 (as the needle left it) to 0 (tight).
  function drawLoop(context, [ax, ay], [bx, by], slack, over, style) {
    const side = bx - ax < -20 ? -1 : 1;
    const middle = [(ax + bx) / 2 - side * LOOP_PX.back * slack, (ay + by) / 2 - over * LOOP_PX.up * 2 * slack * Math.min(1, 0.45 + Math.hypot(bx - ax, by - ay) / 260)];
    const points = resample(Array.from({length: 25}, (_, k) => {
      const t = k / 24, rest = 1 - t;
      return [0, 1].map((axis) => rest * rest * [ax, ay][axis] + 2 * rest * t * middle[axis] + t * t * [bx, by][axis]);
    }));
    if (points.length > 2) {
      drawYarn(context, points, {...style, lift: 0.5 + 1.6 * slack});
    }
  }

  // The cloth round a hole gives way while the needle goes through it.
  function drawHole(context, [x, y], depth) {
    context.save();
    context.translate(x, y);
    context.scale(1, 0.62);
    const dent = context.createRadialGradient(0, 0, 3, 0, 0, 40);
    dent.addColorStop(0, `rgba(25,12,6,${0.55 * depth})`);
    dent.addColorStop(0.4, `rgba(25,12,6,${0.2 * depth})`);
    dent.addColorStop(1, "rgba(25,12,6,0)");
    context.fillStyle = dent;
    context.fillRect(-40, -40, 80, 80);
    context.beginPath();
    context.ellipse(0, 0, 10, 9, 0, 0, Math.PI * 2);
    context.fillStyle = `rgba(20,10,6,${0.75 * depth})`;
    context.fill();
    context.restore();
  }

  // Which side of the seam a pull stands on: below it only when the needle or its thread would lie over a face above it. {over, count}: how often it still does.
  const FACE_LOOKS = [0.2, 0.34, 0.45, 0.55, 0.64, 0.8];
  function findFreeSide(a, b, needlePx, faceBoxList) {
    const countOn = (over) => FACE_LOOKS.filter((u) => {
      const {eye: [x, y], ux, uy, from, to} = findNeedlePose(a, b, u, needlePx, over);
      return touchesFace(resample([u > RISE_END ? a : [x + ux * from, y + uy * from], [x + ux * from, y + uy * from], [x + ux * to, y + uy * to]], 20), faceBoxList, NEEDLE_FACE_ROOM_PX);
    }).length;
    const above = countOn(1), below = above ? countOn(-1) : 0;

    return below < above ? {over: -1, count: below} : {over: 1, count: above};
  }

  function drawNeedle(context, a, b, u, needlePx, over, style) {
    const pose = findNeedlePose(a, b, u, needlePx, over);
    const {eye: [x, y], ux, uy, from, to, side} = pose, half = NEEDLE_WIDTH_PX / 2;

    // 1. its shadow falls on the cloth, the further away the higher that part of the needle stands
    const toCloth = (at) => {
      const px = x + ux * at, py = y + uy * at, high = Math.abs(mix(a[1], b[1], share(px, a[0], b[0] === a[0] ? a[0] + 1 : b[0])) - py);
      return [px + 0.3 * high + 4, py + (over > 0 ? 0.86 : 0.3) * high + 6];
    };
    context.save();
    context.filter = "blur(4px)";
    trace(context, [toCloth(from), toCloth(to)]);
    Object.assign(context, {strokeStyle: "rgba(15,8,5,0.34)", lineWidth: 11, lineCap: "round"});
    context.stroke();
    context.restore();

    // 2. the hole it goes through, and the thread that follows its eye
    if (pose.phase !== "over") {
      drawHole(context, pose.phase === "rise" ? a : b, 1);
    }
    if (pose.phase !== "rise") {
      drawLoop(context, a, [x + ux * 9, y + uy * 9], pose.phase === "dive" ? 1 : share(u, RISE_END, DIVE_START), over, style);
    }

    // 3. the steel, as much of it as is over the cloth
    context.save();
    context.translate(x, y);
    context.rotate(Math.atan2(uy, ux));
    context.scale(1, side);                            // so the light stays on its upper side
    context.beginPath();
    context.rect(from <= 0 ? -14 : from, -40, to - (from <= 0 ? -14 : from), 80);
    context.clip();
    const steel = context.createLinearGradient(0, -half, 0, half);
    [[0, "#59606a"], [0.24, "#ffffff"], [0.46, "#d5dae0"], [0.72, "#878e98"], [1, "#343941"]].forEach(([stop, tone]) => steel.addColorStop(stop, tone));
    context.beginPath();
    context.moveTo(-10, 0);
    context.quadraticCurveTo(-8, -half, 12, -half);
    context.lineTo(needlePx * 0.5, -half * 0.72);
    context.quadraticCurveTo(needlePx * 0.86, -half * 0.42, needlePx, 0);
    context.quadraticCurveTo(needlePx * 0.86, half * 0.42, needlePx * 0.5, half * 0.72);
    context.lineTo(12, half);
    context.quadraticCurveTo(-8, half, -10, 0);
    context.closePath();
    context.fillStyle = steel;
    context.fill();
    Object.assign(context, {lineWidth: 1, strokeStyle: "rgba(25,28,34,0.75)"});
    context.stroke();
    // the eye, with the thread through it
    context.beginPath();
    context.ellipse(9, 0, 12, 3.4, 0, 0, Math.PI * 2);
    context.fillStyle = "#2a1518";
    context.fill();
    context.beginPath();
    context.ellipse(9, 0, 6, 3, 0, 0, Math.PI * 2);
    context.fillStyle = (style.colour || RED).body;
    context.fill();
    context.restore();

    return pose.phase;
  }

  // The holes of a seam sewn between two moments: [{point, at, when, over, count}], the needle dives into hole k + 1 at the moment hole k's stitches begin to
  // be pulled; `over` and `count` are of the pull that starts at the hole.
  const PULL_PX = 180;                                 // without moments: this far from hole to hole
  function planHoles(seam, seconds, needlePx, faceBoxList) {
    const lead = Math.min(PULL_SECONDS, seconds * 0.4);
    const count = Math.max(1, Math.round((seconds - lead) / PULL_SECONDS));
    const startList = seam.partList.flatMap((part) => part.stitchList.map(([start]) => ({part, at: start})));
    const holeList = [];
    for (let k = 0; k < count; k += 1) {
      const wanted = seam.length * k / count;
      const nearest = startList.reduce((best, one) => (Math.abs(one.at - wanted) < Math.abs(best.at - wanted) ? one : best));
      if (!holeList.length || nearest.at > holeList[holeList.length - 1].at) {
        holeList.push(nearest);
      }
    }
    holeList.push({part: seam.partList[seam.partList.length - 1], at: seam.length});

    const pointList = holeList.map(({part, at}) => cutPart(part, at, at)[0]);
    return holeList.map(({at}, k) => ({at, point: pointList[k], when: lead + (seconds - lead) * k / (holeList.length - 1),
                                       ...(pointList[k + 1] ? findFreeSide(pointList[k], pointList[k + 1], needlePx, faceBoxList) : {over: 1, count: 0})}));
  }

  // How often the needle would lie over a face or right beside it while it sews one stroke: the way round with fewer is taken.
  function countNeedleOnFaces(points, faceBoxList) {
    const seam = planSeam([points], LINE_STITCH);

    return planHoles(seam, (seam.length / PULL_PX + 1) * PULL_SECONDS, NEEDLE_PX, faceBoxList).reduce((sum, hole) => sum + hole.count, 0);
  }

  // A needle that sews `strokes` between two moments, pull after pull. The same list gives the same stitches at every call. `isScript` is for letters.
  const seamByStrokes = new WeakMap();
  function drawSewing(context, time, strokes, from, to, {hasNeedle = true, isScript = false, faceBoxList = [], ...style} = {}) {
    if (time < from) {
      return;
    }
    const needlePx = isScript ? SCRIPT_NEEDLE_PX : NEEDLE_PX;
    if (!seamByStrokes.has(strokes)) {
      const seam = planSeam(strokes, isScript ? SCRIPT_STITCH : LINE_STITCH);
      seamByStrokes.set(strokes, {seam, holeList: planHoles(seam, to - from, needlePx, faceBoxList)});
    }
    const {seam, holeList} = seamByStrokes.get(strokes);
    const now = time - from;
    const number = holeList.findLastIndex((hole) => now >= hole.when);      // the stitches from this hole to the next are being pulled tight
    const here = holeList[Math.max(0, number)], next = holeList[number + 1];
    const tight = number >= 0 && next ? easeInOut(share(now, here.when, next.when)) : 0;
    const front = number < 0 ? 0 : next ? mix(here.at, next.at, tight) : seam.length + 1;

    for (const part of seam.partList) {
      part.stitchList.filter(([start]) => start < front - 3).forEach(([start, end]) => drawStitch(context, cutPart(part, start, Math.min(end, front)), style));
    }
    if (number >= 0 && next && hasNeedle) {
      const part = seam.partList.findLast((one) => one.start <= front);
      const place = Math.min(front, part.end);
      drawLoop(context, cutPart(part, place, place)[0], next.point, 1 - tight, here.over, style);
    }
    const target = holeList[number + 2];
    if (hasNeedle && next && target) {
      drawNeedle(context, next.point, target.point, share(now, number < 0 ? 0 : here.when, next.when), needlePx, next.over, style);
    }
  }

  // A cord that is laid over the cloth, not sewn into it: `done` of its length between two moments.
  function drawCord(context, time, strokes, from, to, style = {}) {
    if (time >= from) {
      drawStrokes(context, strokes, share(time, from, to), style);
    }
  }

  // Words in satin stitch: the needle goes ahead of the letters, pull after pull, and each pull lays the letters' threads up to its hole.
  // `wordList` holds {x, y, width, ascent, colour, row, from, to} in the order they are sewn. A pull: {row, start, end, leaveAt, from, to, colour}: the needle
  // flies from `start` to `end` between `leaveAt` and `from`, and the letters between them are pulled tight between `from` and `to`.
  // Arabic words are sewn from the right: `mirrorWidth` is the frame's width then, the whole way is planned as in a mirror, and the needle is
  // drawn in that mirror. 0 for words sewn from the left.
  const ROW_THREAD_PX = 9;                             // the letters are sewn with a finer thread than the lines
  function planRows(wordList, seenFaceBoxList, mirrorWidth = 0) {
    const faceBoxList = mirrorWidth ? seenFaceBoxList.map((box) => ({...box, left: mirrorWidth - box.right, right: mirrorWidth - box.left})) : seenFaceBoxList;
    const rowList = [];
    for (const word of wordList) {
      if (!rowList.length || rowList[rowList.length - 1].row !== word.row) {
        rowList.push({row: word.row, y: word.y - word.ascent * 0.42, momentList: []});
      }
      const x = mirrorWidth ? mirrorWidth - word.x - word.width : word.x;
      rowList[rowList.length - 1].momentList.push({at: word.from, x, colour: word.colour}, {at: word.to, x: x + word.width, colour: word.colour});
    }
    const pullList = [];
    for (const row of rowList) {
      const first = row.momentList[0].at, last = row.momentList[row.momentList.length - 1].at;
      const count = Math.max(1, Math.round((last - first) / PULL_SECONDS));
      for (let k = 0; k < count; k += 1) {
        const from = mix(first, last, k / count), to = mix(first, last, (k + 1) / count);
        const before = pullList[pullList.length - 1];
        const colour = row.momentList.find((moment) => moment.at >= (from + to) / 2).colour;
        const start = [findRowFront(row, from), row.y], end = [findRowFront(row, to), row.y];
        pullList.push({row, colour, from, to, start, end, over: findFreeSide(start, end, NEEDLE_PX, faceBoxList).over,
                       leaveAt: Math.max(from - PULL_SECONDS, before ? before.from : -Infinity)});
      }
    }

    return {rowList, pullList, mirrorWidth};
  }

  // How much of a word at `x` in the row `row` is sewn at `time`, from 0 to 1.
  function findSewnShare({rowList, mirrorWidth}, row, time, {x, width}) {
    const start = mirrorWidth ? mirrorWidth - x - width : x;

    return share(findRowFront(rowList[row], time), start, start + width);
  }

  // How far along the letters of a row are sewn at `time`: the words come as they are spoken, and the hand never stops between them.
  function findRowFront({momentList}, time) {
    const next = momentList.findIndex((moment) => moment.at > time);
    if (next <= 0) {
      return next === 0 ? -Infinity : momentList[momentList.length - 1].x;
    }
    const before = momentList[next - 1], after = momentList[next];

    return mix(before.x, after.x, share(time, before.at, after.at));
  }

  // The needle and its thread at `time`; gives what the needle does: "rise", "over", "dive", or null while it is under the cloth.
  function drawRowNeedle(context, time, {pullList, mirrorWidth}) {
    context.save();
    if (mirrorWidth) {
      context.transform(-1, 0, 0, 1, mirrorWidth, 0);
    }
    const pull = pullList.find((one) => time >= one.from && time < one.to);
    if (pull) {
      const front = [Math.min(pull.end[0], findRowFront(pull.row, time)), pull.end[1]];
      drawLoop(context, front, pull.end, 1 - easeInOut(share(time, pull.from, pull.to)), pull.over, {width: ROW_THREAD_PX, colour: pull.colour});
    }
    const flight = pullList.find((one) => time >= one.leaveAt && time < one.from);
    const needle = flight ? drawNeedle(context, flight.start, flight.end, share(time, flight.leaveAt, flight.from), NEEDLE_PX, flight.over, {width: ROW_THREAD_PX, colour: flight.colour}) : null;
    context.restore();

    return needle;
  }

  // A tight thread from (x0, y) to (x1, y), pulled across from the second `from`, that trembles, tears at `x` in the second `tear` and springs
  // back to both sides; `fall` is how far its two ends hang down after it.
  function drawTearing(context, time, {x0, x1, y, x, from, tear, width = 13, colour = RED, tremble = 5, fall = 250}) {
    if (time < from) {
      return;
    }
    if (time < tear) {
      const reach = easeInOut(share(time, from, Math.min(tear, from + TIGHTEN_SECONDS)));
      const shake = tremble * share(time, from + TIGHTEN_SECONDS, tear) * Math.sin(time * 74);
      const points = Array.from({length: 60}, (_, k) => {
        const along = k / 59 * reach;
        return [mix(x0, x1, along), y + shake * Math.sin(Math.PI * along) + (1 - reach) * Math.min(40, fall) * Math.sin(along * 9)];
      });
      drawYarn(context, resample(points), {width, colour});
      const open = share(time, tear - FRAY_SECONDS, tear);
      if (open > 0 && reach >= 1) {
        drawFray(context, x - 4, y, -Math.PI / 2, {width: width * 0.8, colour, open});
        drawFray(context, x + 6, y, Math.PI / 2, {width: width * 0.7, colour, open});
      }
      return;
    }
    const age = time - tear;
    const spring = 1 - Math.exp(-4.2 * age) * Math.cos(9 * age);
    [[x0, x - x0, 1], [x1, x - x1, -1]].forEach(([anchor, length, side]) => {
      const curl = 34 * Math.min(1, fall / 120) * spring;
      const points = Array.from({length: 40}, (_, k) => {
        const along = k / 39;
        const swing = Math.sin(age * 2.4 + side) * 0.064 * fall * Math.exp(-0.7 * age) * along;
        const bend = curl * along * along;
        return [anchor + length * along * (1 - 0.36 * spring * along) + swing - side * bend * Math.sin(along * 7),
                y + fall * spring * along * along * (0.72 - 0.28 * side) + bend * Math.cos(along * 9) - bend];
      });
      const sampled = resample(points);
      drawYarn(context, sampled, {width, colour, lift: 1.6});
      const last = sampled[sampled.length - 1], before = sampled[Math.max(0, sampled.length - 6)];
      drawFray(context, last[0], last[1], Math.atan2(last[1] - before[1], last[0] - before[0]), {width, colour});
    });
  }

  // A stitched word at its baseline (x, y), the first `shown` share of its width: from its left end, or from its right end for Arabic.
  const LAST_THREAD_PX = 5;                            // the height of one laid thread at the end of what is sewn
  function drawStitched(context, item, x, y, shown = 1, isFromRight = false) {
    if (shown <= 0) {
      return;
    }
    const top = y - item.ascent - item.pad, bottom = top + item.canvas.height, side = isFromRight ? -1 : 1;
    const left = isFromRight ? x + item.width + item.pad : x - item.pad;    // the end the sewing starts at
    context.save();
    if (shown < 1) {
      // the last threads laid are of different length, so the letter grows thread by thread and never behind a straight edge
      const edge = left + side * (item.pad + item.width * shown);
      context.beginPath();
      context.moveTo(left, top);
      for (let row = top, k = 0; row < bottom; row += LAST_THREAD_PX, k += 1) {
        const end = edge + (noise(k * 3.7 + Math.floor(edge / 14)) - 0.5) * 26;
        context.lineTo(end, row);
        context.lineTo(end, row + LAST_THREAD_PX);
      }
      context.lineTo(left, bottom);
      context.closePath();
      context.clip();
    }
    context.drawImage(item.canvas, x - item.pad, y - item.ascent - item.pad);
    context.restore();
  }

  // The letters of a drawn text for the page's checks: the same words at the same place, unseen, since the thread draws them.
  function makeUnseenText({parent, text, font, left, baseline, ascentPx}) {
    const element = Object.assign(document.createElement("div"), {textContent: text, dir: "auto"});
    Object.assign(element.style, {position: "absolute", whiteSpace: "nowrap", color: "transparent", font, lineHeight: "1", left: `${left}px`, top: `${baseline - ascentPx}px`});
    parent.appendChild(element);

    return element;
  }

  // Set the camera of a frame of `width` x `height` on `context`, `closer` nearer to what stands there; gives the same move for a page's element.
  function setCamera(context, width, height, closer, x = 0, y = 0) {
    const zoom = 1 + closer, middleX = width / 2, middleY = height * CAMERA_MIDDLE_Y;
    context.setTransform(zoom, 0, 0, zoom, middleX - zoom * (middleX + x), middleY - zoom * (middleY + y));

    return `matrix(${zoom}, 0, 0, ${zoom}, ${middleX - zoom * (middleX + x)}, ${middleY - zoom * (middleY + y)})`;
  }

  return {RED, NAVY, CREAM, STEP, CLOSER_SHARE, PULL_SECONDS, clamp, mix, easeInOut, easeOut, share, noise, resample, curve, circle, writeText, drawYarn, drawStrokes, drawFray,
          LETTERS, loadLetters, stitchWord, buildWeave, loadScript, printPhoto, isInBox, touchesFace, findNeedlePose, findFreeSide, countNeedleOnFaces, drawSewing, drawCord, planRows, findRowFront, findSewnShare, drawRowNeedle, drawTearing, drawStitched, makeUnseenText, setCamera};
})();
