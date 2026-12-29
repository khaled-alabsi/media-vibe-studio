import {useMediaQuery} from "@mantine/hooks";

const READ_AT_ONCE = {getInitialValueInEffect: false};
export const useIsPhone = () => !useMediaQuery("(min-width: 768px)", false, READ_AT_ONCE);
export const useIsWide = () => useMediaQuery("(min-width: 1100px)", false, READ_AT_ONCE);
