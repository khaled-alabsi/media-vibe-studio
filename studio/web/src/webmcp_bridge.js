// The link between the studio page and the WebMCP tools (webmcp_tools.js): the page publishes what it holds (who is logged in, the
// open project and the functions its own buttons call), and the tools read it when an agent calls them. Nothing here changes how the
// page works for a person; with no agent and no WebMCP in the browser it only holds a few references.
import {useEffect, useMemo, useRef} from "react";
import {flushSync} from "react-dom";
import * as api from "./api_client.js";
import guideText from "../../docs/agent-guide.md?raw";
import {buildTools, findModelContext, registerTools} from "./webmcp_tools.js";

const published = {app: null, editor: null};   // what the page holds now: {me, catalogue, openProject, closeProject} and the editor's view
const host = {getApp: () => published.app, getEditor: () => published.editor};

// Register the tools with this browser's modelContext. A browser with WebMCP of its own (document.modelContext) is used as it is;
// any other browser gets the MCP-B polyfill, loaded on its own after the page is drawn, which an agent's browser extension talks to.
// The polyfill answers only a page of this origin. A browser where none of this works keeps the page as it is: the warning says why.
function startWebMcp() {
  let isCurrent = true;
  let stop = () => {};
  (async () => {
    let modelContext = findModelContext(document, navigator);
    if (!modelContext) {
      window.__webModelContextOptions = {transport: {tabServer: {allowedOrigins: [window.location.origin]}, iframeServer: false}};
      await import("@mcp-b/global");
      modelContext = findModelContext(document, navigator);
    }
    if (modelContext && isCurrent) {
      stop = registerTools(modelContext, buildTools({host, api, guideText}));
    }
  })().catch((error) => console.warn(`The studio's tools for an AI agent (WebMCP) are not available: ${error.message}`));
  return () => {
    isCurrent = false;
    stop();
  };
}

// The page's top level calls this on every render: `open(project, topic)` and `close()` show a project or the start screen.
export function usePublishApp({me, catalogue, open, close}) {
  published.app = me && catalogue ? {me, catalogue, openProject: (project, topic) => flushSync(() => open(project, topic)),
                                     closeProject: () => flushSync(close)} : null;
  useEffect(startWebMcp, []);
}

// The editor calls this on every render with what its own buttons use. A tool's change goes through the same `changeProject`,
// `markUndo` and `select` as a button's, drawn at once (flushSync) so the next tool call reads the project as it now is.
export function usePublishEditor(page) {
  const latest = useRef(page);
  latest.current = page;
  const view = useMemo(() => ({
    get project() { return latest.current.project; },
    get selectedIndex() { return latest.current.selectedIndex; },
    get animationIndex() { return latest.current.animationIndex; },
    get undoCount() { return latest.current.undoCount; },
    get saveProblem() { return latest.current.saveProblem; },
    change(label, next, sceneIndex) {
      flushSync(() => {
        latest.current.markUndo(label);
        latest.current.applyListChange({project: next, index: sceneIndex});
      });
    },
    select(sceneIndex, animationIndex) {
      flushSync(() => {
        latest.current.select(sceneIndex);
        latest.current.setAnimationIndex(animationIndex);
      });
    },
    undo() { flushSync(() => latest.current.undo()); },
    saveNow() { return latest.current.saveNow(); },
    watch(address) { latest.current.watchOnStage(address); },
  }), []);
  useEffect(() => {
    published.editor = view;
    return () => {
      if (published.editor === view) {
        published.editor = null;
      }
    };
  }, [view]);
}
