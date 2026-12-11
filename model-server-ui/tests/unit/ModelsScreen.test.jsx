import {screen, waitFor, within} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {ModelsScreen, sortModels} from "../../src/tools/ModelsScreen.jsx";
import {installFakeFetch} from "./fake_fetch.js";
import {renderInApp} from "./render.jsx";

const rowOf = async (name) => (await screen.findByText(name, {selector: "p"})).closest("tr");

describe("the models screen", () => {
  it("lists every model with its kind, where it is, its size and licence, the first column being the model", async () => {
    installFakeFetch();
    renderInApp(<ModelsScreen />);
    const row = await rowOf("Kokoro-82M");
    await waitFor(() => expect(within(row).getAllByRole("cell")[3].textContent).toBe("121 MB"));
    expect(within(row).getAllByRole("cell").map((cell) => cell.textContent).slice(0, 5)).toEqual(
      ["Kokoro-82Mkokoro", "speech", "In memory now", "121 MB", "Apache 2.0"]);
    const missing = await rowOf("Iris-3B Turbo");
    expect(within(missing).getAllByRole("cell")[2].textContent).toBe("Not installed");
    expect(within(await rowOf("HeartMuLa 3B (with the HeartCodec decoder)")).getAllByRole("cell")[2].textContent).toBe("Cannot run on this machine");
  });

  it("loads a model with Swap by default, and the server frees the other of its kind", async () => {
    const {callList, state} = installFakeFetch();
    renderInApp(<ModelsScreen />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", {name: "Load Piper into memory"}));
    await waitFor(() => expect(callList.find((call) => call.method === "PATCH")).toBeTruthy());
    expect(JSON.parse(callList.find((call) => call.method === "PATCH").bodyText)).toEqual({loaded: true, keep_others: false});
    await waitFor(async () => expect(within(await rowOf("Piper")).getAllByRole("cell")[2].textContent).toBe("In memory now"));
    expect(within(await rowOf("Kokoro-82M")).getAllByRole("cell")[2].textContent).toBe("On disk");
    expect(state.modelList.find((model) => model.id === "kokoro").loaded).toBe(false);
  });

  it("frees a model in memory, and offers Free memory only for a model that is in memory", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<ModelsScreen />);
    const user = userEvent.setup();
    expect((await screen.findByRole("button", {name: "Free the memory of Piper"})).disabled).toBe(true);
    await user.click(await screen.findByRole("button", {name: "Free the memory of Kokoro-82M"}));
    await waitFor(() => expect(callList.find((call) => call.method === "PATCH")).toBeTruthy());
    expect(JSON.parse(callList.find((call) => call.method === "PATCH").bodyText)).toEqual({loaded: false});
    await waitFor(async () => expect(within(await rowOf("Kokoro-82M")).getAllByRole("cell")[2].textContent).toBe("On disk"));
  });

  it("turns Load off for a model the server cannot control or that is not installed", async () => {
    installFakeFetch();
    renderInApp(<ModelsScreen />);
    expect((await screen.findByRole("button", {name: "Load MOSS-TTS-Nano into memory"})).disabled).toBe(true);
    expect((await screen.findByRole("button", {name: "Load Unlimited-SVG (8-bit copy for Apple's MLX) into memory"})).disabled).toBe(true);
    expect((await screen.findByRole("button", {name: "Load Iris-3B Turbo into memory"})).disabled).toBe(true);
    expect((await screen.findByRole("button", {name: "Load HeartMuLa 3B (with the HeartCodec decoder) into memory"})).disabled).toBe(true);
    expect((await screen.findByRole("button", {name: "Load Ming-3.0-tts-0.5B into memory"})).disabled).toBe(true);
  });

  it("shows the server's refusal under the table when a load fails", async () => {
    installFakeFetch({failures: {"PATCH /v1/models/piper": {status: 503, body: JSON.stringify({error: {type: "model_not_installed", message: "piper is not installed"}})}}});
    renderInApp(<ModelsScreen />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", {name: "Load Piper into memory"}));
    expect((await screen.findByRole("alert")).textContent).toContain("piper is not installed");
  });

  it("filters by kind and by search", async () => {
    installFakeFetch();
    renderInApp(<ModelsScreen />);
    const user = userEvent.setup();
    await rowOf("Kokoro-82M");
    const table = screen.getByRole("table", {name: "Models"});
    const shownRows = () => within(table).getAllByRole("row").slice(1).map((row) => within(row).getAllByRole("cell")[0].textContent);
    const everything = shownRows().length;
    await user.type(screen.getByRole("textbox", {name: "Search"}), "resemble");
    expect(shownRows()).toEqual(["Chatterboxchatterbox"]);
    await user.clear(screen.getByRole("textbox", {name: "Search"}));
    expect(shownRows()).toHaveLength(everything);
    await user.click(document.getElementById("models-kind"));
    await user.click(await screen.findByRole("option", {name: "SVG-drawing"}));
    expect(shownRows()).toEqual(["Unlimited-SVG (8-bit copy for Apple's MLX)unlimited-svg"]);
  });

  it("sorts by size when the column name is tapped, largest last then first, and puts unknown sizes last", () => {
    const list = [{id: "a", size_on_disk_bytes: 5}, {id: "b"}, {id: "c", size_on_disk_bytes: 1}];
    expect(sortModels(list, "size", "up").map((model) => model.id)).toEqual(["c", "a", "b"]);
    expect(sortModels(list, "size", "down").map((model) => model.id)).toEqual(["a", "c", "b"]);
    expect(sortModels(list, "", "up")).toBe(list);
  });

  it("opens the full facts of a model from its (i) button", async () => {
    installFakeFetch();
    renderInApp(<ModelsScreen />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", {name: "About Stable Audio 3 small-music"}));
    const facts = await screen.findByTestId("model-info-stable-audio-3-small-music");
    expect(facts.textContent).toContain("Stability AI Community License");
    expect(facts.textContent).toContain("Longest music in seconds120");
  });

  it("lists Ideogram 4.6 dev as not installed and shows its licence conditions and credit line in its facts", async () => {
    installFakeFetch();
    renderInApp(<ModelsScreen />);
    const user = userEvent.setup();
    expect(within(await rowOf("Ideogram 4.6 dev")).getAllByRole("cell")[2].textContent).toBe("Not installed");
    await user.click(await screen.findByRole("button", {name: "About Ideogram 4.6 dev"}));
    const facts = await screen.findByTestId("model-info-ideogram");
    expect(facts.textContent).toContain("Ideogram 4.6 Non-Commercial Model Agreement");
    expect(facts.textContent).toContain("Licence conditionsfree for non-commercial use; commercial use only while you and your affiliates stay under US$1,000,000");
    expect(facts.textContent).toContain("Credit");
    expect(facts.textContent).toContain("Takes reference picturesyes");
    expect(facts.textContent).toContain("An edit keeps the size of the first pictureyes");
    expect(facts.textContent).not.toContain("null");
  });
});
