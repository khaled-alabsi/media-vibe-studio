// A scene drawn with another tool, for as long as the page is open. The content always comes from what the person last wrote or changed, never
// from a look that was only passed through: what one look has no room for is there again in the next one, and going back brings the scene as it was.
import {isSameJob} from "./look_content.js";
import {changeSceneTemplate, joinWords, sayToolName} from "./project_model.js";
import {findFamily} from "./tool_families.js";

// Give me an empty memory: for each scene's id, {sourceList, arrival}. `sourceList` holds {scene, isExample} for each content the person left, the
// newest first; `arrival` is what the scene held when its present tool was chosen.
export function makeToolMemory() {
  return new Map();
}

// the content and the actions, without the words: words are kept through every change of the tool
const writeContent = (scene) => JSON.stringify([scene.data, scene.animations.map((animation) => animation.events || [])]);

// Give me `old`, a scene as it once was, with the present scene's words on its animations; an animation written since then stays after them.
function takePresentWords(old, scene) {
  const lastSpoken = scene.animations.reduce((found, animation, at) => (animation.words.trim() ? at + 1 : found), 0);
  const animations = [...Array(Math.max(old.animations.length, lastSpoken)).keys()].map((at) => {
    const events = old.animations[at]?.events || [];
    return scene.animations[at] ? {...scene.animations[at], events} : {...old.animations[at], words: "", events};
  });
  return {...scene, template: old.template, data: old.data, animations};
}

const MOST_NAMED = 3;      // so many things left out are named in the note, more are counted

// Give me what the note adds to "Drawn as …": what is left out of the new look, and what is shorter there.
function sayWhatChanged({leftCount, leftNames, shortCount, shortList}) {
  const isNamed = leftNames.length > 0 && leftNames.length <= MOST_NAMED;
  const things = isNamed ? joinWords(leftNames.map((name) => `“${name}”`)) : leftCount === 1 ? "1 item" : `${leftCount} items`;
  const left = leftCount === 0 ? "" : `${things} ${leftCount === 1 ? "is" : "are"} left out`;
  const short = shortCount === 0 ? "" : shortCount === 1 ? `A text was too long and is now “${shortList[0]}”` : `${shortCount} texts were too long and are shortened`;
  return [left, short].filter(Boolean).join(". ");
}

// Give me {scene, label, note} of `scene` drawn with `entry`, and write into `memory` what it held before. `isExample`: the scene still holds its
// tool's example, so there is nothing to carry over.
export function switchTool({scene, entry, resolution, project, isExample, memory}) {
  const {sourceList: oldSourceList, arrival} = memory.get(scene.id) ?? {sourceList: [], arrival: ""};
  const sourceList = arrival === writeContent(scene) ? oldSourceList : [{scene, isExample}, ...oldSourceList];

  // 1. The newest content this tool can show: its own as it was, or that of a tool of the same job
  let next = null;
  let note = "";
  let isNewerLeft = false;                       // a newer content of the same job is there that this tool cannot show
  for (const source of sourceList) {
    const present = takePresentWords(source.scene, scene);
    if (source.scene.template === entry.name) {
      next = {...changeSceneTemplate(scene, entry, resolution, project), data: present.data, animations: present.animations};
      note = isNewerLeft ? "It cannot show your last changes, so it shows what it held before" : "";
      break;
    }
    if (!source.isExample && !isNewerLeft && isSameJob(source.scene.template, entry.name)) {
      isNewerLeft = true;
      let carried = null;
      const changed = changeSceneTemplate(present, entry, resolution, project, {keepsContent: true, onCarried: (result) => { carried = result; }});
      if (carried) {
        next = changed;
        note = sayWhatChanged(carried);
        break;
      }
    }
  }

  // 2. Else its example
  const isSameFamily = findFamily(scene.template) !== null && findFamily(scene.template) === findFamily(entry.name);
  if (next === null) {
    next = changeSceneTemplate(scene, entry, resolution, project);
    note = isSameFamily && !sourceList[0]?.isExample ? "It cannot show your content, so it shows its example" : "";
  }
  memory.set(scene.id, {sourceList, arrival: writeContent(next)});

  return {scene: next, label: isSameFamily ? `Drawn as ${sayToolName(entry.name)}` : "Tool changed", note};
}
