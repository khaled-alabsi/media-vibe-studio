// The form's box for a photo or a recording: a small picture of what is chosen with its name, Upload, and the project's files as small
// pictures to click. Where the tool also takes words (a photo to search for, a thing of the library), a menu says where the picture comes
// from, and the words are typed. The rules are in `picture_choice.js`.
import {createContext, useContext, useEffect, useId, useRef, useState} from "react";
import {Button, FileButton, Modal, NativeSelect, Text, TextInput, UnstyledButton} from "@mantine/core";
import * as choice from "./picture_choice.js";
import {nameInput} from "./input_name.js";
import {isRecordingFile} from "./own_files.js";
import {askFaces} from "./photo_faces.js";
import {RemoveButton} from "./RemoveButton.jsx";
import {readKnownNames} from "./schema_rules.js";
import {MOTION_MS} from "./theme.js";
import {useUndoMark} from "./undo_mark.js";

// The project's files ({folder, pictureList: [{file, prompt}], keepOwn}): `keepOwn(file)` keeps a person's own file in the project and gives its name there.
export const MadePictureContext = createContext({folder: "", pictureList: []});

// A file as a small picture; a recording shows its first picture.
export function SmallPicture({address, name}) {
  return isRecordingFile(address)
    ? <video className="picture-small" src={address} muted preload="metadata" aria-label={name} />
    : <img className="picture-small" src={address} alt={name} loading="lazy" />;
}

// A file put into a box: `put(value)` takes one of the project's, `upload(file)` a person's own, which is kept in the project first.
function usePutPicture({project, kindName, onChange}) {
  const markUndo = useUndoMark();
  const [awaited, setAwaited] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [problem, setProblem] = useState("");
  // the faces of the photo are known before it is put in, so a place the tool needs stands on a face at once and one Undo takes both back
  const changeRef = useRef(onChange);
  changeRef.current = onChange;                // what was typed while the faces were looked for stays
  const put = async (next) => {
    await askFaces(next, project.folder);
    markUndo(`${kindName[0].toUpperCase()}${kindName.slice(1)} chosen`);      // a step of its own for Undo
    changeRef.current(next);
  };
  useEffect(() => {      // the box takes a person's own file once the project holds it
    if (awaited && project.pictureList.some((picture) => picture.file === awaited)) {
      setAwaited("");
      put(`${choice.PROJECT_PREFIX}${awaited}`);
    }
  }, [awaited, project.pictureList]);
  const upload = async (file) => {
    if (!file) {
      return;
    }
    setProblem("");
    setIsSending(true);
    try {
      setAwaited(await project.keepOwn(file));
    } catch (error) {
      setProblem(error.message);
    }
    setIsSending(false);
  };
  return {put, upload, problem, isBusy: isSending || awaited !== ""};
}

// "Change picture" on the picture: the project's files to click, and Upload for another one. `project` is what MadePictureContext holds.
export function PictureChooser({schema, value, project, onChange, onClose}) {
  const kindName = choice.sayBoxKind(schema);
  const {put, upload, problem, isBusy} = usePutPicture({project, kindName, onChange: (next) => { onChange(next); onClose(); }});
  return (
    <PictureDialog kindName={kindName} fileList={choice.listBoxFiles(schema, project.pictureList)} folder={project.folder} value={value} onClose={onClose}
                   onPick={(next) => (next === value ? onClose() : put(next))}>
      <FileButton accept={choice.listBoxFileTypes(schema)} onChange={upload}>
        {(props) => <Button {...props} variant="default" loading={isBusy}>Upload a {kindName}</Button>}
      </FileButton>
      {problem && <Text size="sm" c="red" role="alert">{problem}</Text>}
    </PictureDialog>
  );
}

// The project's files as small pictures with their names: a click takes one. What `children` holds stands above them.
function PictureDialog({kindName, fileList, folder, value, onPick, onClose, children}) {
  return (
    <Modal opened onClose={onClose} title={`Choose a ${kindName}`} size="lg" centered transitionProps={{duration: MOTION_MS}} closeButtonProps={{"aria-label": "Close"}}>
      {children && <div className="picture-dialog-top">{children}</div>}
      <div className="picture-cards">
        {fileList.map((picture) => {
          const fileValue = `${choice.PROJECT_PREFIX}${picture.file}`;
          return (
            <UnstyledButton key={picture.file} className="picture-card" aria-pressed={fileValue === value} aria-label={picture.prompt || picture.file} onClick={() => onPick(fileValue)}>
              <SmallPicture address={choice.findPictureAddress(fileValue, folder)} name="" />
              <span>{picture.prompt || picture.file}</span>
            </UnstyledButton>
          );
        })}
      </div>
    </Modal>
  );
}

