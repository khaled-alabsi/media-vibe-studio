// The kinds of model the server lists, in the words a person uses, and the helpers that sort and describe a list of models.

// kind: what `GET /v1/models` calls it; noun: how a sentence names the models of that kind
export const KIND_LIST = [
  {kind: "speech", noun: "speech"},
  {kind: "transcription", noun: "transcription"},
  {kind: "music", noun: "music"},
  {kind: "image", noun: "picture-drawing"},
  {kind: "background-removal", noun: "cut-out"},
  {kind: "pointing", noun: "point-finding"},
  {kind: "svg-drawing", noun: "SVG-drawing"},
  {kind: "presenter", noun: "presenter"},
];

export const MEMORY_GROUP_LIST = [
  {id: "loaded", title: "In memory now"},
  {id: "installed", title: "On disk"},
  {id: "unavailable", title: "Cannot run on this machine"},
  {id: "missing", title: "Not installed"},
];

export function findKindNoun(kind) {
  const found = KIND_LIST.find((entry) => entry.kind === kind);
  return found ? found.noun : kind;
}

// Give me the models of one kind, in the order the server listed them.
export function pickModelsOfKind(modelList, kind) {
  return modelList.filter((model) => model.kind === kind);
}

// Can this model be used here? It is installed, and the server says it can run on this machine (`available` is not false).
export function isUsable(model) {
  return model.installed !== false && model.available !== false;
}

// Give me the memory group a model is in: "loaded", "installed", "unavailable" (installed, but it cannot run on this machine)
// or "missing".
export function findMemoryGroup(model) {
  if (model.installed === false) {
    return "missing";
  }
  if (model.available === false) {
    return "unavailable";
  }
  return model.loaded === true ? "loaded" : "installed";
}

// Give me the line under a model that cannot be used: the server's reason, or the setup command for a missing model; "" when usable.
export function explainUnusable(model) {
  if (isUsable(model)) {
    return "";
  }
  if (model.unavailable_reason) {
    return model.unavailable_reason;
  }
  return model.installed === false
    ? "Not installed: run mvs setup-model-server on the server's machine."
    : "The server says this model cannot run on this machine.";
}

// Give me the models split by memory group, only the groups that hold a model, each with its title.
export function groupModelsByMemory(modelList) {
  return MEMORY_GROUP_LIST
    .map((group) => ({...group, modelList: modelList.filter((model) => findMemoryGroup(model) === group.id)}))
    .filter((group) => group.modelList.length > 0);
}

// Give me a size in the unit a person reads: "3.4 GB", "820 MB", "12 KB".
export function formatBytes(bytes) {
  if (bytes === null || bytes === undefined || Number.isNaN(Number(bytes))) {
    return "";
  }
  const value = Number(bytes);
  if (value >= 1e9) {
    return `${(value / 1e9).toFixed(value >= 1e10 ? 0 : 1)} GB`;
  }
  if (value >= 1e6) {
    return `${Math.round(value / 1e6)} MB`;
  }
  return `${Math.max(1, Math.round(value / 1e3))} KB`;
}

// Give me a length of time as "1 min 5 s" or "42 s".
export function formatSeconds(seconds) {
  const whole = Math.max(0, Math.round(seconds));
  const minutes = Math.floor(whole / 60);
  return minutes > 0 ? `${minutes} min ${whole % 60} s` : `${whole} s`;
}

// Give me the name to show for a model: its full name when the server sent the full record, else its id.
export function findModelName(model) {
  return model.name || model.id;
}

// Give me the hint line under a model: licence, size on disk and memory it needs, only the parts the server knows.
export function describeModelHint(model) {
  const partList = [];
  if (model.licence) {
    partList.push(model.licence);
  }
  if (model.size_on_disk_bytes) {
    partList.push(formatBytes(model.size_on_disk_bytes));
  }
  if (model.memory_gb) {
    partList.push(`${model.memory_gb} GB in memory`);
  }
  return partList.join(" · ");
}

// Give me the sentence that says whether the server can load and free this model, or "" when it can.
export function explainMemoryControl(model) {
  if (!isUsable(model)) {
    return explainUnusable(model);
  }
  if (model.memory_control === "own-process") {
    return "This model runs in a program of its own, so the server cannot keep it in memory.";
  }
  if (model.memory_control === "other-program") {
    return "Another program holds this model, so the server cannot load or free it.";
  }
  if (!model.memory_control) {
    return "This server does not say whether it can load or free this model.";
  }
  return "";
}

// Can the page ask the server to load and free this model?
export function canControlMemory(model) {
  return isUsable(model) && model.memory_control === "server";
}
