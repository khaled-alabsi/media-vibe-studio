// The clip's part of a music video: draw the clip from the planned scenes (the frames of the music clip page, with the song under it as it
// is), or make the whole clip from the song and her clips in one go, then watch the clips and the pictures of single seconds.
import {useEffect, useState} from "react";
import {Button, NativeSelect, NumberInput, Text, TextInput, Title} from "@mantine/core";
import * as api from "./api_client.js";
import {Disclosure} from "./Disclosure.jsx";
import {useJobStarter} from "./job_starter.js";
import {ClipChoice, listTints} from "./MusicClipChoice.jsx";
import {MusicChoice} from "./MusicChoice.jsx";
import {ClipPlayer} from "./MusicMedia.jsx";
import {
  buildFileAddress, chooseName, countFrames, KIND_CLIP, KIND_LISTENING, KIND_SPEC, KIND_STILL, KIND_VOICE, listFiles, readStillSecond, sayFile,
  sayRenderTime,
} from "./music_video_model.js";

// Give me the seconds a person typed, separated by spaces or commas, as numbers; the words that are no number are left out.
function readSecondList(text) {
  return text.split(/[\s,]+/).filter(Boolean).map(Number).filter((second) => Number.isFinite(second) && second >= 0);
}

function RenderTime({folder, specName}) {
  const [frameCount, setFrameCount] = useState(null);
  useEffect(() => {
    let isCurrent = true;
    setFrameCount(null);
    api.readMusicSpec(folder, specName).then((read) => isCurrent && setFrameCount(countFrames(read.spec))).catch(() => isCurrent && setFrameCount(null));
    return () => { isCurrent = false; };
  }, [folder, specName]);
  return frameCount === null ? null : <Text size="sm" data-testid="render-time">{sayRenderTime(frameCount)}</Text>;
}

function ClipResults({folder, fileList}) {
  const clipList = listFiles(fileList, KIND_CLIP);
  const stillList = listFiles(fileList, KIND_STILL);
  if (clipList.length === 0) {
    return <Text size="sm" c="dimmed">No clip is made yet.</Text>;
  }
  return (
    <ul className="music-file-list" aria-label="The clips">
      {[...clipList].reverse().map((entry) => (
        <li key={entry.name}>
          <Text size="sm">{sayFile(entry)}</Text>
          <ClipPlayer folder={folder} name={entry.name} />
          <div className="music-stills">
            {stillList.filter((still) => still.uses.clip === entry.name).map((still) => (
              <img key={still.name} className="music-picture" src={buildFileAddress(folder, still.name)}
                   alt={`A picture of ${entry.name} at second ${readStillSecond(still.name)}`} loading="lazy" />
            ))}
          </div>
        </li>
      ))}
    </ul>
  );
}

export function MusicClipPart({folder, fileList, contract, song, startJob}) {
  const [pickedSpec, setPickedSpec] = useState("");
  const [stills, setStills] = useState("");
  const [chosenList, setChosenList] = useState([]);
  const [tintDict, setTintDict] = useState({});
  const [pickedListening, setPickedListening] = useState("");
  const [pickedVoice, setPickedVoice] = useState("");
  const [pickedMakeSpec, setPickedMakeSpec] = useState("");
  const [drops, setDrops] = useState(contract.mostDrops);
  const {start, problem, isStarting} = useJobStarter(startJob);
  const specName = chooseName(fileList, [KIND_SPEC], pickedSpec);
  const toggle = (name) => setChosenList(chosenList.includes(name) ? chosenList.filter((other) => other !== name) : [...chosenList, name]);
  const stillList = readSecondList(stills);
  const specChoiceData = [{value: "", label: "Plan the scenes from the beats"}, ...[...listFiles(fileList, KIND_SPEC)].reverse().map((entry) => ({value: entry.name, label: sayFile(entry)}))];
  const voiceData = [{value: "", label: "Split it from the song's music"}, ...[...listFiles(fileList, KIND_VOICE)].reverse().map((entry) => ({value: entry.name, label: sayFile(entry)}))];
  const listeningData = [{value: "", label: "None: her mouth keeps moving in the silences"}, ...[...listFiles(fileList, KIND_LISTENING)].reverse().map((entry) => ({value: entry.name, label: sayFile(entry)}))];
  return (
    <section className="music-part" aria-label="The clip">
      <Title order={2} size="h3">The clip</Title>

      <Title order={3} size="h4">Draw the clip from the planned scenes</Title>
      <Text>The clip is tall, 1080 by 1920, and the song under it is left as it is.</Text>
      <MusicChoice id="clip-spec" label="The planned scenes to draw" fileList={fileList} kindList={[KIND_SPEC]} value={specName} onChange={setPickedSpec}
                   emptyWords="No scenes are planned yet. Plan them in the Scenes part." />
      {specName && <RenderTime folder={folder} specName={specName} />}
      <TextInput label={`Seconds to also write a picture of, up to ${contract.stillsMost}, separated by spaces (optional)`} name="clip-stills" value={stills}
                 onChange={(event) => setStills(event.currentTarget.value)} />
      <Button disabled={!specName || isStarting} onClick={() => start({action: "render", spec: specName, stills: stillList})}>Draw the clip</Button>

      <Disclosure title="Make the whole clip from the song and her clips in one go" isOpen={false}>
        <div className="music-part">
          <Text>One job finds the beats, splits the voice when you bring none, closes her mouth where the voice is silent when you pick a listening clip,
            plans the scenes unless you pick planned ones, and draws the clip.</Text>
          {!song && <Text size="sm" c="dimmed">Bring the song in the Song part first.</Text>}
          <ClipChoice fileList={fileList} chosenList={chosenList} tintDict={tintDict} contract={contract} onToggle={toggle}
                      onTint={(name, tint) => setTintDict({...tintDict, [name]: tint})} />
          <div className="music-row">
            <NativeSelect label="Her listening clip" name="make-listening" value={pickedListening} data={listeningData}
                          onChange={(event) => setPickedListening(event.currentTarget.value)} />
            <NativeSelect label="The song's voice" name="make-voice" value={pickedVoice} data={voiceData}
                          onChange={(event) => setPickedVoice(event.currentTarget.value)} />
            <NativeSelect label="The scenes" name="make-spec" value={pickedMakeSpec} data={specChoiceData}
                          onChange={(event) => setPickedMakeSpec(event.currentTarget.value)} />
            <NumberInput label={`How many of the loudest jumps get an effect, from 0 to ${contract.mostDrops}`} name="make-drops" value={drops} min={0}
                         max={contract.mostDrops} allowDecimal={false} clampBehavior="strict" onChange={setDrops} />
          </div>
          <Button disabled={!song || chosenList.length === 0 || isStarting}
                  onClick={() => start({action: "make", song, faces: chosenList, tints: listTints(chosenList, tintDict, contract), listeningClip: pickedListening,
                                        voice: pickedVoice, spec: pickedMakeSpec, drops, stills: stillList})}>
            Make the whole clip from the song
          </Button>
        </div>
      </Disclosure>
      {problem && <Text c="red" role="alert">{problem}</Text>}

      <Title order={3} size="h4">The clips</Title>
      <ClipResults folder={folder} fileList={fileList} />
    </section>
  );
}
