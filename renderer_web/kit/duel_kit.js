// The shared part of the fight tools (`duel_poster`, `duel_files`, `duel_strip`, `duel_verdict`): timing curves, loading a picture
// whole, and a frame of a picture's own shape. A real photo is never cut, coloured or drawn over by these tools: its frame takes
// the photo's shape and the page is designed around it.
(function () {
  const FRAME_EDGE_PX = 14;          // the white edge of `.duel-frame`
  const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
  const mix = (from, to, share) => from + (to - from) * share;
  const findShare = (time, start, seconds) => clamp((time - start) / seconds);
  const smoothstep = (share) => {
    const value = clamp(share);

    return value * value * (3 - 2 * value);
  };
  // comes fast, goes a little too far and rests at 1
  const slam = (share) => {
    const left = clamp(share) - 1;

    return 1 + 2.1 * left ** 3 + 1.1 * left ** 2;
  };
  const toPictureUrl = (source) => (source.startsWith("/") && location.protocol === "file:" ? `file://${source}` : source);

  async function loadPicture(source) {
    const image = new Image();
    image.src = toPictureUrl(source);
    await image.decode();

    return {image, width: image.naturalWidth, height: image.naturalHeight};
  }

  // The largest size of the picture's own shape inside a box.
  function fitInside(picture, width, height) {
    const scale = Math.min(width / picture.width, height / picture.height);

    return {width: Math.round(picture.width * scale), height: Math.round(picture.height * scale)};
  }

  // A thick white frame holding the whole picture; `box` is the frame's outer place in the frame's pixels.
  function makeFrame(parent, picture, box) {
    const frame = Object.assign(document.createElement("div"), {className: "duel-frame"});
    const image = picture.image.cloneNode();
    // the white edge stands round the picture's own shape, so no photo is stretched by it
    const ratio = picture.image.naturalWidth / picture.image.naturalHeight;
    const innerWidth = Math.min(box.width - 2 * FRAME_EDGE_PX, (box.height - 2 * FRAME_EDGE_PX) * ratio);
    const width = innerWidth + 2 * FRAME_EDGE_PX;
    const height = innerWidth / ratio + 2 * FRAME_EDGE_PX;
    Object.assign(frame.style, {left: `${box.left + (box.width - width) / 2}px`, top: `${box.top + (box.height - height) / 2}px`, width: `${width}px`, height: `${height}px`});
    frame.append(image);
    parent.append(frame);

    return frame;
  }

  // An element with a class, its words and its style, appended to the parent.
  function makeElement(parent, className, text = "", style = {}) {
    const element = Object.assign(document.createElement("div"), {className, textContent: text});
    Object.assign(element.style, style);
    parent.append(element);

    return element;
  }

  // Shrink a line's type until it is no wider than `width`; refuse it by name under `least`.
  function fitLine(element, width, size, least, toolName) {
    let current = size;
    element.style.fontSize = `${current}px`;
    while (element.scrollWidth > width && current > least) {
      current -= 2;
      element.style.fontSize = `${current}px`;
    }
    if (element.scrollWidth > width) {
      throw new Error(`${toolName}: the words ${JSON.stringify(element.textContent)} do not fit ${width} px; make them shorter`);
    }
  }

  async function loadFonts() {
    await Promise.all([document.fonts.load('90px "Bangers"'), document.fonts.load('700 40px "Inter"'), document.fonts.ready]);
  }

  // The events of one action in the order they start, each with its start second.
  function listEvents(timeline, kit, action) {
    return timeline.events.filter((event) => event.action === action)
      .map((event) => ({event, start: kit.findEventStart(timeline, event), target: (event.targets || [])[0]}))
      .sort((first, second) => first.start - second.start);
  }

  window.DuelKit = {clamp, mix, findShare, smoothstep, slam, loadPicture, fitInside, makeFrame, makeElement, fitLine, loadFonts, listEvents};
})();
