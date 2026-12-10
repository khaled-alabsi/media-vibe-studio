// The last value of each field, kept in a cookie of this browser, so a field shows what was typed or picked last when the
// app opens again. Files (a picture, a recording) are not kept: a cookie holds only short text.
import {useCallback, useEffect, useState} from "react";

const COOKIE_PREFIX = "msui.";
const ONE_YEAR_SECONDS = 365 * 24 * 60 * 60;
const MAX_COOKIE_LENGTH = 3800;   // a browser drops a cookie over about 4096 bytes; a longer value keeps the last one that fit

function findCookie(name) {
  const wanted = `${encodeURIComponent(name)}=`;
  const part = document.cookie.split("; ").find((entry) => entry.startsWith(wanted));
  return part === undefined ? null : decodeURIComponent(part.slice(wanted.length));
}

// Give me the value saved under `key`, or `fallback` when none is saved or the cookie cannot be read.
export function readSavedValue(key, fallback) {
  const text = findCookie(COOKIE_PREFIX + key);
  if (text === null) {
    return fallback;
  }
  try {
    return JSON.parse(text);
  } catch {
    return fallback;
  }
}

// Save `value` under `key` for a year. Returns false when the value is too long for a cookie and was not saved.
export function writeSavedValue(key, value) {
  const encoded = `${encodeURIComponent(COOKIE_PREFIX + key)}=${encodeURIComponent(JSON.stringify(value))}`;
  if (encoded.length > MAX_COOKIE_LENGTH) {
    return false;
  }
  document.cookie = `${encoded}; max-age=${ONE_YEAR_SECONDS}; path=/; SameSite=Lax`;
  return true;
}

// Forget every saved value (the tests start from none).
export function clearSavedValues() {
  for (const entry of document.cookie.split("; ")) {
    const name = decodeURIComponent(entry.split("=")[0]);
    if (name.startsWith(COOKIE_PREFIX)) {
      document.cookie = `${encodeURIComponent(name)}=; max-age=0; path=/`;
    }
  }
}

const CHANGE_EVENT = "msui-saved-value";

// A field's state, as useState gives it, that starts from the saved value and saves every change. Every part of the page
// that holds the same key sees the change at once (the Models screen's Load button and its "Keep both" pop-up).
export function useSavedState(key, initialValue) {
  const [value, setLocalValue] = useState(() => readSavedValue(key, initialValue));

  useEffect(() => {
    const takeChange = (event) => {
      if (event.detail.key === key) {
        setLocalValue(event.detail.value);
      }
    };
    window.addEventListener(CHANGE_EVENT, takeChange);
    return () => window.removeEventListener(CHANGE_EVENT, takeChange);
  }, [key]);

  const setValue = useCallback((next) => {
    const resolved = typeof next === "function" ? next(readSavedValue(key, initialValue)) : next;
    writeSavedValue(key, resolved);
    window.dispatchEvent(new CustomEvent(CHANGE_EVENT, {detail: {key, value: resolved}}));
  }, [key, initialValue]);

  return [value, setValue];
}

// A form's state (one object of fields) that starts from the saved fields and saves every change. A field the saved
// object lacks (one added after it was saved) takes its value from `initialForm`.
export function useSavedForm(key, initialForm) {
  const [form, setForm] = useState(() => ({...initialForm, ...readSavedValue(key, {})}));
  useEffect(() => {
    writeSavedValue(key, form);
  }, [key, form]);
  return [form, setForm];
}
