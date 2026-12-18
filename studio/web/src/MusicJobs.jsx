// The music video's jobs: each tool that runs in the background, with the sentence it says now, how long it has run and, when its length is
// known, how far it is. A job can be left running: the page asks the studio again whenever it is opened. A job that has ended says how it
// ended; one that failed says why, in the program's own words.
import {useState} from "react";
import {Button, Progress, Text, Title} from "@mantine/core";
import {Disclosure} from "./Disclosure.jsx";
import {findJobPercent, makeSentence, sayDuration} from "./music_video_model.js";

const LAST_LINES_TITLE = "What the tool printed";

function JobLines({job}) {
  if (!job.lineList || job.lineList.length === 0) {
    return null;
  }
  return (
    <Disclosure title={LAST_LINES_TITLE} isOpen={false}>
      <pre className="music-job-lines" aria-label={`${LAST_LINES_TITLE}, job ${job.id}`}>{job.lineList.join("\n")}</pre>
    </Disclosure>
  );
}

function RunningJob({job, onStop}) {
  const percent = findJobPercent(job);
  const [isStopping, setIsStopping] = useState(false);
  const stop = async () => {
    setIsStopping(true);
    await onStop(job);
    setIsStopping(false);
  };
  return (
    <li className="music-job" data-status="running">
      <Text fw={600}>{job.title}</Text>
      {percent !== null && <Progress value={percent} aria-label={`Progress of job ${job.id}`} />}
      <Text size="sm" data-testid="job-message">{makeSentence(job.message || "")}</Text>
      <Text size="sm" c="dimmed">It has run for {sayDuration(job.elapsedSeconds || 0)}. You can leave this page: the job goes on.</Text>
      <JobLines job={job} />
      <Button size="compact-md" variant="default" color="red" disabled={isStopping || job.message === "Stopping"} onClick={stop}>
        {job.message === "Stopping" ? "Stopping…" : "Stop this job"}
      </Button>
    </li>
  );
}

function EndedJob({job}) {
  const outcome = {done: "It finished.", failed: "It failed.", stopped: "It was stopped."}[job.status];
  const said = job.message === "Stopped" ? "" : makeSentence(job.message || "");
  return (
    <li className="music-job" data-status={job.status}>
      <Text fw={600}>{job.title}</Text>
      <Text size="sm" c={job.status === "failed" ? "red" : undefined} role={job.status === "failed" ? "alert" : undefined}>
        {outcome}{said && ` ${said}`}
      </Text>
      {job.elapsedSeconds !== undefined && <Text size="sm" c="dimmed">It ran for {sayDuration(job.elapsedSeconds)}.</Text>}
      <JobLines job={job} />
    </li>
  );
}

// `jobList` is every job of the music video, the newest first; `onStop(job)` asks the studio to stop one.
export function MusicJobs({jobList, onStop}) {
  const running = jobList.filter((job) => job.status === "running");
  const ended = jobList.filter((job) => job.status !== "running");
  if (jobList.length === 0) {
    return null;
  }
  return (
    <section className="music-jobs" aria-label="Jobs">
      {running.length > 0 && (
        <>
          <Title order={2} size="h4">Working now</Title>
          <ul className="music-job-list">{running.map((job) => <RunningJob key={job.id} job={job} onStop={onStop} />)}</ul>
        </>
      )}
      {ended.length > 0 && (
        <Disclosure title={`Jobs that have ended (${ended.length})`} isOpen={false}>
          <ul className="music-job-list">{ended.map((job) => <EndedJob key={job.id} job={job} />)}</ul>
        </Disclosure>
      )}
    </section>
  );
}
