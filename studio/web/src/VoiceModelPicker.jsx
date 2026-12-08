// The Voice tab's choice of speech model and, for a model beside the usual ones, its voice: a menu of the models the voice server
// lists (Chatterbox, Qwen3-TTS, VelvetVoice, ZONOS3-Mini), the model's own voices, and the sounds saved to copy a voice from. A model
// that can copy a voice takes a sound to upload; the voice server keeps it, so the next visit lists it with the others. A model that
// can make a voice from a sentence (VelvetVoice) has a box for the sentence: the new voice is played once and kept in the same list.
import {useEffect, useRef, useState} from "react";
import {Button, FileButton, NativeSelect, Text, Textarea, TextInput} from "@mantine/core";
import {InfoButton} from "./InfoButton.jsx";
import {Problem, readFileAsBase64, useMaker} from "./MakerParts.jsx";
import * as api from "./api_client.js";
import {canCopyVoices, canDescribeVoices, findFirstVoice, findVoiceModel, listModelVoices, listSpeechModels} from "./voice_choices.js";

const MODEL_HELP = "Kokoro and Pocket TTS are the usual voices. Chatterbox, VelvetVoice and ZONOS3-Mini can copy a voice from a "
  + "sound you upload; VelvetVoice can also make a new voice from a sentence you write, and speaks English only; Qwen3-TTS speaks "
  + "in its own voices. The first time a model speaks, its files download, which takes a few minutes.";
const WAIT_TEXT = "Making the voice. This takes about 2 minutes.";

// The name a sound is saved under when the person typed none: its file name without the ending.
function nameFromFile(fileName) {
  return fileName.replace(/\.[^.]*$/, "");
}

// "Describe a voice": the person writes a sentence and a name, VelvetVoice makes the voice (about 2 minutes), the page plays a sample of
// it once, and `onVoiceMade(id)` puts it in the voice list as the project's voice. The sample's player stays, so it can be heard again.
function VoiceDescriber({project, onVoiceMade}) {
  const {isWorking, problem, run} = useMaker();
  const [description, setDescription] = useState("");
  const [voiceName, setVoiceName] = useState("");
  const [made, setMade] = useState(null);
  const audio = useRef(null);
  const make = async () => {
    setMade(null);
    const answer = await run(async () => {
      const described = await api.describeVoice(project.folder, voiceName.trim(), description.trim());
      await onVoiceMade(described.id);
      return described;
    });
    if (!answer) {
      return;
    }
    setMade({name: voiceName.trim(), sample: answer.sample, sampleProblem: answer.sampleProblem});
    setDescription("");
    setVoiceName("");
    setTimeout(() => audio.current && audio.current.play().catch(() => {}), 0);   // a browser may refuse to start sound by itself: the player is there
  };
  return (
    <div className="maker" role="group" aria-label="Describe a voice">
      <Textarea label="Describe a voice" aria-label="Description of the voice" name="voice-description" value={description} autosize minRows={2}
                placeholder="For example: a calm older man, slow and warm" onChange={(event) => setDescription(event.currentTarget.value)} />
      <TextInput label="Name for the new voice" aria-label="Name of the new voice" name="voice-name" value={voiceName}
                 placeholder="For example: calm man" onChange={(event) => setVoiceName(event.currentTarget.value)} />
      <Button variant="default" disabled={isWorking || !description.trim() || !voiceName.trim()} onClick={make}>Make this voice</Button>
      {isWorking && <Text size="sm" role="status">{WAIT_TEXT}</Text>}
      <Problem text={problem} />
      {made && made.sample && (
        <div className="voice-player">
          <audio ref={audio} controls src={made.sample.url} aria-label={`Sample of the voice ${made.name}`} />
        </div>
      )}
      {made && made.sampleProblem && <Problem text={made.sampleProblem} />}
    </div>
  );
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
  const addMadeVoice = async (id) => {
    const answer = await api.listSavedVoices();
    setSavedVoices(answer.saved);
    onVoiceChange(`${model}:${id}`);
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
      {model && canDescribeVoices(model, speechModels) && <VoiceDescriber project={project} onVoiceMade={addMadeVoice} />}
    </>
  );
}
