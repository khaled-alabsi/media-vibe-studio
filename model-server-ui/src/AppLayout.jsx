// The layout, which changes with the screen width:
//   1440 and wider  rail (240 px), the tool (form and stage), history column (320 px)
//   1100 to 1439    rail, the tool; the history opens from the right
//   768 to 1099     a top bar with a menu button that opens the rail; the form above the stage; the history opens from the right
//   under 768       a top bar, a tool picker, the form above the stage, a bottom bar with the four groups; the history opens from below
// A tool stays mounted once opened, so a form and its result are still there when the person comes back to the tool.
import {useEffect, useRef, useState} from "react";
import {ActionIcon, Drawer, NavLink, SegmentedControl, Select, Tabs, Text, Title} from "@mantine/core";
import {useMediaQuery} from "@mantine/hooks";
import {IconHistory, IconMenu2, IconMovie, IconPhoto, IconServer2, IconWaveSine} from "@tabler/icons-react";
import {ColorSchemeMenu} from "./components/ColorSchemeMenu.jsx";
import {HistoryPanel} from "./components/HistoryPanel.jsx";
import {LoadedModelsMenu} from "./components/LoadedModelsMenu.jsx";
import {useModels} from "./models_context.jsx";
import {MOTION_MS} from "./theme.js";
import {buildHash, GROUP_LIST, listToolsOfGroup, TOOL_LIST} from "./tool_routes.js";
import {CutOutTool} from "./tools/CutOutTool.jsx";
import {DrawTool} from "./tools/DrawTool.jsx";
import {ModelsScreen} from "./tools/ModelsScreen.jsx";
import {MusicTool} from "./tools/MusicTool.jsx";
import {PointsTool} from "./tools/PointsTool.jsx";
import {PresenterTool} from "./tools/PresenterTool.jsx";
import {SpeakTool} from "./tools/SpeakTool.jsx";
import {SvgTool} from "./tools/SvgTool.jsx";
import {TranscribeTool} from "./tools/TranscribeTool.jsx";
import {VoicesTool} from "./tools/VoicesTool.jsx";
import {useWorkbench} from "./workbench_context.jsx";

const TOOL_COMPONENT_DICT = {
  speak: SpeakTool, voices: VoicesTool, transcribe: TranscribeTool, music: MusicTool, draw: DrawTool, "cut-out": CutOutTool,
  points: PointsTool, svg: SvgTool, presenter: PresenterTool, models: ModelsScreen,
};
const GROUP_ICON_DICT = {sound: IconWaveSine, pictures: IconPhoto, video: IconMovie, server: IconServer2};
const SWITCHER_LIMIT = 3;   // up to this many tools in a group, the phone shows them as buttons; more become a dropdown

function useLayoutName() {
  const options = {getInitialValueInEffect: false};
  const isWide = useMediaQuery("(min-width: 1440px)", false, options);
  const isLaptop = useMediaQuery("(min-width: 1100px)", false, options);
  const isTablet = useMediaQuery("(min-width: 768px)", false, options);
  return isWide ? "wide" : isLaptop ? "laptop" : isTablet ? "tablet" : "phone";
}

function Rail({onPick, footer}) {
  const {toolId} = useWorkbench();
  return (
    <nav className="rail" aria-label="Tools">
      <div className="rail-brand">
        <svg viewBox="0 0 64 64" width="26" height="26" aria-hidden="true" focusable="false" className="rail-mark">
          <rect x="2" y="2" width="60" height="60" rx="6" className="mark-fill" />
          <path d="M16 44V28M26 44V18M36 44V24M46 44V32" className="mark-bars" />
        </svg>
        <Title order={2} className="rail-title">Model workbench</Title>
      </div>
      <div className="rail-groups">
        {GROUP_LIST.map((group) => (
          <div key={group.id} role="group" aria-label={group.title} className="rail-group">
            <Text className="rail-group-title" component="h3">{group.title}</Text>
            {listToolsOfGroup(group.id).map((tool) => (
              <NavLink key={tool.id} component="a" href={buildHash(tool.id)} label={tool.title} active={tool.id === toolId}
                       aria-current={tool.id === toolId ? "page" : undefined} className="rail-link" onClick={onPick} />
            ))}
          </div>
        ))}
      </div>
      <div className="rail-footer">{footer}</div>
    </nav>
  );
}

function ServerAddress() {
  const {serverUrl, status} = useModels();
  return (
    <div className="server-address">
      <span className="server-label">Model server</span>
      <span className="server-url">{serverUrl}</span>
      {status === "failed" && <span className="server-problem">does not answer</span>}
    </div>
  );
}

