import {render, screen} from "@testing-library/react";
import {MantineProvider} from "@mantine/core";
import {describe, expect, it} from "vitest";
import {RunBar, ToolFrame} from "../../src/components/ToolFrame.jsx";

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

  it("shows no Stop that does nothing while a request that cannot be stopped runs (Reload the list) defect", () => {
    // Defect: the Models screen showed a Stop button during a reload, and a tap on it did nothing.
    render(<MantineProvider><RunBar isRunning canRun runLabel="Reload the list" runningText="Reloading" /></MantineProvider>);

    expect(screen.queryByRole("button", {name: "Stop"})).toBeNull();
    expect(screen.getByRole("button", {name: /Reload the list/}).disabled).toBe(true);
  });

  it("offers Stop while a request that can be stopped runs", () => {
    render(<MantineProvider><RunBar isRunning canRun onStop={() => {}} /></MantineProvider>);

    expect(screen.getByRole("button", {name: "Stop"})).toBeTruthy();
  });
});
