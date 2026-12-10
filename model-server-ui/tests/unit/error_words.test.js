import {describe, expect, it} from "vitest";
import {describeError, findFieldInMessage, isFieldRefused} from "../../src/api/error_words.js";

const error = (status, type, message = "") => ({status, type, message});
const context = {toolName: "Make music", modelName: "ace-step", serverUrl: "http://host:8791"};

describe("what the page says about a server error", () => {
  it("says a 400 in the server's words and names the field it refused", () => {
    const words = describeError(error(400, "invalid_request_error", "seconds must be at most 30"), context);
    expect(words.message).toBe("The server refused the request: seconds must be at most 30.");
    expect(words.field).toBe("seconds");
  });

  it("says the server no longer has the model, and asks for a reload of the list", () => {
    const words = describeError(error(404, "model_not_found", "x"), context);
    expect(words).toMatchObject({message: "The server no longer has ace-step.", reloadModels: true});
  });

  it("says the server does not offer a tool, and that points and SVG run only on a Mac", () => {
    expect(describeError(error(404, "not_found"), context).message).toBe("This server does not offer Make music.");
    expect(describeError(error(404, "not_found"), {...context, toolName: "Redraw as SVG"}).message).toBe("This server does not offer Redraw as SVG: it runs only on a Mac.");
  });

  it("says a clip was already fetched on a 404 and not ready on a 409", () => {
    expect(describeError(error(404, "not_found"), {...context, clip: "fetch"}).message).toContain("already fetched");
    expect(describeError(error(409, "conflict"), {...context, clip: "fetch"}).message).toBe("The clip is not ready.");
  });

  it("shows the server's message and the setup command on a 503", () => {
    const words = describeError(error(503, "model_not_installed", "ace-step is not installed"), context);
    expect(words).toMatchObject({message: "ace-step is not installed", needsSetup: true});
  });

  it("says the model failed on a 500", () => {
    expect(describeError(error(500, "server_error", "out of memory"), context).message).toBe("The model failed: out of memory.");
  });

  it("says the model server does not answer, at its address, on 502, 504, or an answer that is not JSON", () => {
    for (const found of [error(502, "unreachable"), error(504, "unreachable"), error(200, "unreachable")]) {
      expect(describeError(found, context).message).toBe("The model server does not answer at http://host:8791 on the machine that serves this page.");
    }
  });

  it("says the connection broke, and what a phone does to cause it, when the browser got no answer at all", () => {
    const message = describeError(error(0, "unreachable"), context).message;
    expect(message).toContain("The connection to the model server broke before the answer came.");
    expect(message).toContain("when the screen locks or you switch to another app");
  });

  it("says a stopped request was stopped", () => {
    expect(describeError(error(0, "stopped"), context).message).toBe("The request was stopped.");
  });

  it("marks a field only for a 400 that names it", () => {
    expect(findFieldInMessage("nothing about a field")).toBe("");
    expect(isFieldRefused(error(400, "x", "seconds must be at most 30"), "seconds")).toBe(true);
    expect(isFieldRefused(error(400, "x", "seconds must be at most 30"), "input")).toBe(false);
    expect(isFieldRefused(error(500, "x", "seconds"), "seconds")).toBe(false);
    expect(isFieldRefused(null, "seconds")).toBe(false);
  });
});
