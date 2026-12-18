// The two controls every part of the music video place uses to pick or bring a file: a choice among the files of some kinds, newest first,
// and the button that brings one in from the user's computer.
import {useState} from "react";
import {Button, FileButton, NativeSelect, Text} from "@mantine/core";
import {listFiles, sayFile} from "./music_video_model.js";

// `value` is the name chosen; `emptyWords` is what the part says while there is no file of the kinds yet.
export function MusicChoice({id, label, fileList, kindList, value, onChange, emptyWords}) {
  const entryList = listFiles(fileList, ...kindList).reverse();
  if (entryList.length === 0) {
    return <Text size="sm" c="dimmed">{emptyWords}</Text>;
  }
  return (
    <NativeSelect id={id} name={id} label={label} value={value} data={entryList.map((entry) => ({value: entry.name, label: sayFile(entry)}))}
                  onChange={(event) => onChange(event.currentTarget.value)} />
  );
}

// The button that opens the computer's file chooser; `onBring(kind, file)` keeps the file in the music video. It says while the file goes
// up, and why it did not when it did not.
export function BringFile({kind, label, accept, onBring}) {
  const [isSending, setIsSending] = useState(false);
  const [problem, setProblem] = useState("");
  const send = async (file) => {
    if (!file) {
      return;
    }
    setProblem("");
    setIsSending(true);
    try {
      await onBring(kind, file);
    } catch (error) {
      setProblem(error.message);
    }
    setIsSending(false);
  };
  return (
    <div className="music-bring">
      <FileButton accept={accept} onChange={send}>
        {(props) => <Button {...props} variant="default" disabled={isSending}>{isSending ? "Sending the file…" : label}</Button>}
      </FileButton>
      {problem && <Text c="red" role="alert" size="sm">{problem}</Text>}
    </div>
  );
}
