// Models: every model the server offers, what is in memory now, its size and licence, and a Load and a Free memory button for
// each one the server can control (GET /v1/models, PATCH /v1/models/{id}).
import {useState} from "react";
import {Button, Select, Stack, Table, Text, TextInput, UnstyledButton} from "@mantine/core";
import {IconArrowDown, IconArrowUp, IconPlayerPlay, IconRefresh, IconTrash} from "@tabler/icons-react";
import {ErrorNotice} from "../components/ErrorNotice.jsx";
import {MemoryChoice} from "../components/MemoryChoice.jsx";
import {ModelInfoButton} from "../components/ModelInfoButton.jsx";
import {MoreSettings} from "../components/MoreSettings.jsx";
import {RunBar, StagePlate, ToolFrame} from "../components/ToolFrame.jsx";
import {canControlMemory, explainMemoryControl, findKindNoun, findMemoryGroup, findModelName, formatBytes, KIND_LIST, MEMORY_GROUP_LIST} from "../model_kinds.js";
import {MEMORY_KEEP, useMemoryChoice, useModels} from "../models_context.jsx";
import {useSavedState} from "../saved_fields.js";
import {findTool} from "../tool_routes.js";

const TOOL = findTool("models");

// Give me the models in the order a column asks for; a model with no value for the column goes last.
export function sortModels(modelList, column, direction) {
  const valueOf = {size: (model) => model.size_on_disk_bytes, name: (model) => findModelName(model).toLowerCase()}[column];
  if (!valueOf) {
    return modelList;
  }
  const factor = direction === "down" ? -1 : 1;
  return [...modelList].sort((first, second) => {
    const [a, b] = [valueOf(first), valueOf(second)];
    if (a === undefined || a === null) {
      return b === undefined || b === null ? 0 : 1;
    }
    if (b === undefined || b === null) {
      return -1;
    }
    return a < b ? -factor : a > b ? factor : 0;
  });
}

function SortHeader({column, label, sort, onSort}) {
  const isActive = sort.column === column;
  return (
    <Table.Th aria-sort={isActive ? (sort.direction === "up" ? "ascending" : "descending") : "none"}>
      <UnstyledButton className="sort-button" onClick={() => onSort(column)}>
        {label}
        {isActive && (sort.direction === "up" ? <IconArrowUp size={14} aria-hidden="true" /> : <IconArrowDown size={14} aria-hidden="true" />)}
      </UnstyledButton>
    </Table.Th>
  );
}

function ModelRow({model, busyId, onLoad, onFree}) {
  const [memoryChoice] = useMemoryChoice(model.kind);
  const group = findMemoryGroup(model);
  const groupTitle = MEMORY_GROUP_LIST.find((entry) => entry.id === group).title;
  const isControllable = canControlMemory(model);
  const reason = explainMemoryControl(model);
  const isBusy = busyId === model.id;
  return (
    <Table.Tr>
      <Table.Td className="sticky-cell">
        <Text size="sm" fw={500}>{findModelName(model)}</Text>
        <Text size="xs" ff="monospace" c="dimmed">{model.id}</Text>
      </Table.Td>
      <Table.Td>{findKindNoun(model.kind)}</Table.Td>
      <Table.Td data-memory={group}>{groupTitle}</Table.Td>
      <Table.Td className="number-cell">{formatBytes(model.size_on_disk_bytes) || "unknown"}</Table.Td>
      <Table.Td>{model.licence || "unknown"}</Table.Td>
      <Table.Td>
        <div className="row-actions">
          <ModelInfoButton model={model} />
          <Button size="xs" variant="default" leftSection={<IconPlayerPlay size={14} />} disabled={!isControllable || isBusy}
                  title={isControllable ? undefined : reason} aria-label={`Load ${findModelName(model)} into memory`}
                  onClick={() => onLoad(model, memoryChoice === MEMORY_KEEP)}>
            Load
          </Button>
          <Button size="xs" variant="default" leftSection={<IconTrash size={14} />} disabled={!isControllable || isBusy || model.loaded !== true}
                  title={isControllable ? undefined : reason} aria-label={`Free the memory of ${findModelName(model)}`}
                  onClick={() => onFree(model)}>
            Free memory
          </Button>
        </div>
      </Table.Td>
    </Table.Tr>
  );
}

