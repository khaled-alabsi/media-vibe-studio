// A pulled thing stays under the pointer: a page may draw its content larger than it is written (a small tree fills the frame), and a shift is
// drawn larger with it. How far a thing moves for each pixel is measured on the thing itself.

const PROBE_PX = 100;               // the shift tried on each axis to see how far the thing goes
const LEAST_AREA = 1e-6;            // a thing drawn flat on a line cannot be measured: it is shifted as asked

// Give me the function that says the `translate` which moves the element by (dx, dy) pixels of the page.
export function measurePull(element) {
  const before = element.style.translate;
  const readAt = (translate) => {
    element.style.translate = translate;
    const {left, top} = element.getBoundingClientRect();
    return {left, top};
  };
  const [start, across, down] = [readAt("0px 0px"), readAt(`${PROBE_PX}px 0px`), readAt(`0px ${PROBE_PX}px`)];
  element.style.translate = before;
  const [a, b] = [(across.left - start.left) / PROBE_PX, (across.top - start.top) / PROBE_PX];
  const [c, d] = [(down.left - start.left) / PROBE_PX, (down.top - start.top) / PROBE_PX];
  const area = a * d - b * c;
  return (dx, dy) => (Math.abs(area) < LEAST_AREA ? `${dx}px ${dy}px` : `${(d * dx - c * dy) / area}px ${(a * dy - b * dx) / area}px`);
}

// Give me the marked things that go along when the thing at `field` is pulled: itself, and in a tree every thing that hangs under it. One inside
// another is left out, since it moves with the one round it.
export function listPulledElements(markList, field) {
  const pulled = markList.filter((element) => {
    const own = element.getAttribute("data-field");
    return own === field || own.startsWith(`${field}.children.`);
  });
  return pulled.filter((element) => !pulled.some((other) => other !== element && other.contains(element)));
}
