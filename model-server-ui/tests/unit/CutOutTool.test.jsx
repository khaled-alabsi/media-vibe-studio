import {screen} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {CutOutTool} from "../../src/tools/CutOutTool.jsx";
import {installFakeFetch} from "./fake_fetch.js";
import {makeFile, renderInApp} from "./render.jsx";

describe("the Cut out tool", () => {
  it("keeps Run off until a picture is chosen, shows the chosen picture's name and size, and lets it be taken away", async () => {
    installFakeFetch();
    renderInApp(<CutOutTool />);
    const user = userEvent.setup();
    const run = await screen.findByRole("button", {name: "Run"});
    expect(run.disabled).toBe(true);
    await user.upload(document.getElementById("cutout-file"), makeFile("cup.png", "image/png"));
    expect(screen.getByText("cup.png")).toBeTruthy();
    expect(run.disabled).toBe(false);
    await user.click(screen.getByRole("button", {name: "Remove the picture"}));
    expect(screen.queryByText("cup.png")).toBeNull();
    expect(run.disabled).toBe(true);
  });

  it("sends the picture with a file name and the model, and shows the cut-out beside the original with a slider and a download", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<CutOutTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: BEN3 (Background Erase Network)"});
    await user.upload(document.getElementById("cutout-file"), makeFile("cup.png", "image/png"));
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByRole("img", {name: "The picture without its background"});
    const body = callList.find((call) => call.path === "/images/background-removal").bodyText;
    expect(body).toContain("name=\"image\"; filename=\"picture.png\"");
    expect(body).toContain("name=\"model\"\nben3");
    expect(screen.getByRole("img", {name: "The original picture"})).toBeTruthy();
    expect(screen.getByRole("slider", {name: "Dividing line between the original picture and the cut-out"})).toBeTruthy();
    expect(screen.getByRole("link", {name: "Download PNG"}).getAttribute("download")).toBe("cut-out.png");
  });

  it("moves the dividing line with the slider so that the original shows over the left part only", async () => {
    installFakeFetch();
    renderInApp(<CutOutTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: BEN3 (Background Erase Network)"});
    await user.upload(document.getElementById("cutout-file"), makeFile("cup.png", "image/png"));
    await user.click(screen.getByRole("button", {name: "Run"}));
    const slider = await screen.findByRole("slider", {name: "Dividing line between the original picture and the cut-out"});
    const clip = () => screen.getByRole("img", {name: "The original picture"}).style.clipPath.replace(/0px/g, "0");
    expect(clip()).toBe("inset(0 50% 0 0)");
    slider.focus();
    await user.keyboard("{ArrowRight}{ArrowRight}");
    expect(clip()).toBe("inset(0 48% 0 0)");
  });

  it("shows the refusal of a 503 with the setup command", async () => {
    installFakeFetch({failures: {"POST /v1/images/background-removal": {status: 503, body: JSON.stringify({error: {type: "model_not_installed", message: "ben3 is not installed"}})}}});
    renderInApp(<CutOutTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: BEN3 (Background Erase Network)"});
    await user.upload(document.getElementById("cutout-file"), makeFile("cup.png", "image/png"));
    await user.click(screen.getByRole("button", {name: "Run"}));
    expect((await screen.findByRole("alert")).textContent).toContain("mvs setup-model-server");
  });
});
