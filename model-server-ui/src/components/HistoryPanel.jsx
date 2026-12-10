// The history: every result made in this browser, newest first. Opening one shows it again in its tool with the form filled in
// as it was; "Use in" hands its picture or recording to another tool; the trash button removes one; "Clear history" removes all
// after asking.
import {useState} from "react";
import {ActionIcon, Button, Group, Menu, Modal, Text, UnstyledButton} from "@mantine/core";
import {IconArrowRight, IconTrash} from "@tabler/icons-react";
import {formatBytes} from "../model_kinds.js";
import {findTool} from "../tool_routes.js";
import {useObjectUrl} from "../use_media.js";
import {useWorkbench} from "../workbench_context.jsx";

const DATE_FORMAT = new Intl.DateTimeFormat(undefined, {dateStyle: "short", timeStyle: "short"});

// Where a result can go on: a picture to the picture tools and the presenter's face, a recording to the presenter's narration
// and to writing down.
const USE_IN_DICT = {
  picture: [["cut-out", "Cut out"], ["points", "Find points"], ["svg", "Redraw as SVG"], ["presenter", "Presenter clip, as the face"]],
  audio: [["transcribe", "Write down a recording"], ["presenter", "Presenter clip, as the narration"]],
};

export function summariseEntry(entry) {
  const request = entry.request ?? {};
  const text = request.text ?? request.prompt ?? request.description ?? request.name ?? "";
  if (text) {
    return String(text).length > 80 ? `${String(text).slice(0, 80)}…` : String(text);
  }
  if (entry.result.kind === "transcription" && entry.result.json) {
    return entry.result.json.text;
  }
  const input = entry.inputList && entry.inputList[0];
  return input ? input.name : "";
}

function Thumbnail({entry}) {
  const isPicture = entry.result.kind === "picture" && entry.result.blob;
  const url = useObjectUrl(isPicture ? entry.result.blob : null);
  return url ? <img className="history-thumb" src={url} alt="" /> : null;
}

function HistoryRow({entry}) {
  const {openEntry, carryTo, removeEntry} = useWorkbench();
  const tool = findTool(entry.tool);
  const useInList = USE_IN_DICT[entry.result.kind] ?? [];
  const carry = (toolId) => {
    const kind = entry.result.kind === "picture" ? "picture" : "audio";
    const name = kind === "picture" ? "picture.png" : "narration.wav";
    carryTo(toolId, {kind, blob: entry.result.blob, name});
  };
  return (
    <li className="history-row">
      <UnstyledButton className="history-main" onClick={() => openEntry(entry)} aria-label={`Open the ${tool.title} result from ${DATE_FORMAT.format(entry.time)}`}>
        <Thumbnail entry={entry} />
        <span className="history-text">
          <span className="history-title">{tool.title}</span>
          <span className="history-summary">{summariseEntry(entry)}</span>
          <span className="history-meta">{entry.model} · {DATE_FORMAT.format(entry.time)} · {formatBytes(entry.bytes)}</span>
        </span>
      </UnstyledButton>
      <div className="history-actions">
        {useInList.length > 0 && (
          <Menu position="bottom-end" withinPortal>
            <Menu.Target>
              <ActionIcon variant="default" size={32} aria-label="Use this result in another tool"><IconArrowRight size={16} /></ActionIcon>
            </Menu.Target>
            <Menu.Dropdown>
              <Menu.Label>Use in</Menu.Label>
              {useInList.map(([toolId, label]) => <Menu.Item key={`${toolId}-${label}`} onClick={() => carry(toolId)}>{label}</Menu.Item>)}
            </Menu.Dropdown>
          </Menu>
        )}
        <ActionIcon variant="default" color="red" size={32} onClick={() => removeEntry(entry.id)}
                    aria-label={`Remove the ${tool.title} result from ${DATE_FORMAT.format(entry.time)}`} title="Remove this result">
          <IconTrash size={16} />
        </ActionIcon>
      </div>
    </li>
  );
}

// `withTitle` is off inside the drawer, which already has the title "History" in its own header.
export function HistoryPanel({withTitle = true}) {
  const {entryList, clearHistory, historyError} = useWorkbench();
  const [isAsking, setIsAsking] = useState(false);
  return (
    <div className="history-panel">
      <Group justify={withTitle ? "space-between" : "flex-end"} className="history-head">
        {withTitle && <Text component="h2" fw={600} size="md">History</Text>}
        <Button size="xs" variant="default" leftSection={<IconTrash size={14} />} disabled={entryList.length === 0}
                onClick={() => setIsAsking(true)}>Clear history</Button>
      </Group>
      <Text size="xs" c="dimmed" mb="xs">Kept in this browser only. The oldest results go first when it holds more than 300 MB.</Text>
      {historyError && <Text size="sm" c="red" role="alert">The history could not be kept: {String(historyError.message)}</Text>}
      {entryList.length === 0 ? (
        <Text size="sm" c="dimmed">Nothing yet. Every result you make is listed here.</Text>
      ) : (
        <ul className="history-list">{entryList.map((entry) => <HistoryRow key={entry.id} entry={entry} />)}</ul>
      )}
      <Modal opened={isAsking} onClose={() => setIsAsking(false)} title="Clear the history?" centered>
        <Text size="sm">This removes all {entryList.length} results and the files they were made from. It cannot be undone.</Text>
        <Group justify="flex-end" mt="md">
          <Button variant="default" onClick={() => setIsAsking(false)}>Keep the history</Button>
          <Button color="red" onClick={async () => { await clearHistory(); setIsAsking(false); }}>Clear history</Button>
        </Group>
      </Modal>
    </div>
  );
}
