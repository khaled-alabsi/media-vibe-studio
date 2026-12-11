// Everything the server knows about one model: its full name, who made it, size, licence and what it does.
// `model` is a list entry merged with the full record (see ModelsProvider); a field the server did not send is left out.
import {Anchor, Text} from "@mantine/core";
import {explainMemoryControl, findKindNoun, formatBytes, findModelName} from "../model_kinds.js";

const DETAIL_LABEL_DICT = {
  side_px: "Picture side in pixels",
  steps: "Steps",
  guidance: "Guidance",
  quality: "Quality",
  draws: "What it draws",
  credit: "Credit",
  credit_line: "Credit line",
  conditions: "Licence conditions",
  takes_reference_pictures: "Takes reference pictures",
  follows_reference_size: "An edit keeps the size of the first picture",
  max_seconds: "Longest music in seconds",
};

// Give me a detail the way a person reads it: yes or no for a switch, the text for the rest.
function formatDetail(value) {
  if (typeof value === "boolean") {
    return value ? "yes" : "no";
  }
  return String(value);
}

function buildFactList(model) {
  const factList = [];
  const add = (label, value) => {
    if (value !== undefined && value !== null && value !== "") {
      factList.push([label, value]);
    }
  };
  add("Made by", model.maker);
  add("Id on the server", <code>{model.id}</code>);
  add("Kind", findKindNoun(model.kind));
  add("Licence", model.licence);
  add("Size on disk", formatBytes(model.size_on_disk_bytes));
  add("Memory it needs", model.memory_gb ? `${model.memory_gb} GB` : "");
  add("Typical time for one result", model.seconds_per_item ? `${model.seconds_per_item} s` : "");
  add("Runs on", model.device);
  if (model.huggingface_url || model.repository) {
    add("Source", <Anchor href={model.huggingface_url || `https://huggingface.co/${model.repository}`} target="_blank" rel="noreferrer">{model.repository || model.huggingface_url}</Anchor>);
  }
  for (const [key, value] of Object.entries(model.details ?? {})) {
    add(DETAIL_LABEL_DICT[key] ?? key, value === null ? null : formatDetail(value));
  }
  return factList;
}

export function ModelInfo({model}) {
  const factList = buildFactList(model);
  const memoryNote = explainMemoryControl(model);
  return (
    <div className="model-info" data-testid={`model-info-${model.id}`}>
      <Text fw={600} size="sm">{findModelName(model)}</Text>
      {model.does && <Text size="sm" mt={4}>{model.does}</Text>}
      <dl className="fact-list">
        {factList.map(([label, value]) => (
          <div key={label} className="fact-row">
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      {model.load_note && <Text size="sm" c="dimmed">{model.load_note}</Text>}
      {memoryNote && <Text size="sm" c="dimmed">{memoryNote}</Text>}
    </div>
  );
}
