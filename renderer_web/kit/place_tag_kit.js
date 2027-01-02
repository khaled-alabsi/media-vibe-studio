// The tag that names a year, a date or a name in the place tools (`footage_mix`, `spotlight_photo`, `place_dive`,
// `screen_recording`): one look in every tool of a video and one place, the top left corner, where it blocks no view. A
// scene's `tag` setting, which a style sets for all its videos, picks the look and the corner:
//   - look `plate` (the default): the words on a dark plate with an accent bar on its left; it rises in as it fades in.
//   - look `line`: the words alone, bold capitals over an accent line, with a dark shadow and a soft dark glow behind them
//     that keep them readable on any picture, a white sky too; the line draws from the left and the words are wiped in.
//   - look `sign`: the words on a blue enamel station sign with a cream edge and two screws, the sign the night train's scenes carry
//     (train_kit.css), with no bar and no line; it rises in as the plate does. The page awaits `loadLetters` before it makes the tag.
//   - look `bare`: the words alone, heavy white letters straight on the picture with a soft dark shadow, no plate, no bar and no line:
//     the discovery videos' look, so that they do not wear the actor videos' plate; it rises in as the plate does.
//   - left, top: in a tall frame, the tag's top left corner in px from the frame's left and top. Left out: 120 and 120, the
//     corner with a small equal margin (constitution rule 8 lets the tag stand above row 240). In a wide frame each tool
//     gives its usual edge.
// It comes in at its word and fades out when its piece leaves.
(function () {
  const TALL_LEFT_PX = 120;               // the Short's safe frame: a phone's player cuts about 100 px off each side
  const TALL_TOP_PX = 120;                // the corner, with the same margin as the side: constitution rule 8 lets the tag stand above row 240
  const LOOKS = ["plate", "line", "sign", "bare"];   // the looks a `tag` setting can name; the first is the default
  const SIGN_FACE = "Limelight";          // the letters of the night train's station signs (train_kit.js)
  const FONT_PX = 56;
  const BARE_FONT_PX = 88;                // the bare look stands without a plate, so its words are larger
  const MIN_FONT_PX = 40;                // a long tag shrinks to fit its line, never under this (a Short's least is 34)
  const IN_SECONDS = 0.35;
  const OUT_SECONDS = 0.25;
  const RISE_PX = 18;                     // the plate comes up this far as it fades in
  const GLOW_REACH_PX = 80;               // the line look's glow reaches at most this far past its words (64 px right, 48 left, 36 up)
  const STYLE_TEXT = `
    .place-tag { position: absolute; display: none; box-sizing: border-box; color: #fff; white-space: nowrap; z-index: 20;
                 pointer-events: auto; font: 700 ${FONT_PX}px/1.15 "Inter", sans-serif; }
    .place-tag.look-plate { padding: 12px 24px 14px 32px; border-radius: 6px; background: rgba(10, 10, 12, 0.62);
                            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35); }
    .place-tag.look-plate::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 10px; border-radius: 6px 0 0 6px;
                                    background: var(--place-tag-accent, #f2b84b); }
    .place-tag .place-tag-small-s { text-transform: none; }
    .place-tag.look-line { padding: 0 6px 22px 0; text-transform: uppercase; letter-spacing: 0.06em;
                           text-shadow: 0 2px 4px rgba(0, 0, 0, 0.9), 0 0 18px rgba(0, 0, 0, 0.85), 0 4px 32px rgba(0, 0, 0, 0.7); }
    .place-tag.look-line::before { content: ""; position: absolute; z-index: -1; left: -48px; right: -64px; top: -36px; bottom: -28px;
                                   background: radial-gradient(closest-side, rgba(0, 0, 0, 0.5), rgba(0, 0, 0, 0)); }
    .place-tag.look-line::after { content: ""; position: absolute; left: 0; bottom: 0; height: 8px; border-radius: 4px;
                                  width: calc(100% * var(--place-tag-drawn, 1)); background: var(--place-tag-accent, #f2b84b);
                                  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.6); }
    .place-tag.look-bare { padding: 0 6px 6px 0; font-size: ${BARE_FONT_PX}px; line-height: 1; letter-spacing: -0.02em;
                           text-shadow: 0 2px 4px rgba(0, 0, 0, 0.75), 0 0 22px rgba(0, 0, 0, 0.7), 0 6px 44px rgba(0, 0, 0, 0.55); }
    @font-face { font-family: "${SIGN_FACE}";src: url("../../assets/downloaded/fonts/Limelight-Regular.ttf"); }
    .place-tag.look-sign { padding: 10px 46px 14px; border: 7px solid #f6ecd2; border-radius: 18px; color: #f6ecd2;
                           font-family: "${SIGN_FACE}", "Inter", serif; font-weight: 400; letter-spacing: 0.015em;
                           background: radial-gradient(circle at 20px 50%, #f6ecd2 5px, transparent 6px),
                                       radial-gradient(circle at calc(100% - 20px) 50%, #f6ecd2 5px, transparent 6px),
                                       linear-gradient(135deg, #2a5b98 0%, #15355f 35%, #0e2646 100%);
                           box-shadow: 0 12px 30px rgba(0, 0, 0, 0.6), inset 0 0 16px rgba(0, 0, 0, 0.4); }`;
  const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
  const smoothstep = (share) => {
    const value = clamp(share, 0, 1);
    return value * value * (3 - 2 * value);
  };

  // the s after a year's digits ("1960s"): the line look sets every letter in capitals, and "1960S" is not written as the voice
  // says "nineteen sixties" (constitution rule 12), so that s stays small
  const DECADE_S = /(?<=\d)s\b/g;

  // Put `text` into the tag `element`, the s of each decade in a span the capitals leave small.
  function fillTagWords(element, text) {
    let last = 0;
    for (const match of text.matchAll(DECADE_S)) {
      element.append(text.slice(last, match.index));
      element.append(Object.assign(document.createElement("span"), {className: "place-tag-small-s", textContent: "s"}));
      last = match.index + 1;
    }
    element.append(text.slice(last));
  }

  function addStyle() {
    if (document.getElementById("place-tag-style")) {
      return;
    }
    const style = Object.assign(document.createElement("style"), {id: "place-tag-style", textContent: STYLE_TEXT});
    document.head.appendChild(style);
  }

  // Load the letters the scene's `tag` setting draws with, before a tag is measured: a font loads only once something asks for it.
  async function loadLetters(setting) {
    if (setting?.look !== "sign") {
      return;
    }
    addStyle();
    await document.fonts.load(`${FONT_PX}px "${SIGN_FACE}"`);
  }

  // A tag of `text` in `parent`, at the top left corner: {element, left, top}. `isTall` is the frame's shape (kit.contentArea());
  // `wideEdge` {left, top} is the tool's own corner in a wide frame. `setting` is the scene's `tag` ({look, left, top}, each
  // part optional). Words that do not fit one line at MIN_FONT_PX, and a look the kit does not draw, are refused.
  function makeTag({parent, text, frameWidth, isTall, wideEdge, accent, toolName, setting = null}) {
    addStyle();
    const look = setting?.look ?? LOOKS[0];
    if (!LOOKS.includes(look)) {
      throw new Error(`${toolName}: the tag look "${look}" is not one of ${LOOKS.join(", ")}`);
    }
    const element = Object.assign(document.createElement("div"), {className: `place-tag look-${look}`});
    element.dir = "auto";                 // words that start with Arabic read right to left ("663 مليون دولار": the number first, at the right)
    fillTagWords(element, text);
    element.dataset.look = look;
    if (accent) {
      element.style.setProperty("--place-tag-accent", accent);
    }
    parent.appendChild(element);
    element.style.display = "block";
    const left = isTall ? (setting?.left ?? TALL_LEFT_PX) : wideEdge.left;
    const top = isTall ? (setting?.top ?? TALL_TOP_PX) : wideEdge.top;
    const room = frameWidth - 2 * left;
    let size = look === "bare" ? BARE_FONT_PX : FONT_PX;
    while (element.offsetWidth > room && size > MIN_FONT_PX) {
      size -= 2;
      element.style.fontSize = `${size}px`;
    }
    if (element.offsetWidth > room) {
      throw new Error(`${toolName}: the tag "${text}" does not fit one line at ${MIN_FONT_PX} px; write it shorter`);
    }
    Object.assign(element.style, {left: `${left}px`, top: `${top}px`, display: "none"});

    return {element, left, top};
  }

  // How much of the tag shows at `time`: it rises in from `start` and fades out from `end` (Infinity: it stays).
  function findShownShare(time, start, end) {
    const comeIn = smoothstep((time - start) / IN_SECONDS);
    const goOut = end === Infinity ? 1 : 1 - smoothstep((time - end) / OUT_SECONDS);
    return time < start ? 0 : Math.min(comeIn, goOut);
  }

  // Draw the tag's entrance at `comeIn` (0 not begun, 1 whole), in its own look: the plate rises as it fades in; the line
  // draws from the left and the words are wiped in behind it.
  function drawEntrance(element, comeIn) {
    if (element.dataset.look === "line") {
      element.style.setProperty("--place-tag-drawn", String(comeIn));
      // the wipe's edge runs from the words' left to past the glow's right; once whole, nothing is clipped, so the glow
      // keeps its soft edges
      const hidden = 1 - comeIn;
      element.style.clipPath = comeIn >= 1 ? "none"
        : `inset(-${GLOW_REACH_PX}px calc((100% + ${GLOW_REACH_PX}px) * ${hidden} - ${GLOW_REACH_PX}px) -${GLOW_REACH_PX}px -${GLOW_REACH_PX}px)`;
      element.style.opacity = comeIn > 0 ? "1" : "0";
      return;
    }
    element.style.opacity = String(comeIn);
    element.style.transform = `translateY(${RISE_PX * (1 - comeIn)}px)`;
  }

  // Draw the tag at `time`; give me the share of it that shows.
  function drawTag(element, time, start, end) {
    const shown = findShownShare(time, start, end);
    const comeIn = time < start ? 0 : smoothstep((time - start) / IN_SECONDS);
    const goOut = end === Infinity ? 1 : 1 - smoothstep((time - end) / OUT_SECONDS);
    element.style.display = shown > 0 ? "block" : "none";
    drawEntrance(element, comeIn);
    element.style.opacity = String(Math.min(Number(element.style.opacity), goOut));
    return shown;
  }

  window.PlaceTagKit = {TALL_LEFT_PX, TALL_TOP_PX, LOOKS, FONT_PX, MIN_FONT_PX, IN_SECONDS, OUT_SECONDS, loadLetters, makeTag, findShownShare,
                        drawEntrance, drawTag};
})();
