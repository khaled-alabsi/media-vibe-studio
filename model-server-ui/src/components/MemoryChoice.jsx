// "Keep both loaded": a switch, off by default (Swap: switching model frees the previous one), on to keep both in memory.
// Each kind of model keeps its own choice in this browser. The switch is off and greyed, with one line of reason, for a model
// the server cannot load and free.
import {Stack, Switch, Text} from "@mantine/core";
import {canControlMemory, explainMemoryControl} from "../model_kinds.js";
import {MEMORY_KEEP, MEMORY_SWAP} from "../models_context.jsx";

// `model` is the model the choice is about (its memory control says whether the choice can be made); `value` is "swap" or "keep".
export function MemoryChoice({kind, model, value, onChange, label = "Keep both loaded when you switch model"}) {
  const isControllable = Boolean(model) && canControlMemory(model);
  const reason = model ? explainMemoryControl(model) : "";
  const description = value === MEMORY_KEEP ? "On: the previous model stays in memory too" : "Off: the previous model is freed";
  return (
    <Stack gap={6} className="memory-choice">
      <Switch id={`memory-${kind}`} name={`memory-${kind}`} label={label} description={isControllable ? description : ""}
              checked={value === MEMORY_KEEP} disabled={!isControllable}
              onChange={(event) => onChange(event.currentTarget.checked ? MEMORY_KEEP : MEMORY_SWAP)} />
      {!isControllable && reason && <Text size="sm" c="dimmed">{reason}</Text>}
    </Stack>
  );
}
