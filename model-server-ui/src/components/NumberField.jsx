// A number field. With a mouse it is Mantine's NumberInput with its small arrows. On a touch screen those arrows put the
// cursor in the field, so the phone's keyboard opened on every tap: there the field has no arrows, and a field with a step
// gets a − and a + button beside it, each as tall as the field, that change the value and leave the keyboard shut.
import {ActionIcon, Group, NumberInput} from "@mantine/core";
import {IconMinus, IconPlus} from "@tabler/icons-react";
import {useIsTouchScreen} from "../touch_screen.js";

const BUTTON_SIZE = 36;   // the height of a default-size Mantine field

// Give me the value one step up (`direction` 1) or down (-1) from `value`, kept between min and max. An empty field starts
// from min (or 0).
export function stepValue({value, step = 1, min, max, decimalScale = 0, direction}) {
  const start = value === "" || value === null || value === undefined ? (min ?? 0) : Number(value);
  const moved = value === "" || value === null || value === undefined ? start : start + direction * step;
  const rounded = Number(moved.toFixed(decimalScale));
  const atLeastMin = min === undefined ? rounded : Math.max(min, rounded);
  return max === undefined ? atLeastMin : Math.min(max, atLeastMin);
}

// `hasSteps` false: a value nobody counts up to (a seed) gets no − and + on a touch screen, only the typing field.
export function NumberField({label, value, onChange, min, max, step = 1, decimalScale, hasSteps = true, ...rest}) {
  const isTouchScreen = useIsTouchScreen();
  const common = {label, value, onChange, min, max, step, decimalScale, ...rest};
  if (!isTouchScreen) {
    return <NumberInput {...common} />;
  }
  if (!hasSteps) {
    return <NumberInput {...common} hideControls />;
  }
  const move = (direction) => onChange(stepValue({value, step, min, max, decimalScale, direction}));
  const isAtMin = min !== undefined && value !== "" && Number(value) <= min;
  const isAtMax = max !== undefined && value !== "" && Number(value) >= max;
  const buttons = (
    <Group gap={4} wrap="nowrap">
      <ActionIcon variant="default" size={BUTTON_SIZE - 6} aria-label={`${label}: less`} disabled={isAtMin} onClick={() => move(-1)}>
        <IconMinus size={16} />
      </ActionIcon>
      <ActionIcon variant="default" size={BUTTON_SIZE - 6} aria-label={`${label}: more`} disabled={isAtMax} onClick={() => move(1)}>
        <IconPlus size={16} />
      </ActionIcon>
    </Group>
  );
  return <NumberInput {...common} hideControls rightSection={buttons} rightSectionWidth={2 * BUTTON_SIZE + 4} rightSectionPointerEvents="all" />;
}
