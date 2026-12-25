// The pop-up book, for the tools of its look (`popup_roles`, `popup_photo`, `popup_life`, `popup_quote`, `popup_farewell`): a page falls
// towards the viewer and lies down as the ground of the next scene, and the paper scenery hinged on it stands up as it falls. The shapes,
// colours and speeds are those of the draft the owner accepted.
(function () {
  const LETTER_FACE = "Lilita One";
  const TURN_SECONDS = 0.72;               // a page falls in this long
  const STAND_SHARE = 0.72;                // the papers of a page start to act once this share of the fall is over
  const LEAF = {width: 1600, height: 1500};
  const TILT_DEGREES = 22;                 // the eye looks down on the book this much
  const EYE_PX = 3600;                     // and stands this far away
  const FOLD_UNDER_EYE_PX = 350;           // the fold between ground and wall lies this far under the eye's height
  const EYE = {x: 540, y: 900};
  const PUSH_IN_SHARE = 0.03;              // the eye comes this much closer while a page stands
  const FLIPPED_Z = 100;                   // the painting order: the wall lies at 0, this page's papers from 10 on, the page before them above here
  const LASTING_Z = 500;                   // a paper that stays while pages turn is painted over all of them
  const BAKED_WIDTH_PX = 900;              // a wider paper is painted once with its shadow (see `bakePaper`)
  const BAKED_SHARPNESS = 1.2;
  const PAPER_EDGE_PX = 10;                // the white edge round a figure cut out of paper ...
  const FIGURE_PAD_PX = 14;                // ... and the room it takes on the picture
  const CARD_EDGE_PX = 22;                 // the white edge of a photo card
  const CLEAR_ALPHA = 128;                 // a picture whose upper corner is more see-through than this is cut out; any other is a whole photo
  const MOST_ENLARGED = 2;                 // a cut-out is enlarged at most this many times, as `findCoverScale` holds a photo
  const RED = "#c8452f";
  const CREAM = "#fff3d6";
  const WHITE = "#fffaf0";

  const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
  const mix = (from, to, share) => from + (to - from) * share;
  const findShare = (time, start, seconds) => clamp((time - start) / seconds);
  const smoothstep = (share) => {
    const value = clamp(share);

    return value * value * (3 - 2 * value);
  };
  const drop = (share) => share * share * (1.6 - 0.6 * share);                       // a page falls: slow, then fast
  // from 0 past 1 and back to rest on it, from `at` on
  const spring = (time, at, stiffness = 11, damping = 4.2) => (time <= at ? 0 : 1 - Math.exp(-damping * (time - at)) * Math.cos(stiffness * (time - at)));
  const shake = (time, at, size) => (time <= at ? 0 : size * Math.exp(-3.4 * (time - at)) * Math.sin(15 * (time - at)));
  // a paper lies flat and unseen until `at`, then stands up; null hides it
  const standUp = (time, at) => (time <= at ? null : `rotateX(${-90 * (1 - spring(time, at, 9, 5))}deg)`);
  // and folds down again from `at` on, away from the viewer
  const foldDown = (time, at, seconds = 0.5) => {
    const share = smoothstep(findShare(time, at, seconds));

    return share >= 1 ? null : `rotateX(${90 * share}deg)`;
  };
  const turnRound = (height, degrees) => `translateY(${-height / 2}px) rotate(${degrees}deg) translateY(${height / 2}px)`;      // round a paper's middle, not its foot

  // ---- small paper shapes, as SVG
  const EDGE = `stroke="${WHITE}" stroke-width="7" stroke-linejoin="round"`;
  const NO_EDGE = `stroke="none"`;
  const shape = (path, fill, more = EDGE) => `<path d="${path}" fill="${fill}" ${more}/>`;
  const disc = (x, y, radius, fill, more = EDGE) => `<circle cx="${x}" cy="${y}" r="${radius}" fill="${fill}" ${more}/>`;
  const box = (x, y, width, height, fill, round = 0, more = EDGE) => `<rect x="${x}" y="${y}" width="${width}" height="${height}" rx="${round}" fill="${fill}" ${more}/>`;
  const oval = (x, y, radiusX, radiusY, fill) => `<ellipse cx="${x}" cy="${y}" rx="${radiusX}" ry="${radiusY}" fill="${fill}"/>`;
  const plain = (colour) => `<rect width="${LEAF.width}" height="${LEAF.height}" fill="${colour}"/>`;
  function star(x, y, radius, fill) {
    const pointList = Array.from({length: 10}, (_, number) => {
      const angle = number / 10 * Math.PI * 2 - Math.PI / 2;
      const reach = number % 2 ? radius * 0.45 : radius;

      return `${(x + Math.cos(angle) * reach).toFixed(1)} ${(y + Math.sin(angle) * reach).toFixed(1)}`;
    });

    return shape(`M${pointList.join("L")}Z`, fill, NO_EDGE);
  }
  const cloud = (x, y, scale, fill = "#ffffff") => `<g transform="translate(${x} ${y}) scale(${scale})">`
    + `${shape("M-150 40a56 56 0 0 1 10-110a84 84 0 0 1 150-34a70 70 0 0 1 120 44a52 52 0 0 1 10 100z", fill, `stroke="#d9e6ea" stroke-width="5"`)}</g>`;
  // `count` shapes at places that are the same at every drawing; `draw` gets three numbers from 0 to 1
  function scatter(count, seed, draw) {
    let state = seed;
    const next = () => {
      state = (state * 16807) % 2147483647;

      return state / 2147483647;
    };

    return Array.from({length: count}, () => draw(next(), next(), next())).join("");
  }
  const stars = (count, seed, lowest = 1450) => scatter(count, seed, (x, y, size) => star(x * LEAF.width, y * lowest, 6 + size * 15, "#fbe9a6"));
  const spots = (count, seed, fill) => scatter(count, seed, (x, y, size) => oval(x * LEAF.width, y * LEAF.height, 30 + size * 70, 12 + size * 26, fill));
  const bands = (colour, line, step) => plain(colour) + Array.from({length: Math.ceil(LEAF.height / step)}, (_, number) =>
    `<rect y="${number * step}" width="${LEAF.width}" height="${step / 2}" fill="${line}"/>`).join("");
  const boards = (colour, line, step = 140) => plain(colour) + Array.from({length: Math.ceil(LEAF.width / step)}, (_, number) =>
    `<rect x="${number * step}" width="${step / 2}" height="${LEAF.height}" fill="${line}"/>`).join("");
  function rays(middleX, middleY, count, colour, line) {
    const at = (angle) => `${middleX + Math.cos(angle) * 2400} ${middleY + Math.sin(angle) * 2400}`;

    return plain(colour) + Array.from({length: count}, (_, number) =>
      `<path d="M${middleX} ${middleY}L${at(number / count * Math.PI * 2)}L${at((number + 0.5) / count * Math.PI * 2)}Z" fill="${line}"/>`).join("");
  }
  function waves(width, height, top, fill, size) {
    const crestCount = Math.ceil(width / size);

    return shape(`M0 ${top}${`q${size / 2} ${-size * 0.62} ${size} 0`.repeat(crestCount)}V${height}H0Z`, fill);
  }
  // houses standing on the paper's foot: a list of [x, width, height, colour]
  const houses = (list, height, windowColour) => list.map(([x, width, tall, fill]) => {
    let drawing = box(x, height - tall, width, tall, fill);
    for (let y = height - tall + 46; y < height - 90; y += 112) {
      for (let windowX = x + 30; windowX + 44 < x + width - 14; windowX += 78) {
        drawing += box(windowX, y, 44, 62, windowColour, 4, NO_EDGE);
      }
    }

    return drawing;
  }).join("");
  const pine = (x, y, height, fill) => `<g transform="translate(${x} ${y})">${box(height * 0.25, height * 0.84, height * 0.06, height * 0.16, "#7a4b2a", 0, NO_EDGE)}`
    + `${shape(`M${height * 0.28} 0L${height * 0.56} ${height * 0.86}H0Z`, fill)}</g>`;
  const roadMarks = (y, fill) => [0, 1, 2, 3, 4].map((number) => box(90 + number * 330, y, 190, 34, fill, 0, NO_EDGE)).join("");
  const fence = () => [0, 1, 2, 3, 4, 5, 6, 7, 8].map((number) => box(60 + number * 170, 40, 34, 210, "#9a6238")).join("") + box(0, 90, 1500, 32, "#b57845") + box(0, 170, 1500, 32, "#b57845");

  // One paper of a page: `d` is its distance from the fold towards the viewer, `x` its middle from the frame's middle, `move(since, time)`
  // gives further transforms by the seconds since its page stands, or null while it is not there.
  const paper = (d, x, w, h, art, move) => ({d, x, w, h, art, move});

  // ---- the places a scene can play in: the wall behind, the ground, the papers behind the person and those in front
  const SCENERY = {
    space: () => ({wall: plain("#231a55") + stars(60, 23) + disc(1070, 560, 230, "#e8779a", NO_EDGE)
                         + `<ellipse cx="1070" cy="560" rx="380" ry="62" fill="none" stroke="#fbd1dd" stroke-width="26" transform="rotate(-16 1070 560)"/>`,
                   floor: plain("#5aa88c") + spots(16, 5, "#478f77"),
                   back: [paper(60, 0, 1500, 620, shape("M0 620V330l130-250l120 260l170-330l150 380l160-240l130 230l180-300l140 290l150-190l170 260V620Z", "#3a7f86"))],
                   front: [paper(400, 0, 1500, 330, shape("M0 330V210q130-190 300-50q120-130 280 10q180-150 340 10q170-140 300 0q150-110 280 20V330Z", "#2f6f63"))]}),
    west: () => ({wall: plain("#ffb36b") + disc(520, 560, 190, "#fff0b8", NO_EDGE) + `<rect y="900" width="1600" height="600" fill="#ff9a55"/>`,
                  floor: plain("#e6bd7c") + spots(26, 9, "#cfa05c"),
                  back: [paper(50, 0, 1600, 640, shape("M0 640V260H180V90H420V300H640V420H980V210H1130V40H1390V270H1600V640Z", "#c9583b")),
                         paper(140, -330, 300, 980, houses([[20, 260, 800, "#c78b4e"]], 980, "#5a3a28")),
                         paper(142, 340, 260, 980, houses([[10, 240, 900, "#a86a3c"]], 980, "#5a3a28"))],
                  front: [paper(440, 0, 1500, 250, fence())]}),
    city: () => ({wall: plain("#9adbd3") + scatter(9, 3, (x, y) => cloud(x * 1600, 120 + y * 620, 0.7, "#f3fffb")), floor: plain("#6f7a86") + roadMarks(640, "#f8f1d8"),
                  back: [paper(50, 0, 1500, 1120, houses([[40, 240, 900, "#e58f6d"], [300, 210, 1060, "#f2b95f"], [530, 240, 800, "#d9755c"], [790, 220, 990, "#f2b95f"], [1030, 240, 860, "#e58f6d"],
                                                          [1290, 190, 1030, "#d9755c"]], 1120, CREAM)),
                         paper(130, -345, 60, 1130, box(16, 60, 28, 1070, "#36424e")),
                         // the street lamp gives up and droops
                         paper(134, -345, 210, 170, box(34, 6, 144, 40, "#36424e", 10) + shape("M54 46H158L140 160H72Z", "#ffe48a"), (since) => `translateY(-1040px) ${turnRound(170, 128 * spring(since, 1.75, 9, 2.6))}`)],
                  front: [paper(420, 0, 1600, 220, box(0, 90, 1600, 130, "#b9c1c8") + Array.from({length: 10}, (_, number) => box(number * 170 + 20, 90, 6, 130, "#98a2ab", 0, NO_EDGE)).join(""))]}),
    night: () => ({wall: plain("#3a2f6b") + disc(1090, 520, 120, "#fbe9a6", NO_EDGE), floor: plain("#5b5570") + roadMarks(620, "#f6e3a1"),
                   back: [paper(60, 0, 1500, 1000, houses([[60, 230, 760, "#6d5aa8"], [310, 200, 920, "#54458c"], [530, 260, 690, "#7a66b8"], [810, 210, 860, "#5b4b96"], [1040, 260, 720, "#6d5aa8"],
                                                           [1320, 160, 900, "#54458c"]], 1000, "#ffd777"))],
                   front: [paper(610, 0, 1600, 190, box(0, 90, 1600, 100, "#8d88a5"))]}),
    sea: () => ({wall: bands("#8ed2e6", "#a5dcec", 120), floor: bands("#2b76a8", "#3a86b7", 150),
                 back: [paper(50, 0, 1400, 460, cloud(300, 130, 1.2) + cloud(1060, 210, 0.9), () => "translateY(-740px)"), paper(150, 0, 1600, 380, waves(1600, 380, 110, "#3f95c4", 160))],
                 front: [paper(370, 0, 1700, 300, waves(1700, 300, 100, "#2c7cb0", 200), (since) => `translateX(${Math.sin(since * 3) * 30}px)`),
                         paper(560, 0, 1700, 220, waves(1700, 220, 90, "#1f5f91", 170), (since) => `translateX(${-Math.sin(since * 3) * 36}px)`)]}),
    sky: () => ({wall: plain("#ffd777") + disc(800, 760, 330, "#ffbe4d", NO_EDGE), floor: bands("#8dc26f", "#7fb562", 170),
                 back: [paper(50, 0, 1500, 420, cloud(330, 220, 1.3) + cloud(1130, 130, 1.1), () => "translateY(-800px)"),
                        paper(170, 0, 1600, 520, shape("M0 520V260L240 60L430 250L660 20L930 270L1130 90L1390 280L1600 130V520Z", "#6aa6a0"))],
                 front: [paper(420, 0, 1600, 300, shape("M0 300V130q400-150 800-20t800-10V300Z", "#5d9e52")), paper(600, 0, 1600, 230, cloud(260, 170, 1) + cloud(860, 190, 1.2) + cloud(1360, 170, 1))]}),
    country: () => ({wall: plain("#a9dcef") + disc(470, 420, 120, "#fff0b8", NO_EDGE) + cloud(1050, 330, 0.9), floor: plain("#9ccc6e") + spots(24, 7, "#8abb5c"),
                     back: [paper(60, 0, 1600, 560, shape("M0 560V250q300-210 620-60q300-190 560-10q230-110 420 20V560Z", "#74b06b")),
                            paper(150, 0, 1500, 780, pine(190, 60, 720, "#2f7d5a") + pine(960, 20, 760, "#2a7252"))],
                     front: [paper(440, 0, 1500, 250, fence())]}),
    snow: () => ({wall: plain("#b9d8ec") + scatter(60, 17, (x, y, size) => disc(x * 1600, y * 1450, 5 + size * 9, "#ffffff", NO_EDGE)), floor: plain("#eef5fa") + spots(18, 13, "#d9e7f1"),
                  back: [paper(60, 0, 1600, 640, shape("M0 640V330L260 70L520 340L790 40L1080 330L1330 110L1600 340V640Z", "#8fb4cf")),
                         paper(150, 0, 1500, 780, pine(190, 60, 720, "#3f7f86") + pine(960, 20, 760, "#377279"))],
                  front: [paper(420, 0, 1600, 270, shape("M0 270V130q210-120 430-20q200-100 410 10q220-120 420 0q180-80 340 10V270Z", "#ffffff"))]}),
    stage: () => ({wall: boards("#a92c34", "#94232c", 110), floor: boards("#c98b52", "#b97b44", 120),
                   back: [paper(60, 0, 1500, 1050, oval(750, 560, 470, 480, "#ffe2a0")),
                          paper(150, -470, 330, 1250, shape("M0 0H330q-30 420-190 620q-50 330-60 630H0Z", "#d23f45")), paper(151, 470, 330, 1250, shape("M330 0H0q30 420 190 620q50 330 60 630H330Z", "#d23f45"))],
                   front: [paper(470, 0, 1500, 150, box(0, 80, 1500, 70, "#7d4a2a") + Array.from({length: 13}, (_, number) => disc(80 + number * 112, 66, 30, "#ffe48a")).join(""))]}),
    sunburst: () => ({wall: rays(800, 800, 18, "#ffcf5c", "#ffc043"), floor: boards("#e8604c", "#d9503e"), back: [], front: []}),
    seaside: () => ({wall: rays(800, 620, 14, "#7fcfc3", "#8fd8cc"), floor: boards("#f0885f", "#e87a51"), back: [], front: []}),
    evening: () => ({wall: plain("#2b3a78") + disc(1060, 470, 118, "#fdf1c0", NO_EDGE) + stars(48, 31, 900), floor: plain("#3f7a63"),
                     back: [paper(60, 0, 1600, 520, shape("M0 520V230q260-190 560-60q250-170 520-20q270-140 520 30V520Z", "#33588f")),
                            paper(150, 0, 1500, 780, pine(210, 60, 700, "#2f6b5a") + pine(930, 20, 740, "#2a6152"))],
                     front: [paper(400, 0, 1600, 400, shape("M0 400V120q400-140 800-40t800-10V400Z", "#4c8f70"))]}),
  };
  const findScenery = (name, number) => SCENERY[name || ["city", "country", "stage", "sea", "night", "west", "sky", "snow"][number % 8]]();      // a scene that names no place takes the next one

  // ---- pictures
  const toPictureUrl = (source) => (source.startsWith("/") && location.protocol === "file:" ? `file://${source}` : source);
  // Load a picture's file with its shape: {image, width, height, isCut}; a cut-out person or thing has a clear upper corner.
  async function loadPicture(source) {
    const image = new Image();
    image.src = toPictureUrl(source);
    await image.decode();
    const probe = Object.assign(document.createElement("canvas"), {width: 1, height: 1}).getContext("2d");
    const isCornerClear = (x) => {
      probe.clearRect(0, 0, 1, 1);
      probe.drawImage(image, x, 0, 1, 1, 0, 0, 1, 1);

      return probe.getImageData(0, 0, 1, 1).data[3] < CLEAR_ALPHA;
    };

    return {image, width: image.naturalWidth, height: image.naturalHeight, isCut: isCornerClear(0) || isCornerClear(image.naturalWidth - 1)};
  }
  const listFaces = (data, source) => (data.photo_faces || []).find((one) => one.src === source)?.faces || [];

  const makeCanvas = (width, height) => Object.assign(document.createElement("canvas"), {width: Math.round(width), height: Math.round(height)});
  // A cut-out person or thing as a paper figure with a white edge, `width` x `height` pixels; its foot is the paper's foot.
  function makeFigure(picture, width, height) {
    const canvas = makeCanvas(width, height);
    const mask = makeCanvas(width, height);
    const context = canvas.getContext("2d");
    const maskContext = mask.getContext("2d");
    const place = [FIGURE_PAD_PX, FIGURE_PAD_PX, width - FIGURE_PAD_PX * 2, height - FIGURE_PAD_PX];
    maskContext.drawImage(picture.image, ...place);
    maskContext.globalCompositeOperation = "source-in";
    maskContext.fillStyle = WHITE;
    maskContext.fillRect(0, 0, width, height);
    for (let number = 0; number < 28; number += 1) {
      const angle = number / 28 * Math.PI * 2;
      context.drawImage(mask, Math.cos(angle) * PAPER_EDGE_PX, Math.sin(angle) * PAPER_EDGE_PX);
    }
    context.imageSmoothingQuality = "high";
    context.drawImage(picture.image, ...place);

    return canvas;
  }
  // Where a photo stands in an area it covers, its faces whole and near the upper part: {left, top, width, height}.
  function coverArea({picture, faceList, width, height, name, zoom = 1}) {
    const scale = window.D2V.findCoverScale(picture.width, picture.height, width, height, name) * zoom;
    const shown = {x: Math.min(1, width / (picture.width * scale)), y: Math.min(1, height / (picture.height * scale))};
    const {to: middle} = PhotoCameraKit.holdFacesWhole({toolName: "the pop-up book", photoName: name, move: {from: {x: 0.5, y: 0.42}, to: {x: 0.5, y: 0.42}}, faceList, wideShown: shown, closeShown: shown});

    return PhotoCameraKit.placePhoto({photoWidth: picture.width, photoHeight: picture.height, scale, middleX: middle.x, middleY: middle.y, areaWidth: width, areaHeight: height});
  }
  // A whole photo as a card with a white edge.
  function makeCard({picture, faceList, width, height, name}) {
    const canvas = makeCanvas(width, height);
    const context = canvas.getContext("2d");
    const inner = {width: width - CARD_EDGE_PX * 2, height: height - CARD_EDGE_PX * 2};
    const place = coverArea({picture, faceList, name, ...inner});
    context.fillStyle = WHITE;
    context.fillRect(0, 0, width, height);
    context.save();
    context.fillStyle = "#8fcfc3";                             // seen only behind a cut-out person
    context.fillRect(CARD_EDGE_PX, CARD_EDGE_PX, inner.width, inner.height);
    context.beginPath();
    context.rect(CARD_EDGE_PX, CARD_EDGE_PX, inner.width, inner.height);
    context.clip();
    context.imageSmoothingQuality = "high";
    context.drawImage(picture.image, CARD_EDGE_PX + place.left, CARD_EDGE_PX + place.top, place.width, place.height);
    context.restore();
    const faceBoxList = faceList.map((face) => ({left: (CARD_EDGE_PX + place.left + face.x * place.width) / width, top: (CARD_EDGE_PX + place.top + face.y * place.height) / height,
                                                 right: (CARD_EDGE_PX + place.left + (face.x + face.w) * place.width) / width,
                                                 bottom: (CARD_EDGE_PX + place.top + (face.y + face.h) * place.height) / height}));

    return {canvas, faceBoxList};
  }
  // The person of a scene as one paper: a cut-out stands as a figure as large as `room` allows, a whole photo as a card. `faceBoxList` holds
  // the faces' places as shares of the paper.
  function makePerson({picture, faceList, name, room, card}) {
    if (!picture.isCut) {
      return {...makeCard({picture, faceList, name, ...card}), ...card};
    }
    const scale = Math.min(room.width / picture.width, room.height / picture.height);
    if (scale > MOST_ENLARGED) {
      throw new Error(`the pop-up book: ${name} is ${picture.width} x ${picture.height} pixels and would be enlarged ${scale.toFixed(2)} times, at most ${MOST_ENLARGED}: cut the person out of a larger photo`);
    }
    const [width, height] = [Math.round(picture.width * scale), Math.round(picture.height * scale)];
    const [innerWidth, innerHeight] = [width - FIGURE_PAD_PX * 2, height - FIGURE_PAD_PX];

    return {canvas: makeFigure(picture, width, height), width, height,
            faceBoxList: faceList.map((face) => ({left: (FIGURE_PAD_PX + face.x * innerWidth) / width, top: (FIGURE_PAD_PX + face.y * innerHeight) / height,
                                                  right: (FIGURE_PAD_PX + (face.x + face.w) * innerWidth) / width, bottom: (FIGURE_PAD_PX + (face.y + face.h) * innerHeight) / height}))};
  }

  // ---- words cut out of paper; each gives {node, word, w, h}: `word` is the element that holds the text
  function makeSign(text, {width = 330, boardHeight = 170, height = 400, letterPx = 122} = {}) {
    const node = document.createElement("div");
    const post = Object.assign(document.createElement("div"), {className: "popup-post"});
    Object.assign(post.style, {left: `${width / 2 - 14}px`, top: `${boardHeight - 20}px`, width: "28px", height: `${height - boardHeight + 20}px`});
    const word = Object.assign(document.createElement("div"), {className: "popup-board", textContent: text});
    Object.assign(word.style, {width: `${width}px`, height: `${boardHeight}px`, fontSize: `${letterPx}px`});
    node.append(post, word);

    return {node, word, w: width, h: height};
  }
  // A ribbon as wide as its words ask for; words wider than `mostWidth` are written smaller, down to the least a phone reads.
  function makeRibbon(text, {letterPx = 92, leastPx = 44, mostWidth = 690, height = 150} = {}) {
    const measure = document.createElement("canvas").getContext("2d");
    measure.font = `100px "${LETTER_FACE}"`;
    const wordsWidth = measure.measureText(text).width / 100;
    const sizePx = Math.min(letterPx, Math.floor(mostWidth / wordsWidth));
    if (sizePx < leastPx) {
      throw new Error(`the pop-up book: the words "${text}" are too long for one ribbon; shorten them`);
    }
    const node = document.createElement("div");
    const word = Object.assign(document.createElement("div"), {className: "popup-ribbon-word", textContent: text});
    word.style.fontSize = `${sizePx}px`;
    node.append(Object.assign(document.createElement("div"), {className: "popup-ribbon"}), word);

    return {node, word, w: Math.ceil(wordsWidth * sizePx) + 150, h: height};
  }

  // A wide paper is painted once with its shadow: the browser cuts a shadow filter off at the screen's width before it lays the paper in space.
  async function bakePaper({w, h, art}, sharpness, hasShadow) {
    const image = new Image();
    image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w * sharpness}" height="${h * sharpness}" viewBox="0 0 ${w} ${h}">${art}</svg>`)}`;
    await image.decode();
    const canvas = makeCanvas(w * sharpness, h * sharpness);
    Object.assign(canvas.style, {width: `${w}px`, height: `${h}px`});
    const context = canvas.getContext("2d");
    if (hasShadow) {
      Object.assign(context, {shadowColor: "rgba(40,20,30,.4)", shadowBlur: 16, shadowOffsetY: 12});
    }
    context.drawImage(image, 0, 0);

    return canvas;
  }

  // ---- the book
  // Put a page's papers into `parent`. `spreadList` is the pages in time order: {start, wall, floor, layerList}; the first page's `start` may
  // lie before 0, so that it is almost down in the first picture. `lastingList` holds papers that stay while pages turn, painted over them; their
  // `move` gets the scene's seconds. Gives back {seek(time), findSpread(time)}.
  async function makeBook({parent, spreadList, lastingList = [], end}) {
    const addPaper = (item, className) => {
      const node = Object.assign(document.createElement("div"), {className: `popup-paper ${className}`});
      Object.assign(node.style, {width: `${item.w}px`, height: `${item.h}px`, visibility: "hidden"});
      parent.append(node);

      return node;
    };
    const addLeaf = async (art) => {
      const node = addPaper({w: LEAF.width, h: LEAF.height}, "");
      const shade = Object.assign(document.createElement("div"), {className: "popup-shade"});
      node.append(await bakePaper({w: LEAF.width, h: LEAF.height, art}, 1, false), shade);

      return {node, shade};
    };
    const addLayer = async (item) => {
      const isDrawing = typeof item.art === "string";
      const isBaked = isDrawing && item.w > BAKED_WIDTH_PX;
      const node = addPaper(item, isBaked ? "" : "has-shadow");
      if (isBaked) {
        node.append(await bakePaper(item, BAKED_SHARPNESS, true));
      } else if (isDrawing) {
        node.innerHTML = `<svg width="${item.w}" height="${item.h}">${item.art}</svg>`;
      } else {
        node.append(item.art);
      }
      item.node = node;
    };
    for (const spread of spreadList) {
      [spread.wallLeaf, spread.floorLeaf] = [await addLeaf(spread.wall), await addLeaf(spread.floor)];
      for (const item of spread.layerList) {
        await addLayer(item);
      }
    }
    for (const item of lastingList) {
      await addLayer(item);
    }
    const nodeList = [...parent.querySelectorAll(":scope > .popup-paper")];
    drawLight(parent);

    // Every paper gets its own projection and is painted in a fixed order from the back to the front: when the browser sorts crossing papers by
    // depth itself, it drops pieces of them. `moves` starts at the fold; the paper's foot stands where they end.
    let zoom = 1;
    const lay = (node, order, moves, w, h) => {
      node.style.visibility = "visible";
      node.style.zIndex = order;
      node.style.transform = `translate(${EYE.x}px, ${EYE.y}px) scale(${zoom}) perspective(${EYE_PX}px) translate(0px, ${FOLD_UNDER_EYE_PX}px) rotateX(${-TILT_DEGREES}deg) ${moves} translate(${-w / 2}px, ${-h}px)`;
    };
    const layItem = (item, order, moves, since, time) => {
      const own = item.move ? item.move(since, time) : "";
      if (own !== null) {
        lay(item.node, order, `${moves} ${own}`, item.w, item.h);
      }
    };
    // whether a page that has fallen by `angle` still shows the side of the page before
    const isFrontSeen = (angle) => {
      const tilt = TILT_DEGREES * Math.PI / 180;
      const [y, z] = [-LEAF.height * Math.cos(angle), LEAF.height * Math.sin(angle)];
      const [up, near] = [y * Math.cos(tilt) + z * Math.sin(tilt), z * Math.cos(tilt) - y * Math.sin(tilt)];

      return (FOLD_UNDER_EYE_PX + up) * EYE_PX / (EYE_PX - near) < FOLD_UNDER_EYE_PX;
    };
    const findNumber = (time) => spreadList.reduce((found, spread, number) => (spread.start <= time ? number : found), 0);

    const seek = (time) => {
      const number = findNumber(time);
      const [now, before] = [spreadList[number], spreadList[number - 1]];
      const passed = time - now.start;
      const fallen = drop(findShare(passed, 0, TURN_SECONDS));
      const angle = fallen * Math.PI / 2;
      const degrees = fallen * 90;
      nodeList.forEach((node) => { node.style.visibility = "hidden"; });
      zoom = 1 + PUSH_IN_SHARE * findShare(time, now.start, Math.max(1, (spreadList[number + 1]?.start ?? end) - now.start));

      // the page that falls: its back is the ground of this page, and each paper stands on it, always upright beside the wall
      const isBeforeSeen = Boolean(before) && isFrontSeen(angle);
      lay(now.wallLeaf.node, 0, "", LEAF.width, LEAF.height);
      now.wallLeaf.shade.style.opacity = 0.42 * (1 - fallen);
      if (!isBeforeSeen) {
        lay(now.floorLeaf.node, 5, `rotateX(${-degrees}deg)`, LEAF.width, LEAF.height);
      }
      now.floorLeaf.shade.style.opacity = 0.34 * Math.sin(angle) * (1 - fallen) + 0.02;
      now.layerList.forEach((item, order) => {
        const wobble = shake(passed, TURN_SECONDS, 7) * (1 - item.d / 1400);
        layItem(item, 10 + order, `translate3d(${item.x}px, ${-item.d * Math.cos(angle)}px, ${item.d * Math.sin(angle)}px) rotateX(${wobble}deg)`, passed - TURN_SECONDS * STAND_SHARE, time);
      });

      // the page before folds down under it, its papers as they stood when the page began to fall
      if (before && fallen < 1) {
        lay(before.floorLeaf.node, 1, "rotateX(-90deg)", LEAF.width, LEAF.height);
        if (isBeforeSeen) {
          lay(before.wallLeaf.node, FLIPPED_Z, `rotateX(${-degrees}deg)`, LEAF.width, LEAF.height);
          before.wallLeaf.shade.style.opacity = 0.3 * fallen;
          before.layerList.forEach((item, order) => layItem(item, FLIPPED_Z + 1 + order, `translate3d(${item.x}px, 0px, ${item.d}px) rotateX(${-degrees}deg)`,
                                                            now.start - before.start - TURN_SECONDS * STAND_SHARE, now.start));
        }
      }
      lastingList.forEach((item, order) => layItem(item, LASTING_Z + order, `translate3d(${item.x}px, 0px, ${item.d}px)`, time, time));
    };

    return {seek, findSpread: (time) => spreadList[findNumber(time)]};
  }

  // One lamp from the upper left and the grain of the paper, over the whole frame; both stand still, so they are drawn once.
  function drawLight(parent) {
    const canvas = Object.assign(makeCanvas(parent.clientWidth, parent.clientHeight), {className: "popup-light"});
    const context = canvas.getContext("2d");
    const lamp = context.createRadialGradient(330, 420, 100, 540, 900, 1500);
    [[0, "rgba(255,246,214,.20)"], [0.5, "rgba(255,240,210,0)"], [1, "rgba(40,14,40,.34)"]].forEach(([at, colour]) => lamp.addColorStop(at, colour));
    context.fillStyle = lamp;
    context.fillRect(0, 0, canvas.width, canvas.height);
    const speck = makeCanvas(256, 256);
    const speckContext = speck.getContext("2d");
    const pixels = speckContext.createImageData(256, 256);
    let seed = 7;
    for (let place = 0; place < pixels.data.length; place += 4) {
      seed = (seed * 16807) % 2147483647;
      const level = seed % 256 > 128 ? 255 : 60;
      pixels.data.set([level, level, level, 13], place);
    }
    speckContext.putImageData(pixels, 0, 0);
    context.fillStyle = context.createPattern(speck, "repeat");
    context.fillRect(0, 0, canvas.width, canvas.height);
    parent.append(canvas);
  }

  // Where the shares of a paper stand on the screen now, for a test and for keeping words off faces.
  function measureShares(node, shareList) {
    const frame = node.getBoundingClientRect();

    return shareList.map((share) => ({left: frame.left + share.left * frame.width, top: frame.top + share.top * frame.height,
                                      right: frame.left + share.right * frame.width, bottom: frame.top + share.bottom * frame.height}));
  }
  const isCrossing = (one, other) => one.left < other.right && other.left < one.right && one.top < other.bottom && other.top < one.bottom;

  async function loadLetters() {
    await document.fonts.load(`100px "${LETTER_FACE}"`);
  }

  window.PopupKit = {LETTER_FACE, TURN_SECONDS, STAND_SHARE, RED, CREAM, WHITE, CARD_EDGE_PX, FIGURE_PAD_PX, clamp, mix, findShare, smoothstep, spring, shake, standUp, foldDown, turnRound, paper, shape, box,
                     findScenery, loadPicture, listFaces, makeCanvas, makeFigure, makeCard, makePerson, coverArea, makeSign, makeRibbon, makeBook, measureShares, isCrossing, loadLetters};
})();
