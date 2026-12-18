// The scenes' part of a music video: plan the scenes from the song's beats and the singer's clips (a first spec with one scene idea for each
// part of the song, each starting on a strong beat, and an effect on each loud jump), then choose the kind and start of each scene and
// the effect of each loud jump in the editor.
import {useState} from "react";
import {Button, NativeSelect, NumberInput, Text, Title} from "@mantine/core";
import {useJobStarter} from "./job_starter.js";
import {ClipChoice, listTints} from "./MusicClipChoice.jsx";
import {MusicChoice} from "./MusicChoice.jsx";
import {MusicSceneEditor} from "./MusicSceneEditor.jsx";
import {chooseName, KIND_PICTURE, KIND_SPEC, listBeatsOfSong, listFiles, sayFile} from "./music_video_model.js";

function PictureChoice({id, label, fileList, value, onChange}) {
  const pictureList = listFiles(fileList, KIND_PICTURE);
  return (
    <NativeSelect label={label} name={id} value={value} data={[{value: "", label: "No picture"}, ...[...pictureList].reverse().map((entry) => ({value: entry.name, label: entry.name}))]}
                  onChange={(event) => onChange(event.currentTarget.value)} />
  );
}

export function MusicScenesPart({folder, fileList, contract, song, startJob}) {
  const [chosenList, setChosenList] = useState([]);
  const [tintDict, setTintDict] = useState({});
  const [pickedBeats, setPickedBeats] = useState("");
  const [pictureBar, setPictureBar] = useState("");
  const [pictureStreet, setPictureStreet] = useState("");
  const [drops, setDrops] = useState(contract.mostDrops);
  const [pickedSpec, setPickedSpec] = useState("");
  const {start, problem, isStarting} = useJobStarter(startJob);
  const beatsList = listBeatsOfSong(fileList, song);
  const specName = chooseName(fileList, [KIND_SPEC], pickedSpec);
  const toggle = (name) => setChosenList(chosenList.includes(name) ? chosenList.filter((other) => other !== name) : [...chosenList, name]);
  const plan = () => start({action: "plan", song, faces: chosenList, tints: listTints(chosenList, tintDict, contract), beats: pickedBeats,
                            pictureBar, pictureStreet, drops});
  return (
    <section className="music-part" aria-label="The scenes">
      <Title order={2} size="h3">The scenes</Title>
      <Text>One scene idea for about every {contract.sceneTargetSeconds} seconds of the song, each starting on a strong beat, with an effect on each loud
        jump. The singer clips you tick take turns, one in each scene.</Text>

      <Title order={3} size="h4">Plan the scenes</Title>
      {!song && <Text size="sm" c="dimmed">Bring the song in the Song part first.</Text>}
      <ClipChoice fileList={fileList} chosenList={chosenList} tintDict={tintDict} contract={contract} onToggle={toggle}
                  onTint={(name, tint) => setTintDict({...tintDict, [name]: tint})} />
      <div className="music-row">
        <NativeSelect label="The beats to lay the scenes on" name="plan-beats" value={pickedBeats}
                      data={[{value: "", label: "Read them from the song again"}, ...[...beatsList].reverse().map((entry) => ({value: entry.name, label: sayFile(entry)}))]}
                      onChange={(event) => setPickedBeats(event.currentTarget.value)} />
        <NumberInput label={`How many of the loudest jumps get an effect, from 0 to ${contract.mostDrops}`} name="plan-drops" value={drops} min={0}
                     max={contract.mostDrops} allowDecimal={false} clampBehavior="strict" onChange={setDrops} />
      </div>
      <div className="music-row">
        <PictureChoice id="plan-picture-bar" label="A real bar's picture, for the scene at the bar (optional)" fileList={fileList} value={pictureBar}
                       onChange={setPictureBar} />
        <PictureChoice id="plan-picture-street" label="A real street's picture, for the scene on the street (optional)" fileList={fileList}
                       value={pictureStreet} onChange={setPictureStreet} />
      </div>
      <Button disabled={!song || chosenList.length === 0 || isStarting} onClick={plan}>Plan the scenes of this song</Button>
      {problem && <Text c="red" role="alert">{problem}</Text>}

      <Title order={3} size="h4">Change the scenes</Title>
      <MusicChoice id="scenes-spec" label="The planned scenes to change" fileList={fileList} kindList={[KIND_SPEC]} value={specName} onChange={setPickedSpec}
                   emptyWords="No scenes are planned yet. Plan them above." />
      {specName && <MusicSceneEditor key={specName} folder={folder} specName={specName} contract={contract} />}
    </section>
  );
}
