// The scenes the Studio's page makes from the tools' examples, for the tests that draw them. Reads {entryList, resolutionList} as JSON from its
// input (`entryList` as the Studio's server lists the tools) and prints [{tool, resolution, scene}], one for each tool in each frame.
import {buildSceneFromTemplate} from "../../studio/web/src/project_model.js";

let input = "";
for await (const part of process.stdin) {
  input += part;
}
const {entryList, resolutionList} = JSON.parse(input);
const sceneList = entryList.flatMap((entry) => resolutionList.map((resolution) => (
  {tool: entry.name, resolution, scene: buildSceneFromTemplate(entry, "scene-1", "New scene", resolution)})));
process.stdout.write(JSON.stringify(sceneList));
