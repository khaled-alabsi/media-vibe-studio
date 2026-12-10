import {screen, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {ModelField} from "../../src/components/ModelField.jsx";
import {useModelChoice} from "../../src/models_context.jsx";
import {readSavedValue, writeSavedValue} from "../../src/saved_fields.js";
import {installFakeFetch} from "./fake_fetch.js";
import {renderInApp} from "./render.jsx";

function Harness({kind}) {
  const choice = useModelChoice(kind);
  return <ModelField id="picker" kind={kind} choice={choice} />;
}

describe("the memory choice", () => {
  it("offers Swap, chosen by default, and Keep both loaded", async () => {
    installFakeFetch();
    renderInApp(<Harness kind="speech" />);
    const swap = await screen.findByRole("radio", {name: "Swap: free the previous model"});
    expect(swap.checked).toBe(true);
    expect(screen.getByRole("radio", {name: "Keep both loaded"}).checked).toBe(false);
    expect(screen.getByRole("radiogroup", {name: "When you switch model"})).toBeTruthy();
  });

  it("keeps the choice for its kind in this browser and sends keep_others when switching with Keep both loaded", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<Harness kind="speech" />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("radio", {name: "Keep both loaded"}));
    expect(readSavedValue("memory.speech", "")).toBe("keep");
    await user.click(screen.getByRole("button", {name: /^Model:/}));
    await user.click(await screen.findByRole("option", {name: /^Pocket TTS(?! Turkish)/}));
    await waitFor(() => expect(callList.find((call) => call.method === "PATCH")).toBeTruthy());
    expect(JSON.parse(callList.find((call) => call.method === "PATCH").bodyText)).toEqual({loaded: true, keep_others: true});
  });

  it("turns the radios off, with a reason, for a model the server cannot load and free, and sends no PATCH for it", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<Harness kind="speech" />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", {name: /^Model:/}));
    await user.click(await screen.findByRole("option", {name: /MOSS-TTS-Nano/}));
    await waitFor(() => expect(screen.getByText(/Another program holds this model/)).toBeTruthy());
    expect(screen.getByRole("radio", {name: "Keep both loaded"}).disabled).toBe(true);
    expect(screen.getByRole("radio", {name: "Swap: free the previous model"}).disabled).toBe(true);
    expect(callList.some((call) => call.method === "PATCH")).toBe(false);
  });

  it("keeps a separate choice for each kind of model", async () => {
    installFakeFetch();
    writeSavedValue("memory.speech", "keep");
    renderInApp(<Harness kind="transcription" />);
    expect((await screen.findByRole("radio", {name: "Swap: free the previous model"})).checked).toBe(true);
  });
});
