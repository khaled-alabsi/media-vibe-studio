// The app: the models the server offers, what the tools share, and the layout that shows a tool.
import {AppLayout} from "./AppLayout.jsx";
import {ModelsProvider} from "./models_context.jsx";
import {WorkbenchProvider} from "./workbench_context.jsx";

export function App() {
  return (
    <ModelsProvider>
      <WorkbenchProvider>
        <AppLayout />
      </WorkbenchProvider>
    </ModelsProvider>
  );
}