// `name` is the label as shown (with a star when it must be filled), `label` the one a screen reader hears; `hint` is the line under the box.
export function PictureField({label, name, schema, value, isRequired, knownNames, hint, onChange}) {
  const project = useContext(MadePictureContext);
  const markUndo = useUndoMark();
  const listId = useId();
  const text = typeof value === "string" ? value : "";
  const kindName = choice.sayBoxKind(schema);
  const fileList = choice.listBoxFiles(schema, project.pictureList);

  // 1. Where the picture comes from. A kind turned to is remembered until a file or words of that kind are in the box.
  const wordKindList = choice.listWordKinds(schema);
  const [turned, setTurned] = useState({kind: "", from: ""});
  const kind = turned.kind && turned.from === text ? turned.kind : choice.readPictureKind(schema, text);
  const isKindOfValue = kind === choice.readPictureKind(schema, text);
  const kindOptionList = [...(kind === "typed" ? [{value: "typed", label: "(typed before)"}] : []),
                          ...schema.prefix_choices.filter((each) => each.value !== choice.SAMPLE_PREFIX)
                            .map((each) => ({value: each.value === choice.PROJECT_PREFIX ? "project" : each.value, label: each.title}))];
  const changeKind = (next) => {
    const moved = choice.changePictureKind(schema, text, next);
    setTurned({kind: next, from: moved ?? text});
    if (moved !== undefined) {
      onChange(moved);
    }
  };

  // 2. A person's own file: it is kept in the project, and the box takes it once the project holds it.
  const [isChoosing, setIsChoosing] = useState(false);
  const {put, upload, problem, isBusy} = usePutPicture({project, kindName, onChange});

  // 3. Words of a kind: the box shows them without the start the code needs.
  const words = !isKindOfValue ? "" : kind === "typed" ? text : text.slice(kind.length);
  const nameList = readKnownNames(knownNames, wordKindList.find((each) => each.value === kind)?.names_from);
  const typeWords = (typed) => onChange(typed === "" ? "" : `${kind === "typed" ? "" : kind}${typed}`);

  const address = isKindOfValue ? choice.findPictureAddress(text, project.folder) : "";
  const chosenName = isKindOfValue ? choice.sayPictureName(schema, text, project.pictureList) : "";
  return (
    <fieldset className="field-union picture-field" aria-label={label}>
      <legend>{name}</legend>
      {wordKindList.length > 0 && (
        <NativeSelect label="Comes from" aria-label={`${label} kind`} name={nameInput(`${label} kind`)} value={kind} data={kindOptionList}
                      onChange={(event) => changeKind(event.currentTarget.value)} />
      )}
      {kind === "project" ? (
        <>
          <div className="picture-chosen">
            {address ? <SmallPicture address={address} name={chosenName} /> : <span className="picture-small is-empty" aria-hidden="true" />}
            <Text size="sm" className="picture-name">{chosenName || `No ${kindName} chosen yet`}</Text>
            {!isRequired && text !== "" && <RemoveButton label={`Remove ${label}`} onClick={() => { markUndo(`${kindName[0].toUpperCase()}${kindName.slice(1)} taken out`); onChange(""); }} />}
          </div>
          <div className="chips">
            {project.keepOwn && (
              <FileButton accept={choice.listBoxFileTypes(schema)} onChange={upload}>
                {(props) => <Button {...props} size="compact-md" variant="default" loading={isBusy} aria-label={`Upload a ${kindName} for ${label}`}>Upload</Button>}
              </FileButton>
            )}
            {fileList.length > 0 && (
              <Button size="compact-md" variant="default" aria-label={`Choose a ${kindName} of this project for ${label}`} onClick={() => setIsChoosing(true)}>
                Choose from this project ({fileList.length})
              </Button>
            )}
          </div>
        </>
      ) : (
        <TextInput label="In words" aria-label={label} name={nameInput(label)} value={words} list={nameList === undefined ? undefined : listId}
                   onChange={(event) => typeWords(event.currentTarget.value)} />
      )}
      {nameList !== undefined && <datalist id={listId}>{nameList.names.map((entry) => <option key={entry} value={entry} />)}</datalist>}
      {problem && <Text size="sm" c="red" role="alert">{problem}</Text>}
      {hint}
      {isChoosing && (
        <PictureDialog kindName={kindName} fileList={fileList} folder={project.folder} value={text} onClose={() => setIsChoosing(false)}
                       onPick={(next) => { setIsChoosing(false); if (next !== text) put(next); }} />
      )}
    </fieldset>
  );
}
