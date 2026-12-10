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

const keepSwitch = () => screen.findByRole("switch", {name: "Keep both loaded when you switch model"});

describe("the memory choice, one switch", () => {
  it("is off by default, and says that off frees the previous model", async () => {
    installFakeFetch();
    renderInApp(<Harness kind="speech" />);
    expect((await keepSwitch()).checked).toBe(false);
    expect(screen.getByText("Off: the previous model is freed")).toBeTruthy();
    expect(screen.queryByRole("radio")).toBeNull();
  });

  it("keeps the choice for its kind in this browser and sends keep_others when switching with the switch on", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<Harness kind="speech" />);
    const user = userEvent.setup();
    await user.click(await keepSwitch());
    expect(readSavedValue("memory.speech", "")).toBe("keep");
    expect(screen.getByText("On: the previous model stays in memory too")).toBeTruthy();
    await user.click(screen.getByRole("button", {name: /^Model:/}));
    await user.click(await screen.findByRole("option", {name: /^Pocket TTS(?! Turkish)/}));
    await waitFor(() => expect(callList.find((call) => call.method === "PATCH")).toBeTruthy());
    expect(JSON.parse(callList.find((call) => call.method === "PATCH").bodyText)).toEqual({loaded: true, keep_others: true});
  });

  it("turns the switch off, with a reason, for a model the server cannot load and free, and sends no PATCH for it", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<Harness kind="speech" />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", {name: /^Model:/}));
    await user.click(await screen.findByRole("option", {name: /MOSS-TTS-Nano/}));
    await waitFor(() => expect(screen.getByText(/Another program holds this model/)).toBeTruthy());
    expect((await keepSwitch()).disabled).toBe(true);
    expect(callList.some((call) => call.method === "PATCH")).toBe(false);
  });

  it("keeps a separate choice for each kind of model", async () => {
    installFakeFetch();
    writeSavedValue("memory.speech", "keep");
    renderInApp(<Harness kind="transcription" />);
    expect((await keepSwitch()).checked).toBe(false);
  });
});
