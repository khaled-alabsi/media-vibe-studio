// The editor of a music video's scenes: the song drawn with its scenes and effects, each scene's kind, start and singer clip, each effect's
// second and kind, and each singer clip's glass colour and shape. A start is put on the nearest strong beat and an effect on the nearest beat. The
// studio checks every change with the renderer's own check and says what is wrong in words; a spec the renderer would refuse cannot be saved.
import {useEffect, useState} from "react";
import {Button, NativeSelect, NumberInput, Text, TextInput, Title} from "@mantine/core";
import * as api from "./api_client.js";
import {RemoveButton} from "./RemoveButton.jsx";
import {SongChart} from "./SongChart.jsx";
import {
  addDrop, addScene, calculateSceneEnds, changeDrop, changeFace, changeScene, findNearestBeat, findNextFreeStart, listRepeatedKinds,
  removeDrop, removeScene, sayClock,
} from "./music_video_model.js";

const CHECK_WAIT_MS = 400;         // a pause this long after a change asks the studio to check the scenes
const OWN_BOTTLE = "";             // the choice that leaves the scene's glass to the singer clip's own shape

// A box for a second that puts what is typed on the nearest beat of `beatList` when the person leaves the box or presses Enter.
function BeatSecondsInput({label, name, value, beatList, isDisabled = false, onCommit}) {
  const [text, setText] = useState(value);
  useEffect(() => setText(value), [value]);
  const commit = () => {
    const typed = Number(text);
    if (text === "" || !Number.isFinite(typed)) {
      setText(value);
      return;
    }
    onCommit(findNearestBeat(typed, beatList));
  };
  return (
    <NumberInput label={label} name={name} value={text} min={0} step={0.5} decimalScale={2} hideControls disabled={isDisabled} onChange={setText}
                 onBlur={commit} onKeyDown={(event) => event.key === "Enter" && commit()} />
  );
}

function SceneRow({index, scene, spec, beats, contract, onChange, onRemove}) {
  const kindList = Object.keys(contract.sceneKindDict);
  const isFirst = index === 0;
  return (
    <li className="music-scene" aria-label={`Scene ${index + 1}`}>
      <Text fw={600}>Scene {index + 1}, from {sayClock(scene.start)} to {sayClock(scene.end)}</Text>
      <div className="music-row">
        <BeatSecondsInput label="The second this scene starts at, on a strong beat" name={`scene-start-${index}`} value={scene.start}
                          beatList={beats.strong_beats} isDisabled={isFirst} onCommit={(start) => onChange(changeScene(spec, index, {start}))} />
        <NativeSelect label="The idea of this scene" name={`scene-kind-${index}`} value={scene.kind} data={kindList}
                      onChange={(event) => onChange(changeScene(spec, index, {kind: event.currentTarget.value}))} />
        <NativeSelect label="Which singer clip sings in this scene" name={`scene-face-${index}`} value={String(scene.face ?? 0)}
                      data={spec.faces.map((face, number) => ({value: String(number), label: `Singer clip ${number + 1}: ${face.video.split("/").pop()}`}))}
                      onChange={(event) => onChange(changeScene(spec, index, {face: Number(event.currentTarget.value)}))} />
        <NativeSelect label="The shape of the glass in this scene" name={`scene-bottle-${index}`} value={scene.bottle ?? OWN_BOTTLE}
                      data={[{value: OWN_BOTTLE, label: "The singer clip's own shape"}, ...contract.bottleList]}
                      onChange={(event) => onChange(changeScene(spec, index, {bottle: event.currentTarget.value}))} />
        <RemoveButton label={`Remove scene ${index + 1}`} onClick={onRemove} />
      </div>
      <Text size="sm" c="dimmed">{contract.sceneKindDict[scene.kind]}</Text>
    </li>
  );
}

