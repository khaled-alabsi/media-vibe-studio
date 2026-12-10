// "When you switch model": Swap (free the previous model, the default) or Keep both loaded. Each kind of model keeps its own
// choice in this browser. The choice is off, with one line of reason, for a model the server cannot load and free.
import {Radio, Stack, Text} from "@mantine/core";
import {canControlMemory, explainMemoryControl} from "../model_kinds.js";
import {MEMORY_KEEP, MEMORY_SWAP} from "../models_context.jsx";

// `model` is the model the choice is about (its memory control says whether the choice can be made); `value` is "swap" or "keep".
export function MemoryChoice({kind, model, value, onChange, label = "When you switch model"}) {
  const isControllable = Boolean(model) && canControlMemory(model);
  const reason = model ? explainMemoryControl(model) : "";
  return (
    <Radio.Group name={`memory-${kind}`} label={label} value={value} onChange={onChange} className="memory-choice">
      <Stack gap={6} mt={6}>
        <Radio value={MEMORY_SWAP} label="Swap: free the previous model" disabled={!isControllable} />
        <Radio value={MEMORY_KEEP} label="Keep both loaded" disabled={!isControllable} />
        {!isControllable && reason && <Text size="sm" c="dimmed">{reason}</Text>}
      </Stack>
    </Radio.Group>
  );
}