function ToolSwitcher({groupId}) {
  const {toolId, openTool} = useWorkbench();
  const toolList = listToolsOfGroup(groupId);
  if (toolList.length < 2) {
    return null;
  }
  const data = toolList.map((tool) => ({value: tool.id, label: tool.title}));
  return (
    <div className="tool-switcher">
      {toolList.length <= SWITCHER_LIMIT ? (
        <SegmentedControl fullWidth data={data} value={toolId} onChange={openTool} aria-label="Tool in this group" />
      ) : (
        <Select name="tool" aria-label="Tool in this group" data={data} value={toolId} onChange={(value) => value && openTool(value)}
                allowDeselect={false} comboboxProps={{transitionProps: {duration: MOTION_MS}}} />
      )}
    </div>
  );
}

function BottomBar({groupId}) {
  const {openTool, toolId} = useWorkbench();
  const lastInGroup = useRef({});
  useEffect(() => {
    const group = TOOL_LIST.find((tool) => tool.id === toolId).group;
    lastInGroup.current[group] = toolId;
  }, [toolId]);
  return (
    <Tabs value={groupId} onChange={(group) => openTool(lastInGroup.current[group] ?? listToolsOfGroup(group)[0].id)} className="bottom-bar"
          aria-label="Groups of tools">
      <Tabs.List grow aria-label="Groups of tools">
        {GROUP_LIST.map((group) => {
          const Icon = GROUP_ICON_DICT[group.id];
          return (
            <Tabs.Tab key={group.id} value={group.id} className="bottom-tab">
              <Icon size={20} aria-hidden="true" />
              <span>{group.title}</span>
            </Tabs.Tab>
          );
        })}
      </Tabs.List>
    </Tabs>
  );
}

export function AppLayout() {
  const layout = useLayoutName();
  const {tool, toolId} = useWorkbench();
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [isHistoryOpen, setIsHistoryOpen] = useState(false);
  const [openedList, setOpenedList] = useState([toolId]);
  useEffect(() => {
    setOpenedList((before) => (before.includes(toolId) ? before : [...before, toolId]));
  }, [toolId]);
  useEffect(() => {
    document.title = `${tool.title} · Model workbench`;
  }, [tool.title]);

  const hasRail = layout === "wide" || layout === "laptop";
  const historyButton = (
    <ActionIcon variant="default" size={36} onClick={() => setIsHistoryOpen(true)} aria-label="Open the history">
      <IconHistory size={18} />
    </ActionIcon>
  );
  const railFooter = (
    <>
      <ServerAddress />
      <div className="rail-actions">
        {layout === "laptop" && historyButton}
        <LoadedModelsMenu />
        <ColorSchemeMenu />
      </div>
    </>
  );

  return (
    <div className="app" data-layout={layout}>
      {hasRail && <Rail footer={railFooter} />}
      <div className="main-column">
        {!hasRail && (
          <header className="top-bar">
            {layout === "tablet" && (
              <ActionIcon variant="default" size={36} onClick={() => setIsMenuOpen(true)} aria-label="Open the list of tools">
                <IconMenu2 size={18} />
              </ActionIcon>
            )}
            <Title order={2} className="top-title">{layout === "tablet" ? tool.title : "Model workbench"}</Title>
            {historyButton}
            <LoadedModelsMenu />
            <ColorSchemeMenu />
          </header>
        )}
        {layout === "phone" && <ToolSwitcher groupId={tool.group} />}
        <div className="work">
          <main className="tool-area">
            {TOOL_LIST.filter((entry) => openedList.includes(entry.id)).map((entry) => {
              const ToolComponent = TOOL_COMPONENT_DICT[entry.id];
              return <div key={entry.id} className="tool-slot" hidden={entry.id !== toolId}><ToolComponent /></div>;
            })}
          </main>
          {layout === "wide" && <aside className="history-column" aria-label="History"><HistoryPanel /></aside>}
        </div>
        {layout === "phone" && <BottomBar groupId={tool.group} />}
      </div>
      <Drawer opened={isMenuOpen} onClose={() => setIsMenuOpen(false)} position="left" size={280} withCloseButton={false} padding={0}
              transitionProps={{duration: MOTION_MS}} classNames={{content: "rail-drawer"}}>
        <Rail onPick={() => setIsMenuOpen(false)} footer={<ServerAddress />} />
      </Drawer>
      <Drawer opened={isHistoryOpen && layout !== "wide"} onClose={() => setIsHistoryOpen(false)} title="History"
              position={layout === "phone" ? "bottom" : "right"} size={layout === "phone" ? "85%" : 380}
              transitionProps={{duration: MOTION_MS}}>
        <HistoryPanel withTitle={false} />
      </Drawer>
    </div>
  );
}
