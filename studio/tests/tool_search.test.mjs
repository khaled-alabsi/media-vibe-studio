// The tool search finds a tool by any of its words, in any order and any form.
// Run: node --test studio/tests/tool_search.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {rankToolMatch, searchWordsOf} from "../web/src/tool_search.js";

const racing = {name: "Racing bars", description: "Bars that race over time: a ranking of things whose values change, period by period"};
const mindMap = {name: "Mind map", description: "Ideas around a centre"};

test("a word in another form or order still finds the tool defect", () => {
  // Defect: "race" found only the sankey and "bar chart" found nothing, because the search looked for the typed text whole.
  assert.equal(rankToolMatch(racing, "race"), 2);
  assert.equal(rankToolMatch(racing, "ranking bars"), 1);
  assert.equal(rankToolMatch(racing, "values period"), 1);
  assert.equal(rankToolMatch(racing, "pie"), 0);
});

test("the everyday word for a kind of picture finds the tools that draw it defect", () => {
  // Defect: "bar chart", "compare", "workflow" and "section" found tools only when a description happened to hold them.
  const found = (tool, search) => rankToolMatch({name: tool, description: "", words: searchWordsOf(tool)}, search);
  for (const [search, toolList] of [["bar chart", ["bars", "bar_panels", "racing_bars"]], ["compare", ["versus", "face_off", "duel_rows"]],
                                    ["workflow", ["flowchart", "process_path"]], ["section", ["chapter", "split_title"]]]) {
    for (const tool of toolList) {
      assert.equal(found(tool, search), 2, `${search} does not find ${tool}`);
    }
  }
  assert.equal(found("pie", "workflow"), 0);
  assert.equal(searchWordsOf("pie_that_is_not_there"), "");
});

// Defect: "pie" listed the board-game path and the laptop X-ray, whose descriptions only say "pieces". Fix: a typed word of
// up to three letters counts in a description only as a whole word, or its plural; a name still matches inside a word.
test("a short word does not match inside a longer word of a description defect", () => {
  const found = (description, search) => rankToolMatch({name: "Board path", description}, search);
  assert.equal(found("pieces that walk along the road", "pie"), 0);
  assert.equal(found("shares as a pie chart", "pie"), 1);
  assert.equal(found("two maps side by side", "map"), 1);
  assert.equal(rankToolMatch({name: "Chalkboard", description: ""}, "board"), 2);
});

test("spaces and capitals do not count, and an empty search shows every tool", () => {
  assert.equal(rankToolMatch(mindMap, "mindmap"), 2);
  assert.equal(rankToolMatch(mindMap, "MIND MAP"), 2);
  assert.equal(rankToolMatch(mindMap, "centre ideas"), 1);
  assert.equal(rankToolMatch(mindMap, "  "), 1);
});
