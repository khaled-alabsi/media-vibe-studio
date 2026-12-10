import {render, screen} from "@testing-library/react";
import {MantineProvider} from "@mantine/core";
import {describe, expect, it} from "vitest";
import {ToolFrame} from "../../src/components/ToolFrame.jsx";

describe("the frame every tool sits in", () => {
  it("names each tool's screen after its own title when several screens are on the page defect", () => {
    // Defect: the Cut out screen was announced as "Speak text", since every screen pointed at one shared title id.
    // Fix: each screen's title id carries its tool's id.
    const speak = {id: "speak", title: "Speak text", endpoint: "POST /v1/audio/speech", summary: ""};
    const cutOut = {id: "cut-out", title: "Cut out", endpoint: "POST /v1/images/background-removal", summary: ""};
    render(
      <MantineProvider>
        <ToolFrame tool={speak} stage={null} runBar={null} />
        <ToolFrame tool={cutOut} stage={null} runBar={null} />
      </MantineProvider>
    );

    expect(screen.getByRole("region", {name: "Speak text"})).toBeTruthy();
    expect(screen.getByRole("region", {name: "Cut out"})).toBeTruthy();
  });
});
