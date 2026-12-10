import {screen, waitFor, within} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {ModelField} from "../../src/components/ModelField.jsx";
import {useModelChoice} from "../../src/models_context.jsx";
import {writeSavedValue} from "../../src/saved_fields.js";
import {installFakeFetch} from "./fake_fetch.js";
import {renderInApp} from "./render.jsx";

function Harness({kind}) {
  const choice = useModelChoice(kind);
  return (
    <>
      <ModelField id="picker" kind={kind} choice={choice} />
      <output data-testid="selected">{choice.selected ? choice.selected.id : ""}</output>
    </>
  );
}

async function openPicker(user, label) {
  await user.click(await screen.findByRole("button", {name: new RegExp(`^${label}:`)}));
  return screen.findByRole("listbox", {name: "Models"});
}

describe("the model picker", () => {
  it("names the model in memory on its button, with its licence, size and memory", async () => {
    installFakeFetch();
    renderInApp(<Harness kind="speech" />);
    const button = await screen.findByRole("button", {name: "Model: Kokoro-82M"});
    await waitFor(() => expect(button.textContent).toContain("Apache 2.0 · 121 MB"));
  });

  it("lists the models under In memory now and On disk, and the missing ones under Not installed, which cannot be picked", async () => {
    installFakeFetch();
    renderInApp(<Harness kind="image" />);
    const user = userEvent.setup();
    const list = await openPicker(user, "Model");
    expect(within(list).getAllByRole("group").map((group) => group.getAttribute("aria-label"))).toEqual(["On disk", "Not installed"]);
    const missing = within(within(list).getByRole("group", {name: "Not installed"})).getAllByRole("option");
    expect(missing).toHaveLength(3);
    for (const option of missing) {
      expect(option.disabled).toBe(true);
      expect(option.textContent).toContain("mvs setup-model-server");
    }
  });

  it("greys a model that cannot run on this machine, says why on its hint line, cannot pick it, and still opens its facts", async () => {
    installFakeFetch();
    renderInApp(<Harness kind="music" />);
    const user = userEvent.setup();
    const list = await openPicker(user, "Model");
    expect(within(list).getAllByRole("group").map((group) => group.getAttribute("aria-label"))).toEqual(
      ["On disk", "Cannot run on this machine", "Not installed"]);
    const [heart] = within(within(list).getByRole("group", {name: "Cannot run on this machine"})).getAllByRole("option");
    expect(heart.disabled).toBe(true);
    expect(heart.textContent).toContain("HeartMuLa 3B (with the HeartCodec decoder)");
    expect(heart.textContent).toContain("needs an NVIDIA graphics card");
    await user.click(heart);
    expect(screen.getByTestId("selected").textContent).toBe("ace-step-1.5");
    await user.click(await screen.findByRole("button", {name: "About HeartMuLa 3B (with the HeartCodec decoder)"}));
    expect((await screen.findByTestId("model-info-heartmula-3b")).textContent).toContain("needs an NVIDIA graphics card");
  });

  it("never selects a model that cannot run here, also when the browser remembers it", async () => {
    installFakeFetch();
    writeSavedValue("model.music", "heartmula-3b");
    renderInApp(<Harness kind="music" />);
    await screen.findByRole("button", {name: "Model: ACE-Step 1.5 (2B turbo)"});
    expect(screen.getByTestId("selected").textContent).toBe("ace-step-1.5");
  });

  it("says no model of the kind can run here, and still lists the models with their reasons, when every installed one is unavailable", async () => {
    installFakeFetch({modelOptions: {missingIdList: ["ace-step-1.5", "stable-audio-3-small-music"]}});
    renderInApp(<Harness kind="music" />);
    expect((await screen.findByRole("alert")).textContent).toContain("can run on the machine of the model server");
    const user = userEvent.setup();
    const list = await openPicker(user, "Model");
    expect(within(list).getByRole("group", {name: "Cannot run on this machine"})).toBeTruthy();
  });

  it("opens the full facts of a model with its (i) button and closes them with a second click, with no hover", async () => {
    installFakeFetch();
    renderInApp(<Harness kind="speech" />);
    const user = userEvent.setup();
    await openPicker(user, "Model");
    const info = await screen.findByRole("button", {name: "About Chatterbox"});
    await user.hover(info);
    expect(info.getAttribute("aria-expanded")).toBe("false");
    await user.click(info);
    expect(info.getAttribute("aria-expanded")).toBe("true");
    const facts = await screen.findByTestId("model-info-chatterbox");
    expect(facts.textContent).toContain("Resemble AI");
    expect(facts.textContent).toContain("MIT");
    expect(facts.textContent).toContain("3.5 GB");
    await user.click(info);
    await waitFor(() => expect(info.getAttribute("aria-expanded")).toBe("false"));
  });

  // defect: the facts stayed open on Escape while the focus stayed on the (i) button after a tap
  it("closes the facts of a model on Escape, also when the focus stays on its (i) button, defect", async () => {
    installFakeFetch();
    renderInApp(<Harness kind="speech" />);
    const user = userEvent.setup();
    await openPicker(user, "Model");
    const info = await screen.findByRole("button", {name: "About Chatterbox"});
    await user.click(info);
    await screen.findByTestId("model-info-chatterbox");
    await user.keyboard("{Escape}");
    await waitFor(() => expect(screen.queryByTestId("model-info-chatterbox")).toBeNull());
  });

  it("filters the list by what is typed in the search box", async () => {
    installFakeFetch();
    renderInApp(<Harness kind="speech" />);
    const user = userEvent.setup();
    const list = await openPicker(user, "Model");
    await user.type(screen.getByRole("textbox", {name: "Search models"}), "zyphra");
    expect(within(list).getAllByRole("option").map((option) => option.textContent)).toEqual([expect.stringContaining("ZONOS3-Mini")]);
    await user.clear(screen.getByRole("textbox", {name: "Search models"}));
    await user.type(screen.getByRole("textbox", {name: "Search models"}), "nothing-like-this");
    expect(screen.getByText(/No model matches/)).toBeTruthy();
  });

  it("picks another model, asks the server to load it, and says so while it loads", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<Harness kind="speech" />);
    const user = userEvent.setup();
    await openPicker(user, "Model");
    await user.click(await screen.findByRole("option", {name: /Piper/}));
    await waitFor(() => expect(screen.getByTestId("selected").textContent).toBe("piper"));
    await waitFor(() => expect(callList.some((call) => call.method === "PATCH")).toBe(true));
    const patch = callList.find((call) => call.method === "PATCH");
    expect([patch.path, patch.bodyText]).toEqual(["/models/piper", JSON.stringify({loaded: true, keep_others: false})]);
    await waitFor(() => expect(screen.queryByText(/Loading Piper into memory/)).toBeNull());
  });

  it("says why no model can be picked when the server has none of this kind installed", async () => {
    installFakeFetch({modelOptions: {skipKindList: ["image"]}});
    renderInApp(<Harness kind="image" />);
    expect((await screen.findByRole("alert")).textContent).toContain("No picture-drawing model is installed on the model server");
    expect(screen.getByRole("button", {name: "Copy the command"})).toBeTruthy();
    expect(screen.queryByRole("button", {name: /^Model:/})).toBeNull();
  });

  it("says the model server does not answer, at its address, and offers another try", async () => {
    installFakeFetch({failures: {"GET /v1/models": {status: 502, contentType: "text/html", body: "<html></html>", repeat: true}}});
    renderInApp(<Harness kind="speech" />);
    const notice = await screen.findByRole("alert");
    await waitFor(() => expect(notice.textContent).toContain("does not answer at http://model-server.test:8791"));
    expect(within(notice).getByRole("button", {name: "Try again"})).toBeTruthy();
  });
});
