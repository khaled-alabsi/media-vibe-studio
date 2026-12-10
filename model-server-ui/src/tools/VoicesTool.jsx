// Voices: the voices the server knows (GET /v1/voices) and a form that saves a new one from a recording or a description
// (POST /v1/voices).
import {useState} from "react";
import {Select, SegmentedControl, Stack, Table, Text, Textarea, TextInput} from "@mantine/core";
import {IconDeviceFloppy} from "@tabler/icons-react";
import * as client from "../api/model_server_client.js";
import {isFieldRefused} from "../api/error_words.js";
import {AUDIO_TYPE_LIST, FilePicker} from "../components/FilePicker.jsx";
import {ErrorNotice} from "../components/ErrorNotice.jsx";
import {RecordButton} from "../components/RecordButton.jsx";
import {RunBar, StagePlate, ToolFrame} from "../components/ToolFrame.jsx";
import {useSavedState} from "../saved_fields.js";
import {findTool} from "../tool_routes.js";
import {useRequest} from "../use_request.js";
import {useVoices} from "../use_voices.js";

const TOOL = findTool("voices");
const SOURCE_LIST = [{value: "file", label: "A recording"}, {value: "microphone", label: "The microphone"}, {value: "description", label: "A description"}];

function describeVoiceEngines(voice) {
  return voice.engine ?? (voice.engine_list ?? []).join(", ");
}

export function VoicesTool() {
  const {voiceList, error: listError, isLoading, reload} = useVoices();
  const request = useRequest();
  const [source, setSource] = useSavedState("voices.source", "file");
  const [name, setName] = useSavedState("voices.name", "");
  const [file, setFile] = useState(null);
  const [description, setDescription] = useSavedState("voices.description", "");
  const [engineFilter, setEngineFilter] = useSavedState("voices.engineFilter", "");
  const [search, setSearch] = useSavedState("voices.search", "");

  const engineList = [...new Set(voiceList.flatMap((voice) => (voice.engine ? [voice.engine] : voice.engine_list ?? [])))].sort();
  const shownList = voiceList.filter((voice) => {
    const ofEngine = !engineFilter || voice.engine === engineFilter || (voice.engine_list ?? []).includes(engineFilter);
    const wanted = search.trim().toLowerCase();
    return ofEngine && (!wanted || `${voice.label} ${voice.id}`.toLowerCase().includes(wanted));
  });
  const hasSource = source === "description" ? description.trim() !== "" : Boolean(file);
  const canRun = name.trim() !== "" && hasSource;

  const run = async () => {
    const saved = await request.run((signal) => client.saveVoice({
      name: name.trim(), file: source === "description" ? null : file, description: source === "description" ? description.trim() : "", signal,
    }));
    if (saved) {
      setName("");
      setFile(null);
      setDescription("");
      reload();
    }
  };

  const stage = (
    <StagePlate title="Voices on the server" facts={isLoading ? "Loading" : `${shownList.length} of ${voiceList.length}`}>
      <div className="voice-filters">
        <TextInput name="voice-search" aria-label="Search voices" placeholder="Search voices" value={search}
                   onChange={(event) => setSearch(event.currentTarget.value)} />
        <Select id="voice-engine" name="voice-engine" aria-label="Show the voices of one engine" placeholder="Every engine" clearable
                data={engineList} value={engineFilter || null} onChange={(value) => setEngineFilter(value ?? "")} />
      </div>
      <ErrorNotice error={listError} toolName={TOOL.title} />
      <div className="table-scroll">
        <Table stickyHeader verticalSpacing="xs" className="voice-table" aria-label="Voices">
          <Table.Thead>
            <Table.Tr>
              <Table.Th>Voice</Table.Th>
              <Table.Th>Engine</Table.Th>
              <Table.Th>Language</Table.Th>
              <Table.Th>Where it comes from</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {shownList.map((voice) => (
              <Table.Tr key={`${describeVoiceEngines(voice)}-${voice.id}`}>
                <Table.Td>{voice.label || voice.id}<Text size="xs" ff="monospace" c="dimmed" className="voice-id">{voice.id}</Text></Table.Td>
                <Table.Td>{describeVoiceEngines(voice)}</Table.Td>
                <Table.Td>{voice.language || "any"}</Table.Td>
                <Table.Td>{voice.kind === "saved" ? "Saved by a person" : "Built in"}</Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </div>
    </StagePlate>
  );

  return (
    <ToolFrame tool={TOOL} onRun={run} stage={stage}
               runBar={<RunBar isRunning={request.isRunning} canRun={canRun} onStop={request.stop} startedAt={request.startedAt}
                               runLabel="Save voice" runIcon={<IconDeviceFloppy size={18} />} runningText="Saving the voice" />}>
      <Stack gap="md">
        <TextInput id="voice-name" name="name" label="Name of the new voice" value={name}
                   onChange={(event) => setName(event.currentTarget.value)} error={isFieldRefused(request.error, "name")} />
        <div>
          <span className="field-label" id="voice-source-label">Make it from</span>
          <SegmentedControl fullWidth data={SOURCE_LIST} value={source} onChange={setSource} aria-labelledby="voice-source-label" />
        </div>
        {source === "file" && (
          <FilePicker id="voice-file" name="file" label="Recording of the voice" noun="recording" file={file} onFile={setFile}
                      acceptList={AUDIO_TYPE_LIST} />
        )}
        {source === "microphone" && (
          <Stack gap="xs">
            <RecordButton onRecorded={setFile} />
            {file && <Text size="sm">Recorded: {file.name}</Text>}
          </Stack>
        )}
        {source === "description" && (
          <Textarea id="voice-description" name="description" label="Describe the voice" autosize minRows={3} value={description}
                    onChange={(event) => setDescription(event.currentTarget.value)} error={isFieldRefused(request.error, "description")} />
        )}
        <ErrorNotice error={request.error} toolName={TOOL.title} />
      </Stack>
    </ToolFrame>
  );
}
