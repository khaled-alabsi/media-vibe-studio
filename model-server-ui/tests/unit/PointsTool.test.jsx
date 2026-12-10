import {fireEvent, screen, within} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {PointsTool} from "../../src/tools/PointsTool.jsx";
import {installFakeFetch} from "./fake_fetch.js";
import {makeFile, renderInApp} from "./render.jsx";

async function runPoints(user) {
  await screen.findByRole("button", {name: "Model: Molmo3-8B (4-bit copy for Apple's MLX)"});
  await user.upload(document.getElementById("points-file"), makeFile("bike.png", "image/png"));
  await user.type(screen.getByRole("textbox", {name: "What to point at"}), "the wheels");
  await user.click(screen.getByRole("button", {name: "Run"}));
  return screen.findByRole("list");
}

describe("the Find points tool", () => {
  it("keeps Run off until there is a picture and a sentence, and sends both with the model", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<PointsTool />);
    const user = userEvent.setup();
    expect((await screen.findByRole("button", {name: "Run"})).disabled).toBe(true);
    await runPoints(user);
    const body = callList.find((call) => call.path === "/images/points").bodyText;
    expect(body).toContain("name=\"image\"; filename=\"picture.png\"");
    expect(body).toContain("name=\"prompt\"\nthe wheels");
    expect(body).toContain("name=\"model\"\nmolmo3");
  });

  it("lists the points numbered, with their labels and places in the picture's pixels", async () => {
    installFakeFetch();
    renderInApp(<PointsTool />);
    const list = await runPoints(userEvent.setup());
    const rows = within(list).getAllByRole("button");
    expect(rows.map((row) => row.textContent)).toEqual(["1left wheel220, 760", "2right wheel740, 770", "3handle500, 180"]);
    expect(screen.getByText("3 found")).toBeTruthy();
  });

  it("marks a list entry when it is tapped, and takes the mark away on a second tap", async () => {
    installFakeFetch();
    renderInApp(<PointsTool />);
    const user = userEvent.setup();
    const list = await runPoints(user);
    const second = within(list).getByRole("button", {name: /right wheel/});
    expect(second.getAttribute("aria-pressed")).toBe("false");
    await user.click(second);
    expect(second.getAttribute("aria-pressed")).toBe("true");
    expect(within(list).getByRole("button", {name: /left wheel/}).getAttribute("aria-pressed")).toBe("false");
    await user.click(second);
    expect(second.getAttribute("aria-pressed")).toBe("false");
  });

  it("draws a numbered mark on each point in an overlay as large as the picture, and a tap on a mark marks its list entry", async () => {
    installFakeFetch();
    renderInApp(<PointsTool />);
    const list = await runPoints(userEvent.setup());
    const picture = screen.getByRole("img", {name: "The picture with the marked places"});
    Object.defineProperty(picture, "naturalWidth", {value: 1000});
    Object.defineProperty(picture, "naturalHeight", {value: 800});
    fireEvent.load(picture);
    const overlay = document.querySelector(".points-overlay");
    expect(overlay.getAttribute("viewBox")).toBe("0 0 1000 800");
    const markers = overlay.querySelectorAll(".marker");
    expect([...markers].map((marker) => marker.textContent)).toEqual(["1", "2", "3"]);
    expect(markers[2].querySelector("circle").getAttribute("cx")).toBe("500");
    fireEvent.click(markers[2]);
    expect(within(list).getByRole("button", {name: /handle/}).getAttribute("aria-pressed")).toBe("true");
    expect(markers[2].hasAttribute("data-selected")).toBe(true);
  });

  it("says the server does not offer the tool and that it runs only on a Mac when it answers not_found", async () => {
    installFakeFetch({failures: {"POST /v1/images/points": {status: 404, body: JSON.stringify({error: {type: "not_found", message: "no route"}})}}});
    renderInApp(<PointsTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: Molmo3-8B (4-bit copy for Apple's MLX)"});
    await user.upload(document.getElementById("points-file"), makeFile("bike.png", "image/png"));
    await user.type(screen.getByRole("textbox", {name: "What to point at"}), "the wheels");
    await user.click(screen.getByRole("button", {name: "Run"}));
    expect((await screen.findByRole("alert")).textContent).toBe("This server does not offer Find points: it runs only on a Mac.");
  });
});
