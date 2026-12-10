import {screen, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {describeIdle, LoadedModelsMenu} from "../../src/components/LoadedModelsMenu.jsx";
import {installFakeFetch} from "./fake_fetch.js";
import {renderInApp} from "./render.jsx";

describe("the button that lists the models in memory", () => {
  it("counts the models in memory, and a tap lists each with how long it has been unused and when it is freed", async () => {
    const {state} = installFakeFetch();
    const kokoro = state.modelList.find((model) => model.id === "kokoro");
    Object.assign(kokoro, {idle_minutes: 30, unused_seconds: 200});
    renderInApp(<LoadedModelsMenu />);
    const user = userEvent.setup();
    const button = await screen.findByRole("button", {name: "Models in memory: 1"});
    await user.click(button);
    expect(await screen.findByText("Kokoro-82M")).toBeTruthy();
    expect(await screen.findByText(/Unused for 3 min · freed after 30 min unused/)).toBeTruthy();
  });

  it("frees a model from the list with its Free button, and the list then says no model is in memory", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<LoadedModelsMenu />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", {name: "Models in memory: 1"}));
    await user.click(await screen.findByRole("button", {name: "Free Kokoro-82M from memory"}));
    await waitFor(() => expect(callList.find((call) => call.method === "PATCH")).toBeTruthy());
    const change = callList.find((call) => call.method === "PATCH");
    expect(change.path).toBe("/models/kokoro");
    expect(JSON.parse(change.bodyText)).toEqual({loaded: false});
    expect(await screen.findByText("No model is in memory now.")).toBeTruthy();
    expect(screen.getByRole("button", {name: "Models in memory: 0"})).toBeTruthy();
  });

  it("says a model with 0 minutes is never freed for being unused, and leaves out what the server does not say", () => {
    expect(describeIdle({idle_minutes: 0, unused_seconds: 30})).toBe("Unused for under a minute · never freed for being unused");
    expect(describeIdle({idle_minutes: null, unused_seconds: null})).toBe("");
  });
});
