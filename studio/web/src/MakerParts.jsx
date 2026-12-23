// What the details panel makes with a model: the words of a scene (a language model), the voice of an animation (Kokoro, the
// fast local voice), a picture, and a presenter's face (a picture model). A host that does not answer is said in
// plain words beside the button that asked, never in a dialog.
import {useRef, useState} from "react";
import {Button, FileButton, NativeSelect, Text, Textarea, TextInput} from "@mantine/core";
import {isRecordingFile} from "./own_files.js";
import * as api from "./api_client.js";
import {applyDraftWords, sayFileName} from "./project_model.js";
import {addPictureMark, listPictureMarks, MAX_PICTURE_MARKS, removePictureMark, sayPointsOnStage} from "./picture_tools.js";
import {joinKeptFiles} from "./picture_choice.js";
import {RemoveButton} from "./RemoveButton.jsx";

export const MADE_FACE_PREFIX = "made:";   // an avatar's `face` that names a face made in the studio: made:<file>

// Give me the address of a face's picture: a face made in the studio is a file of the project, any other is one of d2v's.
export function findFaceUrl(project, face) {
  return face.startsWith(MADE_FACE_PREFIX)
    ? `api/projects/${project.folder}/media/${face.slice(MADE_FACE_PREFIX.length)}`
    : `media-vibe-studio/assets/presenters/${face}.png`;
}

// Give me a face's name in words: one of d2v's by what the person looks like (`titles`: "Young woman, long dark hair", from the catalogue; its file
// name when no words are given), one made in the studio by what it was drawn from.
export function sayFace(project, face, titles = {}) {
  if (!face.startsWith(MADE_FACE_PREFIX)) {
    return titles[face] ?? sayFileName(face);
  }
  const made = (project.madeFaces || []).find((one) => `${MADE_FACE_PREFIX}${one.file}` === face);
  return made ? `Made: ${made.prompt.slice(0, 40)}` : "A made face";
}

// Give me the project's made faces as options of a face list.
export function listMadeFaceOptions(project) {
  return (project.madeFaces || []).map((face) => ({value: `${MADE_FACE_PREFIX}${face.file}`, label: sayFace(project, `${MADE_FACE_PREFIX}${face.file}`)}));
}

// Give me what a run of a maker needs: whether it works, and its problem in words. `run(make)` gives the made result,
// or null after saying why it failed.
export function useMaker() {
  const [isWorking, setIsWorking] = useState(false);
  const [problem, setProblem] = useState("");
  const run = async (make) => {
    setIsWorking(true);
    setProblem("");
    try {
      return await make();
    } catch (error) {
      setProblem(error.message);
      return null;
    } finally {
      setIsWorking(false);
    }
  };
  return {isWorking, problem, run};
}

// Give me a file's bytes as base64, without the "data:...;base64," start a data address carries.
export function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",", 2)[1] || "");
    reader.onerror = () => reject(new Error(`The page could not read "${file.name}". Choose the file again.`));
    reader.readAsDataURL(file);
  });
}

// Keep a person's own picture or recording in the project's folder and give me {file, prompt}: its name there, and the name it had.
export async function keepOwnFile(folder, file) {
  const keep = isRecordingFile(file.name) ? api.keepOwnRecording : api.keepOwnPicture;
  return keep(folder, file.name, await readFileAsBase64(file));
}

// Give me the project's pictures as a picture box needs them (`MadePictureContext`): an own file added from a box joins the project and the scene, as one
// added on the Picture tab does.
export function buildPictureSource(project, sceneId, onProjectChange) {
  return {folder: project.folder, pictureList: project.pictures || [], keepOwn: async (file) => {
    const kept = await keepOwnFile(project.folder, file);
    onProjectChange((newest) => joinKeptFiles(newest, sceneId, [kept]));
    return kept.file;
  }};
}

export function Problem({text}) {
  return text ? <Text size="sm" c="red" role="alert">{text}</Text> : null;
}

