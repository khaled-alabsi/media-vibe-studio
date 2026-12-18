// The shots' part of a music video: shots made by a video model from words and, for the model that takes one, a picture of the singer
// (each with its licence shown), and the shots joined into one tall clip under the song, cut from shot to shot on its strong beats.
import {useState} from "react";
import {Button, Checkbox, NativeSelect, NumberInput, Text, Textarea, TextInput, Title} from "@mantine/core";
import {Disclosure} from "./Disclosure.jsx";
import {useJobStarter} from "./job_starter.js";
import {BringFile, MusicChoice} from "./MusicChoice.jsx";
import {ClipPlayer} from "./MusicMedia.jsx";
import {ModelLicence} from "./ModelLicence.jsx";
import {ItemIconButton} from "./RemoveButton.jsx";
import {chooseName, KIND_CLOSED, KIND_JOINED, KIND_PICTURE, KIND_SHOT, KIND_SINGING, listBeatsOfSong, listFiles, sayFile} from "./music_video_model.js";

const CLIP_ACCEPT = "video/mp4,.mp4";

// Give me a video model's name as a person reads it: its maker and its name without the files it loads.
function sayModel(card) {
  return `${card.maker} ${card.fullName.split(" (")[0]}`;
}

function JoinList({fileList, chosenList, onChange}) {
  const joinableList = listFiles(fileList, KIND_SHOT, KIND_SINGING, KIND_CLOSED);
  const toggle = (name) => onChange(chosenList.includes(name) ? chosenList.filter((other) => other !== name) : [...chosenList, name]);
  const move = (name, step) => {
    const index = chosenList.indexOf(name);
    const next = [...chosenList];
    next.splice(index + step, 0, next.splice(index, 1)[0]);
    onChange(next);
  };
  if (joinableList.length === 0) {
    return <Text size="sm" c="dimmed">No shot is here yet. Make one above, or bring one.</Text>;
  }
  return (
    <ul className="music-join-list" aria-label="The shots to join, in the order they play">
      {joinableList.map((entry) => {
        const position = chosenList.indexOf(entry.name);
        return (
          <li key={entry.name} className="music-join-row">
            <Checkbox label={sayFile(entry)} name={`join-${entry.name}`} checked={position >= 0} onChange={() => toggle(entry.name)} />
            {position >= 0 && (
              <span className="music-join-order">
                <Text size="sm">Plays number {position + 1}</Text>
                <ItemIconButton icon="up" label={`Play ${entry.name} earlier`} onClick={() => position > 0 && move(entry.name, -1)} />
                <ItemIconButton icon="down" label={`Play ${entry.name} later`} onClick={() => position < chosenList.length - 1 && move(entry.name, 1)} />
              </span>
            )}
          </li>
        );
      })}
    </ul>
  );
}

