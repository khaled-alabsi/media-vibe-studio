// The history of results, kept in this browser (IndexedDB): every result a tool makes, with the request that made it and
// the files that went in. It never leaves the browser. When it holds more than the limit, the oldest entries go first.

export const HISTORY_LIMIT_BYTES = 300 * 1024 * 1024;
const STORE_NAME = "entries";
const DATABASE_NAME = "model-workbench";

// An entry: {tool, model, request: {field: value}, inputList: [{field, name, blob}], result: {kind, mime, blob|text|json}, time}.
// The store adds `id` and `bytes` (what the entry's files and text weigh).
export function measureEntryBytes(entry) {
  const inputBytes = (entry.inputList ?? []).reduce((sum, input) => sum + (input.blob ? input.blob.size : 0), 0);
  const result = entry.result ?? {};
  const resultBytes = (result.blob ? result.blob.size : 0) + (result.text ? result.text.length : 0)
    + (result.json ? JSON.stringify(result.json).length : 0);
  return inputBytes + resultBytes;
}

function askRequest(request) {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

// Give me a history store on an IndexedDB factory. `now` and `limitBytes` are seams for tests.
export function createHistoryStore({indexedDb = globalThis.indexedDB, now = () => Date.now(), limitBytes = HISTORY_LIMIT_BYTES} = {}) {
  let databasePromise = null;

  function openDatabase() {
    if (!databasePromise) {
      databasePromise = new Promise((resolve, reject) => {
        const opening = indexedDb.open(DATABASE_NAME, 1);
        opening.onupgradeneeded = () => {
          opening.result.createObjectStore(STORE_NAME, {keyPath: "id", autoIncrement: true});
        };
        opening.onsuccess = () => resolve(opening.result);
        opening.onerror = () => reject(opening.error);
      });
    }
    return databasePromise;
  }

  async function useStore(mode, action) {
    const database = await openDatabase();
    const transaction = database.transaction(STORE_NAME, mode);
    const done = new Promise((resolve, reject) => {
      transaction.oncomplete = resolve;
      transaction.onerror = () => reject(transaction.error);
      transaction.onabort = () => reject(transaction.error);
    });
    const result = await action(transaction.objectStore(STORE_NAME));
    await done;
    return result;
  }

  async function listEntries() {
    const entryList = await useStore("readonly", (store) => askRequest(store.getAll()));
    return entryList.sort((first, second) => second.time - first.time || second.id - first.id);
  }

  async function deleteEntry(id) {
    await useStore("readwrite", (store) => askRequest(store.delete(id)));
  }

  async function trimToLimit() {
    const entryList = await listEntries();
    let total = entryList.reduce((sum, entry) => sum + entry.bytes, 0);
    const oldestFirst = [...entryList].reverse();
    for (const entry of oldestFirst) {
      if (total <= limitBytes) {
        break;
      }
      await deleteEntry(entry.id);
      total -= entry.bytes;
    }
  }

  async function addEntry(entry) {
    const stored = {...entry, time: entry.time ?? now(), bytes: measureEntryBytes(entry)};
    const id = await useStore("readwrite", (store) => askRequest(store.add(stored)));
    await trimToLimit();
    return id;
  }

  async function getEntry(id) {
    return useStore("readonly", (store) => askRequest(store.get(id)));
  }

  async function clearEntries() {
    await useStore("readwrite", (store) => askRequest(store.clear()));
  }

  return {addEntry, listEntries, getEntry, deleteEntry, clearEntries, trimToLimit};
}

export const historyStore = createHistoryStore();