function DropRow({index, drop, spec, beats, contract, onChange}) {
  return (
    <li className="music-scene" aria-label={`Effect ${index + 1}`}>
      <Text fw={600}>Effect {index + 1}, at {sayClock(drop.at)}</Text>
      <div className="music-row">
        <BeatSecondsInput label="The second of the loud jump, on a beat" name={`drop-at-${index}`} value={drop.at} beatList={beats.beats}
                          onCommit={(at) => onChange(changeDrop(spec, index, {at}))} />
        <NativeSelect label="The effect" name={`drop-effect-${index}`} value={drop.effect} data={Object.keys(contract.dropEffectDict)}
                      onChange={(event) => onChange(changeDrop(spec, index, {effect: event.currentTarget.value}))} />
        {drop.effect === "fire" && (
          <NumberInput label="How long the fire burns, in seconds" name={`drop-seconds-${index}`} value={drop.seconds ?? ""} min={1} step={1}
                       onChange={(seconds) => onChange(changeDrop(spec, index, {seconds: seconds === "" ? 0 : seconds}))} />
        )}
        <RemoveButton label={`Remove effect ${index + 1}`} onClick={() => onChange(removeDrop(spec, index))} />
      </div>
      <Text size="sm" c="dimmed">{contract.dropEffectDict[drop.effect]}</Text>
    </li>
  );
}

