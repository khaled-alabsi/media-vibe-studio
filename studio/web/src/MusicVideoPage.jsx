// A music video's place: one page for everything that goes into a clip for a song. Its parts are the song (its beats and loudest jumps, its
// voice), the singer (her picture, mask and clips), the shots a video model makes, the scenes (planned from the beats and changed here), the
// clip drawn from them, and the licence of each model. Every tool runs as a job in the background that can be left running; the jobs are
// listed above the parts, with the sentence each says now and a Stop button.
import {useEffect, useState} from "react";
import {Tabs, Text, Title, UnstyledButton} from "@mantine/core";
import * as api from "./api_client.js";
import {ColorSchemeMenu} from "./ColorSchemeMenu.jsx";
import {LogoMark} from "./Logo.jsx";
import {MusicClipPart} from "./MusicClipPart.jsx";
import {MusicJobs} from "./MusicJobs.jsx";
import {MusicModelsPart} from "./MusicModelsPart.jsx";
import {MusicScenesPart} from "./MusicScenesPart.jsx";
import {MusicShotsPart} from "./MusicShotsPart.jsx";
import {MusicSingerPart} from "./MusicSingerPart.jsx";
import {MusicSongPart} from "./MusicSongPart.jsx";
import {chooseName, KIND_SONG} from "./music_video_model.js";
import {UserMenu} from "./UserMenu.jsx";

const POLL_MS = 2000;           // how often the page asks the studio how its jobs are, while one runs
const TAB_LIST = [["song", "Song"], ["singer", "Singer"], ["shots", "Shots"], ["scenes", "Scenes"], ["clip", "Clip"], ["licences", "Licences"]];

export function MusicVideoPage({folder, user, onLogOut, onClose}) {
  const [workspace, setWorkspace] = useState(null);
  const [contract, setContract] = useState(null);
  const [cardList, setCardList] = useState(null);           // each model with its licence; null while the studio reads them
  const [cardProblem, setCardProblem] = useState("");
  const [problem, setProblem] = useState("");
  const [tab, setTab] = useState("song");
  const [pickedSong, setPickedSong] = useState("");

  const refresh = async () => {
    const loaded = await api.readMusicVideo(folder);
    setWorkspace(loaded);
    return loaded;
  };
  useEffect(() => {
    refresh().catch((error) => setProblem(error.message));
    api.readMusicContract().then(setContract).catch((error) => setProblem(error.message));
    api.readMusicModels().then(setCardList).catch((error) => setCardProblem(error.message));
  }, [folder]);

  // While a job runs the page asks again every moment; each answer is a new music video, so the asking goes on until no job runs.
  const isRunning = Boolean(workspace && workspace.jobList.some((job) => job.status === "running"));
  useEffect(() => {
    if (!isRunning) {
      return undefined;
    }
    const timer = setTimeout(() => refresh().catch((error) => setProblem(error.message)), POLL_MS);
    return () => clearTimeout(timer);
  }, [workspace, isRunning]);

  if (problem && !workspace) {
    return <Text c="red" role="alert" p="md">{problem}</Text>;
  }
  if (!workspace || !contract) {
    return <Text c="dimmed" p="lg">Opening the music video…</Text>;
  }
  const song = chooseName(workspace.fileList, [KIND_SONG], pickedSong);
  const bringFile = async (kind, file) => {
    const entry = await api.uploadMusicFile(folder, kind, file);
    await refresh();
    return entry;
  };
  const startJob = async (request) => {
    await api.startMusicJob(folder, request);
    await refresh();
  };
  const stopJob = async (job) => {
    try {
      await api.stopMusicJob(folder, job.id);
    } catch (error) {
      setProblem(error.message);
    }
    await refresh();
  };
  const partProps = {folder, fileList: workspace.fileList, contract, song, onBring: bringFile, startJob};
  return (
    <div className="music-page">
      <header className="music-header">
        <UnstyledButton className="logo-button" aria-label="All projects" onClick={onClose}><LogoMark size={32} /></UnstyledButton>
        <div className="music-title">
          <Title order={1} size="h3">{workspace.name}</Title>
          <Text size="sm" c="dimmed">A music video</Text>
        </div>
        <div className="start-header-end">
          <UserMenu user={user} onLogOut={onLogOut} />
          <ColorSchemeMenu />
        </div>
      </header>
      <main className="music-body">
        {problem && <Text c="red" role="alert">{problem}</Text>}
        <MusicJobs jobList={workspace.jobList} onStop={stopJob} />
        <Tabs className="music-tabs" value={tab} onChange={setTab} keepMounted>
          <Tabs.List aria-label="The parts of the music video">
            {TAB_LIST.map(([value, label]) => <Tabs.Tab key={value} value={value}>{label}</Tabs.Tab>)}
          </Tabs.List>
          <Tabs.Panel value="song"><MusicSongPart {...partProps} onPickSong={setPickedSong} /></Tabs.Panel>
          <Tabs.Panel value="singer"><MusicSingerPart {...partProps} cardList={cardList} /></Tabs.Panel>
          <Tabs.Panel value="shots"><MusicShotsPart {...partProps} cardList={cardList} /></Tabs.Panel>
          <Tabs.Panel value="scenes"><MusicScenesPart {...partProps} /></Tabs.Panel>
          <Tabs.Panel value="clip"><MusicClipPart {...partProps} /></Tabs.Panel>
          <Tabs.Panel value="licences"><MusicModelsPart cardList={cardList} problem={cardProblem} /></Tabs.Panel>
        </Tabs>
      </main>
    </div>
  );
}
