// The picker of a ready-made diagram's kind offers every kind the chalkboard's contract names, each with a drawing in the theme's
// colours and a plain name, and no other.
// Run: node --test studio/tests/chart_kind_picker.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {CHART_KIND_NAMES} from "../web/src/chalkboard_model.js";
import {CHART_KIND_DRAWINGS, listKindChoices} from "../web/src/chart_kind_drawings.js";

const CONTRACT_FILE = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates/chalkboard.contract.json");
const CONTRACT = JSON.parse(readFileSync(CONTRACT_FILE, "utf8"));
const KIND_LIST = CONTRACT.data_schema.properties.cells.items.properties.chart.properties.kind.enum;
const SHAPE_TAGS = ["path", "circle", "rect", "polygon", "polyline"];

test("the picker offers the contract's kinds in the contract's order, each with its own plain name", () => {
  const choiceList = listKindChoices(KIND_LIST);
  assert.deepEqual(choiceList.map((choice) => choice.kind), KIND_LIST, "the kinds offered are the contract's, in its order");
  assert.deepEqual(Object.keys(CHART_KIND_NAMES).sort(), [...KIND_LIST].sort(), "every kind has a name and no other has");
  for (const choice of choiceList) {
    assert.equal(choice.name, CHART_KIND_NAMES[choice.kind], `${choice.kind} shows the name a teacher reads`);
  }
  assert.equal(new Set(choiceList.map((choice) => choice.name)).size, KIND_LIST.length, "no two kinds share a name");
});

test("every kind has a drawing, no kind outside the contract has one, and no drawing writes a colour code", () => {
  assert.deepEqual(Object.keys(CHART_KIND_DRAWINGS).sort(), [...KIND_LIST].sort());
  for (const kind of KIND_LIST) {
    const shapeList = CHART_KIND_DRAWINGS[kind];
    assert.ok(shapeList.length >= 2, `${kind} is drawn by at least two shapes`);
    for (const [tag, attributes] of shapeList) {
      assert.ok(SHAPE_TAGS.includes(tag), `${kind}: ${tag} is a shape the picker draws`);
      for (const [name, value] of Object.entries(attributes)) {
        assert.doesNotMatch(String(value), /#[0-9a-fA-F]{3,8}\b|\b(rgb|hsl)a?\(/, `${kind}: ${name} writes a colour code`);
      }
      for (const name of ["fill", "stroke"]) {
        if (attributes[name] !== undefined) {
          assert.match(attributes[name], /^(none|currentColor|var\(--mantine-color-[a-z-]+\))$/, `${kind}: ${name} takes the theme's colour`);
        }
      }
    }
  }
});

test("a kind the contract adds later still gets a choice, named by its own word", () => {
  const [choice] = listKindChoices(["new_shape"]);
  assert.equal(choice.name, "new shape");
  assert.deepEqual(choice.shapes, []);
});
