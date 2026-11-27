// The use cases the tool picker sorts the tools into. The list is not written here: it is the program's own, in
// `agent-context/tool_groups.json`, the file the workers' tool index is written from too, so the picker
// and the workers see one list. A use case is a topic a video starts from; each tool is the home of one use case (under
// "All" the picker shows it there) and may serve others (their chips show it with the others). A tool no use case is the
// home of (a new one) shows under "More" until it is added to the file, and the tests name every tool that is missing.
import toolGroupFile from "../../../agent-context/tool_groups.json" with {type: "json"};

function readNames(toolList) {
  return toolList.map((entry) => entry.tool);
}

export const TOOL_GROUPS = toolGroupFile.use_cases.map((useCase) => ({
  id: useCase.id,
  name: useCase.title,
  homeTools: readNames(useCase.tools),
  tools: [...readNames(useCase.tools), ...readNames(useCase.also)],
}));

export const OTHER_GROUP = "More";
// Give me the name of the use case a tool is the home of.
export function findToolGroup(toolName) {
  const found = TOOL_GROUPS.find((group) => group.homeTools.includes(toolName));
  return found ? found.name : OTHER_GROUP;
}

// Give me the use cases the tools of a catalogue are the home of, in the picker's order, each with its tool entries; the empty ones are left out.
export function groupTools(entryList) {
  const groupList = [...TOOL_GROUPS.map((group) => group.name), OTHER_GROUP];
  return groupList
    .map((name) => ({name, entries: entryList.filter((entry) => findToolGroup(entry.name) === name)}))
    .filter((group) => group.entries.length > 0);
}

// Give me the names of the picker's chips: every use case that has a tool in the catalogue (at home or as one that serves it),
// in the picker's order, and "More" when a tool has no home.
export function listGroupNames(entryList) {
  const names = TOOL_GROUPS.filter((group) => entryList.some((entry) => group.tools.includes(entry.name))).map((group) => group.name);
  const hasHomeless = entryList.some((entry) => findToolGroup(entry.name) === OTHER_GROUP);
  return hasHomeless ? [...names, OTHER_GROUP] : names;
}

// Give me one use case with every tool of the catalogue that serves it, at home or not.
export function listGroupTools(entryList, groupName) {
  const group = TOOL_GROUPS.find((candidate) => candidate.name === groupName);
  if (!group) {
    return {name: groupName, entries: entryList.filter((entry) => findToolGroup(entry.name) === OTHER_GROUP)};
  }
  return {name: group.name, entries: entryList.filter((entry) => group.tools.includes(entry.name))};
}
