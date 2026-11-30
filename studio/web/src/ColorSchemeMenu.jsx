// The switch between the light and the dark colour scheme: a menu with Light, Dark and Same as device. Mantine keeps
// the choice in this browser; with no choice made the page follows the device.
import {ActionIcon, Menu, useMantineColorScheme} from "@mantine/core";
import {MOTION_MS} from "./theme.js";

const SCHEME_LIST = [["light", "Light"], ["dark", "Dark"], ["auto", "Same as device"]];

export function ColorSchemeMenu() {
  const {colorScheme, setColorScheme} = useMantineColorScheme();
  return (
    <Menu position="bottom-end" withinPortal transitionProps={{duration: MOTION_MS}}>
      <Menu.Target>
        <ActionIcon className="scheme-button" variant="default" size={30} aria-label="Colour scheme">
          <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">
            <circle cx="12" cy="12" r="8" fill="none" stroke="currentColor" strokeWidth="2" />
            <path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor" />
          </svg>
        </ActionIcon>
      </Menu.Target>
      <Menu.Dropdown>
        {SCHEME_LIST.map(([scheme, label]) => (
          <Menu.Item key={scheme} fw={colorScheme === scheme ? 700 : 400} onClick={() => setColorScheme(scheme)}>
            {label}
          </Menu.Item>
        ))}
      </Menu.Dropdown>
    </Menu>
  );
}
