// The scenes the Studio's page makes from the tools' examples, for the tests that draw them. Reads {entryList, resolutionList} as JSON from its
// input (`entryList` as the Studio's server lists the tools) and prints [{tool, resolution, scene}], one for each tool in each frame the
// page offers it in. With a `changeList` ([{tool, set, remove, group}]) it prints one for each change instead: the tool's example with every
// action it has, its content then changed as the form changes it (`set` boxes, `remove` parts, `group` the boxes of its other way). With
// `isAdding` it prints, for each list of each tool's example, the scene after one Add in the form and after one Add in the bar over the
// picture, in the first frame the tool is made for: {tool, resolution, name, field: the new item's path, isUnseen, scene}; `isUnseen` is true
// where the contract says that no action brings a new item in (a drawing's part) or that the list holds steps (`data_steps`). With `isRemoving` it prints the scene after the bin is pressed on each thing of
// the example that its list can spare, in that same frame. With `isLooks` it prints, for
// each two tools of one family, the second one's scene holding the first one's example, as a click in the form's "Drawn as" makes it.
import {addBeside, readFieldSchema, readFieldValue, removeFieldItem, writeFieldValue} from "../../studio/web/src/field_pick.js";
import {isMadeForFrame} from "../../studio/web/src/frame_shape.js";
import {carryKeyGroup} from "../../studio/web/src/kind_change.js";
import {makeToolMemory, switchTool} from "../../studio/web/src/look_switch.js";
import {buildListItem, sayWhyFull} from "../../studio/web/src/new_item.js";
import {buildSceneFromTemplate, changeSceneContent, listIdWordByList, sayIdWordOfKey} from "../../studio/web/src/project_model.js";
import {applyMatchingRules, expandSchemaRefs, findPlaceNames, followPlaces, isCopiedList, isRecord} from "../../studio/web/src/schema_rules.js";
import {listCardEntries, listLooks} from "../../studio/web/src/tool_families.js";
import {followRules} from "../../studio/web/src/tool_rules.js";

let input = "";
for await (const part of process.stdin) {
  input += part;
}
const {entryList: listedEntryList, resolutionList, changeList, isAdding, isRemoving, isLooks} = JSON.parse(input);
const entryList = listedEntryList.map((entry) => ({...entry, dataSchema: expandSchemaRefs(entry.dataSchema)}));      // as the page takes them

// Give me the tool's example with one change of its content: `remove` and the boxes of the way it was filled in go, `set` comes.
function buildChangedScene(entry, {set = {}, remove = [], group}, resolution) {
  const scene = buildSceneFromTemplate({...entry, example: {...entry.example, starts_with: undefined}}, "scene-1", "New scene", resolution);
  const otherKeyList = group ? entry.dataSchema.anyOf.flatMap((one) => one.required) : [];
  const kept = Object.fromEntries(Object.entries(scene.data).filter(([key]) => ![...remove, ...otherKeyList].includes(key)));
  return changeSceneContent(entry, scene, {...kept, ...(group ? carryKeyGroup(scene.data, group) : {}), ...set});
}

// Give me the paths of the lists a person can add to: every list the content holds that is not full (as its holder's own choices limit it) and is
// no grid, no pair, no copy of another list and no list whose numbers follow another one, the first item of each looked into for lists of its own.
function listOpenLists(entry, data) {
  const found = [];
  const walk = (value, path, schema) => {
    if (Array.isArray(value)) {
      if (schema.grid_of || schema.matrix_by) {      // a matrix keeps the rows its kind has: the form offers no Add there
        return;
      }
      const isOpen = value.length > 0 && isRecord(schema.items) && sayWhyFull(schema, value, entry.dataSchema, data) === "" && !schema.prefixItems && !isCopiedList(entry.dataSchema, path)
        && findPlaceNames(schema, entry.dataSchema, data) === undefined && isRecord(schema.items);
      if (isOpen) {
        found.push(path);
      }
      walk(value[0], `${path}.0`, schema.items || {});
    } else if (isRecord(value)) {
      const fieldDict = applyMatchingRules(schema, value).properties || {};
      Object.entries(value).forEach(([key, child]) => walk(child, path === "" ? key : `${path}.${key}`, fieldDict[key] || {}));
      // a list that stands in place of a box the content holds (several photos in place of one) can be begun
      found.push(...Object.keys(fieldDict).filter((key) => path === "" && fieldDict[key].takes_over && value[key] === undefined));
    }
  };
  walk(data, "", entry.dataSchema);
  return found;
}