// "Write with the model": drafts one sentence for each animation from the scene's title, tool and content; the owner keeps
// the draft or throws it away.
export function WordsMaker({project, scene, onChange}) {
  const {isWorking, problem, run} = useMaker();
  const [draft, setDraft] = useState([]);
  const write = async () => {
    const made = await run(() => api.makeWords(project.folder, scene, project.language));
    if (made) {
      setDraft(made.sentences);
    }
  };
  const useDraft = () => {
    onChange(applyDraftWords(scene, draft));
    setDraft([]);
  };
  return (
    <div className="maker">
      <Text size="sm" c="dimmed">The model reads this scene's title, tool and content and writes one sentence for each animation.</Text>
      <Button variant="default" loading={isWorking} onClick={write}>Write with the model</Button>
      <Problem text={problem} />
      {draft.length > 0 && (
        <div className="maker-draft" role="group" aria-label="Words the model wrote">
          <ol>{draft.map((words, index) => <li key={index}>{words}</li>)}</ol>
          <div className="chips">
            <Button size="compact-md" onClick={useDraft}>Use these words</Button>
            <Button size="compact-md" variant="default" onClick={() => setDraft([])}>Discard</Button>
          </div>
        </div>
      )}
    </div>
  );
}

// "Make the voice" for one animation: Kokoro speaks its words in the face's own voice, and the page plays them.
export function VoiceMaker({project, scene, animation, animationIndex}) {
  const {isWorking, problem, run} = useMaker();
  const [voice, setVoice] = useState(null);
  const audio = useRef(null);
  const face = (scene.avatar && scene.avatar.face) || project.face;
  const speak = async () => {
    const made = await run(() => api.makeVoice(project.folder, animation.words, face, project.language));
    if (made) {
      setVoice(made);
      setTimeout(() => audio.current && audio.current.play().catch(() => {}), 0);   // a browser may refuse to start sound by itself: the player is there
    }
  };
  return (
    <div className="maker">
      <Button size="compact-md" variant="default" loading={isWorking} disabled={!animation.words.trim()}
              aria-label={`Make the voice of animation ${animationIndex + 1}`} onClick={speak}>Make the voice</Button>
      <Problem text={problem} />
      {voice && (
        <div className="voice-player">
          <audio ref={audio} controls src={voice.url} aria-label={`Voice of animation ${animationIndex + 1}`} />
          <Text size="xs" c="dimmed">{voice.voice}, {voice.seconds} s</Text>
        </div>
      )}
    </div>
  );
}

