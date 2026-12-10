import {screen, waitFor, within} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {VoicesTool} from "../../src/tools/VoicesTool.jsx";
import {installFakeFetch} from "./fake_fetch.js";
import {makeFile, renderInApp} from "./render.jsx";

const bodyRows = () => within(screen.getByRole("table", {name: "Voices"})).getAllByRole("row").slice(1);

describe("the Voices tool", () => {
  it("lists the voices of the server with the voice first, then its engine, language and where it comes from", async () => {
    installFakeFetch();
    renderInApp(<VoicesTool />);
    await waitFor(() => expect(bodyRows().length).toBe(57));
    const cells = within(bodyRows()[0]).getAllByRole("cell").map((cell) => cell.textContent);
    expect(cells).toEqual(["Wyatt, American mandefault_34370fd91e3484ef", "zonos3", "en", "Built in"]);
    const saved = bodyRows().find((row) => row.textContent.includes("tired-detective"));
    expect(within(saved).getAllByRole("cell").map((cell) => cell.textContent).slice(1)).toEqual(["chatterbox, velvet, zonos3", "any", "Saved by a person"]);
  });

  it("filters the voices by engine and by search", async () => {
    installFakeFetch();
    renderInApp(<VoicesTool />);
    const user = userEvent.setup();
    await waitFor(() => expect(bodyRows().length).toBe(57));
    await user.type(screen.getByRole("textbox", {name: "Search voices"}), "detective");
    expect(bodyRows()).toHaveLength(1);
    await user.clear(screen.getByRole("textbox", {name: "Search voices"}));
    await user.click(document.getElementById("voice-engine"));
    await user.click(await screen.findByRole("option", {name: "chatterbox"}));
    expect(bodyRows()).toHaveLength(3);
  });

  it("saves a voice from a description and reloads the list", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<VoicesTool />);
    const user = userEvent.setup();
    await waitFor(() => expect(bodyRows().length).toBe(57));
    const save = screen.getByRole("button", {name: "Save voice"});
    expect(save.disabled).toBe(true);
    await user.type(screen.getByRole("textbox", {name: "Name of the new voice"}), "calm");
    await user.click(screen.getByRole("radio", {name: "A description"}));
    await user.type(await screen.findByRole("textbox", {name: "Describe the voice"}), "a calm low voice");
    expect(save.disabled).toBe(false);
    await user.click(save);
    await waitFor(() => expect(callList.filter((call) => call.path === "/voices" && call.method === "GET")).toHaveLength(2));
    const post = callList.find((call) => call.method === "POST");
    expect(post.bodyText).toContain("name=\"name\"\ncalm");
    expect(post.bodyText).toContain("name=\"description\"\na calm low voice");
    expect(post.bodyText).not.toContain("filename");
  });

  it("saves a voice from a recording file", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<VoicesTool />);
    const user = userEvent.setup();
    await user.type(await screen.findByRole("textbox", {name: "Name of the new voice"}), "mine");
    await user.upload(document.getElementById("voice-file"), makeFile("me.wav", "audio/wav"));
    await user.click(screen.getByRole("button", {name: "Save voice"}));
    await waitFor(() => expect(callList.find((call) => call.method === "POST")).toBeTruthy());
    expect(callList.find((call) => call.method === "POST").bodyText).toContain("name=\"file\"; filename=\"me.wav\"");
  });

  it("shows the setup command when the server cannot make a voice from a description, and keeps what was typed", async () => {
    installFakeFetch({failures: {"POST /v1/voices": {status: 503, body: JSON.stringify({error: {type: "model_not_installed", message: "VelvetVoice is not installed"}})}}});
    renderInApp(<VoicesTool />);
    const user = userEvent.setup();
    await user.type(await screen.findByRole("textbox", {name: "Name of the new voice"}), "calm");
    await user.click(screen.getByRole("radio", {name: "A description"}));
    await user.type(await screen.findByRole("textbox", {name: "Describe the voice"}), "a calm low voice");
    await user.click(screen.getByRole("button", {name: "Save voice"}));
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("VelvetVoice is not installed");
    expect(alert.textContent).toContain("mvs setup-model-server");
    expect(screen.getByRole("textbox", {name: "Name of the new voice"}).value).toBe("calm");
  });
});
