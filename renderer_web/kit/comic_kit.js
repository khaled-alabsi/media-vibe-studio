// The comic page, for the tools of the comic look (`comic_roles`, `comic_photo`, `comic_page`, `comic_quote`, `comic_farewell`): its
// five colours, a photo that is printed in dots of ink that grow until they join, panels with slanted edges, a page of such panels
// for any number of pictures, and the yellow box with a year or a name.
(function () {
  const INK = "#15110f";                   // the lines and the letters
  const PAPER = "#f6ecd6";                 // the page
  const YELLOW = "#ffc61a";                // the boxes, and the ground of a panel that is not printed yet
  const ORANGE = "#f09a12";                // the dots on that ground
  const DOT_REACH = 0.56;                  // a dot this share of the step wide joins its neighbours, so the picture is whole
  const LEAST_DOT_PX = 0.4;                // a smaller dot is not drawn
  const SLANT_SHARE = 0.055;               // how far a panel's edge leans over its length, as a share of the panel's size; chosen on the draft the owner accepted
  const BOX_TILT_DEGREES = -2;             // the box stands a little askew, as in the draft
  const BOX_COMES_FROM_PX = 900;           // a box slams in from this far to the side
  const LETTER_FACE = "Bangers";

  const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
  const mix = (from, to, share) => from + (to - from) * share;
  const findShare = (time, start, seconds) => clamp((time - start) / seconds);
  const smoothstep = (share) => {
    const value = clamp(share);

    return value * value * (3 - 2 * value);
  };
  // comes fast, goes a little too far, and rests at 1: how a panel or a box slams into its place
  const slam = (share) => {
    const left = clamp(share) - 1;

    return 1 + 2.1 * left ** 3 + 1.1 * left ** 2;
  };
  const toPictureUrl = (source) => (source.startsWith("/") && location.protocol === "file:" ? `file://${source}` : source);

  function tracePanel(context, points) {
    context.beginPath();
    points.forEach(([x, y], number) => (number ? context.lineTo(x, y) : context.moveTo(x, y)));
    context.closePath();
  }

  // the upright box round a panel: {left, top, right, bottom, width, height}
  function findBox(points) {
    const xList = points.map((point) => point[0]);
    const yList = points.map((point) => point[1]);
    const [left, top, right, bottom] = [Math.min(...xList), Math.min(...yList), Math.max(...xList), Math.max(...yList)];

    return {left, top, right, bottom, width: right - left, height: bottom - top};
  }

  // Trace dots over a box, every second row half a step aside; `findSize(x, y)` gives 0 (no dot) to 1 (the dots join).
  function traceDots(context, box, step, findSize) {
    context.beginPath();
    for (let row = 0, y = box.top; y <= box.bottom + step; y += step / 2, row += 1) {
      for (let x = box.left + (row % 2 ? step / 2 : 0); x <= box.right + step; x += step) {
        const radius = findSize(x, y) * step * DOT_REACH;
        if (radius > LEAST_DOT_PX) {
          context.moveTo(x + radius, y);
          context.arc(x, y, radius, 0, Math.PI * 2);
        }
      }
    }
  }

  // Draw one panel: its ground, its picture as far as it is printed (`printed` 0 to 1, from the upper left to the lower right), and
  // its ink edge. `drawPicture(box)` draws the picture over the panel's upright box; the panel cuts it to its own shape.
  function drawPanel(context, points, {drawPicture, printed = 1, ground = YELLOW, hasGroundDots = false, linePx = 14, stepPx = 44}) {
    const box = findBox(points);
    context.save();
    tracePanel(context, points);
    context.clip();
    context.fillStyle = ground;
    context.fillRect(box.left, box.top, box.width, box.height);
    if (hasGroundDots && printed < 1) {
      traceDots(context, box, stepPx, (x, y) => 0.7 * clamp((y - box.top) / box.height));
      context.fillStyle = ORANGE;
      context.fill();
    }
    if (printed > 0) {
      if (printed < 1) {
        const span = box.width + box.height;
        traceDots(context, box, stepPx, (x, y) => clamp(printed * 2 - (x - box.left + y - box.top) / span));
        context.clip();
      }
      drawPicture(box);
    }
    context.restore();
    if (linePx > 0) {
      tracePanel(context, points);
      context.strokeStyle = INK;
      context.lineWidth = linePx;
      context.lineJoin = "miter";
      context.stroke();
    }
  }

  // Every order in which `count` panels can be shared out over `rowCount` rows as evenly as possible: [[3, 2, 2], [2, 3, 2], ...].
  function listRowShares(count, rowCount) {
    const small = Math.floor(count / rowCount);
    const largeCount = count - small * rowCount;
    const shareList = [];
    for (let mask = 0; mask < 1 << rowCount; mask += 1) {
      const rows = Array.from({length: rowCount}, (_, row) => small + ((mask >> row) & 1));
      if (rows.reduce((sum, value) => sum + value, 0) === count && rows.filter((value) => value > small).length === largeCount) {
        shareList.push(rows);
      }
    }

    return shareList;
  }

  // The panels of one page for pictures of the given shapes (`aspectList`: width by height), in reading order: each a list of four
  // points. The page is `width` x `height`; rows and panels lean, and `gap` is the paper between two of them. Of all ways to share
  // the panels out over the rows, the one that cuts the least off the pictures is taken, so a wide photo gets a wide panel.
  function layOutPage({aspectList, rowCount, width, height, margin, gap}) {
    const rowHeight = (height - 2 * margin) / rowCount;
    const lossOf = (rows) => {
      const panelAspectList = rows.flatMap((inRow) => Array(inRow).fill((width - 2 * margin) / inRow / rowHeight));

      return panelAspectList.reduce((sum, aspect, number) => sum + Math.abs(Math.log(aspect / aspectList[number])), 0);
    };
    const rows = listRowShares(aspectList.length, rowCount).reduce((best, one) => (lossOf(one) < lossOf(best) ? one : best));
    const panelList = [];
    // a line between two rows leans down on its left half and up on its right, the next one the other way round
    const findRowLine = (row, x) => {
      const y = margin + row * rowHeight;
      if (row === 0 || row === rowCount) {
        return y;
      }
      const lean = rowHeight * SLANT_SHARE * (row % 2 ? 1 : -1);

      return y + lean * (Math.abs(x / width - 0.5) * 2 - 0.5);
    };
    rows.forEach((inRow, row) => {
      const panelWidth = (width - 2 * margin) / inRow;
      // where the edge between two panels stands at the row's top and at its bottom
      const findEdge = (number, isTop) => {
        const x = margin + number * panelWidth;
        if (number === 0 || number === inRow) {
          return x;
        }

        return x + panelWidth * SLANT_SHARE * ((number + row) % 2 ? 1 : -1) * (isTop ? 1 : -1);
      };
      for (let number = 0; number < inRow; number += 1) {
        const left = number === 0 ? 0 : gap / 2;
        const right = number === inRow - 1 ? 0 : gap / 2;
        const above = row === 0 ? 0 : gap / 2;
        const below = row === rowCount - 1 ? 0 : gap / 2;
        const corner = (edge, isTop, sideways) => {
          const x = findEdge(edge, isTop) + sideways;

          return [x, findRowLine(isTop ? row : row + 1, x) + (isTop ? above : -below)];
        };
        panelList.push([corner(number, true, left), corner(number + 1, true, -right), corner(number + 1, false, -right), corner(number, false, left)]);
      }
    });

    return panelList;
  }

  // Load a picture's file, and give it back with its shape: {image, width, height, aspect}.
  async function loadPicture(source) {
    const image = new Image();
    image.src = toPictureUrl(source);
    await image.decode();

    return {image, width: image.naturalWidth, height: image.naturalHeight, aspect: image.naturalWidth / image.naturalHeight};
  }

  // The faces the program found on the photo `source` (`photo_faces` of the scene's data).
  const listFaces = (data, source) => (data.photo_faces || []).find((one) => one.src === source)?.faces || [];

  // The yellow box with ink letters, as an element of the page: `sizePx` is the letters' height as type.
  function makeBox(parent, text, sizePx) {
    const element = Object.assign(document.createElement("div"), {className: "comic-box"});
    const words = Object.assign(document.createElement("span"), {className: "comic-box-words", textContent: text});
    element.style.fontSize = `${sizePx}px`;
    element.append(words);
    parent.append(element);

    return element;
  }

  // The box at its moment: `share` 0 (away) to 1 (in its place), `opacity` for a box that leaves.
  function placeBox(element, {left, top, share, opacity = 1, scale = 1, fromSide = -1}) {
    const isShown = share > 0 && opacity > 0;
    element.style.visibility = isShown ? "visible" : "hidden";
    element.style.opacity = String(opacity);
    const aside = fromSide * (1 - slam(share)) * BOX_COMES_FROM_PX;
    element.style.transform = `translate(${left + aside}px, ${top}px) scale(${scale}) rotate(${BOX_TILT_DEGREES}deg)`;

    return isShown;
  }

  // the letters are there before anything is measured
  async function loadLetters() {
    await document.fonts.load(`100px ${LETTER_FACE}`);
  }

  window.ComicKit = {INK, PAPER, YELLOW, ORANGE, LETTER_FACE, clamp, mix, findShare, smoothstep, slam, tracePanel, findBox, traceDots, drawPanel, layOutPage, loadPicture,
                     listFaces, makeBox, placeBox, loadLetters};
})();
