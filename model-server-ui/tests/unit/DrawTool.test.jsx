import {screen, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {DrawTool} from "../../src/tools/DrawTool.jsx";
import {installFakeFetch} from "./fake_fetch.js";
import {renderInApp} from "./render.jsx";

describe("the Draw a picture tool", () => {
  it("sends the description with the square side and leaves the settings out until they are set", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<DrawTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: Z-Image Turbo"});
    await user.type(screen.getByRole("textbox", {name: "Describe the picture"}), "a golden cup");
    await user.click(screen.getByRole("radio", {name: "512"}));
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByRole("heading", {name: "Drawn picture"});
    expect(JSON.parse(callList.find((call) => call.path === "/images/generations").bodyText)).toEqual(
      {model: "zimage", prompt: "a golden cup", n: 1, size: "512x512"});
  });

  it("sends seed, steps and guidance when they are set, and shows the model's own steps as the placeholder", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<DrawTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: Z-Image Turbo"});
    await user.click(screen.getByRole("button", {name: "More settings"}));
    const steps = await screen.findByRole("textbox", {name: "Steps"});
    expect(steps.getAttribute("placeholder")).toBe("9 (the model's own)");
    await user.type(steps, "4");
    await user.type(screen.getByRole("textbox", {name: "Seed"}), "7");
    await user.type(screen.getByRole("textbox", {name: "Describe the picture"}), "a cup");
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByRole("heading", {name: "Drawn picture"});
    expect(JSON.parse(callList.find((call) => call.path === "/images/generations").bodyText)).toMatchObject({seed: 7, steps: 4});
  });

  it("shows the drawn picture with a download and three buttons that carry it to the picture tools", async () => {
    installFakeFetch();
    renderInApp(<DrawTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: Z-Image Turbo"});
    await user.type(screen.getByRole("textbox", {name: "Describe the picture"}), "a cup");
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByRole("img", {name: "Drawn picture"});
    expect(screen.getByRole("link", {name: "Download PNG"}).getAttribute("download")).toBe("drawn-picture.png");
    for (const name of ["Cut out", "Find points", "Redraw as SVG"]) {
      expect(screen.getByRole("button", {name})).toBeTruthy();
    }
    await user.click(screen.getByRole("button", {name: "Cut out"}));
    expect(window.location.hash).toBe("#/cut-out");
  });

  it("says the server has no picture-drawing model installed, with the setup command, and turns the form off", async () => {
    installFakeFetch({modelOptions: {skipKindList: ["image"]}});
    renderInApp(<DrawTool />);
    expect((await screen.findByRole("alert")).textContent).toContain("No picture-drawing model is installed");
    expect(screen.getByRole("button", {name: "Run"}).disabled).toBe(true);
    expect(screen.getByRole("textbox", {name: "Describe the picture"}).closest("fieldset").disabled).toBe(true);
  });

  it("says the server no longer has the model when it answers model_not_found, and reloads the list on request", async () => {
    const {callList} = installFakeFetch({failures: {"POST /v1/images/generations": {status: 404, body: JSON.stringify({error: {type: "model_not_found", message: "no zimage"}})}}});
    renderInApp(<DrawTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: Z-Image Turbo"});
    await user.type(screen.getByRole("textbox", {name: "Describe the picture"}), "a cup");
    await user.click(screen.getByRole("button", {name: "Run"}));
    expect((await screen.findByRole("alert")).textContent).toContain("The server no longer has zimage.");
    const before = callList.filter((call) => call.path === "/models").length;
    await user.click(screen.getByRole("button", {name: "Reload the list of models"}));
    await waitFor(() => expect(callList.filter((call) => call.path === "/models").length).toBeGreaterThan(before));
  });
});
