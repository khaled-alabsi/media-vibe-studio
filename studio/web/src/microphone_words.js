// What the page tells the person when the microphone cannot start, in everyday words. `error` is the browser's own error from asking for the
// microphone, or null when the page knows before asking that the browser offers none; `isSecure` and `hasMicrophone` say what the page
// found out about the browser.

// Give me the words that say why the microphone cannot start.
export function sayMicrophoneProblem(error, isSecure, hasMicrophone) {
  if (!isSecure || !hasMicrophone) {
    return "This browser offers the microphone only on a secure page (https, or localhost). This page is opened over plain http, so the "
      + "microphone cannot start. Type the words instead, or open the studio over https.";
  }
  const name = error && error.name;
  if (name === "NotAllowedError" || name === "SecurityError") {
    return "The browser did not allow the microphone. Allow the microphone for this page in the browser's address bar (the icon beside the "
      + "address), then hold the button again.";
  }
  if (name === "NotFoundError" || name === "OverconstrainedError") {
    return "No microphone was found. Plug one in or turn it on, then hold the button again.";
  }
  if (name === "NotReadableError" || name === "AbortError") {
    return "The microphone is in use by another program. Close that program, then hold the button again.";
  }
  return `The microphone could not start (${(error && error.message) || "unknown reason"}). Type the words instead.`;
}
