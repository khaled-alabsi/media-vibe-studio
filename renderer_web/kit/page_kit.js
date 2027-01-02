// The shared part of every web template page: applies the video's look, builds the scene title, keeps the one GSAP
// timeline the runner seeks frame by frame, and reports where every text sits for the layout checks.
// A template page loads gsap, then this file, then its own script, which calls D2V.defineTemplate(buildScene).

(function () {
  let frameWidth = 1920;                  // the scene's own size: the timeline's `resolution`, 1080 x 1920 for a tall scene
  let frameHeight = 1080;
  const HEADER_LINE_SIZE_PX = 28;         // the line under the title: under the title's 48 px
  const CONTENT_GAP_UNDER_LINE_PX = 32;   // a scene with a line under its title starts its content this far under the line
  let titleLineContentTop = 0;            // where the content starts because of the line under the title; 0: no line
  const TALL_HEADER_MIN_PX = 40;          // the least a tall title shrinks to when its words are long
  const TALL_HEADER_SIZE_PX = 64;         // a tall frame's title, bold, readable on a phone
  const HEADER_SIZE_PX = 48;             // Inter at 48 px matches the Manim header's measured 27 px per letter
  const PIXEL_LOOK = "arcade";            // the look whose titles are set in the pixel font (page_kit.css)
  const PIXEL_HEADER_SIZE_PX = 30;        // the pixel font is as wide as it is high: 30 px letters are as wide as Inter's 48 px ones, in a wide or a tall frame
  const DEFAULT_EVENT_SECONDS = 0.8;      // one event's motion when the spec gives none (theme.py)
  const TAIL_FADE_SECONDS = 0.5;          // the scene's closing fade-out, inside the audio tail (theme.py)
  const OPENING_PICTURE_SECONDS = 0.15;   // what the first sentence shows with its first word starts this early at the latest, when the voice starts later

  const CROSSING_SHARE = 0.15;            // a moving object covering 15% of a text's box crosses it (OVERLAP_SHARE)
  const HAND_DRAWN_FILTER_ID = "d2v-hand-drawn";  // the filter page_kit.css names for drawings in a hand-drawn look
  const HAND_DRAWN_FREQUENCY = 0.02;      // the waver's grain: about one bend every 50 px of line
  const HAND_DRAWN_SCALE_PX = 6;          // how far a line strays, at most, from where it was drawn
  // a tall scene's content is scaled to fill its content area (the same rule as base_scene.py's fitted view): a
  // template laid out at its own size left small content in the middle of the tall screen, which a phone showed as
  // a band, not a tall picture
  const FILM_SHAPE_MATCH_SHARE = 0.05;   // a film within this share of a frame's shape covers it; the owner: "within a few percent"
  const FILM_BACKDROP_OVERSIZE = 1.15;   // the blurred copy behind a whole film is drawn this much larger than the frame needs
  const TALL_RATIO = 1.3;                // a frame narrower than 1.3 : 1 is tall
  const TALL_FIT_MAX_ZOOM = 2.0;
  const WIDE_FIT_MAX_ZOOM = 1.8;          // a wide frame's small drawing grows this much at most: a byte's eight bits then reach across 0.85 of the frame
  const TALL_FIT_MIN_ZOOM = 1.05;        // content that nearly fills its area is left as it is
  const TALL_FIT_PADDING = 1.05;
  const TALL_HANG_MAX_PX = 80;            // a tall frame's content starts at most this far under its content area's top
  const BESIDE_CIRCLE_MIN_GAIN = 1.04;  // the fit beside the presenter's circle is used when it shows the drawing this much larger
  const TALL_CONTENT_SIDE_PX = 120;       // the Shorts player's like and share column covers the right edge: config.py shorts_safe_side_px
  const CONTENT_SIDE_PX = 99;             // the content region's sides, page_kit.css `.d2v-content`
  // a tall frame is the whole 1080 x 1920 screen, shown by a Shorts player that covers its top 240 px (status bar, back
  // arrow, search), its bottom 420 px (channel, title, share bar) and the lower right (like, comment, share): the title
  // stands at 250 px and the content between 340 px and 1500 px, 120 px from the sides (theme.py's tall values)
  const TALL_HEADER_TOP_PX = 250;       // under the player's status bar and back arrow: config.py shorts_safe_top_px is 240
  const TALL_CONTENT_TOP_PX = 340;
  // the row a tall frame's burnt captions start at, less the gap above them: config.py `shorts_caption_top_px` 1690 less 16 px
  // (subtitle_image_service.py `find_caption_strip_top` gives the scene the exact row; this is for a scene it did not tell)
  const TALL_CAPTION_STRIP_TOP_PX = 1674;
  const TALL_CONTENT_BOTTOM_MARGIN_PX = 420;   // the player's channel name and title cover the bottom: config.py shorts_safe_bottom_px
  const WIDE_CONTENT_TOP_PX = 142;        // the wide frame's content region, page_kit.css `.d2v-content`
  const WIDE_CONTENT_BOTTOM_MARGIN_PX = 115;

  // Where a template's content goes: under the title, inside the sides and above the captions, in the frame's pixels.
  // A template that placed itself with the wide frame's own margins ran, in a tall frame, under the captions that lie
  // over its rows from 1540 (venn's circles, graph_walk's queue), so every template reads its area here.
  function contentArea() {
    const isTall = frameWidth < frameHeight * TALL_RATIO;
    // a tall scene with her small round face at the top right starts its content under that face, and under the big
    // faces of the characters who speak in it, whichever reaches lower
    const presenterTop = scenePresenterFace ? scenePresenterFace.contentTop : TALL_CONTENT_TOP_PX;
    const top = Math.max(isTall ? Math.max(presenterTop, sceneCharacterFaces ? sceneCharacterFaces.contentTop : 0)
                                : WIDE_CONTENT_TOP_PX, titleLineContentTop);
    const bottom = frameHeight - (isTall ? TALL_CONTENT_BOTTOM_MARGIN_PX : WIDE_CONTENT_BOTTOM_MARGIN_PX);
    const side = isTall ? TALL_CONTENT_SIDE_PX : CONTENT_SIDE_PX;

    return {left: side, right: frameWidth - side, top, bottom,
            width: frameWidth - 2 * side, height: bottom - top, isTall};
  }

  // The part of the frame a film shown whole is fitted into, so it lies under nothing: from under the title strip (`titleBottomPx`, 0
  // for none; a tall scene's small round face and the characters' faces keep their rows clear too) down to the row where the
  // burnt captions start (the frame's bottom when the video burns none). A wide video with no captions burnt gets the whole frame.
  function findFilmBand(titleBottomPx = 0) {
    const isTall = frameWidth < frameHeight * TALL_RATIO;
    const captionStrip = sceneCaptionStrip === undefined ? (isTall ? {top: TALL_CAPTION_STRIP_TOP_PX} : null) : sceneCaptionStrip;
    const faceBottoms = isTall ? [scenePresenterFace?.contentTop ?? 0, sceneCharacterFaces?.contentTop ?? 0] : [];
    const top = Math.round(Math.max(titleBottomPx, ...faceBottoms));
    const bottom = captionStrip ? Math.min(frameHeight, Math.round(captionStrip.top)) : frameHeight;

    return {left: 0, top, width: frameWidth, height: bottom - top, isTall, hasCaptionStrip: Boolean(captionStrip)};
  }

  // a template that draws on the whole frame itself (a full-bleed split screen) asks to be left as it is: the fit would
  // shrink its edges into the content area and leave a margin all round
  let keepsWholeFrame = false;
  function keepWholeFrame() {
    keepsWholeFrame = true;
  }

  // a template whose drawing has a size of its own (a graph, a tree, a row of cells) asks to fill a wide frame too: the fit
  // enlarges a small one, as it does in every tall frame, up to WIDE_FIT_MAX_ZOOM. A template that takes places in the
  // frame's own pixels from its data (physics, motion) never asks for it.
  let growsInWideFrame = false;
  function growInWideFrame() {
    growsInWideFrame = true;
  }

  // a template whose drawing gets larger and smaller while it plays (a list a node is put into and taken out of) asks the fit to hold it as it
  // stands at the end of every animation: fitted to the scene's end alone, a list ran off both sides of the frame while it was one node longer
  let fitsEveryAnimation = false;
  function fitEveryAnimation() {
    fitsEveryAnimation = true;
  }

  // a template that is a full-screen film asks for its closing fade to go to black: the fade shows what is behind the
  // stage, and for a film that is the look's page (pale in a light look), which flashed between two dark scenes
  let fadesToBlack = false;
  function fadeToBlack() {
    fadesToBlack = true;
  }

  const textRegistry = new Map();         // text id -> its element, for the layout report
  const textColumnRegistry = new Map();   // text id -> the element whose box its words must stay inside (registerText's `column`)
  // moving object id -> {element, ownTextIds, shownShares}, for the crossing check and the pictures in the layout
  const moverRegistry = new Map();
  // moments inside an animation where a template's things stand still (a packet before it moves off, where a move ends), at
  // which the runner measures the layout too: a name that stood on another picture between two moves was never seen
  const layoutMomentList = [];
  // a template that draws its effects on a canvas (pixel_fx) has no text or picture element to measure: it gives the layout a
  // function that says, for the current moment, the pixel box each shown effect fills
  let effectBoxProvider = null;
  let faceBoxProvider = null;             // a photo tool's own: where its photo's faces stand on the screen now
  // film id -> {element, isCropped}: each recording a template plays (its video element), for the layout check that reports a
  // recording shown cut
  const filmRegistry = new Map();
  let masterTimeline = null;
  let sceneDuration = 0;
  let scenePresenterBox = null;           // the timeline's `presenterBox`, set when the scene loads
  // the timeline's `presenterFace` (her round frame {left, top, right, bottom}, the first row a drawing may use under
  // it `contentTop`, the column the title ends before `titleRight`): a tall scene's small face at the top right
  let scenePresenterFace = null;
  // the timeline's `characterFaces` ({faces: [{id, face, left, top, right, bottom}], contentTop}): the big round faces
  // of the script's characters who speak in a tall scene, centred under the title row; the content starts under them
  let sceneCharacterFaces = null;
  // the timeline's `captionStrip`: {top} is the row where the video's burnt captions start, null that the video burns none;
  // left out (a scene the Studio draws), a tall frame is taken to burn them and a wide one not
  let sceneCaptionStrip;
  const TITLE_LEFT_PX = 81;               // page_kit.css `.d2v-header`'s left
  const TALL_TITLE_BAR_PX = 14;           // page_kit.css `.d2v-header.is-tall-title`'s accent bar (its left border)
  const WHOLE_LAYOUT_MODE = "whole";      // the timeline's `layoutMode` of the runner's first pass in a tall scene
  let sceneLayoutMode = "";               // the timeline's `layoutMode`, set when the scene loads
  let usedWholeArea = false;              // set when a template asked for its area and got the whole content area
  let lastFit = null;                  // {zoom} of the scene's fit, null when the fit left the picture as it was
  let paintedRectList = [];             // the painted parts' screen boxes at the scene's end, set by measureContentBox
  let buildScene = null;

  function applyStyle(style) {
    const root = document.documentElement.style;
    root.setProperty("--background", style.BACKGROUND);
    root.setProperty("--text", style.TEXT);
    root.setProperty("--text-muted", style.TEXT_MUTED);
    root.setProperty("--header", style.HEADER);           // the scene title's colour, the one Manim draws it in
    root.setProperty("--node-fill", style.NODE_FILL);
    root.setProperty("--node-stroke", style.NODE_STROKE);
    root.setProperty("--group-stroke", style.GROUP_STROKE);
    root.setProperty("--edge", style.EDGE);
    root.setProperty("--accent", style.ACCENT);
    root.setProperty("--on-accent", findInkOn(style.ACCENT));      // words on the accent colour: white could not be read on a yellow one
    root.setProperty("--cross-out", style.CROSS_OUT);
    for (const [name, colour] of Object.entries(style.STYLE_STROKES)) {
      root.setProperty(`--stroke-${name}`, colour);
    }
    document.body.dataset.style = style.NAME;
    document.body.dataset.drawnOn = String(Boolean(style.IS_DRAWN_ON));
    document.body.dataset.grid = String(style.GRID_SPACING > 0);
    // a page that draws its shapes with Rough.js is hand-drawn already; any other page in a hand-drawn look had the
    // whiteboard's colours with a machine's straight lines (the chocolate video's conveyor), so its drawings wobble
    if (style.IS_DRAWN_ON && typeof rough === "undefined") {
      addHandDrawnFilter();
    }
  }

  // One fixed displacement filter the page CSS puts on every SVG drawing: lines waver by a few pixels as a marker's
  // would. Fixed seed, so every frame of a scene wavers the same way; text and photos are HTML and stay sharp.
  function addHandDrawnFilter() {
    const holder = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    holder.setAttribute("width", "0");
    holder.setAttribute("height", "0");
    holder.style.position = "absolute";
    holder.innerHTML = `<filter id="${HAND_DRAWN_FILTER_ID}" x="-2%" y="-2%" width="104%" height="104%">`
      + `<feTurbulence type="fractalNoise" baseFrequency="${HAND_DRAWN_FREQUENCY}" numOctaves="2" seed="7"/>`
      + `<feDisplacementMap in="SourceGraphic" scale="${HAND_DRAWN_SCALE_PX}"/></filter>`;
    document.body.appendChild(holder);
    document.body.dataset.handDrawn = "true";
  }

  // The scene's title top left, and the smaller line under it when the scene has one ("Benchmarking", and under it the
  // models compared); the line stands inside the title's element, so the content's measure leaves both out.
  function buildHeader(title, titleLine) {
    const header = document.createElement("h1");
    header.className = "d2v-header";
    header.textContent = title;
    const isPixelTitle = document.body.dataset.style === PIXEL_LOOK;
    header.style.fontSize = `${isPixelTitle ? PIXEL_HEADER_SIZE_PX : HEADER_SIZE_PX}px`;
    if (frameWidth < frameHeight * TALL_RATIO) {          // a tall frame's title: bold, with an accent bar, like the blocks of the pictures
      header.classList.add("is-tall-title");
      header.style.fontSize = `${isPixelTitle ? PIXEL_HEADER_SIZE_PX : TALL_HEADER_SIZE_PX}px`;
    }
    if (titleLine) {
      const line = document.createElement("span");
      line.className = "d2v-header-line";
      line.textContent = titleLine;
      line.style.fontSize = `${HEADER_LINE_SIZE_PX}px`;
      header.appendChild(line);
    }
    document.getElementById("stage").appendChild(header);
    if (header.classList.contains("is-tall-title") && !isPixelTitle) {       // one line that fits between the frame's edges: the type shrinks, it never touches the right edge; a pixel title wraps instead, its letters stay readable
      const right = scenePresenterFace ? scenePresenterFace.titleRight : frameWidth - TALL_CONTENT_SIDE_PX;      // it ends before the presenter's face too
      const isTooWide = () => header.scrollWidth + TALL_TITLE_BAR_PX > right - TALL_CONTENT_SIDE_PX;
      const shrinkWhile = (isTooLarge) => {
        let size = TALL_HEADER_SIZE_PX;
        header.style.fontSize = `${size}px`;
        while (size > TALL_HEADER_MIN_PX && isTooLarge()) {
          size -= 2;
          header.style.fontSize = `${size}px`;
        }
      };
      header.style.whiteSpace = "nowrap";
      shrinkWhile(isTooWide);
      if (isTooWide()) {      // too long for one line: it wraps, as large as the room above the drawing lets it be
        header.style.whiteSpace = "normal";
        shrinkWhile(() => header.offsetTop + header.offsetHeight > contentArea().top);
      }
    }
    if (title !== "") {            // a scene with no title (the studio's untouched default) has no text to register or to check
      registerText("header", header);
    } else if (!titleLine) {       // nothing to show: an empty title's box and accent bar would stand alone in the corner
      header.style.display = "none";
    }

    return header;
  }

  // `column` (optional): the element whose box the words must stay inside (a number's own column in a row of numbers); the
  // layout report gives its box beside the words', and the scene check reports words that reach past it.
  function registerText(textId, element, column = null) {
    textRegistry.set(textId, element);
    if (column) {
      textColumnRegistry.set(textId, column);
    }
  }

  // Mark a drawn element with the place of its item in the scene's data (`nodes.2`), so a tap on it in the studio's live view
  // opens that item in the form; `textField` is the place of the text the element shows (`nodes.2.label`), where the cursor
  // goes. An element that serves one item after another is marked again with each; a null `field` takes its mark away.
  // `isMadeFromField` is for a text the page makes from the field's words (a name's first letters): typing there changes those words.
  // A video never reads the marks.
  function markField(element, field, textField, isMadeFromField = false) {
    if (!element) {
      return;
    }
    for (const [name, value] of [["data-field", field], ["data-field-text", field ? textField : null], ["data-field-made", field && isMadeFromField ? "yes" : null]]) {
      if (value) {
        element.setAttribute(name, value);
      } else {
        element.removeAttribute(name);
      }
    }
  }

  // Mark a ground other things stand on (a corner of the four corners): a tap picks it where nothing stands near, and a double-click there puts a new
  // thing on it (`setEmptyPlace`).
  function markGround(element, field) {
    markField(element, field);
    element.setAttribute("data-field-ground", "yes");
  }

  // The upright box round the points.
  function measurePoints(pointList) {
    const [xList, yList] = [pointList.map(({x}) => x), pointList.map(({y}) => y)];
    const [left, top] = [Math.min(...xList), Math.min(...yList)];

    return {left, top, width: Math.max(...xList) - left, height: Math.max(...yList) - top};
  }
  // The points that stand on the outside of all of them, in order round (Andrew's monotone chain).
  function findOutline(pointList) {
    const sorted = [...pointList].sort((first, second) => first.x - second.x || first.y - second.y);
    const turn = (a, b, c) => (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
    const walk = (list) => list.reduce((side, point) => {
      while (side.length > 1 && turn(side[side.length - 2], side[side.length - 1], point) <= 0) {
        side.pop();
      }
      return [...side, point];
    }, []).slice(0, -1);

    return [...walk(sorted), ...walk(sorted.reverse())];
  }

  // A thing drawn on a canvas has no element of its own to click. This lays a see-through layer right over the canvas and gives the
  // function that marks what is drawn now: showMarks([{field, textField, box: {left, top, width, height}}]), each box in the frame's
  // pixels, a later one above an earlier one. A page calls it at each moment it draws; a thing left out of the list is not marked.
  // A slanted thing gives `pointList` in place of `box`, the points its corners are drawn at ([{x, y}]): only what lies inside
  // their outline is clicked, so two things standing close are told apart.
  // `words` are the words the canvas draws in that box: they stand see-through in it, so typing on the picture starts with them.
  function makeMarkLayer(canvas) {
    const layer = document.createElement("div");
    Object.assign(layer.style, {position: "absolute", inset: "0", pointerEvents: "none"});
    canvas.after(layer);

    return (areaList) => {
      layer.replaceChildren(...areaList.map(({field, textField, box: givenBox, pointList, words}) => {
        const area = document.createElement("div");
        const outline = pointList ? findOutline(pointList) : null;
        const box = givenBox ?? measurePoints(outline);
        Object.assign(area.style, {position: "absolute", pointerEvents: "auto", left: `${box.left}px`, top: `${box.top}px`,
                                   width: `${box.width}px`, height: `${box.height}px`});
        if (outline) {
          area.style.clipPath = `polygon(${outline.map(({x, y}) => `${x - box.left}px ${y - box.top}px`).join(", ")})`;
        }
        if (words) {
          area.textContent = words;
          Object.assign(area.style, {color: "transparent", overflow: "hidden", whiteSpace: "nowrap", textAlign: "center", textShadow: "none",
                                     userSelect: "none", fontSize: `${box.height}px`, lineHeight: `${box.height}px`});
        }
        markField(area, field, textField);

        return area;
      }));
    };
  }

  const LINE_GRIP_PX = 30;                // a click this near a thin line, on both sides together, is a click on it
  // A see-through copy of a thin line (an SVG path), right after it, wide enough for a click; the page marks it as the line's own thing.
  function makeLineGrip(line) {
    const grip = line.cloneNode(false);
    Object.assign(grip.style, {fill: "none", stroke: "transparent", strokeWidth: `${LINE_GRIP_PX}px`, pointerEvents: "stroke"});
    grip.setAttribute("class", "line-grip");
    line.after(grip);

    return grip;
  }

  const PHONE_WORD_PX = 44;              // the smallest words a phone reads in a tall video
  const FIT_SHARE = 0.97;                 // a line too wide shrinks to this share of the room, so rounding never leaves it a pixel over
  // Make a line of words fit `width`: it is written smaller, and one that would fall under the size a phone reads breaks into two rows instead,
  // as large as they fit. Gives true when it takes two rows. A row too long for even that (one long word) is written smaller still.
  function fitLine(element, width) {
    const range = document.createRange();
    range.selectNodeContents(element);
    const startPx = parseFloat(getComputedStyle(element).fontSize);
    element.style.whiteSpace = "nowrap";
    const wordsWidth = range.getBoundingClientRect().width;
    if (wordsWidth <= width) {
      return false;
    }
    const fitPx = Math.floor(startPx * width / wordsWidth * FIT_SHARE);
    element.style.fontSize = `${fitPx}px`;
    if (fitPx >= PHONE_WORD_PX) {
      return false;
    }
    const rowHeight = range.getBoundingClientRect().height / fitPx;           // of one row, for each pixel of the letters
    Object.assign(element.style, {whiteSpace: "normal", textWrap: "balance", maxWidth: `${width}px`});
    for (let size = startPx; size > fitPx; size -= 2) {
      element.style.fontSize = `${size}px`;
      const box = range.getBoundingClientRect();
      if (box.width <= width && box.height < rowHeight * size * 2.5) {
        return true;
      }
    }
    element.style.whiteSpace = "nowrap";
    element.style.fontSize = `${fitPx}px`;
    return false;
  }

  // Write the years of a life into the element, "1931 – 2019", or the one year that is given, each marked with its own box (`born`, `died`).
  function writeLifeYears(element, {born, died}) {
    element.textContent = "";
    for (const [key, year] of [["born", born], ["died", died]]) {
      if (year === undefined || year === null) {
        continue;
      }
      const yearElement = Object.assign(document.createElement("span"), {textContent: String(year)});
      markField(yearElement, key, key);
      element.append(...(element.childNodes.length > 0 ? [" – "] : []), yearElement);
    }
  }

  // A page whose marked things may be dragged in the studio's live view gives the handler that turns a drag into data:
  // handler(field, {dx, dy, x, y}), the move and its end in the page's own pixels, returns the values to write keyed by
  // dotted path ({"tasks.2.start": 5}) or null when that thing does not move so. The page knows its own scale (days,
  // degrees), the studio does not. A drag at a moment after the thing was moved changes that move, since that is the place
  // the person sees; where the drag can only change the thing's start, `show_animation` beside the values names the
  // animation (its `index`) the studio then goes to, where the start is seen, and `note` beside them is what the studio says of
  // the pull ("Arrow from user to Ana"). A video never drags.
  // `drawer(field, values)` (optional) draws those values while the pull goes on and returns true, so a needle turns under
  // the pointer; where it returns false, or there is none, the studio shifts the pulled thing's own elements. `values` is null
  // where the pull changes nothing: the page then draws what its data says.
  let dragHandler = null;
  let dragDrawer = null;
  function onDrag(handler, drawer = null) {
    dragHandler = typeof handler === "function" ? handler : null;
    dragDrawer = typeof drawer === "function" ? drawer : null;
  }
  // What the studio calls at each step of a pull: `true` when the page has drawn these values itself, "target" when it has marked where the
  // pulled thing will belong and the thing still follows the pointer, else false.
  // `isLetGo` is true at the end of a pull that changed nothing: a page whose thing follows the pointer puts it back only then.
  function drawDrag(field, values, isLetGo = false) {
    const drawn = dragDrawer === null ? false : dragDrawer(field, values, isLetGo);
    return drawn === true || drawn === "target" ? drawn : false;
  }
  // A page that chooses its view from its things (a map fitted to its pins, a globe that keeps them in sight) would show a pulled thing
  // somewhere else than where it was let go. Its pull's answer may hold the view of that moment as `holds_view`: the studio gives it back
  // before it loads the scene again, as long as the thing stays picked, and the page reads it here. A video never holds a view.
  let heldView = null;
  function holdView(view) {
    heldView = view;
  }
  function readHeldView() {
    return heldView;
  }
  // A place on a photo (`x`, `y`, `w`, `h` as shares of it) after a pull, kept whole on the photo; `photoRect` is where the
  // photo stands in the frame at that moment.
  function movePhotoPlace(field, place, move, photoRect) {
    const zoom = lastFit?.zoom || 1;
    const inside = (value, most) => Number(Math.max(0, Math.min(most, value)).toFixed(3));

    return {[`${field}.x`]: inside(place.x + move.dx / zoom / photoRect.width, 1 - place.w),
            [`${field}.y`]: inside(place.y + move.dy / zoom / photoRect.height, 1 - place.h)};
  }
  // A point of the page's own pixels in the coordinates of a drawing (an svg), whatever fit the kit laid over it.
  function findDrawingPoint(svg, {x, y}) {
    const point = new DOMPoint(x, y).matrixTransform(svg.getScreenCTM().inverse());

    return {x: point.x, y: point.y};
  }
  const ARROW_REACH_PX = 220;      // an arrow stands above or beside the thing it points at, never on it
  // Which of the elements lies nearest to a point of the page, or null when each is further than `reachPx` from it: an arrow let go above a node points at it.
  function findNearestPart(elementList, {x, y}, reachPx) {
    const awayOf = (element) => {
      const rect = element.getBoundingClientRect();
      return Math.hypot(Math.max(rect.left - x, x - rect.right, 0), Math.max(rect.top - y, y - rect.bottom, 0));
    };
    const nearest = elementList.reduce((best, element) => (best === null || awayOf(element) < awayOf(best) ? element : best), null);

    return nearest !== null && awayOf(nearest) <= reachPx ? nearest : null;
  }
  // What a pull of a named arrow writes (its action's targets are [name, place]): the place of the nearest of the things as they stand in their order then,
  // with the note that says so; null when none is near. `sayPart` gives a thing's own words.
  function readArrowPull(timeline, field, move, orderList, sayPart) {
    const place = orderList.indexOf(findNearestPart(orderList, move, ARROW_REACH_PX));
    if (place < 0) {
      return null;
    }
    const [name, oldPlace] = timeline.events.find((event) => findEventPath(timeline, event) === field).targets;
    const words = sayPart(orderList[place]);

    return place === oldPlace ? {note: `“${name}” still points at ${words}`} : {[`${field}.targets.1`]: place, note: `“${name}” points at ${words}`};
  }
  // How far round `centre` a point of a drawing lies, in degrees clockwise from the top, from 0 to under 360.
  function findTurn(centre, point) {
    return (Math.atan2(point.x - centre.x, centre.y - point.y) * 180 / Math.PI + 360) % 360;
  }
  // The step a pulled number goes in on a scale this long: a hundredth of it, as a power of ten (1 on 0 to 100, 10 on 0 to
  // 1,000); at least 1 when every number there is a whole one.
  function findPullStep(span, numberList = []) {
    const step = 10 ** Math.floor(Math.log10((span || 1) / 100));

    return numberList.length > 0 && numberList.every(Number.isInteger) ? Math.max(1, step) : step;
  }
  // The amount at a point of a store drawn as places one after another (a memory's cells, a disk's one bar): `roomList` holds
  // {element, lo, room}, the drawn place, the amount before it and the amount it stands for. Beside them the nearest place counts.
  function findAmountAt(roomList, {x, y}) {
    const offBy = (value, from, to) => Math.max(from - value, value - to, 0);
    const placeList = roomList.map((place) => {
      const rect = place.element.getBoundingClientRect();
      return {...place, rect, down: Math.round(offBy(y, rect.top, rect.bottom)), side: offBy(x, rect.left, rect.right)};
    });
    const nearest = placeList.reduce((best, one) => (one.down < best.down || (one.down === best.down && one.side < best.side) ? one : best));

    return nearest.lo + nearest.room * Math.min(1, Math.max(0, (x - nearest.rect.left) / (nearest.rect.width || 1)));
  }
  // The step a share pulled in such a store goes in: the smallest of 0.1, 1, 10 ... that the pointer can still meet.
  function findStoreStep(roomList) {
    const amountPerPx = roomList[0].room / (roomList[0].element.getBoundingClientRect().width || 1);

    return Math.max(0.1, 10 ** Math.ceil(Math.log10(amountPerPx)));
  }
  function roundToStep(value, step) {
    return Number((Math.round(value / step) * step).toFixed(Math.max(0, -Math.floor(Math.log10(step)))));
  }
  // Which marked things the page's handler moves, so the studio can show a grab hand over them: a pattern of their
  // fields (/^slices\.\d+$/) or a function of a field.
  let dragFilter = null;
  function setDragFilter(filter) {
    dragFilter = filter instanceof RegExp ? (field) => filter.test(field) : filter;
  }
  function canDragField(field) {
    return dragHandler !== null && dragFilter !== null && Boolean(dragFilter(field));
  }
  // The ground a pull draws a new thing on (a place on a recording), which stays where it is itself: the studio shows a cross in place of
  // the grab hand there, and a finger swipes over it until it is picked. The handler's answer may name what the pull made as `picks`.
  let newPlaceField = null;
  function setNewPlaceField(field) {
    newPlaceField = field;
  }
  // `newPlaceField` is the field's path, or a function of a field where the photo on the screen changes.
  function makesNewPlace(field) {
    return typeof newPlaceField === "function" ? Boolean(newPlaceField(field)) : newPlaceField !== null && field === newPlaceField;
  }
  // What the studio calls at a drag's end: the values the page's handler gives, or null when the page lets nothing move.
  function readDrag(field, move) {
    if (!dragHandler || (dragFilter !== null && !dragFilter(field))) {      // a thing the page does not move is not its handler's to read
      return null;
    }
    const values = dragHandler(field, move);
    return values && typeof values === "object" && Object.keys(values).length > 0 ? values : null;
  }

  // A page whose marked thing changes by a click alone (a bit turns over) gives the handler of that click: handler(field, {x, y}),
  // the point in the page's own pixels, returns {values, label}, the values to write as `onDrag` gives them and what the note
  // says ("Bit 3 turned to 1"); or {note} where the click cannot change it, with the reason; or null for any other thing.
  // `hint` is the line under the picture that says what the click does ("Click a cell to turn its bit over.").
  let tapHandler = null;
  let tapHint = "";
  function onTap(handler, hint = "") {
    tapHandler = typeof handler === "function" ? handler : null;
    tapHint = hint;
  }
  function readTapHint() {
    return tapHint;
  }
  // A ground with no mark of its own, or one marked by `markGround`, where a double-click puts a new thing (a dot on a plot): make({x, y}), the point in the page's own
  // pixels, returns {values, label, picks} as a pull that makes a thing does, or null where nothing can stand; `hint` is what one click there says.
  let emptyPlace = null;
  function setEmptyPlace(make, hint) {
    emptyPlace = {make, hint};
  }
  function readEmptyPlace(point) {
    const made = emptyPlace === null ? null : emptyPlace.make(point);
    return made ? {...made, hint: emptyPlace.hint} : null;
  }

  function readTap(field, point) {
    return tapHandler ? tapHandler(field, point) : null;
  }

  function findAnimation(timeline, animationIndex) {
    const animation = timeline.animations.find((candidate) => candidate.index === animationIndex);
    if (!animation) {
      throw new Error(`event names animation ${animationIndex}, which the timeline does not have`);
    }

    return animation;
  }

  // The place of a step in the scene's animations, as a drag writes to it: "animations.1.events.0" is the first step of the second.
  function findEventPath(timeline, event) {
    const place = timeline.events.filter((candidate) => candidate.animation === event.animation).indexOf(event);

    return `animations.${event.animation - 1}.events.${place}`;
  }

  // When an event starts, in seconds: render_entry.py places every event inside its animation before the page loads (the
  // animation's events spread across its speaking time in their order, or where an event's `at` puts it), the same way
  // Manim plays them. Each event used to start at its animation's start, so a step's picture came before its words.
  function findEventStart(timeline, event) {
    const animation = findAnimation(timeline, event.animation);
    if (typeof event.start !== "number") {
      throw new Error(`an event of animation ${event.animation} has no start: render the timeline through render_entry.py`);
    }
    // the scene's opening picture: the voice may start late (the video's lead-in silence), and what the first sentence
    // shows with its first word is on screen from the scene's first moments, never after seconds of an empty page
    const isOpening = animation.index === Math.min(...timeline.animations.map((one) => one.index))
                      && Math.abs(event.start - animation.start) < 0.001;
    if (isOpening && animation.start > OPENING_PICTURE_SECONDS) {
      return OPENING_PICTURE_SECONDS;
    }

    return event.start;
  }

  // When the voice says each word of `textList`, a quotation the scene's last spoken lines hold word for word: [{from, to}], none before
  // `earliest`. Each word has its share of the letters of its own spoken line, so nothing comes in during the pause between two lines. The
  // lines are counted back from the scene's last one: a sentence said before the quotation is no part of it. A scene whose voice is not
  // made yet has no word counts, and its words share the time from `earliest`.
  const WORDS_DONE_BEFORE_END_SECONDS = 0.3;   // the last word is in this long before the last spoken line ends, so it is read whole
  function findSpokenWordMoments(timeline, textList, earliest) {
    const lineList = [];
    if (timeline.animations.every((one) => one.wordCount !== undefined)) {
      let wordsLeft = textList.length;
      for (const one of [...timeline.animations].reverse()) {
        if (wordsLeft <= 0) break;
        lineList.unshift({start: one.speechStart, end: one.speechEnd, count: one.wordCount});
        wordsLeft -= one.wordCount;
      }
      if (wordsLeft !== 0) {
        throw new Error(`the card's words "${textList.join(" ").slice(0, 40)}..." are ${textList.length} words, and the scene's last `
                        + "spoken lines do not hold just those; write in `words` the quotation exactly as the voice says it");
      }
    } else {
      lineList.push({start: earliest, end: Math.max(...timeline.animations.map((one) => one.end)) - WORDS_DONE_BEFORE_END_SECONDS, count: textList.length});
    }
    const momentList = [];
    for (const line of lineList) {
      const lineTextList = textList.slice(momentList.length, momentList.length + line.count);
      const letterTotal = lineTextList.reduce((total, text) => total + text.length, 0);
      const findMoment = (letterCount) => Math.max(earliest, line.start + (line.end - line.start) * (letterCount / letterTotal));
      let lettersBefore = 0;
      for (const text of lineTextList) {
        momentList.push({from: findMoment(lettersBefore), to: findMoment(lettersBefore + text.length)});
        lettersBefore += text.length;
      }
    }

    return momentList;
  }

  // The step whose result stands on the screen at `time`: the last one begun of this action that `isOwn` takes, or null.
  function findLastEvent(timeline, action, time, isOwn = () => true) {
    const begunList = timeline.events.filter((event) => event.action === action && isOwn(event) && findEventStart(timeline, event) <= time);

    return begunList.reduce((last, event) => (last === null || findEventStart(timeline, event) >= findEventStart(timeline, last) ? event : last), null);
  }

  // The seconds from an event's start to its animation's end: an event's motion that fills its time ends with the animation.
  function findEventSpan(timeline, event) {
    return findAnimation(timeline, event.animation).end - findEventStart(timeline, event);
  }

  function isVisible(element) {
    let node = element;
    while (node && node !== document.body) {
      const computed = getComputedStyle(node);
      if (computed.display === "none" || computed.visibility === "hidden" || Number(computed.opacity) < 0.05) {
        return false;
      }
      node = node.parentElement;
    }

    return true;
  }

  // Every registered text on the screen at the current moment, with the box it stands in: the texts the layout check
  // judges and the reading-time check counts. A camera's view hides what it zoomed past the title: that part is not on
  // the screen, so it is left out.
  function listTextsOnScreen() {
    const shownList = [];
    for (const [textId, element] of textRegistry) {
      if (!isVisible(element)) {
        continue;
      }
      const box = measureTextBox(element);
      const clipped = element.closest("[data-clip-top]");
      const clipTop = clipped ? Number(clipped.dataset.clipTop) : -Infinity;
      if (box.bottom <= clipTop) {
        continue;
      }
      shownList.push({id: textId, element, box, top: Math.max(box.top, clipTop)});
    }

    return shownList;
  }

  function measureLayout() {
    const textList = [];
    for (const shown of listTextsOnScreen()) {
      const lineHeightPx = measureSmallestFontSize(shown.element) * 1.2;
      const entry = {id: shown.id,
                     text: shown.element.textContent.trim(),
                     box: [round1(shown.box.left), round1(shown.top), round1(shown.box.right), round1(shown.box.bottom)],
                     lineHeightPx: round1(lineHeightPx),
                     screenLineHeightPx: round1(lineHeightPx * measureScreenScale(shown.element))};
      const columnElement = textColumnRegistry.get(shown.id);
      if (columnElement) {
        const columnBox = columnElement.getBoundingClientRect();
        entry.column = [round1(columnBox.left), round1(columnBox.top), round1(columnBox.right), round1(columnBox.bottom)];
      }
      textList.push(entry);
    }

    // a tall frame names the side band a phone's player cuts off, so the scene check refuses words inside it
    const frame = contentArea().isTall ? {width: frameWidth, height: frameHeight, phoneSideBandPx: TALL_CONTENT_SIDE_PX}
                                       : {width: frameWidth, height: frameHeight};
    return {frame, texts: textList, pictures: measurePictures(),
            effectBoxes: effectBoxProvider ? effectBoxProvider() : [], films: measureFilms(),
            faces: faceBoxProvider ? faceBoxProvider().map(({box}) => ({box: box.map(round1)})) : []};
  }

  // Whether a film's shape (width over height) differs from a frame's by more than FILM_SHAPE_MATCH_SHARE, so covering the frame
  // with it would cut it: the template then shows it whole (a film within the share covers the frame).
  function isFilmShapeOff(shape, frameSize) {
    return Math.abs((shape.width / shape.height) / (frameSize.width / frameSize.height) - 1) > FILM_SHAPE_MATCH_SHARE;
  }

  // A blurred, darkened copy of a film, first in `parent` (behind what is drawn there), covering all of `parent` and a little past
  // it, so the blur's soft edge lies outside. It is a second video of the same file: the template seeks it to the same second as
  // the film. `viewBox` is the film's `object-view-box` (its crop); `address` the video's address.
  function buildFilmBackdrop(parent, address, viewBox) {
    const backdrop = document.createElement("div");
    backdrop.className = "d2v-film-backdrop";
    const video = document.createElement("video");
    video.muted = true;
    video.playsInline = true;
    video.preload = "auto";
    video.src = address;
    Object.assign(video.style, {left: "0", top: "0", width: "100%", height: "100%", objectFit: "cover", objectViewBox: viewBox,
                                transform: `scale(${FILM_BACKDROP_OVERSIZE})`});
    backdrop.appendChild(video);
    parent.insertBefore(backdrop, parent.firstChild);

    return video;
  }

  // Refuse a loaded recording told to start at or past its own end, where only its last picture would stand still. `recordingName` says which
  // recording it is to a person ("the recording of “Snake Rush”"), `boxTitle` the box its start second stands in.
  function checkRecordingStart(video, startSecond, recordingName, boxTitle = "Second the recording starts at") {
    if (Number.isFinite(video.duration) && (startSecond ?? 0) > 0 && startSecond >= video.duration) {
      throw new Error(`${recordingName} is only ${Number(video.duration.toFixed(1))} seconds long and is told to start at second ${startSecond}: `
                      + `put a smaller number in “${boxTitle}”`);
    }
  }

  // Tell the layout check about a recording a template plays. `element` is its video. The film's own size is the element's box,
  // unless `measureDrawnSize()` is given: it returns {width, height}, the size the whole film is drawn at in layout pixels now
  // (a video that fits its box with `object-fit` draws the film larger or smaller than its box; what shows is then the box). `isCropped` is true when the
  // maker's `crop` chose the part shown, which a template may then cut to the frame's shape. `isMeantToFill` is true when the template
  // means the film to be the picture of the video (a screen recording left in its full layout), false when it is small on purpose
  // (a film in a frame, on a machine's screen, beside others): the layout check reports only a film meant to fill that shows less
  // than half of the video. `isInBand` is true when the film is fitted into a band the title and the captions leave (`findFilmBand`),
  // not the whole video: the check then judges the film by the size its shape could have in the whole video.
  function registerFilm(id, element, isCropped, measureDrawnSize = null, isMeantToFill = false, isInBand = false) {
    filmRegistry.set(id, {element, isCropped: Boolean(isCropped), measureDrawnSize, isMeantToFill: Boolean(isMeantToFill),
                          isInBand: Boolean(isInBand)});
  }

  // The part of an element's own layout box (before any zoom or slide, which move a recording on purpose) that lies on the stage
  // and inside every ancestor that clips it, as [left, top, right, bottom] in frame pixels.
  function measureShownLayoutBox(element) {
    const stage = document.getElementById("stage");
    // an element's layout box in the stage's pixels, from the offsets of the positioned elements it stands in
    const findLayoutBox = (target) => {
      let left = 0;
      let top = 0;
      for (let node = target; node && node !== stage; node = node.offsetParent) {
        left += node.offsetLeft;
        top += node.offsetTop;
      }

      return [left, top, left + target.offsetWidth, top + target.offsetHeight];
    };
    let box = findLayoutBox(element);
    box = [Math.max(box[0], 0), Math.max(box[1], 0), Math.min(box[2], frameWidth), Math.min(box[3], frameHeight)];
    for (let node = element.parentElement; node && node !== stage; node = node.parentElement) {
      if (getComputedStyle(node).overflow === "visible") {
        continue;
      }
      const clip = findLayoutBox(node);
      box = [Math.max(box[0], clip[0]), Math.max(box[1], clip[1]), Math.min(box[2], clip[2]), Math.min(box[3], clip[3])];
    }

    return box;
  }

  // Every recording on the screen now, with its own size in the frame and the part of it that shows: a recording shown smaller
  // than itself was cut off by the frame (a phone film covering a tall frame lost its top and bottom).
  function measureFilms() {
    const stageBox = document.getElementById("stage").getBoundingClientRect();
    const filmList = [];
    for (const [filmId, film] of filmRegistry) {
      const rect = film.element.getBoundingClientRect();
      const isOnStage = rect.right > stageBox.left && rect.left < stageBox.right && rect.bottom > stageBox.top && rect.top < stageBox.bottom;
      if (!isOnStage || !isVisible(film.element)) {
        continue;
      }
      // a video that fits its own box (the template gave `measureDrawnSize`) shows what its box shows; a video drawn at the film's
      // size shows what the stage and the clipping frames around it leave
      const shown = film.measureDrawnSize ? [0, 0, film.element.offsetWidth, film.element.offsetHeight] : measureShownLayoutBox(film.element);
      const drawn = film.measureDrawnSize ? film.measureDrawnSize() : {width: film.element.offsetWidth, height: film.element.offsetHeight};
      filmList.push({id: filmId, recording: [round1(drawn.width), round1(drawn.height)], box: shown.map(round1), isCropped: film.isCropped,
                      isMeantToFill: film.isMeantToFill, isInBand: film.isInBand});
    }

    return filmList;
  }

  // `provider()` gives, for the moment the page is at, one {id, box: [left, top, right, bottom]} in frame pixels for each
  // effect shown now: the layout check reports two effects whose boxes cover each other.
  function setEffectBoxProvider(provider) {
    effectBoxProvider = provider;
  }

  // `provider()` gives, for the moment the page is at, one {box: [left, top, right, bottom]} in frame pixels for each face of
  // the photo on the screen: the layout check refuses words that lie on a face (constitution rule 37).
  function setFaceBoxProvider(provider) {
    faceBoxProvider = provider;
  }

  // The faces of a photo (`photo_faces`, shares of the photo) where they stand in the frame, the photo drawn at `rect`.
  function placeFaceBoxes(faceList, rect) {
    return faceList.map((face) => ({box: [rect.left + face.x * rect.width, rect.top + face.y * rect.height,
                                          rect.left + (face.x + face.w) * rect.width, rect.top + (face.y + face.h) * rect.height]}));
  }

  // What the viewer can read at the current moment: the id and the words of every text on the screen that has words.
  // The runner asks it every few frames to learn how long each text stays; a typed text's words are what it shows now.
  function listShownTexts() {
    return listTextsOnScreen().map((shown) => ({id: shown.id, text: shown.element.textContent.trim()}))
                              .filter((shown) => shown.text !== "");
  }

  // Every visible picture an object shows, with the part of its box the picture really fills and the texts that are
  // its own (its name, its bubbles): a moving name ran into a server's picture, and only texts against texts were
  // checked. A bubble is a text box itself, measured as a text.
  function measurePictures() {
    const textElements = new Set(textRegistry.values());
    const pictureList = [];
    for (const [moverId, mover] of moverRegistry) {
      if (textElements.has(mover.element) || !isVisible(mover.element)) {
        continue;
      }
      const box = measureShownBox(mover);
      pictureList.push({id: moverId, box: [round1(box.left), round1(box.top), round1(box.right), round1(box.bottom)],
                        ownTextIds: mover.ownTextIds});
    }

    return pictureList;
  }

  // The part of a mover's box its picture really shows, from the shares a template measured (its clear margins left
  // out); the whole box when none were given.
  function measureShownBox(mover) {
    const box = mover.element.getBoundingClientRect();
    const shares = mover.shownShares || {left: 0, top: 0, right: 1, bottom: 1};

    return {left: box.left + shares.left * box.width, top: box.top + shares.top * box.height,
            right: box.left + shares.right * box.width, bottom: box.top + shares.bottom * box.height};
  }

  // The font size of the smallest words a registered text holds: a template may register a box of word elements
  // (kinetic_text's phrase), whose own font is the page's 16 px while its words are 64 to 128 px; read from the box,
  // every phrase measured 19.2 px and was refused as too small.
  function measureSmallestFontSize(element) {
    let smallest = Infinity;
    for (const node of [element, ...element.querySelectorAll("*")]) {
      const holdsWords = [...node.childNodes].some((child) => child.nodeType === Node.TEXT_NODE
                                                              && child.textContent.trim() !== "");
      if (holdsWords) {
        smallest = Math.min(smallest, parseFloat(getComputedStyle(node).fontSize));
      }
    }

    return Number.isFinite(smallest) ? smallest : parseFloat(getComputedStyle(element).fontSize);
  }

  // How much larger than its own size an element is drawn on the screen: the tall fit scales the whole scene, and an
  // SVG's view box scales its words, so a name set at 28 px could stand 56 px high while its font still read 28 px.
  function measureScreenScale(element) {
    if (element instanceof SVGGraphicsElement && element.getScreenCTM()) {
      const matrix = element.getScreenCTM();
      return Math.sqrt(matrix.a * matrix.a + matrix.b * matrix.b);
    }
    if (element.offsetHeight > 0) {
      return element.getBoundingClientRect().height / element.offsetHeight;
    }

    return 1;
  }

  function measureTextBox(element) {
    const textRange = document.createRange();         // the text's own extent, not its block's full width
    textRange.selectNodeContents(element);

    return textRange.getBoundingClientRect();
  }

  function registerMover(moverId, element, ownTextIds = []) {
    moverRegistry.set(moverId, {element, ownTextIds, shownShares: null});
  }

  // The part of a mover's box its picture shows, as shares of the box's width and height ({left, top, right, bottom}).
  function setShownShares(moverId, shownShares) {
    moverRegistry.get(moverId).shownShares = shownShares;
  }

  function addLayoutMoment(animationIndex, timeSeconds) {
    layoutMomentList.push({animation: animationIndex, time: timeSeconds});
  }

  function listLayoutMoments() {
    return layoutMomentList;
  }

  // The second a still picture of an animation is taken at, for an animation whose thing leaves again before its end (a box that goes
  // back on its shelf, a packet that arrives): the page names the second where most of it is there. Any other animation is shown at its end.
  const animationMomentDict = new Map();

  function setAnimationMoment(animationIndex, timeSeconds) {
    animationMomentDict.set(animationIndex, timeSeconds);
  }

  function findAnimationMoment(animationIndex, endSeconds) {
    return Math.min(animationMomentDict.get(animationIndex) ?? endSeconds, endSeconds);
  }

  // The second the layout of an animation is measured at, for an animation at whose end the page's camera is on its way: words pass the frame's
  // edge then, so the page names the last second its camera stood still. Any other animation is measured at the renderer's own second.
  const measureMomentDict = new Map();

  function setMeasureMoment(animationIndex, timeSeconds) {
    measureMomentDict.set(animationIndex, timeSeconds);
  }

  function findMeasureMoment(animationIndex, timeSeconds) {
    return Math.min(measureMomentDict.get(animationIndex) ?? timeSeconds, timeSeconds);
  }

  // The seconds a thing of the content stands on the picture only inside an animation (a period a race passes through): the studio goes there
  // while that thing's box is edited, since the animation's end shows another.
  const fieldMomentList = [];

  function addFieldMoment(field, animationIndex, timeSeconds) {
    fieldMomentList.push({field, animation: animationIndex, time: timeSeconds});
  }

  function listFieldMoments() {
    return fieldMomentList;
  }

  // Every visible moving object that covers a visible text other than its own label, at the current moment; measured
  // on what its picture shows, as a packet's name passing a laptop's clear margin was counted as crossing it.
  function findCrossings() {
    const crossingList = [];
    for (const [moverId, mover] of moverRegistry) {
      if (!isVisible(mover.element)) {
        continue;
      }
      const moverBox = measureShownBox(mover);
      for (const [textId, element] of textRegistry) {
        if (mover.ownTextIds.includes(textId) || !isVisible(element)) {
          continue;
        }
        const textBox = measureTextBox(element);
        const sharedWidth = Math.min(moverBox.right, textBox.right) - Math.max(moverBox.left, textBox.left);
        const sharedHeight = Math.min(moverBox.bottom, textBox.bottom) - Math.max(moverBox.top, textBox.top);
        const textArea = textBox.width * textBox.height;
        if (sharedWidth > 0 && sharedHeight > 0 && textArea > 0
            && (sharedWidth * sharedHeight) / textArea >= CROSSING_SHARE) {
          // where the words stand, so the repair can move the object or the words to a place that is free
          // and where the covering picture stands, so a repair sees a picture that never moves from one that passes
          crossingList.push({mover: moverId, text: textId, words: element.textContent.trim(),
                             textBox: [textBox.left, textBox.top, textBox.width, textBox.height].map(Math.round),
                             moverBox: [moverBox.left, moverBox.top, moverBox.right - moverBox.left,
                                        moverBox.bottom - moverBox.top].map(Math.round)});
        }
      }
    }

    return crossingList;
  }

  function round1(value) {
    return Math.round(value * 10) / 10;
  }

  // A number as the video's language writes it: Turkish and German write "399.045" and "12,5" where English writes
  // "399,045" and "12.5". `decimals` fixes how many decimals show; without it the value keeps its own, at most two.
  function formatNumber(value, decimals) {
    const options = decimals === undefined ? {maximumFractionDigits: 2}
                                           : {minimumFractionDigits: decimals, maximumFractionDigits: decimals};

    return Number(value).toLocaleString(document.documentElement.lang || "en", options);
  }

  // A person's words between their quotation marks. Arabic words run right to left, in upright letters between « and ».
  function writeQuote(element, words) {
    const bareWords = String(words).trim().replace(/^["“«]|["”»]$/g, "");
    const isArabic = /[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFC]/.test(bareWords);
    element.dir = isArabic ? "rtl" : "ltr";
    element.textContent = isArabic ? `«${bareWords}»` : `“${bareWords}”`;
    if (isArabic) {
      element.style.fontStyle = "normal";
    }
  }

  function isShown(element, stage) {
    // seen when neither it nor a parent up to the stage is transparent, hidden or not displayed
    for (let node = element; node && node !== stage; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.display === "none" || style.visibility === "hidden" || parseFloat(style.opacity) === 0) {
        return false;
      }
    }

    return true;
  }

  function findClipRect(element, stage) {
    // the screen box of the clip a parent cuts this element to (an SVG `clip-path="url(#id)"`), null when none: a
    // map's countries clipped to its box report the whole world's size, and measured whole they made the kit shrink
    // the map to a 300 px square
    for (let node = element; node && node !== stage; node = node.parentElement) {
      const match = /url\(["']?#([^"')]+)["']?\)/.exec(node.getAttribute ? node.getAttribute("clip-path") || "" : "");
      const shape = match ? document.getElementById(match[1])?.firstElementChild : null;
      const matrix = shape && node.getScreenCTM ? node.getScreenCTM() : null;
      if (shape && matrix) {
        const box = shape.getBBox();
        const corners = [[box.x, box.y], [box.x + box.width, box.y + box.height]]
          .map(([x, y]) => [matrix.a * x + matrix.c * y + matrix.e, matrix.b * x + matrix.d * y + matrix.f]);
        return {left: Math.min(corners[0][0], corners[1][0]), right: Math.max(corners[0][0], corners[1][0]),
                top: Math.min(corners[0][1], corners[1][1]), bottom: Math.max(corners[0][1], corners[1][1])};
      }
    }

    return null;
  }

  function findClippedChildRect(element, stage) {
    // the screen box of the clip one of this container's own children is cut to, null when none: a container holding a
    // clipped group (a corner map's frame round its clipped drawing) reports the whole unclipped drawing's box, and
    // measured whole it made the kit shrink the scene to fit what the clip cuts away
    for (const child of element.children) {
      if (child.hasAttribute("clip-path")) {
        const clip = findClipRect(child, stage);
        if (clip) {
          return clip;
        }
      }
    }

    return null;
  }

  function measureContentBox(stage, header) {
    // every drawn thing (an element with no element inside it: a shape, a word, a picture), as it stands at the
    // scene's end; the title is pinned and left out, and so is a backdrop the size of the frame. A container (a
    // frame-sized SVG layer) measured whole made every scene look as large as its frame, and nothing was fitted.
    let box = null;
    paintedRectList = [];
    for (const element of stage.querySelectorAll("*")) {
      if (element === header || header.contains(element)) {
        continue;
      }
      // a thing not seen at the scene's end is left out: a conveyor's items still waiting to arrive stand invisible at
      // the frame's corner, and measured they made the kit shrink the whole belt to a third of the screen
      if (!isShown(element, stage)) {
        continue;
      }
      if (element.closest("defs, clipPath, mask")) {
        continue;                                   // a clip's or a mask's own shape is never drawn
      }
      const whole = element.getBoundingClientRect();
      const isWholeFrame = whole.width >= 0.9 * frameWidth && whole.height >= 0.9 * frameHeight;
      const clip = findClipRect(element, stage) || (isWholeFrame ? null : findClippedChildRect(element, stage));
      const left = clip ? Math.max(whole.left, clip.left) : whole.left;
      const top = clip ? Math.max(whole.top, clip.top) : whole.top;
      const right = clip ? Math.min(whole.right, clip.right) : whole.right;
      const bottom = clip ? Math.min(whole.bottom, clip.bottom) : whole.bottom;
      const rect = {left, top, right, bottom, width: right - left, height: bottom - top};
      const isFrameSized = rect.width >= 0.9 * frameWidth && rect.height >= 0.9 * frameHeight;
      if (isFrameSized && element.children.length === 0) {
        // a canvas or a picture the size of the frame: what it draws cannot be measured from here, and it fills the
        // frame already; an isometric scene's canvas left out made only its labels measured, and the zoom pushed its
        // laptop and its server off the frame
        return null;
      }
      // a frame-sized container (an SVG layer) is left out, its shapes are measured; a smaller container counts, since
      // it may paint a panel: a terminal's window measured by its text lines only was zoomed off the frame
      if (isFrameSized || rect.width <= 0 || rect.height <= 0) {
        continue;
      }
      box = box === null ? {left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom}
                         : {left: Math.min(box.left, rect.left), top: Math.min(box.top, rect.top),
                            right: Math.max(box.right, rect.right), bottom: Math.max(box.bottom, rect.bottom)};
      // the parts that paint something (a shape, a word, a picture, a panel with a colour), for the fit that lets a
      // drawing reach down beside the presenter's circle
      paintedRectList.push(...listPaintedRects(element, rect));
    }

    return box;
  }

  function listPaintedRects(element, rect) {
    // the screen boxes of what `element` paints: the whole box of a shape, a word, a picture or a panel with a colour,
    // and only the four edges of a container that has just a border (a card's outline leaves its inside empty)
    const whole = {left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom};
    if (element.children.length === 0) {
      return [whole];
    }
    const style = getComputedStyle(element);
    if (style.backgroundColor !== "rgba(0, 0, 0, 0)" && style.backgroundColor !== "transparent") {
      return [whole];
    }
    const [top, right, bottom, left] = [style.borderTopWidth, style.borderRightWidth, style.borderBottomWidth,
                                        style.borderLeftWidth].map((width) => parseFloat(width) || 0);
    const edgeList = [];
    if (top > 0) edgeList.push({...whole, bottom: whole.top + top});
    if (bottom > 0) edgeList.push({...whole, top: whole.bottom - bottom});
    if (left > 0) edgeList.push({...whole, right: whole.left + left});
    if (right > 0) edgeList.push({...whole, left: whole.right - right});

    return edgeList;
  }

  // The most a drawing may be scaled by, centred in the whole content area (or pushed to its left or right side),
  // before one of its painted parts touches the presenter's circle (her box less its corners): a drawing whose lower
  // left stays empty reaches down beside her instead of stopping above her box. {zoom, shiftX, shiftY} or null.
  function findZoomBesideCircle(box, area, presenterBox, maxZoom, minZoom) {
    const circleX = (presenterBox.left + presenterBox.right) / 2;
    const circleY = (presenterBox.top + presenterBox.bottom) / 2;
    const radius = Math.min(presenterBox.right - presenterBox.left, presenterBox.bottom - presenterBox.top) / 2;
    const contentWidth = box.right - box.left;
    const contentHeight = box.bottom - box.top;
    const fullZoom = Math.min(area.width / contentWidth, area.height / contentHeight, maxZoom) / TALL_FIT_PADDING;
    const touchesCircle = (zoom, shiftX, shiftY) => paintedRectList.some((rect) => {
      const nearX = Math.min(Math.max(circleX, shiftX + zoom * rect.left), shiftX + zoom * rect.right);
      const nearY = Math.min(Math.max(circleY, shiftY + zoom * rect.top), shiftY + zoom * rect.bottom);

      return Math.hypot(nearX - circleX, nearY - circleY) < radius;
    });
    let best = null;
    for (let zoom = fullZoom; zoom >= minZoom; zoom -= 0.02) {
      const scaledWidth = zoom * contentWidth;
      const centreX = area.left + (area.width - scaledWidth) / 2 - zoom * box.left;
      const shiftY = area.top + (area.height - zoom * contentHeight) / 2 - zoom * box.top;
      const shiftXList = [centreX, area.right - scaledWidth - zoom * box.left, area.left - zoom * box.left];
      const shiftX = shiftXList.find((candidate) => !touchesCircle(zoom, candidate, shiftY));
      if (shiftX !== undefined) {
        best = {zoom, shiftX, shiftY};
        break;
      }
    }

    return best;
  }

  function listFreeAreas(area, presenterBox) {
    // The parts of the content area where content may stand: the whole area in a scene without a presenter, else the
    // area above, below, left and right of her box (the timeline's `presenterBox`), each that has room
    // (theme.py's list_free_areas).
    const box = presenterBox;
    if (!box || box.left >= area.right || box.right <= area.left || box.top >= area.bottom
        || box.bottom <= area.top) {
      return [area];
    }
    const sideList = [
      {left: area.left, right: area.right, top: area.top, bottom: Math.min(area.bottom, box.top)},
      {left: area.left, right: area.right, top: Math.max(area.top, box.bottom), bottom: area.bottom},
      {left: area.left, right: Math.min(area.right, box.left), top: area.top, bottom: area.bottom},
      {left: Math.max(area.left, box.right), right: area.right, top: area.top, bottom: area.bottom},
    ];

    return sideList.filter((side) => side.right > side.left && side.bottom > side.top);
  }

  // The largest part of the content area the presenter leaves free (the whole area without her), {left, top, right,
  // bottom}: a tall template lays its picture out there at a phone's size, as the fit only shrank a picture laid out
  // for the whole frame into the part above her.
  // `presenterBox` left out: the scene's own (the timeline's), for a kit that is not handed the timeline.
  // In a tall frame the first pass (the timeline's `layoutMode` "whole") returns the whole content area, centred on the
  // screen: the fit then brings the picture clear of her circle, so a picture whose lower left is clear (a funnel, a
  // belt) reaches down beside her instead of stopping above her box. The runner keeps that pass when the fit left the
  // picture at 85% of its laid-out size or more, and otherwise loads the page again in the mode "free part", which
  // lays the picture out in the part she leaves free at its own full size (page_kit.js `lastFit`).
  function findLargestFreeArea(presenterBox = scenePresenterBox) {
    const area = contentArea();
    if (area.isTall && sceneLayoutMode === WHOLE_LAYOUT_MODE && presenterBox) {
      usedWholeArea = true;
      return area;
    }
    const sideList = listFreeAreas(area, presenterBox);
    const measureSize = (side) => (side.right - side.left) * (side.bottom - side.top);

    return sideList.reduce((best, side) => (measureSize(side) > measureSize(best) ? side : best));
  }

  // The box round everything drawn at the scene's end and at the `momentList` (seconds), or null when nothing can be measured.
  function measureThroughout(stage, header, duration, momentList) {
    const endSecond = Math.max(0, duration - TAIL_FADE_SECONDS - 0.05);
    const rectList = [];
    let box = null;
    for (const second of [...momentList.filter((moment) => moment > 0 && moment < endSecond), endSecond]) {
      // `seek` runs the seek listeners too: a pie's arcs, drawn by one, were missing from a box measured on the timeline
      seek(second);
      const found = measureContentBox(stage, header);
      rectList.push(...paintedRectList);
      if (found !== null) {
        box = box === null ? found : {left: Math.min(box.left, found.left), top: Math.min(box.top, found.top),
                                      right: Math.max(box.right, found.right), bottom: Math.max(box.bottom, found.bottom)};
      }
    }
    seek(0);
    paintedRectList = rectList;

    return box;
  }

  function fitContentToArea(duration, presenterBox, momentList = []) {
    // Scale the template's content to fill the tall scene's content area: measured at the scene's end, moved into one
    // wrapper whose transform scales and shifts it; each element keeps its own place inside the wrapper, so the
    // template's tweens and the layout report (which reads screen boxes) stay right. With a presenter, in either
    // frame, the content goes into the free part beside her that shows it largest; a wide scene is only made
    // smaller, unless its template asks to grow (`growInWideFrame`).
    const stage = document.getElementById("stage");
    const header = stage.querySelector(".d2v-header");
    const box = measureThroughout(stage, header, duration, momentList);
    if (box === null) {
      return;
    }
    const area = contentArea();
    const areaList = listFreeAreas(area, presenterBox);
    const contentWidth = Math.max(box.right - box.left, 1);
    const contentHeight = Math.max(box.bottom - box.top, 1);
    const measureFill = (side) => Math.min((side.right - side.left) / contentWidth,
                                           (side.bottom - side.top) / contentHeight);
    const chosen = areaList.reduce((best, side) => (measureFill(side) > measureFill(best) ? side : best));
    const areaLeft = chosen.left;
    const areaTop = chosen.top;
    const areaWidth = chosen.right - chosen.left;
    const areaHeight = chosen.bottom - chosen.top;
    const maxZoom = area.isTall ? TALL_FIT_MAX_ZOOM : growsInWideFrame ? WIDE_FIT_MAX_ZOOM : 1;
    const zoom = Math.min(areaWidth / contentWidth, areaHeight / contentHeight, maxZoom) / TALL_FIT_PADDING;
    // content already inside the area at about its size is left as it is; content smaller than the area grows into
    // it, and content running over the route strip or the captions (a template's own tall layout made for a shorter
    // scene) is brought into it
    const isInsideArea = areaList.some((side) => box.left >= side.left - 1 && box.right <= side.right + 1
                                                 && box.top >= side.top - 1 && box.bottom <= side.bottom + 1);
    // a tall drawing beside a presenter may reach down past her box's top when its own parts keep clear of her circle
    const besideCircle = area.isTall && presenterBox && areaList.length > 0 && areaList[0] !== area
                         ? findZoomBesideCircle(box, area, presenterBox, maxZoom, zoom * BESIDE_CIRCLE_MIN_GAIN) : null;
    const isBesideCircleLarger = besideCircle !== null && besideCircle.zoom > zoom * BESIDE_CIRCLE_MIN_GAIN;
    // (a wide drawing with nobody beside it keeps its own place, also a little past the area, when it has no room to grow)
    const isWideAlone = !area.isTall && !presenterBox;
    const isLeftAsIs = !isBesideCircleLarger && (isInsideArea || isWideAlone) && (zoom <= TALL_FIT_MIN_ZOOM || maxZoom === 1);
    // content left at its size still hangs under a tall frame's title: it moves up to start TALL_HANG_MAX_PX under the
    // area's top (with a presenter the template's own place beside her stays)
    const hangMovePx = area.isTall && !presenterBox ? box.top - (areaTop + TALL_HANG_MAX_PX) : 0;
    if (isLeftAsIs && hangMovePx <= 0) {
      return;
    }
    const wrapper = document.createElement("div");
    wrapper.className = "d2v-fit";
    wrapper.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;transform-origin:0 0;";
    for (const child of [...stage.children]) {
      if (child !== header) {
        wrapper.appendChild(child);
      }
    }
    stage.appendChild(wrapper);
    // the content's centre goes to the area's centre, everything scaled from the frame's top left corner
    const shiftX = isLeftAsIs ? 0 : isBesideCircleLarger ? besideCircle.shiftX
                                        : areaLeft + areaWidth / 2 - zoom * (box.left + box.right) / 2;
    // a tall frame hangs the content under its title: the slack over and under it is not split evenly, the content
    // starts at most TALL_HANG_MAX_PX under the area's top, so title and drawing stand together as one picture
    const slackAbove = area.isTall ? Math.min((areaHeight - zoom * contentHeight) / 2, TALL_HANG_MAX_PX)
                                   : (areaHeight - zoom * contentHeight) / 2;
    const shiftY = isLeftAsIs ? -hangMovePx : isBesideCircleLarger ? besideCircle.shiftY
                                        : areaTop + Math.max(slackAbove, 0) - zoom * box.top;
    const appliedZoom = isLeftAsIs ? 1 : isBesideCircleLarger ? besideCircle.zoom : zoom;
    lastFit = {zoom: appliedZoom, isBesideCircle: isBesideCircleLarger};
    wrapper.style.transform = `translate(${shiftX}px, ${shiftY}px) scale(${appliedZoom})`;
    console.log(`d2v-fit box ${JSON.stringify(box)} zoom ${appliedZoom} shift ${shiftX} ${shiftY}`
                + `${isBesideCircleLarger ? ` beside her circle (the part above her gave ${zoom})` : ""}`);
  }

  const WORD_WEIGHTS = [400, 600, 700];     // the weights of Inter in page_kit.css

  async function loadScene(timeline, style) {
    document.documentElement.lang = timeline.language || "en";
    if (timeline.resolution) {
      [frameWidth, frameHeight] = timeline.resolution;
    }
    scenePresenterBox = timeline.presenterBox || null;
    scenePresenterFace = timeline.presenterFace || null;
    sceneCharacterFaces = timeline.characterFaces || null;
    sceneCaptionStrip = timeline.captionStrip;
    sceneLayoutMode = timeline.layoutMode || "";
    document.documentElement.style.setProperty("--frame-w", `${frameWidth}px`);
    document.documentElement.style.setProperty("--frame-h", `${frameHeight}px`);
    if (frameWidth < frameHeight * TALL_RATIO) {
      document.documentElement.style.setProperty("--header-top", `${TALL_HEADER_TOP_PX}px`);
      document.documentElement.style.setProperty("--content-side", `${TALL_CONTENT_SIDE_PX}px`);
      document.documentElement.style.setProperty("--content-top", `${contentArea().top}px`);
      document.documentElement.style.setProperty("--content-bottom", `${TALL_CONTENT_BOTTOM_MARGIN_PX}px`);
      // a title stands inside the side bands a phone's player cuts off, and ends before its right-hand column of buttons
      document.documentElement.style.setProperty("--header-max-width", `${frameWidth - 2 * TALL_CONTENT_SIDE_PX}px`);
      if (scenePresenterFace) {                      // the title wraps before her face
        document.documentElement.style.setProperty("--header-max-width",
                                                   `${scenePresenterFace.titleRight - TALL_CONTENT_SIDE_PX}px`);
      }
    }
    applyStyle(style);
    if (style.NAME === PIXEL_LOOK) {
      await document.fonts.load(`${PIXEL_HEADER_SIZE_PX}px "Press Start 2P"`);     // the title's own font loads only once its words are on the page
      if (timeline.data && timeline.data.arcade === undefined) {
        timeline.data.arcade = true;     // a tool with an arcade skin (square corners, black edges, hard shadows) draws it in this look, unless its scene says `arcade: false`
      }
    }
    // a font loads once its words are on the page, and a tool measures its words while it draws: without this it measured another font's letters
    await Promise.all(WORD_WEIGHTS.map((weight) => document.fonts.load(`${weight} 48px "Inter"`, `Aa0${JSON.stringify(timeline.data || {})}`)));
    await document.fonts.ready;
    const header = buildHeader(timeline.title, timeline.titleLine || "");
    if (timeline.titleLine) {      // the content starts under the line, never against it
      await document.fonts.ready;    // the title's own weights load only once its words are on the page
      const line = header.lastChild;                 // its box reaches lower than the title's own box
      titleLineContentTop = header.offsetTop + line.offsetTop + line.offsetHeight + CONTENT_GAP_UNDER_LINE_PX;
      document.documentElement.style.setProperty("--content-top", `${contentArea().top}px`);
    }
    noteList = [];
    isLiveView = timeline.isLiveView === true;
    masterTimeline = gsap.timeline({paused: true});
    masterTimeline.from(".d2v-header", {opacity: 0, y: -12, duration: 0.5}, 0);
    await buildScene({timeline, masterTimeline, kit: window.D2V});   // a layout engine may work asynchronously
    if ((frameWidth < frameHeight * TALL_RATIO || timeline.presenterBox || growsInWideFrame) && !keepsWholeFrame) {
      fitContentToArea(timeline.duration, timeline.presenterBox, fitsEveryAnimation ? timeline.animations.map((animation) => animation.end - 0.05) : []);
    }
    // the photos' credits in `timeline.data.credits` are never drawn: they go to the video's description (the owner:
    // "never write a credit on the screen"); a 686 px credit line over a photo had scenes refused
    sceneDuration = timeline.duration;
    if (fadesToBlack) {
      masterTimeline.set("body", {backgroundColor: "#000", backgroundImage: "none"}, sceneDuration - TAIL_FADE_SECONDS);
    }
    masterTimeline.to("#stage", {opacity: 0, duration: TAIL_FADE_SECONDS}, sceneDuration - TAIL_FADE_SECONDS);
    // and fades in over its first seconds: two scenes joined end to end pass through the background, never cutting in at
    // full light after the one before faded out (constitution rule 36: no picture starts abruptly)
    masterTimeline.fromTo("#stage", {opacity: 0}, {opacity: 1, duration: TAIL_FADE_SECONDS}, 0);
    masterTimeline.seek(0, false);

    return sceneDuration;
  }

  const seekListeners = [];               // functions of time that draw what a tween cannot (typed text)

  // The pen strokes a template's hand writes live, for the sound laid under the scene (the chalkboard's chalk):
  // [{begin, end, length, kind: "word" | "line", width}] in the scene's seconds, each stroke with its own pen-down and
  // pen-up. The runner writes them into the layout report; the template knows them from its own timeline, so no
  // recording of the page is needed. What a template shows before the scene starts is not in the list.
  let penStrokeList = [];

  function setPenStrokes(strokeList) {
    penStrokeList = strokeList;
  }

  // The brush strokes a template draws, for the sound laid under the scene (the brush's dry bristles on paper):
  // [{begin, end, kind: "circle" | "underline" | "note" | "paint", profile}] in the scene's seconds, `profile` the hand's speed along
  // the stroke (24 values, the fastest 1). The runner writes them into the layout report beside the pen strokes.
  let brushStrokeList = [];

  function setBrushStrokes(strokeList) {
    brushStrokeList = strokeList;
  }

  // [{id, box: [left, top, right, bottom], live}] every piece a chalkboard scene draws, those written live and those
  // already on the board at the first frame, in board pixels: the layout report's `drawnPieces`
  let drawnPieceList = [];

  function setDrawnPieces(pieceList) {
    drawnPieceList = pieceList;
  }

  function onSeek(listener) {
    seekListeners.push(listener);
  }

  // A listener may answer a promise (a recording moving to its frame): the seek then answers one too, and the runner
  // awaits it before it takes the frame's picture.
  function seek(timeSeconds) {
    masterTimeline.seek(timeSeconds, false);
    const waitList = seekListeners.map((listener) => listener(timeSeconds))
      .filter((answer) => answer && typeof answer.then === "function");

    return waitList.length ? Promise.all(waitList) : undefined;
  }

  // A name of two or more words on two lines, broken where the longer line is shortest; a name of one word stays as it is.
  function breakInTwo(text) {
    const wordList = text.split(" ");
    const lineList = wordList.slice(1).map((_, cut) => [wordList.slice(0, cut + 1).join(" "), wordList.slice(cut + 1).join(" ")]);
    const measure = (lines) => Math.max(...lines.map((line) => line.length));

    return lineList.length ? lineList.reduce((best, lines) => (measure(lines) < measure(best) ? lines : best)).join("\n") : text;
  }

  // A colour a tool's setting names: one of the look's names ("primary", "success", "danger" ...) or a colour of the
  // teacher's own, written #rrggbb. `fallback` stands for a setting left out or a name the look does not have.
  const OWN_COLOUR_PATTERN = /^#[0-9a-fA-F]{6}$/;

  function resolveColour(value, fallback) {
    if (typeof value !== "string" || value === "") {
      return fallback;
    }
    if (OWN_COLOUR_PATTERN.test(value)) {
      return value;
    }
    const variable = value === "danger" ? "--cross-out" : value === "accent" ? "--accent" : `--stroke-${value}`;
    const found = getComputedStyle(document.documentElement).getPropertyValue(variable).trim();

    return found || fallback;
  }

  // The ink that reads on a background: the darker of `inkList`'s colours on a light one, the lighter on a dark one. Colours are any
  // CSS colour; without `inkList` the choice is black or white, one of which stands out at least 4.5 to 1 from any colour. With
  // `enoughContrast` the first ink of the list that stands out that much is taken: white words stay white until they cannot be read.
  let inkProbe = null;

  function findInkOn(background, inkList = ["#000000", "#ffffff"], enoughContrast = Infinity) {
    inkProbe = inkProbe || Object.assign(document.createElement("canvas"), {width: 1, height: 1}).getContext("2d", {willReadFrequently: true});
    const context = inkProbe;
    const measureLight = (colour) => {
      context.clearRect(0, 0, 1, 1);
      context.fillStyle = colour;
      context.fillRect(0, 0, 1, 1);
      const [red, green, blue] = [...context.getImageData(0, 0, 1, 1).data].slice(0, 3).map((value) => {
        const share = value / 255;
        return share <= 0.03928 ? share / 12.92 : ((share + 0.055) / 1.055) ** 2.4;      // WCAG 2: relative luminance
      });
      return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
    };
    const ground = measureLight(background);
    const measureContrast = (colour) => {
      const light = measureLight(colour);
      return (Math.max(light, ground) + 0.05) / (Math.min(light, ground) + 0.05);
    };

    return inkList.find((colour) => measureContrast(colour) >= enoughContrast)
      ?? inkList.reduce((best, colour) => (measureContrast(colour) > measureContrast(best) ? colour : best));
  }
  // The ink for large words on a side's own colour: white, and dark where white cannot be read (WCAG 2: 3 to 1 for large words).
  const findSideInk = (background) => findInkOn(background, ["#ffffff", "#0f172a"], 3);

  // The text size a tool's `text_size` setting names, as one number every font size of the page is multiplied by
  // (`calc(26px * var(--text-scale, 1))`); the stage carries it, so the page's texts are measured with it.
  const TEXT_SCALES = {small: 0.85, normal: 1, large: 1.25};

  function applyTextScale(textSize) {
    const scale = TEXT_SCALES[textSize] ?? 1;
    document.getElementById("stage").style.setProperty("--text-scale", String(scale));

    return scale;
  }

  // How long an action takes and the gap between the parts it brings in one by one: the numbers the teacher gave the
  // event (`seconds`, `step`), else the value the page draws without them.
  function readEventSeconds(event, fallback) {
    return typeof event.seconds === "number" && event.seconds > 0 ? event.seconds : fallback;
  }

  // A photo that fills the frame is drawn at least this many screen pixels per photo pixel at most: past it the photo
  // turns soft. A photo that needs more is refused, so the scene takes another photo (constitution rule 4).
  const MAX_FILL_SCALE = 2.0;

  // The scale at which a photo of `photoWidth` x `photoHeight` covers the whole `areaWidth` x `areaHeight` with no empty
  // band, and never a copy of itself around it. Throws when that scale is over `maxScale`, naming the photo `name`; a page
  // that shows a film clip gives the clip's own limit.
  function findCoverScale(photoWidth, photoHeight, areaWidth, areaHeight, name, maxScale = MAX_FILL_SCALE) {
    const scale = Math.max(areaWidth / photoWidth, areaHeight / photoHeight);
    if (scale > maxScale) {
      throw new Error(`${name} is ${photoWidth} x ${photoHeight}, too small to fill the ${areaWidth} x ${areaHeight} frame and stay sharp: it would be `
                      + `enlarged ${scale.toFixed(2)} times, at most ${maxScale}. Choose a photo of at least ${Math.ceil(areaWidth / maxScale)} x `
                      + `${Math.ceil(areaHeight / maxScale)}, or show it in a frame of the film reel.`);
    }

    return scale;
  }

  const PRINT_PIXEL_SIZE = 1.25;          // a photo shown as a print is drawn at most this many screen pixels per photo pixel, so it stays sharp
  const PRINT_MARGIN_PX = 60;             // a print keeps this far from a wide frame's edges, its paper edge included
  const PRINT_EDGE_PX = 16;               // the light paper edge round a print, as memorial_photo's
  const PRINT_EDGE_RGB = "236, 232, 223";

  // The part of the frame a photo of `photoWidth` x `photoHeight` covers: the whole frame, or, for a photo that would be enlarged past
  // MAX_FILL_SCALE for it, a print of its own shape in the middle, as large as it stays sharp ({left, top, width, height, isPrint}). `growth` is
  // how much larger than covering that part the tool draws the photo at most. A print is said to the person who makes the video.
  // `printReason` is given for a photo that is large enough and stands whole all the same, with why (a head taller than a wide frame).
  function findPhotoPart(photoWidth, photoHeight, growth = 1, printReason = "") {
    if (printReason === "" && Math.max(frameWidth / photoWidth, frameHeight / photoHeight) <= MAX_FILL_SCALE) {
      return {left: 0, top: 0, width: frameWidth, height: frameHeight, isPrint: false};
    }
    const area = contentArea();
    const room = area.isTall ? area : {left: PRINT_MARGIN_PX, top: PRINT_MARGIN_PX, width: frameWidth - 2 * PRINT_MARGIN_PX, height: frameHeight - 2 * PRINT_MARGIN_PX};
    const scale = Math.min(PRINT_PIXEL_SIZE / growth, room.width / photoWidth, room.height / photoHeight);
    const width = photoWidth * scale;
    const height = photoHeight * scale;
    sayNote(printReason || `This photo is ${photoWidth} x ${photoHeight} pixels, too small to fill the picture and stay sharp, so it stands in a frame. `
            + `A photo of at least ${Math.ceil(frameWidth / MAX_FILL_SCALE)} x ${Math.ceil(frameHeight / MAX_FILL_SCALE)} pixels fills it.`);

    return {left: room.left + (room.width - width) / 2, top: room.top + (room.height - height) / 2, width, height, isPrint: true};
  }

  // The paper edge round a print at `rect` ({left, top, width, height}) on a canvas, `share` of it (0 none, 1 all).
  function drawPrintEdge(context, rect, share = 1) {
    const edge = PRINT_EDGE_PX * share;
    context.fillStyle = `rgba(${PRINT_EDGE_RGB}, ${share})`;
    context.fillRect(rect.left - edge, rect.top - edge, rect.width + 2 * edge, rect.height + 2 * edge);
  }

  // A line for the person who makes the video, never drawn in it: the Studio shows it under the picture.
  let noteList = [];

  function sayNote(text) {
    noteList = [...noteList.filter((note) => note !== text), text];
  }

  // A name the page cannot draw. In the Studio's live view the person is still typing it: `note` says so under the picture and the page draws on
  // without it. Everywhere else the page stops with `reason`, so no video is made with a part missing.
  let isLiveView = false;

  function leaveOutUnknown(note, reason) {
    if (!isLiveView) {
      throw new Error(reason);
    }
    sayNote(note);
  }

  // An event that names several parts brings them in one after the other, and the last one is in at most
  // ARRIVAL_WINDOW_SECONDS after the first: a sentence that names four cards shows all four while it is spoken, never the
  // last one two seconds after its words. A `step` the teacher gave is kept as given.
  const ARRIVAL_WINDOW_SECONDS = 0.6;

  function readEventStep(event, fallback) {
    if (typeof event.step === "number" && event.step >= 0) {
      return event.step;
    }
    const partCount = Array.isArray(event.targets) ? event.targets.length : 0;
    if (typeof fallback !== "number" || partCount < 2) {
      return fallback;
    }

    return Math.min(fallback, ARRIVAL_WINDOW_SECONDS / (partCount - 1));
  }

  // A camera over a scene's picture: it zooms in on the step being shown, moves to each next block while staying
  // zoomed, and zooms out at the end to show the whole picture, then holds a moment before the scene fades. Made after the
  // template built its parts (they all move into one wrapper that the camera moves and scales); the title stays put, and
  // the wrapper is clipped under it. `bounds` is the box of all the content, {left, top, right, bottom}.
  const CAMERA_MOVE_SECONDS = 0.9;
  const CAMERA_OUT_SECONDS = 1.0;
  const CAMERA_HOLD_SECONDS = 1.6;         // the whole picture stays this long after the zoom out, before the fade
  const CAMERA_LEAST_HOLD_SECONDS = 0.4;   // and in a scene too short for that at least this long, so it is whole when the last words end
  const CAMERA_LEAST_OUT_SECONDS = 0.3;
  const CAMERA_MAX_FILL = 0.9;             // what is looked at fills at most this much of the area

  const WHOLE_BOX_PAD_PX = 40;             // a view that keeps its boxes whole leaves this much round the boxes it looks at (a glow, a lifted card, the arrow into a card)
  const WHOLE_BOX_TOLERANCE_PX = 1;

  // `options.clipToArea`: the view also ends at the content area's left and right sides, so a box beyond them is never
  // seen in part at the frame's edge.
  function createCamera(masterTimeline, bounds, maxZoom, options = {}) {
    const stage = document.getElementById("stage");
    const header = stage.querySelector(".d2v-header");
    const area = contentArea();
    const view = document.createElement("div");
    view.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;";
    const clipSide = options.clipToArea ? area.left : 0;
    view.style.clipPath = `inset(${Math.max(0, area.top - 8)}px ${clipSide}px 0 ${clipSide}px)`;
    view.dataset.clipTop = String(Math.max(0, area.top - 8));     // the layout measure leaves out what this clip hides
    const inner = document.createElement("div");
    inner.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;transform-origin:0 0;";
    for (const child of [...stage.children]) {
      if (child !== header) {
        inner.appendChild(child);
      }
    }
    view.appendChild(inner);
    stage.appendChild(view);
    let state = {x: 0, y: 0, scale: 1};
    let lastAt = -1;
    const clampAxis = (wanted, areaLow, areaHigh, zoom, low, high) => {
      const span = zoom * (high - low);
      if (span <= areaHigh - areaLow) {
        return (areaLow + areaHigh) / 2 - zoom * (low + high) / 2;
      }
      return Math.min(areaLow - zoom * low, Math.max(areaHigh - zoom * high, wanted));
    };
    const moveTo = (next, at, seconds) => {
      masterTimeline.fromTo(inner, {x: state.x, y: state.y, scale: state.scale},
                            {x: next.x, y: next.y, scale: next.scale, duration: seconds, ease: "power2.inOut", immediateRender: false}, at);
      state = next;
      lastAt = Math.max(lastAt, at + seconds);
    };

    const unionOf = (boxList) => ({left: Math.min(...boxList.map((one) => one.left)), top: Math.min(...boxList.map((one) => one.top)),
                                   right: Math.max(...boxList.map((one) => one.right)), bottom: Math.max(...boxList.map((one) => one.bottom))});
    // the view that has `box` in the middle of the area and fills `fitWidth` x `fitHeight` of it as far as the zoom limit allows;
    // it never goes past `limits`, and a `limits` box that fits inside the area stands in the middle of it
    const viewOf = (box, fitWidth, fitHeight, limits) => {
      const zoom = Math.max(1, Math.min(maxZoom, fitWidth / (box.right - box.left), fitHeight / (box.bottom - box.top)));
      const centreX = (box.left + box.right) / 2;
      const centreY = (box.top + box.bottom) / 2;

      return {scale: zoom,
              x: clampAxis(area.left + area.width / 2 - zoom * centreX, area.left, area.right, zoom, limits.left, limits.right),
              y: clampAxis(area.top + area.height / 2 - zoom * centreY, area.top, area.bottom, zoom, limits.top, limits.bottom)};
    };
    // is `one` in the view's area in part: some of it shows and some does not
    const isShownInPart = (one, shown) => {
      const left = (area.left - shown.x) / shown.scale;
      const right = (area.right - shown.x) / shown.scale;
      const top = (area.top - shown.y) / shown.scale;
      const bottom = (area.bottom - shown.y) / shown.scale;
      const isTouching = one.right > left + WHOLE_BOX_TOLERANCE_PX && one.left < right - WHOLE_BOX_TOLERANCE_PX
                         && one.bottom > top + WHOLE_BOX_TOLERANCE_PX && one.top < bottom - WHOLE_BOX_TOLERANCE_PX;
      const isInside = one.left >= left - WHOLE_BOX_TOLERANCE_PX && one.right <= right + WHOLE_BOX_TOLERANCE_PX
                       && one.top >= top - WHOLE_BOX_TOLERANCE_PX && one.bottom <= bottom + WHOLE_BOX_TOLERANCE_PX;

      return isTouching && !isInside;
    };

    return {
      layer: inner,                       // parts a template adds after the camera was made go in here, to move with it
      // look at the boxes ({left, top, right, bottom}) from `at`: they fill the area as far as the zoom limit allows.
      // `wholeBoxList` (every box of the picture) keeps the view from ever showing a box in part: a box the view would cut
      // is looked at too, one after another, and the view zooms out as far as that needs.
      // `limitBox` (the camera's own bounds when left out) is the box the view stays inside: a template whose parts come in one
      // by one gives the box of the parts shown so far, so the view never opens onto the empty room of parts still to come.
      focus(boxList, at, seconds = CAMERA_MOVE_SECONDS, wholeBoxList = [], limitBox = bounds) {
        let box = unionOf(boxList);
        let next;
        if (wholeBoxList.length === 0) {
          next = viewOf(box, CAMERA_MAX_FILL * area.width, CAMERA_MAX_FILL * area.height, limitBox);
        } else {
          next = viewOf(box, area.width - 2 * WHOLE_BOX_PAD_PX, area.height - 2 * WHOLE_BOX_PAD_PX, limitBox);
          for (let round = 0; round < wholeBoxList.length; round += 1) {
            const cut = wholeBoxList.find((one) => isShownInPart(one, next));
            if (!cut) {
              break;
            }
            box = unionOf([box, cut]);
            next = viewOf(box, area.width - 2 * WHOLE_BOX_PAD_PX, area.height - 2 * WHOLE_BOX_PAD_PX, limitBox);
          }
        }
        moveTo(next, Math.max(at, lastAt), seconds);
      },
      // zoom out to the whole picture so that it is seen for CAMERA_HOLD_SECONDS before the scene's fade
      // (a short last animation leaves less time: the zoom out then starts sooner and goes faster, so the scene never ends on a cut picture)
      finish(sceneSeconds) {
        const wantedAt = Math.max(lastAt + 0.4, sceneSeconds - TAIL_FADE_SECONDS - CAMERA_HOLD_SECONDS - CAMERA_OUT_SECONDS);
        const latestEnd = sceneSeconds - TAIL_FADE_SECONDS - CAMERA_LEAST_HOLD_SECONDS;
        const at = Math.min(wantedAt, Math.max(lastAt, latestEnd - CAMERA_OUT_SECONDS));
        moveTo({x: 0, y: 0, scale: 1}, at, Math.min(CAMERA_OUT_SECONDS, Math.max(CAMERA_LEAST_OUT_SECONDS, latestEnd - at)));
      },
    };
  }

  // A number from a text, the same every time (xmur3): the seed of a random source named by words.
  function hashText(text) {
    let hash = 1779033703 ^ text.length;
    for (let index = 0; index < text.length; index++) {
      hash = Math.imul(hash ^ text.charCodeAt(index), 3432918353);
      hash = (hash << 13) | (hash >>> 19);
    }
    hash = Math.imul(hash ^ (hash >>> 16), 2246822507);
    hash = Math.imul(hash ^ (hash >>> 13), 3266489909);

    return (hash ^ (hash >>> 16)) >>> 0;
  }

  // The one random source of every page (mulberry32): the same seed gives the same numbers on every render, so a frame
  // depends only on its time and the seed. A page never calls Math.random or reads the clock. The seed is a number, or
  // words that name the place it is used (`dust:${videoSeed}:${scene}`).
  function makeRandom(seed) {
    let state = typeof seed === "string" ? hashText(seed) : seed >>> 0;

    return function nextRandom() {
      state = (state + 0x6d2b79f5) >>> 0;
      let mixed = state;
      mixed = Math.imul(mixed ^ (mixed >>> 15), mixed | 1);
      mixed ^= mixed + Math.imul(mixed ^ (mixed >>> 7), mixed | 61);

      return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
    };
  }

  window.D2V = {
    DEFAULT_EVENT_SECONDS,
    hashText,
    makeRandom,
    createCamera,
    resolveColour,
    breakInTwo,
    findInkOn,
    findSideInk,
    applyTextScale,
    readEventSeconds,
    MAX_FILL_SCALE,
    findCoverScale,
    findPhotoPart,
    drawPrintEdge,
    sayNote,
    leaveOutUnknown,
    listNotes() { return noteList; },
    readEventStep,
    defineTemplate(templateBuilder) { buildScene = templateBuilder; },
    frame() { return {width: frameWidth, height: frameHeight}; },
    contentArea,
    keepWholeFrame,
    growInWideFrame,
    fitEveryAnimation,
    fadeToBlack,
    findFilmBand,
    listFreeAreas,
    findLargestFreeArea,
    // what the runner reads after the first pass: whether the template laid itself out on the whole area, the zoom the
    // fit then applied (null when it applied none) and whether that fit reached down beside her circle
    readLastFit() {
      return {usedWholeArea, zoom: lastFit ? lastFit.zoom : null, isBesideCircle: lastFit ? lastFit.isBesideCircle : false};
    },
    registerText,
    markField,
    markGround,
    makeMarkLayer,
    makeLineGrip,
    writeLifeYears,
    fitLine,
    onDrag,
    readDrag,
    drawDrag,
    holdView,
    readHeldView,
    onTap,
    readTap,
    readTapHint,
    setEmptyPlace,
    readEmptyPlace,
    movePhotoPlace,
    findDrawingPoint,
    findTurn,
    findPullStep,
    findAmountAt,
    findStoreStep,
    roundToStep,
    findLastEvent,
    findSpokenWordMoments,
    canDrag() { return dragHandler !== null; },
    setDragFilter,
    readArrowPull,
    canDragField,
    setNewPlaceField,
    makesNewPlace,
    registerMover,
    setShownShares,
    setEffectBoxProvider,
    setFaceBoxProvider,
    placeFaceBoxes,
    registerFilm,
    checkRecordingStart,
    isFilmShapeOff,
    buildFilmBackdrop,
    addLayoutMoment,
    listLayoutMoments,
    setAnimationMoment,
    findAnimationMoment,
    setMeasureMoment,
    findMeasureMoment,
    addFieldMoment,
    listFieldMoments,
    findCrossings,
    formatNumber,
    writeQuote,
    findEventStart,
    findEventPath,
    findEventSpan,
    loadScene,
    onSeek,
    setPenStrokes,
    listPenStrokes() { return penStrokeList; },
    setBrushStrokes,
    listBrushStrokes() { return brushStrokeList; },
    setDrawnPieces,
    listDrawnPieces() { return drawnPieceList; },
    seek,
    measureLayout,
    listShownTexts,
  };
})();
