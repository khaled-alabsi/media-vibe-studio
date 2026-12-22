// Draws a graph of boxes and arrows for the flowchart and state-machine templates: ELK lays it out, SVG draws the
// shapes and arrows (hand-drawn with Rough.js in the whiteboard, chalkboard and blueprint looks), and HTML holds the
// labels so the layout report measures real text. Every part starts hidden; the template's events reveal it.
// Needs gsap, elk.bundled.js, rough.js and page_kit.js loaded first.

(function () {
  const CONTENT_LEFT = 99;                 // the content region of page_kit.css: 99 px in from each side,
  const CONTENT_TOP = 142;                 // 142 px down, and 115 px up from the bottom edge
  const CONTENT_BOTTOM_MARGIN = 115;
  const TALL_RATIO = 1.3;                  // a frame narrower than 1.3 : 1 is tall: the graph runs top to bottom there

  function contentBox() {
    // the content area page_kit.js sets: in a tall frame it lies between the route strip and the captions, and beside
    // a presenter it is the largest part she leaves free (laid out under her, the kit shrank the graph above her and
    // its words stood 18 to 28 px high)
    if (isTallFrame()) {
      const free = window.D2V.findLargestFreeArea();
      return {left: free.left, top: free.top, width: free.right - free.left, height: free.bottom - free.top};
    }
    const {width, height} = window.D2V.frame();
    const css = getComputedStyle(document.documentElement);
    const top = parseFloat(css.getPropertyValue("--content-top")) || CONTENT_TOP;
    const bottomMargin = parseFloat(css.getPropertyValue("--content-bottom")) || CONTENT_BOTTOM_MARGIN;

    return {left: CONTENT_LEFT, top, width: width - 2 * CONTENT_LEFT, height: height - top - bottomMargin};
  }

  function isTallFrame() {
    const {width, height} = window.D2V.frame();

    return width / height < TALL_RATIO;
  }
  const WIDE_LAYER_GAP_PX = 90;            // the space between two layers of a graph
  const WIDE_LAYER_GAP_STEPS_PX = [WIDE_LAYER_GAP_PX, 65, 40];   // a graph too wide for its area is tried at each, widest first
  const TALL_LAYER_GAP_PX = 56;            // a tall frame's first layout, before its layers are spread down it
  // the layers of a tall frame are spread at most this far apart: at 360 a walk's two layers, at phone-size words,
  // stopped 160 px above its queue and the screen showed two separate pictures
  const MAX_TALL_LAYER_GAP_PX = 600;
  const MIN_SCALE = 0.6;                   // below this the labels get too small to read in a video
  // a tall frame's small graph is drawn at most this much larger: at 1.8 a chain of three states filled half the free
  // part's width
  const MAX_TALL_SCALE = 2.4;
  const MIN_TALL_WORD_PX = 40;             // side by side in a tall frame, a smaller word is hard to read on a phone
  const SIDEWAYS_NARROW_GAP_PX = 24;       // there the narrowest space tried between two layers: an arrow's name widens it
  const SIDEWAYS_BOXES = {minNodeWidth: 160, paddingX: 18};      // and boxes that hold their words closely
  // the words' sizes: a node label as theme.py LABEL_SIZE at Manim's size, an edge label as theme.py SMALL_SIZE; a
  // tall frame lays the graph out with words a phone reads, and with the wide sizes only when a graph that large
  // would not fit at all
  // would not fit at all; `minNodeWidth` is a box's least width (tall: a chain of three short states filled 40% of
  // the free part's width)
  const WIDE_FONTS = {label: 34, edgeLabel: 29, minNodeWidth: 160};
  const TALL_FONTS = {label: 48, edgeLabel: 47, minNodeWidth: 300};   // a drawing fitted 4% smaller keeps an arrow's name at 44
  const NODE_PADDING_X = 34;
  const NODE_PADDING_Y = 22;
  const ROUGH_SEED = 7;                    // a fixed seed draws the same wobble in every frame and every render
  // what a tool's `look` settings mean in numbers: the space between the layers and the neighbours, the room a box has
  // round its words, a line's width, the travelling dot's radius (a flowchart's and a state machine's page read them
  // through `readLook`; the pages that name none draw as they always did)
  const SPACING_FACTORS = {tight: 0.6, normal: 1, roomy: 1.5};
  const BOX_FACTORS = {small: 0.75, normal: 1, large: 1.35};
  const LINE_WIDTHS_PX = {thin: 2, normal: 3, thick: 5};
  const DOT_RADII_PX = {small: 9, normal: 14, large: 22};
  const DASH_LENGTHS = [4, 3];             // a dashed line: a dash and a gap, in line widths
  const START_MARK_PREFIX = "__start:";    // the id of the small box the layout keeps for a state's start mark
  const START_MARK_BOX_PX = 24;
  const END_RING_GAP_PX = 8;               // the inner border of an end state lies this far inside the outer one

  // The kit's own words for what a flowchart's or a state machine's data names under `text_size` and `look`.
  function readLook(contractData) {
    const look = contractData.look || {};

    return {textScale: window.D2V.applyTextScale(contractData.text_size ?? "normal"),
            directed: look.directed !== false,
            lineWidth: LINE_WIDTHS_PX[look.line_width || "normal"] || 3,
            litColour: look.lit_colour,
            glow: look.glow !== false,
            dotColour: look.dot_colour,
            dotRadius: DOT_RADII_PX[look.dot_size || "normal"] || 14,
            handDrawn: look.hand_drawn || "follow",
            spacingFactor: SPACING_FACTORS[look.spacing || "normal"] || 1,
            boxFactor: BOX_FACTORS[look.box_size || "normal"] || 1,
            isFilled: (look.boxes || "outlined") === "filled"};
  }

  // a filled box: its own colour laid over the box at this share, and an arrow's bends rounded by this radius (px at
  // scale 1); outlined boxes on the dark ground with sharp bends read as "very primitive" to the owner
  const FILLED_BOX_TINT = 0.24;
  const FILLED_BEND_RADIUS_PX = 18;

  // Give me an arrow's path with each bend rounded: a quadratic curve through the corner, at most half of either side.
  function roundBends(scaledPointList, radius) {
    let pathData = `M ${scaledPointList[0][0]} ${scaledPointList[0][1]}`;
    for (let index = 1; index < scaledPointList.length - 1; index += 1) {
      const [before, corner, after] = [scaledPointList[index - 1], scaledPointList[index], scaledPointList[index + 1]];
      const inLength = Math.hypot(corner[0] - before[0], corner[1] - before[1]);
      const outLength = Math.hypot(after[0] - corner[0], after[1] - corner[1]);
      const cut = Math.min(radius, inLength / 2, outLength / 2);
      const entry = inLength ? [corner[0] - (corner[0] - before[0]) * cut / inLength, corner[1] - (corner[1] - before[1]) * cut / inLength] : corner;
      const exit = outLength ? [corner[0] + (after[0] - corner[0]) * cut / outLength, corner[1] + (after[1] - corner[1]) * cut / outLength] : corner;
      pathData += ` L ${entry[0]} ${entry[1]} Q ${corner[0]} ${corner[1]} ${exit[0]} ${exit[1]}`;
    }
    const last = scaledPointList[scaledPointList.length - 1];

    return `${pathData} L ${last[0]} ${last[1]}`;
  }

  function measureLabel(text, fontPx) {
    const probe = document.createElement("div");
    probe.className = "graph-label";
    probe.style.cssText = `position:absolute;visibility:hidden;font-size:${fontPx}px;white-space:pre;`;
    probe.textContent = text;
    document.body.appendChild(probe);
    const size = {width: probe.offsetWidth, height: probe.offsetHeight};
    probe.remove();

    return size;
  }

  // `boxFactor`: a template's `box_size` (0.75, 1 or 1.35) scales the room round the words and the box's least size
  function calculateNodeSize(node, fonts, boxFactor = 1) {
    const label = measureLabel(node.label, fonts.label);
    let width = label.width + 2 * (fonts.paddingX ?? NODE_PADDING_X) * boxFactor;
    let height = label.height + 2 * NODE_PADDING_Y * boxFactor;
    if (node.shape === "decision") {      // a diamond needs room around the text at its corners
      width = width * 1.5;
      height = height * 1.7;
    }
    if (node.shape === "start" || node.shape === "end") {
      width = Math.max(width, height * 2);
    }

    return {width: Math.max(width, fonts.minNodeWidth * boxFactor), height: Math.max(height, 84 * boxFactor)};
  }

  // `area`: the part of the frame the graph will be drawn in ({left, top, width, height}, as drawGraph takes it), the
  // content region by default; a tall graph's layers are spread to its shape (spread for the whole free part, a walk's
  // graph drawn above its queue left an empty band between the two)
  async function layoutGraph(data, area) {
    if (!isTallFrame()) {
      return layoutWideGraph(data, area || contentBox());
    }
    const box = area || contentBox();
    // a template that offers the direction (`data.holdDirection`) draws "right" in a tall frame too, when the chart is
    // readable that way; a chart too wide for it falls back to top to bottom below
    if (data.holdDirection && data.direction === "right") {
      const sideways = await layoutSidewaysInTallFrame(data, box);
      if (sideways) {
        return sideways;
      }
    }
    const downData = {...data, holdDirection: false};
    const tallLayout = await layoutTallGraph(downData, TALL_FONTS, box);
    const isTooLarge = Math.min(box.width / tallLayout.width, box.height / tallLayout.height) < MIN_SCALE;

    return isTooLarge ? layoutTallGraph(downData, WIDE_FONTS, box) : tallLayout;
  }

  // A wide frame draws the graph the way the data says, with the space between layers narrowed step by step while the
  // graph is shrunk to fit (a chain of five boxes told left to right is a strip 2151 px wide in a 1722 px area: at
  // 90 px between layers it is drawn at 80%, at 40 px at 91%; the arrows stay long enough to show their heads).
  // Wrapping the strip into rows with ELK was tried: its return arrows cross the boxes of the other rows.
  async function layoutWideGraph(data, box) {
    let best = null;
    // a template's `spacing` (`data.spacingFactor`: 0.6, 1 or 1.5) scales the first, widest gap; the narrower steps that
    // follow are still tried when the graph is too wide for its area
    const widest = WIDE_LAYER_GAP_PX * (data.spacingFactor || 1);
    const stepList = [widest, ...WIDE_LAYER_GAP_STEPS_PX.filter((step) => step < widest)];
    for (const layerGap of stepList) {
      const layout = await layoutGraphWithLayerGap(data, layerGap, WIDE_FONTS);
      if (findScale(layout, box) >= 1) {
        return layout;
      }
      best = layout;                         // the last step is the narrowest, so the largest drawing
    }

    return best;
  }

  // A graph told left to right in a tall frame: tried with the tall frame's words and with the wide ones, each with the
  // space between layers narrowed step by step; the layout whose smallest words come out largest on the screen wins, as
  // long as they are ones a phone reads. A chain of three short boxes fits so; ten boxes do not, and the answer is null
  // (the caller then draws top to bottom).
  async function layoutSidewaysInTallFrame(data, box) {
    const widest = WIDE_LAYER_GAP_PX * (data.spacingFactor || 1);
    const gapList = [widest, ...WIDE_LAYER_GAP_STEPS_PX.filter((step) => step < widest), SIDEWAYS_NARROW_GAP_PX];
    let best = null;
    // the tall least box widths are for a chain running down the frame; side by side they would push the chart out, so
    // here a box is as wide as its words ask
    const sidewaysData = {...data, tallMinNodeWidth: 0};
    const hasEdgeWords = data.edges.some((edge) => edge.label);
    for (const fonts of [TALL_FONTS, WIDE_FONTS]) {
      for (const layerGap of gapList) {
        const layout = await layoutGraphWithLayerGap(sidewaysData, layerGap, {...fonts, ...SIDEWAYS_BOXES});
        const scale = findScale(layout, box);
        const wordPx = Math.min(layout.fonts.label, hasEdgeWords ? layout.fonts.edgeLabel : layout.fonts.label) * scale;
        if (wordPx >= MIN_TALL_WORD_PX && (!best || wordPx > best.wordPx + 0.5)) {
          best = {layout, wordPx};
        }
      }
    }

    return best ? best.layout : null;
  }

  // the scale a layout is drawn at in an area: as large as the area lets it, a small graph larger in a tall frame
  // (`data.maxWideScale`: in a wide frame too, for a tool whose graph has a part of the frame to itself)
  function findScale(layout, box, data = {}) {
    const maxScale = isTallFrame() ? MAX_TALL_SCALE : data.maxWideScale || 1;

    return Math.min(maxScale, box.width / layout.width, box.height / layout.height);
  }

  async function layoutTallGraph(data, fonts, box) {
    const first = await layoutGraphWithLayerGap(data, TALL_LAYER_GAP_PX, fonts);
    // a tall frame: the layers stack down the screen, spaced until the graph is as tall for its width as the content
    // area; at a fixed 56 px a three-layer flowchart was a wide strip filling a third of a 1920 px screen
    const wantedHeight = first.width * box.height / box.width;
    const layerCount = new Set(first.children.map((child) => Math.round(child.y))).size;
    if (layerCount < 2 || first.height >= wantedHeight * 0.9) {
      return first;
    }
    const gap = Math.min(MAX_TALL_LAYER_GAP_PX,
                         TALL_LAYER_GAP_PX + (wantedHeight - first.height) / (layerCount - 1));
    const second = await layoutGraphWithLayerGap(data, gap, fonts);
    // wider gaps can reroute the arrows and widen the graph; a graph taller than the area's shape is then scaled
    // down by its height, and its words shrank: the overshoot is taken back from the gaps once
    const secondWanted = second.width * box.height / box.width;
    if (second.height <= secondWanted) {
      return second;
    }
    const smallerGap = Math.max(TALL_LAYER_GAP_PX, gap - (second.height - secondWanted) / (layerCount - 1));

    return layoutGraphWithLayerGap(data, smallerGap, fonts);
  }

  // ELK's layout of the graph, with the word sizes it was measured at (`fonts`), which drawGraph draws them at.
  async function layoutGraphWithLayerGap(data, layerGap, baseFonts) {
    const elk = new ELK();
    // a template's `text_size` (`data.textScale`: 0.85, 1 or 1.25) enlarges or shrinks the words; the boxes follow them
    const textScale = data.textScale || 1;
    const fonts = {...baseFonts, label: baseFonts.label * textScale, edgeLabel: baseFonts.edgeLabel * textScale};
    const direction = data.direction === "right" && (!isTallFrame() || data.holdDirection) ? "RIGHT" : "DOWN";
    // The scene's data can come from another window (the studio's live view hands it over from the page around this
    // one), and ELK's code does not recognise another window's arrays: it lays nothing out and answers a graph 0 px
    // wide. `Array.from` makes each list in this window.
    // `data.firstNodeId`: the box the chart is read from; the layout starts there, so an arrow back to it is drawn as an arrow back
    const nodeList = Array.from(data.nodes).sort((one, other) => Number(other.id === data.firstNodeId) - Number(one.id === data.firstNodeId));
    const edgeList = Array.from(data.edges);
    // a state that starts the machine (`kind: "start"`) keeps a small box of its own in the layout, with an arrow to the
    // state, so the dot that marks it stands where nothing else is
    const startedList = nodeList.filter((node) => node.kind === "start");
    const boxFactor = data.boxFactor || 1;
    const elkGraph = {
      id: "root",
      layoutOptions: {"elk.algorithm": "layered",
                      "elk.direction": direction,
                      "elk.layered.spacing.nodeNodeBetweenLayers": String(Math.round(layerGap)),
                      "elk.spacing.nodeNode": String(Math.round(70 * (data.spacingFactor || 1))),
                      // a line turns this far from a box, so an arrow's tip stands on a straight piece of its own
                      "elk.layered.spacing.edgeNodeBetweenLayers": "26",
                      "elk.spacing.edgeLabel": "8",
                      "elk.edgeRouting": "ORTHOGONAL",
                      "elk.layered.nodePlacement.strategy": "BRANDES_KOEPF",
                      // a circle of arrows is opened where it comes back to a box already passed: the default way turned round the
                      // fewest arrows, and one arrow added from the last box to the first moved every box of a chain
                      "elk.layered.cycleBreaking.strategy": "DEPTH_FIRST",
                      // siblings keep the order the data lists them in (B before C), as a reader expects
                      "elk.layered.considerModelOrder.strategy": "NODES_AND_EDGES"},
      // `data.tallMinNodeWidth`: a template's own least box width in a tall frame (a chain of states, one box per layer)
      children: [...startedList.map((node) => ({id: START_MARK_PREFIX + node.id, width: START_MARK_BOX_PX, height: START_MARK_BOX_PX})),
        ...nodeList.map((node) => ({id: node.id, ...calculateNodeSize(node, data.tallMinNodeWidth && isTallFrame()
        ? {...fonts, minNodeWidth: Math.max(fonts.minNodeWidth, data.tallMinNodeWidth)} : fonts, boxFactor),
        // `data.keepsStartFirst`: a box of the shape "start" stands in the first layer, also when arrows lead back to it
        ...(data.keepsStartFirst && node.shape === "start" ? {layoutOptions: {"elk.layered.layering.layerConstraint": "FIRST"}} : {})}))],
      edges: [...edgeList.map((edge) => {
        const labelSize = edge.label ? measureLabel(edge.label, fonts.edgeLabel) : null;
        const labels = labelSize ? [{text: edge.label, width: labelSize.width + 16, height: labelSize.height}] : [];
        return {id: `${edge.from}->${edge.to}`, sources: [edge.from], targets: [edge.to], labels};
      }),
        ...startedList.map((node) => ({id: START_MARK_PREFIX + node.id, sources: [START_MARK_PREFIX + node.id], targets: [node.id], labels: []}))],
    };
    const layout = await elk.layout(elkGraph);
    layout.fonts = fonts;

    return layout;
  }

  function calculateFit(layout, area, data) {
    // area: the part of the frame the graph may use, {left, top, width, height}; the whole content region by default
    const box = area || contentBox();
    // a tall frame draws a small graph larger: a walk's three nodes stood small at the top of a 1920 px screen, and the
    // queue under them kept the page from zooming in
    const scale = findScale(layout, box, data);
    if (scale < MIN_SCALE) {
      throw new Error(`The drawing has too many boxes to be read in one picture (it would be ${Math.round(layout.width)} x ${Math.round(layout.height)} px). Take boxes away, or shorten their names.`);
    }
    const offsetX = box.left + (box.width - layout.width * scale) / 2;
    const offsetY = box.top + (box.height - layout.height * scale) / 2;

    return {scale, offsetX, offsetY};
  }

  function buildShapePath(shape, width, height) {
    if (shape === "decision") {
      return `M ${width / 2} 0 L ${width} ${height / 2} L ${width / 2} ${height} L 0 ${height / 2} Z`;
    }
    if (shape === "start" || shape === "end") {
      const radius = height / 2;
      return `M ${radius} 0 H ${width - radius} A ${radius} ${radius} 0 0 1 ${width - radius} ${height}` +
             ` H ${radius} A ${radius} ${radius} 0 0 1 ${radius} 0 Z`;
    }
    if (shape === "io") {                  // input or output: a slanted box
      const slant = 22;
      return `M ${slant} 0 H ${width} L ${width - slant} ${height} H 0 Z`;
    }
    const corner = 14;
    return `M ${corner} 0 H ${width - corner} Q ${width} 0 ${width} ${corner} V ${height - corner}` +
           ` Q ${width} ${height} ${width - corner} ${height} H ${corner} Q 0 ${height} 0 ${height - corner}` +
           ` V ${corner} Q 0 0 ${corner} 0 Z`;
  }

  // `isDashed`: the line is drawn as dashes (a path that may not happen), each a few line widths long
  function drawPath(svgGroup, pathData, isDrawnOn, strokeColour, fillColour, strokeWidth, isDashed = false) {
    const dashes = DASH_LENGTHS.map((length) => length * strokeWidth);
    if (isDrawnOn) {
      const roughSvg = rough.svg(svgGroup.ownerSVGElement);
      const roughShape = roughSvg.path(pathData, {seed: ROUGH_SEED, roughness: 1.1, bowing: 0.8,
                                                  stroke: strokeColour, strokeWidth,
                                                  fill: fillColour === "none" ? undefined : fillColour,
                                                  fillStyle: "solid", ...(isDashed ? {strokeLineDash: dashes} : {})});
      svgGroup.appendChild(roughShape);
      return roughShape;
    }
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", pathData);
    path.setAttribute("stroke", strokeColour);
    path.setAttribute("stroke-width", String(strokeWidth));
    path.setAttribute("fill", fillColour);
    if (isDashed) {
      path.setAttribute("stroke-dasharray", dashes.join(" "));
    }
    svgGroup.appendChild(path);

    return path;
  }

  function snapToDiamond(point, neighbour, box) {
    // ELK ends an arrow on the diamond's bounding box; move the end along the arrow's own segment onto the
    // diamond's outline, so the arrow touches the shape instead of stopping in the empty corner below it
    const centreX = box.x + box.width / 2;
    const centreY = box.y + box.height / 2;
    const isVerticalSegment = Math.abs(neighbour.x - point.x) < 0.5;
    if (isVerticalSegment) {
      const reach = 1 - Math.abs(point.x - centreX) / (box.width / 2);
      const outlineY = centreY + Math.sign(point.y - centreY) * (box.height / 2) * Math.max(0, reach);
      return {x: point.x, y: outlineY};
    }
    const reach = 1 - Math.abs(point.y - centreY) / (box.height / 2);
    const outlineX = centreX + Math.sign(point.x - centreX) * (box.width / 2) * Math.max(0, reach);

    return {x: outlineX, y: point.y};
  }

  function buildEdgePath(section, fit, sourceDiamond, targetDiamond, bendRadius = 0) {
    const pointList = [section.startPoint, ...(section.bendPoints || []), section.endPoint];
    if (sourceDiamond) {
      pointList[0] = snapToDiamond(pointList[0], pointList[1], sourceDiamond);
    }
    if (targetDiamond) {
      const last = pointList.length - 1;
      pointList[last] = snapToDiamond(pointList[last], pointList[last - 1], targetDiamond);
    }
    const scaled = pointList.map((point) => [fit.offsetX + point.x * fit.scale, fit.offsetY + point.y * fit.scale]);

    return {pathData: bendRadius > 0 ? roundBends(scaled, bendRadius * fit.scale)
                                     : scaled.map(([x, y], index) => `${index === 0 ? "M" : "L"} ${x} ${y}`).join(" "),
            lastPoint: scaled[scaled.length - 1],
            beforeLastPoint: scaled[scaled.length - 2]};
  }

  function buildArrowHeadPath(tip, from) {
    const angle = Math.atan2(tip[1] - from[1], tip[0] - from[0]);
    const length = 18;
    const spread = 0.42;
    const left = [tip[0] - length * Math.cos(angle - spread), tip[1] - length * Math.sin(angle - spread)];
    const right = [tip[0] - length * Math.cos(angle + spread), tip[1] - length * Math.sin(angle + spread)];

    return `M ${left[0]} ${left[1]} L ${tip[0]} ${tip[1]} L ${right[0]} ${right[1]}`;
  }

  function prepareStrokeDrawing(svgGroup) {
    // every stroke of the part is drawn from nothing to whole as the part appears (a marker drawing it); a dashed
    // arrow fades in instead, as drawing it by its dash offset would make its dashes solid
    const strokeList = svgGroup.dataset.dashed === "true" ? [] : [...svgGroup.querySelectorAll("path:not([data-part='tint'])")];
    for (const stroke of strokeList) {
      const length = stroke.getTotalLength();
      stroke.style.strokeDasharray = `${length}`;
      stroke.style.strokeDashoffset = `${length}`;
    }

    return strokeList;
  }

  function drawGraph(data, layout, area) {
    const stage = document.getElementById("stage");
    // a template's `hand_drawn` (`data.handDrawn`): "always" and "never" decide for the look, anything else follows it
    const isDrawnOn = data.handDrawn === "always" ? true : data.handDrawn === "never" ? false : document.body.dataset.drawnOn === "true";
    const lineWidth = data.lineWidth || 3;
    const fit = calculateFit(layout, area, data);
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const frame = window.D2V.frame();
    svg.setAttribute("width", String(frame.width));
    svg.setAttribute("height", String(frame.height));
    svg.style.cssText = "position:absolute;left:0;top:0;overflow:visible;";
    stage.appendChild(svg);
    const css = getComputedStyle(document.documentElement);
    const colour = (name) => css.getPropertyValue(name).trim();
    // how a lit part, the dot that travels and every line look, kept on each part for the timeline functions below
    const accent = colour("--accent");
    const look = {lineWidth, litColour: window.D2V.resolveColour(data.litColour, accent), isGlowing: data.glow !== false,
                  dotColour: window.D2V.resolveColour(data.dotColour, accent), dotRadius: data.dotRadius || 14};

    // 1. Arrows first, so boxes sit on top of their ends.
    const diamondBoxes = new Map();       // decision node id -> its box in layout coordinates
    for (const node of data.nodes) {
      if (node.shape === "decision") {
        diamondBoxes.set(node.id, layout.children.find((child) => child.id === node.id));
      }
    }
    const edgeSpecs = new Map(Array.from(data.edges).map((edge) => [`${edge.from}->${edge.to}`, edge]));
    const edgeParts = new Map();
    for (const elkEdge of layout.edges) {
      if (elkEdge.id.startsWith(START_MARK_PREFIX)) {
        continue;                          // a start mark's arrow is drawn with its state
      }
      const group = document.createElementNS("http://www.w3.org/2000/svg", "g");
      svg.appendChild(group);
      const edgeSpec = edgeSpecs.get(elkEdge.id) || {};
      // an arrow's `colour` is one of the look's names or a colour of the teacher's own (#rrggbb); `dashed` draws dashes
      const edgeColour = window.D2V.resolveColour(edgeSpec.colour, colour("--edge"));
      if (edgeSpec.dashed) {
        group.dataset.dashed = "true";
      }
      const edgePath = buildEdgePath(elkEdge.sections[0], fit, diamondBoxes.get(elkEdge.sources[0]),
                                     diamondBoxes.get(elkEdge.targets[0]), data.isFilled ? FILLED_BEND_RADIUS_PX : 0);
      drawPath(group, edgePath.pathData, isDrawnOn, edgeColour, "none", lineWidth, Boolean(edgeSpec.dashed));
      if (data.directed !== false) {       // a graph whose data says `directed: false` draws plain lines, no arrow heads
        drawPath(group, buildArrowHeadPath(edgePath.lastPoint, edgePath.beforeLastPoint), isDrawnOn,
                 edgeColour, "none", lineWidth);
      }
      let labelElement = null;
      if (elkEdge.labels && elkEdge.labels.length > 0) {
        const elkLabel = elkEdge.labels[0];
        labelElement = document.createElement("div");
        labelElement.className = "graph-edge-label";
        labelElement.textContent = elkLabel.text;
        labelElement.style.cssText = `position:absolute;font-size:${layout.fonts.edgeLabel * fit.scale}px;` +
          `left:${fit.offsetX + (elkLabel.x + 8) * fit.scale}px;top:${fit.offsetY + elkLabel.y * fit.scale}px;`;
        stage.appendChild(labelElement);
      }
      edgeParts.set(elkEdge.id, {group, pathData: edgePath.pathData, labelElement, strokeColour: edgeColour, look});
    }

    // 2. Boxes, each a shape and an HTML label centred on it.
    const nodeParts = new Map();
    for (const node of data.nodes) {
      const elkNode = layout.children.find((child) => child.id === node.id);
      const width = elkNode.width * fit.scale;
      const height = elkNode.height * fit.scale;
      const left = fit.offsetX + elkNode.x * fit.scale;
      const top = fit.offsetY + elkNode.y * fit.scale;
      const group = document.createElementNS("http://www.w3.org/2000/svg", "g");
      group.setAttribute("transform", `translate(${left} ${top})`);
      svg.appendChild(group);
      // a node's `style` is one of the look's names or a colour of the teacher's own (#rrggbb)
      const strokeColour = window.D2V.resolveColour(node.style || "primary", colour("--node-stroke"));
      drawPath(group, buildShapePath(node.shape || "step", width, height), isDrawnOn, strokeColour,
               colour("--node-fill"), lineWidth);
      if (data.isFilled) {                  // the box's own colour laid over it, so a step reads as a coloured card
        const tint = document.createElementNS("http://www.w3.org/2000/svg", "path");
        tint.setAttribute("d", buildShapePath(node.shape || "step", width, height));
        tint.setAttribute("fill", strokeColour);
        tint.setAttribute("fill-opacity", String(FILLED_BOX_TINT));
        tint.setAttribute("stroke", "none");
        tint.dataset.part = "tint";
        group.appendChild(tint);
      }
      if (node.kind === "end") {            // the end of a state machine: a second border inside the first
        const ring = document.createElementNS("http://www.w3.org/2000/svg", "g");
        const gap = END_RING_GAP_PX * fit.scale;
        ring.setAttribute("transform", `translate(${gap} ${gap})`);
        group.appendChild(ring);
        drawPath(ring, buildShapePath(node.shape || "step", width - 2 * gap, height - 2 * gap), isDrawnOn, strokeColour,
                 "none", lineWidth).dataset.part = "end-ring";
      }
      if (node.kind === "start") {          // the start of a state machine: a small dot with an arrow into the state
        drawStartMark({group, node, layout, fit, left, top, isDrawnOn, lineWidth, colour: colour("--edge"),
                       targetBox: diamondBoxes.get(node.id)});
      }
      const labelElement = document.createElement("div");
      labelElement.className = "graph-label";
      labelElement.textContent = node.label;
      labelElement.style.cssText = `position:absolute;font-size:${layout.fonts.label * fit.scale}px;white-space:pre;` +
        `left:${left}px;top:${top}px;width:${width}px;height:${height}px;`;
      stage.appendChild(labelElement);
      nodeParts.set(node.id, {group, labelElement, centre: [left + width / 2, top + height / 2], strokeColour, look});
    }

    return {svg, nodeParts, edgeParts, isDrawnOn, scale: fit.scale, look};
  }

  // The start mark of a state: a filled dot where the layout kept its small box, and the arrow from the dot into the state.
  // It is drawn inside the state's own group (so it shows and lights with it) in a wrapper that undoes the group's offset.
  function drawStartMark({group, node, layout, fit, left, top, isDrawnOn, lineWidth, colour, targetBox}) {
    const markBox = layout.children.find((child) => child.id === START_MARK_PREFIX + node.id);
    const markEdge = layout.edges.find((edge) => edge.id === START_MARK_PREFIX + node.id);
    if (!markBox || !markEdge || !markEdge.sections) {
      return;
    }
    const wrapper = document.createElementNS("http://www.w3.org/2000/svg", "g");
    wrapper.setAttribute("transform", `translate(${-left} ${-top})`);
    group.appendChild(wrapper);
    const arrow = buildEdgePath(markEdge.sections[0], fit, null, targetBox);
    const radius = markBox.width / 2 * fit.scale;
    const centreX = fit.offsetX + (markBox.x + markBox.width / 2) * fit.scale;
    const centreY = fit.offsetY + (markBox.y + markBox.height / 2) * fit.scale;
    const dotPath = `M ${centreX - radius} ${centreY} A ${radius} ${radius} 0 1 0 ${centreX + radius} ${centreY}` +
                    ` A ${radius} ${radius} 0 1 0 ${centreX - radius} ${centreY} Z`;
    for (const shape of [drawPath(wrapper, dotPath, isDrawnOn, colour, colour, lineWidth),
                         drawPath(wrapper, arrow.pathData, isDrawnOn, colour, "none", lineWidth),
                         drawPath(wrapper, buildArrowHeadPath(arrow.lastPoint, arrow.beforeLastPoint), isDrawnOn, colour, "none", lineWidth)]) {
      shape.dataset.part = "start-mark";
    }
  }

  function hideAll(graph) {
    for (const part of [...graph.nodeParts.values(), ...graph.edgeParts.values()]) {
      gsap.set(part.group, {opacity: 0});
      if (part.labelElement) {
        gsap.set(part.labelElement, {opacity: 0});
      }
    }
  }

  function addShow(masterTimeline, part, start, isDrawnOn, drawSeconds) {
    const seconds = drawSeconds || window.D2V.DEFAULT_EVENT_SECONDS;      // a teacher's own "how long it takes", else the default
    masterTimeline.set(part.group, {opacity: 1}, start);
    const strokeList = isDrawnOn ? prepareStrokeDrawing(part.group) : [];
    if (strokeList.length > 0) {
      masterTimeline.to(strokeList, {strokeDashoffset: 0, duration: seconds, ease: "power1.inOut"}, start);
    } else {
      masterTimeline.fromTo(part.group, {opacity: 0}, {opacity: 1, duration: seconds * 0.6}, start);
    }
    if (part.labelElement) {
      masterTimeline.fromTo(part.labelElement, {opacity: 0}, {opacity: 1, duration: seconds * 0.5},
                            start + seconds * 0.4);
    }
  }

  function addHighlight(masterTimeline, part, start, isOn, highlightColour) {
    const css = getComputedStyle(document.documentElement);
    // a lit part's colour: the page's own, else the template's `lit_colour`, else the accent
    const accent = highlightColour || (part.look && part.look.litColour) || css.getPropertyValue("--accent").trim();
    const lineWidth = part.look ? part.look.lineWidth : 3;
    const strokeList = [...part.group.querySelectorAll("path:not([data-part='tint'])")];
    const toColour = isOn ? accent : (part.strokeColour || css.getPropertyValue("--edge").trim());
    masterTimeline.to(strokeList, {stroke: toColour, strokeWidth: isOn ? 2 * lineWidth : lineWidth, duration: 0.4}, start);
    // a filled box's tint takes the lit colour too, so the whole card lights, not only its border
    const tintList = [...part.group.querySelectorAll("path[data-part='tint']")];
    if (tintList.length) {
      masterTimeline.to(tintList, {fill: toColour, duration: 0.4}, start);
    }
    // a glow as well as the colour: in some looks a part's own colour (warning in blueprint) equals the accent
    const isGlowing = isOn && !(part.look && part.look.isGlowing === false);
    const glow = isGlowing ? `drop-shadow(0px 0px 14px ${accent})` : `drop-shadow(0px 0px 0px ${accent})`;
    masterTimeline.to(part.group, {filter: glow, duration: 0.4}, start);
    if (part.labelElement) {
      const textColour = css.getPropertyValue("--text").trim();
      masterTimeline.to(part.labelElement, {color: isOn ? accent : textColour, duration: 0.4}, start);
    }
  }

  function addToken(masterTimeline, graph, edgeIdList, start, duration) {
    // a dot travels along the named arrows one after another, as a request or an item moving through the steps
    const accent = (graph.look && graph.look.dotColour) || getComputedStyle(document.documentElement).getPropertyValue("--accent").trim();
    const token = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    token.setAttribute("r", String((graph.look ? graph.look.dotRadius : 14) * graph.scale));
    token.setAttribute("fill", accent);
    graph.svg.appendChild(token);
    gsap.set(token, {opacity: 0});
    const legSeconds = duration / edgeIdList.length;
    masterTimeline.set(token, {opacity: 1}, start);
    edgeIdList.forEach((edgeId, index) => {
      const edge = graph.edgeParts.get(edgeId);
      masterTimeline.to(token, {motionPath: {path: edge.pathData}, duration: legSeconds, ease: "none"},
                        start + index * legSeconds);
    });
    masterTimeline.to(token, {opacity: 0, duration: 0.2}, start + duration);
  }

  window.D2VGraph = {layoutGraph, drawGraph, hideAll, addShow, addHighlight, addToken, readLook};
})();
