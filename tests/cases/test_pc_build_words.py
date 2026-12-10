"""A PC build's words can be read in a dark theme: its board is always light, and its title stands clear of the model."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

DATA = {"model": {"id": "qwen", "title": "Qwen4-35B-A3B", "note": "36.2 GB"},
        "blocks": [{"id": "gpu1", "title": "RTX 5060 Ti", "kind": "card", "gb": 16},
                   {"id": "ram", "title": "Main memory", "kind": "ram", "gb": 48}],
        "parts": [{"id": "model", "title": "Model", "kind": "model",
                   "place": [{"block": "gpu1", "gb": 11.0}, {"block": "ram", "gb": 19.1}]}]}
SHOWN = [(1, {"action": "show"}), (2, {"action": "label", "targets": ["gpu1", "ram"]}),
         (3, {"action": "fill", "targets": ["model"]}), (3, {"action": "mark", "targets": ["ram"], "text": "Experts here"}),
         (3, {"action": "mark", "targets": ["qwen"], "text": "One model"})]
# every shown word whose colour is too close to what is painted behind it (3 to 1 is the least for large bold letters),
# and how far the title reaches over the model's cartridge
READ_SCRIPT = """
  const light = (colour) => {
    const [r, g, b] = colour.match(/[\\d.]+/g).slice(0, 3).map(Number).map((v) => {
      v /= 255;
      return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const behind = (element) => {
    const own = getComputedStyle(element).backgroundColor;
    if (own !== "rgba(0, 0, 0, 0)") return own;
    const box = element.getBoundingClientRect();
    for (const hit of document.elementsFromPoint(box.left + box.width / 2, box.top + box.height / 2)) {
      if (hit instanceof SVGElement && !element.contains(hit)) {
        const style = getComputedStyle(hit);
        if (style.fill.startsWith("rgb") && Number(style.fillOpacity) > 0.5) return style.fill;
      }
    }
    return null;
  };
  const faint = [];
  for (const element of document.querySelectorAll(".word, .d2v-header")) {
    const style = getComputedStyle(element);
    const back = element.textContent.trim() && Number(style.opacity) > 0.5 && style.visibility !== "hidden" && behind(element);
    if (!back) continue;
    const [high, low] = [light(style.color), light(back)].sort((a, b) => b - a);
    const ratio = (high + 0.05) / (low + 0.05);
    if (ratio < 3) faint.push(`${element.textContent} ${ratio.toFixed(1)}`);
  }
  const title = document.querySelector(".d2v-header").getBoundingClientRect();
  const name = document.querySelector(".cart-name").getBoundingClientRect();
  const cartridge = [...document.querySelectorAll("#art rect")].map((r) => r.getBoundingClientRect())
    .find((box) => box.left <= name.left && box.right >= name.right && box.width < name.width * 2 && box.height > 600);
  return {faint, over: cartridge ? Math.round(title.bottom - cartridge.top) : null};
"""


def test_every_word_of_a_pc_build_can_be_read_in_a_dark_theme_defect():
    # Defect: the board is always light but the words took the theme's colours, so a dark theme drew the title, the card's
    # name and the key in near-white on it, and white words on a yellow part. The title also lay over the cartridge.
    cases = [make_case("pc_build", DATA, SHOWN, READ_SCRIPT, time=8.5, resolution=size) for size in (WIDE, TALL)]
    for frame_name, found in zip(("wide", "tall"), probe(cases)):
        if found is None:
            continue
        harness.check(f"no word is faint on what is behind it, {frame_name} frame", not found["faint"], str(found["faint"]))
        if frame_name == "wide":     # a tall frame fits the whole board under its title
            harness.check("the title stands clear of the model's cartridge, wide frame",
                          found["over"] is not None and found["over"] <= 0, str(found["over"]))
