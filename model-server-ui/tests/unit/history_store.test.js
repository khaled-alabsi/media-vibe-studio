import {IDBFactory} from "fake-indexeddb";
import {describe, expect, it} from "vitest";
import {createHistoryStore, measureEntryBytes} from "../../src/history_store.js";

const makeEntry = (tool, size, time) => ({
  tool, model: "kokoro", request: {text: "hello"}, time,
  inputList: [], result: {kind: "audio", mime: "audio/wav", blob: new Blob([new Uint8Array(size)])},
});
const makeStore = (options = {}) => createHistoryStore({indexedDb: new IDBFactory(), ...options});

describe("the history store", () => {
  it("keeps an entry with its request and result and lists the newest first", async () => {
    const store = makeStore();
    await store.addEntry(makeEntry("speak", 10, 1000));
    await store.addEntry(makeEntry("music", 20, 3000));
    await store.addEntry(makeEntry("draw", 30, 2000));
    const list = await store.listEntries();
    expect(list.map((entry) => entry.tool)).toEqual(["music", "draw", "speak"]);
    expect(list[0]).toMatchObject({model: "kokoro", request: {text: "hello"}, bytes: 20});
  });

  it("gives back the result file and the input files with their bytes and type (an iPhone kept no history) defect", async () => {
    // Defect: Safari's engine refused a Blob in IndexedDB, so on an iPhone no result reached the history, with no word said.
    // Fix: a file is stored as its bytes and its type, and turned back into a Blob when it is read.
    const store = makeStore();
    const id = await store.addEntry({tool: "cut-out", time: 1, inputList: [{field: "image", name: "a.png", blob: new Blob(["png-bytes"], {type: "image/png"})}],
                                     result: {kind: "image", mime: "image/png", blob: new Blob(["result"], {type: "image/png"})}});
    const entry = await store.getEntry(id);
    expect(entry.result.blob).toBeInstanceOf(Blob);
    expect(await entry.result.blob.text()).toBe("result");
    expect(entry.result.blob.type).toBe("image/png");
    expect(await entry.inputList[0].blob.text()).toBe("png-bytes");
    expect(await (await store.listEntries())[0].result.blob.text()).toBe("result");
  });

  it("weighs an entry by its input files, its result file, its text and its JSON", () => {
    expect(measureEntryBytes({
      inputList: [{blob: new Blob(["12345"])}, {blob: new Blob(["67"])}],
      result: {blob: new Blob(["abc"]), text: "hello", json: {a: 1}},
    })).toBe(5 + 2 + 3 + 5 + JSON.stringify({a: 1}).length);
  });

  it("puts the oldest entries out first when it holds more than the limit", async () => {
    const store = makeStore({limitBytes: 100});
    await store.addEntry(makeEntry("speak", 60, 1000));
    await store.addEntry(makeEntry("music", 60, 2000));
    await store.addEntry(makeEntry("draw", 30, 3000));
    expect((await store.listEntries()).map((entry) => entry.tool)).toEqual(["draw", "music"]);
  });

  it("deletes one entry and clears all", async () => {
    const store = makeStore();
    const id = await store.addEntry(makeEntry("speak", 10, 1));
    await store.addEntry(makeEntry("music", 10, 2));
    await store.deleteEntry(id);
    expect((await store.listEntries()).map((entry) => entry.tool)).toEqual(["music"]);
    await store.clearEntries();
    expect(await store.listEntries()).toEqual([]);
  });

  it("stamps an entry with the clock it is given when the entry has no time", async () => {
    const store = makeStore({now: () => 4242});
    const {time, ...entry} = makeEntry("speak", 1, 0);
    await store.addEntry(entry);
    expect((await store.listEntries())[0].time).toBe(4242);
  });
});