export function ModelsScreen() {
  const {modelList, status, reload, changeLoaded} = useModels();
  const [kindFilter, setKindFilter] = useSavedState("models.kindFilter", "");
  const [search, setSearch] = useSavedState("models.search", "");
  const [sort, setSort] = useSavedState("models.sort", {column: "", direction: "up"});
  const [busyId, setBusyId] = useState("");
  const [error, setError] = useState(null);
  const [errorModel, setErrorModel] = useState("");
  const [isReloading, setIsReloading] = useState(false);

  const kindList = KIND_LIST.filter((entry) => modelList.some((model) => model.kind === entry.kind));
  const shownList = sortModels(modelList.filter((model) => {
    const wanted = search.trim().toLowerCase();
    return (!kindFilter || model.kind === kindFilter)
      && (!wanted || [model.id, model.name, model.licence, model.maker].some((text) => String(text ?? "").toLowerCase().includes(wanted)));
  }), sort.column, sort.direction);

  const change = async (model, options) => {
    setBusyId(model.id);
    setError(null);
    setErrorModel(findModelName(model));
    try {
      await changeLoaded(model.id, options);
    } catch (caught) {
      setError(caught);
    } finally {
      setBusyId("");
    }
  };
  const sortBy = (column) => setSort((before) => ({column, direction: before.column === column && before.direction === "up" ? "down" : "up"}));
  const reloadList = async () => {
    setIsReloading(true);
    await reload();
    setIsReloading(false);
  };

  const stage = (
    <StagePlate title="Models on the server" facts={status === "loading" ? "Loading" : `${shownList.length} of ${modelList.length}`}>
      {status === "failed" && <ErrorNotice error={{status: 0, type: "unreachable", message: ""}} toolName={TOOL.title} />}
      <ErrorNotice error={error} toolName={TOOL.title} modelName={errorModel} />
      <div className="table-scroll">
        <Table stickyHeader verticalSpacing="xs" className="model-table" aria-label="Models">
          <Table.Thead>
            <Table.Tr>
              <SortHeader column="name" label="Model" sort={sort} onSort={sortBy} />
              <Table.Th>Kind</Table.Th>
              <Table.Th>Memory</Table.Th>
              <SortHeader column="size" label="Size on disk" sort={sort} onSort={sortBy} />
              <Table.Th>Licence</Table.Th>
              <Table.Th>Actions</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {shownList.map((model) => <ModelRow key={model.id} model={model} busyId={busyId} onFree={(target) => change(target, {loaded: false})}
                                                onLoad={(target, keepOthers) => change(target, {loaded: true, keepOthers})} />)}
          </Table.Tbody>
        </Table>
      </div>
    </StagePlate>
  );

  return (
    <ToolFrame tool={TOOL} onRun={reloadList} stage={stage}
               runBar={<RunBar isRunning={isReloading} canRun runLabel="Reload the list" runIcon={<IconRefresh size={18} />} runningText="Reloading" />}>
      <Stack gap="md">
        <TextInput id="models-search" name="model-search" label="Search" value={search} onChange={(event) => setSearch(event.currentTarget.value)} />
        <Select id="models-kind" name="kind" label="Kind" placeholder="Every kind" clearable value={kindFilter || null}
                data={kindList.map((entry) => ({value: entry.kind, label: entry.noun}))} onChange={(value) => setKindFilter(value ?? "")} />
        <MoreSettings title="What Load does with the other models">
          <Stack gap="md">
            {kindList.map((entry) => <KindMemoryChoice key={entry.kind} entry={entry} modelList={modelList} />)}
          </Stack>
        </MoreSettings>
      </Stack>
    </ToolFrame>
  );
}

function KindMemoryChoice({entry, modelList}) {
  const [value, setValue] = useMemoryChoice(entry.kind);
  const model = modelList.find((candidate) => candidate.kind === entry.kind && canControlMemory(candidate))
    ?? modelList.find((candidate) => candidate.kind === entry.kind);
  return <MemoryChoice kind={entry.kind} model={model} value={value} onChange={setValue} label={`Keep both loaded when you load a ${entry.noun} model`} />;
}
