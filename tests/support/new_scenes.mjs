// The scenes the Studio's page makes from the tools' examples, for the tests that draw them. Reads {entryList, resolutionList} as JSON from its
// input (`entryList` as the Studio's server lists the tools) and prints [{tool, resolution, scene}], one for each tool in each frame the
// page offers it in. With a `changeList` ([{tool, set, remove, group}]) it prints one for each change instead: the tool's example with every
// action it has, its content then changed as the form changes it (`set` boxes, `remove` parts, `group` the boxes of its other way).
import {isMadeForFrame} from "../../studio/web/src/frame_shape.js";
import {carryKeyGroup} from "../../studio/web/src/kind_change.js";
import {buildSceneFromTemplate, changeSceneContent} from "../../studio/web/src/project_model.js";

let input = "";
for await (const part of process.stdin) {
  input += part;
}
const {entryList, resolutionList, changeList} = JSON.parse(input);

// Give me the tool's example with one change of its content: `remove` and the boxes of the way it was filled in go, `set` comes.
function buildChangedScene(entry, {set = {}, remove = [], group}, resolution) {
  const scene = buildSceneFromTemplate({...entry, example: {...entry.example, starts_with: undefined}}, "scene-1", "New scene", resolution);
  const otherKeyList = group ? entry.dataSchema.anyOf.flatMap((one) => one.required) : [];
  const kept = Object.fromEntries(Object.entries(scene.data).filter(([key]) => ![...remove, ...otherKeyList].includes(key)));
  return changeSceneContent(entry, scene, {...kept, ...(group ? carryKeyGroup(scene.data, group) : {}), ...set});
}

const makeSceneList = (entry, resolution) => (changeList ? changeList.filter((change) => change.tool === entry.name)
  .map((change) => buildChangedScene(entry, change, resolution)) : [buildSceneFromTemplate(entry, "scene-1", "New scene", resolution)]);
const sceneList = entryList.flatMap((entry) => resolutionList.filter((resolution) => isMadeForFrame(entry, resolution))
  .flatMap((resolution) => makeSceneList(entry, resolution).map((scene) => ({tool: entry.name, resolution, scene}))));
process.stdout.write(JSON.stringify(sceneList));
