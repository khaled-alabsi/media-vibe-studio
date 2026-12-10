import fs from "node:fs";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {cleanSvg, findSvgParts} from "../../src/svg_parts.js";

const svg = fs.readFileSync(path.resolve(import.meta.dirname, "../e2e/fixtures/svg_drawing.svg"), "utf8");

describe("the parts of an SVG drawing", () => {
  it("takes out a script and an event handler and keeps the drawing", () => {
    const clean = cleanSvg(svg);
    expect(clean).not.toContain("script");
    expect(clean).not.toContain("onclick");
    expect(clean).toContain("cup-body");
    expect(clean).toContain("<rect");
  });

  it("lists every group and every element with an id, in drawing order, and names a group without an id by its number", () => {
    const {partList, markup} = findSvgParts(svg);
    expect(partList.map((part) => [part.tag, part.label])).toEqual([
      ["g", "cup"], ["path", "cup-body"], ["path", "cup-handle"], ["g", "Group 1"]]);
    expect(partList.map((part) => part.number)).toEqual([0, 1, 2, 3]);
    expect(markup).toContain("data-part=\"3\"");
  });

  it("drops the fixed width and height so the drawing fits its box, and keeps the viewBox", () => {
    const {markup} = findSvgParts(svg);
    const root = markup.slice(0, markup.indexOf(">"));
    expect(root).not.toMatch(/\swidth=/);
    expect(root).not.toMatch(/\sheight=/);
    expect(root.toLowerCase()).toContain("viewbox=\"0 0 200 200\"");
  });

  it("gives nothing for text that is not an SVG drawing", () => {
    expect(findSvgParts("<p>hello</p>")).toEqual({markup: "", partList: []});
  });
});
