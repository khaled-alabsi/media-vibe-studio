// The signed-in user's menu at the top right of the start screen: the user's name, and Log out inside it.
import {Button, Menu} from "@mantine/core";
import {MOTION_MS} from "./theme.js";

export function UserMenu({user, onLogOut}) {
  return (
    <Menu position="bottom-end" withinPortal transitionProps={{duration: MOTION_MS}}>
      <Menu.Target>
        <Button size="compact-md" variant="default" aria-label={`Logged in as ${user}`} rightSection={<span aria-hidden="true">▾</span>}>
          {user}
        </Button>
      </Menu.Target>
      <Menu.Dropdown>
        <Menu.Label>Logged in as {user}</Menu.Label>
        <Menu.Item onClick={onLogOut}>Log out</Menu.Item>
      </Menu.Dropdown>
    </Menu>
  );
}
