// Features: the tool picker's groups are the program's use cases, read from the one file the workers' tool index is written
// from (`agent-context/tool_groups.json`): under "All" each tool stands once, at its home use case; a use
// case's chip also shows the tools that serve it from another home; a tool no use case is the home of shows under "More".
// Run: node --test studio/tests/tool_groups.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync, readdirSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {findToolGroup, groupTools, listGroupNames, listGroupTools, OTHER_GROUP, TOOL_GROUPS} from "../web/src/tool_groups.js";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const GROUP_FILE = path.resolve(HERE, "../../agent-context/tool_groups.json");
const TEMPLATE_DIR = path.resolve(HERE, "../../renderer_web/templates");
const GROUPS_SOURCE = path.resolve(HERE, "../web/src/tool_groups.js");
const readProgramTools = () => readdirSync(TEMPLATE_DIR).filter((name) => name.endsWith(".contract.json")).map((name) => name.replace(".contract.json", ""));

test("the picker's groups are the use cases of the program's grouping file, in its order, each with its home and serving tools", () => {
  const fileGroups = JSON.parse(readFileSync(GROUP_FILE, "utf8")).use_cases;
  assert.deepEqual(TOOL_GROUPS.map((group) => group.name), fileGroups.map((useCase) => useCase.title));
  assert.deepEqual(TOOL_GROUPS.map((group) => group.homeTools), fileGroups.map((useCase) => useCase.tools.map((entry) => entry.tool)));
  assert.deepEqual(TOOL_GROUPS.map((group) => group.tools), fileGroups.map((useCase) => [...useCase.tools, ...useCase.also].map((entry) => entry.tool)));
});

test("tool_groups.js holds no list of tools of its own", () => {
  const source = readFileSync(GROUPS_SOURCE, "utf8");
  const quoted = readProgramTools().filter((name) => source.includes(`"${name}"`) || source.includes(`'${name}'`));
  assert.deepEqual(quoted, [], `tool_groups.js names these tools itself instead of reading tool_groups.json: ${quoted.join(", ")}`);
});

test("under All a tool stands once, at its home; the chip of a use case it serves shows it too", () => {
  const entries = [{name: "scatter"}, {name: "tree"}];
  const homeGroups = groupTools(entries);
  assert.deepEqual(homeGroups.map((group) => [group.name, group.entries.map((entry) => entry.name)]),
                   [["Statistics and probability", ["scatter"]], ["Ideas, comparisons and hierarchies", ["tree"]]]);
  const learning = listGroupTools(entries, "Machine learning and clustering");
  assert.deepEqual(learning.entries.map((entry) => entry.name), ["scatter", "tree"], "both serve machine learning, neither is at home there");
  assert.equal(findToolGroup("scatter"), "Statistics and probability");
});

test("a chip stands for every use case that has a tool of the catalogue, at home or serving, and More for a tool with no home", () => {
  const names = listGroupNames([{name: "scatter"}, {name: "brand_new_tool"}]);
  assert.ok(names.includes("Machine learning and clustering"), "a use case with no home tool of the catalogue still has its chip");
  assert.ok(names.includes("Statistics and probability"));
  assert.equal(names.at(-1), OTHER_GROUP);
  assert.deepEqual(listGroupTools([{name: "brand_new_tool"}, {name: "pie"}], OTHER_GROUP).entries.map((entry) => entry.name), ["brand_new_tool"]);
  assert.deepEqual(listGroupNames([{name: "pie"}]).includes(OTHER_GROUP), false);
});

test("every web tool of the program is in a use case of the picker, at home", () => {
  const missing = readProgramTools().filter((name) => findToolGroup(name) === OTHER_GROUP);
  assert.deepEqual(missing, [], `these tools are the home of no use case of tool_groups.json: ${missing.join(", ")}`);
});
