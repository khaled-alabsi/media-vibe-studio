// Starts the model workbench: Mantine with the workbench's theme, the colour scheme following the device until the person
// picks one, IBM Plex bundled with the page, and the tab's icon in the theme's primary colour.
import "@fontsource/ibm-plex-sans/latin-400.css";
import "@fontsource/ibm-plex-sans/latin-500.css";
import "@fontsource/ibm-plex-sans/latin-600.css";
import "@fontsource/ibm-plex-mono/latin-400.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "@mantine/core/styles.css";
import "@mantine/dropzone/styles.css";
import "./app.css";
import {createRoot} from "react-dom/client";
import {MantineProvider} from "@mantine/core";
import {App} from "./App.jsx";
import {buildCssVariables, buildFaviconHref, buildTheme} from "./theme.js";

const iconLink = document.querySelector("link[rel=icon]");
iconLink.type = "image/svg+xml";
iconLink.href = buildFaviconHref();

createRoot(document.getElementById("root")).render(
  <MantineProvider theme={buildTheme()} defaultColorScheme="auto" cssVariablesResolver={() => buildCssVariables()}>
    <App />
  </MantineProvider>,
);
