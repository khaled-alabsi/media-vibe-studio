// What the page tells a person when the model server answers with an error, in plain words. Nothing is shown when all works.

export const SETUP_COMMAND = "mvs setup-model-server";
const FIELD_NAME_LIST = ["model", "voice", "input", "language", "speed", "seconds", "prompt", "size", "seed", "steps", "guidance",
                         "image", "file", "name", "description", "loaded", "keep_others", "face", "audio"];
const MAC_ONLY_TOOL_LIST = ["Find points", "Redraw as SVG"];

// Give me the field a server message names ("seconds must be at most 30"), or "" when it names none.
export function findFieldInMessage(message) {
  const words = String(message).toLowerCase().match(/[a-z_]+/g) ?? [];
  return FIELD_NAME_LIST.find((field) => words.includes(field)) ?? "";
}

// Did the server refuse the request because of this field? (a 400 whose message names it)
export function isFieldRefused(error, fieldName) {
  return Boolean(error) && error.status === 400 && findFieldInMessage(error.message) === fieldName;
}

// Give me what to show for an error: `{message, field, needsSetup, reloadModels}`.
//   message      the sentence for the person
//   field        the name of the form field the server refused ("" when none)
//   needsSetup   true when the person must run the setup command on the server's machine
//   reloadModels true when the list of models is out of date
// `context` holds: toolName, modelName, serverUrl, and clip ("fetch" or "wait") for the presenter clip's own 404 and 409.
export function describeError(error, {toolName = "this tool", modelName = "the model", serverUrl = "the address in the settings", clip = ""} = {}) {
  const none = {field: "", needsSetup: false, reloadModels: false};
  const status = error.status ?? 0;
  const type = error.type ?? "";
  if (type === "stopped") {
    return {...none, message: "The request was stopped."};
  }
  if (status === 0 && type === "unreachable") {
    // the browser lost the connection: a phone cuts it when its screen locks or another app comes to the front
    return {...none, message: "The connection to the model server broke before the answer came. On a phone this happens when the screen locks or you switch to another app during a run: keep this page open and run again."};
  }
  if (status === 0 || status === 502 || status === 504 || type === "unreachable") {
    return {...none, message: `The model server does not answer at ${serverUrl} on the machine that serves this page.`};
  }
  if (status === 400) {
    return {...none, message: `The server refused the request: ${error.message}.`.replace(/\.\.$/, "."), field: findFieldInMessage(error.message)};
  }
  if (status === 404 && type === "model_not_found") {
    return {...none, message: `The server no longer has ${modelName}.`, reloadModels: true};
  }
  if (status === 404 && clip === "fetch") {
    return {...none, message: "The clip was already fetched. Make it again to get it."};
  }
  if (status === 404) {
    const extra = MAC_ONLY_TOOL_LIST.includes(toolName) ? ": it runs only on a Mac" : "";
    return {...none, message: `This server does not offer ${toolName}${extra}.`};
  }
  if (status === 409 && clip === "fetch") {
    return {...none, message: "The clip is not ready."};
  }
  if (status === 409) {
    return {...none, message: `The server cannot do this: ${error.message}`.replace(/\.?$/, ".")};
  }
  if (status === 503) {
    return {...none, message: error.message, needsSetup: true};
  }
  if (status === 501) {
    return {...none, message: "This server is older than the page and does not know this request."};
  }
  return {...none, message: `The model failed: ${error.message}`.replace(/\.?$/, ".")};
}
