// Write down a recording: a recording in, its text out, with the time of every word on request (POST /v1/audio/transcriptions).
import {useState} from "react";
import {Button, CopyButton, Select, Stack, Switch, Text} from "@mantine/core";
import {IconCheck, IconCopy} from "@tabler/icons-react";
import * as client from "../api/model_server_client.js";
import {AudioPlayerRow} from "../components/AudioResult.jsx";
import {ErrorNotice} from "../components/ErrorNotice.jsx";
import {AUDIO_TYPE_LIST, FilePicker} from "../components/FilePicker.jsx";
import {ModelField, findToolBlock} from "../components/ModelField.jsx";
import {RecordButton} from "../components/RecordButton.jsx";
import {EmptyStage, RunBar, StagePlate, ToolFieldset, ToolFrame} from "../components/ToolFrame.jsx";
import {useModelChoice, useModels} from "../models_context.jsx";
import {useSavedState} from "../saved_fields.js";
import {findTool} from "../tool_routes.js";
import {useIsTouchScreen} from "../touch_screen.js";
import {useRequest} from "../use_request.js";
import {useAudioPlayer} from "../use_media.js";
import {useCarriedFile, useOpenedEntry, useWorkbench} from "../workbench_context.jsx";

const TOOL = findTool("transcribe");
const LANGUAGE_CODE_LIST = ["ar", "cs", "da", "de", "el", "en", "es", "fi", "fr", "he", "hi", "hu", "id", "it", "ja", "ko", "nl", "no",
                            "pl", "pt", "ro", "ru", "sv", "th", "tr", "uk", "vi", "zh"];
const NAMES = new Intl.DisplayNames(["en"], {type: "language"});
const LANGUAGE_LIST = [{value: "", label: "Find it by itself"},
                       ...LANGUAGE_CODE_LIST.map((code) => ({value: code, label: NAMES.of(code)})).sort((a, b) => a.label.localeCompare(b.label))];

// Which word is being said at this second? (-1 when none)
export function findCurrentWordIndex(wordList, seconds) {
  return wordList.findIndex((word) => seconds >= word.start && seconds < word.end);
}

function WordTimes({wordList, player}) {
  const current = findCurrentWordIndex(wordList, player.currentTime);
  return (
    <div className="word-times" aria-label="Words with their start time">
      {wordList.map((word, index) => (
        <button type="button" key={`${index}-${word.start}`} className="word-time" data-current={index === current || undefined}
                onClick={() => player.seek(word.start)} aria-label={`${word.word}, at ${word.start.toFixed(2)} seconds`}>
          <span>{word.word}</span>
          <span className="word-time-start">{word.start.toFixed(2)}</span>
        </button>
      ))}
    </div>
  );
}

export function TranscribeTool() {
  const choice = useModelChoice(TOOL.kind);
  const {status} = useModels();
  const {saveResult} = useWorkbench();
  const isTouchScreen = useIsTouchScreen();
  const request = useRequest();
  const [file, setFile] = useState(null);
  const [language, setLanguage] = useSavedState("transcribe.language", "");
  const [withWordTimes, setWithWordTimes] = useSavedState("transcribe.withWordTimes", true);
  const [reply, setReply] = useState(null);
  const player = useAudioPlayer(reply ? reply.file : null);
  const model = choice.selected;
  const canRun = !findToolBlock({status, kind: TOOL.kind, choice}) && Boolean(file) && !choice.switching;

  useCarriedFile(TOOL.id, (carried) => setFile(new File([carried.blob], carried.name, {type: carried.blob.type || "audio/wav"})));
  useOpenedEntry(TOOL.id, (entry) => {
    const input = entry.inputList[0];
    setFile(input ? new File([input.blob], input.name, {type: input.blob.type}) : null);
    setLanguage(entry.request.language ?? "");
    setWithWordTimes(Boolean(entry.request.withWordTimes));
    setReply({...entry.result.json, file: input ? input.blob : null});
  });

  const run = async () => {
    const answer = await request.run((signal) => client.transcribe({file, language, withWordTimes, signal}));
    if (answer) {
      setReply({...answer, file});
      saveResult({tool: TOOL.id, model: model ? model.id : "", request: {language, withWordTimes},
                  inputList: [{field: "file", name: file.name, blob: file}], result: {kind: "transcription", json: answer}});
    }
  };

  const wordList = reply && Array.isArray(reply.words) ? reply.words : [];
  const stage = reply ? (
    <StagePlate title="Text of the recording"
                facts={[reply.language, reply.duration ? `${reply.duration.toFixed(1)} s` : ""].filter(Boolean).join(" · ")}>
      {reply.file && <AudioPlayerRow blob={reply.file} player={player} />}
      <Text className="transcript" data-testid="transcript">{reply.text}</Text>
      <div className="result-actions">
        <CopyButton value={reply.text}>
          {({copied, copy}) => (
            <Button variant="default" onClick={copy} leftSection={copied ? <IconCheck size={18} /> : <IconCopy size={18} />}>
              {copied ? "Copied" : "Copy the text"}
            </Button>
          )}
        </CopyButton>
      </div>
      {wordList.length > 0 && <WordTimes wordList={wordList} player={player} />}
    </StagePlate>
  ) : <EmptyStage>The text of the recording shows here.</EmptyStage>;

  return (
    <ToolFrame tool={TOOL} onRun={run} stage={stage}
               runBar={<RunBar isRunning={request.isRunning} canRun={canRun} onStop={request.stop} startedAt={request.startedAt}
                               runningText="Writing it down" />}>
      <Stack gap="md">
        <ModelField id="transcribe-model" kind={TOOL.kind} choice={choice} />
        <ToolFieldset block={findToolBlock({status, kind: TOOL.kind, choice})}>
        <FilePicker id="transcribe-file" name="file" label="Recording" noun="recording" file={file} onFile={setFile} acceptList={AUDIO_TYPE_LIST} />
        <RecordButton onRecorded={setFile} />
        <Select id="transcribe-language" name="language" label="Language" data={LANGUAGE_LIST} value={language} searchable={!isTouchScreen}
                onChange={(value) => setLanguage(value ?? "")} />
        <Switch id="transcribe-words" name="words" label="Word times" checked={withWordTimes}
                onChange={(event) => setWithWordTimes(event.currentTarget.checked)} />
        <ErrorNotice error={request.error} toolName={TOOL.title} modelName={model ? model.id : ""} />
        </ToolFieldset>
      </Stack>
    </ToolFrame>
  );
}