// The three things a kept picture can be asked: "Cut out" keeps its subject on a clear background as a new picture; "Point at" asks
// the pointing model where the words are, shows numbered dots on the stage, and lets each place be kept as a mark of the scene's
// picture; "Turn into a drawing" makes a drawing scene from it, which is drawn when the video is built.
// `drawingTool` is the tool list's entry of the drawing that moves; its `notice` says that no drawing server is set up here.
function PictureTools({project, scene, picture, drawingTool, onChange, onProjectChange, onShowOnStage, onAddDrawing}) {
  const {isWorking, problem, run} = useMaker();
  const [waitText, setWaitText] = useState("");
  const [words, setWords] = useState("");
  const [found, setFound] = useState(null);   // {words, pointList: [{number, x, y, find, shape, label}]}
  const pictureUrl = `api/projects/${project.folder}/media/${picture.file}`;
  const isMarked = (number) => listPictureMarks(scene).some((mark) => mark.id === found.markIdByNumber?.[number]);
  const cutOut = async () => {
    setWaitText("Cutting out the picture.");
    const made = await run(() => api.cutOutPicture(project.folder, picture.file, picture.prompt));
    if (made) {
      onProjectChange((newest) => joinKeptFiles(newest, scene.id, [made]));
      onShowOnStage({sceneId: scene.id, url: made.url, title: made.prompt, pointList: [], line: "The cut-out is kept with your pictures."});
    }
  };
  const pointAt = async () => {
    setWaitText("Looking for the places.");
    const answer = await run(() => api.findPicturePoints(project.folder, picture.file, words));
    if (answer) {
      setFound({words: answer.words, markIdByNumber: {},
                pointList: answer.points.map((point) => ({...point, find: answer.words, shape: "circle", label: ""}))});
      onShowOnStage({sceneId: scene.id, url: pictureUrl, title: picture.prompt, pointList: answer.points,
                     line: sayPointsOnStage(answer.words, answer.points.length)});
    }
  };
  const changePoint = (number, part) => setFound({...found, pointList: found.pointList.map((point) => (point.number === number ? {...point, ...part} : point))});
  const keepPoint = (point) => {
    const next = addPictureMark(scene, picture.file, point);
    const added = listPictureMarks(next).find((mark) => !listPictureMarks(scene).some((old) => old.id === mark.id));
    onChange(next);
    if (added) {
      setFound({...found, markIdByNumber: {...found.markIdByNumber, [point.number]: added.id}});
    }
  };
  const isRoomForMark = listPictureMarks(scene).length < MAX_PICTURE_MARKS || scene.picture?.file !== picture.file;
  return (
    <div className="picture-tools" role="group" aria-label={`Tools for ${picture.prompt}`}>
      <div className="chips">
        <Button size="compact-sm" variant="default" disabled={isWorking} onClick={cutOut}>Cut out</Button>
        {drawingTool && !drawingTool.notice && <Button size="compact-sm" variant="default" disabled={isWorking} onClick={() => onAddDrawing(picture.file)}>Turn into a drawing</Button>}
      </div>
      {drawingTool && <Text size="xs" c="dimmed">{drawingTool.notice ? "It cannot be turned into a drawing whose parts move: no drawing server is set up on this computer."
        : "A drawing is made when the video is built. The first time it takes about 2 minutes."}</Text>}
      <TextInput size="xs" aria-label={`What to point at in ${picture.prompt}`} name="point-words" value={words} placeholder="each engine"
                 onChange={(event) => setWords(event.currentTarget.value)} />
      <Button size="compact-sm" variant="default" disabled={isWorking || !words.trim()} onClick={pointAt}>Point at</Button>
      {isWorking && <Text size="sm" role="status">{waitText}</Text>}
      <Problem text={problem} />
      {found && (
        <ol className="point-list" aria-label={`Places found for ${found.words}`}>
          {found.pointList.map((point) => (
            <li key={point.number}>
              <span className="point-number">{point.number}</span>
              <TextInput size="xs" aria-label={`Words for place ${point.number}`} value={point.find} onChange={(event) => changePoint(point.number, {find: event.currentTarget.value})} />
              <NativeSelect size="xs" aria-label={`Shape of place ${point.number}`} value={point.shape} data={[{value: "circle", label: "Circle"}, {value: "arrow", label: "Arrow"}]}
                            onChange={(event) => changePoint(point.number, {shape: event.currentTarget.value})} />
              <TextInput size="xs" aria-label={`Label of place ${point.number}`} value={point.label} maxLength={24} placeholder="Label, if any"
                         onChange={(event) => changePoint(point.number, {label: event.currentTarget.value})} />
              <Button size="compact-sm" variant={isMarked(point.number) ? "filled" : "default"} disabled={isMarked(point.number) || !point.find.trim() || !isRoomForMark}
                      aria-label={`Keep place ${point.number} as a mark`} onClick={() => keepPoint(point)}>
                {isMarked(point.number) ? "Kept" : "Keep as a mark"}
              </Button>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

// "Make a picture": what it shows is typed, the picture model draws it; keep it, draw again, or change the words.
export function PictureMaker({project, scene, drawingTool, onChange, onProjectChange, onShowOnStage = () => {}, onAddDrawing = () => {}}) {
  const {isWorking, problem, run} = useMaker();
  const [prompt, setPrompt] = useState("");
  const [draft, setDraft] = useState(null);
  const [photoQuery, setPhotoQuery] = useState("");
  const [photoList, setPhotoList] = useState([]);
  const pictureList = project.pictures || [];
  const sceneFiles = scene.pictures || [];
  const draw = async () => {
    const made = await run(() => api.makePicture(project.folder, prompt));
    if (made) {
      setDraft(made);
    }
  };
  const keep = () => {
    onProjectChange((newest) => joinKeptFiles(newest, scene.id, [draft]));
    setDraft(null);
  };
  const toggleInScene = (file) => onChange({...scene, pictures: sceneFiles.includes(file)
    ? sceneFiles.filter((name) => name !== file) : [...sceneFiles, file]});
  // the owner's own pictures and screen recordings (a photo, an .mp4 of a walk through an app): each file is kept as it is
  // and joins this scene, all in one change; a file that cannot be kept stops the rest and says why
  const upload = async (fileList) => {
    if (!fileList.length) {
      return;
    }
    const keptList = await run(async () => {
      const made = [];
      for (const file of fileList) {
        made.push(await keepOwnFile(project.folder, file));
      }
      return made;
    });
    if (keptList) {
      onProjectChange((newest) => joinKeptFiles(newest, scene.id, keptList));
    }
  };
  // a free photo found on Wikimedia Commons: kept in the project with its credit, and joined to this scene
  const findPhotos = async () => {
    const found = await run(() => api.findPhotos(project.folder, photoQuery));
    if (found) {
      setPhotoList(found.photos);
    }
  };
  const keepPhoto = async (photo) => {
    const kept = await run(() => api.keepPhoto(project.folder, photo));
    if (kept) {
      onProjectChange((newest) => joinKeptFiles(newest, scene.id, [kept]));
      setPhotoList(photoList.filter((other) => other.url !== photo.url));
    }
  };
  return (
    <>
      <div className="maker">
        <FileButton multiple accept="image/png,image/jpeg,video/mp4" onChange={upload}>
          {(props) => <Button {...props} variant="default" loading={isWorking}>Add your own pictures and recordings</Button>}
        </FileButton>
        <TextInput label="Find a free photo on the internet" id="photo-search" name="photo-search" value={photoQuery}
                   placeholder="Patrick Stewart 1990" onChange={(event) => setPhotoQuery(event.currentTarget.value)}
                   onKeyDown={(event) => (event.key === "Enter" && photoQuery.trim() ? findPhotos() : null)} />
        <Button variant="default" loading={isWorking} disabled={!photoQuery.trim()} onClick={findPhotos}>Find photos</Button>
        {photoList.length > 0 && (
          <ul className="made-list" aria-label="Photos found on Wikimedia Commons">
            {photoList.map((photo) => (
              <li key={photo.url}>
                <img className="made-thumb" src={photo.preview} alt={photo.title} loading="lazy" />
                <div>
                  <Text size="sm">{photo.title}</Text>
                  <Text size="xs" c="dimmed">{photo.author} · {photo.licence} · {photo.width} x {photo.height}</Text>
                  <Button size="compact-sm" loading={isWorking} onClick={() => keepPhoto(photo)}>Keep in this scene</Button>
                </div>
              </li>
            ))}
          </ul>
        )}
        <Textarea label="What the picture shows" aria-label="Picture prompt" name="picture-prompt" rows={3} value={prompt}
                  placeholder="A red heart on a wooden table, soft daylight"
                  onChange={(event) => setPrompt(event.currentTarget.value)} />
        <Button variant="default" loading={isWorking} disabled={!prompt.trim()} onClick={draw}>Make a picture</Button>
        <Problem text={problem} />
        {draft && (
          <div className="maker-draft">
            <img className="made-picture" src={draft.url} alt={`Made picture: ${draft.prompt}`} />
            <div className="chips">
              <Button size="compact-md" onClick={keep}>Keep in this scene</Button>
              <Button size="compact-md" variant="default" loading={isWorking} onClick={draw}>Draw again</Button>
              <Button size="compact-md" variant="subtle" onClick={() => setDraft(null)}>Discard</Button>
            </div>
          </div>
        )}
      </div>
      {pictureList.length > 0 && (
        <>
          <Text size="sm" c="dimmed" mt="sm">To show one of these in the tool, open the Tool tab and press "Choose from this project" at its picture or recording.</Text>
          <ul className="made-list" aria-label="Pictures and recordings of this project">
            {pictureList.map((picture) => (
              <li key={picture.file}>
                {isRecordingFile(picture.file)
                  ? <video className="made-thumb" src={`api/projects/${project.folder}/media/${picture.file}`} muted preload="metadata" aria-label={picture.prompt} />
                  : <img className="made-thumb" src={`api/projects/${project.folder}/media/${picture.file}`} alt={picture.prompt} />}
                <div>
                  <Text size="sm">{picture.prompt}</Text>
                  <Text size="xs" c="dimmed">{picture.file}</Text>
                  {(
                    <TextInput size="xs" label="Credit: who made it, its licence and where it is from"
                               id={`picture-credit-${picture.file}`} name={`picture-credit-${picture.file}`}
                               placeholder="Craig Michaud | CC BY 3.0 | https://commons.wikimedia.org/wiki/File:Norrishuckabee.JPG"
                               value={picture.credit || ""}
                               onChange={(event) => onProjectChange({...project, pictures: pictureList.map((old) => (old.file === picture.file
                                 ? {...old, credit: event.currentTarget.value} : old))})} />
                  )}
                  <Button size="compact-sm" variant={sceneFiles.includes(picture.file) ? "filled" : "default"}
                          aria-pressed={sceneFiles.includes(picture.file)} onClick={() => toggleInScene(picture.file)}>
                    In this scene
                  </Button>
                  {!isRecordingFile(picture.file) && (
                    <PictureTools project={project} scene={scene} picture={picture} drawingTool={drawingTool} onChange={onChange}
                                  onProjectChange={onProjectChange} onShowOnStage={onShowOnStage} onAddDrawing={onAddDrawing} />
                  )}
                </div>
              </li>
            ))}
          </ul>
          {listPictureMarks(scene).length > 0 && (
            <ul className="mark-list" aria-label="Marks kept for this scene's picture">
              {listPictureMarks(scene).map((mark) => (
                <li key={mark.id}>
                  <Text size="sm">{mark.find} ({mark.shape === "arrow" ? "arrow" : "circle"}{mark.label ? `, ${mark.label}` : ""})</Text>
                  <RemoveButton label={`Remove the mark ${mark.find}`} onClick={() => onChange(removePictureMark(scene, mark.id))} />
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </>
  );
}

// "Make a face": the picture model draws a head and shoulders for the avatar; it joins the faces to choose from.
export function FaceMaker({project, scene, onChange, onProjectChange}) {
  const {isWorking, problem, run} = useMaker();
  const [description, setDescription] = useState("");
  const [draft, setDraft] = useState(null);
  const draw = async () => {
    const made = await run(() => api.makeFace(project.folder, description));
    if (made) {
      setDraft(made);
    }
  };
  const keep = (isForAllScenes) => {
    const name = `${MADE_FACE_PREFIX}${draft.file}`;
    const withFace = {...project, madeFaces: [...(project.madeFaces || []), {file: draft.file, prompt: draft.prompt}]};
    if (isForAllScenes) {
      onProjectChange({...withFace, face: name});
    } else {
      onProjectChange({...withFace, scenes: withFace.scenes.map((old) => (old.id === scene.id
        ? {...old, avatar: {...(old.avatar || {shape: "circle"}), face: name}} : old))});
    }
    setDraft(null);
  };
  return (
    <div className="maker">
      <Textarea label="Describe the person" aria-label="Face prompt" name="face-prompt" rows={3} value={description}
                placeholder="A woman of about 35 with short dark hair and a green jacket"
                onChange={(event) => setDescription(event.currentTarget.value)} />
      <Button variant="default" loading={isWorking} disabled={!description.trim()} onClick={draw}>Make a face</Button>
      <Problem text={problem} />
      {draft && (
        <div className="maker-draft">
          <img className="made-face" src={draft.url} alt={`Made face: ${draft.prompt}`} />
          <div className="chips">
            <Button size="compact-md" onClick={() => keep(false)}>Use in this scene</Button>
            <Button size="compact-md" variant="default" onClick={() => keep(true)}>Use in all scenes</Button>
            <Button size="compact-md" variant="default" loading={isWorking} onClick={draw}>Draw again</Button>
            <Button size="compact-md" variant="subtle" onClick={() => setDraft(null)}>Discard</Button>
          </div>
        </div>
      )}
    </div>
  );
}
