// Starts Media Vibe Studio: Mantine with the studio's theme, the colour scheme following the device until the user
// picks one, and the tab's icon in the theme's primary colour.
import "@mantine/core/styles.css";
import "./app.css";
import {createRoot} from "react-dom/client";
import {MantineProvider} from "@mantine/core";
import {App} from "./App.jsx";
import {buildCssVariables, buildFaviconHref, buildTheme} from "./theme.js";

const theme = buildTheme();

const iconLink = document.querySelector("link[rel=icon]");
iconLink.type = "image/svg+xml";
iconLink.href = buildFaviconHref();

createRoot(document.getElementById("root")).render(
  <MantineProvider theme={theme} defaultColorScheme="auto" cssVariablesResolver={() => buildCssVariables()}>
    <App />
  </MantineProvider>,
);
