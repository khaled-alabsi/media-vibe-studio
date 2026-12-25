// The jewel case, for the tools of its look (`jewel_roles`, `jewel_photo`, `jewel_necklace`, `jewel_quote`, `jewel_farewell`): dark violet
// velvet, cut stones in gold settings with small diamonds, a photo that comes together out of a stone's facets, pearls, glints of light,
// gold letters and small gold plates. The shapes and colours are those of the draft the owner accepted.
(function () {
  const FULL_TURN = Math.PI * 2;
  const LETTER_FACE = "Cinzel";            // names, years and places
  const QUOTE_FACE = "Playfair Display";   // the person's own words
  // each stone's dark, middle and light colour
  const STONE_COLOURS = {ruby: ["#5b0a1c", "#a3152f", "#ff7f8f"], sapphire: ["#0b2a63", "#1f58b8", "#9cc8ff"], topaz: ["#7a3a06", "#d4780f", "#ffd48a"],
                         amethyst: ["#4a1060", "#8f3bb8", "#e6b6ff"], diamond: ["#2b3440", "#66788c", "#e4eef7"], emerald: ["#04383a", "#0c7d74", "#8ff0d8"]};
  const CLOSED_STONE = ["#2a0d40", "#5d2a80", "#b88be0"];  // a locket that is not open yet
  const GOLD_STOPS = [[0, "#8a5a14"], [0.16, "#f6dc8c"], [0.34, "#c08a2a"], [0.52, "#fff3c0"], [0.7, "#b27a1e"], [0.86, "#f0cf77"], [1, "#7a4c0e"]];
  const PHOTO_CUT = {ringList: [0.2, 0.42, 0.62, 0.82, 1], sideCount: 14};     // the facets of a photo in a locket ...
  const FRAME_CUT = {ringList: [0.14, 0.3, 0.46, 0.64, 0.82, 1], sideCount: 16, spread: 2.15};  // ... and of one that fills the frame: `spread` times as large, so its round edge lies outside
  const STONE_CUT = {ringList: [0.56, 0.8, 1], sideCount: 10};
  const PLATE_SECONDS = 0.4;               // a plate opens from its middle in this long
  const VELVET_TILE_PX = 256;

  const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
  const mix = (from, to, share) => from + (to - from) * share;
  const findShare = (time, start, seconds) => clamp((time - start) / seconds);
  const smoothstep = (share) => {
    const value = clamp(share);

    return value * value * (3 - 2 * value);
  };
  const settle = (share) => 1 - (1 - clamp(share)) ** 3;   // comes fast and rests
  const toPictureUrl = (source) => (source.startsWith("/") && location.protocol === "file:" ? `file://${source}` : source);

  // Load a picture's file, and give it back with its shape: {image, width, height, aspect}.
  async function loadPicture(source) {
    const image = new Image();
    image.src = toPictureUrl(source);
    await image.decode();

    return {image, width: image.naturalWidth, height: image.naturalHeight, aspect: image.naturalWidth / image.naturalHeight};
  }

  // The faces the program found on the photo `source` (`photo_faces` of the scene's data).
  const listFaces = (data, source) => (data.photo_faces || []).find((one) => one.src === source)?.faces || [];

  // ---- the ground
  let velvetPile = null;
  function makeVelvetPile(context) {
    const tile = document.createElement("canvas");
    tile.width = VELVET_TILE_PX;
    tile.height = VELVET_TILE_PX;
    const tileContext = tile.getContext("2d");
    const pixels = tileContext.createImageData(VELVET_TILE_PX, VELVET_TILE_PX);
    let seed = 7;
    for (let place = 0; place < pixels.data.length; place += 4) {
      seed = (seed * 16807) % 2147483647;
      const speck = seed % 256;
      pixels.data.set([200, 150, 235, speck > 128 ? (speck - 128) * 0.28 : 0], place);
    }
    tileContext.putImageData(pixels, 0, 0);

    return context.createPattern(tile, "repeat");
  }
  // Dark violet velvet over the whole canvas, its light round (`middleX`, `middleY`).
  function drawVelvet(context, width, height, middleX = width / 2, middleY = height * 0.42) {
    velvetPile = velvetPile || makeVelvetPile(context);
    const light = context.createRadialGradient(middleX, middleY, 0, middleX, middleY, Math.hypot(width, height) * 0.62);
    light.addColorStop(0, "#5a2378");
    light.addColorStop(0.45, "#371150");
    light.addColorStop(1, "#12041d");
    context.fillStyle = light;
    context.fillRect(0, 0, width, height);
    context.save();
    context.globalAlpha = 0.5;
    context.fillStyle = velvetPile;
    context.fillRect(0, 0, width, height);
    context.restore();
  }

  function makeGold(context, fromX, fromY, toX, toY) {
    const gold = context.createLinearGradient(fromX, fromY, toX, toY);
    GOLD_STOPS.forEach(([at, colour]) => gold.addColorStop(at, colour));

    return gold;
  }

  // ---- cut shapes. The outline's point at an angle, in units of half the width and half the height.
  function findEdge(cut, angle) {
    const across = Math.cos(angle);
    const down = Math.sin(angle);
    if (cut === "cushion") {
      const reach = 1 / (Math.abs(across) ** 3.4 + Math.abs(down) ** 3.4) ** (1 / 3.4);

      return [across * reach, down * reach];
    }
    if (cut === "emerald") {
      const reach = Math.min(1 / Math.max(Math.abs(across), Math.abs(down), 1e-6), 1.62 / (Math.abs(across) + Math.abs(down)));

      return [across * reach, down * reach];
    }
    if (cut === "pear") {
      return [across * (1 - 0.62 * clamp(-down) ** 1.6), down < 0 ? down : down * 0.94];
    }
    if (cut === "hexagon") {
      const step = Math.PI / 3;
      const fromMiddle = ((angle % step) + step) % step - step / 2;
      const reach = Math.cos(step / 2) / Math.cos(fromMiddle) * 1.06;

      return [across * reach, down * reach];
    }

    return [across, down];
  }
  function traceCut(context, cut, width, height) {
    context.beginPath();
    for (let step = 0; step <= 120; step += 1) {
      const [x, y] = findEdge(cut, step / 120 * FULL_TURN);
      if (step === 0) {
        context.moveTo(x * width / 2, y * height / 2);
      } else {
        context.lineTo(x * width / 2, y * height / 2);
      }
    }
    context.closePath();
  }

  // The triangles of a cut stone from its middle to its edge: each its corners, its middle, how far out it lies, its angle, and `odd`,
  // a number of its own from 0 to 1.
  const facetListByCut = new Map();
  function listFacets(cut, {ringList, sideCount}) {
    const key = `${cut}-${ringList}-${sideCount}`;
    if (!facetListByCut.has(key)) {
      const findCorner = (ring, side) => {
        const [x, y] = findEdge(cut, ((side + (ring % 2 ? 0.5 : 0)) / sideCount) * FULL_TURN - Math.PI / 2);
        const reach = ringList[ring] * (ring === ringList.length - 1 ? 1.06 : 1);

        return [x * reach, y * reach];
      };
      const triangleList = [];
      for (let side = 0; side < sideCount; side += 1) {
        triangleList.push([[0, 0], findCorner(0, side), findCorner(0, side + 1)]);
      }
      for (let ring = 0; ring < ringList.length - 1; ring += 1) {
        const shift = ring % 2;
        for (let side = 0; side < sideCount; side += 1) {
          triangleList.push([findCorner(ring, side), findCorner(ring, side + 1), findCorner(ring + 1, side + shift)]);
          triangleList.push([findCorner(ring + 1, side + shift), findCorner(ring + 1, side + shift - 1), findCorner(ring, side)]);
        }
      }
      facetListByCut.set(key, triangleList.map((points, number) => {
        const x = (points[0][0] + points[1][0] + points[2][0]) / 3;
        const y = (points[0][1] + points[1][1] + points[2][1]) / 3;

        return {points, x, y, far: Math.hypot(x, y), angle: Math.atan2(y, x), odd: ((number * 7919) % 97) / 97};
      }));
    }

    return facetListByCut.get(key);
  }
  function traceFacet(context, points, width, height) {
    const grown = 1.012;                   // a hair larger, so no line of the ground shows between two facets
    context.beginPath();
    points.forEach(([x, y], number) => (number ? context.lineTo(x * width * grown / 2, y * height * grown / 2) : context.moveTo(x * width * grown / 2, y * height * grown / 2)));
    context.closePath();
  }
  const findShine = (facet, time) => 0.5 + 0.5 * Math.sin(facet.angle * 2 + facet.odd * 5 + time * 1.7 + facet.far * 3);

  // Draw a photo that comes together out of facets round 0,0: each facet shows a turned-away piece of it and settles into its place.
  // `place` is the photo's {left, top, width, height} from 0,0; `opened` goes from 0 to 1.
  function drawFacetPhoto(context, picture, {width, height, place, opened, time, isFrame = false}) {
    if (opened >= 1) {
      context.drawImage(picture.image, place.left, place.top, place.width, place.height);

      return;
    }
    const spread = isFrame ? FRAME_CUT.spread : 1;
    for (const facet of listFacets(isFrame ? "round" : "cushion", isFrame ? FRAME_CUT : PHOTO_CUT)) {
      const away = 1 - smoothstep(opened * 1.9 - facet.far * 0.55 - facet.odd * 0.35);
      const shine = findShine(facet, time * 2.4);
      const zoom = 1 + 0.9 * away;
      context.save();
      traceFacet(context, facet.points, width * spread, height * spread);
      context.clip();
      context.drawImage(picture.image, place.left * zoom + Math.cos(facet.angle + 2) * 260 * away, place.top * zoom + Math.sin(facet.angle * 2) * 260 * away,
                        place.width * zoom, place.height * zoom);
      context.fillStyle = shine > 0.5 ? `rgba(226,205,255,${(shine - 0.5) * 1.5 * away})` : `rgba(28,6,48,${(0.5 - shine) * 1.7 * away})`;
      context.fill();
      if (away > 0) {
        context.strokeStyle = `rgba(255,255,255,${0.55 * away})`;
        context.lineWidth = 3;
        context.stroke();
      }
      context.restore();
    }
  }

  // Lay dark facets over the frame's lower part, from the bottom up as `gone` goes from 0 to 1: nothing above `topY`, all dark from
  // `darkY` down.
  function drawDarkFacets(context, {width, height, gone, topY, darkY}) {
    for (const facet of listFacets("round", FRAME_CUT)) {
      const middleY = height / 2 + facet.y * height * FRAME_CUT.spread / 2;
      const isLow = clamp((middleY - darkY) / (height - darkY));
      const own = smoothstep((gone * 1.5 - (1 - isLow) * 0.8 - facet.odd * 0.25) * 2.2) * clamp((middleY - topY) / (darkY - topY));
      if (own <= 0) {
        continue;
      }
      context.save();
      context.translate(width / 2, height / 2);
      traceFacet(context, facet.points, width * FRAME_CUT.spread, height * FRAME_CUT.spread);
      context.fillStyle = `rgba(${mix(120, 20 + 14 * facet.odd, own)},${mix(70, 5 + 5 * facet.odd, own)},${mix(160, 32 + 18 * facet.odd, own)},${own})`;
      context.fill();
      context.strokeStyle = `rgba(190,150,230,${0.3 * own * (1 - 0.6 * gone)})`;
      context.lineWidth = 2.5;
      context.stroke();
      context.restore();
    }
  }

  // The gold setting round a stone or a photo of this size, `rimPx` wide, with small diamonds in it, round 0,0.
  function drawSetting(context, cut, width, height, rimPx, time) {
    traceCut(context, cut, width + rimPx * 2 + 14, height + rimPx * 2 + 14);
    context.fillStyle = "#3a2206";
    context.fill();
    traceCut(context, cut, width + rimPx * 2, height + rimPx * 2);
    context.fillStyle = makeGold(context, -width / 2, -height / 2, width / 2, height / 2);
    context.fill();
    const count = Math.round((width + height) / (rimPx * 0.92));
    const radius = rimPx * 0.3;
    for (let number = 0; number < count; number += 1) {
      const [edgeX, edgeY] = findEdge(cut, number / count * FULL_TURN);
      const [x, y] = [edgeX * (width + rimPx) / 2, edgeY * (height + rimPx) / 2];
      const light = 0.5 + 0.5 * Math.sin(number * 2.4 + time * 3);
      for (const [dotX, dotY, dotRadius, colour] of [[x, y, radius * 1.25, "#6d430c"], [x, y, radius, `rgb(${mix(170, 255, light)},${mix(178, 255, light)},${mix(214, 255, light)})`],
                                                     [x - radius * 0.3, y - radius * 0.3, radius * 0.34, "#ffffff"]]) {
        context.beginPath();
        context.arc(dotX, dotY, dotRadius, 0, FULL_TURN);
        context.fillStyle = colour;
        context.fill();
      }
    }
    traceCut(context, cut, width + 8, height + 8);
    context.strokeStyle = "#5b360a";
    context.lineWidth = 10;
    context.stroke();
  }

  // A cut stone round 0,0 in its three colours; its facets shine one after the other.
  function drawStone(context, cut, width, height, [dark, middle, light], time) {
    context.save();
    traceCut(context, cut, width, height);
    context.clip();
    for (const facet of listFacets(cut, STONE_CUT)) {
      traceFacet(context, facet.points, width, height);
      if (facet.far < 0.4) {
        const table = context.createLinearGradient(0, -height * 0.28, 0, height * 0.28);
        table.addColorStop(0, middle);
        table.addColorStop(1, dark);
        context.fillStyle = table;
        context.fill();
        continue;
      }
      const shine = findShine(facet, time);
      context.fillStyle = shine > 0.62 ? light : shine > 0.3 ? middle : dark;
      context.fill();
      context.strokeStyle = "rgba(255,255,255,.28)";
      context.lineWidth = 2.5;
      context.stroke();
    }
    context.restore();
  }

  function drawPearl(context, x, y, radius) {
    context.beginPath();
    context.arc(x + radius * 0.25, y + radius * 0.4, radius * 1.06, 0, FULL_TURN);
    context.fillStyle = "rgba(6,0,12,.5)";
    context.fill();
    const shine = context.createRadialGradient(x - radius * 0.35, y - radius * 0.4, radius * 0.05, x, y, radius);
    [[0, "#ffffff"], [0.35, "#f6ebe4"], [0.8, "#c9b2bd"], [1, "#8d7390"]].forEach(([at, colour]) => shine.addColorStop(at, colour));
    context.beginPath();
    context.arc(x, y, radius, 0, FULL_TURN);
    context.fillStyle = shine;
    context.fill();
  }

  // One link of the gold chain, lying along `turn`; every second one is seen from its edge.
  function drawLink(context, x, y, turn, isEdge) {
    context.save();
    context.translate(x, y);
    context.rotate(turn);
    context.beginPath();
    context.ellipse(0, 0, 36, isEdge ? 9 : 24, 0, 0, FULL_TURN);
    context.strokeStyle = "#4a2c08";
    context.lineWidth = 19;
    context.stroke();
    context.strokeStyle = makeGold(context, -36, -24, 36, 24);
    context.lineWidth = 13;
    context.stroke();
    context.restore();
  }

  // A star of light; `alpha` 0 to 1.
  function drawGlint(context, x, y, size, alpha) {
    if (alpha <= 0) {
      return;
    }
    context.save();
    context.translate(x, y);
    context.globalCompositeOperation = "lighter";
    context.globalAlpha = alpha;
    const halo = context.createRadialGradient(0, 0, 0, 0, 0, size * 0.5);
    [[0, "rgba(255,255,255,.9)"], [0.25, "rgba(235,215,255,.35)"], [1, "rgba(235,215,255,0)"]].forEach(([at, colour]) => halo.addColorStop(at, colour));
    context.fillStyle = halo;
    context.beginPath();
    context.arc(0, 0, size * 0.5, 0, FULL_TURN);
    context.fill();
    context.fillStyle = "#ffffff";
    for (const turn of [0, Math.PI / 2]) {
      context.save();
      context.rotate(turn);
      context.beginPath();
      context.moveTo(-size, 0);
      context.quadraticCurveTo(0, size * 0.035, size, 0);
      context.quadraticCurveTo(0, -size * 0.035, -size, 0);
      context.fill();
      context.restore();
    }
    context.restore();
  }
  // how bright a glint is that comes at `start` and has gone after `seconds`
  const findTwinkle = (time, start, seconds = 0.8) => Math.sin(findShare(time, start, seconds) * Math.PI);

  // Points at even steps on a smooth curve through `pointList`: where a chain's links or a strand's pearls lie.
  function listCurvePoints(pointList, step) {
    const fineList = [];
    for (let number = 0; number < pointList.length - 1; number += 1) {
      const around = [Math.max(0, number - 1), number, number + 1, Math.min(pointList.length - 1, number + 2)].map((place) => pointList[place]);
      for (let part = 0; part < 60; part += 1) {
        const share = part / 60;
        const findOn = (axis) => {
          const [before, from, to, after] = around.map((point) => point[axis]);

          return 0.5 * (2 * from + (to - before) * share + (2 * before - 5 * from + 4 * to - after) * share ** 2 + (3 * from - before - 3 * to + after) * share ** 3);
        };
        fineList.push([findOn(0), findOn(1)]);
      }
    }
    const evenList = [fineList[0]];
    let left = step;
    for (let number = 1; number < fineList.length; number += 1) {
      left -= Math.hypot(fineList[number][0] - fineList[number - 1][0], fineList[number][1] - fineList[number - 1][1]);
      if (left <= 0) {
        evenList.push(fineList[number]);
        left += step;
      }
    }

    return evenList;
  }

  // ---- words, as elements of the page
  function makePlate(parent, text, sizePx) {
    const element = Object.assign(document.createElement("div"), {className: "jewel-plate", textContent: text});
    element.style.fontSize = `${sizePx}px`;
    parent.append(element);

    return element;
  }
  // The plate at its moment: it opens from its middle as `share` goes from 0 to 1; `opacity` for one that leaves.
  function placePlate(element, {left, top, share, opacity = 1, scale = 1}) {
    const open = settle(share);
    const isShown = open > 0 && opacity > 0;
    element.style.visibility = isShown ? "visible" : "hidden";
    element.style.opacity = String(opacity);
    element.style.transform = `translate(${left + element.offsetWidth * scale * (1 - open) / 2}px, ${top}px) scale(${scale * open}, ${scale})`;
  }
  // Uncover a line of gold words from left to right as `share` goes from 0 to 1.
  function uncoverWords(element, share) {
    element.style.visibility = share > 0 ? "visible" : "hidden";
    element.style.clipPath = share >= 1 ? "none" : `inset(-30% ${(1 - share) * 100}% -30% -6%)`;
  }

  // the letters are there before anything is measured
  async function loadLetters() {
    await Promise.all([document.fonts.load(`800 100px "${LETTER_FACE}"`), document.fonts.load(`700 100px "${QUOTE_FACE}"`)]);
  }

  window.JewelKit = {STONE_COLOURS, CLOSED_STONE, PLATE_SECONDS, LETTER_FACE, QUOTE_FACE, clamp, mix, findShare, smoothstep, settle, loadPicture, listFaces, drawVelvet, makeGold,
                     findEdge, traceCut, drawFacetPhoto, drawDarkFacets, drawSetting, drawStone, drawPearl, drawLink, drawGlint, findTwinkle, listCurvePoints, makePlate, placePlate,
                     uncoverWords, loadLetters};
})();
