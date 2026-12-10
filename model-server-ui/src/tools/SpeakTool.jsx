// Speak text: a text and a voice in, a spoken recording out (POST /v1/audio/speech).
import {useState} from "react";
import {Button, Select, Stack, Text, Textarea, TextInput} from "@mantine/core";
import {NumberField} from "../components/NumberField.jsx";
import {IconVideo} from "@tabler/icons-react";
import * as client from "../api/model_server_client.js";
import {isFieldRefused} from "../api/error_words.js";
import {AudioResult} from "../components/AudioResult.jsx";
import {ErrorNotice} from "../components/ErrorNotice.jsx";
import {ModelField, findToolBlock} from "../components/ModelField.jsx";
import {MoreSettings} from "../components/MoreSettings.jsx";
import {EmptyStage, RunBar, ToolFrame} from "../components/ToolFrame.jsx";
import {findModelName} from "../model_kinds.js";
import {useModelChoice, useModels} from "../models_context.jsx";
import {useSavedForm} from "../saved_fields.js";
import {findTool} from "../tool_routes.js";
import {useIsTouchScreen} from "../touch_screen.js";
import {useRequest} from "../use_request.js";
import {buildLanguageList, buildVoiceGroups, useVoices} from "../use_voices.js";
import {useOpenedEntry, useWorkbench} from "../workbench_context.jsx";

const TOOL = findTool("speak");

export function SpeakTool() {
  const choice = useModelChoice(TOOL.kind);
  const {status} = useModels();
  const {saveResult, carryTo} = useWorkbench();
  const {voiceList} = useVoices();
  const isTouchScreen = useIsTouchScreen();
  const request = useRequest();
  const [form, setForm] = useSavedForm("form.speak", {text: "", voice: "", language: "", speed: 1, mood: "", seed: "", exaggeration: "", cfgWeight: ""});
  const [result, setResult] = useState(null);   // {blob, engine, voice}
  const change = (field, value) => setForm((before) => ({...before, [field]: value}));

  const engine = choice.selected ? choice.selected.id : "";
  const voiceGroupList = buildVoiceGroups(voiceList, engine);
  const voiceIdList = voiceGroupList.flatMap((group) => group.items.map((item) => item.value));
  const hasVoiceList = voiceIdList.length > 0;
  const voice = hasVoiceList && !voiceIdList.includes(form.voice) ? voiceIdList[0] : form.voice;
  const languageList = buildLanguageList(voiceList, engine);
  const language = languageList.some((item) => item.value === form.language) ? form.language : languageList[0].value;
  const isBlocked = Boolean(findToolBlock({status, kind: TOOL.kind, choice}));
  const canRun = !isBlocked && Boolean(engine) && form.text.trim() !== "" && voice.trim() !== "" && !choice.switching;

  useOpenedEntry(TOOL.id, (entry) => {
    setForm((before) => ({...before, ...entry.request}));
    setResult({blob: entry.result.blob, engine: entry.model, voice: entry.request.voice});
  });

  const run = async () => {
    const body = {model: engine, voice, input: form.text, language, speed: Number(form.speed) || 1};
    if (form.mood.trim()) {
      body.instructions = form.mood.trim();
    }
    if (form.seed !== "") {
      body.seed = Number(form.seed);
    }
    if (engine === "chatterbox") {
      if (form.exaggeration !== "") {
        body.exaggeration = Number(form.exaggeration);
      }
      if (form.cfgWeight !== "") {
        body.cfg_weight = Number(form.cfgWeight);
      }
    }
    const blob = await request.run((signal) => client.speak(body, {signal}));
    if (blob) {
      setResult({blob, engine, voice});
      saveResult({tool: TOOL.id, model: engine, request: {...form, voice, language}, inputList: [],
                  result: {kind: "audio", mime: "audio/wav", blob}});
    }
  };

  const stage = result
    ? (
      <AudioResult blob={result.blob} title="Spoken text" fileName={`${result.engine}-${result.voice}.wav`}>
        <Button variant="default" leftSection={<IconVideo size={18} />}
                onClick={() => carryTo("presenter", {kind: "audio", blob: result.blob, name: "narration.wav"})}>
          Use as narration for a presenter clip
        </Button>
      </AudioResult>
    )
    : <EmptyStage>The spoken text shows here, with a player.</EmptyStage>;

  return (
    <ToolFrame tool={TOOL} onRun={run} stage={stage}
               runBar={<RunBar isRunning={request.isRunning} canRun={canRun} onStop={request.stop} startedAt={request.startedAt}
                               runningText="Speaking" note={choice.switching ? `Loading ${findModelName(choice.switching)} into memory` : ""} />}>
      <Stack gap="md">
        <ModelField id="speak-model" kind={TOOL.kind} choice={choice} label="Voice engine" />
        {!isBlocked && (
          <>
            {hasVoiceList ? (
              <Select id="speak-voice" name="voice" label="Voice" data={voiceGroupList} value={voice} searchable={!isTouchScreen}
                      onChange={(value) => change("voice", value)} error={isFieldRefused(request.error, "voice")} />
            ) : (
              <TextInput id="speak-voice" name="voice" label="Voice" value={form.voice} description="This server lists no voices for this engine, so type the voice's name."
                         onChange={(event) => change("voice", event.currentTarget.value)} error={isFieldRefused(request.error, "voice")} />
            )}
            <div>
              <Textarea id="speak-text" name="input" label="Text" autosize minRows={4} maxRows={10} value={form.text}
                        onChange={(event) => change("text", event.currentTarget.value)} error={isFieldRefused(request.error, "input")} />
              <Text size="xs" ff="monospace" c="dimmed" mt={4}>{form.text.length} characters</Text>
            </div>
            <Select id="speak-language" name="language" label="Language" data={languageList} value={language}
                    onChange={(value) => change("language", value)} error={isFieldRefused(request.error, "language")} />
            <MoreSettings>
              <NumberField id="speak-speed" name="speed" label="Speed" min={0.5} max={2} step={0.1} decimalScale={2}
                           value={form.speed} onChange={(value) => change("speed", value)} error={isFieldRefused(request.error, "speed")} />
              <TextInput id="speak-mood" name="instructions" label="Mood" value={form.mood}
                         onChange={(event) => change("mood", event.currentTarget.value)} />
              <NumberField id="speak-seed" name="seed" label="Seed" allowDecimal={false} hasSteps={false} value={form.seed}
                           onChange={(value) => change("seed", value)} />
              {engine === "chatterbox" && (
                <>
                  <NumberField id="speak-exaggeration" name="exaggeration" label="Exaggeration" min={0} max={2} step={0.1}
                               decimalScale={2} value={form.exaggeration} onChange={(value) => change("exaggeration", value)} />
                  <NumberField id="speak-cfg" name="cfg_weight" label="Guidance weight" min={0} max={1} step={0.1}
                               decimalScale={2} value={form.cfgWeight} onChange={(value) => change("cfgWeight", value)} />
                </>
              )}
            </MoreSettings>
            <ErrorNotice error={request.error} toolName={TOOL.title} modelName={engine} />
          </>
        )}
      </Stack>
    </ToolFrame>
  );
}
