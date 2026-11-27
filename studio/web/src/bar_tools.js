// Which tools the component bar offers for a new scene: the ones the project already uses most first, then the usual ones.

export const QUICK_TOOLS = ["chalkboard", "text_card", "pie", "flowchart", "terminal", "map"];   // the tools offered before a project uses any
export const QUICK_TOOL_COUNT = 6;

// Give me the tools the bar offers: the ones the project's scenes use most first (the more scenes, the earlier; the same
// count keeps the order of the first scene that uses it), then the usual ones, QUICK_TOOL_COUNT in all.
export function listBarTools(project, templateNames) {
  const countDict = new Map();
  for (const scene of project.scenes) {
    countDict.set(scene.template, (countDict.get(scene.template) || 0) + 1);
  }
  const usedList = [...countDict.keys()].sort((first, second) => countDict.get(second) - countDict.get(first));
  return [...usedList, ...QUICK_TOOLS].filter((name, index, all) => templateNames.includes(name) && all.indexOf(name) === index)
    .slice(0, QUICK_TOOL_COUNT);
}
