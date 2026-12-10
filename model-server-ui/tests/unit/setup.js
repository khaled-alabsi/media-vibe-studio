// What every unit and component test needs and jsdom lacks: IndexedDB, matchMedia, ResizeObserver, object URLs, and scrolling.
import "fake-indexeddb/auto";
import {afterEach, vi} from "vitest";
import {cleanup} from "@testing-library/react";
import {clearSavedValues} from "../../src/saved_fields.js";

afterEach(() => {
  cleanup();
  localStorage.clear();
  clearSavedValues();
  window.location.hash = "";
});

if (!window.matchMedia) {
  window.matchMedia = (query) => ({
    matches: false, media: query, onchange: null, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {},
    dispatchEvent: () => false,
  });
}
globalThis.ResizeObserver ??= class {
  observe() {}
  unobserve() {}
  disconnect() {}
};
document.fonts ??= {addEventListener() {}, removeEventListener() {}, ready: Promise.resolve()};   // an autosizing text area listens for fonts
URL.createObjectURL = vi.fn(() => "blob:fake-address");
URL.revokeObjectURL = vi.fn();
Element.prototype.scrollIntoView = vi.fn();
window.HTMLMediaElement.prototype.play = vi.fn(() => Promise.resolve());
window.HTMLMediaElement.prototype.pause = vi.fn();
