// The switch between the light and the dark colour scheme: a menu with Light, Dark and Same as device. Mantine keeps the
// choice in this browser; with no choice made the page follows the device.
import {ActionIcon, Menu, useComputedColorScheme, useMantineColorScheme} from "@mantine/core";
import {IconMoon, IconSun} from "@tabler/icons-react";
import {MOTION_MS} from "../theme.js";

const SCHEME_LIST = [["light", "Light"], ["dark", "Dark"], ["auto", "Same as device"]];

export function ColorSchemeMenu({className}) {
  const {colorScheme, setColorScheme} = useMantineColorScheme();
  const computed = useComputedColorScheme("light");
  return (
    <Menu position="bottom-end" withinPortal transitionProps={{duration: MOTION_MS}}>
      <Menu.Target>
        <ActionIcon variant="default" size={36} className={className} aria-label="Colour scheme">
          {computed === "dark" ? <IconMoon size={18} /> : <IconSun size={18} />}
        </ActionIcon>
      </Menu.Target>
      <Menu.Dropdown>
        {SCHEME_LIST.map(([scheme, label]) => (
          <Menu.Item key={scheme} fw={colorScheme === scheme ? 700 : 400} onClick={() => setColorScheme(scheme)}>{label}</Menu.Item>
        ))}
      </Menu.Dropdown>
    </Menu>
  );
}
