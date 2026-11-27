// A part of a panel that folds open and shut: a header button with a chevron, and the content below it. It is Mantine's
// Accordion with one item, so it looks the same everywhere and a screen reader hears the header as a button that is
// expanded or collapsed. `isOpen` is how it starts, and a later change of `isOpen` opens or folds it again (a list of
// pieces opens when its first piece is added); `onToggle(isNowOpen)` hears the user's own opening and folding.
import {useState} from "react";
import {Accordion} from "@mantine/core";
import {MOTION_MS} from "./theme.js";

export function Disclosure({title, isOpen = true, onToggle, className = "", children}) {
  const [isShown, setIsShown] = useState(isOpen);
  const [lastIsOpen, setLastIsOpen] = useState(isOpen);
  if (isOpen !== lastIsOpen) {
    setLastIsOpen(isOpen);
    setIsShown(isOpen);
  }
  const change = (valueList) => {
    const isNowOpen = valueList.length > 0;
    setIsShown(isNowOpen);
    if (onToggle) {
      onToggle(isNowOpen);
    }
  };
  return (
    <Accordion className={`disclosure ${className}`} multiple variant="unstyled" value={isShown ? ["part"] : []} onChange={change}
               transitionDuration={MOTION_MS}>
      <Accordion.Item value="part">
        <Accordion.Control className="disclosure-header">{title}</Accordion.Control>
        <Accordion.Panel>{children}</Accordion.Panel>
      </Accordion.Item>
    </Accordion>
  );
}
