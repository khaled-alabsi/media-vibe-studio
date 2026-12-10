// Is the page on a touch screen (a phone or a tablet)? There a list that takes typed search text opens the screen keyboard
// over the list itself, so lists open for tapping only; with a mouse they keep their search.
import {useMediaQuery} from "@mantine/hooks";

export const TOUCH_QUERY = "(pointer: coarse)";

export function useIsTouchScreen() {
  return useMediaQuery(TOUCH_QUERY, false, {getInitialValueInEffect: false});
}
