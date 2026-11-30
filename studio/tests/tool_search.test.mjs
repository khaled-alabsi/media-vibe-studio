// The tool search finds a tool by any of its words, in any order and any form.
// Run: node --test studio/tests/tool_search.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {rankToolMatch} from "../web/src/tool_search.js";

const racing = {name: "Racing bars", description: "Bars that race over time: a ranking of things whose values change, period by period"};
const mindMap = {name: "Mind map", description: "Ideas around a centre"};

test("a word in another form or order still finds the tool defect", () => {
  // Defect: "race" found only the sankey and "bar chart" found nothing, because the search looked for the typed text whole.
  assert.equal(rankToolMatch(racing, "race"), 2);
  assert.equal(rankToolMatch(racing, "ranking bars"), 1);
  assert.equal(rankToolMatch(racing, "values period"), 1);
  assert.equal(rankToolMatch(racing, "pie"), 0);
});

test("spaces and capitals do not count, and an empty search shows every tool", () => {
  assert.equal(rankToolMatch(mindMap, "mindmap"), 2);
  assert.equal(rankToolMatch(mindMap, "MIND MAP"), 2);
  assert.equal(rankToolMatch(mindMap, "centre ideas"), 1);
  assert.equal(rankToolMatch(mindMap, "  "), 1);
});