// `specName` is the spec of the music video to edit; the editor reads it, keeps the person's changes until they are saved, and checks each change.
export function MusicSceneEditor({folder, specName, contract}) {
  const [saved, setSaved] = useState(null);       // what the studio holds: {spec, beats, problemList, repeatedKindList}
  const [draft, setDraft] = useState(null);       // the spec as the person has changed it
  const [check, setCheck] = useState({problemList: [], repeatedKindList: []});
  const [problem, setProblem] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [newKind, setNewKind] = useState("");
  const [newEffect, setNewEffect] = useState(Object.keys(contract.dropEffectDict)[0]);

  useEffect(() => {
    let isCurrent = true;
    setSaved(null);
    setDraft(null);
    setProblem("");
    api.readMusicSpec(folder, specName).then((read) => {
      if (isCurrent) {
        setSaved(read);
        setDraft(read.spec);
        setCheck({problemList: read.problemList, repeatedKindList: read.repeatedKindList});
      }
    }).catch((error) => isCurrent && setProblem(error.message));
    return () => { isCurrent = false; };
  }, [folder, specName]);

  const hasChanged = Boolean(saved && draft && JSON.stringify(draft) !== JSON.stringify(saved.spec));
  useEffect(() => {
    if (!hasChanged) {
      return undefined;
    }
    let isCurrent = true;
    const timer = setTimeout(() => {
      api.checkMusicSpec(folder, draft).then((answer) => isCurrent && setCheck(answer)).catch((error) => isCurrent && setProblem(error.message));
    }, CHECK_WAIT_MS);
    return () => { isCurrent = false; clearTimeout(timer); };
  }, [folder, draft, hasChanged]);

  if (problem && !saved) {
    return <Text c="red" role="alert">{problem}</Text>;
  }
  if (!saved || !draft) {
    return <Text c="dimmed">Reading the scenes…</Text>;
  }
  const beats = saved.beats;
  if (!beats) {
    return <Text c="red" role="alert">The scenes' file names a beats file that is not there, so the scenes cannot be laid on the song. Plan the scenes again.</Text>;
  }
  const sceneList = calculateSceneEnds(draft);
  const usedKindList = draft.scenes.map((scene) => scene.kind);
  const freeKindList = Object.keys(contract.sceneKindDict).filter((kind) => !usedKindList.includes(kind));
  const addKind = newKind && freeKindList.includes(newKind) ? newKind : (freeKindList[0] || "");
  const nextStart = findNextFreeStart(draft, beats.strong_beats);
  const repeatedKindList = hasChanged ? check.repeatedKindList : listRepeatedKinds(draft);
  const save = async () => {
    setIsSaving(true);
    setProblem("");
    try {
      const answer = await api.saveMusicSpec(folder, specName, draft);
      setSaved(answer);
      setDraft(answer.spec);
      setCheck({problemList: answer.problemList, repeatedKindList: answer.repeatedKindList});
    } catch (error) {
      setProblem(error.message);
    }
    setIsSaving(false);
  };
  return (
    <div className="music-editor">
      <Text data-testid="scenes-sentence">The clip lasts {sayClock(draft.duration)} and has {draft.scenes.length} scenes and {(draft.drops || []).length} effects.</Text>
      <SongChart beats={beats} spec={draft}
                 label={`The song with its ${draft.scenes.length} scenes and ${(draft.drops || []).length} effects laid along it`} />

      <Title order={3} size="h4">The scenes</Title>
      <ol className="music-scene-list" aria-label="The scenes">
        {sceneList.map((scene, index) => (
          <SceneRow key={`${index}-${scene.start}`} index={index} scene={scene} spec={draft} beats={beats} contract={contract} onChange={setDraft}
                    onRemove={() => setDraft(removeScene(draft, index))} />
        ))}
      </ol>
      <div className="music-row">
        <NativeSelect label="The idea of a new scene" name="new-scene-kind" value={addKind} data={freeKindList} onChange={(event) => setNewKind(event.currentTarget.value)} />
        <Button variant="default" disabled={!addKind || nextStart === null} onClick={() => setDraft(addScene(draft, addKind, nextStart))}>
          Add a scene at the next strong beat
        </Button>
      </div>
      {freeKindList.length === 0 && <Text size="sm" c="dimmed">Every scene idea is used once. The style never uses one twice in a clip.</Text>}

      <Title order={3} size="h4">The effects on the loud jumps</Title>
      {(draft.drops || []).length === 0 && <Text size="sm" c="dimmed">No effect lies on a loud jump of the song.</Text>}
      <ol className="music-scene-list" aria-label="The effects">
        {(draft.drops || []).map((drop, index) => (
          <DropRow key={`${index}-${drop.at}`} index={index} drop={drop} spec={draft} beats={beats} contract={contract} onChange={setDraft} />
        ))}
      </ol>
      <div className="music-row">
        <NativeSelect label="The kind of a new effect" name="new-effect" value={newEffect} data={Object.keys(contract.dropEffectDict)}
                      onChange={(event) => setNewEffect(event.currentTarget.value)} />
        <Button variant="default" onClick={() => setDraft(addDrop(draft, newEffect, findNearestBeat(draft.duration / 2, beats.beats)))}>
          Add an effect in the middle of the song
        </Button>
      </div>

      <Title order={3} size="h4">The singer clips</Title>
      <ul className="music-file-list" aria-label="The singer clips">
        {draft.faces.map((face, index) => (
          <li key={face.video} className="music-row">
            <Text size="sm">Singer clip {index + 1}: {face.video.split("/").pop()}</Text>
            <TextInput type="color" label={`The colour of the glass and the light round singer clip ${index + 1}`} name={`face-tint-${index}`}
                       value={face.tint} onChange={(event) => setDraft(changeFace(draft, index, {tint: event.currentTarget.value}))} />
            <NativeSelect label={`The shape of the glass round singer clip ${index + 1}`} name={`face-bottle-${index}`} value={face.bottle ?? "flask"}
                          data={contract.bottleList} onChange={(event) => setDraft(changeFace(draft, index, {bottle: event.currentTarget.value}))} />
          </li>
        ))}
      </ul>

      {(hasChanged ? check.problemList : saved.problemList).map((text) => <Text key={text} c="red" role="alert">{text}</Text>)}
      {repeatedKindList.length > 0 && (
        <Text role="status">The style never uses one scene idea twice in a clip, and {repeatedKindList.join(", ")} comes twice.</Text>
      )}
      <div className="music-row">
        <Button disabled={!hasChanged || check.problemList.length > 0 || isSaving} onClick={save}>Save the scenes</Button>
        <Button variant="default" disabled={!hasChanged || isSaving} onClick={() => { setDraft(saved.spec); setCheck({problemList: saved.problemList, repeatedKindList: saved.repeatedKindList}); }}>
          Put the saved scenes back
        </Button>
      </div>
      {problem && <Text c="red" role="alert">{problem}</Text>}
    </div>
  );
}
