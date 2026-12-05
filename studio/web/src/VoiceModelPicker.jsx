// The Voice tab's choice of speech model and, for a model beside the usual ones, its voice: a menu of the models the voice server
// lists (Chatterbox, Qwen3-TTS, ZONOS3-Mini), the model's own voices, and the sounds saved to copy a voice from. A model that can
// copy a voice takes a sound to upload; the voice server keeps it, so the next visit lists it with the others.
import {useEffect, useState} from "react";
import {Button, FileButton, NativeSelect, TextInput} from "@mantine/core";
import {InfoButton} from "./InfoButton.jsx";
import {Problem, readFileAsBase64, useMaker} from "./MakerParts.jsx";
import * as api from "./api_client.js";
import {canCopyVoices, findFirstVoice, findVoiceModel, listModelVoices, listSpeechModels} from "./voice_choices.js";

const MODEL_HELP = "Kokoro and Pocket TTS are the usual voices. Chatterbox and ZONOS3-Mini can copy a voice from a sound you "
  + "upload; Qwen3-TTS speaks in its own voices. The first time a model speaks, its files download, which takes a few minutes.";

// The name a sound is saved under when the person typed none: its file name without the ending.
function nameFromFile(fileName) {
  return fileName.replace(/\.[^.]*$/, "");
}

// `catalogue` is what the server offers (`speechModels`, `stockVoices`); `project.voice` holds the choice, written with the model in
// front of the voice. `onVoiceChange` is given the new voice of the project.
export function VoiceModelPicker({project, catalogue, onVoiceChange}) {
  const {isWorking, problem, run} = useMaker();
  const [savedVoices, setSavedVoices] = useState([]);
  const [soundName, setSoundName] = useState("");
  const speechModels = catalogue.speechModels || [];
  const model = findVoiceModel(project.voice, speechModels);
  useEffect(() => {
    api.listSavedVoices().then((answer) => setSavedVoices(answer.saved)).catch(() => setSavedVoices([]));
  }, []);
  if (!speechModels.length) {
    return null;
  }
  const upload = async (file) => {
    if (!file) {
      return;
    }
    const saved = await run(async () => api.saveVoiceSound(soundName.trim() || nameFromFile(file.name), file.name, await readFileAsBase64(file)));
    if (saved) {
      const answer = await api.listSavedVoices();
      setSavedVoices(answer.saved);
      setSoundName("");
      onVoiceChange(`${model}:${saved.id}`);
    }
  };
  return (
    <>
      <NativeSelect label={<span>The speech model, for all scenes <InfoButton name="The speech model">{MODEL_HELP}</InfoButton></span>}
                    aria-label="Speech model" name="speech-model" value={model} data={listSpeechModels(speechModels)}
                    onChange={(event) => onVoiceChange(findFirstVoice(event.currentTarget.value, catalogue.stockVoices, savedVoices))} />
      {model && (
        <NativeSelect label="The narrator's voice, for all scenes" aria-label="Narrator voice" name="voice" value={project.voice}
                      data={listModelVoices(model, catalogue.stockVoices, savedVoices)}
                      onChange={(event) => onVoiceChange(event.currentTarget.value)} />
      )}
      {model && canCopyVoices(model, speechModels) && (
        <div className="maker">
          <TextInput label="Name for a sound you upload" aria-label="Name of the sound" name="sound-name" value={soundName}
                     placeholder="Its file name, when you leave this empty" onChange={(event) => setSoundName(event.currentTarget.value)} />
          <FileButton accept="audio/*" onChange={upload}>
            {(props) => <Button {...props} variant="default" loading={isWorking}>Upload a sound to copy its voice</Button>}
          </FileButton>
          <Problem text={problem} />
        </div>
      )}
    </>
  );
}
