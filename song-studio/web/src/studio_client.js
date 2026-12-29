// Asks Song Studio's server. Every failed request throws an Error whose message is a sentence the page can show.
const AWAY_WORDS = "Song Studio's server does not answer. Check that you are in the home network.";

async function ask(method, path, body) {
  let answer;
  try {
    answer = await fetch(`./api/${path}`, {
      method,
      ...(body === undefined ? {} : {headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)}),
    });
  } catch {
    throw new Error(AWAY_WORDS);
  }
  const content = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(content.error ?? AWAY_WORDS);
  return content;
}

export const readLibrary = () => ask("GET", "library");
export const readWork = () => ask("GET", "work");
export const readDrafts = () => ask("GET", "drafts");
export const readSong = (id) => ask("GET", `songs/${id}`);
export const writeDraft = (id, draft) => ask("PUT", `drafts/${id}`, draft);
export const deleteItem = (kind, id) => ask("DELETE", `${kind}/${id}`);
export const describeWish = (wish) => ask("POST", "describe", wish);
export const makeSong = (wish) => ask("POST", "songs", wish);
export const makeVideos = (wish) => ask("POST", "videos", wish);
export const runAgain = (kind, id) => ask("POST", `${kind}/${id}/again`, {});
export const changeSong = (id, change) => ask("PATCH", `songs/${id}`, change);
export const saveNew = (kind, item) => ask("POST", kind, item);
export const saveOver = (kind, item) => ask("PUT", `${kind}/${item.id}`, item);
// `part` is file, download, poster or score
export const buildFileAddress = (kind, id, part) => `./api/${kind}/${id}/${part}`;