// Give me the scene after "+ Add" under the list at `path` in the form, or after "Add" in the bar with the list's last item picked.
function addToList(entry, scene, path, isBar) {
  const schema = entry.dataSchema;
  const listSchema = readFieldSchema(schema, path);
  const itemList = readFieldValue(scene.data, path) ?? [];
  const key = path.split(".").pop();
  if (isBar) {
    const made = addBeside(scene.data, `${path}.${itemList.length - 1}`, listSchema.shown_text ?? "label", schema);
    return made ? changeSceneContent(entry, scene, made.data) : null;
  }
  const holderPath = path.includes(".") ? path.slice(0, path.lastIndexOf(".")) : "";
  const item = buildListItem({listSchema, itemList, exampleList: readFieldValue(entry.example.data, path), idWord: listIdWordByList(entry)[key] ?? sayIdWordOfKey(key),
                              record: readFieldValue(scene.data, holderPath), dataSchema: schema, data: scene.data});
  const added = writeFieldValue(scene.data, path, [...itemList, item]);
  const followed = holderPath === "" ? followPlaces(schema, added, key, {kind: "add", index: itemList.length}) : added;
  return changeSceneContent(entry, scene, followed);
}

// Is a new item of the list nothing on the picture: one no action brings in, or a step a thing takes (a walk), which moves the thing and is none itself?
const isListUnseen = (listSchema) => listSchema.comes_with === "" || listSchema.data_steps !== undefined;

function listAddedScenes(entry, resolution) {
  const scene = buildSceneFromTemplate({...entry, example: {...entry.example, starts_with: undefined}}, "scene-1", "New scene", resolution);
  return listOpenLists(entry, scene.data).flatMap((path) => [false, true].map((isBar) => (
    {name: `${path} by ${isBar ? "the bar" : "the form"}`, isUnseen: isListUnseen(readFieldSchema(entry.dataSchema, path)), field: `${path}.${readFieldValue(scene.data, path)?.length ?? 1}`, scene: addToList(entry, scene, path, isBar)})))
    .filter((made) => made.scene !== null);
}

// Give me the paths of the things a person can take away: every item of each list that holds more than its fewest, the first item of each looked into.
function listRemovablePaths(entry, data) {
  const found = [];
  const walk = (value, path, schema) => {
    if (Array.isArray(value)) {
      if (!schema.grid_of && !schema.prefixItems && !isCopiedList(entry.dataSchema, path) && value.length > (schema.minItems ?? 0)) {
        found.push(...value.map((_, place) => `${path}.${place}`));
      }
      walk(value[0], `${path}.0`, schema.items || {});
    } else if (isRecord(value)) {
      const fieldDict = applyMatchingRules(schema, value).properties || {};
      Object.entries(value).forEach(([key, child]) => walk(child, path === "" ? key : `${path}.${key}`, fieldDict[key] || {}));
    }
  };
  walk(data, "", entry.dataSchema);
  return found;
}

// Give me the tool's example, with every action it has, after the bin is pressed on each of its things.
function listRemovedScenes(entry, resolution) {
  const scene = buildSceneFromTemplate({...entry, example: {...entry.example, starts_with: undefined}}, "scene-1", "New scene", resolution);
  return listRemovablePaths(entry, scene.data).flatMap((path) => {
    const data = removeFieldItem(scene.data, path, entry.dataSchema);
    // the page follows the tool's own rules after every change (`changeScene` in App.jsx)
    return data === null ? [] : [{name: `without ${path}`, scene: followRules(entry, scene, changeSceneContent(entry, scene, data, {isRemoval: true}))}];
  });
}

// Give me the tool's scenes that hold the example of each other look of its family that this frame offers.
function listLookScenes(entry, resolution) {
  return listLooks(entryList, entry.name).filter((from) => from.name !== entry.name && isMadeForFrame(from, resolution)).map((from) => {
    const scene = buildSceneFromTemplate({...from, example: {...from.example, starts_with: undefined}}, "scene-1", "New scene", resolution);
    return {name: `from ${from.name}`, scene: switchTool({scene, entry, resolution, project: null, isExample: false, memory: makeToolMemory()}).scene};
  });
}

function makeSceneList(entry, resolution) {
  if (isLooks) {
    return listLookScenes(entry, resolution);
  }
  if (isAdding) {
    return entry.name === "chalkboard" ? [] : listAddedScenes(entry, resolution);        // the chalkboard has a form and a row of its own
  }
  if (isRemoving) {
    return entry.name === "chalkboard" ? [] : listRemovedScenes(entry, resolution);
  }
  return (changeList ? changeList.filter((change) => change.tool === entry.name).map((change) => buildChangedScene(entry, change, resolution))
    : [entry, ...listCardEntries(entry).slice(1).map((card) => card.entry)].map((one) => buildSceneFromTemplate(one, "scene-1", "New scene", resolution)))
    .map((scene) => ({scene}));
}

const sceneList = entryList.flatMap((entry) => resolutionList.filter((resolution) => isMadeForFrame(entry, resolution))
  .slice(0, isAdding || isRemoving ? 1 : undefined).flatMap((resolution) => makeSceneList(entry, resolution).map((made) => ({tool: entry.name, resolution, ...made}))));
process.stdout.write(JSON.stringify(sceneList));
