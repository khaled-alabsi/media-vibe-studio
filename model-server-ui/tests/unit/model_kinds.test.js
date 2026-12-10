// On the real answer of GET /v1/models, saved from the live server (tests/e2e/fixtures/models.json).
import fs from "node:fs";
import path from "node:path";
import {describe, expect, it} from "vitest";
import {canControlMemory, describeModelHint, explainMemoryControl, explainUnusable, isUsable, findKindNoun, findMemoryGroup, formatBytes, formatSeconds, groupModelsByMemory, KIND_LIST, pickModelsOfKind} from "../../src/model_kinds.js";

const real = JSON.parse(fs.readFileSync(path.resolve(import.meta.dirname, "../e2e/fixtures/models.json"), "utf8")).data;

describe("the kinds of model", () => {
  it("names every kind the live server lists", () => {
    const kindSet = new Set(real.map((model) => model.kind));
    expect([...kindSet].sort()).toEqual(["background-removal", "image", "music", "pointing", "presenter", "speech", "svg-drawing", "transcription"]);
    for (const kind of kindSet) {
      expect(KIND_LIST.some((entry) => entry.kind === kind), kind).toBe(true);
    }
  });

  it("picks the ten speech engines and gives a plain noun for a kind", () => {
    expect(pickModelsOfKind(real, "speech").map((model) => model.id)).toEqual(
      ["chatterbox", "kokoro", "ming", "nano", "piper", "pocket", "pocket_en", "tiny-voca", "velvet", "zonos3"]);
    expect(findKindNoun("svg-drawing")).toBe("SVG-drawing");
    expect(findKindNoun("unknown-kind")).toBe("unknown-kind");
  });

  it("puts a model in memory, on disk or missing, and groups them in that order", () => {
    const list = [{id: "a", loaded: false}, {id: "b", loaded: true}, {id: "c", installed: false}, {id: "d", loaded: null}];
    expect(list.map(findMemoryGroup)).toEqual(["installed", "loaded", "missing", "installed"]);
    expect(groupModelsByMemory(list).map((group) => [group.title, group.modelList.map((model) => model.id)])).toEqual(
      [["In memory now", ["b"]], ["On disk", ["a", "d"]], ["Not installed", ["c"]]]);
  });

  it("puts a model that is installed but cannot run here in its own group, between On disk and Not installed, and gives its reason", () => {
    const list = [{id: "a", loaded: false}, {id: "b", available: false, unavailable_reason: "needs an NVIDIA graphics card"},
                  {id: "c", installed: false}, {id: "d", installed: false, available: false, unavailable_reason: "needs a Mac"}];
    expect(list.map(findMemoryGroup)).toEqual(["installed", "unavailable", "missing", "missing"]);
    expect(groupModelsByMemory(list).map((group) => group.title)).toEqual(["On disk", "Cannot run on this machine", "Not installed"]);
    expect(list.map(isUsable)).toEqual([true, false, false, false]);
    expect(list.map(explainUnusable)).toEqual(["", "needs an NVIDIA graphics card", "Not installed: run mvs setup-model-server on the server's machine.", "needs a Mac"]);
    expect(explainUnusable({available: false})).toBe("The server says this model cannot run on this machine.");
    expect(canControlMemory({memory_control: "server", available: false})).toBe(false);
  });

  it("writes sizes and times as a person reads them", () => {
    expect(formatBytes(3.4e9)).toBe("3.4 GB");
    expect(formatBytes(12e9)).toBe("12 GB");
    expect(formatBytes(820e6)).toBe("820 MB");
    expect(formatBytes(12e3)).toBe("12 KB");
    expect(formatBytes(null)).toBe("");
    expect(formatSeconds(42)).toBe("42 s");
    expect(formatSeconds(130)).toBe("2 min 10 s");
  });

  it("builds the hint line from the facts the server sent and leaves out the rest", () => {
    expect(describeModelHint({licence: "MIT", size_on_disk_bytes: 92e6, memory_gb: 0.4})).toBe("MIT · 92 MB · 0.4 GB in memory");
    expect(describeModelHint({licence: "MIT"})).toBe("MIT");
    expect(describeModelHint({})).toBe("");
  });

  it("says why a model cannot be loaded and freed, and lets the page control only models the server controls", () => {
    expect(canControlMemory({memory_control: "server"})).toBe(true);
    expect(canControlMemory({memory_control: "server", installed: false})).toBe(false);
    expect(canControlMemory({memory_control: "own-process"})).toBe(false);
    expect(explainMemoryControl({memory_control: "own-process"})).toContain("program of its own");
    expect(explainMemoryControl({memory_control: "other-program"})).toContain("Another program");
    expect(explainMemoryControl({memory_control: null})).toContain("does not say");
    expect(explainMemoryControl({installed: false})).toContain("mvs setup-model-server");
    expect(explainMemoryControl({memory_control: "server"})).toBe("");
  });
});
