// The button beside the colour scheme that lists the models in the server's memory now. A tap reloads the list and opens it:
// each model with how long it has been unused, when the server frees it for that, and a Free button that frees it now.
import {useState} from "react";
import {ActionIcon, Button, Indicator, Popover, Stack, Text} from "@mantine/core";
import {IconCpu} from "@tabler/icons-react";
import {describeError} from "../api/error_words.js";
import {findKindNoun, findModelName} from "../model_kinds.js";
import {useModels} from "../models_context.jsx";
import {MOTION_MS} from "../theme.js";

// Give me "3 min" for 200 seconds, "under a minute" below 60.
export function formatMinutes(seconds) {
  return seconds < 60 ? "under a minute" : `${Math.floor(seconds / 60)} min`;
}

// Give me the line under a model in memory: how long it has been unused and when the server frees it.
export function describeIdle(model) {
  const unused = model.unused_seconds === null || model.unused_seconds === undefined ? "" : `Unused for ${formatMinutes(model.unused_seconds)}`;
  let freeing = "";
  if (model.idle_minutes === 0) {
    freeing = "never freed for being unused";
  } else if (typeof model.idle_minutes === "number") {
    freeing = `freed after ${model.idle_minutes} min unused`;
  }
  return [unused, freeing].filter(Boolean).join(" · ");
}

function LoadedModelRow({model}) {
  const {changeLoaded} = useModels();
  const [isFreeing, setIsFreeing] = useState(false);
  const [error, setError] = useState(null);
  const name = findModelName(model);
  const free = async () => {
    setIsFreeing(true);
    setError(null);
    try {
      await changeLoaded(model.id, {loaded: false});
    } catch (failure) {
      setError(failure);
    } finally {
      setIsFreeing(false);
    }
  };
  return (
    <div className="loaded-model-row">
      <div className="loaded-model-text">
        <Text size="sm" fw={600}>{name}</Text>
        <Text size="xs" c="dimmed">{[findKindNoun(model.kind), describeIdle(model)].filter(Boolean).join(" · ")}</Text>
        {error && <Text size="xs" c="red" role="alert">{describeError(error, {toolName: "the memory control", modelName: name}).message}</Text>}
      </div>
      <Button size="xs" variant="default" loading={isFreeing} onClick={free} aria-label={`Free ${name} from memory`}>Free</Button>
    </div>
  );
}

export function LoadedModelsMenu() {
  const {modelList, reload} = useModels();
  const [isOpen, setIsOpen] = useState(false);
  const loadedList = modelList.filter((model) => model.loaded === true);
  const toggle = () => {
    if (!isOpen) {
      reload();                                              // fresh "unused for" times each time the list opens
    }
    setIsOpen((before) => !before);
  };
  return (
    <Popover opened={isOpen} onChange={setIsOpen} position="bottom-end" shadow="md" width={320} withinPortal
             transitionProps={{duration: MOTION_MS}}>
      <Popover.Target>
        <Indicator label={loadedList.length} size={16} disabled={loadedList.length === 0} offset={4}>
          <ActionIcon variant="default" size={36} onClick={toggle} aria-expanded={isOpen}
                      aria-label={`Models in memory: ${loadedList.length}`}>
            <IconCpu size={18} />
          </ActionIcon>
        </Indicator>
      </Popover.Target>
      <Popover.Dropdown className="loaded-models-dropdown">
        <Text size="sm" fw={700} mb="xs">Models in memory</Text>
        {loadedList.length === 0
          ? <Text size="sm" c="dimmed">No model is in memory now.</Text>
          : <Stack gap="xs">{loadedList.map((model) => <LoadedModelRow key={model.id} model={model} />)}</Stack>}
      </Popover.Dropdown>
    </Popover>
  );
}
