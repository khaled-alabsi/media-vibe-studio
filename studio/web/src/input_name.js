// The name of a form box: the words of its label as one lower-case word with dashes ("Scene 2 title" gives "scene-2-title"),
// so every box has a name the browser, a password manager and a test can use, whatever the label's own characters are.

// Give me the name a box with this label carries.
export function nameInput(label) {
  const name = String(label ?? "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  return name || "field";
}
