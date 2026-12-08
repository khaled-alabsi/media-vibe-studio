// A brush that draws on a canvas over a photo, for the templates that hold one photo while the voice keeps talking
// (`brush_photo`): a circle round a box, an underline under it, a hand-written word beside it, and broad strokes that
// paint the photo in. Every mark is drawn from its stroke path, progressively, as a flat brush with many bristles:
// each bristle is its own thin line, the brush is held at a fixed angle so a stroke is thick one way and thin the other,
// and the paint runs dry toward the end of a stroke, so some bristles lift and leave streaks. Needs page_kit.js loaded first
// (for the seeded random source), and the page must load the font "Caveat Brush" for the notes.
//
// A stroke is built once: `build...Stroke` gives {pointList, width, ...}, and `drawStroke(context, stroke, progress)` draws
// the part of it up to `progress` (0 to 1) in the context's colour. The same seed gives the same stroke on every render.
(function () {
  const PATH_STEP_PX = 3;                  // a stroke's path is cut into steps this long, each bristle line runs over them
  const BRISTLE_SPACING_PX = 1.7;          // the distance between two bristles across the brush
  const BRISTLE_MIN_PX = 2.4;              // a bristle's own thickness
  const BRISTLE_MAX_PX = 4.4;
  const NOISE_KNOT_WIDTHS = 0.9;           // a bristle's paint load changes smoothly over this many brush widths of path: streaks as long as the brush is wide
  const FULL_PAINT = 0.55;                 // a bristle with more paint than this draws at full colour
  const FAINT_PAINT = 0.3;                 // between this and FULL_PAINT it draws faint, below it it is lifted off the photo
  const FAINT_ALPHA = 0.5;
  const NIB_ANGLE = 0.95;                  // the brush's own angle (radians from horizontal): a horizontal stroke is 0.8 as thick as the brush is wide
  const START_FULL_SHARE = 0.06;           // the first share of a stroke always has full paint
  const TAPER_IN_SHARE = 0.1;
  const TAPER_OUT_SHARE = 0.18;
  const TAPER_END_SIZE = 0.62;             // the width a stroke has at its very end, as a share of its width
  const TAPER_START_SIZE = 0.4;
  const RUN_OUT_POWER = 1.5;
  const EDGE_DRYNESS = 0.3;                // the outer bristles hold less paint, so the edge of a stroke is ragged
  const LOAD_LOW = 0.6;                    // a bristle's paint load, before the stroke's own run-out: LOAD_LOW up to LOAD_LOW + LOAD_SPREAD
  const LOAD_SPREAD = 0.7;
  const NOISE_SWING = 0.8;                 // how far the load swings along a bristle's path, from -0.4 to 0.4
  const START_RAGGED = 0.5;                // a bristle starts up to this many brush widths after the stroke's start, so the start is uneven
  const END_RAGGED = 1.1;                  // and the brush's front and last end are uneven by this many widths
  const NOTE_FONT = '"Caveat Brush", "Marker Felt", cursive';
  const NOTE_TILT = -0.045;                // a hand-written word climbs a little
  const NOTE_WIPE_SOFT_PX = 26;            // the leading edge of a word being written is this soft
  const NOTE_CHAR_WOBBLE_PX = 2.6;
  const CIRCLE_CORNER_REACH = 1.36;        // a circle's radius over the box's half size: nearly the 1.41 that passes the box's corners, so a wide box's ends stay inside
  const PERSON_RING_REACH = 1.15;          // a ring round a head: its radius over the head box's half size (the head is an ellipse inside its box)
  const PERSON_GROW_SIDE = 0.15;           // a face's box grows this share of its width to each side for the ears and hair,
  const PERSON_GROW_UP = 0.12;             // this share of its height upward for the hair,
  const PERSON_GROW_DOWN = 0.35;           // and this share downward for the chin and neck
  const PAINT_STROKE_OVERLAP = 0.7;      // the share of a painted stroke's time before the next stroke starts
  const PAINT_BAND_OVERLAP = 1.5;          // one painted stroke is this many times as tall as the band it is given
  const PAINT_NIB_ANGLE = 1.3;
  const PAINT_STEP_PX = 6;
  const PAINT_LOAD_BOOST = 0.4;            // a painting brush is loaded: its middle has no holes, only its edges and its last end are dry
  const PAINT_BRISTLE_SPACING_PX = 4.5;
  const PAINT_BRISTLE_MIN_PX = 7;
  const PAINT_BRISTLE_MAX_PX = 11;

  const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
  const smoothstep = (low, high, value) => {
    const share = clamp((value - low) / (high - low), 0, 1);

    return share * share * (3 - 2 * share);
  };

  // How far along its path the hand is `share` of the way through a mark's time: it leaves slowly, speeds up and settles.
  const easeHand = (share) => {
    const clamped = clamp(share, 0, 1);

    return 0.3 * clamped + 0.7 * smoothstep(0, 1, clamped);
  };

  // Give me how fast the hand moves along a stroke, `count` values from its start to its end, the fastest 1: the slope of `easeHand`.
  // The sound of a stroke follows it (the program lays the brush's sound under the scene from this profile).
  const calculateSpeedProfile = (count) => {
    const half = 0.5 / count;
    const slopeList = Array.from({length: count}, (_, index) => {
      const middle = (index + 0.5) / count;

      return (easeHand(middle + half) - easeHand(middle - half)) / (2 * half);
    });
    const fastest = Math.max(...slopeList);

    return slopeList.map((slope) => Number((slope / fastest).toFixed(3)));
  };

  // Give me a smooth random value of the position along a stroke, between 0 and 1: knots every NOISE_KNOT_PX, joined by a cosine.
  const makeSmoothNoise = (random, length, knotPx) => {
    const knotList = Array.from({length: Math.ceil(length / knotPx) + 3}, () => random());

    return (position) => {
      const knot = position / knotPx;
      const index = Math.floor(knot);
      const share = (1 - Math.cos(Math.PI * (knot - index))) / 2;

      return knotList[index] * (1 - share) + knotList[index + 1] * share;
    };
  };

  // Give me the path cut into steps of `stepPx`: [{x, y, along}] where `along` is the pixels from the path's start.
  const resamplePath = (pointList, stepPx) => {
    const dense = [{x: pointList[0].x, y: pointList[0].y, along: 0}];
    for (let index = 1; index < pointList.length; index += 1) {
      const from = pointList[index - 1];
      const to = pointList[index];
      const length = Math.hypot(to.x - from.x, to.y - from.y);
      const stepCount = Math.max(1, Math.ceil(length / stepPx));
      for (let step = 1; step <= stepCount; step += 1) {
        const last = dense[dense.length - 1];
        const x = from.x + (to.x - from.x) * step / stepCount;
        const y = from.y + (to.y - from.y) * step / stepCount;
        dense.push({x, y, along: last.along + Math.hypot(x - last.x, y - last.y)});
      }
    }

    return dense;
  };

  // Give me a path through `anchorList` rounded off (a Catmull-Rom curve), as many points as `perSegment` for each pair of anchors.
  const smoothPath = (anchorList, perSegment) => {
    const result = [];
    for (let index = 0; index < anchorList.length - 1; index += 1) {
      const before = anchorList[Math.max(0, index - 1)];
      const from = anchorList[index];
      const to = anchorList[index + 1];
      const after = anchorList[Math.min(anchorList.length - 1, index + 2)];
      for (let step = 0; step < perSegment; step += 1) {
        const share = step / perSegment;
        const squared = share * share;
        const cubed = squared * share;
        const blend = (first, second, third, fourth) => 0.5 * ((2 * second) + (-first + third) * share
          + (2 * first - 5 * second + 4 * third - fourth) * squared + (-first + 3 * second - 3 * third + fourth) * cubed);
        result.push({x: blend(before.x, from.x, to.x, after.x), y: blend(before.y, from.y, to.y, after.y)});
      }
    }
    result.push({x: anchorList[anchorList.length - 1].x, y: anchorList[anchorList.length - 1].y});

    return result;
  };

  // Give me a stroke: the path, the brush's width and the bristles. `options`: {width, seed, dryness (0 to 1: how much the
  // paint has run out by the stroke's end), nibAngle, stepPx, spacingPx, bristleMinPx, bristleMaxPx}.
  const buildStroke = (pointList, options) => {
    const random = D2V.makeRandom(options.seed);
    const stepPx = options.stepPx || PATH_STEP_PX;
    const path = resamplePath(pointList, stepPx);
    const length = path[path.length - 1].along;
    const spacing = options.spacingPx || BRISTLE_SPACING_PX;
    const bristleMin = options.bristleMinPx || BRISTLE_MIN_PX;
    const bristleMax = options.bristleMaxPx || BRISTLE_MAX_PX;
    const bristleCount = Math.max(3, Math.round(options.width / spacing));
    const bristleList = [];
    for (let order = 0; order < bristleCount; order += 1) {
      const across = (order + 0.5) / bristleCount - 0.5 + (random() - 0.5) * 0.25 / bristleCount * 2;   // -0.5 to 0.5, a little off its place
      const edge = Math.pow(Math.abs(across) * 2, 2);
      bristleList.push({across, thickness: bristleMin + random() * (bristleMax - bristleMin), load: LOAD_LOW + (options.loadBoost || 0) + random() * LOAD_SPREAD - EDGE_DRYNESS * edge,
                        noise: makeSmoothNoise(random, length, options.width * NOISE_KNOT_WIDTHS), startLag: random() * options.width * START_RAGGED, endLag: random() * options.width * END_RAGGED});
    }

    return {path, length, width: options.width, dryness: options.dryness ?? 0.5, nibAngle: options.nibAngle ?? NIB_ANGLE, bristleList};
  };

  // How much of the brush's width is in contact at `along` the stroke (0 to 1 of its length): it presses in, holds, and lifts.
  const calculatePressure = (share) => (TAPER_START_SIZE + (1 - TAPER_START_SIZE) * smoothstep(0, TAPER_IN_SHARE, share))
                                       * (1 - (1 - TAPER_END_SIZE) * smoothstep(1 - TAPER_OUT_SHARE, 1, share));

  // Draw the stroke up to `progress` (0 to 1 of its length) in the context's stroke colour, bristle by bristle.
  const drawStroke = (context, stroke, progress) => {
    const raggedLength = stroke.width * END_RAGGED;
    const reach = (stroke.length + raggedLength) * clamp(progress, 0, 1);
    const nibX = Math.cos(stroke.nibAngle);
    const nibY = Math.sin(stroke.nibAngle);
    const originalAlpha = context.globalAlpha;
    context.lineCap = "round";
    context.lineJoin = "round";
    for (const bristle of stroke.bristleList) {
      let runLevel = 0;                    // 0 nothing is being drawn, 1 faint, 2 full
      context.beginPath();
      const flush = () => {
        if (runLevel > 0) {
          context.globalAlpha = originalAlpha * (runLevel === 2 ? 1 : FAINT_ALPHA);
          context.lineWidth = bristle.thickness;
          context.stroke();
        }
        context.beginPath();
        runLevel = 0;
      };
      let previous = null;
      const bristleReach = reach - bristle.endLag;
      for (const point of stroke.path) {
        if (point.along > bristleReach) {
          break;
        }
        if (point.along < bristle.startLag) {
          continue;
        }
        const share = point.along / stroke.length;
        const spread = stroke.width * calculatePressure(share) * bristle.across;
        const x = point.x + nibX * spread;
        const y = point.y + nibY * spread;
        const runOut = stroke.dryness * Math.pow(share, RUN_OUT_POWER) * 1.15;
        const paint = share < START_FULL_SHARE ? 1 : bristle.load + NOISE_SWING * (bristle.noise(point.along) - 0.5) - runOut;
        const level = paint > FULL_PAINT ? 2 : paint > FAINT_PAINT ? 1 : 0;
        if (level !== runLevel) {
          flush();
          if (level > 0 && previous) {
            context.moveTo(previous.x, previous.y);
            runLevel = level;
            context.lineTo(x, y);
          } else if (level > 0) {
            context.moveTo(x, y);
            runLevel = level;
            context.lineTo(x + 0.01, y);
          }
        } else if (level > 0) {
          context.lineTo(x, y);
        }
        previous = {x, y};
      }
      flush();
    }
    context.globalAlpha = originalAlpha;
  };

  // The brush's width for a frame: 3.4% of its short side, 37 px in a 1080 px frame, thick enough to read on a phone.
  const calculateBrushWidth = (frameWidth, frameHeight) => Math.min(frameWidth, frameHeight) * 0.034;

  // Give me the box a stroke covers, brush included: {left, top, right, bottom}.
  const measureStroke = (stroke) => {
    const pad = stroke.width * 0.5;
    const xList = stroke.path.map((point) => point.x);
    const yList = stroke.path.map((point) => point.y);

    return {left: Math.min(...xList) - pad, top: Math.min(...yList) - pad, right: Math.max(...xList) + pad, bottom: Math.max(...yList) + pad};
  };

  // Give me `point` pulled inside `bounds` ({left, top, width, height}) by half a brush width, so a mark never leaves the photo.
  const keepInside = (point, bounds, brushWidth) => ({
    x: clamp(point.x, bounds.left + brushWidth * 0.5, bounds.left + bounds.width - brushWidth * 0.5),
    y: clamp(point.y, bounds.top + brushWidth * 0.5, bounds.top + bounds.height - brushWidth * 0.5)});

  // Give me the box of a whole head from a face's box ({left, top, width, height}): grown to each side for the ears and hair, up for the
  // hair and down for the chin and neck, so a ring drawn round it never crosses the face.
  const growPersonBox = (box) => ({left: box.left - box.width * PERSON_GROW_SIDE, top: box.top - box.height * PERSON_GROW_UP,
                                   width: box.width * (1 + 2 * PERSON_GROW_SIDE), height: box.height * (1 + PERSON_GROW_UP + PERSON_GROW_DOWN)});

  // Give me a stroke that circles `box` ({left, top, width, height}) once and a little more, ending outside where it began. The ring
  // is an ellipse that is `reach` times the box's half size wide: a box's corners need CIRCLE_CORNER_REACH, a head (an ellipse inside its
  // box) needs PERSON_RING_REACH. The ring is never moved or flattened to fit: the page picks a photo size at which it fits `bounds`,
  // and a point past `bounds` is only pulled in as the last resort.
  const buildCircleStroke = (box, brushWidth, seed, bounds, reach) => {
    const random = D2V.makeRandom(`circle:${seed}`);
    const radiusX = box.width / 2 * (reach || CIRCLE_CORNER_REACH) + brushWidth * 0.8 + 8;
    const radiusY = box.height / 2 * (reach || CIRCLE_CORNER_REACH) + brushWidth * 0.8 + 8;
    const middleX = box.left + box.width / 2;
    const middleY = box.top + box.height / 2;
    const startAngle = -2.35 + (random() - 0.5) * 0.5;
    const turns = 1.08 + random() * 0.06;
    const tilt = (random() - 0.5) * 0.3;
    const wobbleOne = random() * 6.28;
    const wobbleTwo = random() * 6.28;
    const pointCount = 150;
    const pointList = [];
    for (let step = 0; step <= pointCount; step += 1) {
      const share = step / pointCount;
      const angle = startAngle + share * turns * 2 * Math.PI;
      const grow = 0.955 + 0.1 * share + 0.035 * Math.sin(share * 2 * Math.PI * 1.7 + wobbleOne) + 0.02 * Math.sin(share * 2 * Math.PI * 3.1 + wobbleTwo);
      const localX = Math.cos(angle) * radiusX * grow;
      const localY = Math.sin(angle) * radiusY * grow;
      pointList.push(keepInside({x: middleX + localX * Math.cos(tilt) - localY * Math.sin(tilt), y: middleY + localX * Math.sin(tilt) + localY * Math.cos(tilt)},
                                bounds, brushWidth));
    }

    return buildStroke(pointList, {width: brushWidth, seed: `circle-brush:${seed}`, dryness: 0.55});
  };

  // Give me a stroke that underlines `box`, a little longer than the box, slightly sagging and climbing, the way a hand does it.
  const buildUnderlineStroke = (box, brushWidth, seed, bounds) => {
    const random = D2V.makeRandom(`underline:${seed}`);
    const startX = box.left - box.width * 0.05 - brushWidth * 0.4;
    const endX = box.left + box.width * 1.05 + brushWidth * 0.4;
    const baseY = box.top + box.height + brushWidth * 0.95 + 6;
    const climb = (random() - 0.35) * 0.03 * (endX - startX);
    const sag = brushWidth * (0.2 + random() * 0.35);
    const wobblePhase = random() * 6.28;
    const anchorList = [];
    for (let step = 0; step <= 8; step += 1) {
      const share = step / 8;
      anchorList.push(keepInside({x: startX + (endX - startX) * share,
                                  y: baseY - climb * share + sag * Math.sin(Math.PI * share) + brushWidth * 0.12 * Math.sin(share * 9 + wobblePhase)},
                                 bounds, brushWidth));
    }

    return buildStroke(smoothPath(anchorList, 8), {width: brushWidth, seed: `underline-brush:${seed}`, dryness: 0.6});
  };

  // Give me the strokes that paint `rect` ({left, top, width, height}) in: broad sweeps from side to side, top to bottom, each
  // starting before the last one ended. Each is {stroke, startShare, durationShare} of the whole painting's time.
  const buildPaintStrokes = (rect, strokeCount, seed) => {
    const random = D2V.makeRandom(`paint:${seed}`);
    const bandHeight = rect.height / strokeCount;
    const strokeShare = 1 / (1 + (strokeCount - 1) * PAINT_STROKE_OVERLAP);
    const list = [];
    for (let order = 0; order < strokeCount; order += 1) {
      const isLeftToRight = order % 2 === 0;
      const middleY = rect.top + (order + 0.5) * bandHeight;
      const slope = (random() - 0.5) * 0.08;
      const phase = random() * 6.28;
      const startX = rect.left - rect.width * 0.07;
      const endX = rect.left + rect.width * 1.07;
      const anchorList = [];
      for (let step = 0; step <= 10; step += 1) {
        const share = step / 10;
        const x = isLeftToRight ? startX + (endX - startX) * share : endX - (endX - startX) * share;
        anchorList.push({x, y: middleY + slope * (x - rect.left - rect.width / 2) + bandHeight * 0.1 * Math.sin(share * 5 + phase)});
      }
      const width = bandHeight * PAINT_BAND_OVERLAP / Math.sin(PAINT_NIB_ANGLE);
      list.push({stroke: buildStroke(smoothPath(anchorList, 10), {width, seed: `paint-brush:${seed}:${order}`, dryness: 0.5, nibAngle: PAINT_NIB_ANGLE, loadBoost: PAINT_LOAD_BOOST,
                                                                  stepPx: PAINT_STEP_PX, spacingPx: PAINT_BRISTLE_SPACING_PX,
                                                                  bristleMinPx: PAINT_BRISTLE_MIN_PX, bristleMaxPx: PAINT_BRISTLE_MAX_PX}),
                 startShare: order * strokeShare * PAINT_STROKE_OVERLAP, durationShare: strokeShare});
    }

    return list;
  };

  // Give me a hand-written word: its text, where it stands, and how wide it is. `bounds` is the part of the screen the word must
  // stay inside, `avoidList` the boxes it must not cover; it stands beside `box` on the first side with room, else it is pushed inside.
  const buildNote = (text, box, bounds, avoidList, fontPx, gapPx, scratch) => {
    scratch.font = `${fontPx}px ${NOTE_FONT}`;
    const width = scratch.measureText(text).width;
    const height = fontPx * 1.05;
    const middleY = box.top + box.height / 2 - height / 2;
    const middleX = box.left + box.width / 2 - width / 2;
    // beside the box first, on the right, the left, above and below, then slid along that side by steps of a word's height or half its width
    const candidateList = [];
    const slideList = [0, -1.2, 1.2, -2.4, 2.4];
    for (const slide of slideList) {
      candidateList.push({left: box.left + box.width + gapPx, top: middleY + slide * height}, {left: box.left - gapPx - width, top: middleY + slide * height});
    }
    for (const slide of slideList) {
      candidateList.push({left: middleX + slide * width * 0.5, top: box.top - gapPx - height}, {left: middleX + slide * width * 0.5, top: box.top + box.height + gapPx});
    }
    const margin = 12;
    const isInside = (spot) => spot.left >= bounds.left + margin && spot.left + width <= bounds.left + bounds.width - margin
                               && spot.top >= bounds.top + margin && spot.top + height <= bounds.top + bounds.height - margin;
    const isFree = (spot) => avoidList.every((other) => spot.left + width < other.left || spot.left > other.left + other.width
                                                         || spot.top + height < other.top || spot.top > other.top + other.height);
    const chosen = candidateList.find((spot) => isInside(spot) && isFree(spot)) || candidateList.find(isInside) || candidateList[0];
    const left = clamp(chosen.left, bounds.left + margin, Math.max(bounds.left + margin, bounds.left + bounds.width - margin - width));
    const top = clamp(chosen.top, bounds.top + margin, Math.max(bounds.top + margin, bounds.top + bounds.height - margin - height));

    return {text, fontPx, left, top, width, height, seed: text};
  };

  // Draw the word written up to `progress` (0 to 1) from its left end to its right, letter by letter with a small waver, in the
  // context's fill colour; `scratch` is a canvas the size of the frame, used to give the writing's front edge its softness. `matrix`
  // ([a, b, c, d, e, f], the note's place to the screen, the identity when left out) is where the camera has put the photo, and `context`
  // must have no transform of its own: the word arrives on it already placed.
  const drawNote = (context, scratchCanvas, note, progress, matrix) => {
    const place = matrix || [1, 0, 0, 1, 0, 0];
    const scratch = scratchCanvas.getContext("2d");
    scratch.save();
    scratch.setTransform(1, 0, 0, 1, 0, 0);
    scratch.clearRect(0, 0, scratchCanvas.width, scratchCanvas.height);
    scratch.setTransform(...place);
    scratch.fillStyle = context.fillStyle;
    scratch.font = `${note.fontPx}px ${NOTE_FONT}`;
    scratch.textBaseline = "alphabetic";
    scratch.translate(note.left, note.top + note.fontPx * 0.82);
    scratch.rotate(NOTE_TILT);
    const random = D2V.makeRandom(`note:${note.seed}`);
    let x = 0;
    for (const letter of note.text) {
      scratch.save();
      scratch.translate(x, (random() - 0.5) * 2 * NOTE_CHAR_WOBBLE_PX);
      scratch.rotate((random() - 0.5) * 0.08);
      scratch.fillText(letter, 0, 0);
      scratch.restore();
      x += scratch.measureText(letter).width;
    }
    // the front edge of the writing: everything left of it shows, with a soft fall-off, the dry streaks of a brush taken off the paper
    const front = note.left - NOTE_WIPE_SOFT_PX + (note.width + 2 * NOTE_WIPE_SOFT_PX) * clamp(progress, 0, 1);
    const gradient = scratch.createLinearGradient(front - NOTE_WIPE_SOFT_PX, 0, front, 0);
    gradient.addColorStop(0, "rgba(0, 0, 0, 1)");
    gradient.addColorStop(1, "rgba(0, 0, 0, 0)");
    scratch.setTransform(...place);
    scratch.globalCompositeOperation = "destination-in";
    scratch.fillStyle = gradient;
    scratch.fillRect(note.left - 4 * NOTE_WIPE_SOFT_PX, note.top - note.height, front - note.left + 4 * NOTE_WIPE_SOFT_PX, note.height * 3);
    // dry streaks: thin lines along the writing take paint off
    scratch.globalCompositeOperation = "destination-out";
    const streakRandom = D2V.makeRandom(`note-streaks:${note.seed}`);
    scratch.lineWidth = 1.4;
    for (let streak = 0; streak < 9; streak += 1) {
      const y = note.top + streakRandom() * note.height;
      const from = note.left + streakRandom() * note.width * 0.6;
      scratch.strokeStyle = `rgba(0, 0, 0, ${0.35 + streakRandom() * 0.4})`;
      scratch.beginPath();
      scratch.moveTo(from, y);
      scratch.lineTo(from + 20 + streakRandom() * note.width * 0.5, y + (streakRandom() - 0.5) * 4);
      scratch.stroke();
    }
    scratch.restore();
    context.drawImage(scratchCanvas, 0, 0);
  };

  window.BrushKit = {
    easeHand,
    calculateSpeedProfile,
    clamp,
    calculateBrushWidth,
    buildStroke,
    drawStroke,
    growPersonBox,
    measureStroke,
    buildCircleStroke,
    buildUnderlineStroke,
    buildPaintStrokes,
    buildNote,
    drawNote,
    PERSON_RING_REACH,
  };
})();
