// The studio may be served under a base path (https://host/mac/vibe-studio/) by a reverse proxy that keeps or strips
// the prefix. Every address the page writes is relative to the page, so it follows the base path by itself; only the
// file paths d2v puts in a scene's timeline start with a slash, and these functions put the base path in front of them.

// the folders the studio server hands out below its root; /api/ for a picture the project keeps
const ROOT_FOLDER_LIST = ["/media-vibe-studio/", "/node_modules/", "/api/"];

// Give me the page's base path from the page's own address: "" at the root, "/mac/vibe-studio" under a prefix.
export function findBasePath(pageUri) {
  return new URL("./", pageUri).pathname.replace(/\/$/, "");
}

// Give me a copy of a timeline (or any value) with the base path put in front of every file path that starts at the
// server's root.
export function addBasePath(value, basePath) {
  if (!basePath) {
    return value;
  }
  if (typeof value === "string") {
    return ROOT_FOLDER_LIST.some((folder) => value.startsWith(folder)) ? `${basePath}${value}` : value;
  }
  if (Array.isArray(value)) {
    return value.map((item) => addBasePath(item, basePath));
  }
  if (value && typeof value === "object") {
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, addBasePath(item, basePath)]));
  }
  return value;
}
