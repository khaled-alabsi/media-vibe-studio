import "@fontsource-variable/instrument-sans/index.css";
import "@mantine/core/styles.css";
import "./app.css";
import {createRoot} from "react-dom/client";
import {MantineProvider} from "@mantine/core";
import {App} from "./App.jsx";
import {StudioProvider} from "./studio_context.jsx";
import {buildCssVariables, buildFaviconHref, theme} from "./theme.js";

document.querySelector("link[rel=icon]").href = buildFaviconHref();

createRoot(document.getElementById("root")).render(
  <MantineProvider theme={theme} defaultColorScheme="auto" cssVariablesResolver={buildCssVariables}>
    <StudioProvider><App /></StudioProvider>
  </MantineProvider>,
);
