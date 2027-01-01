// "Draft for me": the person gives an idea and, if they have it, a context, by typing or by holding the microphone button; the language
// model (the same host as "Write with the model") drafts the scenes of the video, or a few scenes, each with a tool, a title and the words of
// its animations, and with its own content where the tool takes it. The draft is shown to change (a title, a tool, the words, a scene taken
// out) before any scene is made, and the scenes come after the chosen scene. A kind of video (a style) can be chosen, and its type when it has
// types; both shape the plan and are not kept in the project.
import {useEffect, useRef, useState} from "react";
import {Button, Modal, NativeSelect, Text, Textarea, TextInput} from "@mantine/core";
import {useMediaQuery} from "@mantine/hooks";
import * as api from "./api_client.js";
import {isMadeForFrame} from "./frame_shape.js";
import {sayToolName} from "./project_model.js";
import {PushToTalk} from "./PushToTalk.jsx";
import {buildTypeOptions, findDefaultType, sayStyleName, sayTypeHelp} from "./video_style_choices.js";

const PHONE_QUERY = "(max-width: 820px)";
const MAX_DRAFT_SCENES = 20;   // the most scenes one draft asks for (the server's limit)

// Give me the words of a drafted scene as the lines of one box, and the lines of the box as the animations' words.
const toLines = (wordList) => wordList.join("\n");
const fromLines = (text) => text.split("\n").map((line) => line.trim()).filter((line) => line !== "");
// Give me the box's text with the spoken words added at its end.
const addWords = (old, spoken) => (old.trim() ? `${old.trimEnd()} ${spoken}` : spoken);

const COUNT_OPTIONS =[{value: "0", label: "The whole video (as many scenes as it needs)"},
  ...Array.from({length: MAX_DRAFT_SCENES}, (_, index) => ({value: String(index + 1), label: index === 0 ? "1 scene" : `${index + 1} scenes`}))];

