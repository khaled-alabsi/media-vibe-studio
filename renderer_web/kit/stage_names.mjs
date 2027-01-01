// The names on the 3D stage (`stage_3d`): each stands beside its part, joined to it by a line, inside what a phone shows. They follow the part as the
// viewer moves, and two names on one side never lie over each other.
import {isRightToLeft} from "./right_to_left.mjs";

const NS = "http://www.w3.org/2000/svg", COME_SECONDS = 0.45, AWAY = 150, RISE = 90, GAP = 18;
const TALL_ROOM = {left: 120, right: 120, top: 250, bottom: 440}, WIDE_ROOM = {left: 100, right: 100, top: 80, bottom: 190};

export function layNames({room, lines, partList = [], width, height, kit}) {
  const edge = width < height ? TALL_ROOM : WIDE_ROOM;
  Object.entries({width, height, viewBox: `0 0 ${width} ${height}`}).forEach(([name, value]) => lines.setAttribute(name, value));
  const nameDict = new Map(partList.map((part, k) => {
    const box = Object.assign(document.createElement("div"), {className: "name", textContent: part.text});
    box.style.direction = isRightToLeft(part.text) ? "rtl" : "ltr";
    room.appendChild(box);
    const line = document.createElementNS(NS, "path"), dot = document.createElementNS(NS, "circle");
    Object.entries({fill: "none", stroke: "#ffffff", "stroke-width": 5, "stroke-linecap": "round", opacity: 0}).forEach(([name, value]) => line.setAttribute(name, value));
    Object.entries({r: 11, fill: "#ffffff", stroke: "rgba(18,22,27,.86)", "stroke-width": 5, opacity: 0}).forEach(([name, value]) => dot.setAttribute(name, value));
    lines.append(line, dot);
    kit.registerText(`parts.${k}.text`, box);
    kit.markField(box, `parts.${k}`, `parts.${k}.text`);
    return [part.id, {box, line, dot}];
  }));

  return {
    show(time, {nameList}) {
      const placedList = [];
      // from the highest part to the lowest, so the names stand in the order of their parts
      for (const {id, from, x, y, isSeen} of [...nameList].sort((one, other) => one.y - other.y)) {
        const {box, line, dot} = nameDict.get(id), come = isSeen ? Math.min(1, Math.max(0, (time - from) / COME_SECONDS)) : 0;
        const wide = box.offsetWidth, high = box.offsetHeight, isLeft = x < width / 2;
        const left = Math.min(width - edge.right - wide, Math.max(edge.left, isLeft ? x - AWAY - wide : x + AWAY));
        let top = Math.max(edge.top, y - RISE - high);
        for (const placed of placedList.filter((one) => one.left < left + wide && left < one.left + one.wide)) {
          top = Math.max(top, placed.top + placed.high + GAP);
        }
        top = Math.min(top, height - edge.bottom - high);
        if (come > 0) {
          placedList.push({left, wide, top, high});
        }
        const endX = Math.min(left + wide - 24, Math.max(left + 24, x)), endY = y > top + high ? top + high : top, part = come * come * (3 - 2 * come);
        box.style.transform = `translate(${left}px, ${top}px)`;
        box.style.opacity = Math.max(0, part * 2 - 1);
        box.style.visibility = part > 0.5 ? "visible" : "hidden";
        line.setAttribute("d", `M ${x} ${y} L ${x + (endX - x) * part} ${y + (endY - y) * part}`);
        line.setAttribute("opacity", part > 0 ? 1 : 0);
        dot.setAttribute("cx", x);
        dot.setAttribute("cy", y);
        dot.setAttribute("opacity", part > 0 ? 1 : 0);
      }
    },
  };
}
