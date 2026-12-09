// "Upload to YouTube": the newest full video goes to the owner's channel, private, and YouTube makes it public at the publish
// time. The description starts with the project's credits (each photo shown, the narrator voice's engine and licence). "Check
// what goes out" shows the title and the whole description as they will be sent, with the check list; only then can it be sent.
import {useEffect, useState} from "react";
import {Button, Modal, Text, Textarea, TextInput} from "@mantine/core";
import * as api from "./api_client.js";
import {MOTION_MS} from "./theme.js";

const POLL_MS = 3000;   // how often the dialog asks how the upload goes

export function YouTubeDialog({project, onSaveNow, onClose}) {
  const [title, setTitle] = useState(project.name);
  const [description, setDescription] = useState("");
  const [tags, setTags] = useState("");
  const [publishAt, setPublishAt] = useState("");
  const [missingList, setMissingList] = useState([]);
  const [checkText, setCheckText] = useState("");
  const [job, setJob] = useState({status: "idle", link: "", message: ""});
  const [problem, setProblem] = useState("");
  const [isWorking, setIsWorking] = useState(false);

  // the credits are written below whatever the description holds, once, when the dialog opens
  useEffect(() => {
    api.readCredits(project.folder).then((credits) => {
      setDescription((old) => (old ? old : `\n\n${credits.text}`));
      setMissingList(credits.missing);
    }).catch((error) => setProblem(error.message));
    api.readYouTubeUpload(project.folder).then(setJob).catch(() => {});
  }, [project.folder]);
  useEffect(() => {
    if (job.status !== "running") {
      return undefined;
    }
    const timer = setInterval(() => api.readYouTubeUpload(project.folder).then(setJob).catch(() => {}), POLL_MS);
    return () => clearInterval(timer);
  }, [job.status, project.folder]);

  const send = async (isChecked) => {
    setIsWorking(true);
    setProblem("");
    try {
      await onSaveNow();
      const answer = await api.uploadToYouTube(project.folder, {title, description, tags, publishAt, checked: isChecked});
      if (isChecked) {
        setJob(answer);
      } else {
        setCheckText(answer.text);
      }
    } catch (error) {
      setProblem(error.message);
    }
    setIsWorking(false);
  };
  const change = (setter) => (event) => {
    setter(event.currentTarget.value);
    setCheckText("");                                     // a changed field is checked again before it goes out
  };

  return (
    <Modal opened onClose={onClose} title="Upload to YouTube" size="xl" centered transitionProps={{duration: MOTION_MS}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text mb="sm">The newest full video goes to your channel as a private video; with a publish time, YouTube makes it public then.</Text>
      <TextInput label="Title" id="youtube-title" name="youtube-title" value={title} onChange={change(setTitle)} mb="sm" />
      <Textarea label="Description (the credits are already below it)" id="youtube-description" name="youtube-description"
                autosize minRows={6} maxRows={16} value={description} onChange={change(setDescription)} mb="sm" />
      {missingList.length > 0 && (
        <Text c="red" role="alert" mb="sm">These photos have no credit yet, so the description does not name them: {missingList.join(", ")}. Type
          each one's credit under Pictures, then open this dialog again.</Text>
      )}
      <TextInput label="Search words (tags), separated by commas" id="youtube-tags" name="youtube-tags" value={tags}
                 placeholder="Chuck Norris, Shorts, martial arts, actor, biography" onChange={change(setTags)} mb="sm" />
      <TextInput label="Publish time in UTC (leave empty to keep it private)" id="youtube-publish-at" name="youtube-publish-at"
                 value={publishAt} placeholder="2026-12-10T21:00:00Z" onChange={change(setPublishAt)} mb="sm" />
      {checkText && <Textarea label="What goes out, and what to check before you send it" id="youtube-check" name="youtube-check"
                              readOnly autosize minRows={6} maxRows={16} value={checkText} mb="sm" />}
      {job.status === "running" && <Text role="status" mb="sm">Uploading…</Text>}
      {job.status === "done" && <Text role="status" mb="sm">Uploaded: <a href={job.link} target="_blank" rel="noreferrer">{job.link}</a></Text>}
      {job.status === "failed" && <Text c="red" role="alert" mb="sm">The upload failed: {job.message}</Text>}
      {problem && <Text c="red" role="alert" mb="sm">{problem}</Text>}
      <div className="chips">
        <Button variant="default" loading={isWorking} disabled={job.status === "running"} onClick={() => send(false)}>Check what goes out</Button>
        <Button loading={isWorking} disabled={!checkText || job.status === "running"} onClick={() => send(true)}>Upload</Button>
        <Button variant="default" onClick={onClose}>Close</Button>
      </div>
    </Modal>
  );
}
