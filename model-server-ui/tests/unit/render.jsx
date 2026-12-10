// Renders a component the way the page does: inside Mantine with the workbench's theme, the models of the server, and the shared
// state of the tools (with a history kept in a fresh IndexedDB).
import {IDBFactory} from "fake-indexeddb";
import {render} from "@testing-library/react";
import {MantineProvider} from "@mantine/core";
import {createHistoryStore} from "../../src/history_store.js";
import {ModelsProvider} from "../../src/models_context.jsx";
import {buildCssVariables, buildTheme} from "../../src/theme.js";
import {WorkbenchProvider} from "../../src/workbench_context.jsx";

export function renderInApp(ui, {store = createHistoryStore({indexedDb: new IDBFactory()})} = {}) {
  return render(
    <MantineProvider theme={buildTheme()} cssVariablesResolver={() => buildCssVariables()} env="test">
      <ModelsProvider>
        <WorkbenchProvider store={store}>{ui}</WorkbenchProvider>
      </ModelsProvider>
    </MantineProvider>,
  );
}

// Make a File that stands for a picture or a recording.
export function makeFile(name, type, text = "data") {
  return new File([text], name, {type});
}
