// A small (i) button beside a field's label. Its help opens when the button is clicked or tapped (never on hover only,
// which a phone has not), and closes with a second click, a click elsewhere or Escape. It keeps long help text out of
// the form's layout.
import {useEffect, useState} from "react";
import {ActionIcon, Popover, Text} from "@mantine/core";
import {Icon} from "./icons.jsx";
import {MOTION_MS} from "./theme.js";

// `name` is the field the help is about ("What the video is about"), so the button says "About: <name>" to a screen reader.
export function InfoButton({name, children}) {
  const [isOpen, setIsOpen] = useState(false);
  useEffect(() => {     // Escape closes it wherever the focus is: the popover itself listens only while the focus is inside it
    if (!isOpen) {
      return undefined;
    }
    const close = (event) => {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [isOpen]);
  return (
    <Popover width={280} position="bottom-start" withArrow shadow="md" withinPortal opened={isOpen} onChange={setIsOpen}
             transitionProps={{duration: MOTION_MS}}>
      <Popover.Target>
        <ActionIcon className="info-button" variant="transparent" size="sm" radius="xl" aria-label={`About: ${name}`}
                    aria-expanded={isOpen} onClick={() => setIsOpen(!isOpen)}>
          <Icon name="info" size={14} />
        </ActionIcon>
      </Popover.Target>
      <Popover.Dropdown>
        <Text size="sm">{children}</Text>
      </Popover.Dropdown>
    </Popover>
  );
}
