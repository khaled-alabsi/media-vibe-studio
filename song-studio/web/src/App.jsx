// The frame round the three screens: the bar with Video, Song and Build stands at the bottom of a phone and at the left of a wider screen.
import {useEffect} from "react";
import {ActionIcon, Alert, Loader, Menu, Tabs, useComputedColorScheme, useMantineColorScheme} from "@mantine/core";
import {IconMoon, IconMovie, IconMusic, IconPhoto, IconSun} from "@tabler/icons-react";
import {BuildScreen} from "./screens/BuildScreen.jsx";
import {SongScreen} from "./screens/SongScreen.jsx";
import {VideoScreen} from "./screens/VideoScreen.jsx";
import {useStudio} from "./studio_context.jsx";
import {useIsPhone} from "./use_is_phone.js";

const SCREEN_LIST = [["video", "Video", IconPhoto, VideoScreen], ["song", "Song", IconMusic, SongScreen], ["build", "Build", IconMovie, BuildScreen]];
const SCHEME_LIST = [["light", "Light"], ["dark", "Dark"], ["auto", "Same as the device"]];

function SchemeMenu() {
  const {colorScheme, setColorScheme} = useMantineColorScheme();
  const isDark = useComputedColorScheme("light") === "dark";
  return (
    <Menu>
      <Menu.Target><ActionIcon title="Light or dark" aria-label="Light or dark">{isDark ? <IconMoon size={18} /> : <IconSun size={18} />}</ActionIcon></Menu.Target>
      <Menu.Dropdown>
        {SCHEME_LIST.map(([scheme, words]) => <Menu.Item key={scheme} fw={scheme === colorScheme ? 700 : 400} onClick={() => setColorScheme(scheme)}>{words}</Menu.Item>)}
      </Menu.Dropdown>
    </Menu>
  );
}

export function App() {
  const {library, draftDict, place, go, problem, setProblem} = useStudio();
  const isPhone = useIsPhone();
  const [, words, , Screen] = SCREEN_LIST.find(([id]) => id === place.screen) ?? SCREEN_LIST[1];
  useEffect(() => { document.title = `${words} · Song Studio`; }, [words]);
  return (
    <div className="app">
      <Tabs className="screen-tabs" value={place.screen} onChange={(screen) => { go({screen}); window.scrollTo(0, 0); }} orientation={isPhone ? "horizontal" : "vertical"}>
        <Tabs.List grow={isPhone} aria-label="Screens">
          {SCREEN_LIST.map(([id, name, Icon]) => <Tabs.Tab key={id} value={id} leftSection={<Icon size={20} aria-hidden="true" />}>{name}</Tabs.Tab>)}
        </Tabs.List>
      </Tabs>
      <main className="screen">
        <header className="top">
          <h1>{words}</h1>
          <SchemeMenu />
        </header>
        {problem && <Alert className="top-problem" color="red" title="That did not work" withCloseButton closeButtonLabel="Close" onClose={() => setProblem("")}>{problem}</Alert>}
        {library && draftDict ? <Screen /> : !problem && <Loader className="first-load" />}
      </main>
    </div>
  );
}
