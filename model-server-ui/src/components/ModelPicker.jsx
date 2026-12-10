// The model dropdown: one wide button that names the model in use. A tap opens a searchable list of every model the server
// offers for this kind, grouped by "In memory now", "On disk", "Cannot run on this machine" and "Not installed". On a phone the
// list is a sheet from the bottom, opened with the cursor on its close button so the screen keyboard stays shut. A model that cannot be used here is greyed and cannot be picked; its hint line says why.
// Each entry has an (i) button that opens the model's full facts under it, usable or not.
import {useMemo, useState} from "react";
import {ActionIcon, Button, Collapse, Drawer, Popover, ScrollArea, Text, TextInput, UnstyledButton} from "@mantine/core";
import {useMediaQuery} from "@mantine/hooks";
import {IconInfoCircle, IconSearch, IconSelector} from "@tabler/icons-react";
import {describeModelHint, explainUnusable, findKindNoun, findModelName, groupModelsByMemory, isUsable} from "../model_kinds.js";
import {MOTION_MS} from "../theme.js";
import {useIsTouchScreen} from "../touch_screen.js";
import {ModelInfo} from "./ModelInfo.jsx";

export const PHONE_QUERY = "(max-width: 767px)";

function matchesSearch(model, search) {
  const wanted = search.trim().toLowerCase();
  if (!wanted) {
    return true;
  }
  return [model.id, model.name, model.maker, model.licence, model.kind].some((text) => String(text ?? "").toLowerCase().includes(wanted));
}

function ModelEntry({model, isSelected, onPick}) {
  const [isInfoOpen, setIsInfoOpen] = useState(false);
  const isUnusable = !isUsable(model);
  const name = findModelName(model);
  return (
    <div className="model-entry" data-selected={isSelected || undefined} data-unusable={isUnusable || undefined}>
      <div className="model-entry-row">
        <UnstyledButton role="option" aria-selected={isSelected} aria-disabled={isUnusable} disabled={isUnusable} className="model-entry-main"
                        onClick={() => onPick(model.id)}>
          <span className="model-entry-name">{name}</span>
          {isUnusable
            ? <span className="model-entry-hint model-entry-reason">{explainUnusable(model)}</span>
            : <span className="model-entry-hint">{describeModelHint(model) || findKindNoun(model.kind)}</span>}
        </UnstyledButton>
        <ActionIcon variant="transparent" size={36} aria-label={`About ${name}`} aria-expanded={isInfoOpen}
                    onClick={() => setIsInfoOpen((before) => !before)}>
          <IconInfoCircle size={18} />
        </ActionIcon>
      </div>
      <Collapse expanded={isInfoOpen} transitionDuration={MOTION_MS}>
        <div className="model-entry-info"><ModelInfo model={model} /></div>
      </Collapse>
    </div>
  );
}

function ModelList({modelList, selectedId, onPick, maxHeight}) {
  const [search, setSearch] = useState("");
  const groupList = useMemo(() => groupModelsByMemory(modelList.filter((model) => matchesSearch(model, search))), [modelList, search]);
  return (
    <div className="model-list">
      <TextInput name="model-search" aria-label="Search models" placeholder="Search models" value={search}
                 leftSection={<IconSearch size={16} />} onChange={(event) => setSearch(event.currentTarget.value)} />
      <ScrollArea.Autosize mah={maxHeight} type="auto" mt="xs">
        <div role="listbox" aria-label="Models">
          {groupList.map((group) => (
            <div key={group.id} role="group" aria-label={group.title}>
              <Text component="h3" className="model-group-title">{group.title}</Text>
              {group.modelList.map((model) => (
                <ModelEntry key={model.id} model={model} isSelected={model.id === selectedId} onPick={onPick} />
              ))}
            </div>
          ))}
          {groupList.length === 0 && <Text size="sm" c="dimmed" p="sm">No model matches "{search}".</Text>}
        </div>
      </ScrollArea.Autosize>
    </div>
  );
}

export function ModelPicker({id, label, choice}) {
  const isPhone = useMediaQuery(PHONE_QUERY, false, {getInitialValueInEffect: false});
  const isTouchScreen = useIsTouchScreen();   // a tablet gets the pop-up list: the cursor stays out of its search box there
  const [isOpen, setIsOpen] = useState(false);
  const selected = choice.selected;
  const pick = (modelId) => {
    setIsOpen(false);
    choice.choose(modelId);
  };
  const button = (
    <Button id={id} variant="default" fullWidth justify="space-between" className="model-button" aria-haspopup="listbox"
            aria-expanded={isOpen} rightSection={<IconSelector size={18} />} onClick={() => setIsOpen((before) => !before)}
            aria-label={`${label}: ${selected ? findModelName(selected) : "none can be used"}`}>
      <span className="model-button-name">{selected ? findModelName(selected) : "No model can be used"}</span>
      {selected && <span className="model-button-hint">{describeModelHint(selected) || findKindNoun(selected.kind)}</span>}
    </Button>
  );
  const list = <ModelList modelList={choice.kindList} selectedId={selected ? selected.id : ""} onPick={pick} maxHeight={isPhone ? "62dvh" : 380} />;
  if (isPhone) {
    return (
      <>
        {button}
        <Drawer opened={isOpen} onClose={() => setIsOpen(false)} position="bottom" size="85%" title={label}
                transitionProps={{duration: MOTION_MS}} closeButtonProps={{"data-autofocus": true}}>
          {list}
        </Drawer>
      </>
    );
  }
  return (
    <Popover opened={isOpen} onChange={setIsOpen} width="target" position="bottom-start" shadow="md" trapFocus={!isTouchScreen}
             transitionProps={{duration: MOTION_MS}}>
      <Popover.Target>{button}</Popover.Target>
      <Popover.Dropdown>{list}</Popover.Dropdown>
    </Popover>
  );
}
