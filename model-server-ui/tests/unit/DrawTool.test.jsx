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

  it("offers reference pictures only for a model that takes them, and sends them to the edits route in order", async () => {
    const {callList} = installFakeFetch({modelOptions: {readyIdList: ["klein"]}});
    renderInApp(<DrawTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: FLUX.2 klein 4B"});
    expect(await screen.findByText("Reference pictures (0 of 4)")).toBeTruthy();
    const pictureList = [new File(["first"], "face.png", {type: "image/png"}), new File(["second"], "hat.png", {type: "image/png"})];
    await user.upload(document.getElementById("draw-references"), pictureList);
    expect(await screen.findByText("Reference pictures (2 of 4)")).toBeTruthy();
    await user.type(screen.getByRole("textbox", {name: "Describe the picture"}), "the face in the hat");
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByRole("heading", {name: "Drawn picture"});
    const bodyText = callList.find((call) => call.path === "/images/edits").bodyText;
    expect(bodyText.indexOf("face.png")).toBeLessThan(bodyText.indexOf("hat.png"));
    expect(bodyText.split("name=\"image[]\"").length - 1).toBe(2);
    expect(bodyText).toContain("the face in the hat");
    expect(callList.some((call) => call.path === "/images/generations")).toBe(false);
  });

  it("takes a reference picture away with its remove button, and draws from words alone with none", async () => {
    const {callList} = installFakeFetch({modelOptions: {readyIdList: ["klein"]}});
    renderInApp(<DrawTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: FLUX.2 klein 4B"});
    await user.upload(await waitFor(() => document.getElementById("draw-references")), new File(["a"], "a.png", {type: "image/png"}));
    await user.click(await screen.findByRole("button", {name: "Remove reference picture 1"}));
    expect(await screen.findByText("Reference pictures (0 of 4)")).toBeTruthy();
    await user.type(screen.getByRole("textbox", {name: "Describe the picture"}), "a cup");
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByRole("heading", {name: "Drawn picture"});
    expect(callList.some((call) => call.path === "/images/generations")).toBe(true);
  });

  it("offers Ideogram the reference pictures, and an edit with them keeps the size of the first picture until a side is chosen", async () => {
    const {callList} = installFakeFetch({modelOptions: {readyIdList: ["ideogram"]}});
    renderInApp(<DrawTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: Ideogram 4.6 dev"});
    expect(await screen.findByText("Reference pictures (0 of 4)")).toBeTruthy();
    expect(screen.queryByRole("radio", {name: "Like picture 1"})).toBeNull();
    await user.upload(document.getElementById("draw-references"), new File(["first"], "wall.png", {type: "image/png"}));
    expect(await screen.findByText("Reference pictures (1 of 4)")).toBeTruthy();
    expect(screen.getByRole("radio", {name: "Like picture 1"}).checked).toBe(true);
    await user.type(screen.getByRole("textbox", {name: "Describe the picture"}), "paint a heron on the wall");
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByRole("heading", {name: "Drawn picture"});
    const sameSizeBody = callList.find((call) => call.path === "/images/edits").bodyText;
    expect(sameSizeBody).toContain("paint a heron on the wall");
    expect(sameSizeBody).not.toContain("name=\"size\"");
    await user.click(screen.getByRole("radio", {name: "512"}));
    await user.click(screen.getByRole("button", {name: "Run"}));
    await waitFor(() => expect(callList.filter((call) => call.path === "/images/edits").length).toBe(2));
    expect(callList.filter((call) => call.path === "/images/edits")[1].bodyText).toContain("name=\"size\"\n512x512");
  });

  it("draws with Ideogram from words at 1024 and offers no size like the first picture while it has no picture", async () => {
    const {callList} = installFakeFetch({modelOptions: {readyIdList: ["ideogram"]}});
    renderInApp(<DrawTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: Ideogram 4.6 dev"});
    await user.type(await screen.findByRole("textbox", {name: "Describe the picture"}), "a poster that says OPEN");
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByRole("heading", {name: "Drawn picture"});
    expect(JSON.parse(callList.find((call) => call.path === "/images/generations").bodyText)).toEqual(
      {model: "ideogram", prompt: "a poster that says OPEN", n: 1, size: "1024x1024"});
  });

  it("shows no reference pictures for a model that draws from words only", async () => {
    installFakeFetch();
    renderInApp(<DrawTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: Z-Image Turbo"});
    await user.click(screen.getByRole("button", {name: "More settings"}));
    // the model's details have come once its own steps show as the placeholder
    await waitFor(() => expect(screen.getByRole("textbox", {name: "Steps"}).getAttribute("placeholder")).toBe("9 (the model's own)"));
    expect(screen.queryByText(/^Reference pictures/)).toBeNull();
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