export function MusicShotsPart({folder, fileList, contract, cardList, song, onBring, startJob}) {
  const [model, setModel] = useState(contract.shotModelWithPictureList[0]);
  const [pickedPicture, setPickedPicture] = useState("");
  const [prompt, setPrompt] = useState("");
  const [seconds, setSeconds] = useState(contract.shotMostSeconds);
  const [size, setSize] = useState(contract.shotSize);
  const [seed, setSeed] = useState(contract.shotSeed);
  const [negativePrompt, setNegativePrompt] = useState(contract.shotNegativePrompt);
  const [modelPath, setModelPath] = useState("");
  const [joinList, setJoinList] = useState([]);
  const [pickedBeats, setPickedBeats] = useState("");
  const [songStart, setSongStart] = useState(0);
  const [longest, setLongest] = useState("");
  const {start, problem, isStarting} = useJobStarter(startJob);
  const videoCardList = cardList ? cardList.filter((card) => card.kind === "video") : [];
  const modelCard = videoCardList.find((card) => card.id === model);
  const isWithPicture = contract.shotModelWithPictureList.includes(model);
  const picture = chooseName(fileList, [KIND_PICTURE], pickedPicture);
  const beatsList = listBeatsOfSong(fileList, song);
  const shotList = listFiles(fileList, KIND_SHOT);
  const joinedList = listFiles(fileList, KIND_JOINED);
  const makeShot = () => start({action: "shot", model, prompt, face: isWithPicture ? picture : "", seconds, size, seed, negativePrompt, modelPath});
  const joinShots = () => start({action: "join", song, shots: joinList, beats: pickedBeats, songStart, maxSeconds: longest});
  return (
    <section className="music-part" aria-label="The shots">
      <Title order={2} size="h3">The shots</Title>
      <Text>A video model makes a shot of up to {contract.shotMostSeconds} seconds from your words, and the shots are joined into one clip.
        Keep throws, falls and flights out of the words, and keep signs and labels out of view: the shots are not natural there.</Text>

      <Title order={3} size="h4">Make a shot from words</Title>
      {cardList
        ? <NativeSelect label="The video model that makes the shot" name="shot-model" value={model}
                        data={videoCardList.map((card) => ({value: card.id, label: `${sayModel(card)}: ${card.role}`}))}
                        onChange={(event) => setModel(event.currentTarget.value)} />
        : <Text c="dimmed">Reading the licences of the video models…</Text>}
      {modelCard && <ModelLicence card={modelCard} />}
      {isWithPicture && (
        <>
          <BringFile kind={KIND_PICTURE} label="Bring a picture of the singer from your computer" accept="image/png,image/jpeg,.png,.jpg,.jpeg"
                     onBring={async (kind, file) => setPickedPicture((await onBring(kind, file)).name)} />
          <MusicChoice id="shot-picture" label="The picture of the singer this shot keeps" fileList={fileList} kindList={[KIND_PICTURE]} value={picture}
                       onChange={setPickedPicture} emptyWords="This model needs a picture of the singer. Bring one from your computer." />
        </>
      )}
      <Textarea label="What the shot shows: who she is, what she does, where, the light and the camera's move" name="shot-prompt" value={prompt} autosize
                minRows={3} maxRows={8} onChange={(event) => setPrompt(event.currentTarget.value)} />
      <div className="music-row">
        <NumberInput label={`How long the shot lasts, in seconds, up to ${contract.shotMostSeconds}`} name="shot-seconds" value={seconds} min={1}
                     max={contract.shotMostSeconds} step={0.5} clampBehavior="strict" onChange={setSeconds} />
        <NativeSelect label="The shot's size" name="shot-size" value={size} data={contract.shotSizeList.map((entry) => ({value: entry.size, label: entry.words}))}
                      onChange={(event) => setSize(event.currentTarget.value)} />
        <NumberInput label="The seed: the same words and seed make the same shot" name="shot-seed" value={seed} min={0} allowDecimal={false}
                     onChange={setSeed} />
      </div>
      <Textarea label="What the shot must not show" name="shot-negative-prompt" value={negativePrompt} autosize minRows={2} maxRows={5}
                onChange={(event) => setNegativePrompt(event.currentTarget.value)} />
      <Disclosure title="Where the model's own files are, when they are not in the model server's models folder" isOpen={false}>
        <TextInput label="A file or a folder on the model server's computer" name="shot-model-path" value={modelPath}
                   onChange={(event) => setModelPath(event.currentTarget.value)} />
      </Disclosure>
      <Button disabled={!cardList || isStarting || !prompt.trim() || (isWithPicture && !picture)} onClick={makeShot}>Make the shot</Button>
      <BringFile kind={KIND_SHOT} label="Bring a shot you made before" accept={CLIP_ACCEPT} onBring={onBring} />
      {shotList.length > 0 && (
        <ul className="music-file-list" aria-label="The shots">
          {[...shotList].reverse().map((entry) => <li key={entry.name}><Text size="sm">{sayFile(entry)}</Text><ClipPlayer folder={folder} name={entry.name} /></li>)}
        </ul>
      )}

      <Title order={3} size="h4">Join the shots under the song</Title>
      <Text>The shots are cut from one to the next on the song's strong beats, and the song is laid under them as it is.</Text>
      {!song && <Text size="sm" c="dimmed">Bring the song in the Song part first.</Text>}
      <JoinList fileList={fileList} chosenList={joinList} onChange={setJoinList} />
      <div className="music-row">
        <NativeSelect label="The strong beats to cut on" name="join-beats" value={pickedBeats}
                      data={[{value: "", label: "Read them from the song again"}, ...[...beatsList].reverse().map((entry) => ({value: entry.name, label: sayFile(entry)}))]}
                      onChange={(event) => setPickedBeats(event.currentTarget.value)} />
        <NumberInput label="The second of the song the clip starts at" name="join-song-start" value={songStart} min={0} onChange={setSongStart} />
        <NumberInput label="The longest the clip may last, in seconds (empty: as long as the shots and the song allow)" name="join-longest" value={longest}
                     min={1} onChange={setLongest} />
      </div>
      <Button disabled={!song || joinList.length === 0 || isStarting} onClick={joinShots}>Join the shots on the strong beats</Button>
      {problem && <Text c="red" role="alert">{problem}</Text>}
      {joinedList.length > 0 && (
        <ul className="music-file-list" aria-label="The joined clips">
          {[...joinedList].reverse().map((entry) => <li key={entry.name}><Text size="sm">{sayFile(entry)}</Text><ClipPlayer folder={folder} name={entry.name} /></li>)}
        </ul>
      )}
    </section>
  );
}
