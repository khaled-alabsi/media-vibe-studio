import {screen, within} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {SvgTool} from "../../src/tools/SvgTool.jsx";
import {installFakeFetch} from "./fake_fetch.js";
import {makeFile, renderInApp} from "./render.jsx";

async function runSvg(user) {
  await screen.findByRole("button", {name: "Model: Unlimited-SVG (8-bit copy for Apple's MLX)"});
  await user.upload(document.getElementById("svg-file"), makeFile("cup.png", "image/png"));
  await user.click(screen.getByRole("button", {name: "Run"}));
  return screen.findByRole("img", {name: "The SVG drawing"});
}

describe("the Redraw as SVG tool", () => {
  it("says on its form and its stage that it takes 1 to 2.5 minutes", async () => {
    installFakeFetch();
    renderInApp(<SvgTool />);
    expect(await screen.findByText("It takes 1 to 2.5 minutes.")).toBeTruthy();
    expect(screen.getByText("The SVG drawing shows here. It takes 1 to 2.5 minutes.")).toBeTruthy();
  });

  it("shows the drawing inline without its script and its event handler, and keeps its shapes", async () => {
    installFakeFetch();
    renderInApp(<SvgTool />);
    const view = await runSvg(userEvent.setup());
    expect(view.querySelector("svg")).not.toBeNull();
    expect(view.querySelector("script")).toBeNull();
    expect(view.querySelector("[onclick]")).toBeNull();
    expect(view.querySelector("#cup-body")).not.toBeNull();
    expect(window.pwned).toBeUndefined();
  });

  it("lists the named parts, and a tap on a part outlines it in the drawing and a second tap takes the outline away", async () => {
    installFakeFetch();
    renderInApp(<SvgTool />);
    const user = userEvent.setup();
    const view = await runSvg(user);
    const parts = within(screen.getByRole("heading", {name: "Parts of the drawing"}).parentElement).getAllByRole("button");
    expect(parts.map((part) => part.textContent)).toEqual(["cupg", "cup-bodypath", "cup-handlepath", "Group 1g"]);
    await user.click(parts[1]);
    expect(view.querySelector("#cup-body").hasAttribute("data-active")).toBe(true);
    expect(view.querySelector("#cup-handle").hasAttribute("data-active")).toBe(false);
    await user.click(parts[1]);
    expect(view.querySelector("[data-active]")).toBeNull();
  });

  it("keeps the source closed until it is opened, then shows the server's own text with a copy button and a download", async () => {
    installFakeFetch();
    renderInApp(<SvgTool />);
    const user = userEvent.setup();
    await runSvg(user);
    await user.click(screen.getByRole("button", {name: "Source of the drawing"}));
    const source = await screen.findByText(/window\.pwned = true/);
    expect(source.textContent).toContain("<svg xmlns");
    expect(await screen.findByRole("button", {name: "Copy the source"})).toBeTruthy();
    expect((await screen.findByRole("link", {name: "Download .svg"})).getAttribute("download")).toBe("drawing.svg");
  });

  it("sends the picture with a file name and the model", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<SvgTool />);
    await runSvg(userEvent.setup());
    const body = callList.find((call) => call.path === "/images/svg").bodyText;
    expect(body).toContain("name=\"image\"; filename=\"picture.png\"");
    expect(body).toContain("name=\"model\"\nunlimited-svg");
  });
});
