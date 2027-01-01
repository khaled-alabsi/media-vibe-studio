// The one list of names this studio no longer uses. A project saved while they were still the names opens through
// `upgradeRetiredNames`; the page writes only the new names. Copy of src/utils/retired_names_utils.py on the server's side.
export const RETIRED_KEYS = {
  beats: "animations", beat: "animation", beat_number: "animation_number",
  concept: "playbook", taste: "videoType", tasteReason: "videoTypeReason",
};

// Give me a copy of any JSON value with every key of an object that is in RETIRED_KEYS renamed to its new name, at any depth
// (a scene's list of animations, an event's number, the tools' content). When an object holds both spellings, the new one is kept.
export function upgradeRetiredNames(value) {
  if (Array.isArray(value)) {
    return value.map(upgradeRetiredNames);
  }
  if (value === null || typeof value !== "object") {
    return value;
  }
  const upgraded = {};
  for (const [key, child] of Object.entries(value)) {
    const newKey = Object.hasOwn(RETIRED_KEYS, key) ? RETIRED_KEYS[key] : key;
    if (newKey !== key && Object.hasOwn(value, newKey)) {
      continue;
    }
    upgraded[newKey] = upgradeRetiredNames(child);
  }
  return upgraded;
}
