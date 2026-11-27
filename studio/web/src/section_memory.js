// Which sections of a scene's details a user has opened or folded, remembered per scene (in this browser only, a
// convenience: a page with no storage opens every section as its default says).
const KEY_START = "mvs-open-sections:";

// Give me the sections the user set for one scene as {title: isOpen}, or {} when none was set or storage is not there.
export function readSectionStates(sceneKey, storage = globalThis.localStorage) {
  try {
    const parsed = JSON.parse(storage.getItem(KEY_START + sceneKey) || "{}");
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
  } catch {
    return {};
  }
}

// Remember that one section of a scene is open or folded; storage that is full or missing changes nothing.
export function writeSectionState(sceneKey, title, isOpen, storage = globalThis.localStorage) {
  try {
    storage.setItem(KEY_START + sceneKey, JSON.stringify({...readSectionStates(sceneKey, storage), [title]: isOpen}));
  } catch {
    // the page works without the memory
  }
}

// Whether a section shows open: what the user set for this scene, else the section's own default.
export function isSectionOpen(sceneKey, title, isOpenByDefault, storage = globalThis.localStorage) {
  const states = readSectionStates(sceneKey, storage);
  return typeof states[title] === "boolean" ? states[title] : isOpenByDefault;
}
