// "More settings": a group of fields that starts closed, with only its title showing.
import {Accordion} from "@mantine/core";
import {MOTION_MS} from "../theme.js";

export function MoreSettings({children, title = "More settings"}) {
  return (
    <Accordion variant="default" chevronPosition="right" transitionDuration={MOTION_MS} className="more-settings">
      <Accordion.Item value="more">
        <Accordion.Control>{title}</Accordion.Control>
        <Accordion.Panel><div className="more-settings-fields">{children}</div></Accordion.Panel>
      </Accordion.Item>
    </Accordion>
  );
}
