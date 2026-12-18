// The song's part of a music video: bring the song, hear it, find its beats and its loudest jumps (drops) and see them drawn along the
// song, and split its voice from its music.
import {useEffect, useState} from "react";
import {Button, NativeSelect, NumberInput, Text, Title} from "@mantine/core";
import * as api from "./api_client.js";
import {useJobStarter} from "./job_starter.js";
import {BringFile, MusicChoice} from "./MusicChoice.jsx";
import {SoundPlayer} from "./MusicMedia.jsx";
import {describeBeats, describeDrop, KIND_SONG, KIND_VOICE, listBeatsOfSong, listFiles, sayFile} from "./music_video_model.js";
import {SongChart} from "./SongChart.jsx";

const SOUND_ACCEPT = "audio/*,.wav,.mp3,.flac,.m4a,.ogg";

// What the beats file of the song is: read when it is chosen, said as a sentence and drawn along the song.
function SongBeats({folder, beatsName, contract, playSecond}) {
  const [beats, setBeats] = useState(null);
  const [problem, setProblem] = useState("");
  useEffect(() => {
    let isCurrent = true;
    setBeats(null);
    setProblem("");
    api.readMusicJson(folder, beatsName).then((read) => isCurrent && setBeats(read)).catch((error) => isCurrent && setProblem(error.message));
    return () => { isCurrent = false; };
  }, [folder, beatsName]);
  if (problem) {
    return <Text c="red" role="alert">{problem}</Text>;
  }
  if (!beats) {
    return <Text c="dimmed">Reading the beats…</Text>;
  }
  const dropList = beats.drops || [];
  return (
    <div className="music-beats">
      <Text data-testid="beats-sentence">{describeBeats(beats)}</Text>
      <SongChart beats={beats} playSecond={playSecond}
                 label={`The loudness of the song over time, with its strong beats and ${dropList.length} loud jumps that get an effect`} />
      {dropList.length === 0
        ? <Text size="sm">The song has no loud jump that gets an effect.</Text>
        : <ul className="music-sentences" aria-label="The loud jumps that get an effect">
          {dropList.map((drop) => <li key={`${drop.at}-${drop.effect}`}><Text size="sm">{describeDrop(drop, contract.dropEffectDict)}</Text></li>)}
        </ul>}
    </div>
  );
}

// `song` is the song the whole page works on and `onPickSong(name)` changes it; `onBring(kind, file)` keeps a file; `startJob(request)` starts a tool.
export function MusicSongPart({folder, fileList, contract, song, onPickSong, onBring, startJob}) {
  const [drops, setDrops] = useState(contract.mostDrops);
  const [pickedBeats, setPickedBeats] = useState("");
  const [playSecond, setPlaySecond] = useState(null);
  const {start, problem, isStarting} = useJobStarter(startJob);
  const beatsList = listBeatsOfSong(fileList, song);
  const beatsName = beatsList.some((entry) => entry.name === pickedBeats) ? pickedBeats : (beatsList.length ? beatsList[beatsList.length - 1].name : "");
  const voiceList = listFiles(fileList, KIND_VOICE);
  return (
    <section className="music-part" aria-label="The song">
      <Title order={2} size="h3">The song</Title>
      <Text>Bring the song first. Its beats decide where each scene starts, and its loudest jumps get an effect.</Text>
      <BringFile kind={KIND_SONG} label="Bring a song from your computer" accept={SOUND_ACCEPT} onBring={async (kind, file) => onPickSong((await onBring(kind, file)).name)} />
      <MusicChoice id="song-choice" label="The song you work on" fileList={fileList} kindList={[KIND_SONG]} value={song} onChange={onPickSong}
                   emptyWords="No song is here yet. Bring one from your computer." />
      {song && <SoundPlayer folder={folder} name={song} onTime={setPlaySecond} />}

      <Title order={3} size="h4">The beats and the loudest jumps</Title>
      <div className="music-row">
        <NumberInput label={`How many of the loudest jumps get an effect, from 0 to ${contract.mostDrops}`} name="drops" value={drops} min={0}
                     max={contract.mostDrops} allowDecimal={false} clampBehavior="strict" onChange={setDrops} />
        <Button disabled={!song || isStarting} onClick={() => start({action: "beats", song, drops})}>Find the beats and the loudest jumps of this song</Button>
      </div>
      {beatsList.length > 1 && (
        <NativeSelect label="The beats file to show" name="beats-choice" value={beatsName} data={[...beatsList].reverse().map((entry) => ({value: entry.name, label: sayFile(entry)}))}
                      onChange={(event) => setPickedBeats(event.currentTarget.value)} />
      )}
      {beatsName
        ? <SongBeats folder={folder} beatsName={beatsName} contract={contract} playSecond={playSecond} />
        : <Text size="sm" c="dimmed">The beats of this song are not found yet.</Text>}

      <Title order={3} size="h4">The song's voice</Title>
      <Text>Splitting the voice from the music lets the singer sing only the voice, and keep her mouth closed where the voice is silent.
        This runs on the model server.</Text>
      <div className="music-row">
        <Button disabled={!song || isStarting} onClick={() => start({action: "split-voice", song})}>Split the voice from the music of this song</Button>
        <BringFile kind={KIND_VOICE} label="Bring a voice you split before" accept={SOUND_ACCEPT} onBring={onBring} />
      </div>
      {voiceList.length === 0
        ? <Text size="sm" c="dimmed">No voice is here yet.</Text>
        : <ul className="music-file-list" aria-label="The voices">
          {[...voiceList].reverse().map((entry) => (
            <li key={entry.name}><Text size="sm">{sayFile(entry)}</Text><SoundPlayer folder={folder} name={entry.name} /></li>
          ))}
        </ul>}
      {problem && <Text c="red" role="alert">{problem}</Text>}
    </section>
  );
}
