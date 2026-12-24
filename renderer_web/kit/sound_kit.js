// The sound-picture look of a singer's video (`sound_bars`, `sound_rings`, `sound_string`, `sound_wave`, `sound_quote`): the photos stand in the shapes of
// sound, in clear daylight colours, and the words are letters that jump up one after the other. It is a look of `poster_kit.js`, whose page must load
// first: the photos, their faces, the places of the words and the run from one photo to the next come from there.
(function () {
  const {clamp, ease, mix, toCss, makeLine, readRowShare, POSTER_LOOK} = PosterKit;
  const FONT = "Bungee";
  const INK = {violet: [62, 32, 130], orange: [255, 104, 56], white: [255, 255, 255], sky: [178, 226, 255], mint: [190, 244, 216], lilac: [216, 200, 255], pink: [255, 200, 220], lemon: [255, 242, 170]};
  // the clear colour that takes the place of a photo's shadows; "natural" keeps the photo as it is
  const TINTS = {natural: null, violet: [96, 64, 180], blue: [72, 122, 214], teal: [44, 156, 160], rose: [226, 104, 140], lilac: [142, 108, 214]};
  // the page behind a picture that does not fill the frame: its colours at the top and at the bottom
  const PAGES = {mint: [INK.mint, INK.lilac], lemon: [INK.lemon, INK.pink], sky: [INK.sky, INK.pink], lilac: [INK.lilac, INK.sky]};
  const STRING_COLOURS = [INK.orange, INK.lemon, INK.white];
  const BRIGHT_SHARE = 0.03;               // this part of a photo may grow fully white when its shadows are lifted
  const GAIN = {least: 0.8, most: 3};
  const LETTER_DELAY_SHARE = 0.55;         // the last letter starts to jump this far into the time a line is printed in
  const CALM_STEP_SECONDS = 0.1;           // how loud the voice is, is read over a second: a column breathes with a phrase and never jumps at a syllable
  const CALM_STEPS = 5;
  const LEAN_ROOM = 0.75;                  // a leaning letter reaches this much of its size past its own box, for each radian it leans

  const isStageLight = (photo) => photo.stage_light === true;

  // Daylight for a dark photo: its shadows become the clear colour of its tint, its light parts keep their own colours, as bright as the photo allows.
  // A photo lit in one colour (`stage_light`) gives its light alone.
  function printInDaylight(canvas, photo) {
    const shadow = TINTS[photo.tint || "natural"];
    if (!shadow) {
      return canvas;
    }
    const context = canvas.getContext("2d");
    const picture = context.getImageData(0, 0, canvas.width, canvas.height);
    const {data} = picture;
    const countList = new Array(256).fill(0);
    for (let at = 0; at < data.length; at += 4) {
      const light = Math.round(isStageLight(photo) ? 0.45 * data[at] + 0.35 * data[at + 1] + 0.2 * data[at + 2] : 0.3 * data[at] + 0.59 * data[at + 1] + 0.11 * data[at + 2]);
      countList[light] += 1;
      if (isStageLight(photo)) {
        data[at] = data[at + 1] = data[at + 2] = light;
      }
    }
    let bright = 255;
    for (let count = countList[255]; bright > 1 && count < (BRIGHT_SHARE * data.length) / 4; count += countList[bright]) {
      bright -= 1;
    }
    const gain = clamp(255 / bright, GAIN.least, GAIN.most);
    for (let at = 0; at < data.length; at += 4) {
      for (let part = 0; part < 3; part += 1) {
        data[at + part] = mix(shadow[part], 255, Math.min(1, (data[at + part] / 255) * gain));
      }
    }
    context.putImageData(picture, 0, 0);

    return canvas;
  }

  const fillPage = (context, width, height, [top, bottom]) => {
    const page = context.createLinearGradient(0, 0, width * 0.4, height);
    page.addColorStop(0, toCss(top));
    page.addColorStop(1, toCss(bottom));
    context.fillStyle = page;
    context.fillRect(0, 0, width, height);
  };

  // How loud the voice is at a second (0 to 1), read over the second round it. `voice` is what the program measured, one entry for each spoken
  // animation; with no sound yet (a preview) the picture breathes evenly.
  function makeCalmVoice(voice = []) {
    const hasSound = voice.some((entry) => entry.values.length > 0);
    const readLevel = (time) => {
      if (!hasSound) {
        return 0.4 + 0.35 * Math.sin(time * 2.6);
      }
      const entry = voice.find((one) => time >= one.start && time < one.end);

      return entry?.values[Math.floor((time - entry.start) * entry.rate)] ?? 0;
    };

    return (time) => {
      let sum = 0;
      let weight = 0;
      for (let step = -CALM_STEPS; step <= CALM_STEPS; step += 1) {
        const part = CALM_STEPS + 1 - Math.abs(step);
        sum += readLevel(time + step * CALM_STEP_SECONDS) * part;
        weight += part;
      }

      return sum / weight;
    };
  }

  // A line whose letters jump up one after the other out of its lower edge. `ringRadius`: the line is bent like a ring of that size, its middle lowest.
  function makeSoundLine({ringRadius = 0, className = "", width, ...line}) {
    const lean = ringRadius ? width / 2 / ringRadius : 0;      // how far the outermost letters of the widest line lean, in radians
    const made = makeLine({...line, width: width - 2 * LEAN_ROOM * lean * line.size, font: FONT, className: `is-sound ${className}`.trim()});
    const letterList = [...made.element.textContent].map((letter) => Object.assign(document.createElement("span"), {textContent: letter}));
    made.element.replaceChildren(...letterList);
    if (ringRadius) {
      // the room its bent ends take, inside its own box, so a line beside it and the frame's edge stay clear of them
      const ownLean = made.width / 2 / ringRadius;
      const sideRoom = LEAN_ROOM * ownLean;
      const sagRoom = made.width ** 2 / (16 * ringRadius * made.size) + LEAN_ROOM * ownLean / 2;
      made.element.style.padding = `${sagRoom.toFixed(3)}em ${sideRoom.toFixed(3)}em`;
      Object.assign(made, {width: made.element.offsetWidth, height: made.element.offsetHeight});
    }
    const placeLetter = (letter, number, share) => {
      const own = clamp((share - (number / letterList.length) * LETTER_DELAY_SHARE) / (1 - LETTER_DELAY_SHARE));
      const jump = (1 - ease(own)) * 1.2 - Math.sin(own * Math.PI) * 0.14;
      const across = letter.offsetLeft + letter.offsetWidth / 2 - made.element.offsetWidth / 2;
      const mostSag = ringRadius ? made.element.offsetWidth ** 2 / (8 * ringRadius) : 0;
      const sag = ringRadius ? mostSag / 2 - across ** 2 / (2 * ringRadius) : 0;
      letter.style.transform = `translateY(calc(${sag.toFixed(2)}px + ${jump.toFixed(4)}em)) rotate(${ringRadius ? -(across / ringRadius).toFixed(4) : 0}rad)`;
      letter.style.opacity = own > 0 ? "1" : "0";
    };

    // `staying` runs from 1 to 0 while the line leaves: it fades where it stands, since letters that fell back would cross the line below
    return {...made, setShown: (share, staying = 1) => {
      const shown = staying > 0 && staying < 1 ? 1 : clamp(share);
      made.element.style.opacity = String(clamp(staying));
      made.element.style.visibility = shown > 0 ? "visible" : "hidden";
      made.element.style.clipPath = shown >= 1 ? "none" : "inset(-30% -10% -12% -10%)";
      if (shown > 0) {
        letterList.forEach((letter, number) => placeLetter(letter, number, shown));
      }
    }};
  }

  // The columns a picture stands in: the drawing of `drawPicture` in `count` upright columns with round ends. `readSpan(column)` gives {top, bottom}.
  function clipToColumns({context, left = 0, width, count, gap = 0, readSpan, drawPicture}) {
    const columnWidth = width / count;
    context.save();
    context.beginPath();
    for (let column = 0; column < count; column += 1) {
      const {top, bottom} = readSpan(column);
      // columns that touch lie half a pixel over each other, so no thin line shows between them
      context.roundRect(left + column * columnWidth + gap / 2 - (gap ? 0 : 0.5), top, columnWidth - gap + (gap ? 0 : 1), Math.max(0, bottom - top), (columnWidth - gap) / 2);
    }
    context.clip();
    drawPicture();
    context.restore();
  }

  // The upper and lower ends of all faces that reach into a column, or null when none does.
  const findFaceSpan = (faceBoxList, left, right) => {
    const inside = faceBoxList.filter((box) => box.left < right && box.right > left);

    return inside.length === 0 ? null : {top: Math.min(...inside.map((box) => box.top)), bottom: Math.max(...inside.map((box) => box.bottom))};
  };

  const loadFont = async () => {
    await document.fonts.ready;
    await document.fonts.load(`40px "${FONT}"`);

    return FONT;
  };

  // The look of a photo run (`PosterKit.definePhotoRun`) with the place and the year of an event
  const SOUND_LOOK = {
    ...POSTER_LOOK,
    labelList: [{key: "place", px: 112}, {key: "year", px: 112, alonePx: 180, className: "is-lemon"}],
    loadFont,
    printPhoto: printInDaylight,
    makeLine: makeSoundLine,
    makeGrain: null,
  };

  window.SoundKit = {INK, TINTS, PAGES, STRING_COLOURS, SOUND_LOOK, loadFont, printInDaylight, fillPage, makeCalmVoice, makeSoundLine, clipToColumns, findFaceSpan,
                     readRowShare: () => readRowShare(FONT)};
})();
