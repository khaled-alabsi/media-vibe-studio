// The small (i) button beside a model: a click or tap opens its full facts; a second click, a click elsewhere or Escape closes
// them. Never opened by hovering, so it works on a phone.
import {useEffect, useState} from "react";
import {ActionIcon, Popover} from "@mantine/core";
import {IconInfoCircle} from "@tabler/icons-react";
import {findModelName} from "../model_kinds.js";
import {MOTION_MS} from "../theme.js";
import {ModelInfo} from "./ModelInfo.jsx";

export function ModelInfoButton({model}) {
  const [isOpen, setIsOpen] = useState(false);
  useEffect(() => {
    // Escape closes the facts wherever the focus is: it stays on the (i) button after a tap, outside the open facts
    if (!isOpen) {
      return undefined;
    }
    const closeOnEscape = (event) => event.key === "Escape" && setIsOpen(false);
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [isOpen]);
  return (
    <Popover opened={isOpen} onChange={setIsOpen} position="bottom-end" shadow="md" width={360} withinPortal
             closeOnEscape closeOnClickOutside transitionProps={{duration: MOTION_MS}} classNames={{dropdown: "info-dropdown"}}>
      <Popover.Target>
        <ActionIcon variant="transparent" size={32} onClick={() => setIsOpen((before) => !before)}
                    aria-label={`About ${findModelName(model)}`} aria-expanded={isOpen}>
          <IconInfoCircle size={18} />
        </ActionIcon>
      </Popover.Target>
      <Popover.Dropdown>
        <ModelInfo model={model} />
      </Popover.Dropdown>
    </Popover>
  );
}