// `project` is the project the scenes are for and `sceneIndex` the scene they come after; `catalogue` the tools; `initialTopic` is what the video
// is about when the start screen asked for it already, and `isAutoDraft` says to draft at once; `onUse(draft, sceneIndex)` gets the changed
// draft, [{tool, title, words, content?, actions?}].
export function DraftDialog({project, catalogue, initialTopic = "", isAutoDraft = false, sceneIndex = 0, onUse, onClose}) {
  const isPhone = useMediaQuery(PHONE_QUERY);
  const [idea, setIdea] = useState(initialTopic);
  const [context, setContext] = useState("");
  const [count, setCount] = useState(project.scenes.length > 1 ? "1" : "0");   // "0" is the whole video
  const [style, setStyle] = useState("");           // the kind of video the model plans in, "" for none
  const styleList = catalogue.videoStyles || [];
  const styleOptions = [{value: "", label: "Any (the model decides)"},
    ...styleList.map((entry) => ({value: entry.name, label: sayStyleName(entry.name)}))];
  const styleFits = styleList.find((entry) => entry.name === style)?.fits || "";
  const [videoType, setVideoType] = useState("");   // the chosen kind of video's type, "" for the style as it is
  const typeOptions = buildTypeOptions(styleList, style);
  const [isWorking, setIsWorking] = useState(false);
  const [problem, setProblem] = useState("");
  const [rowList, setRowList] = useState([]);       // the draft, each scene {tool, title, wordsText, content?, actions?}
  const isCurrent = useRef(true);
  // a tool made for the other frame can stand in a draft the model made, but not be chosen
  const toolOptions = catalogue.templates.map((entry) => ({value: entry.name, label: sayToolName(entry.name),
                                                           disabled: !isMadeForFrame(entry, project.resolution)}));
  const after = project.scenes[sceneIndex];

  const draft = async (ideaText) => {
    setIsWorking(true);
    setProblem("");
    try {
      const made = await api.makePlan(project.folder, ideaText, project.language, {
        context, sceneCount: Number(count), sceneTitles: project.scenes.map((scene) => scene.title), afterIndex: sceneIndex, style, videoType});
      if (isCurrent.current) {
        setRowList(made.scenes.map((scene) => ({tool: scene.tool, title: scene.title, wordsText: toLines(scene.words),
                                                content: scene.content, actions: scene.actions})));
      }
    } catch (error) {
      if (isCurrent.current) {
        setProblem(error.message);
      }
    }
    if (isCurrent.current) {
      setIsWorking(false);
    }
  };
  useEffect(() => {
    isCurrent.current = true;
    if (isAutoDraft && initialTopic.trim()) {
      draft(initialTopic);
    }
    return () => { isCurrent.current = false; };
  }, []);

  const change = (place, part) => setRowList((old) => old.map((row, index) => (index === place ? {...row, ...part} : row)));
  // another tool takes the scene's content away: the content the model wrote follows the first tool's form only
  const changeTool = (place, tool) => change(place, {tool, content: undefined, actions: undefined});
  const build = () => onUse(rowList.map((row) => ({tool: row.tool, title: row.title.trim(), words: fromLines(row.wordsText),
                                                   content: row.content, actions: row.actions})), sceneIndex);
  const howMany = Number(count) === 0 ? "the scenes of the whole video" : `${count} scene${count === "1" ? "" : "s"}`;
  return (
    <Modal opened onClose={onClose} title="Draft for me" size={720} fullScreen={Boolean(isPhone)}
           transitionProps={{duration: 0}} closeButtonProps={{"aria-label": "Close"}}>
      <div className="plan-dialog">
        <Text size="sm" c="dimmed">Tell the model your idea, and the notes it should know, by typing or by holding the microphone button and
          speaking. It drafts {howMany}: a tool, a title and the words of each, and the card's own content where the tool takes it. You
          change the draft before any scene is made. The new scenes come after {after ? `scene ${sceneIndex + 1} (${after.title})` : "the opening scene"}.</Text>
        <div className="talk-field">
          <Textarea label="What is the video about?" aria-label="What the video is about" name="draft-idea" value={idea} autosize minRows={2} maxRows={6}
                    placeholder="Why the heart has four chambers, and what each one does"
                    onChange={(event) => setIdea(event.currentTarget.value)} data-autofocus />
          <PushToTalk targetName="the idea" language={project.language} onText={(spoken) => setIdea((old) => addWords(old, spoken))} />
        </div>
        <div className="talk-field">
          <Textarea label="Context (optional)" aria-label="Context for the draft" name="draft-context" value={context} autosize minRows={2} maxRows={8}
                    description="Notes, a pasted text, or who the video is for. The model takes facts and names from it."
                    placeholder="For first-year nursing students; they know what blood is"
                    onChange={(event) => setContext(event.currentTarget.value)} />
          <PushToTalk targetName="the context" language={project.language} onText={(spoken) => setContext((old) => addWords(old, spoken))} />
        </div>
        <NativeSelect label="How many scenes?" aria-label="How many scenes to draft" name="draft-scene-count" value={count} data={COUNT_OPTIONS}
                      onChange={(event) => setCount(event.currentTarget.value)} />
        {styleList.length > 0 && (
          <NativeSelect label="Kind of video" aria-label="Kind of video to draft" name="draft-video-style" value={style} data={styleOptions}
                        description={styleFits ? `For ${styleFits.charAt(0).toLowerCase()}${styleFits.slice(1)}` : "The model plans the scenes in this kind of video's order and voice."}
                        onChange={(event) => { setStyle(event.currentTarget.value); setVideoType(findDefaultType(styleList, event.currentTarget.value)); }} />
        )}
        {typeOptions.length > 0 && (
          <NativeSelect label="Type" aria-label="Type of the kind of video" name="draft-video-type" value={videoType} data={typeOptions}
                        description={sayTypeHelp(styleList, style, videoType)}
                        onChange={(event) => setVideoType(event.currentTarget.value)} />
        )}
        <div className="chips">
          <Button variant={rowList.length > 0 ? "default" : "filled"} loading={isWorking} disabled={!idea.trim()} onClick={() => draft(idea)}>
            {rowList.length > 0 ? "Draft again" : "Draft the scenes"}
          </Button>
        </div>
        {problem && <Text size="sm" c="red" role="alert">{problem}</Text>}
        {rowList.length > 0 && (
          <>
            <ol className="plan-list" aria-label="The planned scenes">
              {rowList.map((row, place) => (
                <li key={place} className="plan-row">
                  <div className="plan-row-head">
                    <TextInput label={`Scene ${place + 1}`} aria-label={`Title of planned scene ${place + 1}`} name={`planned-scene-${place + 1}-title`} value={row.title}
                               onChange={(event) => change(place, {title: event.currentTarget.value})} />
                    <NativeSelect label="Tool" aria-label={`Tool of planned scene ${place + 1}`} name={`planned-scene-${place + 1}-tool`} value={row.tool} data={toolOptions}
                                  onChange={(event) => changeTool(place, event.currentTarget.value)} />
                    <Button size="compact-md" variant="subtle" color="red" aria-label={`Take out planned scene ${place + 1}`}
                            onClick={() => setRowList((old) => old.filter((_, index) => index !== place))}>Take out</Button>
                  </div>
                  <Textarea autosize minRows={2} maxRows={8} label="What the voice says, one sentence on each line"
                            aria-label={`What the voice says in planned scene ${place + 1}`} name={`planned-scene-${place + 1}-words`} value={row.wordsText}
                            onChange={(event) => change(place, {wordsText: event.currentTarget.value})} />
                  {row.content && <Text size="xs" c="dimmed">The model also wrote this card's own content.</Text>}
                </li>
              ))}
            </ol>
            <div className="chips">
              <Button onClick={build}>Build {rowList.length} scene{rowList.length === 1 ? "" : "s"}</Button>
              <Button variant="default" onClick={onClose}>Cancel</Button>
            </div>
          </>
        )}
      </div>
    </Modal>
  );
}
