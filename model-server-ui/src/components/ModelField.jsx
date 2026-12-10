// The model part of a tool's form: the dropdown, the memory choice, a line while the server loads a model, and the notice
// that stands in for the form when the server has no model of this kind or does not answer.
import {Alert, Button, Loader, Stack, Text} from "@mantine/core";
import {IconAlertTriangle} from "@tabler/icons-react";
import {SETUP_COMMAND} from "../api/error_words.js";
import {findKindNoun, findModelName} from "../model_kinds.js";
import {useModels} from "../models_context.jsx";
import {CopyCommand} from "./CopyCommand.jsx";
import {ErrorNotice} from "./ErrorNotice.jsx";
import {MemoryChoice} from "./MemoryChoice.jsx";
import {ModelPicker} from "./ModelPicker.jsx";

// Says why a tool cannot be used, or "" when it can: the server did not answer, or it has no model of this kind.
export function findToolBlock({status, kind, choice}) {
  if (status === "failed") {
    return "unreachable";
  }
  if (status === "ready" && kind && choice.usableList.length === 0) {
    return choice.kindList.some((model) => model.installed !== false) ? "none-can-run" : "no-model";
  }
  return "";
}

export function ToolBlockNotice({block, kind}) {
  const {serverUrl, reload} = useModels();
  if (block === "unreachable") {
    return (
      <Alert color="red" variant="light" icon={<IconAlertTriangle size={18} />} role="alert">
        <Stack gap="xs">
          <Text size="sm">The model server does not answer at {serverUrl} on the machine that serves this page.</Text>
          <Button size="xs" variant="default" onClick={reload} w="fit-content">Try again</Button>
        </Stack>
      </Alert>
    );
  }
  return (
    <Alert color="red" variant="light" icon={<IconAlertTriangle size={18} />} role="alert">
      <Stack gap="xs">
        {block === "none-can-run"
          ? <Text size="sm">No {findKindNoun(kind)} model that is installed can run on the machine of the model server. The list below gives the reason for each one.</Text>
          : <Text size="sm">No {findKindNoun(kind)} model is installed on the model server. Run this on the machine that runs it:</Text>}
        <CopyCommand command={SETUP_COMMAND} />
      </Stack>
    </Alert>
  );
}

export function ModelField({id, kind, choice, label = "Model"}) {
  const {status} = useModels();
  const block = findToolBlock({status, kind, choice});
  if (block === "none-can-run") {
    return (
      <Stack gap="xs">
        <ToolBlockNotice block={block} kind={kind} />
        <div>
          <label className="field-label" htmlFor={id}>{label}</label>
          <ModelPicker id={id} label={label} choice={choice} />
        </div>
      </Stack>
    );
  }
  if (block) {
    return <ToolBlockNotice block={block} kind={kind} />;
  }
  return (
    <Stack gap="xs" className="model-field">
      <div>
        <label className="field-label" htmlFor={id}>{label}</label>
        <ModelPicker id={id} label={label} choice={choice} />
      </div>
      {choice.switching && (
        <Text size="sm" className="loading-line" role="status">
          <Loader size={14} mr={8} />Loading {findModelName(choice.switching)} into memory
        </Text>
      )}
      <ErrorNotice error={choice.switchError} toolName="the memory control" modelName={choice.selected ? findModelName(choice.selected) : ""} />
      <MemoryChoice kind={kind} model={choice.selected} value={choice.memoryChoice} onChange={choice.setMemoryChoice} />
    </Stack>
  );
}
