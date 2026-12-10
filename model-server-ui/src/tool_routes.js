// The tools of the app: one for each thing the server does. A tool's address is a hash ("#/speak"), so a reload or a
// shared link opens the same tool and the nginx in front of the page needs no rule for it.

export const GROUP_LIST = [
  {id: "sound", title: "Sound"},
  {id: "pictures", title: "Pictures"},
  {id: "video", title: "Video"},
  {id: "server", title: "Server"},
];

// id: the address part; kind: the kind of model the tool needs (none for Voices and Models); endpoint: what it calls
export const TOOL_LIST = [
  {id: "speak", group: "sound", title: "Speak text", kind: "speech", endpoint: "POST /v1/audio/speech",
   summary: "Turns a text into a spoken recording."},
  {id: "voices", group: "sound", title: "Voices", kind: "", endpoint: "GET, POST /v1/voices",
   summary: "Lists the voices the server knows and saves a new one from a recording or a description."},
  {id: "transcribe", group: "sound", title: "Write down a recording", kind: "transcription", endpoint: "POST /v1/audio/transcriptions",
   summary: "Turns a recording into text, with the time of every word."},
  {id: "music", group: "sound", title: "Make music", kind: "music", endpoint: "POST /v1/audio/music",
   summary: "Makes a piece of music from a description. Each model has its own longest piece."},
  {id: "draw", group: "pictures", title: "Draw a picture", kind: "image", endpoint: "POST /v1/images/generations",
   summary: "Draws a picture from a description."},
  {id: "cut-out", group: "pictures", title: "Cut out", kind: "background-removal", endpoint: "POST /v1/images/background-removal",
   summary: "Takes the background away from a picture."},
  {id: "points", group: "pictures", title: "Find points", kind: "pointing", endpoint: "POST /v1/images/points",
   summary: "Marks the places in a picture that a sentence names."},
  {id: "svg", group: "pictures", title: "Redraw as SVG", kind: "svg-drawing", endpoint: "POST /v1/images/svg",
   summary: "Redraws a picture as an SVG drawing you can edit. It takes 1 to 2.5 minutes."},
  {id: "presenter", group: "video", title: "Presenter clip", kind: "presenter", endpoint: "POST /v1/videos",
   summary: "Makes a clip of a face that speaks a recording."},
  {id: "models", group: "server", title: "Models", kind: "", endpoint: "GET, PATCH /v1/models",
   summary: "Shows every model the server offers and loads or frees each one in memory."},
];

export const DEFAULT_TOOL_ID = "speak";

export function findTool(id) {
  return TOOL_LIST.find((tool) => tool.id === id);
}

export function listToolsOfGroup(groupId) {
  return TOOL_LIST.filter((tool) => tool.group === groupId);
}

// Give me the tool a hash names ("#/speak" or "#/speak?x=1"), or the first tool when it names none.
export function readToolIdFromHash(hash) {
  const id = String(hash || "").replace(/^#\/?/, "").split(/[?/]/)[0];
  return findTool(id) ? id : DEFAULT_TOOL_ID;
}

export function buildHash(toolId) {
  return `#/${toolId}`;
}
