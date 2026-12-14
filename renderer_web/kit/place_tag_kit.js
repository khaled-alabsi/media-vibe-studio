// The tag that names a year, a date or a name in the place tools (`footage_mix`, `spotlight_photo`, `place_dive`): one look in
// every tool (a dark plate with an accent bar, the same font, size and weight) and one place, the top left corner, where it
// blocks no view. In a tall frame its top and left edges stand 120 px from the frame's top and left, the corner with a small
// equal margin (constitution rule 8 lets it stand above row 240); in a wide frame each tool gives its usual edge. It rises in at its word and
// fades out when its piece leaves.
(function () {
  const TALL_LEFT_PX = 120;               // the Short's safe frame: a phone's player cuts about 100 px off each side
  const TALL_TOP_PX = 120;                // the corner, with the same margin as the side: constitution rule 8 lets the tag stand above row 240
  const FONT_PX = 56;
  const MIN_FONT_PX = 40;                 // a long tag shrinks to fit its line, never under this (a Short's least is 34)
  const IN_SECONDS = 0.35;
  const OUT_SECONDS = 0.25;
  const RISE_PX = 18;                     // the tag comes up this far as it fades in
  const STYLE_TEXT = `
    .place-tag { position: absolute; display: none; box-sizing: border-box; padding: 12px 24px 14px 32px; border-radius: 6px;
                 background: rgba(10, 10, 12, 0.62); color: #fff; font: 700 ${FONT_PX}px/1.15 "Inter", sans-serif;
                 white-space: nowrap; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35); z-index: 20; pointer-events: none; }
    .place-tag::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 10px; border-radius: 6px 0 0 6px;
                         background: var(--place-tag-accent, #f2b84b); }`;
  const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
  const smoothstep = (share) => {
    const value = clamp(share, 0, 1);
    return value * value * (3 - 2 * value);
  };

  function addStyle() {
    if (document.getElementById("place-tag-style")) {
      return;
    }
    const style = Object.assign(document.createElement("style"), {id: "place-tag-style", textContent: STYLE_TEXT});
    document.head.appendChild(style);
  }

  // A tag of `text` in `parent`, at the top left corner: {element, left, top}. `isTall` is the frame's shape (kit.contentArea());
  // `wideEdge` {left, top} is the tool's own corner in a wide frame. Words that do not fit one line at MIN_FONT_PX are refused.
  function makeTag({parent, text, frameWidth, isTall, wideEdge, accent, toolName}) {
    addStyle();
    const element = Object.assign(document.createElement("div"), {className: "place-tag", textContent: text});
    if (accent) {
      element.style.setProperty("--place-tag-accent", accent);
    }
    parent.appendChild(element);
    element.style.display = "block";
    const left = isTall ? TALL_LEFT_PX : wideEdge.left;
    const top = isTall ? TALL_TOP_PX : wideEdge.top;
    const room = frameWidth - 2 * left;
    let size = FONT_PX;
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

  // Draw the tag at `time`; give me the share of it that shows.
  function drawTag(element, time, start, end) {
    const shown = findShownShare(time, start, end);
    const comeIn = smoothstep((time - start) / IN_SECONDS);
    element.style.display = shown > 0 ? "block" : "none";
    element.style.opacity = String(shown);
    element.style.transform = `translateY(${RISE_PX * (1 - comeIn)}px)`;
    return shown;
  }

  window.PlaceTagKit = {TALL_LEFT_PX, TALL_TOP_PX, FONT_PX, MIN_FONT_PX, IN_SECONDS, OUT_SECONDS, makeTag, findShownShare, drawTag};
})();
