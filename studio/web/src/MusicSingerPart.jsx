// The singer's part of a music video: her picture and its grey mask, her clips (singing the song's voice and listening with her mouth
// closed) made by Vidu S3 Avatar after the licence is shown, and the clip with her mouth closed wherever the voice is silent.
import {useState} from "react";
import {Button, NumberInput, Text, Title} from "@mantine/core";
import {useJobStarter} from "./job_starter.js";
import {BringFile, MusicChoice} from "./MusicChoice.jsx";
import {ClipPlayer, PictureThumb} from "./MusicMedia.jsx";
import {ModelLicence} from "./ModelLicence.jsx";
import {chooseName, KIND_CLOSED, KIND_LISTENING, KIND_MASK, KIND_PICTURE, KIND_SINGING, KIND_VOICE, listFiles, sayFile} from "./music_video_model.js";

const PICTURE_ACCEPT = "image/png,image/jpeg,.png,.jpg,.jpeg";
const CLIP_ACCEPT = "video/mp4,.mp4";
const SINGER_MODEL = "vidu-s3-avatar";

function ClipList({folder, fileList, kind, title, emptyWords}) {
  const clipList = listFiles(fileList, kind);
  return (
    <div>
      <Title order={3} size="h5">{title}</Title>
      {clipList.length === 0
        ? <Text size="sm" c="dimmed">{emptyWords}</Text>
        : <ul className="music-file-list" aria-label={title}>
          {[...clipList].reverse().map((entry) => <li key={entry.name}><Text size="sm">{sayFile(entry)}</Text><ClipPlayer folder={folder} name={entry.name} /></li>)}
        </ul>}
    </div>
  );
}

export function MusicSingerPart({folder, fileList, contract, cardList, onBring, startJob}) {
  const [pickedPicture, setPickedPicture] = useState("");
  const [pickedVoice, setPickedVoice] = useState("");
  const [pickedSinging, setPickedSinging] = useState("");
  const [pickedListening, setPickedListening] = useState("");
  const [grow, setGrow] = useState(contract.maskGrow);
  const [soften, setSoften] = useState(contract.maskSoften);
  const {start, problem, isStarting} = useJobStarter(startJob);
  const picture = chooseName(fileList, [KIND_PICTURE], pickedPicture);
  const voice = chooseName(fileList, [KIND_VOICE], pickedVoice);
  const singing = chooseName(fileList, [KIND_SINGING], pickedSinging);
  const listening = chooseName(fileList, [KIND_LISTENING], pickedListening);
  const singerCard = cardList ? cardList.find((card) => card.id === SINGER_MODEL) : null;
  const maskList = listFiles(fileList, KIND_MASK);
  return (
    <section className="music-part" aria-label="The singer">
      <Title order={2} size="h3">The singer</Title>

      <Title order={3} size="h4">Her picture and its grey mask</Title>
      <BringFile kind={KIND_PICTURE} label="Bring a picture of the singer from your computer" accept={PICTURE_ACCEPT}
                 onBring={async (kind, file) => setPickedPicture((await onBring(kind, file)).name)} />
      <MusicChoice id="singer-picture" label="The picture of the singer you work on" fileList={fileList} kindList={[KIND_PICTURE]} value={picture}
                   onChange={setPickedPicture} emptyWords="No picture of the singer is here yet. Bring one from your computer." />
      {picture && <PictureThumb folder={folder} name={picture} />}
      <Text>Some effects need her cut out of her picture, as a grey mask a little wider than she is.</Text>
      <div className="music-row">
        <NumberInput label="How many pixels the mask reaches past her" name="mask-grow" value={grow} min={0} max={200} allowDecimal={false}
                     clampBehavior="strict" onChange={setGrow} />
        <NumberInput label="How many pixels its edge fades over" name="mask-soften" value={soften} min={0} max={100} allowDecimal={false}
                     clampBehavior="strict" onChange={setSoften} />
        <Button disabled={!picture || isStarting} onClick={() => start({action: "mask", picture, grow, soften})}>Make the grey mask of this picture</Button>
      </div>
      {maskList.length > 0 && (
        <ul className="music-file-list music-masks" aria-label="The grey masks">
          {[...maskList].reverse().map((entry) => <li key={entry.name}><Text size="sm">{sayFile(entry)}</Text><PictureThumb folder={folder} name={entry.name} /></li>)}
        </ul>
      )}

      <Title order={3} size="h4">Her singing clip and her listening clip</Title>
      <Text>Her face sings the song's voice, and listens with her mouth closed. Both are made on the model server by Vidu S3 Avatar.</Text>
      {singerCard
        ? <div className="music-licence-first" role="group" aria-label="The licence to read before you make her clips">
          <Text fw={600}>Read this licence before you make her clips.</Text>
          <ModelLicence card={singerCard} />
        </div>
        : <Text c="dimmed">Reading the licence of the model that makes her clips…</Text>}
      <MusicChoice id="singer-voice" label="The voice she sings" fileList={fileList} kindList={[KIND_VOICE]} value={voice} onChange={setPickedVoice}
                   emptyWords="No voice is here yet. Split the voice from the song's music in the Song part, or bring one." />
      <div className="music-row">
        <Button disabled={!singerCard || !picture || !voice || isStarting} onClick={() => start({action: "sing", face: picture, voice})}>
          Make her sing this voice
        </Button>
        <Button variant="default" disabled={!singerCard || !picture || isStarting} onClick={() => start({action: "sing", face: picture, listening: true})}>
          Make her listen with her mouth closed
        </Button>
      </div>
      <div className="music-row">
        <BringFile kind={KIND_SINGING} label="Bring a singing clip you made before" accept={CLIP_ACCEPT} onBring={onBring} />
        <BringFile kind={KIND_LISTENING} label="Bring a listening clip you made before" accept={CLIP_ACCEPT} onBring={onBring} />
      </div>

      <Title order={3} size="h4">Her mouth closed where the voice is silent</Title>
      <Text>The singing clip is laid over the listening clip wherever the voice is silent, so her mouth moves only while the voice sings.</Text>
      <div className="music-row">
        <MusicChoice id="mouth-singing" label="Her singing clip" fileList={fileList} kindList={[KIND_SINGING]} value={singing} onChange={setPickedSinging}
                     emptyWords="No singing clip is here yet." />
        <MusicChoice id="mouth-listening" label="Her listening clip" fileList={fileList} kindList={[KIND_LISTENING]} value={listening}
                     onChange={setPickedListening} emptyWords="No listening clip is here yet." />
      </div>
      <Button disabled={!singing || !listening || !voice || isStarting}
              onClick={() => start({action: "mouth", singing, listeningClip: listening, voice})}>
        Close her mouth wherever the voice is silent
      </Button>
      {problem && <Text c="red" role="alert">{problem}</Text>}

      <ClipList folder={folder} fileList={fileList} kind={KIND_SINGING} title="Her singing clips" emptyWords="No singing clip is here yet." />
      <ClipList folder={folder} fileList={fileList} kind={KIND_LISTENING} title="Her listening clips" emptyWords="No listening clip is here yet." />
      <ClipList folder={folder} fileList={fileList} kind={KIND_CLOSED} title="Her clips with the mouth closed in the silences"
                emptyWords="No clip with her mouth closed is here yet." />
    </section>
  );
}
